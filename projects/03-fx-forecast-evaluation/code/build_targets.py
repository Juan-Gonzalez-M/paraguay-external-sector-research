#!/usr/bin/env python3
"""Build the monthly evaluation targets and the monthly panel from the daily quotes.

Targets (all PYG per USD, sell side):
  M  mean of the daily reference quotes of the month (reconstructed average)
  L  last daily quote recorded in the month
  O  monthly average published by the central bank (read as published, never replaced by M)

A month enters the panel only if it is a complete calendar month of the daily series, i.e. it is
neither the first nor the last month of the daily span (edge months), and its last record is at most
MAX_GAP_DAYS calendar days before the end of the month. Every month is listed in
results/targets_monthly.csv with its inclusion flag and reason.

Usage: build_targets.py [OUT_DIR]      (default: results)
"""
import csv, hashlib, sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / 'data' / 'derived'
CACHE = ROOT / 'data' / 'cache'
MAX_GAP_DAYS = 7
ORIGIN_FIRST, ORIGIN_LAST = pd.Period('2019-01', 'M'), pd.Period('2026-06', 'M')
CONTROLS = ('dol', 'vix', 'soja')


def monthly_targets(daily, max_gap=MAX_GAP_DAYS):
    """daily: DataFrame with columns date (datetime64) and value. Returns one row per calendar month."""
    d = daily.sort_values('date').copy()
    if d['date'].duplicated().any():
        raise ValueError('duplicate dates in the daily series: not collapsed')
    d['month'] = d['date'].dt.to_period('M')
    g = d.groupby('month')
    out = pd.DataFrame({'n_days': g['value'].size(), 'first_date': g['date'].min(), 'last_date': g['date'].max(),
                        'mean': g['value'].mean(), 'last': g['value'].last()})
    out['days_to_month_end'] = (out.index.to_timestamp(how='end').normalize() - out['last_date']).dt.days
    edge = pd.Series(False, index=out.index)
    edge.iloc[[0, -1]] = True
    reason = pd.Series('', index=out.index)
    reason[out['days_to_month_end'] > max_gap] = 'last_record_more_than_%d_days_before_month_end' % max_gap
    reason[edge] = 'edge_month_of_daily_span'
    out['included'] = reason == ''
    out['reason'] = reason
    return out


def read_monthly(path, col):
    x = pd.read_csv(path, na_values=['', '.'])
    x.index = pd.PeriodIndex(pd.to_datetime(x.iloc[:, 0]), freq='M')
    return x[col].astype(float).dropna()


def read_fred(path):
    x = pd.read_csv(path, na_values=['', '.'])
    x.index = pd.PeriodIndex(pd.to_datetime(x['observation_date']), freq='M')
    return x.iloc[:, 1].astype(float).dropna()


def load_daily():
    d = pd.read_csv(DERIVED / 'tcn_referencial_venta_daily.csv')
    d['date'] = pd.to_datetime(d['date'])
    return d.rename(columns={'value_pyg_per_usd': 'value'})


FRED_FILES = {'dol': 'FRED_TWEXBGSMTH.csv', 'vix': 'FRED_VIXCLS_M_avg.csv'}


def manifest_sha(name):
    """SHA-256 recorded in MANIFEST.csv for data/cache/<name>."""
    with open(ROOT / 'MANIFEST.csv', newline='') as f:
        hits = [r['sha256'] for r in csv.DictReader(f) if r['path'] == 'data/cache/' + name]
    if len(hits) != 1:
        raise ValueError('MANIFEST.csv must list data/cache/%s exactly once' % name)
    return hits[0]


def fred_cache_status(cache=None):
    """{file name: 'ok' | 'missing' | 'sha256_mismatch'} against the vintage recorded in MANIFEST.csv."""
    cache = Path(cache) if cache is not None else CACHE
    out = {}
    for name in FRED_FILES.values():
        path = cache / name
        if not path.is_file():
            out[name] = 'missing'
        else:
            out[name] = 'ok' if hashlib.sha256(path.read_bytes()).hexdigest() == manifest_sha(name) else 'sha256_mismatch'
    return out


