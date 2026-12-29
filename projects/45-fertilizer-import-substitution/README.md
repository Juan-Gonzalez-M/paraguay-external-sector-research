# When Imports from the Dominant Origin Fall: Reallocation and Total Volume in Paraguay's Fertilizer Imports (project 45)

*The views expressed are those of the author and do not necessarily reflect those of the Central Bank of Paraguay.*

**Status: research brief. Descriptive pilot; preliminary results that may change.**

**Main result.** Among eligible IC04 product-years for three fertilizer
products, six met the primary rule, which uses a two-year reference, a
previous leader share of at least 50% and a leader decline of at least 30%.
Other origins fully offset the decline in two episodes, both DAP (2021 and
2024), in which total registered quantities rose (+34.89% and +70.59%). All
three 2022 episodes showed partial offsets under this reference (urea,
potassium chloride and DAP; *R* = 0.478, 0.115 and 0.244). An exact split of each
leader loss into a scale term (the change in total volume) and a
reallocation term (the shift in shares) gives an accounting contribution of
the share change of at least 45% of the loss in every episode under the
valuation convention used (not a cause; with the reverse convention, scale at the final
share and share change at the reference volume, the minimum is 69.22%); in the four partial offsets the scale term is
28–55%. *R* ≥ 1 is the same event as total volume not falling.

**Did the same happen across the region?** The question was taken to ten Latin
American countries with monthly UN Comtrade data (112 country-product pairs).
Those that relied more on Russia and Belarus did not cut total purchases
detectably more (+7 points between full and no dependence; 95% interval −19 to
+33), but their loss of those two origins cannot be told apart from usual movements, so
the comparison **does not inform on replacement**: it neither shows it nor
rules out an effect. What it shows is a fall in nine of the ten countries (small in the
Dominican Republic, where it depends on how kilograms are imputed): 8%
for the ten together, 23% without Brazil (75% of the volume, −3%), 27% in
Paraguay. See *The regional comparison*.

**This reading depends on choices that change it** (figures from
`results/candidatos.csv`, `results/candidatos_sensibilidades.csv` and
`results/episodios.csv`):

- *Reference period.* Against 2021 alone (variant `referencia_1anio`), the
  2022 potassium chloride ratio is *R* = −0.080 (other origins also fell),
  DAP 2022 is no longer an episode (Russia's 2021 share is 0.458, below 0.5;
  its ratio would be −0.325) and urea 2022 has *R* = 0.652. The count stays
  at six episodes and two full offsets, but the set changes: urea 2017
  (*R* = 1.758) and DAP 2020 (0.311) enter, DAP 2021 and DAP 2022 drop out.
- *Population.* With IC04+IC09 (variant `poblacion_IC04_IC09`) the selected
  episodes are the same and their other ratios do not change; the urea 2022
  ratio (0.478 with IC04) is withheld by the disclosure control (see *Data and
  population*). This stability refers to the selected episodes only: outside
  them, the 2023 potassium chloride ratio rises (1.816 with IC04+IC09).
- *Follow-up.* After the DAP 2021 full offset, total DAP quantities in 2022
  were 29.91% below the 2019–2020 reference (`cambio_total_t1`). DAP 2024
  has no follow-up year in scope.
