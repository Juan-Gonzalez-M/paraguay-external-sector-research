#!/usr/bin/env python3
"""Regional comparison: did countries that relied more on Russia and Belarus cut total fertilizer purchases more in 2022?

Usage: python3 src/region.py            compare with results/region/ and fail on any difference
       python3 src/region.py --write    write results/region/ and its SHA256SUMS
       python3 src/region.py --inventory  record the content hashes of the raw responses (author's use)
Input: the 192 UN Comtrade responses described in the project README ("Obtaining the Comtrade data"), checked against data/download/comtrade_inventory.csv
(hash of the data rows, not of the file, whose header changes with every request). Only regional estimates and
country totals are written: no table by country, product and origin.

Unit: country x product (HS6; 3103.11 and .19 together; 3103.10 was not requested) with at least 5,000 t a year and purchases in 12 of the 24
base months; products with at least 3 countries. Base: March 2020 to February 2022. Outcome: monthly average of March 2022
to February 2023 over the base, minus 1. Exposure: share of Russia and Belarus in the base kilograms. Regression of the
outcome on the exposure with product fixed effects; every country weighs 1, split across its products by volume. Bolivia
is out of the main sample because Comtrade estimates nearly all its kilograms from 2022. Intervals: country-clustered
errors, t(G-1). False dates: the same calculation for a shock placed in each month from January 2020 to March 2021.
The main calculation, the variants marked in_protocol, those with Bolivia, without Brazil and with country effects, and the
false dates were written down before estimating; the supplier's interval, the Belarus rows, the country totals and the
other variants were added afterwards. Some 2022 results for Paraguay and yearly kilograms by country were known by then.
"""
import csv
import hashlib
import itertools
import json
import os
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

# numpy with Accelerate on macOS raises spurious floating-point warnings in matmul
warnings.filterwarnings("ignore", message=".*encountered in matmul")

PROJ = Path(__file__).resolve().parent.parent
RAW = Path(os.environ.get("COMTRADE_DIR", PROJ / "data/download/raw/comtrade"))
INV = PROJ / "data/download/comtrade_inventory.csv"
OUT = PROJ / "results/region"
ISO = {600: "PRY", 76: "BRA", 32: "ARG", 68: "BOL", 152: "CHL", 170: "COL", 484: "MEX", 320: "GTM", 222: "SLV",
       214: "DOM", 591: "PAN"}
PARTNER = {0: "w", 643: "ru", 112: "by", 156: "cn"}
MONTHS = ["%d%02d" % (y, m) for y in range(2018, 2026) for m in range(1, 13)]
KCL = "310420"
# t quantile 0.975 by degrees of freedom (avoids a SciPy dependency)
T975 = {3: 3.182446305, 4: 2.776445105, 5: 2.570581836, 6: 2.446911851, 7: 2.364624252, 8: 2.306004135, 9: 2.262157163, 10: 2.228138852}


def idx(s):
    return MONTHS.index(s)


SHOCK, FALSE = idx("202203"), range(idx("202001"), idx("202103") + 1)


# ---------------------------------------------------------------------------------------------- data
def content_hash(rows):
    return hashlib.sha256("\n".join(sorted(json.dumps(r, sort_keys=True) for r in rows)).encode()).hexdigest()


def load(inventory=False):
    rows, inv = [], []
    if not any(RAW.glob("*_g?.json")):
        raise SystemExit(f"NO COMTRADE DATA in {RAW}: they are not distributed; see \"Obtaining the Comtrade data\" in the project README")
    for f in sorted(RAW.glob("*_g?.json")):
        d = json.loads(f.read_text())["data"]
        inv.append((f.name, len(d), content_hash(d)))
        rows += d
    if inventory:
        with open(INV, "w", newline="") as h:
            w = csv.writer(h, lineterminator="\n")
            w.writerow(["file", "rows", "sha256_data"])
            w.writerows(inv)
        raise SystemExit(f"wrote {INV} ({len(inv)} files)")
    known = [tuple(r) for r in csv.reader(open(INV))][1:]
    mine = [(a, str(b), c) for a, b, c in inv]
    if mine != known:
        bad = sorted({x[0] for x in set(mine) ^ set(known)})
        raise SystemExit(f"COMTRADE DATA DIFFER from the inventoried vintage in {len(bad)} files, e.g. {bad[:3]} (in {RAW})")
    d = pd.DataFrame(rows)
    d["iso"], d["partner"] = d.reporterCode.map(ISO), d.partnerCode.map(PARTNER)
    return d, len(inv)


