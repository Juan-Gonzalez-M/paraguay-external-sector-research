#!/usr/bin/env python3
"""Write paper/numbers.tex (LaTeX macros) from the published aggregate CSVs in results/.

Usage: python3 paper/make_numbers.py [results_dir]
Every reported number in note.tex and slides.tex is a macro defined here (table bodies included).
The script reads results/ only, never results/_runs/, and fails if a looked-up row is missing or
not unique, or if a published value contradicts a statement the note makes in words.
"""
import json, math
import sys
from pathlib import Path

import pandas as pd

here = Path(__file__).resolve().parent
T = Path(sys.argv[1]) if len(sys.argv) > 1 else here.parent / "results"
out = []

PROD = {310210: "U", 310420: "K", 310530: "D"}
PNAME = {310210: "Urea", 310420: "Potassium chloride", 310530: "DAP"}
SNAME = {310210: "Urea", 310420: "KCl", 310530: "DAP"}  # slides
YEAR = {2015: "Fifteen", 2016: "Sixteen", 2017: "Seventeen", 2018: "Eighteen", 2019: "Nineteen",
        2020: "Twenty", 2021: "TwentyOne", 2022: "TwentyTwo", 2023: "TwentyThree", 2024: "TwentyFour"}
# Country of origin: ISO alpha-2 code (results/) -> short English name used in the text.
COUNTRY = {"RU": "Russia", "US": "United States", "BR": "Brazil", "BO": "Bolivia", "CN": "China",
           "CA": "Canada", "BY": "Belarus", "OM": "Oman", "MA": "Morocco", "IL": "Israel", "DE": "Germany",
           "ID": "Indonesia", "LT": "Lithuania"}
WORD = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight"}

WORDS_REG = {8: "eight", 9: "nine", 10: "ten", 11: "eleven"}


def read(name):
    return pd.read_csv(T / name, keep_default_na=False)


def one(df, **kw):
    x = df
    for k, v in kw.items():
        x = x[x[k] == v]
    if len(x) != 1:
        raise SystemExit(f"expected one row for {kw}, got {len(x)}")
    return x.iloc[0]


# Values withheld by src/suprimir.py (they would show, or give back by difference, the kg or fob of a
# single declaration row) are empty in results/ and print as WITHHELD.
WITHHELD = "n.p."


def withheld(x):
    return str(x) == "" or (isinstance(x, float) and x != x)


def num(x, d=3, sign=False):
    if withheld(x):
        return WITHHELD
    v = float(x)
    s = f"{abs(v):.{d}f}"
    if v < 0 and float(s) != 0:
        return "\\ensuremath{-}" + s
    return ("+" + s) if (sign and v > 0) else s


def pct(x, d=2, sign=False):
    return WITHHELD if withheld(x) else num(100 * float(x), d, sign)


def pct_abs(x, d=2):
    """Absolute percentage, for text that carries the sign in the verb ("fell by", "rose by")."""
    return num(abs(100 * float(x)), d)


def kt(kg, d=1):
    """Kilograms -> thousand tonnes."""
    return num(float(kg) / 1e6, d)


def thousands(n):
    return f"{int(n):,}".replace(",", "{,}")


def mac(name, value):
    if not name.isalpha():
        raise SystemExit(f"bad macro name {name}")
    out.append(f"\\newcommand{{\\{name}}}{{{value}}}")


def country(code):
    if code not in COUNTRY:
        raise SystemExit(f"no English name for origin code {code}")
    return COUNTRY[code]


def b(x):
    return str(x) == "True"


# ------------------------------------------------------------------ data and support
sop = read("soporte.csv")
sop["anio"] = sop.anio.astype(int)
sop["hs6"] = sop.hs6.astype(int)
ic = sop[sop.poblacion == "IC04"]
for hs, p in PROD.items():
    mac(f"HS{p}", hs)
files = ic[ic.hs6 == 310210].archivos.astype(int).sum()
if not (ic.groupby("hs6").archivos.apply(lambda s: s.astype(int).sum()) == files).all():
    raise SystemExit("file count differs across products")
mac("NFiles", files)
mac("YFirst", ic.anio.min())
mac("YLast", ic.anio.max())
cont = read("contabilidad_seleccion.csv")
cont["filas"] = cont.filas.astype(int)
mac("NRowsSel", thousands(cont.filas.sum()))
mac("NPY", len(ic))
mac("NPYAdm", int(ic.admisible.map(b).sum()))
blk = ic[~ic.admisible.map(b)]
if sorted(zip(blk.hs6, blk.anio)) != [(310210, 2019), (310420, 2024)]:
    raise SystemExit("blocked product-years differ from the note's text")
u19 = one(ic, hs6=310210, anio=2019)
k24 = one(ic, hs6=310420, anio=2024)
mac("UNineteenRejects", WORD[int(u19.rechazos)])
mac("KTwentyFourCollisionRows", WORD[int(k24.filas_colision)])
dap = ic[ic.hs6 == 310530].filas.astype(int)
mac("DAPRowsMin", dap.min())
mac("DAPRowsMax", dap.max())

# ------------------------------------------------------------------ contract constants
cs = read("candidatos_sensibilidades.csv")
cs["anio"] = cs.anio.astype(int)
cs["hs6"] = cs.hs6.astype(int)
meta = cs.groupby("variante")[["poblacion", "umbral_lider", "umbral_caida", "ventana"]].agg(
    lambda s: s.unique().tolist())
if (meta.map(len) != 1).any().any():
    raise SystemExit("a variant mixes contract parameters")
meta = meta.map(lambda v: v[0])
pr = meta.loc["principal"]
mac("ThrLeader", pct(pr.umbral_lider, 0))
mac("ThrFall", pct(pr.umbral_caida, 0))
mac("ThrLeaderDec", num(pr.umbral_lider, 1))
mac("RefWindowWord", WORD[int(pr.ventana)])
mac("NVariants", len(meta))
mac("NVariantsWord", WORD[len(meta)])
mac("NCandAll", len(cs))

