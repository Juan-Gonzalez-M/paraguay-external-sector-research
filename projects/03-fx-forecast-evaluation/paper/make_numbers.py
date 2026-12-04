#!/usr/bin/env python3
"""Write paper/numbers.tex (LaTeX macros) from the published results in results/.

Usage: python3 paper/make_numbers.py [results_dir]
Every reported number in note.tex and slides.tex is a macro defined here (table bodies included).
The script reads results/ only, never results/_runs/, and fails if a looked-up row is missing or
not unique, or if a published value contradicts a statement the note makes in words.
Design constants (bootstrap draws, block lengths, minimum training rows, gap rule) are read from the
pipeline code, so the note cannot drift from what was run.
"""
import json
import sys
from pathlib import Path

import pandas as pd

here = Path(__file__).resolve().parent
T = Path(sys.argv[1]) if len(sys.argv) > 1 else here.parent / "results"
sys.dont_write_bytecode = True  # read-only use of code/: leave no __pycache__ there
sys.path.insert(0, str(here.parent / "code"))
import build_targets as bt  # noqa: E402
import forecast as fc  # noqa: E402
import metrics as mt  # noqa: E402

out = []
MONTH = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
         "October", "November", "December"]
WORD = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight",
        9: "nine", 10: "ten", 11: "eleven", 12: "twelve"}
TARGETS = [("mean_reconstructed", "M", "Reconstructed mean"), ("last_record", "L", "Last record"),
           ("official_average", "O", "Published average")]
MAIN_MODELS = ["rw", "ar", "full", "gap"]
MAIN_NAME = {"rw": "No change", "ar": "AR", "full": "With controls", "gap": "Last value fixed"}
AV_MODELS = ["rw", "ar", "gap_published", "ar_gap_published", "fundamentals"]
AV_NAME = {"rw": "No change", "ar": "AR on last record", "gap_published": "Gap to published",
           "ar_gap_published": "Own-rate rule", "fundamentals": "Own-rate rule + controls"}
PERIOD_NAME = {"full": "Full sample", "2019_2022": "2019--2022", "2023_2026": "2023--2026"}


def mac(name, value):
    if not name.isalpha():
        raise SystemExit(f"bad macro name {name}")
    out.append(f"\\newcommand{{\\{name}}}{{{value}}}")


def num(x, d=2, sign=False):
    v = float(x)
    s = f"{abs(v):,.{d}f}".replace(",", "{,}")
    if v < 0 and float(f"{abs(v):.{d}f}") != 0:
        return "\\ensuremath{-}" + s
    return ("+" + s) if (sign and v > 0) else s


def month(s, short=False):
    y, m = s.split("-")
    return f"{MONTH[int(m) - 1][:3] if short else MONTH[int(m) - 1]} {y}"


def read(name):
    return pd.read_csv(T / name)


def one(df, **kw):
    x = df
    for k, v in kw.items():
        x = x[x[k] == v]
    if len(x) != 1:
        raise SystemExit(f"expected one row for {kw}, got {len(x)}")
    return x.iloc[0]


def check(cond, msg):
    if not cond:
        raise SystemExit("the note's wording is contradicted by results/: " + msg)


met = read("metrics.csv")
inf = read("inference.csv")
ovr = read("official_vs_reconstructed.csv")
cov = read("coverage.csv")
tgt = read("targets_monthly.csv")
exc = read("origins_excluded.csv")
par = json.loads((T / "PARITY.json").read_text())


def rmse(group, model, h=1, period="full"):
    return float(one(met, group=group, h=h, period=period, model=model).rmse)


# ------------------------------------------------------------------ design and data
full1 = met[(met.h == 1) & (met.period == "full")]
check(full1.n.nunique() == 1, "the h = 1 comparisons share one set of origins")
r0 = full1.iloc[0]
mac("NOrig", int(r0.n))
mac("OrigFirst", month(r0.first_origin))
mac("OrigLast", month(r0.last_origin))
mac("OrigFirstShort", month(r0.first_origin, True))
mac("OrigLastShort", month(r0.last_origin, True))
for p in ("2019_2022", "2023_2026"):
    n = met[(met.h == 1) & (met.period == p) & (met.group != "availability")].n
    check(n.nunique() == 1, f"subperiod {p} has one count")
