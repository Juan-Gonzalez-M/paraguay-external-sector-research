# Ex-ante specification

Written before the port was run; parity tolerances are in `code/check_parity.py` and were not changed afterwards.
It fixes the specifications of this reimplementation of an earlier evaluation of the same sample; it is not a
pre-registration made before that earlier evaluation, whose results were known when it was written. The section
"Sensitivity added after review" was written after the results above and changes none of them.

## Question and scope
Retrospective evaluation, on the current data revision, of simple PYG/USD forecasting methods at one-step horizon
(and 1, 4, 5, 12 months in the availability exercise). No forecast beyond the last origin (2026-06) is issued.
Out of scope: forward curve, equilibrium-rate models, cointegration, the international position, VAR/ridge/threshold
variants, and any financial-indicator series.

## Targets (three distinct objects)
- M: monthly mean reconstructed from the daily reference rate (sell).
- L: last daily record of the month.
- O: published monthly average (sell).
M, L and O are never interchanged. Edge months of the daily span are excluded, and so is any month whose last record
is more than 7 days before month end (`results/targets_monthly.csv`, `results/coverage.csv`).
`results/official_vs_reconstructed.csv` reports M - O.

## Origins and information
Common origins 2019-01 to 2026-06 (90) for h = 1; subperiods 2019-2022 and 2023-2026-06. For h > 1 origins whose
target is not yet observed are listed in `results/origins_excluded.csv`.
Assumed lags (not observed release dates): standard groups use data up to the origin month t. The availability group
assumes origin = last daily record of t, published average up to t-1, external controls up to t-2 and labels matured
up to t-1. Embargo is by construction (panel truncated at the origin; O_t masked) and is tested.

## Models (fixed in advance, nothing selected on the evaluation history)
Direct-horizon OLS on the label 100*log(y_{t+h}/base_t), expanding window, minimum 60 training rows.
- rw: no change on the base level. For M this is "no change in the average" (benchmark 110.51 RMSE), different from
  "last daily value held fixed" (gap).
- gap: last daily value of the origin month held fixed.
- ar: own lagged return. full: own return plus broad dollar return, log VIX, soybean return (lag 1).
- availability: gap_published, ar_gap_published (own L return, gap L_t vs O_{t-1}, own O return), fundamentals
  (the same plus controls at lag 2).
Errors are scored in levels (PYG per USD): pred_level = base * exp(ret/100).

## Comparison and inference
All comparisons are paired on the same origins. Per horizon, `results/inference.csv` reports, labelled separately:
the mean paired MSE difference (benchmark minus alternative) with a moving-block bootstrap 95 % interval
(block lengths 3, 6, 12; B = 10000; fixed seed; pointwise and exploratory intervals, without adjustment for
multiplicity; blocks at least as long as the horizon are preferred), and a Diebold-Mariano statistic with Bartlett HAC (bandwidth
max(h-1, floor(4*(n/100)^(2/9)))), a diagnostic only. A negative result at h = 4, 5, 12 is worded: no alternative
evaluated obtained a lower sample RMSE than the benchmark.

## External data
Central-bank series are distributed (open-data licence). FRED series are not redistributed: the cache is gitignored
and verified by SHA-256 (`MANIFEST.csv`, `code/download_fred.py`). `code/build_targets.py` uses the cache only if
both files match those hashes; otherwise the models with controls are disabled and a notice is printed.

## Sensitivity added after review (not ex ante)
Group `availability_lag2`: the availability group with one more month of assumed publication delay. Published
average and matured labels up to t-2, external controls up to t-3; same origins, horizons (1, 4, 5, 12), models and
benchmark (rw). It is reported separately (`results/metrics.csv`, `results/inference.csv`) and does not alter the
groups above: their predictions, metrics and intervals are unchanged.