def kilograms(d):
    """Net weight; if missing, the alternative quantity in kilograms; if also missing, or if the unit value is more than
    4 times away from the median of the product and month (rows above USD 50,000), value over that median."""
    d = d.copy()
    net = d.netWgt.where(d.netWgt > 0)
    alt = d.altQty.where((d.altQty > 0) & (d.altQtyUnitCode == 8))
    ok = (d.partner == "w") & net.notna() & ~d.isNetWgtEstimated & (d.iso != "BOL")
    ref = (d.primaryValue / net)[ok].groupby([d.cmdCode[ok], d.period[ok]]).median().rename("ref")
    d = d.join(ref, on=["cmdCode", "period"])
    d["ref"] = d.ref.fillna(d.cmdCode.map(ref.groupby("cmdCode").median()))
    kg = net.fillna(alt)
    rel = d.primaryValue / kg / d.ref
    bad = kg.isna() | ((d.primaryValue > 50000) & ((rel > 4) | (rel < .25)))
    d["kg"] = kg.where(~bad, d.primaryValue / d.ref)
    # 0 alternative quantity, 1 reported net weight, 2 net weight estimated by Comtrade, 3 value over the median
    d["rule"] = np.where(bad, 3, np.where(net.isna(), 0, np.where(d.isNetWgtEstimated.astype(bool), 2, 1)))
    return d


class Panel:
    """Kilograms by country x product (rows) and month (columns), for the world, Russia + Belarus and Belarus.
    Zero: the country reported that month and has no row. NaN: it did not report (Guatemala 2018)."""

    def __init__(self, d):
        d = kilograms(d)
        d["prod"] = d.cmdCode.replace({"310310": "3103SP", "310311": "3103SP", "310319": "3103SP"})
        reported = set(zip(d.iso, d.period))
        k = d.pivot_table(index=["iso", "prod", "period"], columns="partner", values="kg", aggfunc="sum")
        full = pd.MultiIndex.from_tuples([(i, q, m) for i in sorted(ISO.values()) for q in sorted(d["prod"].unique())
                                          for m in MONTHS if (i, m) in reported], names=k.index.names)
        world = d[d.partner == "w"].groupby(["iso", "prod", "period"])
        k = k.join(world.primaryValue.sum().rename("usd")).join(world.rule.max().ne(1).rename("imp").astype(float))
        p = k.reindex(full).fillna(0).reset_index()
        p["usd_imp"] = p.usd * p.imp
        p["rb"] = p.ru + p.by
        p["w"] = p[["w", "rb", "cn"]].max(axis=1)
        self.keys = p[["iso", "prod"]].drop_duplicates().sort_values(["iso", "prod"]).reset_index(drop=True)
        ix = pd.MultiIndex.from_frame(self.keys)
        self.v = {c: p.pivot(index=["iso", "prod"], columns="period", values=c).reindex(index=ix, columns=MONTHS).values
                  for c in ("w", "rb", "by", "usd", "usd_imp")}

    def pairs(self, f, supplier="rb", base=24, share=None, out=("BOL",), post=12, skip=0):
        """y: change of total purchases; yr: the supplier's part of it; both over base kilograms. s: the supplier's share.
        ym: midpoint growth. imputed: share of the value, base and outcome months, whose kilograms are not a reported weight."""
        w, x = self.v["w"], self.v[supplier]
        b, q = slice(f - base, f), slice(f + skip, f + skip + post)
        r = self.keys.copy()
        mb = w[:, b].mean(1)
        r["kg_year"], r["n_months"] = mb * 12, (w[:, b] > 0).sum(1)
        with np.errstate(all="ignore"):
            r["s"] = x[:, b].mean(1) / mb if share is None else share
            r["y"] = w[:, q].mean(1) / mb - 1
            r["yr"] = (x[:, q].mean(1) - x[:, b].mean(1)) / mb
            r["ym"] = 2 * r.y / (2 + r.y)
            r["imputed"] = self.v["usd_imp"][:, f - base:f + post].sum(1) / self.v["usd"][:, f - base:f + post].sum(1)
        r = r[(r.kg_year >= 5e6) & (r.n_months >= base / 2) & r.s.notna() & r.y.notna() & ~r.iso.isin(out)]
        return r[r.groupby("prod").iso.transform("size") >= 3].reset_index(drop=True)

    def share_before(self, f, supplier):
        """The supplier's share in the 12 months before a 12-month base (no overlap with the outcome)."""
        a = slice(f - 24, f - 12)
        w = self.v["w"][:, a].sum(1)
        return self.v[supplier][:, a].sum(1) / np.where(w > 0, w, np.nan)