# ------------------------------------------------------------------ main candidates and episodes
cand = read("candidatos.csv")
sens = read("sensibilidades.csv")
sp = one(sens, variante="principal")
mac("NCand", int(sp.candidatos))
mac("NCandAdm", int(sp.admisibles))
mac("NEp", int(sp.episodios))
mac("NEpWord", WORD[int(sp.episodios)])
mac("NEpWordCap", WORD[int(sp.episodios)].capitalize())
mac("NFull", int(sp.compensacion_completa))
mac("NFullWord", WORD[int(sp.compensacion_completa)])
if len(cand) != int(sp.candidatos) or (cand.episodio.map(b).sum() != int(sp.episodios)):
    raise SystemExit("candidatos.csv and sensibilidades.csv disagree")

ep = read("episodios.csv")
ep["anio"] = ep.anio.astype(int)
ep["hs6"] = ep.hs6.astype(int)
for c in ["sustitucion", "cuota_lider_previa", "caida_lider", "cambio_total", "cambio_vu"]:
    ep[c] = ep[c].astype(float)
if len(ep) != int(sp.episodios):
    raise SystemExit("episodios.csv row count")
full = ep[ep.sustitucion >= 1]
if len(full) != int(sp.compensacion_completa) or not (full.cambio_total > 0).all():
    raise SystemExit("full offsets should coincide with rising totals (R>=1 <=> total not falling)")
if set(full.hs6) != {310530}:
    raise SystemExit("the note says both full offsets are DAP")
mac("RMin", num(ep.sustitucion.min()))
mac("RMax", num(ep.sustitucion.max()))
nov = ep[ep.no_superpuesto.map(b)]
mac("NNonOverlap", len(nov))
mac("NNonOverlapWord", WORD[len(nov)])
mac("NFullNonOverlap", int((nov.sustitucion >= 1).sum()))
mac("NFullNonOverlapWord", WORD[int((nov.sustitucion >= 1).sum())])
dropped = ep[~ep.no_superpuesto.map(b)]
if [(r.hs6, r.anio) for r in dropped.itertuples()] != [(310530, 2022)]:
    raise SystemExit("the note says the non-overlapping rule drops DAP 2022 only")
y22 = ep[ep.anio == 2022]
if len(y22) != 3 or not (y22.sustitucion < 1).all():
    raise SystemExit("the note says all three 2022 episodes are partial offsets")

# Scale/reallocation split of the leader's loss (an accounting identity added to the description, not a
# contract quantity). With reference total Q, year-t total X, leader shares s0 = q_l/Q and s1 = x_l/X:
#   D = q_l - x_l = -s0 (X - Q) + (s0 - s1) X        (scale + reallocation, exact)
# and, because G - D = X - Q, R = 1 + (X - Q)/D, so the scale share of D is s0 (1 - R): R >= 1 <=> scale <= 0.
for c in ["kg_total_previo", "kg_total_actual", "kg_lider_previo", "kg_lider_actual", "perdida_lider_kg"]:
    ep[c] = ep[c].astype(float)
ep["s0"] = ep.kg_lider_previo / ep.kg_total_previo
ep["s1"] = ep.kg_lider_actual / ep.kg_total_actual
ep["dQ"] = ep.kg_total_actual - ep.kg_total_previo
ep["scale"] = -ep.s0 * ep.dQ
ep["realloc"] = (ep.s0 - ep.s1) * ep.kg_total_actual
D = ep.kg_lider_previo - ep.kg_lider_actual
if (abs(D - ep.perdida_lider_kg) > 1e-6 * D).any() or (abs(ep.scale + ep.realloc - D) > 1e-9 * D).any():
    raise SystemExit("scale + reallocation does not add up to the leader's loss")
if (abs(1 + ep.dQ / D - ep.sustitucion) > 1e-9).any() or (abs(ep.dQ / ep.kg_total_previo - ep.cambio_total) > 1e-9).any():
    raise SystemExit("R = 1 + (X - Q)/D does not hold in episodios.csv")
ep["scale_sh"] = ep.scale / D
ep["realloc_sh"] = ep.realloc / D
ep["share_drop"] = (ep.s0 - ep.s1) / ep.s0
part = ep[ep.sustitucion < 1]
if not ((ep.realloc_sh > 0.4).all() and (part.scale_sh > 0).all() and (full.index.isin(ep[ep.scale_sh < 0].index)).all()):
    raise SystemExit("the note says reallocation is large in every episode and scale separates partial from full")
mac("NPartialWord", WORD[len(part)])
mac("ReallocShMin", pct(ep.realloc_sh.min(), 0))
# The split depends on the valuation convention. The reverse convention (scale valued at the final
# share s1, share change at the reference volume Q) gives D = -s1 (X - Q) + (s0 - s1) Q, also exact.
ep["realloc_inv_sh"] = (ep.s0 - ep.s1) * ep.kg_total_previo / D
if (abs(-ep.s1 * ep.dQ + ep.realloc_inv_sh * D - D) > 1e-9 * D).any():
    raise SystemExit("the reverse-convention split does not add up to the leader's loss")
mac("ReallocShInvMin", pct(ep.realloc_inv_sh.min(), 2))
mac("ReallocShMinTwo", pct(ep.realloc_sh.min(), 2))
mac("ReallocShPartMax", pct(part.realloc_sh.max(), 0))
mac("ScaleShPartMin", pct(part.scale_sh.min(), 0))
mac("ScaleShPartMax", pct(part.scale_sh.max(), 0))
mac("ShareDropMin", pct(ep.share_drop.min(), 0))
mac("ShareDropMax", pct(ep.share_drop.max(), 0))
if not (ep[ep.anio == 2022].cambio_total < 0).all() or not (full.cambio_total > 0).all():
    raise SystemExit("the note writes 2022 totals with 'fell' and full-offset totals with 'rose'")