mac("NOrigA", int(one(met, group="last_record", h=1, period="2019_2022", model="rw").n))
mac("NOrigB", int(one(met, group="last_record", h=1, period="2023_2026", model="rw").n))
daily = one(cov, series="tcn_referencial_venta_daily")
mac("NDaily", f"{int(daily.n_valid):,}".replace(",", "{,}"))
mac("DailyFirst", month(daily["first"][:7]))
mac("DailyLast", month(daily["last"][:7]))
mac("NMonths", int(tgt.included.sum()))
mac("NMonthsExcl", int((~tgt.included).sum()))
check(set(tgt[~tgt.included].reason) == {"edge_month_of_daily_span"},
      "the only excluded months are the edge months of the daily span")
mac("MaxGapDays", bt.MAX_GAP_DAYS)
mac("MinTrain", fc.MIN_TRAIN)
mac("NBoot", f"{mt.N_BOOT:,}".replace(",", "{,}"))
check(tuple(mt.BLOCKS) == (3, 6, 12), "block lengths 3, 6 and 12")
mac("Blocks", ", ".join(str(b) for b in mt.BLOCKS[:-1]) + f" and {mt.BLOCKS[-1]}")
hs = sorted(met[met.group == "availability"].h.unique())
check(hs == [1, 4, 5, 12], "availability horizons 1, 4, 5 and 12")
mac("LongH", "4, 5 and 12")
for h in (4, 5, 12):
    n = int(one(met, group="availability", h=h, period="full", model="rw").n)
    ne = int(((exc.group == "availability") & (exc.h == h) & (exc.model == "all")).sum())
    check(n + ne == int(r0.n), f"availability h = {h}: used + excluded origins = all origins")
    mac(f"NAv{WORD[h].capitalize()}", n)
    mac(f"NExcl{WORD[h].capitalize()}", ne)

# ------------------------------------------------------------------ headline (h = 1, full sample)
MKEY = {"rw": "Rw", "ar": "Ar", "full": "Ctrl", "gap": "Gap"}
for g, k, _ in TARGETS:
    for m in MAIN_MODELS:
        mac(f"Rmse{k}{MKEY[m]}", num(rmse(g, m)))  # e.g. \RmseMRw, \RmseMGap
for g, k, _ in TARGETS:
    for p in ("full", "2019_2022", "2023_2026"):
        r = {m: rmse(g, m, period=p) for m in MAIN_MODELS}
        if g == "mean_reconstructed":
            check(min(r, key=r.get) == "gap", f"last value fixed has the lowest RMSE for M ({p})")
        if g == "last_record":
            check(abs(r["gap"] - r["rw"]) < 1e-9, "for L, last value fixed and no change coincide")
check(rmse("official_average", "gap") == min(rmse("official_average", m) for m in MAIN_MODELS),
      "last value fixed has the lowest RMSE for O in the full sample")
ratio_m = rmse("mean_reconstructed", "gap") / rmse("mean_reconstructed", "rw")
ratio_o = rmse("official_average", "gap") / rmse("official_average", "rw")
check(ratio_o > ratio_m, "the gain for the published average is smaller than for the reconstructed mean")
mac("RatioMGap", num(ratio_m))
mac("RatioOGap", num(ratio_o))


def inf_row(group, alt, h=1, period="full"):
    return one(inf, group=group, h=h, period=period, alternative=alt)


im = inf_row("mean_reconstructed", "rw")
check(all(im[f"block{b}_hi"] < 0 for b in mt.BLOCKS), "M: every block interval for gap vs no change excludes zero")
for a in ("ar", "full"):
    check(all(inf_row("mean_reconstructed", a)[f"block{b}_hi"] < 0 for b in mt.BLOCKS),
          f"M: every block interval for gap vs {a} excludes zero")
for p in ("2019_2022", "2023_2026"):
    check(inf_row("mean_reconstructed", "rw", period=p)["block6_hi"] < 0, f"M: gap vs no change, {p}")
io = inf_row("official_average", "rw")
check(all(io[f"block{b}_lo"] < 0 < io[f"block{b}_hi"] for b in mt.BLOCKS),
      "O: the full-sample block intervals for gap vs no change include zero")
check(inf_row("official_average", "rw", period="2023_2026")["block6_hi"] < 0,
      "O: in 2023-2026 the block-6 interval for gap vs no change excludes zero")
for a in ("ar", "full"):
    x = inf_row("last_record", a)
    check(all(x[f"block{b}_lo"] < 0 < x[f"block{b}_hi"] for b in mt.BLOCKS), f"L: intervals for {a} include zero")
mac("DMMGapRw", num(im.dm_hac_stat))

# ------------------------------------------------------------------ availability exercise
for h in (4, 5, 12):
    rw = rmse("availability", "rw", h)
    check(all(rmse("availability", m, h) > rw for m in AV_MODELS if m != "rw"),
          f"availability h = {h}: no alternative has lower full-sample RMSE than no change")
