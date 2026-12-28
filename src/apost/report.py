"""보고서용 그림 일괄 생성(matplotlib 만 사용). 영문 라벨 — 글꼴이 없는 환경에서도 깨지지 않게."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .foam import convergence, running_mean, window_stats

NAVY, AMBER, GREY = "#13314D", "#E8A317", "#868C95"


def _style():
    plt.rcParams.update({"figure.dpi": 130, "axes.grid": True, "grid.alpha": .3, "axes.spines.top": False, "axes.spines.right": False, "font.size": 10})


def plot_force_history(fc, col: str, window: int, path, ref: float | None = None, ref_label: str = "reference"):
    """계수 이력 + 이동 평균 + 마지막 창(평균 ± 표준편차) 띠."""
    _style()
    t, x = fc.time, fc[col]
    st = window_stats(x, window)
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    ax.plot(t, x, color=GREY, lw=.9, label=col)
    ax.plot(t, running_mean(x, window), color=NAVY, lw=1.6, label=f"running mean ({window} samples)")
    ax.axvspan(t[-window], t[-1], color=AMBER, alpha=.18, label=f"last window: {st['mean']:.4f} ± {st['std']:.4f}")
    ax.axhline(st["mean"], color=AMBER, lw=1)
    if ref is not None:
        ax.axhline(ref, color="k", ls="--", lw=.9, label=f"{ref_label} {ref:g}")
    ax.set(xlabel="iteration / time", ylabel=col, title=f"{col} history and averaging window")
    ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def plot_convergence_windows(fc, col: str, windows, path):
    """창 크기에 따른 평균 변화 — 평균이 창을 바꿔도 안정한지."""
    _style()
    t, x = fc.time, fc[col]
    ws = [w for w in windows if 2 * w <= len(x)]
    means = [window_stats(x, w)["mean"] for w in ws]
    fig, ax = plt.subplots(figsize=(5.2, 3.4))
    ax.plot(ws, means, "o-", color=NAVY)
    ax.set(xlabel="window size [samples]", ylabel=f"mean of last N samples of {col}", title="Sensitivity of the mean to window size")
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def plot_stress_overview(coords, vm, allowable, path, plane=("x", "z"), exclude=None):
    """왼쪽: 두 좌표축 평면에 투영한 절점 폰미제스 응력. 오른쪽: 누적분포와 허용응력."""
    _style()
    ia, ib = "xyz".index(plane[0]), "xyz".index(plane[1])
    keep = np.ones(len(vm), bool) if exclude is None else ~np.asarray(exclude, bool)
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
    sc = ax[0].scatter(coords[keep, ia], coords[keep, ib], c=vm[keep], s=14, cmap="viridis")
    ax[0].set(xlabel=f"{plane[0]} [mm]", ylabel=f"{plane[1]} [mm]", title="Von Mises stress at nodes (projected)")
    ax[0].margins(x=0.03, y=0.6); ax[0].grid(False)
    fig.colorbar(sc, ax=ax[0], label="MPa")
    v = np.sort(vm[keep])
    ax[1].plot(v, np.linspace(0, 100, len(v)), color=NAVY)
    ax[1].axvline(allowable, color=AMBER, lw=1.5, label=f"allowable {allowable:g} MPa")
    ax[1].set(xlabel="von Mises [MPa]", ylabel="share of nodes below [%]", title="Cumulative distribution"); ax[1].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def plot_safety_bars(table, path):
    _style()
    names = [("all" if r["group"] == "전체" else r["group"]) for r in table.rows]
    sf = [r["sf_max"] for r in table.rows]
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.bar(range(len(names)), sf, color=NAVY)
    if table.required_sf:
        ax.axhline(table.required_sf, color=AMBER, lw=1.6, label=f"required {table.required_sf:g}")
        ax.legend(fontsize=8)
    ax.set_xticks(range(len(names)), names, rotation=20, ha="right", fontsize=8)
    ax.set(ylabel="safety factor (allowable / von Mises max)", title="Safety factor by region")
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def make_all(out_dir, foam=None, force_col="Cd", window=50, ref=None, frd=None, vm=None, coords=None, table=None, allowable=None, exclude=None):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    made = []
    if foam is not None:
        plot_force_history(foam, force_col, window, out / f"{force_col}_history.png", ref=ref); made.append(f"{force_col}_history.png")
        plot_convergence_windows(foam, force_col, [10, 20, 30, 50, 75, 100], out / f"{force_col}_window_sensitivity.png"); made.append(f"{force_col}_window_sensitivity.png")
    if coords is not None and vm is not None:
        plot_stress_overview(coords, vm, allowable, out / "stress_overview.png", exclude=exclude); made.append("stress_overview.png")
    if table is not None:
        plot_safety_bars(table, out / "safety_factor.png"); made.append("safety_factor.png")
    return made
