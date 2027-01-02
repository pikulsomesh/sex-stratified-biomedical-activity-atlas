# Literature and drug approval collectors

Python 3.10+, standard library only (`pytest` for the tests).

```
python scripts/fetch_openalex.py --month 2026-11                     # full refresh
python scripts/fetch_openalex.py --month 2026-11 --mode incremental
python scripts/fetch_fda.py      --month 2026-11
python scripts/fetch_ema.py      --month 2026-11
pytest tests
```

Common flags: `--month YYYY-MM` (snapshot label, default previous month), `--conditions`
(default `config/conditions_top100.json`), `--out` (default `data/snapshots/<month>`),
`--offset` / `--limit` (pages of a larger condition list).

Exit codes: 0 done; 2 partial (outputs written, `complete: false` or see the manifest);
3 skipped because a required key is absent (OpenAlex only; `--allow-unkeyed` for small tests);
1 error.

## Status

The monthly GitHub Actions workflow ([`monthly_refresh.yml`](../.github/workflows/monthly_refresh.yml))
runs these collectors against the live sources on the 2nd of each month, and can be started by
hand. The first published snapshot, 2026-11, came from that workflow. Row counts are in each
snapshot's `source_rows.csv` and manifests. The offline tests use synthetic fixtures;
`collector_smoke.yml` runs small live checks.

## When a monthly run publishes

- OpenAlex, FDA, EMA and NIH are required. If one is missing, empty, or its row count fell
  more than 30% or more than doubled, nothing is published.
- Any other source in that state is left out with a warning, and the rest is published.
- A rerun of a published month may not drop or shrink any source.
- To let a change through after looking at it, start `monthly-refresh` by hand and list the
  sources in `accept`.

## When the OpenAlex allowance runs out

A run that stops on the daily allowance publishes nothing and shows as failed.
[`resume_refresh.yml`](../.github/workflows/resume_refresh.yml) starts it again after the
allowance resets at 00:00 UTC, reusing the responses already fetched, and repeats daily until the
month is complete. It acts only on the latest run and only for the latest month.

## Secrets

`OPENALEX_API_KEY` (and optionally `OPENFDA_API_KEY`) come from the environment or a
gitignored `.env`. Keys are sent in headers, stripped from stored URLs and never printed.
In GitHub, add them as Actions repository secrets.

## Outputs

`data/snapshots/YYYY-MM/<source>.csv` plus `<source>.manifest.json` (request URLs without
keys, retrieval times, response SHA-256, license note, queries, coverage, input file hash).
Every row has `condition_id`, `snapshot_id` and `source_url` (`fda_unmapped.csv` has no
`condition_id` by definition). `data/raw/` is a local resume cache; do not commit it.

| File | One row per |
|---|---|
| `openalex.csv` | condition, query variant, metric (`total`, `year`, `open_access`, `country`, `topic`), key |
| `openalex_incremental.csv` | condition, query variant, publication month (`month_total`), plus open-access split |
| `fda.csv` | condition and Drugs@FDA application number |
| `fda_unmapped.csv` | NDA/BLA approval with no condition match (written only after a complete run) |
| `ema.csv` | condition and EU centrally authorised human medicine |
| `fda_incremental.csv`, `ema_incremental.csv` | approval events dated in the window |

`mapping_status = needs_review` marks matches found only in "not indicated" or
"limitations of use" sentences. Exclude them from headline counts.

`indication_sex_terms` records sex words in the matching indication sentences
(`female_only`, `male_only`, `both`, `none`). It is a text signal, not the taxonomy's
`sex_bucket`.

## Sex-term sensitivity (OpenAlex)

Each condition is queried alone and with female terms, male terms, both, and sex-analysis
phrases ("sex differences", "sex-stratified", ...). The difference between these counts
measures wording in titles and abstracts, not whether a study analysed sex.

## Endpoints, limits, licenses (checked 2026-12-30 against official pages)

