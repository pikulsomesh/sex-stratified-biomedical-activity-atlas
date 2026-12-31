# Data sources, licences and reuse

Terms were read at the source on 2026-12-30. "Committed" means what this repository holds.
"Unread" means the page was not read, so nothing is assumed about it. This is a record of what
the sources say, not legal advice. Each snapshot manifest repeats the note for its source.

## Records the atlas reads

| Source | Licence or terms (page read) | Credit to give | Committed | Restrictions |
|---|---|---|---|---|
| OpenAlex (papers) | CC0 1.0 ([about](https://openalex.org/about): "Our data is CC0") | Not required. "Data from OpenAlex (openalex.org), CC0." | Counts | None on the data. API terms of service unread. |
| openFDA / Drugs@FDA (US approvals) | CC0 1.0 unless noted ([license](https://open.fda.gov/license/)) | Not required. "Source: US Food and Drug Administration, openFDA." | Counts | No implied endorsement. GMDN device terms are licensed separately and are not used here. |
| European Medicines Agency (EU approvals) | Reuse for any purpose with acknowledgement ([legal notice](https://www.ema.europa.eu/en/about-us/legal-notice)) | "Source: European Medicines Agency." | Counts | Logo and third-party content excluded. |
| NIH RePORTER (grants) | Most US National Institutes of Health information is public domain ([FAQ](https://www.nih.gov/about-nih/frequently-asked-questions)); no separate RePORTER terms found | "Source: NIH RePORTER." | Counts and sums | No implied endorsement. Applicants' abstract text is not stored. |
| UKRI Gateway to Research (grants) | Open Government Licence v3.0 ([terms](https://gtr.ukri.org/terms-of-use-for-gtr)); the bulk download page states no other licence | "Contains data from UKRI Gateway to Research, licensed under the Open Government Licence v3.0. Filtered, matched, converted to US dollars and totalled by this project." | Counts and sums | No logos; documents and images on the site are not covered. |
| CORDIS (EU grants) | CC BY 4.0 ([legal notice](https://cordis.europa.eu/about/legal); [data note](https://cordis.europa.eu/llms.txt)) | "European Union, CORDIS, https://cordis.europa.eu, CC BY 4.0. Changed: filtered, matched, converted and totalled." | Counts and sums | Deliverables and reports by grant holders are not covered and are not used. |
| Wellcome (grants) | CC BY 4.0 (declared in the [360Giving registry](https://registry.threesixtygiving.org/data.json)) | "Wellcome grants data via 360Giving, CC BY 4.0. Changed: filtered, matched, converted and totalled." | Counts and sums | Attribution. |
| Other 360Giving publishers | CC0 1.0, CC BY 4.0 or Open Government Licence v3.0; CC BY-SA datasets are skipped. [One by one](licenses/360giving_publishers.md) | Name the publisher and its licence; the list does this | Counts and sums | Attribution. |
| European Central Bank reference rates | Free reuse if the source is quoted and statistics are not modified ([policy](https://www.ecb.europa.eu/stats/ecb_statistics/governance_and_quality_framework/html/usage_policy.en.html)) | "Source: ECB statistics." | Rate used for conversion; file not committed | Third-party series excluded. |
| PubMed and MeSH lookup (term checks) | NCBI places no restrictions on molecular data; some site content is third-party copyright ([policies](https://ncbi.nlm.nih.gov/home/about/policies)) | "Courtesy of the U.S. National Library of Medicine." | Nothing (counts stay in workflow artifacts) | Abstracts may be copyrighted and are not stored. |
| India Department of Science and Technology (DST), Directory of Extramural R&D Projects 2022-23 | Free reproduction if accurate, not misleading and the source is acknowledged ([copyright policy](https://dst.gov.in/policies/copyright-policy)) | "Source: Department of Science and Technology, Government of India." | Counts and sums per condition and agency only | The PDF is not copied. |
| Austrian Science Fund (FWF) Open API (grants) | CC0 1.0 unless stated otherwise ([documentation](https://www.fwf.ac.at/en/discover/open-api), read 2026-12-31) | Not required. "Source: Austrian Science Fund (FWF)." | Counts and sums per condition and year | No mass access beyond the API's limits. Investigator names are not stored. |
| Canadian Institutes of Health Research (CIHR), Grants and Awards (grants) | [Open Government Licence - Canada](https://open.canada.ca/en/open-government-licence-canada), declared on the [dataset](https://open.canada.ca/data/en/dataset/49edb1d7-5cb4-4fa7-897c-515d1aad5da3) | "Contains information licensed under the Open Government Licence - Canada." | Counts and sums | No implied endorsement. Investigator names are not read. |
| Research Council of Norway, applications and projects file (grants) | Norwegian Licence for Open Government Data (NLOD) 2.0, declared on [data.norge.no](https://data.norge.no/en/datasets/d23bbbfa-fdad-4dab-b31b-4daadbfa3299) | "Contains data under NLOD distributed by the Research Council of Norway." | Counts and sums | Marked no longer maintained. Names are not read. |
| ClinicalTrials.gov, US National Library of Medicine (registered trials) | [Terms and conditions](https://clinicaltrials.gov/about-site/terms-conditions) (read 2026-12-31): credit the source, keep the data current, show the date the registry processed it, describe any change, claim no rights over it. Data carry copyright outside the United States | "Source: ClinicalTrials.gov", with the processing date | Counts only, in `data/trials/`, refreshed monthly | Not covered by this project's licences and left out of release archives. No record is kept. |
| US Centers for Disease Control and Prevention (CDC), including the U.S. Cancer Statistics it publishes with the National Cancer Institute (NCI), and other US federal health agencies: case figures beside the sex mapping (`config/sex_mapping_audit.csv`) | Most CDC information is free to use without copyright permission, with exceptions for contractor, grantee and third-party material ([use of agency materials](https://cdc.gov/other/agencymaterials.html)). Other agencies' terms were not read | Credit the agency that published each figure; each row links to its page. Source material is available free on the agency websites. No US government agency endorses this project | Case counts, shares and links | No agency logos; no change to the substance of a figure |

## Shown on the website, not in this repository

World Health Organization (WHO) Global Health Estimates 2023 and Global Health Observatory rates
are downloaded from WHO when the website is built and shown beside grant records with WHO credit.
They are not under CC BY 4.0 and are not in the repository or its archived snapshots.
[WHO's terms](https://www.who.int/about/policies/publishing/data-policy/terms-and-conditions)
allow copying and display for public health purposes, bar sale and commercial promotion, and need
written permission for other additions or deletions. Rates per 100,000 are calculated by this
project from WHO figures. Each monthly run uses the newest release WHO links, and records its
year and checksum, and a checksum of the terms page, in `data/snapshots/YYYY-MM/who_release.json`;
the pull request says if either changed. Credit: WHO, Global Health Estimates 2023, date of access, data from WHO Member
States. WHO has not endorsed this project.

## Linked only, not redistributed

| Source | Why | Get it here |
|---|---|---|
| Gates Foundation committed grants | The [terms of use](https://www.gatesfoundation.org/terms-of-use) limit use to noncommercial and internal purposes and bar copying, distribution, derived works and automated collection. Their wording also bars linking. | Committed grants database on gatesfoundation.org |
| Institute for Health Metrics and Evaluation (IHME) burden results | The [free user agreement](https://www.healthdata.org/Data-tools-practices/data-practices/ihme-free-charge-non-commercial-user-agreement) excludes for-profit organisations and their employees and bars redistribution. Not used at all. | IHME |
| India: Central Drugs Standard Control Organization (CDSCO) records | [Copyright policy](https://cdsco.gov.in/opencms/opencms/en/Copyright-Policy/): no reproduction without permission. Not collected. | cdsco.gov.in |

## Classifications, identifiers and maps

| Material | Licence or terms | Credit | Committed |
|---|---|---|---|
| Mondo Disease Ontology, release 2026-12-01 | [CC BY 4.0](https://mondo.monarchinitiative.org/pages/download/) | "Mondo Disease Ontology, CC BY 4.0." | Identifiers |
| Medical Subject Headings (MeSH) | [NLM terms](https://www.nlm.nih.gov/databases/download/terms_and_conditions_mesh.html): free; credit NLM; say the version and that it may not be the latest | "Courtesy of the U.S. National Library of Medicine. MeSH as read on 2026-12-30; it may not reflect the most current data." | Identifiers |
| WHO ICD-11 codes | [CC BY-ND 3.0 IGO](https://www.who.int/about/policies/publishing/copyright): use allowed with citation and no change to codes. Full licence agreement unread. | "ICD-11, World Health Organization, CC BY-ND 3.0 IGO." | Codes, unchanged; not under this project's CC BY |
| WHO ICD-10 codes | Same WHO page names "ICD" among classifications under that licence; whether it reaches ICD-10 is not stated | "ICD-10, World Health Organization." | Codes, unchanged; not under this project's CC BY |
| ISO 3166 country codes | [ISO](https://www.iso.org/iso-3166-country-codes.html) allows free use of the codes. Names and numbers were taken from [pycountry](https://pypi.org/p/pycountry) (LGPL-2.1, Debian iso-codes data) | "ISO 3166; Debian iso-codes via pycountry." | Codes and names |
| EU and EEA membership list | EMA document, EMA terms above | As EMA | Country codes |
| MedlinePlus and NIDDK pages (sex evidence) | MedlinePlus: US government summaries are public domain, the A.D.A.M. encyclopedia is copyrighted ([use of content](https://medlineplus.gov/about/using/usingcontent/)); NIDDK terms unread | "Source: MedlinePlus, National Library of Medicine." | Links and our own one-line notes |
| Natural Earth 1:50m outlines | [Public domain](https://www.naturalearthdata.com/about/terms-of-use/) | Not required. "Made with Natural Earth." | Projected outlines in `docs/world.js` |

Code libraries, fonts and figures are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
Literature files in `paper/` hold bibliographic facts and this project's own summaries; no
abstracts or full text are copied.
