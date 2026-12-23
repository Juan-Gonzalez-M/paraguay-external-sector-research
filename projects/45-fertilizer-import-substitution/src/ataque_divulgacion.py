#!/usr/bin/env python3
"""Negative control of the disclosure control: three attacks on the published tables.

Usage: ataque_divulgacion.py PUBLISHED ORACLE

PUBLISHED holds the 12 released CSVs; ORACLE the same CSVs before suppression (the analysis and the
decomposition, computed with all rows). The oracle is only used to know which cells exist (the documented
conservative assumption: the attacker knows which cells are non-zero) and to tell whether a value
computed from the published tables equals a protected cell (a cell of one declaration row, or a withheld
product total) to the output precision (0.01 kg or USD: the computed value, rounded to two decimals, equals the cell).
Exit status 1 if any attack succeeds.

 1. Decomposition: entrada_grupos x current IC04 total is the FOB of the entering origin x position groups,
    salida_grupos x reference total that of the exiting ones; with the visible position cells, the
    OTHER_SUPPRESSED rows (each written only with the grouped cells of its year x position: the visible
    origins are already excluded from it) and the annual origin cells, solve for the hidden position cells.
 2. Maximum share with the leader: when a product total is withheld but cuota_maxima and the leader's
    published cell are not, total = leader kg / cuota_maxima.
 3. HHI with sum and sum of squares: total minus visible origins gives the sum of the hidden origins and
    HHI x total^2 minus the visible squares their sum of squares; with one or two hidden origins
    (origenes minus visible origins) both are solved. One hidden origin is a recovery by origin
    ('hhi_origen'); two give an unlabeled pair ('hhi_par': the two values, but not which origin has which),
    unless both roots are equal at the output precision (then a recovery by origin of both). Both kinds
    count as a disclosure. Also applied to hhi_actual in candidatos*.csv.
These are the attacks found in the audit; they are not an exhaustive search of non-linear channels.
"""
import csv, sys
from collections import defaultdict
from pathlib import Path
import numpy as np

OTHER = 'OTHER_SUPPRESSED'
DIGITS = 2  # declared output precision of kg and fob: 0.01


def same(x, v):
    """x equals the published-precision value v once rounded to the output precision."""
    return round(x, DIGITS) == round(v, DIGITS)


def read(p):
    with open(p, newline='', encoding='utf8') as f:
        return list(csv.DictReader(f))


def f(x):
    return float(x) if x not in ('', None) else None


def protected_annual(orc):
    """(pop, hs, y, origin) -> True for an annual cell of one row, or an origin whose IC09-only part has one row."""
    rows = {(r['poblacion'], r['hs6'], r['anio'], r['origen']): r for r in orc['anual_origen.csv']}
    out = set()
    for (pop, hs, y, o), r in rows.items():
        if int(r['filas']) == 1: out.add((pop, hs, y, o))
        a = rows.get(('IC04', hs, y, o)); b = rows.get(('IC04_IC09', hs, y, o))
        if b and (int(b['filas']) - (int(a['filas']) if a else 0)) == 1: out.add(('IC04_IC09', hs, y, o))
    return rows, out


def attack_decomposition(pub, orc):
    hits = []
    tot = {(r['poblacion'], r['hs6'], r['anio']): f(r['kg']) for r in pub['concentracion.csv']}
    ppub = [r for r in pub['composicion_posicion.csv'] if r['poblacion'] == 'IC04']
    porc = [r for r in orc['composicion_posicion.csv'] if r['poblacion'] == 'IC04']
    apub = {(r['hs6'], r['anio'], r['origen']): f(r['fob']) for r in pub['anual_origen.csv'] if r['poblacion'] == 'IC04'}
    for d in pub['descomposicion_valor_unitario.csv']:
        hs, t = d['hs6'], int(d['anio']); ys = [str(t - 2), str(t - 1), str(t)]
        cell = {(r['anio'], r['posicion'], r['origen']): r for r in porc if r['hs6'] == hs and r['anio'] in ys}
        vis = {(r['anio'], r['posicion'], r['origen']): f(r['fob']) for r in ppub if r['hs6'] == hs and r['anio'] in ys and r['origen'] != OTHER}
        oth = {(r['anio'], r['posicion']): f(r['fob']) for r in ppub if r['hs6'] == hs and r['anio'] in ys and r['origen'] == OTHER}
        hidden = [k for k in cell if k not in vis]
        if not hidden: continue
        idx = {k: i for i, k in enumerate(hidden)}; A, b = [], []

        def eq(keys, rhs):
            row = np.zeros(len(hidden)); known = 0.0
            for k, w in keys:
                if k in idx: row[idx[k]] += w
                else: known += w * vis[k]
            if row.any(): A.append(row); b.append(rhs - known)
        for (y, p), v in oth.items():
            if v is not None: eq([(k, 1) for k in cell if k[:2] == (y, p) and k not in vis], v)  # grouped cells only
        for y in ys:
            for o in {k[2] for k in cell if k[0] == y}:
                v = apub.get((hs, y, o))
                if v is not None: eq([(k, 1) for k in cell if k[0] == y and k[2] == o], v)
        aorc = {(r['anio'], r['origen']) for r in orc['anual_origen.csv'] if r['poblacion'] == 'IC04' and r['hs6'] == hs and r['anio'] in ys}
        for y in ys:  # annual OTHER_SUPPRESSED row = sum of the origins not shown in the annual table
            v = apub.get((hs, y, OTHER))
            hid_o = {o for (yy, o) in aorc if yy == y and (hs, y, o) not in apub}
            if v is not None and hid_o: eq([(k, 1) for k in cell if k[0] == y and k[2] in hid_o], v)
        grp = lambda y: {(k[1], k[2]) for k in cell if k[0] == y}
        now, b1, b2 = grp(ys[2]), grp(ys[1]), grp(ys[0])
        qt = tot.get(('IC04', hs, ys[2])); qb = [tot.get(('IC04', hs, y)) for y in ys[:2]]
        en, ex = f(d['entrada_grupos']), f(d['salida_grupos'])
        if en is not None and qt is not None:
            eq([((ys[2],) + g, 1) for g in now - b1 - b2], en * qt)
        if ex is not None and None not in qb:
            q = sum(qb) / 2
            eq([((y,) + g, 0.5) for g in (b1 | b2) - now for y in ys[:2] if (y,) + g in cell], -ex * q)
        if not A: continue
        A, b = np.array(A), np.array(b)
        sol = np.linalg.lstsq(A, b, rcond=None)[0]
        _, S, Vt = np.linalg.svd(A, full_matrices=False); B = Vt[:int((S > 1e-9 * S[0]).sum())]
        for k, i in idx.items():
            e = np.zeros(len(hidden)); e[i] = 1
            if np.linalg.norm(e - B.T @ (B @ e)) > 1e-7: continue
            r = cell[k]
            if int(r['filas']) == 1 and same(sol[i], float(r['fob'])):
                hits.append(('descomposicion', hs, t, k))
    return hits


