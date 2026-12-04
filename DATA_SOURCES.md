# Data sources

This repository is independent research using public data. It is not an official publication or statistic of the DNA/DNIT, of the Central Bank of Paraguay or of the Paraguayan State, and it is not sponsored or endorsed by them or by any other institution.

Sections 1 and 2 cover project 45; sections 3 and 4 cover project 03.
**What is redistributed, and on what terms.** For project 45, no source files
or individual records are redistributed: neither the customs files nor their
row-level extraction, nor the UN M49 page or its country names and codes. The downloaders fetch the
source files from the publishers at run time and verify their SHA-256 (a local
copy with the same hash is accepted). The repository distributes only
(a) aggregate, disclosure-controlled tables by product, year and origin
(`projects/45-fertilizer-import-substitution/results/`, including the
follow-up in `results/seguimiento/`, computed from those tables only), which
are statistics computed by the author from the DNA files (section 1);
(b) the author's assignment of customs origin labels to ISO alpha-2 codes
(`data/ASIGNACION_ORIGEN.csv`; the M49 names and codes are added at run time,
section 2); and (c) an inventory of file URLs, sizes and SHA-256 hashes. For
project 03, the central-bank series in section 3 are redistributed under the
licence quoted there; the FRED series are not. The DNA monthly item-level
files are covered by the open-data licence of the Paraguayan State set in
Decree 4064 (Annex II), as identified in the official catalogue entry; it
permits transformation and distribution with attribution (section 1). Please
check the current terms with each publisher before reusing the data.

## 1. Item-level customs import declarations: DNA Paraguay

- **Publisher:** Dirección Nacional de Aduanas (DNA), Paraguay, open-data
  portal (now part of the national tax and customs directorate, DNIT).
- **Files:** 120 monthly item-level CSV files, January 2015 to December 2024,
  `https://datosabiertos.aduana.gov.py/all_data/<YEAR>/<MONTH>/<YEAR>_<MONTH>_Nivel_Item.csv`.
  Public URLs, no credentials. Vintage retrieved on 2026-09-23.
- **Identity:** size and SHA-256 of each plain CSV in
  `projects/45-fertilizer-import-substitution/data/download/dna_inventory_2015_2024.csv`.
  `code/download_dna.py` rejects any file whose bytes differ (a revision by the
  publisher), because the results refer to the inventoried vintage.
- **Content:** the files do not name importers or carry tax identifiers; they
  include a ciphered declaration number and free-text goods descriptions. The
  row-level extraction is not distributed here; only aggregates by product,
  origin, year (and month, tariff line) are. No aggregate cell built from a
  single declaration row shows its kilograms or FOB value (see the disclosure
  control); row counts are published. The verifier re-reads a few exact source coordinates, and one
  of them is the first row of a repeated declaration/item key, selected by
  rule rather than by a hard-coded declaration number.
- **Used:** HS6 310210, 310420 and 310530; customs regime IC04 (IC09 as a
  sensitivity); kilograms and FOB USD; country of origin.
- **Publisher last-update date:** unknown (not recorded at retrieval).
- **What is distributed:** results derived by the author, not source
  records. The tables in `results/` are statistics (sums of kilograms and FOB
  value, row counts, shares, concentration indices, ratios) computed by the
  author's code from the files the DNA publishes on its portal, and passed
  through the disclosure control below. They do not reproduce any source
  record (no declaration number, item or goods description). Source field
  values appear only as aggregation categories: the tariff position (and the
  HS6 code derived from it), the customs operation and destination types
  (`results/contabilidad_seleccion.csv`), and the customs origin and
  provenance labels, which are reproduced verbatim, as category names only,
  with row counts, in `results/etiquetas_origen.csv`. The ISO correspondence
  `data/ASIGNACION_ORIGEN.csv` contains origin labels only, each with the
  author's ISO alpha-2 assignment. No individual records are included. These
  labels are covered by the same licence and attribution as the aggregates.
  The original files are downloaded at run time (`code/download_dna.py`) and
  are not in the repository.