rows = []
srows_full = []
eprows = []
for r in ep.itertuples():
    k = PROD[r.hs6] + YEAR[r.anio]
    mac(f"Ep{k}TotalAbs", pct_abs(r.cambio_total))
    mac(f"Ep{k}Scale", pct(r.scale_sh, 0))
    mac(f"Ep{k}Realloc", pct(r.realloc_sh, 0))
    mac(f"Ep{k}ShareT", pct(r.s1))
    mac(f"Ep{k}R", num(r.sustitucion))
    mac(f"Ep{k}Share", pct(r.cuota_lider_previa))
    mac(f"Ep{k}Fall", pct(r.caida_lider))
    mac(f"Ep{k}Total", pct(r.cambio_total, sign=True))
    mac(f"Ep{k}Leader", country(r.lider))
    mac(f"Ep{k}UV", pct(r.cambio_vu))
    n_rows = int(one(ic, hs6=r.hs6, anio=r.anio).filas)
    mac(f"Ep{k}Rows", n_rows)
    eprows.append(n_rows) if r.hs6 == 310530 else None
    t1 = pct(r.cambio_total_t1, sign=True) if r.seguimiento_estado == "disponible" else "censored"
    mac(f"Ep{k}Tone", t1)
    mark = "" if b(r.no_superpuesto) else "$^{a}$"
    cells = (f"{r.anio}{mark} & {country(r.lider)} & {pct(r.cuota_lider_previa)} & "
             f"{pct(r.caida_lider)} & {num(r.sustitucion)} & {pct(r.scale_sh, 0)} & {pct(r.realloc_sh, 0)} & "
             f"{pct(r.cambio_total, sign=True)} & {t1} \\\\")
    rows.append(f"{PNAME[r.hs6]} & {cells}")
    srows_full.append(f"{SNAME[r.hs6]} & {cells}")
mac("EpisodeRows", "\n".join(rows))
mac("EpisodeRowsSlides", "\n".join(srows_full))
mac("NDAPEpWord", WORD[len(eprows)])
mac("DAPEpRowsMin", min(eprows))
mac("DAPEpRowsMax", max(eprows))
ao = read("anual_origen.csv")
mac("DAPUSTwentyFourRows", int(one(ao, hs6=310530, anio=2024, origen="US", poblacion="IC04").filas))

# Compact table for the slides: product, year, leader, R, scale and reallocation shares, total change.
srows = [f"{SNAME[r.hs6]} & {r.anio} & {country(r.lider)} & {num(r.sustitucion)} & {pct(r.scale_sh, 0)} & "
         f"{pct(r.realloc_sh, 0)} & {pct(r.cambio_total, sign=True)} \\\\" for r in ep.itertuples()]
mac("EpisodeRowsShort", "\n".join(srows))

# ------------------------------------------------------------------ sensitivities
LAB = {"principal": "Main rule", "caida20": "Leader fall threshold", "caida40": "Leader fall threshold",
       "lider40": "Leader share threshold", "lider60": "Leader share threshold",
       "referencia_1anio": "One-year reference", "poblacion_IC04_IC09": "Population IC04+IC09"}
srow, srowshort = [], []
thr_med = []
for r in sens.itertuples():
    m = meta.loc[r.variante]
    if r.variante in ("caida20", "caida40"):
        lab = f"{LAB[r.variante]} {pct(m.umbral_caida, 0)}\\%"
    elif r.variante in ("lider40", "lider60"):
        lab = f"{LAB[r.variante]} {pct(m.umbral_lider, 0)}\\%"
    else:
        lab = LAB[r.variante]
    if m.poblacion == "IC04" and int(m.ventana) == int(pr.ventana):
        thr_med.append(float(r.mediana_sustitucion))
    srow.append(f"{lab} & {int(r.admisibles)} & {int(r.episodios)} & {int(r.compensacion_completa)} & "
                f"{num(r.mediana_sustitucion)} \\\\")
    srowshort.append(f"{lab} & {int(r.episodios)} & {int(r.compensacion_completa)} & "
                     f"{num(r.mediana_sustitucion)} \\\\")
    key = {"principal": "Main", "caida20": "FallLow", "caida40": "FallHigh", "lider40": "LeadLow",
           "lider60": "LeadHigh", "referencia_1anio": "Ref", "poblacion_IC04_IC09": "Pop"}[r.variante]
    mac(f"Sens{key}Ep", int(r.episodios))
    mac(f"Sens{key}Full", int(r.compensacion_completa))
    mac(f"Sens{key}Med", num(r.mediana_sustitucion))
    mac(f"Sens{key}Adm", int(r.admisibles))
mac("SensRows", "\n".join(srow))
mac("SensRowsShort", "\n".join(srowshort))
mac("SensThrMedMin", num(min(thr_med)))
mac("SensThrMedMax", num(max(thr_med)))
mac("SensEpMin", int(sens.episodios.astype(int).min()))
mac("SensEpMax", int(sens.episodios.astype(int).max()))
mac("SensFullMin", int(sens.compensacion_completa.astype(int).min()))
mac("SensFullMax", int(sens.compensacion_completa.astype(int).max()))
mac("ThrFallLow", pct(meta.loc["caida20"].umbral_caida, 0))
mac("ThrFallHigh", pct(meta.loc["caida40"].umbral_caida, 0))
mac("ThrLeadLow", pct(meta.loc["lider40"].umbral_lider, 0))
mac("ThrLeadHigh", pct(meta.loc["lider60"].umbral_lider, 0))


def cv(var, hs, year):
    return one(cs, variante=var, hs6=hs, anio=year)