# ---------------------------------------------------------------------------------------- estimation
def within(v, g, w):
    return v - (np.bincount(g, w * v) / np.bincount(g, w))[g]


def slope(r, y, weight="country"):
    """Slope with product effects, country-clustered 95% interval and wild cluster p-value (null imposed, all 2^G signs)."""
    w = {"country": lambda: r.kg_year / r.groupby("iso").kg_year.transform("sum"), "volume": lambda: r.kg_year / r.kg_year.sum(),
         "equal": lambda: r.kg_year * 0 + 1}[weight]().values
    g, c = pd.factorize(r["prod"])[0], pd.factorize(r.iso)[0]
    x, z = within(r.s.values, g, w), within(r[y].values, g, w)
    sxx, n, G = (w * x * x).sum(), len(r), c.max() + 1
    b = (w * x * z).sum() / sxx
    score = np.bincount(c, w * x * (z - b * x))
    raw = np.sqrt((score ** 2).sum()) / sxx
    se = raw * np.sqrt(G / (G - 1) * (n - 1) / (n - g.max() - 2))
    S = np.array(list(itertools.product([-1., 1.], repeat=G)))[:, c] * z
    P, C = np.eye(g.max() + 1)[g], np.eye(G)[c]
    S = S - (S * w) @ P / (w @ P) @ P.T
    bs = (S * w * x).sum(1) / sxx
    ts = bs / (np.sqrt((((S - bs[:, None] * x) * w * x) @ C) ** 2 @ np.ones(G)) / sxx)
    return dict(b=b, lo=b - T975[G - 1] * se, hi=b + T975[G - 1] * se, p_wild=(np.abs(ts) >= abs(b / raw) - 1e-9).mean(),
                countries=G, pairs=n)


def slope_country_effects(r, y):
    w = np.sqrt((r.kg_year / r.groupby("iso").kg_year.transform("sum")).values)[:, None]
    F = np.column_stack([pd.get_dummies(r["prod"], dtype=float), pd.get_dummies(r.iso, dtype=float).iloc[:, 1:]])
    c = pd.factorize(r.iso)[0]
    res = lambda v: (v[:, None] * w)[:, 0] - (F * w) @ np.linalg.lstsq(F * w, v * w[:, 0], rcond=None)[0]
    x, z = res(r.s.values), res(r[y].values)
    b, G, n, k = (x * z).sum() / (x * x).sum(), c.max() + 1, len(r), F.shape[1] + 1
    se = np.sqrt(G / (G - 1) * (n - 1) / (n - k) * (np.bincount(c, x * (z - b * x)) ** 2).sum()) / (x * x).sum()
    return dict(b=b, lo=b - T975[G - 1] * se, hi=b + T975[G - 1] * se, p_wild=np.nan, countries=G, pairs=n)


