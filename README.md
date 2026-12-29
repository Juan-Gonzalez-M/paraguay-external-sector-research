# Paraguay external sector research

**Preliminary and exploratory research in progress.** Results are descriptive, can change, and are not an official statistic of any institution.

The views expressed are those of the author and do not necessarily reflect those of the Central Bank of Paraguay.

## Main finding

**Main result so far (project 45, descriptive pilot).** Among eligible
product-years of imports for consumption (customs regime IC04) for three
fertilizer products in Paraguayan customs records (2015–2024), six met the primary rule, which uses a two-year
reference, a previous leader share of at least 50% and a leader decline of at
least 30%. Other origins fully offset the decline in two DAP episodes, in
which total quantities rose. All three 2022 episodes showed partial offsets
under this reference. In an exact split of each leader loss, under the valuation
convention used, the accounting contribution of the share change is at least
45% in every episode; by construction,
the full offsets are the episodes in which total volume did not fall. This reading is sensitive: against 2021 alone the 2022
potassium chloride ratio turns negative (0.115 to −0.080) and DAP 2022 is no
longer an episode; if goods cleared from bonded warehouses (regime IC09)
are added, the selected episodes are the same and the
urea ratio is withheld by the disclosure control (stability refers to those
episodes only); against the same 2020–2021 reference, in 2023 other origins
more than offset Russia's fall, with ratios of 1.101 for urea and 1.143 for
potassium chloride, outside the rule (files `seguimiento/`, `candidatos.csv` and `candidatos_sensibilidades.csv`
in the `results/` folder of the project). The question was also taken to ten Latin
American countries with monthly data: purchases fell in nine of them (27% in
Paraguay; 8% for the ten together, 23% without Brazil; the Dominican Republic's
small fall depends on how kilograms are imputed), and the comparison does not inform on whether suppliers were replaced
(`region/`, in the same folder). Total volume is not demand,
and DAP rests on few declarations. Released tables withhold any
kilograms or FOB of a single declaration row, also by difference
(`DATA_SOURCES.md`). The design is
retrospective and descriptive, with no sampling inference for the episodes (no p-values or
standard errors; they are not independent shocks). See [the project
README](projects/45-fertilizer-import-substitution/) for the sensitivities
and limitations.

## What it does

Version 1.2.0 (23 December 2026); what changed is in [`CHANGELOG.md`](CHANGELOG.md).

Research on the exchange rate, external shocks and imported inputs in
Paraguay, a small, open, partially dollarized, commodity-exporting economy
whose central bank targets inflation under a floating exchange rate. Causal
claims are made only where the design supports them, and descriptive work is
labelled as such. Projects move to their own repositories as they mature. The wider research agenda is described in
[paraguay-research-agenda](https://github.com/Juan-Gonzalez-M/paraguay-research-agenda).

| Project | Question | Status | In this repository |
|---|---|---|---|
| [45 — When Imports from the Dominant Origin Fall: Reallocation and Total Volume in Paraguay's Fertilizer Imports](projects/45-fertilizer-import-substitution/) | When registered imports from the dominant origin of a fertilizer product fall, do other origins offset what that origin lost? | research brief (preliminary; descriptive pilot) | code, aggregate results, Research Brief and slides, Spanish research record |
| Regional exposure to global financial and oil-supply news | How does Paraguay's response to global monetary and oil-supply news compare with that of eight other South American economies? | in progress | description only |
| Argentine exchange-rate shocks and cross-border activity | What do visitor-survey margins and trade and price series permit one to say about cross-border shopping and spillovers from Argentine exchange-rate episodes? | in progress | description only |

### Projects described without code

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

## Reproduce

```sh
./run_all.sh 45         # project 45: download (~16.5 GB), extract, analyse, verify
./run_all.sh 45-region  # project 45: regional comparison, once the UN Comtrade responses are in place
./run_all.sh            # same as ./run_all.sh 45
```

Python dependencies (release-run versions) are pinned in
[requirements.txt](requirements.txt): `pip install -r requirements.txt`. The
published CSVs can be checked against `results/SHA256SUMS` in the project folder.
Project 45 reproduces only if the 120 downloaded customs CSV files and the M49
page match the recorded SHA-256 byte for byte; otherwise the run stops. Both are
downloaded at run time (a local copy with the same hash is accepted); without
network access and without such copies, project 45 cannot be rebuilt. See the
project README for requirements and outputs.

## Data

- Every input is public; licence status is recorded per source in
  [DATA_SOURCES.md](DATA_SOURCES.md) ("not verified" where the terms could not
  be confirmed).
- Raw files are not redistributed. The customs files and the country list are
  downloaded at run time and checked by SHA-256 against the inventoried vintage;
  a revised file is rejected. The monthly trade data of the regional comparison
  have to be obtained from UN Comtrade by the user, under its terms: the address
  and the steps are in the [project README](projects/45-fertilizer-import-substitution/#obtaining-the-comtrade-data).

## Repository structure

`projects/NN-slug/` one folder per project, each with `README.md`, `src/` code and tests, `data/`, `results/` (with `SHA256SUMS`), `paper/`, `slides/` and `docs/` · `run_all.sh` entry point that delegates to a project · `requirements.txt` · `DATA_SOURCES.md` · `CHANGELOG.md` · `CITATION.cff` · `LICENSE`.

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
individual records are reproduced (see [DATA_SOURCES.md](DATA_SOURCES.md)).
Cite with [CITATION.cff](CITATION.cff).

*This repository is not an official publication or statistic of the DNA/DNIT, of the Central Bank of Paraguay, of the Paraguayan State or of any other institution, and is not sponsored or endorsed by any of them; it is independent research using public data.*

## Use of AI tools

AI tools assisted with writing and reviewing the code and documentation. All reported results were verified against scripted outputs, and the analysis, interpretation and conclusions are the author's own.