# Reference period: previous year only.
for hs, y in [(310210, 2022), (310420, 2022), (310530, 2022), (310210, 2017), (310530, 2020),
              (310530, 2018), (310530, 2024), (310530, 2021)]:
    r = cv("referencia_1anio", hs, y)
    k = PROD[hs] + YEAR[y]
    mac(f"Ref{k}R", num(r.sustitucion))
    mac(f"Ref{k}Share", num(r.cuota_lider_previa))
    mac(f"Ref{k}Ep", "yes" if b(r.episodio) else "no")
ref = cs[(cs.variante == "referencia_1anio") & cs.episodio.map(b)]
main_set = {(r.hs6, r.anio) for r in ep.itertuples()}
ref_set = {(r.hs6, r.anio) for r in ref.itertuples()}
if ref_set - main_set != {(310210, 2017), (310530, 2020)} or main_set - ref_set != {(310530, 2021), (310530, 2022)}:
    raise SystemExit("the note's description of the one-year reference set is out of date")
if float(cv("referencia_1anio", 310420, 2022).sustitucion) >= 0:
    raise SystemExit("the note says the one-year potassium chloride 2022 ratio is negative")
if float(cv("referencia_1anio", 310530, 2022).cuota_lider_previa) >= float(pr.umbral_lider):
    raise SystemExit("the note says DAP 2022 fails the share threshold with a one-year reference")
# Population IC04+IC09.
for hs, y in [(310210, 2022), (310420, 2022), (310530, 2022), (310420, 2023)]:
    k = PROD[hs] + YEAR[y]
    mac(f"Pop{k}R", num(cv("poblacion_IC04_IC09", hs, y).sustitucion))
pop = cs[(cs.variante == "poblacion_IC04_IC09") & cs.episodio.map(b)]
if {(r.hs6, r.anio) for r in pop.itertuples()} != main_set:
    raise SystemExit("the note says IC04+IC09 selects the same episodes")
moved = [(r.hs6, r.anio) for r in pop.itertuples() if not withheld(r.sustitucion)
         and abs(float(r.sustitucion) - float(one(ep, hs6=r.hs6, anio=r.anio).sustitucion)) > 5e-4]
held = [(r.hs6, r.anio) for r in pop.itertuples() if withheld(r.sustitucion)]
if moved or held != [(310210, 2022)]:
    raise SystemExit("the note says the IC04+IC09 ratios equal the main ones except urea 2022, which is withheld")
if not withheld(one(sens, variante="poblacion_IC04_IC09").mediana_sustitucion):
    raise SystemExit("the note says the IC04+IC09 median is withheld")
# Leader 40%: episodes added to the main set.
l40 = cs[(cs.variante == "lider40") & cs.episodio.map(b)]
add = sorted({(r.hs6, r.anio) for r in l40.itertuples()} - main_set)
if add != [(310420, 2019), (310420, 2023)]:
    raise SystemExit("the note's description of the 40% leader-share set is out of date")
if not all(float(cv("lider40", hs, y).sustitucion) >= 1 for hs, y in add):
    raise SystemExit("the note says both added 40% leader-share episodes are full offsets")
for hs, y in add:
    r = cv("lider40", hs, y)
    k = PROD[hs] + YEAR[y]
    mac(f"LeadLow{k}R", num(r.sustitucion))
    mac(f"LeadLow{k}Leader", country(r.lider))
    mac(f"LeadLow{k}Share", pct(r.cuota_lider_previa))

# ------------------------------------------------------------------ 2023 horizon (main rule, not episodes)
cand["anio"] = cand.anio.astype(int)
cand["hs6"] = cand.hs6.astype(int)
for hs, p in PROD.items():
    r = one(cand, hs6=hs, anio=2023)
    if b(r.episodio) or r.lider != "RU" or float(r.cuota_lider_previa) >= float(pr.umbral_lider):
        raise SystemExit("the note says 2023 is not an episode because Russia's share is below the threshold")
    mac(f"Hz{p}Fall", pct(r.caida_lider))
    mac(f"Hz{p}R", num(r.sustitucion))
    mac(f"Hz{p}Share", num(r.cuota_lider_previa))

# ------------------------------------------------------------------ 2023 against the fixed 2020-2021 reference
# results/seguimiento/ is written by src/seguimiento_base_fija.py from anual_origen.csv and soporte.csv only.
# Where the leader's 2023 cell is pooled, R is a pair of bounds; it is printed only if both round alike.
fb = read("seguimiento/seguimiento_2023_base_fija.csv")
fb["hs6"] = fb.hs6.astype(int)
for hs, p in PROD.items():
    r = one(fb, hs6=hs)
    if r.lider != "RU" or r.referencia != "2020-2021" or int(r.anio) != 2023:
        raise SystemExit("the note says the fixed-reference follow-up is Russia, 2023 against 2020-2021")
    lo, hi = float(r.sustitucion_min), float(r.sustitucion_max)
    if p in "UK":
        if num(lo) != num(hi):
            raise SystemExit(f"fixed-reference R for {hs} is not determined at the printed precision")
        if not lo > 1:
            raise SystemExit("the note says other origins more than offset Russia's 2023 fall against 2020-2021")
        mac(f"Fix{p}R", num(lo))
    elif not hi < 1:
        raise SystemExit("the note says the DAP ratio against 2020-2021 stays below one")

# ------------------------------------------------------------------ concentration and unit values
con = read("concentracion.csv")
con["anio"] = con.anio.astype(int)
con["hs6"] = con.hs6.astype(int)
con = con[con.poblacion == "IC04"]
ao0 = read("anual_origen.csv")
ao0 = ao0[ao0.poblacion == "IC04"]


