#!/usr/bin/env python3
"""Parity of a fresh run of this repository against the original (pre-publication) run.

Tolerances were written before running (author's research log, 2026-11-28 17:58 and 18:05 -03):
 T1  Extraction: after rewriting the two columns that depend on where and how the raw files
     were stored ('archivo' path prefix and 'sha256_gz', taken from the original inventory),
     filas_seleccionadas.csv and contabilidad_archivos.csv must reproduce the original SHA-256
     recorded in the reference EJECUCION.json, byte for byte.
 T2  Per-file accounting identical to the original extraction log (registros, seleccionadas).
 T3  Every analysis/decomposition CSV equal to the reference: identical rows, keys, strings,
     integers and booleans; numbers within 1e-12 relative or 1e-12 absolute. Columns 'archivo'
     and 'sha256_gz' (storage-dependent) are excluded. Byte identity is reported, not forced.
     Every data row must have exactly as many fields as the header, and a non-finite number
     (nan, inf) fails even when both sides carry the same token (tightened after review on
     2026-11-29; the recorded PARITY.json predates it; the published CSVs contain no such cells).
 T5  JSON run manifests and the PNG figure are regenerated and excluded from numeric parity.

Usage: check_parity.py NEW_EXTRACTION NEW_ANALYSIS NEW_DECOMPOSITION REF_ANALYSIS REF_DECOMPOSITION
                       REF_INVENTORY REF_EXTRACTION_LOG REPORT_JSON REF_SOURCE_PREFIX

REF_SOURCE_PREFIX is the folder prefix that the original run wrote before 'raw/aduana/...' in its
'archivo' column. It is a property of the reference outputs (which are not part of this
repository), so it is passed in rather than stored here. The reference extraction folder is read
from the 'extraccion' field of REF_ANALYSIS/EJECUCION.json.
"""
import csv, hashlib, io, json, math, re, sys
from pathlib import Path

NEW_PREFIX = 'data/download/'
SKIP_COLS = {'archivo', 'sha256_gz'}


def sha_bytes(b): return hashlib.sha256(b).hexdigest()


def rewrite(path, gz_by_path, old_prefix):
    rows = list(csv.DictReader(path.open(newline='', encoding='utf8')))
    fields = list(rows[0])
    for r in rows:
        assert r['archivo'].startswith(NEW_PREFIX), r['archivo']
        rel = r['archivo'][len(NEW_PREFIX):]
        r['archivo'] = old_prefix + rel
        r['sha256_gz'] = gz_by_path[rel]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, lineterminator='\n'); w.writeheader(); w.writerows(rows)
    return buf.getvalue().encode('utf8')


def num(s):
    try:
        if s.strip().lower() in ('true', 'false', ''): return None
        return float(s)
    except ValueError:
        return None


def compare_csv(new, ref, skip=SKIP_COLS):
    a = list(csv.reader(new.open(newline='', encoding='utf8')))
    b = list(csv.reader(ref.open(newline='', encoding='utf8')))
    res = {'file': ref.name, 'byte_identical': new.read_bytes() == ref.read_bytes()}
    if a[0] != b[0]:
        return {**res, 'pass': False, 'why': 'header differs'}
    if len(a) != len(b):
        return {**res, 'pass': False, 'why': f'rows {len(a)-1} vs {len(b)-1}'}
    keep = [i for i, c in enumerate(b[0]) if c not in skip]
    worst, worst_abs, bad = 0.0, 0.0, []
    width = len(b[0])
    for k, (x, y) in enumerate(zip(a[1:], b[1:]), 2):
        # a missing or extra field in a data row is a structural difference, not a skipped cell
        if len(x) != width or len(y) != width:
            bad.append((k, '<field count>', len(x), len(y))); continue
        for i in keep:
            # a non-finite number fails on either side, even when both cells carry the same token
            if any(v is not None and not math.isfinite(v) for v in (num(x[i]), num(y[i]))):
                bad.append((k, b[0][i], x[i], y[i])); continue
            if x[i] == y[i]: continue
            fx, fy = num(x[i]), num(y[i])
            # strings, booleans, keys and integers must match exactly (an integer literal on
            # either side, e.g. '1' vs '1.0', is a representation change, not a rounding one);
            # non-finite values never pass.
            if fx is None or fy is None or not re.fullmatch(r'[-+0-9.eE]+', x[i] + y[i]) or \
               re.fullmatch(r'-?\d+', x[i]) or re.fullmatch(r'-?\d+', y[i]) or \
               not (math.isfinite(fx) and math.isfinite(fy)):
                bad.append((k, b[0][i], x[i], y[i])); continue
            d = abs(fx - fy)
            if not (d <= 1e-12 or d <= 1e-12 * max(abs(fx), abs(fy))):
                bad.append((k, b[0][i], x[i], y[i]))
            worst_abs = max(worst_abs, d)
            # relative difference only where the reference is non-zero (a 0E-28 residual has none)
            if fy != 0: worst = max(worst, d / abs(fy))
    return {**res, 'pass': not bad, 'rows': len(b) - 1, 'max_abs_diff': worst_abs, 'max_rel_diff': worst,
            'excluded_columns': sorted(set(skip) & set(b[0])), 'mismatches': bad[:10]}