def attack_max_share(pub, orc):
    hits = []
    lead = {(r['poblacion'], r['hs6'], r['anio'], r['origen']): f(r['kg']) for r in pub['anual_origen.csv']}
    ot = {(r['poblacion'], r['hs6'], r['anio']): float(r['kg']) for r in orc['concentracion.csv']}
    for r in pub['concentracion.csv']:
        if r['kg'] == '' and r['cuota_maxima'] != '' and lead.get((r['poblacion'], r['hs6'], r['anio'], r['lider'])):
            T = lead[(r['poblacion'], r['hs6'], r['anio'], r['lider'])] / float(r['cuota_maxima'])
            k = (r['poblacion'], r['hs6'], r['anio'])
            if same(T, ot[k]): hits.append(('cuota_maxima', k))
    return hits


def attack_hhi(pub, orc):
    hits = []
    rows, prot = protected_annual(orc)
    con = {(r['poblacion'], r['hs6'], r['anio']): r for r in pub['concentracion.csv']}
    vis = defaultdict(dict)
    for r in pub['anual_origen.csv']:
        if r['origen'] != OTHER: vis[(r['poblacion'], r['hs6'], r['anio'])][r['origen']] = r
    targets = []
    for k, r in con.items():
        targets += [(k, 'kg', r['hhi_kg'], 'concentracion'), (k, 'fob', r['hhi_fob'], 'concentracion')]
    for name in ['candidatos.csv', 'candidatos_sensibilidades.csv', 'episodios.csv']:
        for r in pub[name]:
            targets.append(((r['poblacion'], r['hs6'], r['anio']), 'kg', r['hhi_actual'], name))
    for k, col, h, where in targets:
        c = con.get(k)
        if h in ('', None) or c is None or c[col] == '': continue
        T = float(c[col]); v = [float(x[col]) for x in vis[k].values()]
        n = int(c['origenes']) - len(v); S = T - sum(v); Q = float(h) * T * T - sum(x * x for x in v)
        if n == 1: cand = [S]
        elif n == 2:
            disc = 2 * Q - S * S
            if disc < -1e-6 * max(1.0, S * S): continue
            r_ = np.sqrt(max(disc, 0.0)); cand = [(S + r_) / 2, (S - r_) / 2]
        else: continue
        hid = [o for (p, hs, y, o) in rows if (p, hs, y) == k and o not in vis[k]]
        labeled = n == 1 or same(cand[0], round(cand[1], DIGITS))
        match = [o for x in cand for o in hid if (k + (o,)) in prot and same(x, float(rows[k + (o,)][col]))]
        if labeled:
            hits += [('hhi_origen', where, k, o, col) for o in dict.fromkeys(match)]
        elif match:  # the pair is identified, not the origin of each value
            hits.append(('hhi_par', where, k, tuple(sorted(hid)), col))
    return hits


def attacks(published, oracle):
    names = ['anual_origen.csv', 'composicion_posicion.csv', 'concentracion.csv', 'candidatos.csv',
             'candidatos_sensibilidades.csv', 'episodios.csv', 'descomposicion_valor_unitario.csv']
    pub = {n: read(Path(published) / n) for n in names}
    orc = {n: read(Path(oracle) / n) for n in ['anual_origen.csv', 'composicion_posicion.csv', 'concentracion.csv']}
    return attack_decomposition(pub, orc) + attack_max_share(pub, orc) + attack_hhi(pub, orc)


if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    h = attacks(*sys.argv[1:])
    for x in h: print('RECOVERED', *x)  # identifiers only, never the recovered value
    by = {c: sum(x[0] == c for x in h) for c in ('descomposicion', 'cuota_maxima', 'hhi_origen', 'hhi_par')}
    print(f'{len(h)} disclosures by the tested attacks ({by})')
    sys.exit(1 if h else 0)