def hhi_bounds(hs, y, r):
    """HHI (kg) where src/suprimir.py withholds it (a product-year with pooled origins): bounds from the
    published cells only -- visible origins, the product total and the number of origins. The pooled kg
    S = total - visible is spread over k = origins - visible origins, each at most the leader's kg: the
    minimum puts S/k in each, the maximum fills leader-sized blocks. Nothing beyond the published cells."""
    x = ao0[(ao0.hs6.astype(int) == hs) & (ao0.anio.astype(int) == y)]
    vis = x[x.origen != "OTHER_SUPPRESSED"].kg.astype(float)
    T = float(r.kg); S = T - vis.sum(); k = int(r.origenes) - len(vis); cap = vis.max()
    if k < 1 or S < 0 or S > k * cap:
        raise SystemExit(f"HHI bounds: inconsistent pooled group {hs} {y}")
    base = float(((vis / T) ** 2).sum()); m = int(S // cap)
    lo, hi = base + k * (S / k / T) ** 2, base + m * (cap / T) ** 2 + ((S - m * cap) / T) ** 2
    return math.floor(lo * 100) / 100, math.ceil(hi * 100) / 100


for hs, y in [(310210, 2021), (310210, 2022), (310210, 2024), (310530, 2024)]:
    r = one(con, hs6=hs, anio=y)
    if not b(r.admisible):
        raise SystemExit("concentration quoted for a blocked year")
    k = PROD[hs] + YEAR[y]
    if withheld(r.hhi_kg):
        lo, hi = hhi_bounds(hs, y, r)
        mac(f"HHI{k}", f"{lo:.2f}--{hi:.2f}")
    else:
        mac(f"HHI{k}", num(r.hhi_kg))
    # the leader's share is its published cell over the published total (cuota_maxima is withheld with the HHI)
    lead = ao0[(ao0.hs6.astype(int) == hs) & (ao0.anio.astype(int) == y) & (ao0.origen == r.lider)].kg
    if len(lead) != 1 or withheld(lead.iloc[0]) or withheld(r.kg):
        raise SystemExit(f"leader cell or total not published for {hs} {y}")
    mac(f"MaxShare{k}", pct(float(lead.iloc[0]) / float(r.kg)))
    mac(f"MaxLeader{k}", country(r.lider))

dec = read("descomposicion_valor_unitario.csv")
dec["anio"] = dec.anio.astype(int)
dec["hs6"] = dec.hs6.astype(int)
urows, urows_s = [], []
resid = 0.0
for r in dec[dec.anio == 2022].sort_values("hs6").itertuples():
    resid = max(resid, 0.0 if withheld(r.residuo) else abs(float(r.residuo)))
    cells = (f"{num(r.vu_previo, 4)} & {num(r.vu_actual, 4)} & {num(r.cambio_vu_usd_kg, 4)} & "
             f"{num(r.dentro_grupos, 4)} & {num(r.composicion_comunes, 4)} & {num(r.entrada_grupos, 4)} & "
             f"{num(r.salida_grupos, 4)} \\\\")
    urows.append(f"{PNAME[r.hs6]} & {cells}")
    urows_s.append(f"{SNAME[r.hs6]} & {cells}")
d22 = dec[dec.anio == 2022]
if len(urows) != 3 or resid > 1e-20:
    raise SystemExit("unit-value decomposition for 2022 missing or residual too large")
TERMS = ["dentro_grupos", "composicion_comunes", "entrada_grupos", "salida_grupos"]
if not all(withheld(v) for v in d22[TERMS].values.ravel()):
    raise SystemExit("the note and slides say the 2022 decomposition terms are withheld (pooled groups)")
mac("UVRows", "\n".join(urows))
mac("UVRowsSlides", "\n".join(urows_s))

# ------------------------------------------------------------------ who gained and lost (IC04 kilograms by origin)
ao["hs6"] = ao.hs6.astype(int)
ao["anio"] = ao.anio.astype(int)
ao["kg"] = pd.to_numeric(ao.kg.replace("", float("nan")))
a4 = ao[ao.poblacion == "IC04"]


def kg_origin(hs, y, o):
    """IC04 kilograms of origin o in an admissible product-year (0 if the origin has no rows)."""
    if not b(one(ic, hs6=hs, anio=y).admisible):
        raise SystemExit(f"origin volume quoted for a blocked product-year {hs} {y}")
    x = a4[(a4.hs6 == hs) & (a4.anio == y) & (a4.origen == o)]
    if len(x) > 1:
        raise SystemExit("anual_origen.csv has repeated product-year-origin rows")
    if len(x) == 0:
        # no published row: either no rows or an origin pooled in OTHER_SUPPRESSED (src/suprimir.py);
        # the note's "none" holds at its precision only if that pooled group is below 0.05 thousand t
        g = a4[(a4.hs6 == hs) & (a4.anio == y) & (a4.origen == "OTHER_SUPPRESSED")].kg
        if g.isna().any() or g.sum() >= 5e4:
            raise SystemExit(f"origin {o} absent in {hs} {y} but the suppressed group is not below 0.05 kt")
    return float(x.kg.sum())


CTX = [(310420, "BY", [2017, 2022, 2023]), (310420, "RU", [2021, 2022, 2023]), (310420, "CA", [2021, 2023]),
       (310420, "IL", [2021, 2023]), (310210, "BO", [2021, 2022, 2023, 2024]), (310210, "RU", [2021, 2022, 2023]),
       (310530, "CN", [2022, 2024]), (310530, "RU", [2021, 2022])]
for hs, o, ys in CTX:
    for y in ys:
        mac(f"Kt{PROD[hs]}{country(o).replace(' ', '')}{YEAR[y]}", kt(kg_origin(hs, y, o)))
if not (kg_origin(310420, 2023, "BY") == 0 and kg_origin(310210, 2023, "RU") == 0
        and kg_origin(310420, 2021, "IL") == 0):
    raise SystemExit("the note says Belarus (KCl 2023), Russia (urea 2023) and Israel (KCl 2021) register no IC04 kg")
# Largest IC04 changes by origin, 2022 against the 2020-2021 average, from published cells only. An origin
# pooled in OTHER_SUPPRESSED in a year has a kg between 0 and that year's pooled group, so its change is an
# interval; an unnamed pooled origin can change between minus the mean base pooled group and the 2022 pooled
# group. Only origins whose lower bound exceeds the upper bound of every other origin are named (no order
# among them is claimed), with an exact figure when they are published in all three years and the interval
# otherwise -- also when the origin has no published row in some year, pooled or absent (bounds from
# published cells, so they reveal nothing further).
NAMES = {310210: 2, 310420: 2, 310530: 3}
gains = []
for hs, n in NAMES.items():
    if not all(b(one(ic, hs6=hs, anio=y).admisible) for y in (2020, 2021, 2022)):
        raise SystemExit(f"2020-2022 not admissible for {hs}")
    x = a4[(a4.hs6 == hs) & a4.anio.isin([2020, 2021, 2022])]
    pooled = {}
    for y in (2020, 2021, 2022):
        tot = float(one(con, hs6=hs, anio=y).kg)
        pooled[y] = tot - float(x[(x.anio == y) & (x.origen != "OTHER_SUPPRESSED")].kg.sum())
    vis = x[x.origen != "OTHER_SUPPRESSED"].pivot_table(index="origen", columns="anio", values="kg", aggfunc="sum")
    iv = {}
    for o, row in vis.iterrows():
        lo_hi = {y: ((row[y], row[y]) if row[y] == row[y] else (0.0, pooled[y])) for y in (2020, 2021, 2022)}
        iv[o] = (lo_hi[2022][0] - (lo_hi[2020][1] + lo_hi[2021][1]) / 2, lo_hi[2022][1] - (lo_hi[2020][0] + lo_hi[2021][0]) / 2)
    unnamed = (-(pooled[2020] + pooled[2021]) / 2, pooled[2022])
    order = sorted(iv, key=lambda o: -iv[o][0])
    top = []
    for m in range(n, 0, -1):
        cand = order[:m]
        if min(iv[o][0] for o in cand) > max([iv[o][1] for o in order[m:]] + [unnamed[1]]):
            top = cand
            break
    if not top:
        raise SystemExit(f"no 2022 gainer can be named for {hs} with the pooled groups")
    fall = min(iv, key=lambda o: iv[o][1])
    if fall != "RU" or iv["RU"][0] != iv["RU"][1] or iv["RU"][1] >= 0 \
            or iv["RU"][1] >= min([iv[o][0] for o in iv if o != "RU"] + [unnamed[0]]):
        raise SystemExit(f"the note's Russian 2022 loss for {hs} is out of date or not exact")
    # an interval is rounded outward (lower bound down, upper bound up, at 0.1 thousand t, as the HHI bounds)
    # so that the printed range contains every value compatible with the published cells
    kt_out = lambda v, rnd: num(rnd(v / 1e5) / 10, 1)
    fmt_o = lambda o: (f"{country(o)} (+{kt(iv[o][0])})" if iv[o][0] == iv[o][1]
                       else f"{country(o)} (+{kt_out(iv[o][0], math.floor)} to +{kt_out(iv[o][1], math.ceil)})")
    names = [fmt_o(o) for o in top]
    gains.append((hs, names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]))
    mac(f"Kt{PROD[hs]}RussiaChgTwentyTwo", kt(-iv["RU"][0]))
