# Changelog

## v1.2.0 (2026-12-23)

- Regional comparison added to project 45. `src/region.py` takes the question to ten Latin American countries with monthly UN Comtrade data (`results/region/`, `./run_all.sh 45-region`). Purchases fell in nine of the ten countries (the small fall in the Dominican Republic depends on how kilograms are imputed); the comparison does not inform on whether suppliers were replaced. The Brief has a new section, figure and appendix, and the slides a main and an appendix slide.
- The Comtrade data are not distributed and there is no program that downloads them; the project README gives the address, the query and the steps, and `DATA_SOURCES.md` the terms as read.
- Research Brief and slides replaced by shorter versions (Brief: 8 pages, of which 2 are appendix; slides: 14 pages with the title, a divider and 5 of appendix). The tables of unit values, coverage, volumes by origin, ratios by variant and further figures, the figures of ratios and of the 2023 horizon, and the slides on unit values and concentration are no longer in them; the data behind them remain in `results/`. No result for Paraguay changed. The longer versions remain in the Git history.
- The question now says what is measured: how far other origins offset the loss of the dominant origin, not the drop in total volume.
- Wording corrected in one slide, the root README and the Spanish research record, which now says that some figures were withdrawn or replaced by bounds. No number changed.
- Layout: `code/` renamed to `src/`, and the root README with standard section headings. Earlier entries below keep the old paths. The tables for Paraguay in `results/` are byte-identical (`SHA256SUMS` unchanged).

## v1.1.0 (2026-12-21)

- Project 03 (historical evaluation of PYG/USD forecasting methods) is removed from the repository tree, with its README entry, its reproduction commands in `run_all.sh` and the sections of `DATA_SOURCES.md` that covered it. The repository now contains project 45 only. Project 45 and its results are unchanged. Earlier versions in the history still contain project 03.

## v1.0.3 (2026-12-04)

- Notes only, projects 03 and 45: references start on a new page and the
  appendix starts on the page after them; no text, number, table, figure or
  claim changed.

## v1.0.2 (2026-12-04)

- Slides only, projects 03 and 45: closing slide, appendix sections
  labelled A1, A2… with go-to and return buttons; no number, table, figure
  or claim changed.

## v1.0.1 (2026-12-04)

- Presentation only, projects 03 and 45: research brief abstracts rewritten
  to open with the question, the text written as connected prose instead of
  paragraphs with run-in headings or labelled lists, and lighter slides, with
  equations, definitions and method details moved to a slide appendix. No
  figure, table, number, result or caveat changes; `numbers.tex`, figures
  and `results/` are unchanged.

## v1.0.0 (2026-12-01)

- Project 03 (historical evaluation of PYG/USD forecasting methods), added
  before the first public release: a retrospective, paired evaluation of
  simple econometric methods for three distinct monthly targets (mean of the
  daily reference rate, last daily record, published monthly average) and a
  conservative-availability exercise at 1, 4, 5 and 12 months. Specifications
  fixed in `docs/SPEC.md`; the code was rebuilt from the written specification
  because the original evaluation code was not available, and
  `results/PARITY.json` compares it with the original figures under
  tolerances written before running (39 of 51 exact, 12 approximate within
  0.5 % of RMSE with identical model ranking, none failed). Independent
  verifier (`code/verificar.py`), release check, unit tests and
  `run_all.sh --check`. Central-bank input series are distributed under the
  central bank's open-data licence; the two FRED control series are not
  redistributed (`code/download_fred.py` verifies their SHA-256). Preliminary
  Research Brief and slides. Out of scope: forward curve, equilibrium-rate
  models and any current forecast of the Guarani.
- Root `run_all.sh` takes the project (`45`, `03`, `03 --check`; both by
  default); root README and `DATA_SOURCES.md` cover both projects.

- Disclosure control, non-linear channels (project 45): HHI and maximum share
  withheld in every product-year with a pooled origin or withheld total (also
  `hhi_actual`/`hhi_previo` in the candidate tables); the four terms and the
  residual of the unit-value decomposition withheld in all rows (pooled
  groups); `code/ataque_divulgacion.py` repeats the audit's three attacks and
  stops `suprimir.py` if any recovers a protected cell (test
  `DisclosureAttack`). The research brief quotes HHI bounds from published cells and
  the 2022 gains by origin as ranges where an origin is pooled.
- Disclosure control of the released tables of project 45
  (`code/suprimir.py`, run by `run_all.sh` before `check_release.py`): no
  kilograms or FOB of a single declaration row are published, directly or by
  difference (IC04 vs IC04+IC09, year vs months or positions, product total
  vs origins); withheld origins pooled in `OTHER_SUPPRESSED`, a few derived
  figures left empty (IC04+IC09 urea 2022 candidate fields and median
  ratio, the IC04+IC09 urea 2020 total, the DAP 2023 candidate's leader fall,
  loss, gain and ratio, Russia's DAP 2023 kilograms as `kg_lider_t1` of the
  DAP 2022 episode, and the DAP 2018 entry/exit terms of the unit-value
  decomposition); details in `SUPRESION.json` of each run. Rows are declaration rows, not declarants. Analysis and
  verification still use all rows. New tests (`test_45.Disclosure`).

