#!/usr/bin/env python3
"""Losses and paired inference computed from results/predictions.csv.

Outputs (in OUT_DIR):
  metrics.csv    group, h, period, model, n, first_origin, last_origin, rmse, mae, bias, ratio_rw
                 (errors = observed - predicted level, PYG per USD; ratio_rw = RMSE / RMSE of 'rw' on the same origins)
  inference.csv  paired MSE difference, benchmark minus alternative, on the same origins. The benchmark is
                 'gap' (last daily value held fixed) in the first three groups and 'rw' (which is the last value
                 held fixed) in the two availability groups. Negative = benchmark has the lower MSE.
                 Two labelled inference families:
                   block_*  moving-block bootstrap percentile interval (95%) for the mean difference, block lengths 3, 6, 12
                   dm_hac_* Diebold-Mariano type statistic with Bartlett-kernel HAC variance, bandwidth
                            max(h-1, floor(4*(n/100)^(2/9))); normal p-value, a diagnostic that is not a
                            valid test of nested models.
Usage: metrics.py [PREDICTIONS_CSV] [OUT_DIR]
"""
import math, sys
from pathlib import Path
import numpy as np
import pandas as pd

PERIODS = {'full': (None, None), '2019_2022': (None, '2022-12'), '2023_2026': ('2023-01', None)}
BLOCKS = (3, 6, 12)
N_BOOT = 10000
SEED = 20261130


def period_mask(origin, period):
    lo, hi = PERIODS[period]
    m = pd.Series(True, index=origin.index)
    if lo: m &= origin >= lo
    if hi: m &= origin <= hi
    return m


def wide_errors(df):
    """Pivot to origin x model squared/plain errors on origins where every model of the cell exists."""
    e = (df['observed'] - df['pred_level']).groupby([df['origin'], df['model']]).first().unstack('model')
    return e.dropna()


def loss_table(pred):
    rows = []
    for (g, h), df in pred.groupby(['group', 'h']):
        e = wide_errors(df)
        for period in PERIODS:
            sub = e[period_mask(pd.Series(e.index, index=e.index), period).values]
            if sub.empty:
                continue
            rw = math.sqrt((sub['rw'] ** 2).mean())
            for m in sub.columns:
                x = sub[m]
                rows.append(dict(group=g, h=h, period=period, model=m, n=len(x), first_origin=sub.index[0],
                                 last_origin=sub.index[-1], rmse=math.sqrt((x ** 2).mean()), mae=x.abs().mean(),
                                 bias=x.mean(), ratio_rw=math.sqrt((x ** 2).mean()) / rw))
    return pd.DataFrame(rows)


def hac_dm(d, h):
    n = len(d)
    bw = max(h - 1, int(math.floor(4 * (n / 100) ** (2 / 9))))
    u = d - d.mean()
    s = float((u * u).sum())
    for k in range(1, bw + 1):
        s += 2 * (1 - k / (bw + 1)) * float((u[k:] * u[:-k]).sum())
    se = math.sqrt(max(s, 0.0)) / n
    if se <= 0:
        return bw, float('nan'), float('nan')
    z = d.mean() / se
    return bw, z, math.erfc(abs(z) / math.sqrt(2))


def block_interval(d, block, rng, B=N_BOOT, level=0.95):
    """Moving-block bootstrap (overlapping blocks, circular wrap not used) of the mean of d."""
    n = len(d)
    block = min(block, n)
    nb = int(math.ceil(n / block))
    starts = rng.integers(0, n - block + 1, size=(B, nb))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]).reshape(B, -1)[:, :n]
    means = d[idx].mean(axis=1)
    a = (1 - level) / 2
    return float(np.quantile(means, a)), float(np.quantile(means, 1 - a))


def inference_table(pred):
    rows = []
    for (g, h), df in pred.groupby(['group', 'h']):
        e = wide_errors(df)
        bench = 'rw' if g.startswith('availability') else 'gap'
        for period in PERIODS:
            sub = e[period_mask(pd.Series(e.index, index=e.index), period).values]
            if len(sub) < 10:
                continue
            for m in [c for c in sub.columns if c != bench]:
                d = (sub[bench] ** 2 - sub[m] ** 2).values
                bw, z, p = hac_dm(d, h)
                rec = dict(group=g, h=h, period=period, benchmark=bench, alternative=m, n=len(d),
                           mse_diff_mean=d.mean(), lower_rmse_alternative=int(math.sqrt((sub[m] ** 2).mean()) < math.sqrt((sub[bench] ** 2).mean())),
                           dm_hac_bandwidth=bw, dm_hac_stat=z, dm_hac_p_normal=p)
                for b in BLOCKS:
                    rng = np.random.default_rng([SEED, b, h, len(d)])
                    lo, hi = block_interval(d, b, rng)
                    rec['block%d_lo' % b], rec['block%d_hi' % b] = lo, hi
                rows.append(rec)
    return pd.DataFrame(rows)


def main():
    pred_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / 'results' / 'predictions.csv'
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else pred_path.parent
    pred = pd.read_csv(pred_path)
    loss_table(pred).to_csv(out / 'metrics.csv', index=False, float_format='%.12g')
    inference_table(pred).to_csv(out / 'inference.csv', index=False, float_format='%.12g')
    print('metrics and inference written to', out)


if __name__ == '__main__':
    main()
