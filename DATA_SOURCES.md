# Data sources and terms of reuse

Terms were read on 2026-12-30 unless noted. Each snapshot manifest repeats the note for its source.

| Source | Used for | Terms | Page | What is committed |
|---|---|---|---|---|
| OpenAlex | papers | Creative Commons Zero (CC0) 1.0, public domain; attribution welcome | [How is OpenAlex open](https://help.openalex.org/hc/en-us/articles/28926392245399-How-is-OpenAlex-open) | counts |
| openFDA / Drugs@FDA | US approvals | CC0 1.0 unless noted; no implied Food and Drug Administration endorsement | [open.fda.gov/license](https://open.fda.gov/license) | counts |
| European Medicines Agency | EU approvals | reuse allowed with the agency acknowledged; logo and third-party content excluded | [legal notice](https://www.ema.europa.eu/en/about-us/legal-notice) | counts |
| NIH RePORTER | grants | most National Institutes of Health information is public domain | [nih.gov FAQ](https://www.nih.gov/about-nih/frequently-asked-questions) | counts and sums |
| UKRI Gateway to Research | grants | Open Government Licence v3.0, Gateway to Research acknowledged | [terms of use](https://gtr.ukri.org/terms-of-use-for-gtr) | counts and sums |
| CORDIS | grants | Creative Commons Attribution 4.0 (CC BY 4.0) | [legal notice](https://cordis.europa.eu/about/legal) | counts and sums |
| Wellcome and 360Giving publishers | grants | declared per dataset in the registry | [registry](https://registry.threesixtygiving.org/) | counts and sums |
| Gates Foundation | grants | terms not verified | [terms of use](https://www.gatesfoundation.org/terms-of-use) | counts and sums only |
| European Central Bank reference rates | currency conversion | reuse with the source acknowledged (not re-read) | ecb.europa.eu | rate applied, file not committed |
| World Health Organization Global Health Estimates 2023 | condition list and burden reference | use, extraction and copying for public health purposes with acknowledgement; no sale, no commercial promotion, no implied endorsement; other additions or deletions need written permission | [WHO dataset terms](https://www.who.int/about/policies/publishing/data-policy/terms-and-conditions) | `config/burden_who_ghe2023.csv`: an extract (all causes, 2023, global and United States) with values rounded |
| World Health Organization Global Health Estimates 2023 by country, and Global Health Observatory rates | country burden beside grant records | same WHO terms as above: copying and extraction for public health purposes with acknowledgement; other additions or deletions need written permission. Rates per 100,000 are computed by this project from WHO values | [WHO dataset terms](https://www.who.int/about/policies/publishing/data-policy/terms-and-conditions) | `data/snapshots/*/country_condition.csv` |
| Natural Earth 1:50m, packaged by world-atlas 2.0.2 (ISC licence) | country outlines on maps | public domain | [naturalearthdata.com terms](https://www.naturalearthdata.com/about/terms-of-use/) | projected outlines in `docs/world.js` |
| Mondo Disease Ontology | condition identifiers | CC BY 4.0 | [Mondo](https://www.ebi.ac.uk/ols4/ontologies/mondo) | identifiers |
| Medical Subject Headings, US National Library of Medicine | condition identifiers | US government work | [MeSH](https://id.nlm.nih.gov/mesh/) | identifiers |
| WHO ICD-10 and ICD-11 | condition codes | codes cited for record linkage only | [ICD](https://icd.who.int/) | codes |

## Required credits

- WHO, Global Health Estimates 2023: Disability-adjusted life years by cause, age and sex, 2000-2023. Accessed 30 December 2026. Based on data from WHO Member States. The World Health Organization has not endorsed this project.
- `config/burden_who_ghe2023.csv` is not covered by this repository's licences; WHO's terms apply to it.
- European Medicines Agency is the source of EU medicine data.
- Contains data from UK Research and Innovation, Gateway to Research, under the Open Government Licence.
- European Union, CORDIS, CC BY 4.0.
- Data from OpenAlex (openalex.org), CC0.

## Not used

Institute for Health Metrics and Evaluation Global Burden of Disease results are not committed: their free user agreement does not permit redistribution.
