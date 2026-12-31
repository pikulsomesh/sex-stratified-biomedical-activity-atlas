# Sex-Stratified Biomedical Activity Atlas

A descriptive, reproducible data observatory of what public records show about
biomedical activity, refreshed monthly.

**Dashboard:** <https://pikulsomesh.github.io/sex-stratified-biomedical-activity-atlas/>

**Paper:** [`paper/manuscript.md`](paper/manuscript.md). Data terms and credits: [`DATA_SOURCES.md`](DATA_SOURCES.md).

## Scope

The atlas organizes public records along six dimensions:

1. **Sex group of the condition:** female anatomy, female-predominant, shared,
   male-predominant and male anatomy, assigned by one published rule
   ([`config/sex_mapping.csv`](config/sex_mapping.csv)). Whether a record itself
   mentions sex is reported separately, as a secondary measure.
2. **Condition:** 100 core conditions to start, expandable to 1,000. Cancers are
   reported by type (for example breast, prostate, colorectal and lung), never
   as one pooled "cancer" row in the primary tables.
3. **Research papers:** counts and metadata from OpenAlex, an open index of
   scholarly works.
4. **Drug approvals:** United States Food and Drug Administration (FDA) first,
   then the European Medicines Agency (EMA).
5. **Country:** jurisdiction of approval, author institution country and funder
   country, kept as separate fields.
6. **Grants:** government, private and philanthropic funders.

Conditions that are anatomically restricted to one sex are recorded separately
from conditions whose prevalence differs by sex, so the two are not read as the
same thing.

## Author, citation and reuse

Somesh Mohapatra, Independent Researcher. To cite the atlas, use
[`CITATION.cff`](CITATION.cff); `.zenodo.json` holds the matching record for a
Zenodo deposit. Code is under the MIT License and this project's tables and
text under CC BY 4.0. Data from other organizations keeps its own terms: see
[`LICENSE-DATA`](LICENSE-DATA) and [`DATA_SOURCES.md`](DATA_SOURCES.md). World
Health Organization (WHO) burden estimates show on the website under WHO's terms
and are not in this repository. Gates Foundation grants are linked, not included.

## Scope of the figures

This project is a descriptive data resource. It reports counts, coverage rates,
missing data and method notes. It does not estimate causes, and it is not
medical, legal or policy advice.

## Data caveats

- Counts reflect what a source has indexed, not all activity that took place.
- Coverage of non-English and non-Western records is uneven across sources.
- Many papers, approvals and grants carry no explicit sex or population field.
  Those are reported as missing, not assigned by guesswork.
- Recent months are incomplete because of reporting and indexing lags.
- Funders disclose awards at different levels of detail; private and
  philanthropic funding is likely to be less complete than government funding.
- Linking a record to a condition relies on codes and text matching, which can
  miss records or assign them to more than one condition.

## Repository layout

| Path | Contents |
|---|---|
| `config/` | Condition, country and sex-category definitions |
| `schemas/` | JSON schemas used by the automated checks |
| `scripts/` | Collectors, joining, metrics, paper rendering and checks |
| `data/snapshots/YYYY-MM/` | Monthly aggregates and query manifests with checksums |
| `paper/` | Paper and references |
| `docs/` | Static dashboard published with GitHub Pages, with light and dark modes |
| `tests/` | Tests for the scripts |

## Running locally

```bash
pip install -r requirements.txt
python scripts/ci_checks.py   # secret scan, tone check, schema and traceability checks (needs a git clone)
pytest -q

python scripts/fetch_openalex.py --month 2026-11 --out data/raw/2026-11/rows
python scripts/fetch_fda.py --month 2026-11 --out data/raw/2026-11/rows
python scripts/fetch_ema.py --month 2026-11 --out data/raw/2026-11/rows
python scripts/fetch_grants.py --month 2026-11 --out data/raw/2026-11/rows
python scripts/fetch_india.py --month 2026-11 --out data/raw/2026-11/rows
python scripts/fetch_national.py --month 2026-11 --source cihr --out data/raw/2026-11/rows
python scripts/fetch_national.py --month 2026-11 --source rcn --out data/raw/2026-11/rows
python scripts/fetch_fwf.py --month 2026-11 --out data/raw/2026-11/rows   # needs a free FWF key
python scripts/normalize_and_join.py --month 2026-11
python scripts/build_metrics.py --month 2026-11
python scripts/build_country_table.py --month 2026-11
python scripts/render_paper.py --month 2026-11
```

Collector details are in [`scripts/README.md`](scripts/README.md) and
[`scripts/README_grants.md`](scripts/README_grants.md).

## API keys

The OpenAlex collector reads `OPENALEX_API_KEY` from the environment or from a
local `.env` file that git ignores. The monthly workflow reads it from a
repository Actions secret with that name. Never commit a key.

## Monthly refresh

On the 2nd of each month at 06:00 Coordinated Universal Time (UTC), a workflow
collects the sources, builds the tables, validates them, opens a pull request
and merges it only if the required check passes. It stops before the pull
request if a source's record count falls by more than 30% or more than doubles.
OpenAlex counts are pulled again in full each month, which fits the free daily
allowance and picks up late indexing. A source that could not be collected is
listed as such, and its values are left empty rather than zero.

Committed data are aggregate tables and query manifests with checksums.
Record-level files are kept as workflow artifacts for 90 days.

## Licences

- Code: MIT (`LICENSE`).
- Documentation and derived aggregates: CC BY 4.0, Creative Commons Attribution
  4.0 International (`LICENSE-DATA`).
- Upstream records keep their own terms (`DATA_SOURCES.md`,
  `THIRD_PARTY_NOTICES.md`).