def estimates(P):
    kcl = lambda f: (lambda r: r[r["prod"] == KCL].reset_index(drop=True))(
        P.pairs(f, "by", base=12, share=P.share_before(f, "by")))
    spec = [("main", "total", P.pairs, "y"), ("main", "supplier", P.pairs, "yr"),
            ("kcl_belarus", "total", kcl, "y"), ("kcl_belarus", "supplier", kcl, "yr"),
            ("without_brazil", "total", lambda f: P.pairs(f, out=("BOL", "BRA")), "y"),
            ("with_bolivia", "total", lambda f: P.pairs(f, out=()), "y")]
    rows = []
    for name, outcome, pairs, y in spec:
        false = [slope(pairs(f), y)["b"] for f in FALSE]
        rows.append(dict(sample=name, outcome=outcome, **slope(pairs(SHOCK), y), false_min=min(false),
                         false_mean=np.mean(false), false_max=max(false)))
    rows.append(dict(sample="country_effects", outcome="total", **slope_country_effects(P.pairs(SHOCK), "y")))
    return pd.DataFrame(rows)


def variants(P):
    """Total purchases, main sample, one element changed at a time. in_protocol: listed in the protocol before estimating."""
    r, a = P.pairs(SHOCK), slice(0, idx("202003"))
    w = np.nansum(P.v["w"][:, a], 1)
    early = np.nansum(P.v["rb"][:, a], 1) / np.where(w > 0, w, np.nan)
    strict = r[r.imputed == 0].reset_index(drop=True)
    spec = [("24_months", 1, P.pairs(SHOCK, post=24), "y", "country"),
            ("equal_weight_per_pair", 1, r, "y", "equal"),
            ("weighted_by_volume", 1, r, "y", "volume"),
            ("midpoint_growth", 1, r, "ym", "country"),
            ("share_201801_202002", 1, P.pairs(SHOCK, share=early), "y", "country"),
            ("from_202112", 1, P.pairs(idx("202112")), "y", "country"),
            ("12_month_base", 1, P.pairs(SHOCK, base=12), "y", "country"),
            ("no_imputed_kg", 1, strict[strict.groupby("prod").iso.transform("size") >= 3].reset_index(drop=True), "y", "country"),
            ("no_imputed_kg_any_product", 0, strict, "y", "country"),
            ("imputed_kg_up_to_10pct", 0, r[r.imputed <= .1].reset_index(drop=True), "y", "country"),
            ("months_13_24", 0, P.pairs(SHOCK, skip=12), "y", "country"),
            ("from_202108", 0, P.pairs(idx("202108")), "y", "country")]
    return pd.DataFrame([dict(variant=n, in_protocol=k, **slope(z, y, c)) for n, k, z, y, c in spec])


def checks(P, n=4999, seed=20261223):
    """The protocol's other controls on the main estimate: two permutation tests, leaving out one country or one product,
    and false dates with a 12-month base from January 2019."""
    r = P.pairs(SHOCK)
    w = (r.kg_year / r.groupby("iso").kg_year.transform("sum")).values
    g, (c, u) = pd.factorize(r["prod"])[0], pd.factorize(r.iso)
    s, z, b = r.s.values, within(r.y.values, g, w), slope(r, "y")["b"]
    M = np.eye(g.max() + 1)[g]

    def p_value(X):
        X = X - (X * w) @ M / (w @ M) @ M.T
        return (1 + (np.abs((X * w * z).sum(1) / (X * X * w).sum(1)) >= abs(b)).sum()) / (n + 1)

    R, o, X = np.random.default_rng(seed), np.argsort(g, kind="stable"), np.empty((n, len(r)))
    for i in range(n):  # shares reshuffled across countries within each product
        X[i, o] = s[np.lexsort((R.random(len(r)), g))]
    R, T = np.random.default_rng(seed), np.full((len(u), g.max() + 1), np.nan)
    T[c, g] = s  # each country gets another's whole basket of shares; product mean where the other lacks the product
    T = np.where(np.isnan(T), np.nanmean(T, 0), T)
    Y = np.array([T[R.permutation(len(u))[c], g] for _ in range(n)])
    out = {k: [slope(r[r[k] != v].reset_index(drop=True), "y")["b"] for v in r[k].unique()] for k in ("iso", "prod")}
    f12 = [slope(P.pairs(f, base=12), "y")["b"] for f in range(idx("201901"), idx("202103") + 1)]
    return pd.DataFrame([("p_permutation_within_product", p_value(X)), ("p_permutation_country_baskets", p_value(Y)),
                         ("leave_one_country_min", min(out["iso"])), ("leave_one_country_max", max(out["iso"])),
                         ("leave_one_product_min", min(out["prod"])), ("leave_one_product_max", max(out["prod"])),
                         ("false_dates_12_month_base_min", min(f12)), ("false_dates_12_month_base_max", max(f12))],
                        columns=["item", "value"])


