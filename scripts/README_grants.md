# Grant collectors

`scripts/fetch_grants.py` pulls grant records from NIH RePORTER, UKRI Gateway to Research,
EU CORDIS, Wellcome, the Gates Foundation and other 360Giving publishers.

```
pip install openpyxl pytest
python scripts/fetch_grants.py --month 2026-11                  # full snapshot
python scripts/fetch_grants.py --month 2026-11 --mode incremental
python scripts/fetch_grants.py --sources nih,cordis --limit 5
pytest tests/test_grants.py
```

It imports `atlas_common.py` (shared with the literature and drug collectors).
No API keys are needed.

## Status

The offline tests pass on synthetic fixtures. **No source has been queried live**: the build
sandbox's network settings block the grant hosts and the ECB, so there are no real row
counts yet. URLs, field names and column names come from documentation and public code.
A parser that does not find its fields fails that source and writes no CSV.
`workflows/grants_smoke.yml` runs every source live in GitHub Actions for two narrow
conditions; run it before the first full refresh.

## Repository placement

| Here | In the repository |
|---|---|
| `scripts/fetch_grants.py` | `scripts/` (next to `atlas_common.py`) |
| `tests/test_grants.py` | `tests/` |
| `config/grant_smoke_conditions.json` | `config/` |
| `workflows/grants_smoke.yml` | `.github/workflows/` |
| `README.md` | `scripts/README_grants.md` |

Add `openpyxl` to the requirements. `data/raw/` (resume cache) stays gitignored.

## Output

`data/snapshots/YYYY-MM/<source>.csv` and `<source>.manifest.json` (request URLs and
payloads, retrieval times, SHA-256, license, exchange-rate date, gaps). Incremental runs
write `<source>_incremental.*`. A failed source gets a manifest with `status: failed`.
Exit codes: 0 all written, 2 a source failed (including a reached request cap). Code 3
(missing key) is never returned because no source needs a key.

One row per condition and grant record. `record_type` is `award`, or
`aggregate_by_award_year` where only counts and sums may be published; count grants with
`grant_count`, not rows.

### Money

| Column | Meaning | Filled by |
|---|---|---|
| `annual_award_usd` | awarded for one US fiscal year | NIH |
| `total_commitment_usd` | whole multi-year commitment | UKRI, CORDIS, Wellcome, Gates, 360Giving |
| `outlay_usd` | actual spend reported | UKRI only, where published |

Never add the first two together. `amount_reported` and `reported_currency` keep the source
value. All conversion uses one ECB reference-rate snapshot (the last business day of the
snapshot month, `fx_snapshot_date`), not the rate on the award date, so a change between
months can be exchange-rate movement alone. No inflation adjustment.

### Counting rules

- A grant matching several conditions appears once under each (`n_conditions_matched`).
  Do not sum across conditions.
- NIH rows are award-years; count projects by distinct `grant_id`. Subproject rows carry no
  money because the parent award already includes it.
- Matching is the condition name and synonyms in title plus abstract or description
  (Gates: the one-line purpose). Upper-case synonyms of four letters or fewer are ignored,
  and a plural-only mention does not match. A match means the term appears, not that the
  grant is mainly about the condition.
- `recipient_country` is as the source publishes it: ISO-2 for CORDIS, English names for
  NIH and Gates, blank for UKRI. Normalise against `config/countries.json` when joining.
- For 360Giving, `funder_country` is set to GB and `funder_type` is guessed from the
  publisher name.

## Licenses

**None of these terms pages could be read from the build sandbox.** Confirm each before the
first public release.

| Source | Expected license | Written by default |
|---|---|---|
| NIH RePORTER | US government work, public domain; abstracts not stored | rows |
| UKRI Gateway to Research | Open Government Licence v3.0, with attribution | rows |
| CORDIS | CC BY 4.0, with attribution | rows |
| Wellcome | whatever the 360Giving registry declares | rows only if CC0, CC BY or OGL, else sums |
| Other 360Giving | per dataset, from the registry | only CC0, CC BY and OGL datasets are read |
| Gates Foundation | terms bar redistribution | off by default; runs only with `--sources gates` and a `gates_url` you may use; do not publish |
| ECB rates | reuse with source acknowledged | rate used, file not committed |

## Known gaps

- No open, machine-readable source for company (`private`) grants is collected, so that
  funder type is empty. Dimensions and Lens are commercial options; neither is used and no
  account was created.
- No Japanese, Chinese, Indian, Canadian or Australian funder yet.
- CORDIS covers Horizon 2020 and Horizon Europe only.
- UKRI and CORDIS publish no monthly change feed; incremental mode filters on start or
  signature date and misses late-published awards. Use full snapshots for trends.
- UKRI is read from the Gateway to Research bulk file (about 900 MB, rebuilt about monthly),
  which the publisher offers in place of many rate-limited API requests.
- `--sources` accepts any subset. To narrow 360Giving, list publisher names under
  `360giving_publishers` in a `--source-config` JSON file.