- *Horizon.* Against the same 2020–2021 reference as the 2022 episodes,
  other origins more than offset Russia's 2023 fall for urea and potassium
  chloride (*R* = 1.101 and 1.143), and for DAP the ratio stays below one
  (`results/seguimiento/seguimiento_2023_base_fija.csv`, computed by
  `src/seguimiento_base_fija.py` from the published aggregates only; where
  Russia's 2023 cell is pooled, the file gives bounds). One year after 2022,
  the partial offsets of urea and potassium chloride are therefore not
  repeated. The main-rule candidates for 2023 use the moving 2021–2022
  reference (*R* = 1.552 and 1.494; DAP withheld by the disclosure control),
  which is not comparable with the 2022 episodes; they are not episodes
  because Russia's 2021–2022 share was below 0.5 (0.390, 0.476 and 0.365).

The design is retrospective and descriptive: the contract was fixed after a
feasibility inspection and two corrections followed preliminary results (see
below). There is no sampling inference for the episodes (no p-values or standard errors), and
the episodes are not independent shocks.

When registered imports of a fertilizer product from its dominant origin fall,
do imports from other origins offset what the dominant origin lost? This project
answers that question descriptively for three HS6 subheadings that Paraguay
imports: urea (310210), potassium chloride (310420) and diammonium phosphate,
DAP (310530). It uses item-level customs declarations published by Paraguay's
customs administration (DNA) for January 2015 to December 2024.

It is a contractual accounting exercise, **not a causal estimate**. A fall
selected on the observed quantity itself does not identify a supply shock: it
may reflect demand, inventories, quality changes, customs procedures or
voluntary substitution. Nothing here measures effective supply, fertilizer
use, inventories, technological elasticities or welfare, and nothing here
recommends a supplier country.

## Data and population

- 120 monthly item-level files (13,360,960 records); 10,309 rows belong to
  the three subheadings.
- Primary population: declarations under customs regime **IC04** (import for
  consumption with transport document). It counts declarations under that
  regime, not all physical entries or unique definitive imports, and it is not
  called "total imports of Paraguay". IC04+IC09 (IC09: nationalisation from a
  bonded warehouse, not treated as equivalent to IC04) is reported as a
  sensitivity.
- Unit of analysis: HS6 product × country of origin × year. Shares are in
  kilograms of merchandise (not nutrients). Country of **origin** is taken from
  its own field through an explicit label-to-code assignment by the author
  (`data/ASIGNACION_ORIGEN.csv`, 66 labels → 41 ISO alpha-2 codes). The M49
  country names and codes are not included: `src/download_m49.py` takes them
  at run time from the UN M49 page identified by its SHA-256. Country of
  provenance is never used as a proxy.
- Admissible: 28 of 30 product-years. Urea 2019 is blocked by one row with a
  declared zero quantity; potassium chloride 2024 by two repeated
  declaration/item keys (four rows). Those rows are kept and the affected
  years are not silently repaired.
- **Disclosure control of the released tables** (`src/suprimir.py`, run by
  `run_all.sh` before `check_release.py`). Threshold: no kilograms or FOB of a
  cell built from a single declaration row are published. Complementary
  suppression: no such value can be recovered by difference between IC04 and
  IC04+IC09, a year and its months or tariff positions, or a product total
  and its origins; withheld origin cells are pooled per product-year, month or
  position in an `OTHER_SUPPRESSED` row (whose own kg and FOB are left empty
  where needed), and derived figures that would reveal a withheld value are
  left empty (`n.p.` in the research brief). The linear identities above are checked
  by Gaussian elimination modulo a prime (exact modulo that prime; an
  independent rational-arithmetic check agreed for these CSVs). The HHI and
  maximum share (`concentracion.csv`, `hhi_*` in the candidate tables) are
  withheld in every product-year with an origin pooled in the annual table or
  a withheld total, and the unit-value decomposition terms wherever a group is
  pooled (a share is quoted in the research brief only where it is derived from published cells); `src/ataque_divulgacion.py` repeats the three attacks found in the
  audit (decomposition terms, maximum share with the leader, HHI with sum and
  sum of squares) and stops the run if any recovers a protected cell. This is
  not an exhaustive proof for non-linear channels. Rows are declaration rows, not declarants
  (the DNA publishes no declarant identifier, so concentration by declarant
  is undetermined). All analysis and verification use all published rows;
  only the released tables are suppressed. Details in `DATA_SOURCES.md`.

## Method (written contract; what was fixed when is set out below)

For product *p* in year *t*, let *q* be each origin's mean annual quantity in
*t−2* and *t−1* and *Q* their sum. The leader is the origin with the largest
*q*, chosen before looking at *t*; an exact tie excludes the candidate. An
episode requires a leader share *q*<sub>leader</sub>/*Q* ≥ 0.5 and a fall in
the leader's quantity of at least 30%. With *D* the leader's loss and *G* the
net change of all other origins against the same reference (it can be
negative), the substitution ratio is **R = G/D** (not truncated).
*R* ≥ 1 is, by construction, equivalent to total volume not falling; the two
are not reported as separate findings. No p-values or standard errors are
computed: products and years share global and local conditions. All
candidates, including blocked ones and those that fail the rule, are
published.

The reference period and episode rule were fixed in writing before the first
episode calculation. The contract that fixes them (Spanish, `docs/es/CONTRATO.md`;
identical to the research record except for one redacted sentence about internal
presentation material, see `docs/es/README.md`) was written after a feasibility
inspection. The
numeric grammar and the country-identity mapping were corrected after
reviewing preliminary results; this is documented in `docs/es/INCIDENCIAS.md`
and `docs/es/ADENDA_ORIGEN.md`. It is therefore **not** an intact hold-out or a
historical pre-registration. The thresholds did not change after the
contract was written.

## Results (analysis v3)

The share of the prior leader's volume loss offset by other origins varies
across the six selected episodes (*R* from 0.095 to 3.774). Other origins
fully offset the leader's fall in two of them, both DAP, with total quantities
rising. In 2022, under the two-year reference, all three products show
partial offsets and total quantities below the 2020–2021 mean. See the
sensitivities above and the limitations below before reading these as a
response of importers.

| Product | Year | Previous leader | Previous share (%) | Leader fall (%) | R | Total change (%) |
|---|---:|---|---:|---:|---:|---:|
| Urea | 2022 | Russia | 53.98 | 66.13 | 0.478 | −18.64 |
| Potassium chloride | 2022 | Russia | 59.09 | 59.43 | 0.115 | −31.07 |
| DAP | 2018 | Russia | 60.64 | 64.28 | 0.095 | −35.27 |
| DAP | 2021 | Russia | 90.89 | 31.96 | 2.201 | +34.89 |
| DAP | 2022 | Russia | 60.41 | 80.75 | 0.244 | −36.89 |
| DAP | 2024 | United States | 55.93 | 45.51 | 3.774 | +70.59 |

The non-overlapping selection (per product, the first episode in time is
kept and each further one must be at least three years after the last kept,
so that their *t−2…t* windows do not overlap) keeps five episodes (it drops
DAP 2022 after DAP 2021) and also has two full offsets. They are not five independent
shocks, and the fraction is not a probability of national resilience. In 2023,
against the 2020–2021 reference, total quantities were +5.46% (urea), +8.12%
(potassium chloride) and −16.73% (DAP); these are not year-on-year rates.
DAP 2024 is censored (no follow-up year in scope).

**Concentration can reappear elsewhere.** For urea the HHI (kg) lies in
0.39–0.40 in 2021, 0.25–0.26 in 2022 and 0.73–0.74 in 2024, when Bolivia accounts for
84.47% of observed IC04 kilograms. For DAP, China accounts for 77.66% in 2024
(HHI 0.63–0.64). The index itself is withheld where origins are pooled; these
are bounds computed from the published cells only. These describe the composition of the regime, not dependence of
domestic consumption.

**Unit values.** The aggregate FOB USD/kg (total FOB over total kilograms,
not a mean of annual ratios) in 2022 rose against 2020–2021 by 93.57% (urea),
180.02% (potassium chloride) and 83.27% (DAP). FOB/kg is a unit value, not a
homogeneous price. A symmetric decomposition by origin × national tariff line
is computed (`src/descomponer.py`), but its four terms are withheld in
`results/descomposicion_valor_unitario.csv` (n.p.): in every episode some
origin × tariff-line groups are pooled by the disclosure control, and the
entry and exit terms, with the published cells, gave back single-declaration
cells. Only the levels, the total change and the group counts are released.

**Sensitivities.** All variants are published (summary in
`results/sensibilidades.csv`, candidate-level detail in
`results/candidatos_sensibilidades.csv`); the most favourable one is not
selected.

| Variant | Admissible candidates | Episodes | Full offsets |
|---|---:|---:|---:|
| Main: leader 50%, fall 30%, 2-year mean | 20 | 6 | 2 |
| Fall 20% | 20 | 6 | 2 |
| Fall 40% | 20 | 5 | 1 |
| Leader 40% | 20 | 8 | 4 |
| Leader 60% | 20 | 3 | 1 |
| One-year reference | 21 | 6 | 2 |
| IC04+IC09, separate | 20 | 6 | 2 |

The median *R* ranges from 0.244 to 0.986 across threshold variants (0.482
with a one-year reference; withheld with IC04+IC09). The median accounting ratio
varies across the tested rules, which can select different sets of episodes.

## The regional comparison

`src/region.py` compares the twelve months from March 2022 with the two years
before, in Argentina, Brazil, Chile, Colombia, the Dominican Republic, El
Salvador, Guatemala, Mexico, Panama and Paraguay. A pair is a country and a
six-digit fertilizer product. The change in total purchases is regressed on the
share of Russia and Belarus in the base, with product effects and the same
weight for every country, split across its products by volume; intervals are clustered by country. The same
calculation at 15 false dates (January 2020 to March 2021) shows what is usual.

| Sample | Purchases | Estimate (points) | 95% interval | False dates |
|---|---|---:|---:|---:|
| Main (112 pairs) | total | +7 | −19 to +33 | −17 to +16 |
| Main | from Russia and Belarus | −28 | −62 to +7 | −38 to −9 |
| Without Brazil | total | +5 | −18 to +27 | −18 to +18 |
| With Bolivia | total | −33 | −99 to +34 | +8 to +37 |
| With country effects | total | −10 | −50 to +29 | |
| Belarus, potassium chloride | total | −15 | −143 to +113 | +25 to +325 |
| Belarus, potassium chloride | from Belarus | −97 | −116 to −78 | −83 to +1 |

- With the standard error estimated here, a difference of about 35 points would
  be detected with 80% probability (an approximation made after estimating:
  t(9) quantiles, `paper/make_numbers.py`); the protocol expected 40 to 50.
- Guatemala is missing from the false dates of 2020 (12 of the 15), and from
  those of 2019 with a one-year base, because Comtrade has only January for it
  in 2018. The 2022 estimate without Guatemala is within the range given below
  for leaving out one country.
- The other eight variants in the protocol run from −8 to +24 points and four
  added later from −14 to +36, all with zero inside the interval
  (`results/region/variants.csv`). The highest leave out every pair with imputed
  kilograms, which drops most pairs.
- The protocol's other checks are in `results/region/checks.csv`: permutation
  *p*-values of 0.567 and 0.606, +2 to +18 points when one country or one
  product is left out, and −47 to +34 at false dates from January 2019 with a
  one-year base.
- A pair enters with an average of at least five thousand tonnes a year over the 24 base
  months and purchases in at least 12 of them, for products with at least three
  countries.
- A missing net weight takes the alternative quantity when it is in kilograms;
  if that is missing too, the value over the median unit value of the same
  six-digit code and month, computed from the world totals with a reported weight,
  without Bolivia (the code's median across months if the month has none).
  Weights whose unit value is more than four times away from that median are
  replaced in the same way, only in rows above USD 50,000 (`src/region.py`); the
  written protocol did not mention that threshold. The fall in the Dominican
  Republic is small and depends on this reference: with one median per code
  for all months it is about zero (its sign depends on how that median is taken),
  and the other eight falls remain.
- Superphosphates (`310311` and `310319`) count as one product. The query does not
  ask for `310310`, the code of the older classification that only Mexico used,
  until December 2020. In the main sample that pair could not have reached the 12
  months of purchases; the effect on the false dates was not checked.
- Bolivia is out of the main sample because Comtrade estimates nearly all its
  kilograms from 2022; with it, the estimate is below every false date, with
  zero inside a wide interval. The same holds for the Belarus total, which
  rests on 10 pairs.
- Purchases fell in nine of the ten countries; El Salvador is the exception, and
  the small fall in the Dominican Republic depends on how kilograms are imputed.
  The ten together bought 8% less, and 23% less without Brazil.
- In potassium chloride, purchases from Belarus fell 69% against the year
  before, and the loss grew with previous dependence, by more than at any false
  date (`results/region/belarus_kcl.csv`); whether their total purchases fell for that reason cannot be said.
- The main calculation, the false dates and the variants were written down
  before estimating, when some 2022 results for Paraguay and the yearly
  kilograms of each country were already known. The interval for the supplier,
  the Belarus rows, the country totals and four variants were added afterwards.
- The protocol would have read an interval that leaves out −40 points, as this
  one does, as ruling out a large effect. That reading was dropped after seeing
  the results. The protocol called the test uninformative on replacement only if
  the supplier's estimate was near zero; it is −28, and calling it uninformative
  because the false dates give similar values is a criterion adopted after
  estimating.

## Limitations

- **R mixes demand with reallocation.** *G* is the net change of all other
  origins against the reference, so it moves with total demand (prices,
  planted area, inventories) as well as with reallocation away from the
  leader. In 2022 total potassium chloride quantities fell 31.07% while its
  aggregate FOB/kg rose 180.02%; both full offsets (DAP 2021 and 2024)
  coincide with total quantities rising 34.89% and 70.59%. Without a demand
  counterfactual, *R* does not measure compensation as a behavioural
  response.
- **Shipment timing.** Episodes are annual sums of declarations. A fall can
  reflect when a few large shipments were declared, inventories or an
  existing trend, not only a change in sourcing.
- **DAP rests on few rows.** DAP has 27 to 50 IC04 rows per year in
  2015–2024, and the four DAP episodes rest on 27 to 42 rows in the episode
  year (`results/soporte.csv`); the United States, leader of the 2022–2023
  reference, had 5 rows in 2024, when China led (`results/anual_origen.csv`).
  Rows are declaration rows: the source has no declarant identifier, so the
  number of importers behind them, and concentration by declarant, are
  undetermined.
- **The urea 2019 block removes three candidates.** Under the two-year
  reference, the single zero-quantity row blocks urea 2019 itself and also
  the urea candidates for 2020 and 2021 (`soporte_bloqueado` in
  `results/candidatos.csv`). No variant repairs that row; with the one-year
  reference urea 2021 is admissible and does not meet the rule.
- **Selection.** The rule picks a high-share origin and conditions on a large
  realised fall; the frequency of full offsets describes that selected set,
  not a population of supply shocks.
- **Future work.** A monthly decomposition separating aggregate demand from
  reallocation across origins, over horizons *t* to *t*+2, would address the
  first two points. A panel by nutrient, adding neighbouring HS6 products
  (for example MAP and NPK), would bring total volume closer to the supply of
  nitrogen, phosphorus or potassium. Neither is part of this release.

## Validation

A separate verifier written by the same author (`src/verificar.py`: decimal
arithmetic from the original fields, no imports from the extraction or
analysis code; pandas is used only to parse the M49 page) rebuilds
support, country-year sums, HHI, previous leaders and the 168 candidates of the
seven variants: 48,094 assertions pass (many repeated per row; they are not
48,094 independent economic tests). Unit tests: `src/test_45.py`.

For the first public release, the published results were regenerated from a fresh
download of the 120 public files and compared with the original run under
tolerances written before running (see `src/check_parity.py` and
`results/PARITY.json`). All checks pass: the plain-text SHA-256 of the 120
files matches the original inventory; the regenerated row-level extraction
reproduces the original SHA-256 once the two path/compression columns are
restored; before the disclosure control, 11 of the 12 aggregate CSVs were
byte-identical to the original run, and the unit-value decomposition differed
only in the last digit of its 28-digit decimal arithmetic (maximum absolute difference 10⁻²⁸). That
digit depends on Python's set iteration order, which varies with
`PYTHONHASHSEED`; with a fixed seed the decomposition is byte-reproducible.
`results/PARITY.json` records this parity check on the outputs before the
disclosure control; the suppressed CSVs now in `results/` are checked by
`check_release.py` and `results/SHA256SUMS`.

## Reproduce

**Condition.** The rebuild requires the 120 DNA CSV files and the UN M49 page
to be byte-identical to the SHA-256 hashes recorded in
`data/download/dna_inventory_2015_2024.csv` and `DATA_SOURCES.md`; if any of
them has changed at the publisher, the run stops and nothing is rebuilt.
Neither is included here: both are downloaded at run time. A local copy is
accepted only if its SHA-256 matches (`data/download/m49/<sha256>.html` for
the M49 page). Without network access and without such a copy,
`src/download_m49.py` stops with `M49 DOWNLOAD FAILED`, because the origin
correspondence (`data/download/m49/CORRESPONDENCIA_ORIGEN.csv`, M49 names and
codes for the author's assignment) is built from that page and checked by
`src/verificar.py`.

Requires Python 3 with pandas, numpy, matplotlib and lxml (release run:
Python 3.9.6, pandas 2.3.3, numpy 2.0.2, matplotlib 3.9.4, lxml 6.0.2; pinned in
`requirements.txt` at the repository root), about 16.5 GB of
disk and network access. From the repository root, `./run_all.sh` downloads
and verifies the raw files (identity is the SHA-256 of the plain CSV, checked
against `data/download/dna_inventory_2015_2024.csv`; a revised file is
rejected, not accepted), then extracts, analyses, verifies and decomposes into
`results/_runs/`, and finally runs `src/check_release.py`, which fails unless
all 12 CSVs listed in `results/SHA256SUMS` are present in the run and equal to
the published ones within the parity tolerance. The row-level extraction (`filas_seleccionadas.csv`) is
regenerated by that run and is not distributed in this repository; the
aggregate outputs are in `results/`. `run_all.sh` rebuilds and verifies the
results; the comparison with the original run (`src/check_parity.py`) also
needs the original reference outputs, which are not part of this repository.
Both downloaders require the exact inventoried vintages: if the DNA or the UN
revises a file, the run stops rather than silently using new content.

**Regional comparison.** With the 192 Comtrade responses in place (next
section), `./run_all.sh 45-region` runs `src/region.py`, which checks each response against
`data/download/comtrade_inventory.csv` (hash of the data rows) and compares the
estimates with `results/region/`. It is separate from `./run_all.sh 45` because
Comtrade revises its data: a new download may differ from the inventoried one
(23 December 2026), and the run then stops. The figures, tables and documents
do not need these data: they are built from `results/region/`.

### Obtaining the Comtrade data

The responses are not in the repository, and neither is a program to download
them: Comtrade's pages differ on redistribution and automated downloading (see
[DATA_SOURCES.md](../../DATA_SOURCES.md), section 3). To repeat the comparison:

1. Read the current terms: [re-dissemination](https://uncomtrade.org/docs/re-dissemination-of-data/),
   [data use](https://uncomtrade.org/docs/policy-on-comtrade-data-use/) and
   [licence](https://comtrade.un.org/en/license-agreement). The database is at
   <https://comtradeplus.un.org>.
2. The data came from its public preview service, which needs no account and
   limits the rows per request (none of the responses used reaches the limit):
   `https://comtradeapi.un.org/public/v1/preview/C/M/HS`, with these parameters:

   | Parameter | Value |
   |---|---|
   | `reporterCode` | group 1: `600,76,32,68,152,170`; group 2: `484,320,222,214,591` |
   | `period` | one month, `201801` to `202512` |
   | `flowCode` | `M` |
   | `partnerCode` | `0,643,112,156` (world, Russia, Belarus, China) |
   | `cmdCode` | `310210,310221,310230,310240,310280,310290,310311,310319,310420,310430,310490,310510,310520,310530,310540,310551,310559,310560,310590` |
   | `partner2Code`, `motCode`, `customsCode` | `0`, `0`, `C00` |

3. Save each response unchanged as `<month>_g<group>.json` (`201801_g1.json`,
   `201801_g2.json`, ...), one file per month and group, 192 in all. Put them in
   `data/download/raw/comtrade/`, which Git ignores, or in any folder whose
   absolute path is in the variable `COMTRADE_DIR`.
4. Run `./run_all.sh 45-region` from the repository root.

## Research Brief and slides

- Research Brief: [`paper/note.pdf`](paper/note.pdf) (short research brief).
- Slides: [`slides/slides.pdf`](slides/slides.pdf).

Both are generated from the published `results/` only. To rebuild them, run
`bash paper/build.sh` from this folder (needs Python 3 with pandas and
matplotlib, latexmk and a TeX distribution with Beamer). The script first
checks `results/SHA256SUMS`, then writes `paper/numbers.tex` and
`paper/figures/` with `paper/make_numbers.py` and `paper/make_figures.py`,
and fails on undefined references or citations and on overfull or underfull
boxes. Results in the `.tex` sources come from `paper/numbers.tex`; rule
parameters and the values of the written protocol are typed. The figures of
ratios and of the 2023 horizon are drawn too, although the short versions no
longer include them. `./run_all.sh` runs this step at the end when latexmk is available and skips it otherwise.

## Files

- `src/` — downloaders (`download_dna.py`, `download_m49.py`), extraction
  (`extraer.py`), analysis (`analizar.py`), verifier (`verificar.py`),
  unit-value decomposition (`descomponer.py`), tests, parity check against
  the original run (`check_parity.py`), release check (`check_release.py`) and
  the 2023 follow-up against 2020–2021 from the published aggregates
  (`seguimiento_base_fija.py`; `--check` recomputes it), and the regional
  comparison (`region.py`). Code
  identifiers and output column names are in Spanish, as in the original run.
- `data/` — origin correspondence and the download inventory.
- `docs/es/` — original Spanish contract, addendum, incidents, methodology,
  data notes, results, validation and background (whitespace-only editorial
  fix, a few marked redactions of internal paths and notes, and marked
  public-version notes; the incident
  log is byte-identical; see `docs/es/README.md` and `CHANGELOG.md`).
- `results/` — aggregate outputs of analysis v3 and the decomposition, with
  their SHA-256 in `results/SHA256SUMS` (check with `shasum -a 256 -c SHA256SUMS`
  from `results/`; `src/verificar.py` also asserts it). The
  annual, monthly and tariff-line tables (`anual_origen.csv`,
  `mensual_origen.csv`, `composicion_posicion.csv`) also cover the two blocked
  product-years (urea 2019, potassium chloride 2024; the latter includes the
  rows with repeated keys). Those values are diagnostic only: join with
  `soporte.csv` (`admisible`) before any use. No cell built from a single
  declaration row shows its kilograms or FOB (see the disclosure control);
  row counts are published. `results/seguimiento/` holds the 2023 follow-up
  against the fixed 2020–2021 reference, derived from those published tables
  only, with its own `SHA256SUMS`. `results/region/` holds the regional
  estimates and country totals, also with its own `SHA256SUMS`.
