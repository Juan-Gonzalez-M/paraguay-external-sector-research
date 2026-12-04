#!/usr/bin/env python3
"""Disclosure control of the published tables: no kg or fob of a single declaration row is shown
or recoverable by difference.

Usage: suprimir.py ANALYSIS DECOMPOSITION OUT

Reads the 12 CSVs written by analizar.py and descomponer.py (computed with all rows) and writes the
12 published CSVs to OUT. The analysis itself is not changed: episodes, shares and decomposition are
computed on all public DNA rows; only what is published is coarsened.

Rule (threshold: one declaration row; 'filas' counts declaration rows, not declarants, which the DNA
does not identify):
 1. Primary: in anual_origen, mensual_origen and composicion_posicion, an origin whose cell has
    filas == 1 in IC04 or in IC04+IC09, or whose IC09-only part (IC04+IC09 minus IC04) has one row,
    is moved into the row origen = OTHER_SUPPRESSED of its slice (product-year, product-year-month or
    product-year-position). The same origins are grouped in both populations, so totals are kept.
 2. Complementary: more origins are grouped (the smallest cell of the same slice, the same origin in
    another month or position, or the origin in the annual table) until no protected value is a
    linear combination of the published values. The check is exact linear algebra per product-year:
    unknowns are the IC04 and IC09-only cells by origin x month and origin x position, linked by the
    annual totals; every published row (and the identity month total = position total) is an
    equation; a protected value is recoverable iff its functional lies in the row space.
    The conservative assumption is that the attacker knows which cells are non-zero.
 3. Analytic tables: leader cells used by candidatos*.csv / episodios.csv are never chosen as
    complementary cells. Fields that are functions of a grouped leader cell (kg_lider_actual,
    caida_lider, perdida_lider_kg, ganancia_otros_kg, sustitucion; kg_lider_previo and
    cuota_lider_previa for the reference; kg_lider_t1 for the next year) are left empty. In
    descomposicion_valor_unitario.csv, entrada_grupos and salida_grupos are left empty when the
    entering or exiting groups hold a single declaration row (their sum stays recoverable from the
    identity, and that sum always spans more than one row; asserted).
 4. Non-linear margins, by conservative blanking (session 11, after the audit showed that the HHI, the
    maximum share and the decomposition gave back protected cells): hhi_kg, hhi_fob and cuota_maxima of
    concentracion.csv are left empty in every product-year with a grouped origin or a withheld total,
    and so are hhi_actual / hhi_previo in candidatos*.csv and episodios.csv when the current / any
    reference year is such a year. In descomposicion_valor_unitario.csv the four terms and the residual
    are left empty when any origin x position group of the three years is grouped in
    composicion_posicion.csv (the entering and exiting terms add linear equations on those cells and the
    within and composition terms non-linear ones). Only the published totals, unit values and group
    counts remain.
 5. Negative control: code/ataque_divulgacion.py repeats the audit's three attacks (decomposition,
    maximum share with the leader, HHI with sum and sum of squares) on the output; any recovery stops the
    run. This is not an exhaustive search of non-linear channels; see DATA_SOURCES.md.
"""
import csv, json, sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
import numpy as np

OTHER = 'OTHER_SUPPRESSED'
DETAIL = {'A': ('anual_origen.csv', None), 'M': ('mensual_origen.csv', 'mes'), 'P': ('composicion_posicion.csv', 'posicion')}
CAND = ['candidatos.csv', 'candidatos_sensibilidades.csv', 'episodios.csv']
DEC = 'descomposicion_valor_unitario.csv'
ALL = ['anual_origen.csv', 'candidatos.csv', 'candidatos_sensibilidades.csv', 'composicion_posicion.csv',
       'concentracion.csv', 'contabilidad_seleccion.csv', 'episodios.csv', 'etiquetas_origen.csv',
       'mensual_origen.csv', 'sensibilidades.csv', 'soporte.csv', DEC]
POPS = {'IC04': (4,), 'IC04_IC09': (4, 9)}
UNRESOLVED = []  # protected values no grouping or OTHER blanking can hide (e.g. a one-row IC09 year total)