mac("GainsTwentyTwo", "; ".join(f"{g} in {'urea' if hs == 310210 else SNAME[hs] if hs == 310530 else 'potassium chloride'}" for hs, g in gains))
if one(con, hs6=310420, anio=2017).lider != "BY":
    raise SystemExit("the note says Belarus was the largest KCl origin in 2017")
if one(con, hs6=310420, anio=2023).lider != "CA" or one(con, hs6=310420, anio=2022).lider != "CA":
    raise SystemExit("the note says Canada was the largest KCl origin in 2022 and 2023")
if one(con, hs6=310530, anio=2024).lider != "CN" or one(ep, hs6=310530, anio=2024).lider != "US":
    raise SystemExit("the note says the United States led the DAP 2022-2023 reference and China led 2024")
if one(con, hs6=310210, anio=2023).lider != "BO":
    raise SystemExit("the note says Bolivia was the largest urea origin in 2023")

# ------------------------------------------------------------------ urea 2019 block: rule on the diagnostic aggregates
# anual_origen.csv also carries the blocked product-years (without the rejected row). Recompute the contract rule
# from it, check the recomputation against every admissible candidate of every variant, then apply it to the
# blocked urea candidates. This does not repair the block; it only says whether it could change a variant.


def rule(var, hs, y):
    m = meta.loc[var]
    w = int(m.ventana)
    x = ao[(ao.poblacion == m.poblacion) & (ao.hs6 == hs)]
    if x[x.anio.between(y - w, y)].kg.isna().any():
        return "withheld"  # an empty OTHER_SUPPRESSED row (withheld product total) in the window
    ref = x[x.anio.between(y - w, y - 1)].groupby("origen").kg.sum() / w
    cur = x[x.anio == y].groupby("origen").kg.sum().reindex(ref.index.union(x[x.anio == y].origen), fill_value=0.0)
    ref = ref.reindex(cur.index, fill_value=0.0)
    if (ref == ref.max()).sum() != 1:
        return None
    ld = ref.idxmax()
    share = ref[ld] / ref.sum()
    fall = (ref[ld] - cur[ld]) / ref[ld]
    g = (cur - ref).drop(ld).sum()
    d = ref[ld] - cur[ld]
    rr = g / d if d > 0 else float("nan")
    return dict(lider=ld, share=share, fall=fall, R=rr,
                episode=share >= float(m.umbral_lider) - 1e-12 and fall >= float(m.umbral_caida) - 1e-12)