av1 = {m: rmse("availability", m) for m in AV_MODELS}
check(min(av1, key=av1.get) == "ar_gap_published", "availability h = 1: the own-rate rule is lowest in total")
check(rmse("availability", "ar_gap_published", period="2023_2026") > rmse("availability", "rw", period="2023_2026"),
      "availability h = 1, 2023-2026: the own-rate rule does not beat no change")
check(rmse("availability", "ar_gap_published", period="2019_2022") < rmse("availability", "rw", period="2019_2022"),
      "availability h = 1, 2019-2022: the own-rate rule beats no change")
check(abs(rmse("availability", "rw") - rmse("official_average", "gap")) < 1e-9,
      "availability no change = last daily record held fixed for the published average")
mac("AvRw", num(av1["rw"]))
mac("AvOwn", num(av1["ar_gap_published"]))
mac("AvRwB", num(rmse("availability", "rw", period="2023_2026")))
mac("AvOwnB", num(rmse("availability", "ar_gap_published", period="2023_2026")))
sub_long = [(h, p) for h in (4, 5, 12) for p in ("2019_2022",)
            if any(rmse("availability", m, h, p) < rmse("availability", "rw", h, p) for m in AV_MODELS if m != "rw")]
check(len(sub_long) == 3, "in 2019-2022 some alternative beats no change at every long horizon")

check(rmse("official_average", "gap", period="2023_2026") / rmse("official_average", "rw", period="2023_2026")
      < rmse("official_average", "gap", period="2019_2022") / rmse("official_average", "rw", period="2019_2022"),
      "O: the gain of last value fixed is larger in 2023-2026 than in 2019-2022")
for h in (4, 5, 12):
    check(all(rmse("availability", m, h, "2023_2026") > rmse("availability", "rw", h, "2023_2026")
              for m in AV_MODELS if m != "rw"), f"availability h = {h}, 2023-2026: no alternative beats no change")
    check(all(r.block6_lo < 0 < r.block6_hi for r in inf[(inf.group == "availability") & (inf.h == h)
                                                          & (inf.period == "full")].itertuples()),
          f"availability h = {h}: full-sample block-6 intervals include zero")
fs = inf[(inf.period == "full") & inf.mse_diff_mean.ne(0)]
away = fs[fs.apply(lambda r: all(r[f"block{b}_hi"] < 0 or r[f"block{b}_lo"] > 0 for b in mt.BLOCKS), axis=1)]
check(set(away.group) == {"mean_reconstructed"},
      "in the full sample only reconstructed-mean comparisons are away from zero at every block length")

ob = {p: inf_row("official_average", "rw", period=p) for p in ("2019_2022", "2023_2026")}
check(-ob["2023_2026"].mse_diff_mean * ob["2023_2026"].n > -ob["2019_2022"].mse_diff_mean * ob["2019_2022"].n > 0,
      "O: most of the cumulative gain of last value fixed came in 2023-2026")

# ------------------------------------------------------------------ table bodies
rows = []
for p in ("full", "2019_2022", "2023_2026"):
    n = int(one(met, group="last_record", h=1, period=p, model="rw").n)
    rows.append(f"\\multicolumn{{6}}{{l}}{{\\emph{{{PERIOD_NAME[p]}, {n} origins}}}} \\\\")
    for g, _, name in TARGETS:
        r = {m: rmse(g, m, period=p) for m in MAIN_MODELS}
        best = min(r.values())
        cells = [(f"\\textbf{{{num(v)}}}" if abs(v - best) < 1e-9 else num(v)) for v in r.values()]
        rows.append(f"\\quad {name} & " + " & ".join(cells) + f" & {num(r['gap'] / r['rw'])} \\\\")
    if p != "2023_2026":
        rows.append("\\addlinespace")
mac("TabRmseRows", "\n".join(rows))

rows = []
for g, _, name in TARGETS:
    for a in ("rw", "ar", "full"):
        x = inf_row(g, a)
        lab = f"{name} & {MAIN_NAME[a]}" if a == "rw" else f" & {MAIN_NAME[a]}"
        if g == "last_record" and a == "rw":
            rows.append(f"{lab} & \\multicolumn{{4}}{{c}}{{identical forecasts}} \\\\")
            continue
        rows.append(f"{lab} & {num(x.mse_diff_mean, 0)} & [{num(x.block6_lo, 0)}, {num(x.block6_hi, 0)}] & "
                    f"[{num(x.block12_lo, 0)}, {num(x.block12_hi, 0)}] & {num(x.dm_hac_stat)} \\\\")
    if g != "official_average":
        rows.append("\\addlinespace")
