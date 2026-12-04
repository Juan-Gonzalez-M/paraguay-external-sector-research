# Paraguay external sector research

> **Note on the exchange-rate evaluation.** This repository contains no forecast of any future value of the PYG/USD rate. Its 4,500 model-generated values are retrospective forecasts for months that had already been observed (the last is July 2026) and serve only to score methods against outcomes. They are not a projection, expectation or view of the Central Bank of Paraguay or of the author about the exchange rate, and are not investment advice.

> **Preliminary and exploratory research in progress.** Results may change; projects move to their own repositories as they mature. The views expressed are those of the author and do not necessarily reflect those of the Central Bank of Paraguay.

**Project 03, historical evaluation of forecasting methods.** In a
retrospective, paired evaluation of simple econometric methods for the
Guarani/US dollar rate (90 monthly origins, 2019-01 to 2026-06, one month
ahead), the definition of the target and the use of the current month's
daily data matter more than the choice among the models evaluated: for the
monthly mean of the daily rate, holding the last daily value of the origin month fixed
gives a root mean squared error of 76.81 PYG per USD, against 110.51 for no
change in the monthly mean and 103.85 for an autoregression. Each origin
uses every daily quote of its month, that month's published average (assumed
available at the origin) and the controls up to the previous month; the
conservative exercise uses the last daily record of the month, the published
average up to the previous month and controls up to two months earlier, and
all exercises use a single retrospective vintage of each series. For the last
daily record of the month, holding it fixed is no change itself, and for the published monthly
average, a separately published series, it is smaller; that comparison may also
reflect differences between the two series, not only averaging. Under
conservative assumptions on data availability, no alternative evaluated had a
lower sample RMSE than no change at 4, 5 and 12 months over the full sample (a
sample ranking, not a test of equivalence; at 12 months every alternative had a
lower mean absolute error). The one-month advantage of the own-rate rule in that
exercise reverses with one more month of assumed publication delay. This is an evaluation
of methods on the current revision of the data with assumed publication lags;
it is not a forecast, and no forecast of the Guarani is issued. See [the
project README](projects/03-fx-forecast-evaluation/).

**Main result so far (project 45, descriptive pilot).** Among eligible
IC04 product-years for three fertilizer products in Paraguayan customs
records (2015–2024), six met the primary rule, which uses a two-year
reference, a previous leader share of at least 50% and a leader decline of at
least 30%. Other origins fully offset the decline in two DAP episodes, in
which total quantities rose. All three 2022 episodes showed partial offsets
under this reference. In an exact split of each leader loss, under the valuation
convention used, the accounting contribution of the share change is at least
45% in every episode; by construction,
the full offsets are the episodes in which total volume did not fall. This reading is sensitive: against 2021 alone the 2022
potassium chloride ratio turns negative (0.115 to −0.080) and DAP 2022 is no
longer an episode; with IC04+IC09 the selected episodes are the same and the
urea ratio is withheld by the disclosure control (stability refers to those
episodes only); against the same 2020–2021 reference, in 2023 other origins
more than offset Russia's fall, with ratios of 1.101 for urea and 1.143 for
potassium chloride, outside the rule (`results/seguimiento/`, `results/candidatos.csv`,
`results/candidatos_sensibilidades.csv`). Total volume is not demand,
and DAP rests on few declarations. Released tables withhold any
kilograms or FOB of a single declaration row, also by difference
(`DATA_SOURCES.md`). The design is
retrospective and descriptive, with no sampling inference (no p-values or
standard errors; the episodes are not independent shocks). See [the project
README](projects/45-fertilizer-import-substitution/) for the sensitivities
and limitations.

