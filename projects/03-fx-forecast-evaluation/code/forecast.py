#!/usr/bin/env python3
"""Recursive direct-horizon forecasts of PYG/USD monthly targets, one fit per origin and horizon.

Specifications are fixed in advance (docs/SPEC.md); nothing is selected on the evaluation history.

Groups (target y, base level used to express forecasts as log returns):
  mean_reconstructed  y = M   base M    information: everything up to the origin month t
  last_record         y = L   base L    same
  official_average    y = O   base O    same, including the published average of month t
  availability        y = O   base L    conservative calendar: origin = last daily record of t, published
                                        average up to t-1, external controls up to t-2, labels matured up to t-1
  availability_lag2   y = O   base L    sensitivity to one more month of publication delay (added after
                                        review, 2026-12-01): published average up to t-2, controls
                                        up to t-3, labels matured up to t-2; same models, origins and horizons

Every fit sees only a copy of the panel truncated at the origin (embargo by construction): rows after
t are not present, and in the availability groups the published average of the last `lag` months
(t-lag+1 .. t) and the controls of the same months are masked.
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_targets as bt

MIN_TRAIN = 60
PERIODS = {'full': (None, None), '2019_2022': (None, '2022-12'), '2023_2026': ('2023-01', None)}
H_MAIN = (1,)
H_AVAIL = (1, 4, 5, 12)
CONTROL_MODELS = {'full', 'fundamentals'}

GROUPS = {
    'mean_reconstructed': dict(y='M', base='M', models=['rw', 'ar', 'full', 'gap'], h=H_MAIN, avail=False),
    'last_record':        dict(y='L', base='L', models=['rw', 'ar', 'full', 'gap'], h=H_MAIN, avail=False),
    'official_average':   dict(y='O', base='O', models=['rw', 'ar', 'full', 'gap'], h=H_MAIN, avail=False),
    'availability':       dict(y='O', base='L', models=['rw', 'ar', 'gap_published', 'ar_gap_published', 'fundamentals'],
                               h=H_AVAIL, avail=True, lag=1),
    'availability_lag2':  dict(y='O', base='L', models=['rw', 'ar', 'gap_published', 'ar_gap_published', 'fundamentals'],
                               h=H_AVAIL, avail=True, lag=2),
}


def lr(x):
    """100 * log difference, ending at the row; positive levels only."""
    if (x.dropna() <= 0).any():
        raise ValueError('log of a non-positive value')
    return 100 * np.log(x).diff()


def features(p, group, model):
    """Regressor columns for one model, built from the (already truncated) panel p."""
    spec = GROUPS[group]
    if not spec['avail']:
        own = lr(p[spec['y']])
        if model == 'ar':
            return [own]
        return [own, lr(p['dol']).shift(1), np.log(p['vix']).shift(1), lr(p['soja']).shift(1)]
    k = spec['lag']                              # publication delay of the monthly average, in months
    own_l = lr(p['L'])
    gap = 100 * np.log(p['L'] / p['O'].shift(k))
    own_o = lr(p['O']).shift(k)
    if model == 'fundamentals':
        return [own_l, gap, own_o, lr(p['dol']).shift(k + 1), np.log(p['vix']).shift(k + 1), lr(p['soja']).shift(k + 1)]
    return {'ar': [own_l], 'gap_published': [gap], 'ar_gap_published': [own_l, gap, own_o]}[model]


def information_set(panel, group, t):
    """Copy of the panel restricted to what may be used at origin row t."""
    p = panel.iloc[:t + 1].copy()
    if GROUPS[group]['avail']:
        rows = p.index[max(t - GROUPS[group]['lag'] + 1, 0):t + 1]
        p.loc[rows, 'O'] = np.nan                # published average of the last `lag` months not yet available
        for c in bt.CONTROLS:
            if c in p:
                p.loc[rows, c] = np.nan          # controls only up to t-lag here; features lag one more month
    return p


def fit_predict(panel, group, model, h, t, min_train=MIN_TRAIN):
    """Return (predicted log return, n_train, last label row, status). Uses rows <= t only."""
    spec = GROUPS[group]
    p = information_set(panel, group, t)
    base = p[spec['base']]
    lab = 100 * np.log(p[spec['y']].shift(-h) / base)       # NaN when the label end falls after the information set
    cols = features(p, group, model)
    X = np.column_stack([c.values for c in cols])
    xt = X[t]
    if not np.isfinite(xt).all():
        return np.nan, 0, None, 'predictor_missing'
    ok = np.isfinite(X).all(axis=1) & np.isfinite(lab.values)
    ok[t - h + 1:] = False                                    # label end i+h must be <= t
    if spec['avail']:
        ok[t - h - spec['lag'] + 1:] = False                  # matured labels only: i+h <= t-lag
    tr = np.flatnonzero(ok)
    if len(tr) < min_train:
        return np.nan, len(tr), None, 'insufficient_training'
    A = np.column_stack([np.ones(len(tr)), X[tr]])
    b, _, rank, _ = np.linalg.lstsq(A, lab.values[tr], rcond=None)
    if rank < A.shape[1]:
        return np.nan, len(tr), None, 'rank_deficient'
    return float(np.r_[1.0, xt] @ b), len(tr), int(tr.max() + h), 'estimated'


def run(panel, controls=True, origins=None):
    """Forecast every group/horizon/model. Returns (predictions, excluded) DataFrames."""
    months = panel.index
    origins = origins or pd.period_range(bt.ORIGIN_FIRST, bt.ORIGIN_LAST, freq='M')
    rows, excl = [], []
    for group, spec in GROUPS.items():
        for h in spec['h']:
            for o in origins:
                t = months.get_loc(o)
                base = panel[spec['base']].iloc[t]
                tgt_month = o + h
                obs = panel[spec['y']].get(tgt_month, np.nan)
                if not np.isfinite(obs):
                    excl.append(dict(group=group, h=h, origin=str(o), model='all', reason='target_not_observed'))
                    continue
                for model in spec['models']:
                    if model in CONTROL_MODELS and not controls:
                        excl.append(dict(group=group, h=h, origin=str(o), model=model, reason='controls_cache_missing'))
                        continue
                    n_tr, last_lab, status = '', '', 'estimated'
                    if model == 'rw':
                        ret = 0.0
                    elif model == 'gap':
                        ret = 100 * np.log(panel['L'].iloc[t] / base)
                    else:
                        ret, n_tr, ll, status = fit_predict(panel, group, model, h, t)
                        last_lab = str(months[ll]) if ll is not None else ''
                        if status != 'estimated':
                            excl.append(dict(group=group, h=h, origin=str(o), model=model, reason=status))
                            continue
                    rows.append(dict(group=group, h=h, origin=str(o), target_month=str(tgt_month), model=model,
                                     base_level=base, observed=obs, pred_return=ret, pred_level=base * np.exp(ret / 100),
                                     n_train=n_tr, last_label_month=last_lab,
                                     official_info_month=str(o - spec['lag']) if spec['avail'] else str(o),
                                     controls_info_month=str(o - spec['lag'] - 1) if spec['avail'] else str(o - 1)))
    return pd.DataFrame(rows), pd.DataFrame(excl)


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else bt.ROOT / 'results'
    out.mkdir(parents=True, exist_ok=True)
    panel, t, have = bt.build_panel()
    if not have:
        print('NOTICE: FRED cache missing or not matching the SHA-256 in MANIFEST.csv: models with external controls '
              'are skipped (reason controls_cache_missing); see code/download_fred.py')
    pred, excl = run(panel, controls=have)
    pred.to_csv(out / 'predictions.csv', index=False, float_format='%.12g')
    excl.to_csv(out / 'origins_excluded.csv', index=False)
    print('predictions: %d rows; origins excluded: %d' % (len(pred), len(excl)))


if __name__ == '__main__':
    main()
