#!/usr/bin/env python3
"""Draw paper/figures/*.pdf (vector) from the published results in results/.

Usage: python3 paper/make_figures.py [results_dir]
Note figures (fig_*.pdf) and compact slide figures (slides_*.pdf) are drawn at their printed size.
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("pdf")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib import ticker  # noqa: E402

here = Path(__file__).resolve().parent
T = Path(sys.argv[1]) if len(sys.argv) > 1 else here.parent / "results"
F = here / "figures"
F.mkdir(exist_ok=True)

# Common style (paper/style/pub.mplstyle): Computer Modern, 9 pt, Okabe-Ito colour-blind-safe palette.
# Colour follows the model in every figure; markers and line styles repeat the identity for print.
plt.style.use(here / "style" / "pub.mplstyle")
BLUE, VERM, GREEN, ORANGE, PURPLE, SKY = "#0072B2", "#D55E00", "#009E73", "#E69F00", "#CC79A7", "#56B4E9"
INK, MUTED = "#1A1A1A", "#666666"
FULL, HALF = 6.5, 4.6
META = {"CreationDate": None, "Creator": None, "Producer": None}
TARGETS = [("mean_reconstructed", "Reconstructed mean"), ("last_record", "Last record"),
           ("official_average", "Published average")]
MAIN = [("ar", "AR", VERM, "s"), ("full", "With controls", GREEN, "^"), ("gap", "Last value fixed", BLUE, "o")]
AV = [("ar", "AR on last record", VERM, "s"), ("gap_published", "Gap to published", ORANGE, "D"),
      ("ar_gap_published", "Own-rate rule", PURPLE, "o"), ("fundamentals", "Own-rate rule + controls", GREEN, "^")]
# Own-rate rule in purple: blue is reserved for the reconstructed mean / last value fixed in the other figures.


class TypoMinusFormatter(ticker.ScalarFormatter):
    """Mathtext minus for negative ticks on slides (cmss10 has no U+2212 glyph)."""

    def __call__(self, x, pos=None):
        s = super().__call__(x, pos)
        return "$-$" + s[1:] if s.startswith("-") else s


def save(fig, name, typo_minus=False):
    if typo_minus:
        for ax in fig.axes:
            for axis in (ax.xaxis, ax.yaxis):
                if type(axis.get_major_formatter()) is ticker.ScalarFormatter:
                    axis.set_major_formatter(TypoMinusFormatter(useMathText=False))
    fig.savefig(F / name, metadata=META)
    plt.close(fig)


met = pd.read_csv(T / "metrics.csv")
tgt = pd.read_csv(T / "targets_monthly.csv")
pred = pd.read_csv(T / "predictions.csv")


def rmse(group, model, h=1, period="full"):
    x = met[(met.group == group) & (met.h == h) & (met.period == period) & (met.model == model)]
    if len(x) != 1:
        raise SystemExit(f"expected one metrics row for {group} {model} {h} {period}")
    return float(x.rmse.iloc[0])


# (1) The three monthly targets and their differences ------------------------------------------
def fig_targets(size, name, compact=False):
    d = tgt[tgt.included].copy()
    d["date"] = pd.PeriodIndex(d.month, freq="M").to_timestamp()
    d["off_diff"] = d["mean"] - d.official
    d["last_diff"] = d["last"] - d["mean"]
    fig, axes = plt.subplots(2, 1, figsize=size, sharex=True, height_ratios=[1.35, 1])
    ax = axes[0]
    ax.plot(d.date, d["mean"], color=BLUE, lw=1.3, label="reconstructed mean")
    ax.plot(d.date, d["last"], color=VERM, lw=0.9, ls=(0, (3, 1.5)), label="last record")
    ax.plot(d.date, d.official, color=GREEN, lw=0.9, ls=(0, (1, 1.2)), label="published average")
    if compact:
        ax.set_ylim(top=d[["mean", "last", "official"]].max().max() + 1300)
    ax.set_ylabel("PYG per USD")
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax.legend(loc="upper left", ncol=3, columnspacing=1.0)
    ax = axes[1]
    ax.axhline(0, color=MUTED, lw=0.7)
    ax.plot(d.date, d.last_diff, color=VERM, lw=0.9, label="last record $-$ mean" if compact else "last record $-$ reconstructed mean")
    ax.plot(d.date, d.off_diff, color=GREEN, lw=1.1, label="mean $-$ published" if compact else "reconstructed mean $-$ published average")
    ax.set_ylabel("PYG per USD")
    ax.legend(loc="upper left", ncol=2)
    if compact:
        ax.yaxis.set_major_locator(ticker.MultipleLocator(250))   # keeps a negative tick on the short panel
    lo = min(d.last_diff.min(), d.off_diff.min())
    hi = max(d.last_diff.max(), d.off_diff.max())
    ax.set_ylim(lo - 20, hi + (300 if compact else 110))
    o0 = pd.Timestamp("2019-01-01")
    for a in axes:
        a.axvspan(o0, pd.Timestamp("2026-07-01"), color="#F2F2F2", lw=0, zorder=0)
    save(fig, name, typo_minus=compact)


# (2) RMSE relative to no change, h = 1, by target ----------------------------------------------
def fig_ratios(size, name, compact=False):
    fig, ax = plt.subplots(figsize=size)
    ys = np.arange(len(TARGETS))[::-1]
    for (m, lab, col, mk), off in zip(MAIN, (0.18, 0.0, -0.18)):
        v = [rmse(g, m) / rmse(g, "rw") for g, _ in TARGETS]
        ax.scatter(v, ys + off, color=col, marker=mk, s=34 if compact else 28, zorder=3, label=lab,
                   edgecolor="white", linewidth=0.6)
    ax.axvline(1, color=INK, lw=0.8, ls=(0, (4, 3)))
    ax.set_yticks(ys)
    ax.set_yticklabels([t.replace(" ", "\n") if compact else t for _, t in TARGETS])
    ax.set_xlabel("RMSE relative to no change" + ("" if compact else " (dashed: equal)"))
    ax.set_xlim(0.6, 1.1)
    ax.set_ylim(-0.5, len(TARGETS) - 0.5)
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2 if compact else 3, handletextpad=0.2,
              columnspacing=0.9)
    save(fig, name, typo_minus=compact)


# (3) Availability exercise: RMSE relative to no change by horizon -------------------------------
def fig_horizon(size, name, compact=False):
    fig, ax = plt.subplots(figsize=size)
    hs = [1, 4, 5, 12]
    xs = np.arange(len(hs))
    for m, lab, col, mk in AV:
        v = [rmse("availability", m, h) / rmse("availability", "rw", h) for h in hs]
        ax.plot(xs, v, color=col, marker=mk, ms=5, lw=1.2, label=lab, markeredgecolor="white", markeredgewidth=0.5)
    ax.axhline(1, color=INK, lw=0.8, ls=(0, (4, 3)))
    ax.set_xticks(xs)
    ax.set_xticklabels([str(h) for h in hs])
    ax.set_xlabel("horizon (months)")
    ax.set_ylabel("RMSE relative to no change")
    if compact:
        ax.yaxis.set_major_locator(ticker.MultipleLocator(0.05))
    ax.grid(axis="x", visible=False)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, handletextpad=0.4,
              columnspacing=0.8 if compact else 1.0, fontsize=8 if compact else None)
    save(fig, name, typo_minus=compact)


# (4) Cumulative squared-error gain of last value fixed over no change, h = 1 ----------------------
def fig_cumloss(size, name, compact=False):
    fig, ax = plt.subplots(figsize=size)
    for g, lab, col, ls in [("mean_reconstructed", "reconstructed mean", BLUE, "-"),
                            ("official_average", "published average", GREEN, (0, (4, 2)))]:
        p = pred[(pred.group == g) & (pred.h == 1)]
        e = {m: p[p.model == m].set_index("origin") for m in ("rw", "gap")}
        if not e["rw"].index.equals(e["gap"].index):
            raise SystemExit(f"paired origins differ for {g}")
        se = {m: (x.observed - x.pred_level) ** 2 for m, x in e.items()}
        c = (se["rw"] - se["gap"]).cumsum() / 1e3
        dates = pd.PeriodIndex(c.index, freq="M").to_timestamp()
        ax.plot(dates, c.values, color=col, lw=1.3, ls=ls, label=lab)
    ax.axhline(0, color=MUTED, lw=0.7)
    ax.axvline(pd.Timestamp("2023-01-01"), color=MUTED, lw=0.6, ls=(0, (1, 2)))
    ax.set_ylabel("cumulative gain (thousands)")
    ax.legend(loc="upper left")
    save(fig, name, typo_minus=compact)


fig_targets((FULL, 3.6), "fig_targets.pdf")
fig_ratios((HALF, 2.3), "fig_ratios.pdf")
fig_horizon((HALF, 2.9), "fig_horizon.pdf")
fig_cumloss((HALF, 2.4), "fig_cumloss.pdf")
SLIDE_RC = {"font.family": "sans-serif", "font.sans-serif": ["cmss10", "DejaVu Sans"],
            "mathtext.fontset": "stixsans", "axes.unicode_minus": False, "axes.formatter.use_mathtext": False,
            "font.size": 10, "axes.labelsize": 10, "axes.titlesize": 10, "xtick.labelsize": 9,
            "ytick.labelsize": 9, "legend.fontsize": 9}
with plt.rc_context(SLIDE_RC):
    fig_targets((5.4, 2.05), "slides_targets.pdf", compact=True)
    fig_ratios((3.1, 2.05), "slides_ratios.pdf", compact=True)
    fig_horizon((3.1, 2.15), "slides_horizon.pdf", compact=True)
    fig_cumloss((3.1, 2.1), "slides_cumloss.pdf", compact=True)
print(f"wrote figures to {F}")