mac("TabInfRows", "\n".join(rows))

rows = []
for h in (1, 4, 5, 12):
    r = {m: rmse("availability", m, h) for m in AV_MODELS}
    best = min(r.values())
    n = int(one(met, group="availability", h=h, period="full", model="rw").n)
    cells = [(f"\\textbf{{{num(v)}}}" if abs(v - best) < 1e-9 else num(v)) for v in r.values()]
    rows.append(f"{h} & {n} & " + " & ".join(cells) + " \\\\")
mac("TabAvRows", "\n".join(rows))

rows = []
for h in (1, 4, 5, 12):
    for p in ("2019_2022", "2023_2026"):
        r = {m: rmse("availability", m, h, p) for m in AV_MODELS}
        best = min(r.values())
        n = int(one(met, group="availability", h=h, period=p, model="rw").n)
        cells = [(f"\\textbf{{{num(v)}}}" if abs(v - best) < 1e-9 else num(v)) for v in r.values()]
        rows.append(f"{h} & {PERIOD_NAME[p]} & {n} & " + " & ".join(cells) + " \\\\")
    if h != 12:
        rows.append("\\addlinespace")
mac("TabAvSubRows", "\n".join(rows))

def av_block(h):
    """Shortest block length of at least the horizon (6 for h <= 5, 12 for h = 12)."""
    return min(b for b in mt.BLOCKS if b >= max(h, 6))


rows = []
for h in (1, 4, 5, 12):
    b = av_block(h)
    for j, a in enumerate(AV_MODELS[1:]):
        x = one(inf, group="availability", h=h, period="full", alternative=a)
        check(x[f"block{b}_lo"] < 0 < x[f"block{b}_hi"], f"availability h = {h}: block-{b} interval includes zero")
        rows.append(f"{h if j == 0 else ''} & {AV_NAME[a]} & {num(x.mse_diff_mean, 0)} & "
                    f"[{num(x[f'block{b}_lo'], 0)}, {num(x[f'block{b}_hi'], 0)}] & {num(x.dm_hac_stat)} \\\\")
    if h != 12:
        rows.append("\\addlinespace")
mac("TabAvInfRows", "\n".join(rows))
check([av_block(h) for h in (1, 4, 5, 12)] == [6, 6, 6, 12], "availability intervals: block 6 up to h = 5, 12 at h = 12")

rows = []
for g, _, name in TARGETS:
    for p in ("full", "2019_2022", "2023_2026"):
        x = inf_row(g, "rw", period=p)
        if g == "last_record":
            continue
        rows.append(f"{name if p == 'full' else ''} & {PERIOD_NAME[p]} & {int(x.n)} & {num(x.mse_diff_mean, 0)} & "
                    + " & ".join(f"[{num(x[f'block{b}_lo'], 0)}, {num(x[f'block{b}_hi'], 0)}]" for b in mt.BLOCKS)
                    + " \\\\")
    if g == "mean_reconstructed":
        rows.append("\\addlinespace")
mac("TabBlocksRows", "\n".join(rows))

SNAME = {"all_months": "All months", "2012-09_2018-12": "Sep 2012 -- Dec 2018",
         "2019-01_2022-12": "Jan 2019 -- Dec 2022", "2023-01_2026-07": "Jan 2023 -- Jul 2026"}
rows = []
for r in ovr.itertuples():
    rows.append(f"{SNAME[r.sample]} & {int(r.n)} & {num(r.mean_diff)} & {num(r.sd_diff)} & "
                f"{num(r.min_diff)} & {num(r.max_diff)} \\\\")
mac("TabOvrRows", "\n".join(rows))
a = one(ovr, sample="all_months")
check(a.min_diff < 0 < a.max_diff, "the reconstructed mean is sometimes above and sometimes below the published one")
mac("OvrMeanAll", num(a.mean_diff))
mac("OvrMaxAbs", num(max(abs(a.min_diff), abs(a.max_diff))))

# ------------------------------------------------------------------ parity with the earlier evaluation
tot = {"PASS_EXACT": 0, "PASS_APPROX": 0}
for v in par["summary"].values():
    for k in tot:
        tot[k] += v.get(k, 0)
check(par["n_fail"] == 0 and par["n_skipped"] == 0, "no parity row failed or was skipped")
check(tot["PASS_EXACT"] + tot["PASS_APPROX"] == par["n_rows"], "parity rows add up")
mac("ParN", par["n_rows"])
mac("ParExact", tot["PASS_EXACT"])
mac("ParApprox", tot["PASS_APPROX"])
tol = par["tolerances"]["T2"]
check("0.5%" in tol, "approximate parity tolerance is 0.5 % of RMSE")
mac("ParTol", "0.5")