nchk, nheld = 0, []
for r in cs[cs.estado != "soporte_bloqueado"].itertuples():
    z = rule(r.variante, r.hs6, r.anio)
    if z == "withheld" or withheld(r.caida_lider) or withheld(r.cuota_lider_previa):
        nheld.append((r.variante, r.hs6, r.anio))  # leader or total withheld: not recomputable from results/
        if not (withheld(r.sustitucion) and r.variante != "principal" or r.anio == 2023 and r.hs6 == 310530):
            raise SystemExit(f"unexpected withheld candidate {r.variante} {r.hs6} {r.anio}")
        continue
    if z is None or z["lider"] != r.lider or abs(z["share"] - float(r.cuota_lider_previa)) > 1e-9 \
            or abs(z["fall"] - float(r.caida_lider)) > 1e-9 or z["episode"] != b(r.episodio):
        raise SystemExit(f"rule recomputation differs from candidatos_sensibilidades.csv at {r.variante} {r.hs6} {r.anio}")
    nchk += 1
blocked_u = cs[(cs.estado == "soporte_bloqueado") & (cs.hs6 == 310210)]
if sorted(set(blocked_u.anio)) != [2019, 2020, 2021]:
    raise SystemExit("blocked urea candidates differ from the note's text")
zb = [(r.variante, r.anio, rule(r.variante, r.hs6, r.anio)) for r in blocked_u.itertuples()]
if any(z != "withheld" and z["episode"] for _, _, z in zb):
    raise SystemExit("the note says the urea 2019 block changes no variant")
held_b = sorted({(v, y) for v, y, z in zb if z == "withheld"})
if held_b != [("poblacion_IC04_IC09", 2020), ("poblacion_IC04_IC09", 2021)]:
    raise SystemExit(f"the note says only the IC04+IC09 urea 2020-2021 check uses a withheld total: {held_b}")
mac("NBlockedUreaCandWord", WORD[len(set(blocked_u.anio))])
# The two IC04+IC09 cases with a withheld product total, checked from the published cells alone: an upper
# bound on the reference share of any origin. In each reference year an origin has at most its published
# cell or, if not shown, the smaller of the pooled group (when published) and the annual leader's cell; the
# reference total is at least the sum of the published cells (origins and pooled group). The largest
# bound over named origins and an unnamed pooled one must stay below the leader-share threshold.
conall = read("concentracion.csv")


def share_upper(var, hs, y):
    m = meta.loc[var]
    w = int(m.ventana)
    ub, lb = {}, 0.0
    for yy in range(y - w, y):
        x = ao[(ao.poblacion == m.poblacion) & (ao.hs6 == hs) & (ao.anio == yy)]
        vis = x[x.origen != "OTHER_SUPPRESSED"].set_index("origen").kg
        g = x[x.origen == "OTHER_SUPPRESSED"].kg
        if vis.isna().any() or len(g) > 1:
            raise SystemExit(f"share bound: unexpected withheld origin cell {var} {hs} {yy}")
        ld = one(conall, poblacion=m.poblacion, hs6=hs, anio=yy).lider
        cap = float(vis[ld])  # the leader's published cell bounds every origin of that year
        hid = min(cap, float(g.iloc[0])) if len(g) and not g.isna().iloc[0] else cap
        lb += float(vis.sum()) + (float(g.iloc[0]) if len(g) and not g.isna().iloc[0] else 0.0)
        ub[yy] = (vis, hid)
    names = set().union(*[set(v.index) for v, _ in ub.values()]) | {None}
    top = max(sum(float(v[o]) if o in v.index else h for v, h in ub.values()) for o in names)
    return top / lb


ubs = {yy: share_upper(v, 310210, yy) for v, yy in held_b}
if not all(u < float(meta.loc[v].umbral_lider) for (v, _), u in zip(held_b, ubs.values())):
    raise SystemExit("the note says the IC04+IC09 urea 2020-2021 bounds stay below the leader-share threshold")
mac("BlkUTwentyUpper", num(math.ceil(1e4 * ubs[2020]) / 100, 2))  # percent, rounded up
mac("BlkUTwentyOneUpper", num(math.ceil(1e4 * ubs[2021]) / 100, 2))
mac("BlkULeaderThreshold", pct(meta.loc[held_b[0][0]].umbral_lider, 0))
u20, u21 = rule("principal", 310210, 2020), rule("principal", 310210, 2021)
if u20["lider"] != "BO" or u21["lider"] != "RU" or u21["fall"] >= 0:
    raise SystemExit("the note's description of the blocked urea 2020-2021 candidates is out of date")
mac("BlkUTwentyShare", num(u20["share"]))
mac("BlkUTwentyOneShare", num(u21["share"]))
mac("BlkUTwentyOneRise", pct_abs(u21["fall"]))

# ------------------------------------------------------------------ regional comparison (src/region.py)
rg = read("region/estimates.csv")
rc = read("region/countries.csv").set_index("area")
rv = read("region/coverage.csv").set_index("item").value
REG = {("main", "total"): "RegTot", ("main", "supplier"): "RegSup", ("kcl_belarus", "total"): "RegKTot",
       ("kcl_belarus", "supplier"): "RegKSup", ("without_brazil", "total"): "RegNoBra",
       ("with_bolivia", "total"): "RegBol", ("country_effects", "total"): "RegCfe"}
for (smp, o), m in REG.items():
    r = one(rg, sample=smp, outcome=o)
    for col, suf in [("b", "B"), ("lo", "Lo"), ("hi", "Hi"), ("false_min", "FMin"), ("false_mean", "FMean"),
                     ("false_max", "FMax")]:
        if not withheld(r[col]):
            mac(m + suf, pct(r[col], 0, sign=True))
    mac(m + "Pairs", int(r.pairs))
    mac(m + "Countries", WORDS_REG[int(r.countries)])