Research on the exchange rate, external shocks and imported inputs in
Paraguay, a small, open, partially dollarized, commodity-exporting economy
whose central bank targets inflation under a floating exchange rate. Causal
claims are made only where the design supports them, and descriptive work is
labelled as such. The wider research agenda is described in
[paraguay-research-agenda](https://github.com/Juan-Gonzalez-M/paraguay-research-agenda).

| Project | Question | Status | In this repository |
|---|---|---|---|
| [03 — Historical evaluation of PYG/USD forecasting methods](projects/03-fx-forecast-evaluation/) | Which simple methods would have forecast the monthly Guarani/US dollar rate best, and does the answer depend on which monthly rate is forecast? | in progress (preliminary) | code, central-bank input series, results |
| [45 — Substitution across origins in imported fertilizer inputs](projects/45-fertilizer-import-substitution/) | When registered imports from the dominant origin of a fertilizer product fall, do other origins offset the drop in total volume? | in progress (descriptive pilot) | code, aggregate results, Spanish research record |
| Regional exposure to global financial and oil-supply news | How does Paraguay's response to global monetary and oil-supply news compare with that of eight other South American economies? | in progress | description only |
| Argentine exchange-rate shocks and cross-border activity | What do visitor-survey margins and trade and price series permit one to say about cross-border shopping and spillovers from Argentine exchange-rate episodes? | in progress | description only |

## Projects described without code

**Regional exposure to global financial and oil-supply news.** Panel local
projections with HAC inference for nine South American economies, comparing
alternative published measures of monetary-policy and oil-supply news shocks,
with calibrated inference. The aim is comparison, not a causal attribution of
differences to policy buffers. Code will be added when its data licences
(international financial series and published shock series) have been
checked.

**Argentine exchange-rate shocks and cross-border activity.** Partial
identification bounds on what border visitor-survey margins allow one to say
about cross-border shopping, and episode-based local projections with HAC
inference for trade and price series around Argentine exchange-rate episodes,
using a constructed parallel-market real exchange rate. Associations are
retrospective and not causal. Code will be added when the redistribution
terms of its sources have been checked.

## Conventions

- Every input is public; licence status is recorded per source in
  [DATA_SOURCES.md](DATA_SOURCES.md) ("not verified" where the terms could not
  be confirmed).
- Raw files are not redistributed. Downloaders verify each file's SHA-256
  against the inventoried vintage and reject revised files.
- I used AI tools to help write and review the code, and verified the reported results against scripted outputs.

## Reproduce

```sh
./run_all.sh 45         # project 45: download (~16.5 GB), extract, analyse, verify
./run_all.sh 03 --check # project 03: verify the published results (no rebuild)
./run_all.sh 03         # project 03: rebuild into results/_runs/ and compare
./run_all.sh            # both
```

Python dependencies (release-run versions) are pinned in
[requirements.txt](requirements.txt): `pip install -r requirements.txt`. The
published CSVs can be checked against each project's `results/SHA256SUMS`.
Project 45 reproduces only if the 120 downloaded customs CSV files and the M49
page match the recorded SHA-256 byte for byte; otherwise the run stops. Both are
downloaded at run time (a local copy with the same hash is accepted); without
network access and without such copies, project 45 cannot be rebuilt. Project
03 rebuilds its main result from the included inputs; the 954 predictions of the
models with controls need the recorded FRED vintage, which may no longer be
served. See each
project's README for requirements and outputs.

## Citation and licence

The MIT licence ([LICENSE](LICENSE)) covers the code and the author's own
text. It does not relicense the sources: the aggregate results of project 45
and the customs origin and provenance labels it reproduces as categories
are derived from the DNA monthly item-level files, covered by the open-data
licence of the Paraguayan State set in Decree 4064, Annex II
(<https://digestolegislativo.gov.py/ups/leyes/8936.pdf#page=16>), as
identified in the official catalogue entry
(<https://www.datos.gov.py/dataset/portal-de-datos-abiertos-dna-py>), which
permits transformation and distribution with attribution. Attribution:
Dirección Nacional de Aduanas (Paraguay), datos abiertos, Nivel Ítem; no
individual records are reproduced. The central-bank series of project 03
are distributed under the central bank's open-data licence (see
[DATA_SOURCES.md](DATA_SOURCES.md)).
Cite with [CITATION.cff](CITATION.cff).

*This repository is not an official publication or statistic of the DNA/DNIT, of the Central Bank of Paraguay, of the Paraguayan State or of any other institution, and is not sponsored or endorsed by any of them; it is independent research using public data. The views expressed are those of the author and do not necessarily reflect those of the Central Bank of Paraguay.*