def belarus_kcl(P):
    """Potassium chloride bought from Belarus by the ten countries together: 12 months from March 2022 against each base."""
    k = ((P.keys["prod"] == KCL) & P.keys.iso.isin(P.pairs(SHOCK, "by", base=12).query("prod == @KCL").iso)).values
    x, w, q = P.v["by"][k], P.v["w"][k], slice(SHOCK, SHOCK + 12)
    return pd.DataFrame([dict(base_months=n, countries=int(k.sum()), share_blr=x[:, b].sum() / w[:, b].sum(),
                              change_blr=x[:, q].sum() / 12 / (x[:, b].sum() / n) - 1,
                              change_total=w[:, q].sum() / 12 / (w[:, b].sum() / n) - 1)
                         for n in (12, 24) for b in [slice(SHOCK - n, SHOCK)]])


def countries(P):
    """Change of total purchases and of purchases from Russia and Belarus, 12 months from March 2022 against the base."""
    r = P.pairs(SHOCK)
    r["dw"], r["x"], r["dx"] = r.y * r.kg_year, r.s * r.kg_year, r.yr * r.kg_year
    groups = [(i, r[r.iso == i]) for i in sorted(r.iso.unique())] + [("ALL", r), ("ALL_BUT_BRA", r[r.iso != "BRA"])]
    return pd.DataFrame([dict(area=n, pairs=len(z), base_kt_year=z.kg_year.sum() / 1e6,
                              share_rus_blr=z.x.sum() / z.kg_year.sum(), change_total=z.dw.sum() / z.kg_year.sum(),
                              change_rus_blr=z.dx.sum() / z.x.sum()) for n, z in groups])


def main():
    d, nfiles = load("--inventory" in sys.argv)
    P = Panel(d)
    cov = pd.DataFrame([("responses", nfiles), ("rows", len(d)), ("countries", 10), ("false_dates", len(FALSE)),
                        ("world_rows", int((d.partner == "w").sum())),
                        ("world_rows_without_net_weight", int(((d.partner == "w") & ~(d.netWgt > 0)).sum()))],
                       columns=["item", "value"])
    new = {"estimates.csv": estimates(P).round(4), "countries.csv": countries(P).round(4), "coverage.csv": cov,
           "variants.csv": variants(P).round(4), "belarus_kcl.csv": belarus_kcl(P).round(4),
           "checks.csv": checks(P).round(6)}
    if "--write" in sys.argv:
        OUT.mkdir(parents=True, exist_ok=True)
        for f, t in new.items():
            t.to_csv(OUT / f, index=False, lineterminator="\n")
        (OUT / "SHA256SUMS").write_text("".join(
            f"{hashlib.sha256((OUT / f).read_bytes()).hexdigest()}  {f}\n" for f in sorted(new)))
        print(f"wrote {OUT}")
        return
    for f, t in new.items():
        old = pd.read_csv(OUT / f)
        a, b = t.select_dtypes("number"), old.select_dtypes("number")
        same = list(t.columns) == list(old.columns) and len(t) == len(old) and \
            np.allclose(a, b, atol=1.5e-4, rtol=0, equal_nan=True) and \
            t.select_dtypes(exclude="number").equals(old.select_dtypes(exclude="number"))
        if not same:
            raise SystemExit(f"REGION CHECK FAILED: {f} differs from results/region/{f}")
    print("REGION CHECK OK: results/region/ reproduced from the raw responses")


if __name__ == "__main__":
    main()