def main():
    ext, ana, dec, ref_ana, ref_dec, ref_inv, ref_log, report = map(Path, sys.argv[1:9])
    old_prefix = sys.argv[9]
    out = {'T1': {}, 'T2': {}, 'T3': []}
    gz = {r['path']: r['sha256_gz'] for r in csv.DictReader(ref_inv.open())}
    refrun = json.loads((ref_ana / 'EJECUCION.json').read_text())
    refman, ref_ext = refrun['fuentes_sha256'], refrun['extraccion'].rstrip('/') + '/'
    for name in ['filas_seleccionadas.csv', 'contabilidad_archivos.csv']:
        want = refman[ref_ext + name]
        got = sha_bytes(rewrite(ext / name, gz, old_prefix))
        out['T1'][name] = {'sha256_rewritten': got, 'sha256_reference': want, 'pass': got == want}
    acc = {(int(r['anio']), int(r['mes'])): r for r in csv.DictReader((ext / 'contabilidad_archivos.csv').open())}
    logrows = re.findall(r'^\d+/120 (\d{4})-(\d{2}): registros=(\d+), seleccionadas=(\d+)$', ref_log.read_text(), re.M)
    t2bad = [l for l in logrows if (acc[(int(l[0]), int(l[1]))]['registros'], acc[(int(l[0]), int(l[1]))]['seleccionadas']) != (l[2], l[3])]
    months = {(int(l[0]), int(l[1])) for l in logrows}
    want_months = {(y, m) for y in range(2015, 2025) for m in range(1, 13)}
    out['T2'] = {'files_in_log': len(logrows), 'distinct_months': len(months), 'mismatches': t2bad,
                 'pass': len(logrows) == 120 and months == want_months and set(acc) == want_months
                         and not t2bad}
    # T3 compares the exact set of CSV files on both sides; a missing or extra file fails.
    missing, extra = [], []
    for new_dir, ref_dir in ((ana, ref_ana), (dec, ref_dec)):
        ref_names = {p.name for p in ref_dir.glob('*.csv')}
        new_names = {p.name for p in new_dir.glob('*.csv')}
        missing += sorted(ref_names - new_names); extra += sorted(new_names - ref_names)
        for name in sorted(ref_names & new_names):
            out['T3'].append(compare_csv(new_dir / name, ref_dir / name))
        if not ref_names: missing.append(f'<no reference CSV in {ref_dir.name}>')
    out['T3_missing_in_new_run'] = missing
    out['T3_new_files_without_reference'] = extra
    out['pass'] = all(v['pass'] for v in out['T1'].values()) and out['T2']['pass'] and out['T3'] and all(r['pass'] for r in out['T3']) and not missing and not extra
    Path(report).write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'pass': out['pass'], 'T1': {k: v['pass'] for k, v in out['T1'].items()}, 'T2': out['T2']['pass'],
                      'T3': {r['file']: (r['pass'], r['byte_identical']) for r in out['T3']}}, indent=1))
    sys.exit(0 if out['pass'] else 1)


if __name__ == '__main__':
    main()