# ------------------------------------------------------------------ sensitivity: one more month of publication delay
LAG2 = "availability_lag2"
check(sorted(met[met.group == LAG2].h.unique()) == [1, 4, 5, 12], "lag-2 sensitivity horizons 1, 4, 5 and 12")
for h in (1, 4, 5, 12):
    check(int(one(met, group=LAG2, h=h, period="full", model="rw").n)
          == int(one(met, group="availability", h=h, period="full", model="rw").n), f"lag 2, h = {h}: same origins")
    check(abs(rmse(LAG2, "rw", h) - rmse("availability", "rw", h)) < 1e-9, f"lag 2, h = {h}: same no-change forecast")
av1l = {m: rmse(LAG2, m) for m in AV_MODELS}
check(av1l["ar_gap_published"] > av1l["rw"], "lag 2, h = 1: the own-rate rule no longer beats no change")
check(min(av1l, key=av1l.get) == "rw", "lag 2, h = 1: no alternative beats no change")
for h in (4, 5, 12):
    check(all(rmse(LAG2, m, h) > rmse(LAG2, "rw", h) for m in AV_MODELS if m != "rw"),
          f"lag 2, h = {h}: no alternative has lower full-sample RMSE than no change")
mac("AvOwnLag", num(av1l["ar_gap_published"]))
rows = []
for h in (1, 4, 5, 12):
    r = {m: rmse(LAG2, m, h) for m in AV_MODELS}
    best = min(r.values())
    n = int(one(met, group=LAG2, h=h, period="full", model="rw").n)
    cells = [(f"\\textbf{{{num(v)}}}" if abs(v - best) < 1e-9 else num(v)) for v in r.values()]
    rows.append(f"{h} & {n} & " + " & ".join(cells) + " \\\\")
mac("TabAvLagRows", "\n".join(rows))

# ------------------------------------------------------------------ mean absolute error, availability exercise
def mae(group, model, h=1, period="full"):
    return float(one(met, group=group, h=h, period=period, model=model).mae)


check(all(mae("availability", m, 12) < mae("availability", "rw", 12) for m in AV_MODELS if m != "rw"),
      "availability h = 12: every alternative has a lower MAE than no change (ranking reverses by MAE)")
rows = []
for h in (1, 4, 5, 12):
    r = {m: mae("availability", m, h) for m in AV_MODELS}
    best = min(r.values())
    n = int(one(met, group="availability", h=h, period="full", model="rw").n)
    cells = [(f"\\textbf{{{num(v)}}}" if abs(v - best) < 1e-9 else num(v)) for v in r.values()]
    rows.append(f"{h} & {n} & " + " & ".join(cells) + " \\\\")
mac("TabAvMaeRows", "\n".join(rows))

# last record: the model with controls is marginally better than no change, with intervals that include zero
check(rmse("last_record", "full") < rmse("last_record", "rw"), "L: with controls has slightly lower RMSE")

# ------------------------------------------------------------------ slide tables (shorter)
rows = []
for g, _, name in TARGETS:
    r = {m: rmse(g, m) for m in MAIN_MODELS}
    best = min(r.values())
    cells = [(f"\\textbf{{{num(v)}}}" if abs(v - best) < 1e-9 else num(v)) for v in r.values()]
    rows.append(f"{name} & " + " & ".join(cells) + " \\\\")
mac("TabRmseRowsShort", "\n".join(rows))

# Notice and information cut-offs: every model-generated value is a retrospective forecast for an observed month,
# and the main groups use the published average of the origin month and the controls up to the month before.
pred = pd.read_csv(T / "predictions.csv", dtype=str)
check(pred.observed.astype(float).notna().all(), "every prediction has an observed target")
mac("NPred", f"{len(pred):,}".replace(",", "{,}"))
mac("PredLastTarget", month(max(pred.target_month)))
main = pred[pred.group.isin([g for g, *_ in TARGETS])]
prev = (pd.PeriodIndex(main.origin, freq="M") - 1).astype(str)
check((main.official_info_month == main.origin).all() and (main.controls_info_month == prev).all(),
      "main exercise: published average up to the origin month, controls up to the month before")

with open(here / "numbers.tex", "w") as f:
    f.write("% Generated by paper/make_numbers.py from results/. Do not edit by hand.\n")
    f.write("\n".join(out) + "\n")
print(f"wrote {len(out)} macros to {here / 'numbers.tex'}")
