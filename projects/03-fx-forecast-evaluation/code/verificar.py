#!/usr/bin/env python3
"""Independent verifier of a run: recomputes losses from the saved predictions and re-derives the targets
from the raw derived CSVs with the standard library only (it imports nothing from this project).

Checks: unique keys; identical origin sets across models inside each group/horizon; target month = origin + h;
observed and base levels re-derived from the daily quotes / published monthly average; level/return identity;
'gap' forecast equals the last daily quote of the origin month; embargo columns (label month <= origin for the
contemporaneous groups, <= origin - 1 for availability; information months within the declared lags);
minimum training size; RMSE, MAE, bias and ratio to 'rw' of metrics.csv (tolerance 1e-8 absolute).
Availability groups (publication delay k = 1 for 'availability', k = 2 for 'availability_lag2'): the
estimated models without external controls ('ar', 'gap_published', 'ar_gap_published') are re-estimated here
by ordinary least squares (normal equations, standard library) from the re-derived levels, with the
published average up to t-k and labels matured up to t-k; prediction, training size and last label month
must match (tolerance 1e-6 on the predicted log return).

Usage: verificar.py [RUN_DIR] [DATA_DIR]        exit code 0 only if every check passes.
"""
import calendar, csv, math, sys
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOL = 1e-8
PERIODS = {'full': (None, None), '2019_2022': (None, '2022-12'), '2023_2026': ('2023-01', None)}
AVAIL = 'availability'
LAG = {'availability': 1, 'availability_lag2': 2}
REEST = {'ar': ('own_l',), 'gap_published': ('gap',), 'ar_gap_published': ('own_l', 'gap', 'own_o')}


def solve(A, b):
    """Gaussian elimination with partial pivoting; None if singular."""
    n = len(A)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(M[r][c]))
        if abs(M[piv][c]) < 1e-12:
            return None
        M[c], M[piv] = M[piv], M[c]
        for r in range(c + 1, n):
            f = M[r][c] / M[c][c]
            for j in range(c, n + 1):
                M[r][j] -= f * M[c][j]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (M[r][n] - math.fsum(M[r][j] * x[j] for j in range(r + 1, n))) / M[r][r]
    return x


def reestimate(stats, off, origin, h, k, model):
    """Independent fit of an availability model at one origin: (pred_return, n_train, last_label_month)."""
    L = {m: v[1] for m, v in stats.items()}
    O = {m: off[m] for m in stats if m in off and m <= ym_add(origin, -k)}   # panel keeps included months only

    def lg(a, b):
        return 100 * math.log(a / b) if a is not None and b is not None else None

    def feat(i):
        f = dict(own_l=lg(L.get(i), L.get(ym_add(i, -1))), gap=lg(L.get(i), O.get(ym_add(i, -k))),
                 own_o=lg(O.get(ym_add(i, -k)), O.get(ym_add(i, -k - 1))))
        x = [f[c] for c in REEST[model]]
        return None if any(v is None for v in x) else [1.0] + x
    rows, ys, last = [], [], None
    for i in sorted(L):
        if i > origin or ym_add(i, h) > ym_add(origin, -k):
            continue
        x, y = feat(i), lg(O.get(ym_add(i, h)), L.get(i))
        if x is None or y is None:
            continue
        rows.append(x); ys.append(y); last = ym_add(i, h)
    xt = feat(origin)
    if xt is None or not rows:
        return None, len(rows), last
    p = len(xt)
    A = [[math.fsum(r[a] * r[b] for r in rows) for b in range(p)] for a in range(p)]
    v = [math.fsum(r[a] * y for r, y in zip(rows, ys)) for a in range(p)]
    beta = solve(A, v)
    if beta is None:
        return None, len(rows), last
    return math.fsum(a * b for a, b in zip(xt, beta)), len(rows), last


