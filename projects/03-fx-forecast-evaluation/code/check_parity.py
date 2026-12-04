#!/usr/bin/env python3
"""Parity of a run against the figures of the original evaluation (horizon 1 table plus a few text figures).

Tolerances were written before the port was run and are not adjusted to the result:
 T0  number of origins per cell and first/last origin dates identical.
 T1  models without estimation ('rw', 'gap', and 'rw' of the availability group at every horizon):
     |difference| of RMSE, MAE and bias <= 1e-6 relative (or 1e-9 absolute).
 T2  estimated models ('ar', 'full', and the four estimated availability models): EXACT if RMSE, MAE and bias
     are within the T1 tolerance (the specification is then recovered); APPROX if |RMSE difference| <= 0.5 %
     relative AND the ranking of the compared models by RMSE inside the group/period is identical;
     otherwise FAIL. Nothing is fitted to force a match.
 Text figures (rounded in the original text): compared within the printed precision; the block interval is
     informational only (resampling design not documented) and never fails.

Usage: check_parity.py RUN_DIR [REF_DIR] [REPORT_JSON]
RUN_DIR holds metrics.csv, inference.csv. REF_DIR defaults to results/reference.
Models that need the external-controls cache are SKIPPED (not passed) when the run does not contain them.
Exit code 0 only if no row FAILs; SKIPPED rows are reported.
"""
import json, sys
from pathlib import Path
import pandas as pd

GROUP = {'03U_media': 'mean_reconstructed', '03U_ultimo': 'last_record', '03U2_oficial': 'official_average',
         '03A_disponibilidad': 'availability'}
PERIOD = {'total': 'full', '2019_2022': '2019_2022', '2023_final': '2023_2026'}
MODEL = {'rw': 'rw', 'ar': 'ar', 'completa': 'full', 'brecha': 'gap', 'brecha_publicada': 'gap_published',
         'ar_brecha_publicada': 'ar_gap_published', 'fundamentos': 'fundamentals'}
T1_MODELS = {'rw', 'gap'}
REL, ABS, APPROX_REL = 1e-6, 1e-9, 0.005
ROOT = Path(__file__).resolve().parents[1]


def close(a, b):
    return abs(a - b) <= max(REL * abs(b), ABS)


def compare(run_dir, ref_dir):
    m = pd.read_csv(Path(run_dir) / 'metrics.csv')
    ref = pd.read_csv(Path(ref_dir) / 'reference_h1.csv')
    rows = []
    for _, r in ref.iterrows():
        g, p, mod = GROUP[r.grupo], PERIOD[r.periodo], MODEL[r.modelo]
        hit = m[(m.group == g) & (m.h == 1) & (m.period == p) & (m.model == mod)]
        base = dict(group=r.grupo, period=r.periodo, model=r.modelo, ref_rmse=r.rmse, ref_n=int(r.n))
        if hit.empty:
            rows.append(base | dict(status='SKIPPED', tier='T1' if mod in T1_MODELS else 'T2', note='model not in run (controls cache missing?)'))
            continue
        x = hit.iloc[0]
        tier = 'T1' if (mod in T1_MODELS or (mod == 'rw')) else 'T2'
        t0 = int(x.n) == int(r.n) and x.first_origin == r.desde[:7] and x.last_origin == r.hasta[:7]
        d = dict(rmse=x.rmse - r.rmse, mae=x.mae - r.mae, bias=x.bias - r.sesgo)
        exact = close(x.rmse, r.rmse) and close(x.mae, r.mae) and close(x.bias, r.sesgo)
        rel = abs(x.rmse - r.rmse) / r.rmse
        rec = base | dict(port_rmse=x.rmse, port_n=int(x.n), d_rmse=d['rmse'], d_mae=d['mae'], d_bias=d['bias'],
                          rel_d_rmse=rel, tier=tier, T0=bool(t0))
        if not t0:
            rec['status'] = 'FAIL'; rec['note'] = 'T0: count or origin dates differ'
        elif exact:
            rec['status'] = 'PASS_EXACT'
        elif tier == 'T2' and rel <= APPROX_REL:
            rec['status'] = 'PENDING_RANK'
        else:
            rec['status'] = 'FAIL'
        rows.append(rec)
    df = pd.DataFrame(rows)
    # ranking criterion for APPROX rows: same RMSE ordering of the compared models inside group/period
    for (g, p), sub in df[df.get('port_rmse').notna()].groupby(['group', 'period']):
        ok = ranking(sub)
        for i in sub.index:
            if df.at[i, 'status'] == 'PENDING_RANK':
                df.at[i, 'status'] = 'PASS_APPROX' if ok else 'FAIL'
                df.at[i, 'note'] = '' if ok else 'ranking of models differs'
    return df


def ranking(sub):
    return list(sub.sort_values('ref_rmse', kind='stable')['model']) == list(sub.sort_values('port_rmse', kind='stable')['model'])


def text_figures(run_dir, ref_dir):
    m = pd.read_csv(Path(run_dir) / 'metrics.csv')
    inf = pd.read_csv(Path(run_dir) / 'inference.csv')
    t = pd.read_csv(Path(ref_dir) / 'reference_text_figures.csv')
    out = []
    for _, r in t.iterrows():
        if r.metric == 'rmse':
            hit = m[(m.group == r.group) & (m.h == r.h) & (m.period == r.period) & (m.model == r.model)]
            v = float(hit.rmse.iloc[0]) if len(hit) else None
            out.append(dict(item='%s h%d rmse %s' % (r.group, r.h, r.model), ref=r.value, port=v, precision=r.precision,
                            status='PASS' if v is not None and abs(v - r.value) <= r.precision else 'FAIL'))
        else:
            hit = inf[(inf.group == r.group) & (inf.h == r.h) & (inf.period == r.period) & (inf.benchmark == 'gap') & (inf.alternative == 'ar')]
            col = 'block%d_lo' if r.model.endswith('_lo') else 'block%d_hi'
            vals = {b: float(hit[col % b].iloc[0]) for b in (3, 6, 12)} if len(hit) else None
            out.append(dict(item='%s h%d %s' % (r.group, r.h, r.model), ref=r.value, port=vals, status='INFO'))
    return out


def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    run = Path(sys.argv[1]); ref = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / 'results' / 'reference'
    report = Path(sys.argv[3]) if len(sys.argv) > 3 else ROOT / 'results' / 'PARITY.json'
    df = compare(run, ref)
    txt = text_figures(run, ref)
    summary = df.groupby(['group', 'status']).size().unstack(fill_value=0).to_dict('index')
    fail = int((df.status == 'FAIL').sum()) + sum(1 for t in txt if t['status'] == 'FAIL')
    rep = dict(tolerances=dict(T0='counts and first/last origin identical', T1='rel 1e-6 on rmse, mae, bias (no estimation)',
                               T2='exact (T1 tolerance) or approx: |rel d rmse| <= 0.5% and identical model ranking'),
               summary=summary, n_rows=len(df), n_fail=fail, n_skipped=int((df.status == 'SKIPPED').sum()),
               rows=json.loads(df.to_json(orient='records')), text_figures=txt)
    report.write_text(json.dumps(rep, indent=1, default=str) + '\n')
    print(json.dumps(dict(summary=summary, n_fail=fail, n_skipped=rep['n_skipped']), indent=1))
    sys.exit(1 if fail else 0)


if __name__ == '__main__':
    main()