- **Terms.** The monthly item-level files are covered by the open-data
  licence of the Paraguayan State set in Decree 4064 (Annex II), as
  identified in the official catalogue entry for the DNA open-data portal
  (<https://www.datos.gov.py/dataset/portal-de-datos-abiertos-dna-py>;
  decree: <https://digestolegislativo.gov.py/ups/leyes/8936.pdf#page=16>).
  It authorizes their transformation and distribution with attribution. The
  repository distributes derived aggregates and category labels only, never
  individual records. Attribution: *Source: Dirección Nacional de Aduanas
  (Paraguay), datos abiertos, Nivel Ítem, 2015–2024, retrieved 2026-09-23;
  aggregates computed by the author.*
  The publisher's last-update date of the files was not recorded at
  retrieval, so it cannot be cited; the retrieval date is given instead.

### Disclosure control of the released aggregates

The released tables in `results/` pass through `code/suprimir.py`
(`run_all.sh` runs it after the decomposition and before
`check_release.py`).

- **Threshold.** No kilograms or FOB value of a cell built from a single
  declaration row (`filas` = 1) is published, in the annual, monthly or
  tariff-position tables by origin, or in any derived figure.
- **Complementary suppression.** No such value can be recovered by
  difference: between IC04 and IC04+IC09 (the IC09-only part), between a
  year and its months or positions, or between a product total
  (`concentracion.csv`) and its origins. Withheld origin cells are pooled,
  per product-year and per month or position, in an `OTHER_SUPPRESSED` row,
  with the same pooled origins in both populations; further cells are pooled
  until every withheld value lies outside the span of the published
  equations (checked by Gaussian elimination modulo a prime, for each
  product-year: exact modulo that prime; an independent check in rational
  arithmetic gave the same result for these CSVs). Where pooling is not enough, the kg and FOB of an
  `OTHER_SUPPRESSED` row, a product total or a derived figure (leader
  kilograms, ratio, median) are left empty; the note prints them as n.p.
  Row counts (`filas`) stay published. The exact check covers these linear
  identities only, and assumes an attacker who knows which cells are
  non-zero.
- **Non-linear summaries, by conservative blanking.** The HHI (kg and FOB)
  and the maximum share in `concentracion.csv`, and `hhi_actual` /
  `hhi_previo` in the candidate tables, are left empty in every product-year
  with an origin pooled in the annual table or a withheld total; the four terms and the residual of
  `descomposicion_valor_unitario.csv` are left empty wherever one of its
  origin × position groups is pooled (in this release: all rows).
- **Tested attacks.** `code/ataque_divulgacion.py` (run by `suprimir.py` and
  by `test_45.DisclosureAttack`) repeats the three attacks found in the
  audit: decomposition terms combined with the position, annual and
  `OTHER_SUPPRESSED` cells; maximum share with the leader's cell when the
  total is withheld; and the HHI with the sum and sum of squares of one or
  two pooled origins (one pooled origin gives a recovery by origin, two an
  unlabeled pair; both count). Any recovery to the output precision
  (0.01 kg or USD) stops the run.
  This is not an exhaustive proof that no non-linear combination of the
  released figures reveals a protected value.
- **Rows are not declarants.** The DNA publishes no declarant identifier, so
  a cell with two or more rows may still come from one importer:
  concentration by declarant is undetermined, and the threshold is about
  declaration rows only.
- **Analysis on all data.** Extraction, analysis, verification and the
  decomposition use all published rows; only the released tables are
  suppressed. The unsuppressed run stays in `results/_runs/` (not
  distributed).

## 2. Country codes: UN M49

- **Publisher:** United Nations Statistics Division, *Standard country or area
  codes for statistical use (M49)*, <https://unstats.un.org/unsd/methodology/m49/overview/>.
- **Retrieved:** 2026-10-12. Publisher last-update date: unknown (not recorded
  at retrieval).
- **Identity:** the HTML page retrieved on 2026-10-12, SHA-256
  `b9048114f6e7f2abda83bf03d4263c9d7cd1bd7230e3d0461025ee7839a7a1fb`;
  `code/download_m49.py` downloads it at run time and checks that hash (it
  matched on 2026-11-28); a local copy saved as
  `data/download/m49/<sha256>.html` is used only if its hash matches. Without
  network access and without such a copy, the script stops with
  `M49 DOWNLOAD FAILED` and project 45 cannot be rebuilt.
- **Not redistributed:** neither the page nor its country names and codes.
  The repository keeps only the author's assignment of the 66 customs origin
  labels to ISO alpha-2 codes (`data/ASIGNACION_ORIGEN.csv`, with the page URL
  and hash as evidence). At run time, `code/download_m49.py` adds the M49
  names and codes from the verified page and writes
  `data/download/m49/CORRESPONDENCIA_ORIGEN.csv` (not versioned), which
  `code/verificar.py` checks against the page.
- **Terms: not verified.** The UN terms were not checked; the repository
  holds no copy of the page and none of its names or M49 codes, only the
  ISO alpha-2 codes the author assigned to each label. Cite as:
  *United Nations Statistics Division, M49 standard, accessed 2026-10-12.*

## 3. Exchange-rate and soybean series: Central Bank of Paraguay (project 03)

- **Publisher:** Banco Central del Paraguay (BCP).
- **Files distributed** in `projects/03-fx-forecast-evaluation/data/derived/`
  (identity: SHA-256 and row count in the project's `MANIFEST.csv`; values as
  published, compiled by the author into one file per series):
  - `tcn_referencial_venta_daily.csv`: daily reference exchange rate, PYG per
    USD, sell, 2012-08-06 to 2026-08-25, from the annual reference-rate files
    (<https://www.bcp.gov.py/webapps/web/cotizacion/referencial-fluctuante/anual>).
  - `usd_prom_venta_monthly.csv`: published monthly average exchange rate,
    PYG per USD, sell, 2012-09 to 2026-07, from the exchange-rate quotations
    workbook, sheet *USD Prom*
    (<https://www.bcp.gov.py/web/institucional/cotizacion-minorista-del-tipo-de-cambio-nominal>).
    It is a separately published series, not computed from the daily file
    above; the documentation does not state that both use the same
    observations, so its difference from the mean of the daily records
    (`results/official_vs_reconstructed.csv`) is treated as a difference
    between series, never corrected.
  - `soja_chicago_monthly.csv`: soybean price (Chicago), USD per tonne,
    2012-06 to 2026-08, from table 49 of the statistical annex of the
    economic report (<https://www.bcp.gov.py/web/institucional/anexo-estadistico->).
- **Retrieval date:** not recorded; the series end on the dates above.
  Publisher last-update date: unknown.
- **Terms.** The BCP publishes its data under the «Licencia de Uso de la
  Información y los Datos Abiertos Públicos propiedad del Estado Paraguayo»
  (<https://www.bcp.gov.py/es/web/institucional/w/licencia-de-uso-de-la-informaci%C3%B3n-p%C3%BAblica>).
  It authorizes use, transformation and redistribution of state-owned public
  data on condition of citing the public source, stating that the content is
  governed by the licence, citing the date of the last update where known,
  and not suggesting an official use or sponsorship by the Paraguayan State.
  The three files above, and the results derived from them in
  `projects/03-fx-forecast-evaluation/results/`, are governed by that licence.
  Cite as: *Banco Central del Paraguay, reference exchange rate (daily, sell),
  monthly average exchange rate USD (sell) and statistical annex table 49,
  compiled by the author.*

## 4. External control series: FRED (project 03)

- **Series:** Nominal Broad U.S. Dollar Index (`TWEXBGSMTH`, monthly) and the
  CBOE Volatility Index (`VIXCLS`, daily close, monthly average computed by
  FRED), from FRED, Federal Reserve Bank of St. Louis
  (<https://fred.stlouisfed.org/>).
- **Not redistributed.** The full rebuild (`run_all.sh 03`) runs
  `code/download_fred.py` by default, which fetches them into
  `data/cache/` (gitignored) and keeps a file only if its SHA-256 matches the
  vintage used for the published results (`MANIFEST.csv`). FRED series are
  revised and extended, so a later download normally differs; the script then
  stores nothing, and the rebuild skips the two models that use these
  controls (it never substitutes a different vintage). The panel builder
  (`code/build_targets.py`) applies the same rule: it uses the cache only if
  both files match the SHA-256 in `MANIFEST.csv`, and otherwise disables the
  models with controls and says so. The verification-only mode
  (`run_all.sh 03 --check`) does not need them.
- **Scope of a replication without the exact vintage.** No dated archive of
  the vintage used is recorded, so its recovery is not guaranteed. Without it,
  3,546 of the 4,500 published predictions are rebuilt (2,178 of the 2,790 in
  the groups other than the publication-delay sensitivity); the other 954 come
  from the models with controls. `run_all.sh 03 --check` re-derives targets,
  recomputes every loss from the saved predictions and re-estimates the
  availability models without controls, but it does not re-estimate the
  regressions with controls.
- **Terms: not verified** for redistribution; the series are used, not
  redistributed. The VIX is a trademark of Cboe Exchange, Inc.
