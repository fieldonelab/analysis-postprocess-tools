"""OpenFOAM forceCoeffs.dat 읽기와 수렴·평균 통계.

파일 형식(OpenFOAM 11 의 forceCoeffs 함수 객체 출력): `# key : value` 머리말 줄들, `# Time  Cm  Cd  Cl ...` 열 이름 줄,
그 뒤 공백·탭으로 나뉜 숫자 행. 열 이름은 파일에서 읽으므로 열 구성이 달라도(Cl(f)·Cl(r) 유무 등) 동작한다.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import numpy as np


@dataclass
class ForceCoeffs:
    header: dict
    time: np.ndarray
    columns: dict = field(default_factory=dict)  # 열 이름 → 값 배열

    def __getitem__(self, name: str) -> np.ndarray:
        if name not in self.columns:
            raise KeyError(f"열 '{name}' 이(가) 없습니다. 있는 열: {list(self.columns)}")
        return self.columns[name]

    @property
    def names(self) -> list:
        return list(self.columns)


def read_force_coeffs(path) -> ForceCoeffs:
    header: dict = {}
    names = None
    rows = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for ln, raw in enumerate(f, 1):
            line = raw.strip()
            if not line:
                continue
            if line.startswith("#"):
                body = line[1:].strip()
                m = re.match(r"^(\w+)\s*:\s*(.+)$", body)
                if m:
                    header[m.group(1)] = m.group(2).strip()
                elif body.split()[:1] == ["Time"]:
                    names = body.split()
                continue
            try:
                rows.append([float(x) for x in line.split()])
            except ValueError as e:
                raise ValueError(f"{path}:{ln}: 숫자 행을 읽을 수 없음: {line[:60]!r}") from e
    if names is None:
        raise ValueError(f"{path}: '# Time ...' 열 이름 줄이 없습니다(forceCoeffs.dat 가 아닌 듯)")
    if not rows:
        raise ValueError(f"{path}: 데이터 행이 없습니다")
    widths = {len(r) for r in rows}
    if widths != {len(names)}:
        raise ValueError(f"{path}: 열 수가 열 이름({len(names)}개)과 다른 행이 있습니다: {sorted(widths)}")
    a = np.asarray(rows, dtype=float)
    for key in ("magUInf", "lRef", "Aref"):
        if key in header:
            try:
                header[key] = float(header[key])
            except ValueError:
                pass
    return ForceCoeffs(header, a[:, 0], {n: a[:, i] for i, n in enumerate(names) if i > 0})


def window_stats(x, n: int) -> dict:
    """마지막 n 개 표본의 평균·표준편차(모집단, ddof=0)·최솟값·최댓값."""
    x = np.asarray(x, dtype=float)
    if n < 1 or n > len(x):
        raise ValueError(f"창 크기 {n} 이(가) 표본 수 {len(x)} 를 벗어남")
    w = x[-n:]
    return dict(n=int(n), mean=float(w.mean()), std=float(w.std()), min=float(w.min()), max=float(w.max()))


def running_mean(x, n: int) -> np.ndarray:
    """뒤쪽 n 개 이동 평균(처음 n-1 개는 지금까지의 평균)."""
    x = np.asarray(x, dtype=float)
    c = np.cumsum(np.insert(x, 0, 0.0))
    idx = np.arange(1, len(x) + 1)
    lo = np.maximum(idx - n, 0)
    return (c[idx] - c[lo]) / (idx - lo)


def effective_sample_size(x) -> float:
    """자기상관을 고려한 유효 표본 수. N_eff = N / (1 + 2 Σ ρ_k), ρ 가 처음 0 이하가 되기 전까지의 합."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n < 4:
        return float(n)
    d = x - x.mean()
    var = float(np.dot(d, d)) / n
    if var == 0.0:
        return float(n)
    s = 0.0
    for k in range(1, n // 2):
        rho = float(np.dot(d[:-k], d[k:])) / (n * var)
        if rho <= 0.0:
            break
        s += rho
    return float(n / (1.0 + 2.0 * s))


def convergence(t, x, window: int, tol: float = 0.01) -> dict:
    """마지막 두 창(각 window 개)을 비교한 수렴 판정. 잔차가 아니라 **관심 양(예: Cd)의 이력**을 본다.

    - rel_change : |마지막 창 평균 − 직전 창 평균| / |마지막 창 평균|
    - rel_drift  : 마지막 창 안의 일차 기울기 × (창 길이) / |평균|  (창 하나 동안 평균이 얼마나 흘렀는지)
    - rel_band   : (최댓값 − 최솟값) / |평균|  (요동 폭)
    - sem        : 평균의 표준오차(유효 표본 수 기준)
    판정 `converged` 는 rel_change 와 |rel_drift| 가 모두 tol 미만일 때. 요동 폭은 판정에 쓰지 않고 그대로 보고한다.
    """
    t = np.asarray(t, dtype=float)
    x = np.asarray(x, dtype=float)
    if len(x) < 2 * window:
        raise ValueError(f"표본 {len(x)} 개로는 창 {window} 두 개를 비교할 수 없습니다")
    last, prev = x[-window:], x[-2 * window:-window]
    mean = float(last.mean())
    if mean == 0.0:
        raise ValueError("평균이 0 이라 상대 비교를 할 수 없습니다")
    slope = float(np.polyfit(t[-window:], last, 1)[0])
    span = float(t[-1] - t[-window])
    rel_change = abs(mean - float(prev.mean())) / abs(mean)
    rel_drift = slope * span / abs(mean)
    neff = effective_sample_size(last)
    reasons = []
    if rel_change >= tol:
        reasons.append(f"직전 창과 평균이 {rel_change:.1%} 다름")
    if abs(rel_drift) >= tol:
        reasons.append(f"마지막 창에서 평균이 {rel_drift:+.1%} 흐름")
    return dict(window=int(window), mean=mean, std=float(last.std()), prev_mean=float(prev.mean()),
                rel_change=float(rel_change), rel_drift=float(rel_drift), rel_band=float((last.max() - last.min()) / abs(mean)),
                n_eff=neff, sem=float(last.std() / np.sqrt(neff)), converged=not reasons, reasons=reasons, tol=tol)
