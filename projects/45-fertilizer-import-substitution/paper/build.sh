#!/usr/bin/env bash
# Build the note (paper/note.pdf) and the slides (slides/slides.pdf) of project 45 from results/.
# Usage (from anywhere):  bash paper/build.sh
#   Checks every CSV listed in results/SHA256SUMS first, then writes paper/numbers.tex and
#   paper/figures/*.pdf from those CSVs (never from results/_runs/, which git does not track),
#   compiles with latexmk and fails on undefined references or citations.
#   Compilation logs go to $LOGDIR (default: a fresh temporary directory); auxiliary files are removed.
#   Needs Python 3 with pandas and matplotlib, latexmk and a TeX distribution with Beamer.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
proj="$(dirname "$here")"
logdir="${LOGDIR:-$(mktemp -d)}"
mkdir -p "$logdir"
logdir="$(cd "$logdir" && pwd)"  # absolute: build() changes directory before writing logs

if [ "$#" -ge 1 ]; then echo "paper/build.sh takes no arguments (it builds from results/)" >&2; exit 2; fi
( cd "$proj/results" && shasum -a 256 -c SHA256SUMS ) || { echo "results/ differs from results/SHA256SUMS" >&2; exit 1; }
( cd "$proj/results/seguimiento" && shasum -a 256 -c SHA256SUMS ) || { echo "results/seguimiento/ differs from its SHA256SUMS" >&2; exit 1; }
( cd "$proj/results/region" && shasum -a 256 -c SHA256SUMS ) || { echo "results/region/ differs from its SHA256SUMS" >&2; exit 1; }
python3 "$here/make_numbers.py" "$proj/results"
python3 "$here/make_figures.py" "$proj/results"

build() {  # $1 = directory, $2 = basename
  ( cd "$1" && latexmk -pdf -interaction=nonstopmode -halt-on-error "$2.tex" > "$logdir/$2.latexmk.log" 2>&1 ) || {
    echo "LaTeX build of $2 failed; see $logdir/$2.latexmk.log and $1/$2.log" >&2; exit 1; }
  cp "$1/$2.log" "$logdir/$2.log"
  if grep -E "undefined|Undefined" "$1/$2.log" > /dev/null; then
    echo "Undefined references or citations in $2; see $logdir/$2.log" >&2; exit 1; fi
  if grep -E "^(Overfull|Underfull)" "$1/$2.log" > /dev/null; then
    echo "Overfull or underfull boxes in $2; see $logdir/$2.log" >&2; exit 1; fi
  ( cd "$1" && latexmk -c "$2.tex" > /dev/null 2>&1 && rm -f "$2.bbl" "$2.nav" "$2.snm" "$2.vrb" "$2.log" )
}
build "$here" note
build "$proj/slides" slides
echo "Built paper/note.pdf and slides/slides.pdf (logs: $logdir)"