def ym_add(s, k):
    y, m = int(s[:4]), int(s[5:7])
    n = y * 12 + (m - 1) + k
    return '%04d-%02d' % (n // 12, n % 12 + 1)


def derive(data_dir):
    """month -> (mean, last, last_date, n) from the daily file; published average by month."""
    byM = defaultdict(list)
    with open(data_dir / 'tcn_referencial_venta_daily.csv', newline='') as f:
        for r in csv.DictReader(f):
            byM[r['date'][:7]].append((r['date'], float(r['value_pyg_per_usd'])))
    months = sorted(byM)
    stats = {}
    for m in months[1:-1]:                       # edge months of the daily span are not complete months
        v = sorted(byM[m])
        y, mo = int(m[:4]), int(m[5:7])
        gap = (date(y, mo, calendar.monthrange(y, mo)[1]) - date.fromisoformat(v[-1][0])).days
        if gap > 7:
            continue
        stats[m] = (math.fsum(x for _, x in v) / len(v), v[-1][1])
    off = {}
    with open(data_dir / 'usd_prom_venta_monthly.csv', newline='') as f:
        for r in csv.DictReader(f):
            off[r['month'][:7]] = float(r['value_pyg_per_usd'])
    return stats, off


def main():
    run = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'results'
    data = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / 'data' / 'derived'
    stats, off = derive(data)
    pred = list(csv.DictReader(open(run / 'predictions.csv', newline='')))
    met = list(csv.DictReader(open(run / 'metrics.csv', newline='')))
    fails = []

    def check(cond, msg):
        if not cond and len(fails) < 50:
            fails.append(msg)
        return cond

    seen, cells, reest = set(), defaultdict(lambda: defaultdict(set)), [0]
    for r in pred:
        key = (r['group'], r['h'], r['origin'], r['model'])
        check(key not in seen, 'duplicate key %s' % (key,)); seen.add(key)
        g, h, o = r['group'], int(r['h']), r['origin']
        cells[(g, h)][r['model']].add(o)
        check(r['target_month'] == ym_add(o, h), 'target month %s' % (key,))
        M, L = stats[o]
        base = L if g in LAG else {'mean_reconstructed': M, 'last_record': L, 'official_average': off[o]}[g]
        check(abs(float(r['base_level']) - base) < TOL, 'base level %s' % (key,))
        tm = r['target_month']
        obs = off.get(tm) if g in LAG else {'mean_reconstructed': stats[tm][0] if tm in stats else None,
                                            'last_record': stats[tm][1] if tm in stats else None,
                                            'official_average': off.get(tm)}[g]
        check(obs is not None and abs(float(r['observed']) - obs) < TOL, 'observed %s' % (key,))
        ret, lvl, b = float(r['pred_return']), float(r['pred_level']), float(r['base_level'])
        check(abs(b * math.exp(ret / 100) - lvl) < 1e-7, 'identity level/return %s' % (key,))
        if r['model'] == 'rw':
            check(ret == 0 and lvl == b, 'rw is not no-change %s' % (key,))
        if r['model'] == 'gap':
            check(abs(lvl - L) < 1e-7, 'gap forecast is not the last daily quote %s' % (key,))
        if r['model'] not in ('rw', 'gap'):
            check(int(r['n_train']) >= 60, 'training size %s' % (key,))
            cut = ym_add(o, -LAG[g]) if g in LAG else o
            check(r['last_label_month'] <= cut, 'embargo: label month %s after %s %s' % (r['last_label_month'], cut, key))
        if g in LAG and r['model'] in REEST:
            ret2, n2, last2 = reestimate(stats, off, o, h, LAG[g], r['model'])
            reest[0] += 1
            check(ret2 is not None and abs(ret2 - ret) < 1e-6 and n2 == int(r['n_train']) and last2 == r['last_label_month'],
                  'independent re-estimation differs %s: %r %r %r' % (key, ret2, n2, last2))
        if g in LAG:
            k = LAG[g]
            check(r['official_info_month'] <= ym_add(o, -k) and r['controls_info_month'] <= ym_add(o, -k - 1), 'declared info lags %s' % (key,))
        else:
            check(r['official_info_month'] <= o and r['controls_info_month'] <= ym_add(o, -1), 'declared info lags %s' % (key,))
    for (g, h), mods in cells.items():
        sets = [s for m, s in mods.items() if m not in ('full', 'fundamentals')]
        check(all(s == sets[0] for s in sets), 'origin sets differ across models in %s h%d' % (g, h))

    err = defaultdict(dict)
    meta = {}
    for r in pred:
        err[(r['group'], int(r['h']))].setdefault(r['model'], {})[r['origin']] = float(r['observed']) - float(r['pred_level'])
    checked = 0
    for m in met:
        g, h, p, mod = m['group'], int(m['h']), m['period'], m['model']
        lo, hi = PERIODS[p]
        e = err[(g, h)]
        common = sorted(set.intersection(*[set(v) for v in e.values()]))
        common = [o for o in common if (lo is None or o >= lo) and (hi is None or o <= hi)]
        x = [e[mod][o] for o in common]
        n = len(x)
        mse = math.fsum(v * v for v in x) / n
        rw = math.sqrt(math.fsum(e['rw'][o] ** 2 for o in common) / n)
        vals = dict(rmse=math.sqrt(mse), mae=math.fsum(abs(v) for v in x) / n, bias=math.fsum(x) / n, ratio_rw=math.sqrt(mse) / rw)
        check(n == int(m['n']) and common[0] == m['first_origin'] and common[-1] == m['last_origin'], 'n/dates of metrics row %s' % (m,))
        for k, v in vals.items():
            check(abs(v - float(m[k])) < TOL, 'metric %s %s %s %s %s: %.10f vs %s' % (g, h, p, mod, k, v, m[k]))
        checked += 1
    print('verificar: %d predictions (%d availability fits re-estimated independently), %d metric rows recomputed, '
          '%d failures' % (len(pred), reest[0], checked, len(fails)))
    for f in fails:
        print('FAIL:', f)
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
