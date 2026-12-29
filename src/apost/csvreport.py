"""해석 결과 CSV(열 이름이 있는 숫자 표) → 요약 표 + 보고서 그림. 솔버 형식과 무관한 일반 경로.

보고서에 필요한 최소 흐름: 열별 통계(최소·최대·평균·p95, 최대가 나온 x), 한계값 판정, 열별 꺾은선(한계선 표시), summary.md.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

NAVY, AMBER, GREY, RED = "#13314D", "#E8A317", "#868C95", "#B3261E"


@dataclass
class Table:
    names: list[str]
    data: np.ndarray  # (n, ncol)

    def __getitem__(self, name: str) -> np.ndarray:
        if name not in self.names:
            raise KeyError(f"열 {name!r} 이(가) 없습니다. 있는 열: {self.names}")
        return self.data[:, self.names.index(name)]


def read_csv(path) -> Table:
    path = Path(path)
    with open(path, encoding="utf-8-sig") as fh:
        header = fh.readline().strip().split(",")
    names = [h.strip() for h in header]
    if len(set(names)) != len(names) or "" in names:
        raise ValueError(f"{path}: 열 이름이 비었거나 중복입니다: {names}")
    data = np.genfromtxt(path, delimiter=",", skip_header=1, ndmin=2)
    if data.shape[1] != len(names):
        raise ValueError(f"{path}: 열 수({data.shape[1]})가 머리글({len(names)})과 다릅니다")
    if np.isnan(data).any():
        bad = int(np.isnan(data).any(axis=1).argmax()) + 2
        raise ValueError(f"{path}: {bad}번째 줄에 숫자가 아닌 값이 있습니다")
    return Table(names, data)


def column_stats(t: Table, x: str, cols: list[str], limits: dict[str, float] | None = None) -> list[dict]:
    limits = limits or {}
    xs = t[x]
    rows = []
    for c in cols:
        y = t[c]
        i = int(np.argmax(y))
        r = dict(col=c, min=float(y.min()), max=float(y.max()), mean=float(y.mean()), p95=float(np.percentile(y, 95)), x_at_max=float(xs[i]))
        if c in limits:
            r["limit"] = limits[c]
            r["margin"] = limits[c] / r["max"] - 1.0 if r["max"] > 0 else float("inf")
            r["ok"] = r["max"] <= limits[c]
        rows.append(r)
    return rows


def stats_markdown(rows: list[dict], x: str) -> str:
    out = [f"| 열 | 최소 | 최대 | 평균 | p95 | 최대일 때 {x} | 한계 | 여유 | 판정 |", "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lim = f"{r['limit']:g}" if "limit" in r else "-"
        mar = f"{r['margin']:+.1%}" if "limit" in r else "-"
        ok = "-" if "ok" not in r else ("적합" if r["ok"] else "**초과**")
        out.append(f"| {r['col']} | {r['min']:.4g} | {r['max']:.4g} | {r['mean']:.4g} | {r['p95']:.4g} | {r['x_at_max']:.4g} | {lim} | {mar} | {ok} |")
    return "\n".join(out) + "\n"


def plot_columns(t: Table, x: str, cols: list[str], path, limits: dict[str, float] | None = None, title: str = ""):
    limits = limits or {}
    plt.rcParams.update({"figure.dpi": 130, "axes.grid": True, "grid.alpha": .3, "axes.spines.top": False, "axes.spines.right": False, "font.size": 10})
    fig, axes = plt.subplots(len(cols), 1, figsize=(7.5, 2.4 * len(cols)), sharex=True, squeeze=False)
    xs = t[x]
    for ax, c in zip(axes[:, 0], cols):
        y = t[c]
        ax.plot(xs, y, color=NAVY, lw=1.4, marker="o", ms=2.5)
        i = int(np.argmax(y))
        ax.plot(xs[i], y[i], "o", color=AMBER, ms=7, label=f"max {y[i]:.4g} @ {x}={xs[i]:.4g}")
        if c in limits:
            ax.axhline(limits[c], color=RED, ls="--", lw=1, label=f"limit {limits[c]:g}")
        ax.set_ylabel(c); ax.legend(fontsize=8)
    axes[-1, 0].set_xlabel(x)
    if title:
        fig.suptitle(title, fontsize=10)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def make_csv_report(csv, x: str, cols: list[str] | None, out, limits: dict[str, float] | None = None, title: str = "") -> list[str]:
    """CSV 하나로 out/ 에 csv_columns.png, csv_stats.csv, summary_csv.md 를 만든다. 만든 파일 이름 목록을 돌려준다."""
    t = read_csv(csv)
    cols = cols or [n for n in t.names if n != x]
    for c in [x, *cols]:
        t[c]
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    rows = column_stats(t, x, cols, limits)
    plot_columns(t, x, cols, out / "csv_columns.png", limits, title)
    keys = ["col", "min", "max", "mean", "p95", "x_at_max", "limit", "margin", "ok"]
    (out / "csv_stats.csv").write_text("\n".join([",".join(keys)] + [",".join("" if k not in r else str(r[k]) for k in keys) for r in rows]) + "\n", encoding="utf-8")
    (out / "summary_csv.md").write_text(f"# CSV 요약: {Path(csv).name}\n\n행 {len(t.data)}개, x = {x}\n\n" + stats_markdown(rows, x) + "\n![열별 그래프](csv_columns.png)\n", encoding="utf-8")
    return ["csv_columns.png", "csv_stats.csv", "summary_csv.md"]
