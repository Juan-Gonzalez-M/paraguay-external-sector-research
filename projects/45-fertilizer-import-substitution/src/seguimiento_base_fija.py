#!/usr/bin/env python3
"""Follow-up of the 2022 episodes: 2023 against the same fixed 2020-2021 reference, from released aggregates only.

Usage: seguimiento_base_fija.py [--check] [RESULTS_DIR]

The 2022 episodes use the reference 2020-2021; the 2023 candidate of the main rule uses 2021-2022 (a moving
reference), so its ratio is not comparable with 2022. This script recomputes, for IC04, the ratio R = G/D of
analizar.candidate_table for 2023 against the fixed reference 2020-2021, with the 2022 leader of that reference.
It reads only the published, suppressed tables RESULTS_DIR/anual_origen.csv and RESULTS_DIR/soporte.csv (default:
results/), so it runs without the customs files. It is a descriptive follow-up, not an episode rule.

Where the leader has no published 2023 cell, its 2023 kilograms lie between 0 and the pooled OTHER_SUPPRESSED group
of that product-year; the leader's fall and R are monotone in that value, so both are reported as bounds (equal
when the leader's cell is published). Nothing beyond the published cells is used, so nothing new is disclosed.

Without --check, writes results/seguimiento/seguimiento_2023_base_fija.csv and results/seguimiento/SHA256SUMS.
With --check, recomputes from RESULTS_DIR and fails unless the bytes equal the published file and its SHA-256.
"""
import hashlib, io, sys
from pathlib import Path
import pandas as pd

PROJECT = Path(__file__).resolve().parents[1]
OUT = PROJECT / 'results' / 'seguimiento'
NAME = 'seguimiento_2023_base_fija.csv'
PRODUCTS = {310210: 'Urea', 310420: 'Cloruro de potasio', 310530: 'Fosfato diamónico'}
POP, BASE, YEAR, OTHER = 'IC04', (2020, 2021), 2023, 'OTHER_SUPPRESSED'


def follow_up(results):
    a = pd.read_csv(results / 'anual_origen.csv', keep_default_na=False)
    s = pd.read_csv(results / 'soporte.csv', keep_default_na=False)
    a, s = a[a.poblacion == POP], s[s.poblacion == POP]
    rows = []
    for hs, name in PRODUCTS.items():
        for y in BASE + (YEAR,):
            ok = s[(s.hs6 == hs) & (s.anio == y)].admisible.astype(str)
            if len(ok) != 1 or ok.iloc[0] != 'True':
                raise SystemExit(f'{hs} {y}: not an admissible product-year')
        t = a[a.hs6 == hs].copy()
        t = t[t.anio.isin(BASE + (YEAR,))]
        if (t.kg == '').any():
            raise SystemExit(f'{hs}: a withheld kg cell in {BASE} or {YEAR}; the ratio is not computable')
        t['kg'] = t.kg.astype(float)
        ref = t[t.anio.isin(BASE)].groupby('origen').kg.sum() / len(BASE)
        named = ref.drop(OTHER, errors='ignore')
        top = named.max()
        if (named == top).sum() != 1 or ref.get(OTHER, 0.0) >= top:
            raise SystemExit(f'{hs}: the reference leader is not identified from published cells')
        leader = named.idxmax()
        if not (t[(t.anio.isin(BASE)) & (t.origen == leader)].shape[0] == len(BASE)):
            raise SystemExit(f'{hs}: the leader is not published in every reference year')
        now = t[t.anio == YEAR].set_index('origen').kg
        published = leader in now.index
        qs = [now[leader]] if published else [0.0, float(now.get(OTHER, 0.0))]
        total_ref, total_now, other_ref = ref.sum(), now.sum(), ref.sum() - top
        falls = [(top - q) / top for q in qs]
        ratios = [((total_now - q) - other_ref) / (top - q) for q in qs]
        rows.append(dict(poblacion=POP, hs6=hs, producto=name, anio=YEAR, referencia='2020-2021', lider=leader,
                         cuota_lider_referencia=top / total_ref, lider_publicado=published,
                         caida_lider_min=min(falls), caida_lider_max=max(falls),
                         sustitucion_min=min(ratios), sustitucion_max=max(ratios),
                         cambio_total=total_now / total_ref - 1))
    buf = io.StringIO()
    pd.DataFrame(rows).to_csv(buf, index=False, float_format='%.12g', lineterminator='\n')
    return buf.getvalue().encode('utf8')


def sha(b): return hashlib.sha256(b).hexdigest()


def check(results=PROJECT / 'results'):
    new = follow_up(Path(results))
    pub = (OUT / NAME).read_bytes()
    listed = dict(reversed(l.split(None, 1)) for l in (OUT / 'SHA256SUMS').read_text().splitlines())
    return new == pub and listed.get(NAME) == sha(pub) and len(listed) == 1


def main():
    args = sys.argv[1:]
    mode = args.pop(0) if args and args[0] == '--check' else None
    if len(args) > 1: sys.exit(__doc__)
    results = Path(args[0]) if args else PROJECT / 'results'
    if mode:
        ok = check(results)
        print(f'{NAME}: ' + ('reproduced from ' if ok else 'DIFFERS from ') + str(results))
        sys.exit(0 if ok else 1)
    data = follow_up(results)
    OUT.mkdir(exist_ok=True)
    (OUT / NAME).write_bytes(data)
    (OUT / 'SHA256SUMS').write_text(f'{sha(data)}  {NAME}\n')


if __name__ == '__main__':
    main()
