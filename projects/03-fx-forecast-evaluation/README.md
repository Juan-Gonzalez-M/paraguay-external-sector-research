# 03 - Historical evaluation of PYG/USD forecasting methods

> **Note on the exchange-rate evaluation.** This repository contains no forecast of any future value of the PYG/USD rate. Its 4,500 model-generated values are retrospective forecasts for months that had already been observed (the last is July 2026) and serve only to score methods against outcomes. They are not a projection, expectation or view of the Central Bank of Paraguay or of the author about the exchange rate, and are not investment advice.

> **Preliminary.** A historical evaluation of econometric forecasting methods, not a forecast; no current forecast of the Guarani is issued. The views expressed are those of the author and do not necessarily reflect those of the Central Bank of Paraguay.

Retrospective, paired evaluation of simple forecasts of the Guarani/US dollar rate for three distinct monthly
targets (reconstructed mean, last daily record, published average), plus a conservative-availability exercise.
It issues no forecast beyond the last origin (2026-06). Specification: `docs/SPEC.md`, written before this
reimplementation of an earlier evaluation of the same sample (not before that evaluation).

## Main results (RMSE in PYG per USD, 90 common origins 2019-01 to 2026-06, h = 1)
| Target | no change | AR | with controls | gap (last value fixed) |
|---|---|---|---|---|
| reconstructed mean | 110.51 | 103.85 | 103.70 | 76.81 |
| last record | 134.80 | 136.36 | 132.80 | 134.80 |
| published average | 104.86 | 95.66 | 94.93 | 89.09 |

Information cut-offs: in the main exercise each origin t uses every daily quote up to t, the published average of t
(assumed available at the origin) and controls up to t−1; in the conservative exercise, the last daily record of t,
the published average and matured labels up to t−1 and controls up to t−2. All exercises use a single retrospective
vintage of each series. For the last record, holding the last value fixed is no change itself; the model with
controls is slightly lower (132.80 against 134.80) with intervals that include zero.

The published average is a separately published series, so its comparison may also reflect differences between
the two series. For the availability exercise at h = 4, 5, 12 no alternative evaluated obtained a lower sample RMSE
than no change over the full sample (`results/metrics.csv`), a sample ranking by horizon and loss, not equivalence;
at h = 12 every alternative has a lower mean absolute error.
At h = 1 the own-rate rule had the lowest full-sample RMSE (83.79 against 89.09), but with one more month of assumed
publication delay (group `availability_lag2`, added after review) its RMSE is 93.66 and no change is lowest at every
horizon. Intervals (pointwise, exploratory, no multiple-comparison adjustment) and the DM diagnostic are in
`results/inference.csv`; most block intervals include zero. Overlapping origins do not establish an effective sample
size, DM is a diagnostic in partly nested comparisons, and blocks of 3 and 6 months do not cover h = 12. Results are retrospective on the current data revision with assumed lags, not real-time forecasts.

## Layout
- `code/` pipeline (`build_targets.py`, `forecast.py`, `metrics.py`), independent verifier (`verificar.py`), parity
  (`check_parity.py`), release check (`check_release.py`), FRED fetch/verify (`download_fred.py`), tests (`test_03.py`).
- `data/derived/` central-bank series; `data/cache/` FRED (gitignored). `MANIFEST.csv` lists hashes and sources.
- `results/` published outputs, `SHA256SUMS`, `PARITY.json`, `reference/` (figures of the original evaluation).
  `results/predictions.csv` holds only target months that had already been observed (the last is 2026-07).

## Run
The main result (no change, AR and last value fixed) is rebuilt from the inputs included here. The 954
predictions of the models with controls depend on a FRED vintage that may since have changed.
`./run_all.sh --check` verifies the published results without rebuilding; `./run_all.sh` rebuilds into
`results/_runs/` and compares. Python 3 with pandas and numpy only. `./run_all.sh` first downloads the two FRED
series (`code/download_fred.py`) and keeps them, or an existing local copy, only if the SHA-256 matches
`MANIFEST.csv`; no dated archive of that vintage is recorded, so its recovery is not guaranteed. Without it, models
using controls are skipped and reported as such: 3,546 of the 4,500 published predictions are rebuilt (2,178 of
2,790 outside the delay sensitivity); the others are the predictions of the models with controls. `--check`
re-derives targets, recomputes every loss and re-estimates the availability models without controls; it does not
re-estimate the regressions with controls.

## Parity with the original evaluation (`results/PARITY.json`)
Of 51 reference rows: 39 exact, 12 approximate (RMSE within 0.5 % and identical model ranking; the exact
specification of those models was not recovered), 0 failed. The block interval of the original text is
informational only.

I used AI tools to help write and review the code, and verified the reported results against scripted outputs.
