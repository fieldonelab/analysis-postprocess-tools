"""apost forces|stress|report|csv"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from .dat import read_dat_blocks, total_force
from .foam import convergence, read_force_coeffs, window_stats
from .frd import read_frd
from .inp import read_nsets
from .stress import safety_table, slices, von_mises


def _forces(a) -> dict:
    fc = read_force_coeffs(a.file)
    x = fc[a.col]
    st = window_stats(x, a.window)
    cv = convergence(fc.time, x, a.window, a.tol)
    out = dict(file=str(a.file), column=a.col, window=a.window, **{k: st[k] for k in ("mean", "std", "min", "max")},
               rel_change=cv["rel_change"], rel_drift=cv["rel_drift"], rel_band=cv["rel_band"], sem=cv["sem"], n_eff=cv["n_eff"],
               converged=cv["converged"], reasons=cv["reasons"])
    if a.ref is not None:
        out["ref"], out["rel_error_to_ref"] = a.ref, st["mean"] / a.ref - 1.0
    return out


def _stress(a):
    frd = read_frd(a.frd)
    b = frd.block("STRESS")
    s = b.values[:, :6]
    vm = von_mises(s)
    coords = frd.coords_for(b)
    groups = slices(coords, a.axis, a.bins) if a.bins > 1 else {}
    groups = {"전체": np.ones(len(vm), bool), **groups}
    exclude = None
    if a.exclude_set:
        if not a.inp:
            raise SystemExit("--exclude-set 은 --inp 가 필요합니다")
        sets = read_nsets(a.inp)
        ids = set()
        for name in a.exclude_set:
            if name not in sets:
                raise SystemExit(f"절점 집합 {name} 이(가) {a.inp} 에 없습니다. 있는 것: {sorted(sets)}")
            ids |= set(sets[name])
        exclude = np.isin(b.ids, list(ids))
    return frd, b, coords, vm, safety_table(vm, groups, a.yield_strength, a.required_sf, exclude), exclude


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="apost", description="공개 해석 결과 후처리")
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("forces", help="OpenFOAM forceCoeffs.dat 의 평균·수렴 판정")
    f.add_argument("file"); f.add_argument("--col", default="Cd"); f.add_argument("--window", type=int, default=50, help="마지막 N 행(기본 50)")
    f.add_argument("--tol", type=float, default=0.01); f.add_argument("--ref", type=float, help="비교할 기준값(예: 공개 실험값)"); f.add_argument("--json", action="store_true")
    s = sub.add_parser("stress", help="CalculiX .frd 의 구역별 응력·안전율 표")
    s.add_argument("frd"); s.add_argument("--yield", dest="yield_strength", type=float, required=True, help="허용응력(항복강도 등) [MPa] — 사용자가 정함")
    s.add_argument("--required-sf", type=float); s.add_argument("--axis", choices=list("xyz"), default="x"); s.add_argument("--bins", type=int, default=5)
    s.add_argument("--inp"); s.add_argument("--exclude-set", action="append", help="표에서 뺄 절점 집합(구속·하중 절점), 여러 번 가능")
    r = sub.add_parser("report", help="그림·표 일괄 생성")
    r.add_argument("--foam"); r.add_argument("--col", default="Cd"); r.add_argument("--window", type=int, default=50); r.add_argument("--ref", type=float)
    r.add_argument("--frd"); r.add_argument("--yield", dest="yield_strength", type=float); r.add_argument("--required-sf", type=float)
    r.add_argument("--axis", choices=list("xyz"), default="x"); r.add_argument("--bins", type=int, default=5)
    r.add_argument("--inp"); r.add_argument("--exclude-set", action="append"); r.add_argument("--out", default="out")
    c = sub.add_parser("csv", help="열 이름이 있는 해석 결과 CSV → 통계 표·그림·summary_csv.md")
    c.add_argument("file"); c.add_argument("--x", required=True, help="가로축 열 이름"); c.add_argument("--cols", help="쉼표로 구분한 열(기본: x 를 뺀 전부)")
    c.add_argument("--limit", action="append", default=[], metavar="COL=VALUE", help="한계값(허용응력 등, 사용자가 정함). 여러 번 가능"); c.add_argument("--title", default=""); c.add_argument("--out", default="out")
    a = ap.parse_args(argv)

    if a.cmd == "forces":
        a.file = Path(a.file)
        res = _forces(a)
        if a.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(f"{a.col} 마지막 {a.window}행: 평균 {res['mean']:.4f} ± {res['std']:.4f} (최소 {res['min']:.4f}, 최대 {res['max']:.4f})")
            print(f"직전 창과 평균 차이 {res['rel_change']:.2%}, 창 안 흐름 {res['rel_drift']:+.2%}, 요동 폭 {res['rel_band']:.1%}, 평균의 표준오차 {res['sem']:.4f} (유효 표본 {res['n_eff']:.1f})")
            print("판정:", "수렴" if res["converged"] else "수렴 안 됨 — " + "; ".join(res["reasons"]))
            if "ref" in res:
                print(f"기준값 {res['ref']:g} 대비 {res['rel_error_to_ref']:+.1%}")
        return 0
    if a.cmd == "stress":
        _, _, _, _, table, _ = _stress(a)
        print(table.to_markdown(), end="")
        return 0
    if a.cmd == "csv":
        from .csvreport import make_csv_report
        limits = {}
        for item in a.limit:
            k, _, v = item.partition("=")
            if not v:
                raise SystemExit(f"--limit 는 COL=VALUE 형식입니다: {item!r}")
            limits[k] = float(v)
        made = make_csv_report(a.file, a.x, a.cols.split(",") if a.cols else None, a.out, limits, a.title)
        print(f"{a.out}/ 에 {', '.join(made)} 를 만들었습니다")
        return 0
    # report
    from .report import make_all
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    md = ["# 후처리 요약\n"]
    foam = None
    if a.foam:
        foam = read_force_coeffs(a.foam)
        ns = argparse.Namespace(file=Path(a.foam), col=a.col, window=a.window, tol=0.01, ref=a.ref)
        res = _forces(ns)
        (out / f"{a.col}_summary.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        md.append(f"## {a.col} (마지막 {a.window}행)\n\n- 평균 **{res['mean']:.4f}** ± {res['std']:.4f}, 평균의 표준오차 {res['sem']:.4f}\n"
                  f"- 직전 창과 차이 {res['rel_change']:.2%}, 창 안 흐름 {res['rel_drift']:+.2%}, 요동 폭 {res['rel_band']:.1%}\n"
                  f"- 판정: {'수렴' if res['converged'] else '수렴 안 됨 — ' + '; '.join(res['reasons'])}\n"
                  + (f"- 기준값 {res['ref']:g} 대비 {res['rel_error_to_ref']:+.1%}\n" if 'ref' in res else "") + "\n")
    kw = {}
    if a.frd:
        if a.yield_strength is None:
            raise SystemExit("--frd 에는 --yield 가 필요합니다")
        ns = argparse.Namespace(frd=a.frd, yield_strength=a.yield_strength, required_sf=a.required_sf, axis=a.axis, bins=a.bins, inp=a.inp, exclude_set=a.exclude_set)
        _, _, coords, vm, table, exclude = _stress(ns)
        (out / "stress_table.csv").write_text(table.to_csv(), encoding="utf-8")
        md.append(f"## 응력·안전율 (허용응력 {a.yield_strength:g} MPa{'' if a.required_sf is None else f', 요구 안전율 {a.required_sf:g}'})\n\n" + table.to_markdown() +
                  "\n절점 응력은 외삽값이라 구속·하중 절점 부근에서 과장될 수 있다. 최대값과 p99 를 함께 본다.\n")
        kw = dict(frd=a.frd, vm=vm, coords=coords, table=table, allowable=a.yield_strength, exclude=exclude)
    made = make_all(out, foam=foam, force_col=a.col, window=a.window, ref=a.ref, **kw)
    md.append("\n## 그림\n\n" + "".join(f"- {m}\n" for m in made))
    (out / "summary.md").write_text("".join(md), encoding="utf-8")
    print(f"{out}/ 에 {len(made)}개 그림과 summary.md 를 만들었습니다")
    return 0
