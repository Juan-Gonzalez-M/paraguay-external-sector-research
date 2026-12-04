#!/bin/sh
# Rebuild project 03 (historical evaluation of PYG/USD forecasting methods) into a new folder under results/_runs/
# and compare it with the published results/.
# Needs Python 3 with pandas and numpy only. Release run: Python 3.9.6, pandas 2.3.3, numpy 2.0.2.
#
#   run_all.sh            full rebuild; first fetches the two FRED control series into data/cache/ and keeps them only
#                         if they match the recorded SHA-256 (code/download_fred.py; a verified local copy is used as is);
#                         otherwise the models using external controls are skipped and the report says so
#   run_all.sh --check    verification only: reuses the published results/ (hashes; targets and metrics re-derived
#                         from the data; the availability models without external controls re-estimated, not every
#                         prediction; unit tests, parity table); no rebuild
set -eu
cd "$(dirname "$0")"
if [ "${1:-}" = "--check" ]; then
  (cd results && shasum -a 256 -c SHA256SUMS)
  python3 code/verificar.py results
  python3 code/check_parity.py results results/reference "${TMPDIR:-/tmp}/parity_03.json" | tail -4
  python3 code/download_fred.py --verify || echo "WARNING: FRED cache absent or different; controls not re-verified"
  python3 -m unittest discover -s code -p test_03.py
  echo "check ok"
  exit 0
fi
run="results/_runs/$(date -u +%Y%m%dT%H%M%SZ)"
python3 code/download_fred.py || echo "WARNING: FRED series not fetched or different from the recorded vintage; continuing without controls"
python3 code/build_targets.py "$run"
python3 code/forecast.py "$run"
python3 code/metrics.py "$run/predictions.csv" "$run"
python3 code/verificar.py "$run"
python3 code/check_parity.py "$run" results/reference "$run/PARITY.json"
python3 code/check_release.py "$run" results
python3 -m unittest discover -s code -p test_03.py
if command -v latexmk > /dev/null 2>&1; then bash paper/build.sh
else echo "latexmk not found; skipping paper/build.sh (note and slides)"; fi
echo "Outputs in projects/03-fx-forecast-evaluation/$run"