def build_panel(with_controls=True, cache=None):
    """Monthly panel: M, L, O (included months only) and, only if both FRED cache files match the SHA-256 in
    MANIFEST.csv, dol, vix, soja levels. Any other vintage (or a missing file) disables the models with controls:
    it is never used. Returns (panel, targets_table, controls_available)."""
    t = monthly_targets(load_daily())
    o = read_monthly(DERIVED / 'usd_prom_venta_monthly.csv', 'value_pyg_per_usd')
    t['official'] = o.reindex(t.index)
    inc = t[t['included']]
    idx = pd.period_range('2012-06', '2026-08', freq='M')   # three earlier months only serve control returns
    panel = pd.DataFrame(index=idx)
    panel['M'] = inc['mean'].reindex(idx)
    panel['L'] = inc['last'].reindex(idx)
    panel['O'] = inc['official'].reindex(idx)
    have = False
    soja = read_monthly(DERIVED / 'soja_chicago_monthly.csv', 'value_usd_per_tonne')
    cache = Path(cache) if cache is not None else CACHE
    fred = {k: cache / v for k, v in FRED_FILES.items()}
    status = fred_cache_status(cache) if with_controls else {}
    if with_controls and any(v != 'ok' for v in status.values()):
        print('NOTICE: FRED cache not the published vintage (%s): models with external controls are disabled'
              % ', '.join('%s %s' % kv for kv in status.items() if kv[1] != 'ok'), file=sys.stderr)
    if with_controls and all(v == 'ok' for v in status.values()):
        panel['dol'] = read_fred(fred['dol']).reindex(idx)
        panel['vix'] = read_fred(fred['vix']).reindex(idx)
        panel['soja'] = soja.reindex(idx)
        have = True
    return panel, t, have


def series_coverage(t, panel, have):
    """One row per input series: valid observations, missing, gaps larger than 7 days (daily) or missing months."""
    rows = []
    d = load_daily()
    gaps = d['date'].diff().dt.days.dropna()
    rows.append(dict(series='tcn_referencial_venta_daily', frequency='daily', first=d['date'].min().date(),
                     last=d['date'].max().date(), n_valid=len(d), n_missing='', n_gaps_gt_7_days=int((gaps > 7).sum()),
                     note='business-day quotes; gaps are counted between consecutive records'))
    for name, col, note in [('usd_prom_venta_monthly', 'O', 'published monthly average, sell'),
                            ('mean_reconstructed', 'M', 'mean of daily quotes'), ('last_record', 'L', 'last daily quote of month')]:
        s = panel[col].dropna()
        full = pd.period_range(s.index.min(), s.index.max(), freq='M')
        rows.append(dict(series=name, frequency='monthly', first=s.index.min(), last=s.index.max(), n_valid=len(s),
                         n_missing=len(full) - len(s), n_gaps_gt_7_days='', note=note))
    rows.append(dict(series='months_excluded', frequency='monthly', first=t.index.min(), last=t.index.max(),
                     n_valid=int(t['included'].sum()), n_missing=int((~t['included']).sum()), n_gaps_gt_7_days=int((t['days_to_month_end'] > MAX_GAP_DAYS).sum()),
                     note='n_valid = months kept; n_missing = months excluded (edge months or last record > 7 days from month end)'))
    if have:
        for col, note in [('dol', 'broad dollar index, monthly (FRED cache)'), ('vix', 'VIX monthly average (FRED cache)'),
                          ('soja', 'soybean price Chicago, monthly (central bank statistical annex)')]:
            s = panel[col].dropna()
            full = pd.period_range(panel.index.min(), panel.index.max(), freq='M')
            rows.append(dict(series=col, frequency='monthly', first=s.index.min(), last=s.index.max(), n_valid=len(s),
                             n_missing=len(full) - len(s), n_gaps_gt_7_days='', note=note))
    return pd.DataFrame(rows)


def official_vs_reconstructed(panel):
    """Reconstructed mean minus published monthly average (PYG per USD), by calendar-month sample. The published
    average is never replaced by the reconstruction. The daily file does not say which days the publisher
    averages, so the effect of equalising the days used cannot be measured from these inputs."""
    d = (panel['M'] - panel['O']).dropna()
    rows = []
    for name, lo, hi in [('all_months', '2012-09', '2026-07'), ('2012-09_2018-12', '2012-09', '2018-12'),
                         ('2019-01_2022-12', '2019-01', '2022-12'), ('2023-01_2026-07', '2023-01', '2026-07')]:
        x = d[(d.index >= pd.Period(lo, 'M')) & (d.index <= pd.Period(hi, 'M'))]
        rows.append(dict(sample=name, first=x.index.min(), last=x.index.max(), n=len(x), mean_diff=x.mean(),
                         sd_diff=x.std(), min_diff=x.min(), max_diff=x.max()))
    return pd.DataFrame(rows)


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'results'
    out.mkdir(parents=True, exist_ok=True)
    panel, t, have = build_panel()
    tt = t.copy()
    tt.index = tt.index.astype(str)
    tt.index.name = 'month'
    for c in ('first_date', 'last_date'):
        tt[c] = tt[c].dt.strftime('%Y-%m-%d')
    tt.to_csv(out / 'targets_monthly.csv', float_format='%.10g')
    series_coverage(t, panel, have).to_csv(out / 'coverage.csv', index=False)
    official_vs_reconstructed(panel).to_csv(out / 'official_vs_reconstructed.csv', index=False, float_format='%.6f')
    print('months kept: %d of %d; controls available: %s' % (t['included'].sum(), len(t), have))


if __name__ == '__main__':
    main()