### OpenAlex
- `https://api.openalex.org/works` with `search.title_and_abstract`, `filter`, `group_by`.
- Free key: $1 of usage per day; no key: $0.10. A search (including grouped) costs $0.001.
  [costs](https://help.openalex.org/access/example-costs/)
- 30 requests/s with a key; searches with more than 5 boolean operators 2/s (1/s without).
  Search strings over 1,500 characters are rejected; grouped pages hold 200 groups; pages
  after the first need a key. [authentication](https://help.openalex.org/api/authentication/),
  [grouping](https://help.openalex.org/api/grouping/),
  [paging](https://help.openalex.org/api/paging/)
- `from_created_date` needs a paid plan, so monthly mode filters on publication date.
- Cost: full run 8 to 9 requests per condition (about $0.90 per 100); monthly run 5 per
  condition per month (about $0.50 per 100). Both on one day exceed the free $1, so schedule
  the full run alone (its yearly series already includes recent months) or on two days.
  1,000 conditions need about nine days, or a paid plan. A run that reaches the budget saves
  what it has; rerun with the same `--month` to resume (needs `data/raw/` kept, for
  example with `actions/cache`).
- License: CC0 1.0; attribution welcome but not required
  ([How is OpenAlex open](https://help.openalex.org/hc/en-us/articles/28926392245399-How-is-OpenAlex-open)).

### openFDA
- `https://api.fda.gov/download.json` (bulk Drugs@FDA file list), `/drug/label.json`
  (indication search), `/drug/drugsfda.json` (row source links).
- Without a key: 240/min and 1,000/day per IP; with a key: 240/min and 120,000/day.
  [authentication](https://open.fda.gov/apis/authentication)
- `limit` up to 1,000; `skip` paging reaches 26,000 results; the `Link` header
  (`search_after`) goes further. [paging](https://open.fda.gov/apis/paging)
- License: CC0 1.0 unless noted; do not imply FDA endorsement.
  [license](https://open.fda.gov/license)
- Limits of the data: Drugs@FDA omits most CBER products (vaccines, blood products, cell
  and gene therapies) and OTC monograph drugs
  ([FAQ](https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=faq.page)).
  Approval dates belong to the application, not to each indication.

### EMA
- `https://www.ema.europa.eu/en/documents/report/medicines-output-medicines_json-report_en.json`,
  updated twice daily (06:00 and 18:00 Amsterdam). No documented rate limit; one request per run.
  [download page](https://www.ema.europa.eu/en/about-us/about-website/download-website-data-json-data-format)
- Reuse, commercial or not, is allowed if EMA is acknowledged in every copy; the logo and
  third-party content are excluded. [legal notice](https://www.ema.europa.eu/en/about-us/legal-notice)
- Centrally authorised products only; national authorisations are not included.

## Other jurisdictions (documented only, not collected)

| Jurisdiction | Feasible feed | Terms | source_reliability |
|---|---|---|---|
| Canada | Health Canada Notice of Compliance and Drug Product Database [APIs](https://open.canada.ca/data/en/dataset/a661b339-305f-4a41-96a3-2f5b12bcbf55), JSON, nightly | Open Government Licence - Canada | `high`: official API. Indication text not confirmed; mapping may need ATC codes |
| UK | MHRA [lists of granted authorisations](https://www.gov.uk/government/collections/marketing-authorisations-lists-of-granted-licences), monthly documents (some PDF) | OGL v3.0 unless stated | `medium`: official, document parsing, indications not confirmed |
| Japan | PMDA [English review reports list](https://www.pmda.go.jp/english/review-services/reviews/approved-information/drugs/0001.html), HTML index and PDFs | Review reports are copyright of the holder or MHLW: publish facts and links only | `medium-low`: English subset of new active ingredients; Japanese originals prevail |
| India | CDSCO [Approved New Drugs](https://cdsco.gov.in/opencms/opencms/en/Approval_new/Approved-New-Drugs/) PDF lists | Not verified (page could not be read) | `low`: unverified PDFs |

## Search strategy

The terms, sex-word rules and checks, with their sources, are in
[`paper/search_strategy.md`](../paper/search_strategy.md). Two additions run apart from the
monthly refresh (`search_checks.yml`):

- `fetch_openalex.py --mode sensitivity` writes `openalex_sensitivity.csv` (`name_only`,
  `condition_only`, `any_sex_word`, `sexes_together`; 4 requests per condition, about $0.40
  per 100, so run it on a different day from the full pull).
- `fetch_pubmed.py` writes `pubmed.csv`, `pubmed_checks.csv` and `mesh_terms.csv` (no key
  needed; `NCBI_API_KEY` raises the rate from 3 to 10 requests a second).

`sample_for_review.py --month YYYY-MM` draws matched approvals and grants for hand checking.
The full OpenAlex pull is now about 8 requests per condition; `sex_analysis_terms` includes
the phrases "sex factors", "sex characteristics", "sex distribution" and "sex ratio".