First public release. Preliminary research in progress.

- Project 45 (substitution across origins in imported fertilizer inputs):
  original extraction, analysis, verifier and decomposition code (analysis v3)
  ported to repository-relative paths. The port changes paths only, plus one
  check: the SHA-256 of the gzip-compressed raw files is no longer asserted,
  because gzip headers carry a timestamp and are not reproducible; each raw
  file is still identified by the SHA-256 of its plain CSV. For portability,
  the extractor reads the macOS file-flag check through `getattr` (systems
  without `st_flags` skip it).
- New downloaders (`download_dna.py`, `download_m49.py`) that verify every
  file against the inventoried vintage, and a parity check against the
  original run (`check_parity.py`, tolerances written before running). The
  parity check compares the CSV file sets and month coverage, applies the
  numeric tolerance to differing cells, and fails on a non-finite value
  (even when both sides carry the same token), a data row with a different
  field count, or a changed integer representation. The last two rules were
  tightened after review on 2026-11-29; the recorded `results/PARITY.json`
  predates them, and the published CSVs contain no such cells.
- `code/check_release.py`, run by `run_all.sh` after the decomposition: it
  fails unless `results/SHA256SUMS` lists exactly the 12 published CSVs, each
  published file matches its hash, and every one of the 12 is present in the
  new run and equal within the parity tolerance. `code/verificar.py` also
  asserts that the manifest lists exactly those 12 files. Negative tests for
  both checks are in `code/test_45.py`.
- Aggregate results of analysis v3 and of the unit-value decomposition,
  regenerated from a fresh download. The row-level extraction and the
  collision table, which carry full source rows, are not distributed.
- Spanish research record in `docs/es/`. The incident log is byte-identical
  to the research record. In the other documents, spaces lost before numerals
  in the original export (e.g. "En2022") were restored (whitespace-only,
  checked mechanically), and internal storage paths, internal project
  identifiers, catalogue notes and references to unpublished presentation
  material were redacted with in-place markers; no number, rule or date
  changed. The original SHA-256 of the contract and addendum (hashed by the
  analysis code) are listed in `docs/es/README.md`, which also maps the
  record's paths to this repository's.
- `data/CORRESPONDENCIA_ORIGEN.csv`: internal storage paths replaced by the
  public M49 page URL and the public DNA file URL; the example source-row
  column (`fila_csv_ejemplo`) was dropped. Mappings, codes, methods and
  review states are unchanged, and the analysis outputs are byte-identical.
- The M49 country names and codes are no longer versioned (2026-12-04): the
  author's label assignment is `data/ASIGNACION_ORIGEN.csv` (label → ISO
  alpha-2, method, evidence hash, review state), and `code/download_m49.py`
  builds `data/download/m49/CORRESPONDENCIA_ORIGEN.csv` at run time from the
  UN page verified by SHA-256 (identical to the former versioned file);
  `code/verificar.py` checks it against the page. The analysis outputs are
  byte-identical.
- Licence and attribution of the customs data (2026-12-04): `DATA_SOURCES.md`
  and the root README state the open-data licence of the Paraguayan State
  (Decree 4064, Annex II) for the DNA files, that origin and provenance values
  are reproduced only as categories with row counts, that
  `data/ASIGNACION_ORIGEN.csv` holds origin labels only, and that the
  publisher's last-update date was not recorded. Text only; no figures
  changed.
- `code/check_parity.py` takes the reference run's raw-file prefix as an
  argument and reads the reference extraction folder from its manifest;
  `code/verificar.py` selects the repeated-key row by rule instead of a
  hard-coded declaration number (same row) and asserts `results/SHA256SUMS`.
- `results/SHA256SUMS` (SHA-256 of the published CSVs) and `requirements.txt`
  (release-run versions).
- Project README and root README: the result-changing sensitivities
  (reference period, IC04+IC09, DAP follow-up, 2023 horizon) are reported
  next to the headline, with explicit limitations (demand versus
  reallocation, shipment timing, thin DAP support, the urea 2019 block);
  overstated wording was replaced. `docs/es/VALIDACION.md` and
  `docs/es/ADENDA_ORIGEN.md` carry marked notes for two unmarked omissions
  and for the dropped example-row column; two sentences of
  `docs/es/RESULTADOS.md` were reworded with a marker quoting the original.
- Two further projects of the theme are described without code.
