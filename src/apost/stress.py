"""응력 후처리: 폰미제스·주응력·트레스카, 구역별 안전율 표.

응력 성분 순서(CalculiX .frd 의 STRESS 블록): SXX, SYY, SZZ, SXY, SYZ, SZX.
안전율 = 허용응력 / 폰미제스 응력 (연성 재료의 정적 항복 판정). **허용응력(예: 항복강도)은 호출하는 쪽이 넣는다** — 이 패키지에 재료 값은 없다.

주의(해석 해석): 절점 응력은 요소 응력을 절점으로 외삽한 값이라 **구속·하중이 걸린 절점 가까이에서 특이(과장)** 된다.
그래서 표에는 최댓값과 함께 상위 1 %를 뺀 값(p99)을 두고, 구속·하중 절점 집합을 제외하는 옵션을 둔다.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


def _six(s) -> np.ndarray:
    s = np.asarray(s, dtype=float)
    if s.ndim != 2 or s.shape[1] != 6:
        raise ValueError(f"응력은 (절점 수, 6) 배열이어야 합니다: {s.shape}")
    return s


def von_mises(s) -> np.ndarray:
    s = _six(s)
    sxx, syy, szz, sxy, syz, szx = s.T
    return np.sqrt(0.5 * ((sxx - syy) ** 2 + (syy - szz) ** 2 + (szz - sxx) ** 2) + 3.0 * (sxy**2 + syz**2 + szx**2))


def principal(s) -> np.ndarray:
    """(N, 3) 주응력, 큰 것부터(σ1 ≥ σ2 ≥ σ3)."""
    s = _six(s)
    m = np.empty((len(s), 3, 3))
    m[:, 0, 0], m[:, 1, 1], m[:, 2, 2] = s[:, 0], s[:, 1], s[:, 2]
    m[:, 0, 1] = m[:, 1, 0] = s[:, 3]
    m[:, 1, 2] = m[:, 2, 1] = s[:, 4]
    m[:, 2, 0] = m[:, 0, 2] = s[:, 5]
    return np.linalg.eigvalsh(m)[:, ::-1]


def tresca(s) -> np.ndarray:
    p = principal(s)
    return p[:, 0] - p[:, 2]


def slices(coords, axis: str = "x", bins: int = 5, lo=None, hi=None) -> dict:
    """좌표축을 bins 개 구간으로 나눠 {이름: 절점 마스크}."""
    ax = "xyz".index(axis)
    c = np.asarray(coords)[:, ax]
    lo = c.min() if lo is None else lo
    hi = c.max() if hi is None else hi
    edges = np.linspace(lo, hi, bins + 1)
    out = {}
    for k in range(bins):
        last = k == bins - 1
        m = (c >= edges[k]) & ((c <= edges[k + 1]) if last else (c < edges[k + 1]))
        out[f"{axis}={edges[k]:.4g}~{edges[k + 1]:.4g}"] = m
    return out


@dataclass
class StressTable:
    rows: list
    allowable: float
    required_sf: float | None
    unit: str = "MPa"

    def to_markdown(self) -> str:
        head = f"| 구역 | 절점 수 | σvm 최대 [{self.unit}] | σvm p99 | σvm 평균 | 안전율(최대 기준) | 안전율(p99 기준) | 판정 |\n|---|---|---|---|---|---|---|---|\n"
        body = "".join(f"| {r['group']} | {r['n']} | {r['max']:.1f} | {r['p99']:.1f} | {r['mean']:.1f} | {r['sf_max']:.2f} | {r['sf_p99']:.2f} | {r['status']} |\n" for r in self.rows)
        return head + body

    def to_csv(self) -> str:
        cols = ["group", "n", "max", "p99", "mean", "sf_max", "sf_p99", "status"]
        return ",".join(cols) + "\n" + "".join(",".join(str(r[c]) for c in cols) + "\n" for r in self.rows)


def safety_table(vm, groups: dict, allowable: float, required_sf: float | None = None, exclude=None, unit: str = "MPa") -> StressTable:
    """vm: (N,) 폰미제스 응력. groups: {이름: bool 마스크(N,)}. exclude: 빼야 할 절점 마스크(구속·하중 절점 등)."""
    vm = np.asarray(vm, dtype=float)
    if allowable <= 0:
        raise ValueError("허용응력은 0 보다 커야 합니다")
    keep = np.ones(len(vm), bool) if exclude is None else ~np.asarray(exclude, bool)
    rows = []
    for name, mask in groups.items():
        sel = vm[np.asarray(mask, bool) & keep]
        if sel.size == 0:
            rows.append(dict(group=name, n=0, max=float("nan"), p99=float("nan"), mean=float("nan"), sf_max=float("nan"), sf_p99=float("nan"), status="절점 없음"))
            continue
        mx, p99 = float(sel.max()), float(np.percentile(sel, 99))
        sf_max = allowable / mx if mx > 0 else float("inf")
        sf_p99 = allowable / p99 if p99 > 0 else float("inf")
        if required_sf is None:
            status = "-"
        elif sf_max >= required_sf:
            status = "적합"
        elif sf_p99 >= required_sf:
            status = "최대값만 미달(국소 집중 의심 — 확인 필요)"
        else:
            status = "미달"
        rows.append(dict(group=name, n=int(sel.size), max=mx, p99=p99, mean=float(sel.mean()), sf_max=sf_max, sf_p99=sf_p99, status=status))
    return StressTable(rows, float(allowable), required_sf, unit)
