#!/bin/sh
# Rebuild the projects of this repository.
#
#   ./run_all.sh 45          project 45 from the public sources (below)
#   ./run_all.sh 03          project 03: full rebuild into its results/_runs/ (see its run_all.sh)
#   ./run_all.sh 03 --check  project 03: verify the published results without rebuilding
#   ./run_all.sh             both: project 45, then project 03
#
# Project 45 needs Python 3 (pandas, numpy, matplotlib, lxml), network access and ~16.5 GB of disk, and the
# 120 DNA files and the M49 page byte-identical to their recorded SHA-256 (otherwise the run stops).
# Both are downloaded at run time (a local copy with the same SHA-256 is accepted); without network access
# and without such copies, code/download_m49.py stops with "M49 DOWNLOAD FAILED".
# Release run: Python 3.9.6, pandas 2.3.3, numpy 2.0.2, matplotlib 3.9.4, lxml 6.0.2.
# It rebuilds and verifies the results, applies the disclosure control (code/suprimir.py) and fails
# if any of the 12 published CSVs in results/ is missing from the run or differs beyond the parity tolerance. The comparison with the original run
# (code/check_parity.py, results/PARITY.json) needs the original reference outputs,
# which are not part of this repository.
set -eu
root="$(cd "$(dirname "$0")" && pwd)"

run_45() {
  cd "$root/projects/45-fertilizer-import-substitution"
  run="results/_runs/$(date -u +%Y%m%dT%H%M%SZ)"
  python3 code/download_m49.py          # small; checked first so a changed page fails early; builds the M49 correspondence
  python3 code/download_dna.py          # skips files already verified
  python3 code/extraer.py --salida "$run/extraction"
  python3 code/analizar.py --extraccion "$run/extraction" --salida "$run/analysis"
  python3 code/verificar.py "$run/analysis"
  python3 code/descomponer.py "$run/analysis" "$run/decomposition"
  python3 code/suprimir.py "$run/analysis" "$run/decomposition" "$run/published"   # disclosure control: no single-declaration kg/fob; runs the attack check (code/ataque_divulgacion.py)
  python3 code/check_release.py "$run/published" "$run/published"   # all 12 published CSVs, within tolerance
  python3 code/seguimiento_base_fija.py --check "$run/published"   # 2023 against 2020-2021, from the rebuilt aggregates
  python3 -m unittest discover -s code -p test_45.py
  # Optional: rebuild the note and slides from the published results/ (skipped without LaTeX).
  if command -v latexmk > /dev/null 2>&1; then bash paper/build.sh
  else echo "latexmk not found; skipping paper/build.sh (note and slides)"; fi
  echo "Outputs in projects/45-fertilizer-import-substitution/$run"
}

run_03() {
  sh "$root/projects/03-fx-forecast-evaluation/run_all.sh" "$@"
}

case "${1:-all}" in
  45) run_45 ;;
  03) shift; run_03 "$@" ;;
  all) run_45; run_03 ;;
  *) echo "usage: ./run_all.sh [45 | 03 [--check]]" >&2; exit 2 ;;
esac