def read(p):
    with open(p, newline='', encoding='utf8') as f:
        r = csv.DictReader(f); return r.fieldnames, list(r)


def write(p, fields, rows):
    with open(p, 'w', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n'); w.writeheader(); w.writerows(rows)


def cells(tabs):
    """cell[(L, pop, hs, y, s, o)] = (kg, fob, filas) with Decimal sums; s = '' for the annual table."""
    out = {}
    for L, (name, sc) in DETAIL.items():
        for r in tabs[name][1]:
            assert r['origen'] != OTHER, 'input already suppressed'
            out[(L, r['poblacion'], r['hs6'], r['anio'], r[sc] if sc else '', r['origen'])] = (
                Decimal(r['kg']), Decimal(r['fob']), int(r['filas']))
    return out


def ic09(c, L, hs, y, s, o):
    """Rows of the IC09-only part of a cell (IC04+IC09 minus IC04)."""
    b = c.get((L, 'IC04_IC09', hs, y, s, o)); a = c.get((L, 'IC04', hs, y, s, o))
    return (b[2] if b else 0) - (a[2] if a else 0)


class System:
    """Linear system of one product-year: unknown cells and published equations."""
    def __init__(self, c, hs, y):
        self.c, self.hs, self.y = c, hs, y
        self.slices = defaultdict(set)   # (L, s) -> origins present in either population
        for (L, pop, h, yy, s, o) in c:
            if h == hs and yy == y: self.slices[(L, s)].add(o)
        self.var = {}
        for (L, s), origins in self.slices.items():
            if L == 'A': continue
            for o in origins:
                if (L, 'IC04', hs, y, s, o) in c: self.var[(L, 4, o, s)] = len(self.var)
                if ic09(c, L, hs, y, s, o) > 0: self.var[(L, 9, o, s)] = len(self.var)
        self.n = len(self.var)

    def f(self, L, parts, o, s):
        v = np.zeros(self.n)
        for (LL, part, oo, ss), i in self.var.items():
            if part in parts and oo == o and (LL == L and ss == s or L == 'A' and LL == 'M'): v[i] = 1
        return v

    def protected(self):
        out = []
        for (L, s), origins in self.slices.items():
            for o in sorted(origins):
                for pop, parts in POPS.items():
                    x = self.c.get((L, pop, self.hs, self.y, s, o))
                    if x and x[2] == 1: out.append(((L, s, o, pop), self.f(L, parts, o, s)))
                if ic09(self.c, L, self.hs, self.y, s, o) == 1: out.append(((L, s, o, 'IC09'), self.f(L, (9,), o, s)))
        return out

    def equations(self, G):
        eqs = []
        parts_o = {(p, o) for (L, p, o, s) in self.var}
        for p, o in parts_o:  # month total = position total = annual cell
            eqs.append(self.f('A', (p,), o, '') - sum((self.f('P', (p,), o, s) for (L, s) in self.slices if L == 'P'), np.zeros(self.n)))
        for (L, s), origins in self.slices.items():
            g = G.get((L, s), set())
            for pop, parts in POPS.items():
                present = [o for o in origins if (L, pop, self.hs, self.y, s, o) in self.c]
                for o in present:
                    if o not in g: eqs.append(self.f(L, parts, o, s))
                if any(o in g for o in present) and not G.get(('X', L, s, pop)):
                    eqs.append(sum((self.f(L, parts, o, s) for o in present if o in g), np.zeros(self.n)))
                if L == 'A' and not G.get(('T', pop)):  # product total, published in concentracion.csv
                    eqs.append(sum((self.f(L, parts, o, s) for o in present), np.zeros(self.n)))
        return np.array(eqs)

    def recoverable(self, G, prot):
        P = self.equations(G)
        _, S, Vt = np.linalg.svd(P, full_matrices=False)
        B = Vt[:int((S > 1e-9 * S[0]).sum())]
        return [k for k, v in prot if np.linalg.norm(v - B.T @ (B @ v)) <= 1e-7 * np.linalg.norm(v)]


PRIME = 2147483647


def exact_recoverable(P, prot):
    """Same test in exact modular arithmetic (P has small integer entries; the rank over GF(p) equals
    the rank over the rationals unless p divides a minor, which is negligible for p = 2^31 - 1).
    Independent of floating point; used as the final assertion."""
    M = np.mod(np.rint(P).astype(np.int64), PRIME); basis = {}  # pivot column -> normalized row
    for row in M:
        row = row.copy()
        for col, b in basis.items():
            if row[col]: row = (row - row[col] * b) % PRIME
        nz = np.nonzero(row)[0]
        if len(nz):
            piv = nz[0]; row = (row * pow(int(row[piv]), PRIME - 2, PRIME)) % PRIME
            for col in list(basis):
                if basis[col][piv]: basis[col] = (basis[col] - basis[col][piv] * row) % PRIME
            basis[piv] = row
    out = []
    for k, v in prot:
        r = np.mod(np.rint(v).astype(np.int64), PRIME)
        for col, b in basis.items():
            if r[col]: r = (r - r[col] * b) % PRIME
        if not r.any(): out.append(k)
    return out


def kg_of(c, L, hs, y, s, o):
    x = c.get((L, 'IC04_IC09', hs, y, s, o)) or c.get((L, 'IC04', hs, y, s, o))
    return x[0] if x else Decimal(0)


def decide(c, fixed):
    """Grouped origins G[(hs, y)][(L, s)], blanked OTHER rows G[...][('X', L, s, pop)] and suppressed
    population totals G[...][('T', pop)]; returns (G, number of complementary steps).
    Greedy: each step takes the first recoverable protected value and applies, among the candidate
    actions, the one that leaves the fewest recoverable values (ties: lowest cost). The annual table is
    only touched for annual protected values (smallest non-leader cell); monthly and position values
    are protected inside their own level (another origin of the slice, the same origin in another
    slice, or, at higher cost, an empty OTHER row)."""
    G, ncomp = {}, 0
    for hs, y in sorted({(k[2], k[3]) for k in c}):
        sy = System(c, hs, y); g = defaultdict(set)
        for (L, s), origins in sy.slices.items():
            for o in origins:
                if any((c.get((L, p, hs, y, s, o)) or (0, 0, 0))[2] == 1 for p in POPS) or ic09(c, L, hs, y, s, o) == 1:
                    g[(L, s)].add(o)
        prot = sy.protected(); bad = sy.recoverable(g, prot)
        for _ in range(2000):
            if not bad: break
            L0, s0, o, _pop = bad[0]
            actions = []  # (cost, [(key, member)])
            linked = [(L0, s0)] + ([(LL, ss) for (LL, ss), og in sorted(sy.slices.items()) if LL != 'A' and o in og]
                                   if L0 == 'A' else [])
            for L, s in linked:
                free = sorted((kg_of(c, L, hs, y, s, oo), oo) for oo in sy.slices[(L, s)]
                              if oo not in g[(L, s)] and not (L == 'A' and (hs, y, oo) in fixed))
                if free: actions.append((10 if L == 'A' else 1, [((L, s), free[0][1])]))
                if L != 'A' and o not in g[(L, s)]: actions.append((1, [((L, s), o)]))
                if L != 'A':
                    other = sorted((kg_of(c, L, hs, y, ss, o), ss) for (LL, ss), og in sy.slices.items()
                                   if LL == L and ss != s and o in og and o not in g[(LL, ss)])
                    if other: actions.append((1, [((L, other[0][1]), o)]))
            # Empty OTHER rows (needed when, e.g., the whole IC09 part of a month is one row, so the
            # difference between the two populations' month totals reveals it), plus the same in another
            # slice of the level so that the annual total does not recover it.
            for L, s in linked:
                if L == 'A': continue
                for pop in POPS:
                    has = lambda ss: any((L, pop, hs, y, ss, oo) in c for oo in g[(L, ss)])
                    if has(s) and not g[('X', L, s, pop)]: actions.append((3, [(('X', L, s, pop), '*')]))
                    other = sorted((sum(kg_of(c, L, hs, y, ss, oo) for oo in g[(L, ss)]), ss) for (LL, ss) in list(sy.slices)
                                   if LL == L and ss != s and has(ss) and not g[('X', L, ss, pop)])
                    if g[('X', L, s, pop)] and other: actions.append((3, [(('X', L, other[0][1], pop), '*')]))
            # Last resort for an annual IC09-only value: the IC04 and IC04+IC09 product totals differ by one
            # row, so the IC04+IC09 total of the year is withheld (concentracion and the candidates that use
            # it) and its annual OTHER row left empty.
            if L0 == 'A' and _pop == 'IC09' and not g[('T', 'IC04_IC09')]:
                actions.append((50, [(('T', 'IC04_IC09'), '*'), (('X', 'A', '', 'IC04_IC09'), '*')]))
            best = None
            for cost, act in actions:
                gg = defaultdict(set, {k: set(v) for k, v in g.items()})
                for key, oo in act: gg[key].add(oo)
                if ('X', 'A', '', 'IC04_IC09') in [k for k, _ in act] and not gg[('A', '')]:
                    continue
                bb = sy.recoverable(gg, prot)
                if best is None or (len(bb), cost) < (len(best[1]), best[2]): best = (gg, bb, cost)
            if best is None or len(best[1]) >= len(bad) and best[2] >= 50:
                UNRESOLVED.append((hs, y, bad[0])); prot = [(k, v) for k, v in prot if k != bad[0]]; bad = bad[1:]; continue
            g, bad = best[0], best[1]; ncomp += 1
        else:
            raise SystemExit(f'complementary suppression did not converge for {hs} {y}')
        G[(hs, y)] = {k: v for k, v in g.items() if v}
        left = exact_recoverable(sy.equations(g), sy.protected())
        if left: raise SystemExit(f'exact check: protected values still recoverable in {hs} {y}: {left[:3]}')
    return G, ncomp


def fixed_leaders(tabs, c):
    """(hs, y, origin) leader cells read by the analytic tables, unless they are themselves protected."""
    fx = set()
    for name in CAND:
        for r in tabs[name][1]:
            if not r['lider']: continue
            hs, t, w = r['hs6'], int(r['anio']), int(r['ventana'])
            for yy in list(range(t - w, t + 2)):
                k = (hs, str(yy), r['lider'])
                if not any(('A', p, hs, str(yy), '', r['lider']) in c for p in POPS): continue
                if any((c.get(('A', p, hs, str(yy), '', r['lider'])) or (0, 0, 0))[2] == 1 for p in POPS) \
                        or ic09(c, 'A', hs, str(yy), '', r['lider']) == 1: continue
                fx.add(k)
    for r in tabs['concentracion.csv'][1]:  # largest origin of each product-year (cuota_maxima, lider)
        fx.add((r['hs6'], r['anio'], r['lider']))
    return fx


def fmt(d):
    s = format(d.normalize(), 'f')
    return s


def suppress_detail(tabs, c, G):
    out = {}
    for L, (name, sc) in DETAIL.items():
        fields, rows = tabs[name]
        blocks = defaultdict(list); order = []
        for r in rows:
            k = (r['poblacion'], r['hs6'], r['anio'], r[sc] if sc else '')
            if k not in blocks: order.append(k)
            blocks[k].append(r)
        res = []
        for k in order:
            pop, hs, y, s = k; g = G.get((hs, y), {}).get((L, s), set())
            other = [r for r in blocks[k] if r['origen'] in g]
            res += [r for r in blocks[k] if r['origen'] not in g]
            if other:
                o = dict(other[0]); o['origen'] = OTHER
                o['kg'] = fmt(sum(Decimal(r['kg']) for r in other)); o['fob'] = fmt(sum(Decimal(r['fob']) for r in other))
                o['filas'] = str(sum(int(r['filas']) for r in other))
                if G.get((hs, y), {}).get(('X', L, s, pop)): o['kg'] = o['fob'] = ''
                assert int(o['filas']) >= 2 or o['kg'] == '', ('OTHER row of one declaration', k)
                res.append(o)
        out[name] = (fields, res)
    return out


def suppress_candidates(tabs, G):
    out, blanked = {}, []
    grouped = lambda hs, y, o: o in G.get((hs, str(y)), {}).get(('A', ''), set())
    for name in CAND:
        fields, rows = tabs[name]; res = []
        for r in rows:
            r = dict(r)
            if r['lider']:
                hs, t, w, o = r['hs6'], int(r['anio']), int(r['ventana']), r['lider']
                cols = []
                if grouped(hs, t, o): cols += ['kg_lider_actual', 'caida_lider', 'perdida_lider_kg', 'ganancia_otros_kg', 'sustitucion']
                if any(grouped(hs, yy, o) for yy in range(t - w, t)):
                    cols += ['kg_lider_previo', 'cuota_lider_previa', 'caida_lider', 'perdida_lider_kg', 'ganancia_otros_kg', 'sustitucion']
                if r.get('kg_lider_t1') and grouped(hs, t + 1, o): cols.append('kg_lider_t1')
                tot = lambda yy: G.get((hs, str(yy)), {}).get(('T', r['poblacion']))
                grp_y = lambda yy: bool(G.get((hs, str(yy)), {}).get(('A', ''))) or tot(yy)
                if grp_y(t): cols.append('hhi_actual')
                if any(grp_y(yy) for yy in range(t - w, t)): cols.append('hhi_previo')
                if tot(t): cols += ['kg_total_actual', 'ganancia_otros_kg', 'sustitucion', 'cambio_total', 'hhi_actual', 'vu_actual', 'cambio_vu']
                if any(tot(yy) for yy in range(t - w, t)):
                    cols += ['cuota_lider_previa', 'kg_total_previo', 'ganancia_otros_kg', 'sustitucion', 'cambio_total',
                             'hhi_previo', 'vu_previo', 'cambio_vu', 'cambio_total_t1']
                if tot(t + 1): cols.append('cambio_total_t1')
                for col in dict.fromkeys(cols):
                    if r[col] != '': r[col] = ''; blanked.append((name, r.get('variante', ''), r['poblacion'], hs, t, col))
                if r['episodio'] == 'True' and set(cols) & {'caida_lider', 'cuota_lider_previa'} and r['poblacion'] == 'IC04':
                    raise SystemExit(f'a main-rule episode depends on a withheld value: {name} {hs} {t}')
            res.append(r)
        out[name] = (fields, res)
    return out, blanked


def suppress_totals(tabs, G, cand):
    """concentracion.csv: withheld population totals; sensibilidades.csv: a median that would give back a
    withheld episode R is left empty."""
    fields, rows = tabs['concentracion.csv']; res = []
    for r in rows:
        r = dict(r)
        g = G.get((r['hs6'], r['anio']), {})
        if g.get(('T', r['poblacion'])):
            for col in ['kg', 'fob', 'valor_unitario', 'hhi_kg', 'hhi_fob', 'cuota_maxima']: r[col] = ''
        if g.get(('A', '')) or any(k[0] == 'T' for k in g):  # conservative: no HHI or maximum share
            for col in ['hhi_kg', 'hhi_fob', 'cuota_maxima']: r[col] = ''
        res.append(r)
    sf, srows = tabs['sensibilidades.csv']; sres = []
    cs = cand['candidatos_sensibilidades.csv'][1]; orig = tabs['candidatos_sensibilidades.csv'][1]
    for r in srows:
        r = dict(r)
        e = [(a, b) for a, b in zip(orig, cs) if a['variante'] == r['variante'] and a['episodio'] == 'True']
        hidden = [Decimal(a['sustitucion']) for a, b in e if b['sustitucion'] == '' and a['sustitucion'] != '']
        if hidden:
            v = sorted(Decimal(a['sustitucion']) for a, _ in e); n = len(v)
            middle = v[(n - 1) // 2: n // 2 + 1]
            if any(h in middle for h in hidden): r['mediana_sustitucion'] = ''
        sres.append(r)
    return {'concentracion.csv': (fields, res), 'sensibilidades.csv': (sf, sres)}


TERMS = ['dentro_grupos', 'composicion_comunes', 'entrada_grupos', 'salida_grupos', 'residuo']


def suppress_decomposition(tabs, c, G):
    fields, rows = tabs[DEC]; res, blanked = [], []
    for r in rows:
        r = dict(r); hs, t = r['hs6'], int(r['anio'])
        hidden = [(yy, s, o) for (L, pop, h, yy, s, o) in c if L == 'P' and pop == 'IC04' and h == hs
                  and yy in (str(t - 2), str(t - 1), str(t)) and o in G.get((hs, yy), {}).get(('P', s), set())]
        if hidden:
            for col in TERMS: r[col] = ''
            blanked.append((hs, t, 'grupos_agrupados', len(hidden)))
            res.append(r); continue
        groups = lambda yy: {(k[4], k[5]): v for k, v in c.items() if k[:4] == ('P', 'IC04', hs, str(yy))}
        now, b1, b2 = groups(t), groups(t - 1), groups(t - 2)
        entry = sum(v[2] for k, v in now.items() if k not in b1 and k not in b2)
        exit_ = sum(v[2] for b in (b1, b2) for k, v in b.items() if k not in now)
        assert int(r['grupos_entrada']) == len([k for k in now if k not in b1 and k not in b2])
        if entry == 1 or exit_ == 1:
            assert entry + exit_ >= 2
            for col in ['entrada_grupos', 'salida_grupos']: r[col] = ''
            blanked.append((hs, t, entry, exit_))
        res.append(r)
    return {DEC: (fields, res)}, blanked


def run(analysis, decomposition, out):
    analysis, decomposition, out = Path(analysis), Path(decomposition), Path(out)
    tabs = {n: read((decomposition if n == DEC else analysis) / n) for n in ALL}
    c = cells(tabs); fx = fixed_leaders(tabs, c)
    G, ncomp = decide(c, fx)
    new = dict(tabs); new.update(suppress_detail(tabs, c, G))
    cand, bl = suppress_candidates(tabs, G); new.update(cand); new.update(suppress_totals(tabs, G, cand))
    dec, bd = suppress_decomposition(tabs, c, G); new.update(dec)
    for r in tabs['concentracion.csv'][1]:
        if r['lider'] in G.get((r['hs6'], r['anio']), {}).get(('A', ''), set()): print('year leader grouped', r['poblacion'], r['hs6'], r['anio'], r['lider'])
    out.mkdir(parents=True, exist_ok=False)
    for n in ALL: write(out / n, *new[n])
    report = {'regla': 'filas == 1 (filas de declaración)', 'celdas_protegidas': {},
              'agrupadas': {}, 'adiciones_complementarias': ncomp,
              'campos_analiticos_vaciados': [list(map(str, x)) for x in bl],
              'descomposicion_vaciada': [list(map(str, x)) for x in bd],
              'sin_resolver': [list(map(str, x)) for x in UNRESOLVED],
              'totales_retenidos': sorted(f'{hs} {y} {k[1]}' for (hs, y), d in G.items() for k in d if k[0] == 'T'),
              'filas_otros_vacias': sum(1 for d in G.values() for k in d if k[0] == 'X')}
    for L, (name, _) in DETAIL.items():
        report['celdas_protegidas'][name] = sum(1 for k, v in c.items() if k[0] == L and v[2] == 1)
        report['agrupadas'][name] = sum(1 for k in c if k[0] == L and k[5] in G.get((k[2], k[3]), {}).get((L, k[4]), set()))
    import ataque_divulgacion as atk
    hits = atk.attacks(out, analysis)
    report['ataques_probados'] = {'recuperaciones': len(hits), 'canales': ['descomposicion', 'cuota_maxima', 'hhi']}
    if hits:
        raise SystemExit(f'negative control: {len(hits)} protected values recovered by the tested attacks, e.g. {hits[0][:3]}')
    (out / 'SUPRESION.json').write_text(json.dumps(report, ensure_ascii=False, indent=1) + '\n')
    return report


if __name__ == '__main__':
    if len(sys.argv) != 4: sys.exit(__doc__)
    rep = run(*sys.argv[1:])
    print(json.dumps({k: v for k, v in rep.items() if k != 'campos_analiticos_vaciados'} |
                     {'campos_analiticos_vaciados': len(rep['campos_analiticos_vaciados'])}, ensure_ascii=False))
