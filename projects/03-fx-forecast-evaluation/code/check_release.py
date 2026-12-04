#!/usr/bin/env python3
"""Compare a run with the results published in results/.

Fails (exit 1) if
- results/SHA256SUMS does not list exactly the expected files, or a published file does not match its hash;
- an expected file is missing from the run;
- any cell differs: strings, keys and integers exactly, other numbers within 1e-6 relative or absolute
  (fits of different BLAS builds differ in the last digits; the published table is rounded far above that);
- row counts differ.
Without the external-controls cache the run has no 'full'/'fundamentals' models: published rows of those
models (and of the three control series in coverage.csv) are then left out of the comparison and the report
says SKIPPED; this is stated, never silent.

Usage: check_release.py RUN_DIR [PUBLISHED_DIR]
"""
import hashlib, json, math, sys
from pathlib import Path
import pandas as pd

EXPECTED = ['coverage.csv', 'inference.csv', 'metrics.csv', 'official_vs_reconstructed.csv', 'origins_excluded.csv',
            'predictions.csv', 'targets_monthly.csv']
CONTROL_MODELS = {'full', 'fundamentals'}
TOL = 1e-6
PUBLISHED = Path(__file__).resolve().parents[1] / 'results'


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def same(a, b):
    if isinstance(a, float) and isinstance(b, float):
        if math.isnan(a) and math.isnan(b): return True
        return abs(a - b) <= TOL * max(1.0, abs(b))
    return a == b


def drop_controls(df, name):
    if 'model' in df and name != 'origins_excluded.csv':
        df = df[~df['model'].isin(CONTROL_MODELS)]
    elif name == 'origins_excluded.csv':
        df = df[~df['model'].isin(CONTROL_MODELS) & (df['reason'] != 'controls_cache_missing')]
    if 'alternative' in df:
        df = df[~df['alternative'].isin(CONTROL_MODELS)]
    if name == 'coverage.csv':
        df = df[~df['series'].isin(['dol', 'vix', 'soja'])]
    return df.reset_index(drop=True)


def check(run, published=PUBLISHED):
    run, published = Path(run), Path(published)
    sums = {}
    for line in (published / 'SHA256SUMS').read_text().splitlines():
        h, name = line.split(None, 1); sums[name.lstrip('*')] = h
    out = dict(manifest_ok=set(sums) == set(EXPECTED), hash_mismatch=[], missing_in_run=[], differences=[], skipped=[], files={})
    out['hash_mismatch'] = [n for n, h in sums.items() if not (published / n).is_file() or sha(published / n) != h]
    run_models = set(pd.read_csv(run / 'predictions.csv')['model']) if (run / 'predictions.csv').is_file() else set()
    controls_missing = not (CONTROL_MODELS & run_models)
    if controls_missing:
        out['skipped'] = ['models with external controls (cache missing in the run): ' + ', '.join(sorted(CONTROL_MODELS))]
    for name in EXPECTED:
        if not (run / name).is_file():
            out['missing_in_run'].append(name); continue
        a = pd.read_csv(run / name, keep_default_na=True)
        b = pd.read_csv(published / name, keep_default_na=True)
        if controls_missing:
            a, b = drop_controls(a, name), drop_controls(b, name)
        bad = []
        if list(a.columns) != list(b.columns): bad.append('columns differ')
        elif len(a) != len(b): bad.append('rows %d vs %d' % (len(a), len(b)))
        else:
            for c in a.columns:
                for i, (x, y) in enumerate(zip(a[c].tolist(), b[c].tolist())):
                    if not same(x, y):
                        bad.append('%s row %d: %r vs %r' % (c, i, x, y))
                        if len(bad) > 5: break
                if len(bad) > 5: break
        out['files'][name] = 'OK' if not bad else bad
        if bad: out['differences'].append(name)
    out['pass'] = out['manifest_ok'] and not out['hash_mismatch'] and not out['missing_in_run'] and not out['differences']
    return out


def main():
    if len(sys.argv) not in (2, 3): sys.exit(__doc__)
    out = check(*sys.argv[1:])
    print(json.dumps(out, indent=1))
    sys.exit(0 if out['pass'] else 1)


if __name__ == '__main__':
    main()