rmain, rsup, rkt = (one(rg, sample=a, outcome=o) for a, o in [("main", "total"), ("main", "supplier"), ("kcl_belarus", "total")])
rks = one(rg, sample="kcl_belarus", outcome="supplier")
mac("RegSupAbs", pct_abs(rsup.b, 0))
mac("RegSupFMeanAbs", pct_abs(rsup.false_mean, 0))
mac("RegSupFMinAbs", pct_abs(rsup.false_min, 0))
mac("RegSupFMaxAbs", pct_abs(rsup.false_max, 0))
for a, m in [("PRY", "Pry"), ("ARG", "Arg"), ("CHL", "Chl"), ("COL", "Col"), ("BRA", "Bra"), ("ALL_BUT_BRA", "ExBra"), ("ALL", "All")]:
    mac("RegFall" + m, pct_abs(rc.loc[a, "change_total"], 0))
    if float(rc.loc[a, "change_total"]) >= 0:
        raise SystemExit(f"the note says purchases fell in {a}")
mac("RegFallSupExBra", pct_abs(rc.loc["ALL_BUT_BRA", "change_rus_blr"], 0))
mac("RegBraShare", pct(float(rc.loc["BRA", "base_kt_year"]) / float(rc.loc["ALL", "base_kt_year"]), 0))
only = rc.drop(index=["ALL", "ALL_BUT_BRA"]).change_total.astype(float)
mac("RegNFell", WORDS_REG[int((only < 0).sum())])
if list(only[only >= 0].index) != ["SLV"]:
    raise SystemExit("the note names El Salvador as the only country whose purchases rose")
mac("RegFalseDates", int(rv["false_dates"]))
mac("RegResponses", int(rv["responses"]))
mac("RegNoWeight", int(rv["world_rows_without_net_weight"]))
mac("RegWorldRows", thousands(rv["world_rows"]))
mac("RegPower", 80)
mac("RegPriceRowUSD", thousands(50000))  # as in kilograms(), src/region.py
# Smallest difference detected with 80% power at the 5% level, t(9): (2.262 + 0.883) standard errors, to the nearest 5.
mac("RegDetect", int(5 * round(100 * (2.262 + 0.883) * (float(rmain.hi) - float(rmain.lo)) / 2 / 2.262 / 5)))
# Variants of the main calculation: those listed in the protocol, and all of them.
va = read("region/variants.csv")
va[["b", "lo", "hi"]] = va[["b", "lo", "hi"]].astype(float)
vp = va[va.in_protocol.astype(int) == 1]
mac("RegVarN", WORDS_REG[len(vp)])
mac("RegVarMin", pct(vp.b.min(), 0, sign=True))
mac("RegVarMax", pct(vp.b.max(), 0, sign=True))
mac("RegVarAllMin", pct(va.b.min(), 0, sign=True))
mac("RegVarAllMax", pct(va.b.max(), 0, sign=True))
mac("RegVarAdded", {4: "four"}[len(va) - len(vp)])
if not ((va.lo < 0) & (va.hi > 0)).all():
    raise SystemExit("the note says every regional variant has zero inside its interval")
mac("RegTotP", num(rmain.p_wild))
mac("RegSupP", num(rsup.p_wild))
ck = read("region/checks.csv").set_index("item").value.astype(float)
mac("RegPermProd", num(ck.p_permutation_within_product))
mac("RegPermCty", num(ck.p_permutation_country_baskets))
mac("RegLooMin", pct(min(ck.leave_one_country_min, ck.leave_one_product_min), 0, sign=True))
mac("RegLooMax", pct(max(ck.leave_one_country_max, ck.leave_one_product_max), 0, sign=True))
mac("RegFTwelveMin", pct(ck.false_dates_12_month_base_min, 0, sign=True))
mac("RegFTwelveMax", pct(ck.false_dates_12_month_base_max, 0, sign=True))
kb = one(read("region/belarus_kcl.csv"), base_months=12)
mac("RegKFall", pct_abs(kb.change_blr, 0))
mac("RegKFallTot", pct_abs(kb.change_total, 0))
if not (float(rmain.lo) > -.4 and float(rkt.b) < float(rkt.false_min) and float(one(rg, sample="with_bolivia", outcome="total").b)
        < float(one(rg, sample="with_bolivia", outcome="total").false_min)):
    raise SystemExit("the note's account of the protocol or of the false dates is out of date")
inside = lambda r: float(r.false_min) <= float(r.b) <= float(r.false_max)
if not (inside(rmain) and inside(rsup) and float(rmain.lo) < 0 < float(rmain.hi) and float(rsup.lo) < 0 < float(rsup.hi)
        and float(rks.b) < float(rks.false_min) and float(rkt.lo) < 0 < float(rkt.hi)):
    raise SystemExit("the regional reading in the note is out of date")

# ------------------------------------------------------------------ release checks recorded in results/
par = json.loads((T / "PARITY.json").read_text())


def all_pass(o):
    if isinstance(o, dict):
        return all(all_pass(v) for k, v in o.items() if k != "mismatches") and o.get("pass", True) is not False
    if isinstance(o, list):
        return all(all_pass(v) for v in o)
    return True


if not all_pass(par):
    raise SystemExit("results/PARITY.json records a failed check")
mac("NPublishedCSV", len([ln for ln in (T / "SHA256SUMS").read_text().splitlines() if ln.strip()]))

with open(here / "numbers.tex", "w") as f:
    f.write("% Generated by paper/make_numbers.py from results/. Do not edit by hand.\n")
    f.write("\n".join(out) + "\n")
print(f"wrote {len(out)} macros to {here / 'numbers.tex'}")
