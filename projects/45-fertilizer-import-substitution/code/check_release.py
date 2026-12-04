#!/usr/bin/env python3
"""Final check of a rebuilt run against the published aggregate CSVs in results/.

Usage: check_release.py NEW_ANALYSIS NEW_DECOMPOSITION [PUBLISHED_DIR]

Runs after the disclosure control (code/suprimir.py), on its output folder (pass it as both
NEW_ANALYSIS and NEW_DECOMPOSITION), so all 12 published CSVs are compared as published, with the
same tolerance; the unsuppressed run is checked against the sources by code/verificar.py. It fails if
- results/SHA256SUMS does not list exactly the 12 expected files, or a published file does not
  match its SHA-256 there;
- any expected file is missing from the run;
- any cell differs beyond the parity tolerance of code/check_parity.py (T3: strings, keys,
  integers and booleans exactly; other numbers within 1e-12 relative or absolute; non-finite
  numbers and rows with a different field count always fail). No column is excluded here.
Byte identity is reported per file, not forced: the decomposition can differ in the last digit
of its 28-digit decimal arithmetic depending on PYTHONHASHSEED.
"""
import hashlib, json, sys
from pathlib import Path
from check_parity import compare_csv

DECOMPOSITION = {'descomposicion_valor_unitario.csv'}
EXPECTED = {
    'anual_origen.csv', 'candidatos.csv', 'candidatos_sensibilidades.csv', 'composicion_posicion.csv',
    'concentracion.csv', 'contabilidad_seleccion.csv', 'episodios.csv', 'etiquetas_origen.csv',
    'mensual_origen.csv', 'sensibilidades.csv', 'soporte.csv'} | DECOMPOSITION
PUBLISHED = Path(__file__).resolve().parents[1] / 'results'


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def check(analysis, decomposition, published=PUBLISHED):
    analysis, decomposition, published = Path(analysis), Path(decomposition), Path(published)
    sums = {}
    for line in (published / 'SHA256SUMS').read_text().splitlines():
        h, name = line.split(None, 1); sums[name.lstrip('*')] = h
    out = {'manifest_matches_expected': set(sums) == EXPECTED,
           'manifest_unexpected': sorted(set(sums) - EXPECTED), 'manifest_missing': sorted(EXPECTED - set(sums)),
           'published_hash_mismatch': sorted(n for n, h in sums.items()
                                             if not (published / n).is_file() or sha(published / n) != h),
           'missing_in_run': [], 'byte_identical': {}, 'files': []}
    for name in sorted(EXPECTED):
        new = (decomposition if name in DECOMPOSITION else analysis) / name
        if not new.is_file() or not (published / name).is_file():
            out['missing_in_run' if not new.is_file() else 'published_hash_mismatch'].append(name); continue
        r = compare_csv(new, published / name, skip=())
        out['files'].append(r); out['byte_identical'][name] = r['byte_identical']
    out['pass'] = (out['manifest_matches_expected'] and not out['published_hash_mismatch']
                   and not out['missing_in_run'] and len(out['files']) == len(EXPECTED)
                   and all(r['pass'] for r in out['files']))
    return out


def main():
    if len(sys.argv) not in (3, 4): sys.exit(__doc__)
    out = check(*sys.argv[1:])
    print(json.dumps({k: v for k, v in out.items() if k != 'files'} |
                     {'failed': [r for r in out['files'] if not r['pass']]}, ensure_ascii=False, indent=1))
    sys.exit(0 if out['pass'] else 1)


if __name__ == '__main__':
    main()
