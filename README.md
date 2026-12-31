# Sex-Stratified Biomedical Activity Atlas

A descriptive, reproducible data observatory of what public records show about
biomedical activity, refreshed monthly.

**Status:** under construction. No data snapshot has been published yet.

## Scope

The atlas organizes public records along six dimensions:

1. **Sex/gender category:** female predominant or specific, male predominant or
   specific, shared or sex neutral, and unassigned or missing.
2. **Condition:** 100 core conditions to start, expandable to 1,000. Cancers are
   reported by type (for example breast, prostate, colorectal and lung), never
   as one pooled "cancer" row in the primary tables.
3. **Research papers:** counts and metadata from OpenAlex, an open index of
   scholarly works.
4. **Drug approvals:** United States Food and Drug Administration (FDA) first,
   then the European Medicines Agency (EMA) and selected other regulators.
5. **Country:** jurisdiction of approval, author institution country and funder
   country, kept as separate fields.
6. **Grants:** government, private and philanthropic funders.

Conditions that are anatomically restricted to one sex are recorded separately
from conditions whose prevalence differs by sex, so the two are not read as the
same thing.

## Neutrality statement

This project reports counts, coverage rates, missingness and methodological
caveats only. It makes no claims about causes, intent or fairness, and it is not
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
| `paper/` | Manuscript draft and references |
| `docs/` | Static dashboard published with GitHub Pages |
| `tests/` | Tests for the scripts |

## Running locally

```bash
pip install -r requirements.txt
python scripts/ci_checks.py   # secret scan, tone check, schema validation
pytest -q
```

## API keys

The OpenAlex collector reads `OPENALEX_API_KEY` from the environment or from a
local `.env` file that git ignores. For the monthly workflow, add it as a
repository Actions secret with that name. Never commit a key.

## Monthly refresh

On the 2nd of each month at 06:00 Coordinated Universal Time (UTC), a workflow
collects the prior month, validates schemas and row-count drift, opens a pull
request, and merges it only if the required check passes. A source whose key is
missing is skipped and recorded as skipped.

## Licences

- Code: MIT (`LICENSE`).
- Documentation and derived aggregates: CC BY 4.0, Creative Commons Attribution
  4.0 International (`LICENSE-DATA`).
- Upstream records keep the terms of their sources.
