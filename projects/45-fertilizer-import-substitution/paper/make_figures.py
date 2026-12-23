#!/usr/bin/env python3
"""Draw paper/figures/*.pdf (vector) from the published aggregate CSVs in results/.

Usage: python3 paper/make_figures.py [results_dir]
Note figures (fig_*.pdf) and compact slide figures (slides_*.pdf) are drawn at their printed size.
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("pdf")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib import ticker  # noqa: E402

here = Path(__file__).resolve().parent
T = Path(sys.argv[1]) if len(sys.argv) > 1 else here.parent / "results"
F = here / "figures"
F.mkdir(exist_ok=True)

# Common style (paper/style/pub.mplstyle): Computer Modern, 9 pt, Okabe-Ito colour-blind-safe palette.
# FULL is the text width of the note (6.5 in), HALF the width of single-panel figures; LaTeX includes
# them without scaling.
plt.style.use(here / "style" / "pub.mplstyle")
BLUE, VERM, GREEN, SKY = "#0072B2", "#D55E00", "#009E73", "#56B4E9"
ORANGE, PURPLE, YELLOW = "#E69F00", "#CC79A7", "#F0E442"
INK, MUTED, GRID = "#1A1A1A", "#666666", "#E6E6E6"
FULL, HALF = 6.5, 4.6
META = {"CreationDate": None, "Creator": None, "Producer": None}
PRODUCTS = [(310210, "Urea"), (310420, "Potassium chloride"), (310530, "DAP")]
SHORT = {310210: "Urea", 310420: "KCl", 310530: "DAP"}


class TypoMinusFormatter(ticker.ScalarFormatter):
    """Write the minus of negative ticks as a mathtext minus ($-$): the slide font (cmss10) has no
    U+2212 glyph and the ASCII hyphen is too short."""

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


def read(name):
    return pd.read_csv(T / name, keep_default_na=False)


def flt(s):
    return pd.to_numeric(s.replace("", float("nan")))


sop = read("soporte.csv")
sop = sop[sop.poblacion == "IC04"].astype({"hs6": int, "anio": int})
ep = read("episodios.csv").astype({"hs6": int, "anio": int})
cs = read("candidatos_sensibilidades.csv").astype({"hs6": int, "anio": int})
cs["R"] = flt(cs.sustitucion)


# (1) Annual IC04 kilograms by origin -----------------------------------------------------------
def fig_volumes(size, name, compact=False):
    a = read("anual_origen.csv")
    a = a[a.poblacion == "IC04"].astype({"hs6": int, "anio": int})
    a["kt"] = a.kg.astype(float) / 1e6  # thousand tonnes
    years = sorted(sop.anio.unique())
    fig, axes = plt.subplots(1, 3, figsize=size)
    for ax, (hs, title) in zip(axes, PRODUCTS):
        x = a[a.hs6 == hs]
        adm = {r.anio: str(r.admisible) == "True" for r in sop[sop.hs6 == hs].itertuples()}
        # Origins named in the text get their own colour (same colour in every panel); the rest are grey.
        named = [("Russia", "RU", VERM), ("United States", "US", GREEN), ("Bolivia", "BO", ORANGE),
                 ("Canada", "CA", PURPLE), ("Belarus", "BY", "#555555"), ("China", "CN", YELLOW)]
        groups = [(lab, x.origen == c, col) for lab, c, col in named]
        groups.append(("other origins", ~x.origen.isin([c for _, c, _ in named]), "#C4C4C4"))
        bottom = pd.Series(0.0, index=years)
        for lab, mask, col in groups:
            v = x[mask].groupby("anio").kt.sum().reindex(years, fill_value=0.0)
            v[[y for y in years if not adm[y]]] = 0.0  # blocked product-years are not shown
            ax.bar(years, v, bottom=bottom, color=col, width=0.72, label=lab, edgecolor="white", linewidth=0.4)
            bottom += v
        top = bottom.max()
        for y in years:
            if not adm[y]:
                ax.text(y, 0.03 * top, "blocked", rotation=90, ha="center", va="bottom",
                        fontsize=7.5 if not compact else 8, color=MUTED)
        for r in ep[ep.hs6 == hs].itertuples():
            ax.plot(r.anio, bottom[r.anio] + 0.05 * top, marker="v", ms=4.5, color=INK, ls="none",
                    label="episode year" if hs == 310530 and r.anio == 2018 else None)
        ax.set_ylim(0, top * 1.14)
        ax.set_title(SHORT[hs] if compact else title)
        ax.set_xticks([2015, 2018, 2021, 2024])
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("Thousand tonnes" if compact else "Thousand tonnes (IC04)")
    h, lab = [], []
    for ax in axes:
        for hh, ll in zip(*ax.get_legend_handles_labels()):
            if ll not in lab:
                h.append(hh)
                lab.append(ll)
    fig.legend(h, lab, loc="outside upper center", ncol=4, handletextpad=0.4,
               columnspacing=1.0)
    save(fig, name, typo_minus=compact)


# (2) R by candidate: main rule, one-year reference, IC04+IC09 ----------------------------------
XMAX = 4.0  # right edge of the ratio axis; larger ratios are drawn as labelled arrows


def fig_ratios(size, name, compact=False):
    # Blue/black/grey with distinct shapes: the origin colours of the volume figure (vermilion = Russia,
    # green = United States) are not reused for variants; blue is the main rule, as in the horizon figure.
    variants = [("principal", "main rule", BLUE, "o"), ("referencia_1anio", "one-year reference", INK, "s"),
                ("poblacion_IC04_IC09", "IC04+IC09", "#8C8C8C", "D")]
    sel = cs[cs.variante.isin([v for v, *_ in variants]) & (cs.episodio.astype(str) == "True")]
    keys = sorted({(r.hs6, r.anio) for r in sel.itertuples()}, key=lambda k: (k[0], k[1]))
    fig, ax = plt.subplots(figsize=size)
    off = {"principal": -0.24, "referencia_1anio": 0.0, "poblacion_IC04_IC09": 0.24}
    for v, lab, col, mk in variants:
        d = cs[cs.variante == v]
        for i, (hs, y) in enumerate(keys):
            r = d[(d.hs6 == hs) & (d.anio == y)]
            if len(r) != 1 or pd.isna(r.R.iloc[0]):
                continue
            is_ep = str(r.episodio.iloc[0]) == "True"
            if r.R.iloc[0] > XMAX:  # beyond the axis: flagged with a labelled arrow, never dropped silently
                ax.annotate(f"$R={r.R.iloc[0]:.3f}$", xy=(XMAX, i + off[v]), xytext=(XMAX - 0.45, i + off[v]),
                            ha="right", va="center", fontsize=7 if not compact else 8, color=col,
                            arrowprops=dict(arrowstyle="-|>", color=col, lw=0.9, shrinkA=1, shrinkB=0),
                            annotation_clip=False)
                continue
            ax.scatter(r.R.iloc[0], i + off[v], s=34 if compact else 26, marker=mk, color=col if is_ep else "white",
                       edgecolor=col, linewidth=1.1, zorder=3, label=lab if (is_ep and i == 2) else None)
    ax.axvline(0, color=MUTED, lw=0.8)
    ax.axvline(1, color=INK, lw=0.8, ls=(0, (4, 3)))
    if not compact:
        ax.text(1.04, -0.75, "$R=1$: full offset", fontsize=8, color=INK, va="center")
    ax.set_yticks(range(len(keys)))
    names = SHORT if compact else dict(PRODUCTS)
    ax.set_yticklabels([f"{names[hs]} {y}" for hs, y in keys])
    ax.set_ylim(len(keys) - 0.5, -0.6 if compact else -1.1)
    ax.set_xlim(-0.6, XMAX)
    ax.set_xticks([0, 1, 2, 3, 4])
    # On the slide the R = 1 line is labelled in the axis title, away from the markers.
    ax.set_xlabel("$R=G/D$ (dashed: $R=1$, full offset)" if compact else "substitution ratio $R=G/D$")
    ax.grid(axis="y", visible=False)
    ax.scatter([], [], s=34 if compact else 26, marker="o", color="white", edgecolor=MUTED, linewidth=1.1,
               label="hollow: not an episode")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, handletextpad=0.3, columnspacing=1.0)
    save(fig, name, typo_minus=compact)


# (3) R in 2022 (episodes) and 2023 (main rule; not episodes) ---------------------------------
def fig_horizon(size, name, compact=False):
    d = cs[cs.variante == "principal"]
    fig, ax = plt.subplots(figsize=size)
    w = 0.36
    # Both years are the main rule (blue, as in the ratio figure); the lighter blue marks the later year.
    for j, (y, lab, col) in enumerate([(2022, "2022 (episode)", BLUE), (2023, "2023 (below share threshold)", SKY)]):
        vals = [float(d[(d.hs6 == hs) & (d.anio == y)].R.iloc[0]) for hs, _ in PRODUCTS]
        xs = [k + (j - 0.5) * (w + 0.03) for k in range(len(PRODUCTS))]
        ax.bar(xs, vals, width=w, color=col, label=lab if not compact else str(y), edgecolor="white", linewidth=0.6)
    ax.axhline(1, color=INK, lw=0.8, ls=(0, (4, 3)))
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.set_xticks(range(len(PRODUCTS)))
    ax.set_xticklabels([SHORT[hs] if compact else t for hs, t in PRODUCTS])
    ax.set_ylabel("$R=G/D$")
    ax.set_ylim(0, 1.8)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
    save(fig, name, typo_minus=compact)


# (4) Regional comparison: change by country, and the two slopes with the range of the false dates ----------
def fig_region(size, name, compact=False):
    c = read("region/countries.csv")
    c["ch"] = 100 * c.change_total.astype(float)
    names = {"PRY": "Paraguay", "ARG": "Argentina", "CHL": "Chile", "COL": "Colombia", "GTM": "Guatemala", "MEX": "Mexico",
             "PAN": "Panama", "DOM": "Dominican Rep.", "BRA": "Brazil", "SLV": "El Salvador"}
    d = c[c.area.isin(names)].sort_values("ch")
    e = read("region/estimates.csv")
    e = e[e["sample"] == "main"].set_index("outcome")
    fig, (a, b) = plt.subplots(1, 2, figsize=size, gridspec_kw={"width_ratios": [1, 1.15]})
    a.barh(range(len(d)), d.ch, color=[BLUE if i == "PRY" else "#B0B0B0" for i in d.area], height=0.7)
    a.set_yticks(range(len(d)))
    a.set_yticklabels([names[i] for i in d.area])
    a.invert_yaxis()
    a.axvline(0, color=INK, lw=0.8)
    a.set_xlim(-32, 24)
    a.set_xticks([-30, -20, -10, 0, 10, 20])
    a.set_xlabel("Change in total purchases (%)")
    a.set_title("By country")
    a.grid(axis="y", visible=False)
    for i, (o, lab) in enumerate([("total", "Total\npurchases"), ("supplier", "From Russia\nand Belarus")]):
        v = {k: 100 * float(e.loc[o, k]) for k in ("b", "lo", "hi", "false_min", "false_max")}
        b.barh(i, v["false_max"] - v["false_min"], left=v["false_min"], height=0.42, color="#D9D9D9",
               label="range of the false dates" if i == 0 else None)
        b.errorbar(v["b"], i, xerr=[[v["b"] - v["lo"]], [v["hi"] - v["b"]]], fmt="o", ms=5, color=BLUE, capsize=3, lw=1.3,
                   label="2022, with 95% interval" if i == 0 else None)
    b.set_yticks([0, 1])
    b.set_yticklabels(["Total\npurchases", "From Russia\nand Belarus"])
    b.set_ylim(1.6, -0.6)
    b.set_xlim(-70, 40)
    b.axvline(0, color=INK, lw=0.8)
    b.set_xlabel("Full minus no dependence (points)" if compact else "Fully against not dependent (points)")
    b.set_title("By supplier dependence" if compact else "By dependence on Russia and Belarus")
    b.grid(axis="y", visible=False)
    h, lab = b.get_legend_handles_labels()
    if not compact:  # the slide explains the marks in its source line
        fig.legend(h, lab, loc="outside lower right", ncol=2, handletextpad=0.5, columnspacing=1.2)
    save(fig, name, typo_minus=compact)


fig_volumes((FULL, 2.7), "fig_volumes.pdf")
fig_ratios((HALF, 3.0), "fig_ratios.pdf")
fig_horizon((HALF, 2.3), "fig_horizon.pdf")
fig_region((FULL, 2.55), "fig_region.pdf")
# Slides: sans-serif type (Computer Modern Sans, as Beamer's text), larger size, compact labels.
SLIDE_RC = {"font.family": "sans-serif", "font.sans-serif": ["cmss10", "DejaVu Sans"],
            "mathtext.fontset": "stixsans", "axes.unicode_minus": False, "axes.formatter.use_mathtext": False,
            "font.size": 10, "axes.labelsize": 10, "axes.titlesize": 10, "xtick.labelsize": 9,
            "ytick.labelsize": 9, "legend.fontsize": 9}
with plt.rc_context(SLIDE_RC):
    fig_volumes((5.4, 2.12), "slides_volumes.pdf", compact=True)
    # Wider and with 11 pt type: the ratio chart is the content of its slide.
    with plt.rc_context({"font.size": 11, "axes.labelsize": 11, "xtick.labelsize": 11,
                         "ytick.labelsize": 11, "legend.fontsize": 10.5}):
        fig_ratios((3.45, 2.6), "slides_ratios.pdf", compact=True)
    fig_horizon((2.7, 2.2), "slides_horizon.pdf", compact=True)
    fig_region((5.4, 1.95), "slides_region.pdf", compact=True)
print(f"wrote figures to {F}")
