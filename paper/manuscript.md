# A Sex-Stratified Atlas of Public Biomedical Activity Records Across Conditions and Countries

**Author:** Somesh Mohapatra, Independent Researcher

**Status:** working draft. Numbers appear only after a data snapshot has been built.

## Abstract

This paper describes a reproducible, monthly observatory of public records on biomedical activity. It organizes research publications, regulatory drug approvals and research grants for 100 conditions by sex category, by cancer type where the condition is a cancer, and by country. The observatory reports counts, coverage rates and missing data. It does not estimate causes and does not judge whether any level of activity is appropriate.

## 1. Introduction

Public databases record what research was published, which medicines regulators approved and which projects funders paid for. They classify diseases differently and often leave sex and country fields empty, which makes side-by-side reading difficult. This atlas puts those records on one set of conditions and states how much of each field is missing.

## 2. Related work

This section describes earlier work that the Sex-Stratified Biomedical Activity Atlas (the "atlas") draws on. The atlas is a set of public-record counts, by disease and sex category, of research publications, regulatory drug approvals, countries and research grants. The review is a targeted narrative review, not a systematic one: it used web searches and did not follow a registered protocol, so relevant work may be missing. Citation keys refer to `references.bib`.

Terms used below: *sex* refers to biological attributes and *gender* to socially constructed roles and norms [@heidari2016; @mauvaisjarvis2020]. A *bibliometric* study counts and analyses publication records. *Disease burden* is a measure of the health loss a disease causes; a common one is the disability-adjusted life year (DALY), where one DALY is one year of healthy life lost.

### Policies on sex-specific analysis and reporting

The United States (US) National Institutes of Health (NIH) announced plans in 2014 to require balance of male and female cells and animals in preclinical studies [@clayton2014]. Its 2015 notice on sex as a biological variable (SABV) states that sex is expected to be factored into the design, analysis and reporting of vertebrate animal and human studies, for applications due from 25 January 2016 [@nih2015sabv]. The Sex and Gender Equity in Research (SAGER) guidelines ask authors to report sex and gender in study design, results and interpretation [@heidari2016]. In January 2025 the US Food and Drug Administration (FDA) issued draft, non-binding guidance on the study of sex differences in the clinical evaluation of medical products [@fda2025draft]. This review did not check the later status of these policies.

The value of mandates in preclinical work is debated. Richardson and colleagues argued that sex-linked variables in cells and animals often do not model human sex differences, and that funding should instead go to validating preclinical models and to human studies of how sex and gender interact [@richardson2015].

### Sex and gender in research publications

Using more than 11.5 million papers from 1980 to 2016 and Medical Subject Headings (MeSH, the controlled vocabulary of the US National Library of Medicine) as a proxy, Sugimoto and colleagues found that sex reporting rose over time and remained lower in biomedical research (about 31% in 2016) than in clinical and public health research [@sugimoto2019]. In a sample of journals in nine biological disciplines, the share of mammalian studies using both sexes rose from 28% in 2009 to 49% in 2019, while the share of both-sex studies that analyzed results by sex was 50% and 42% respectively [@woitowich2020]. A follow-on analysis found that, of 53 articles claiming a sex-specific effect, 16 reported a statistically significant interaction between sex and treatment [@garciasifuentes2021]. At the Canadian Institutes of Health Research, the share of applications reporting that they integrated sex rose from 22% in 2011 to 83% in 2019; the design cannot attribute the change to any one policy [@haverfield2021].

A 2026 preprint (a manuscript not yet peer reviewed) inferred sample sex from gene expression in public transcriptome data. More than half of inferred samples were female overall, while many individual disease terms skewed male [@valtadoros2026].

### Participant sex in clinical trials

Findings depend on the data, the unit of analysis and the comparison used. Comparing female participant fractions with global female prevalence across 43,135 articles and 13,165 registry records, Feldman and colleagues reported female fractions below prevalence in 7 of 11 disease categories when each study counted equally, and smaller gaps when each participant counted equally [@feldman2019]. In 20,020 US trials from the ClinicalTrials.gov registry, Steinberg and colleagues found female enrollment of about half overall; relative to US DALYs it was lower in oncology, neurology, immunology and nephrology, and male enrollment was lower than burden in eight other categories [@steinberg2021]. A 2026 commentary cites an analysis of 1,433 US trials from 2016 to 2019 in which participants were on average 41.2% female [@bird2026]. In 22 dossiers submitted to the European Medicines Agency (EMA), women were 41% of phase III (late-stage) trial patients, with representation proportional to prevalence in some indications and below it in others [@dekker2021].

### Drug approvals, labeling and safety by sex

For 195 FDA-approved drugs across 98 indications (2015 to 2023), excluding orphan drugs (medicines for rare diseases), Zaaijer and Groen reported that female-predominant indications received about 1.5 times as many approvals as male-predominant ones. In the pivotal trials (the main trials supporting approval) for conditions affecting both sexes, women's enrollment met or exceeded the share expected from disease prevalence in 67% of cases, with shortfalls concentrated in cardiovascular and autoimmune diseases [@zaaijer2026]. A commercial research institute reported that, of US launches of novel active substances (medicines with a new active ingredient) from 2015 to 2024, 31% were for female-focused or female-specific diseases and 26% for male-focused or male-specific ones; within oncology, 64% targeted tumors the report classes as male-aligned and 13% female-aligned ones [@iqvia2025].

Among 39 new molecular entities (drugs with a new active ingredient) and biological products approved in 2019 and 2020 that met the inclusion criteria, sex-stratified safety results appeared in 1 of 39 drug labels and sex-stratified efficacy results in 20.5% of labels, although FDA review documents reported them far more often [@hong2022].

Whether sex differences in adverse drug events are large is contested. Zucker and Prendergast reported that, for 59 drugs with sex differences in pharmacokinetics (how the body absorbs, distributes and clears a drug), the direction of the pharmacokinetic difference matched the direction of the difference in adverse reactions in 88% of cases [@zucker2020]. Rushovich and colleagues found that female reports to the FDA Adverse Event Reporting System exceeded male reports by a median of 45.1% before adjustment and 15.0% after adjusting for how often each sex used the drugs, with an uncertainty interval that included no difference [@rushovich2023]. Earlier, Richardson and colleagues had cited zolpidem, a sleep medicine, as a case where body weight, not sex, explained a difference in drug clearance [@richardson2015].

### Research funding and disease burden

Studies of NIH funding have generally reported that burden explains only part of the variation in funding. Gross and colleagues found funding in 1996 strongly associated with DALYs but not with incidence or prevalence, with breast cancer, human immunodeficiency virus (HIV) disease, diabetes and dementia funded generously relative to burden on every measure [@gross1999]. Later work reported that DALYs explained 33% of funding variance in 2006 [@gillum2011]; that 2008 funding levels explained far more of 2019 funding than burden did [@ballreich2021]; and that correlations between funding and several burden measures were weak over 2009 to 2019 [@carter2024].

Results by sex differ with the method and the conditions examined. Mirin classed a disease as female- or male-dominant when at least 60% of those affected were of one gender and fitted funding against burden; in 25 of 34 such diseases in 2019, a female-dominant condition was funded below the fitted level or a male-dominant condition above it [@mirin2021]. For cancers, one study using a funding-to-lethality score (funding divided by a measure of how deadly each cancer is) found ovarian, cervical and uterine cancers ranked 10th, 12th and 14th of 18 sites, with prostate cancer highest [@spencer2019]. Another, using a similar score for 19 sites in 2014 to 2018, found breast cancer highest and prostate cancer second [@haghighat2023]. A National Academies committee estimated that the share of NIH grant funding devoted to women's health research fell from 9.7% in fiscal year (FY) 2013 to 7.9% in FY 2023 [@nasem2025].

Outside the NIH, a survey of the largest public and philanthropic health research funders found that they classify health areas in different ways, which limits direct comparison [@viergever2016]. A study of 7,398 United Kingdom (UK) infectious disease awards shows how award-level data can be hand-classified and compared with burden [@head2016].

### Disease burden, research output and observatories

Burden itself differs by sex. Among the 20 leading causes of DALYs for people older than 10 in the GBD 2021 estimates, rates were higher for males for 13 causes and for females for 7, including low back pain, depressive disorders and headache disorders; sex-specific conditions were not among the causes compared [@patwardhan2024].

Comparisons of global burden with publication output have reported mismatches, with research concentrated on conditions common in high-income countries [@evans2014; @yegros2020]. Schmallenbach and colleagues used a large language model (LLM) to build 8.6 million links between publications and disease causes, and found that the divergence between research and burden fell between 1999 and 2019, mainly because burden changed; that study did not stratify by sex [@schmallenbach2025]. A related preprint using sex-disaggregated burden for 125 causes and more than eight million publications reported that research aligned more closely with years of life lost than with years lived with disability [@lerchenmuller2026].

Several existing resources report across more than one dimension:

- The World Health Organization (WHO) Global Observatory on Health Research and Development summarizes biomedical research grants by funder, health category and country, drawing on World RePORT (Research Portfolio Online Reporting Tools), an NIH-hosted database of grants from multiple funders [@whoobservatory2026].
- The World Economic Forum's Women's Health Innovation Radar (May 2026) reports funding, publications, trials, pipeline (products in development) and product launches for ten conditions, with prostate cancer as a reference, using public and commercial sources [@wefradar2026].
- The Women's Health Impact Tracking (WHIT) platform is a public tracker that began with nine conditions [@wefwhit2026].
- The IQVIA Institute report cited above covers burden, trials, approvals, medicine use and investment across 182 diseases, using partly commercial data [@iqvia2025].

### Classifying sex specificity and diseases

Earlier studies have assigned sex in different ways: from MeSH terms attached to papers [@sugimoto2019], from participant counts extracted from tables and registries [@feldman2019], from molecular measurements [@valtadoros2026], from prevalence thresholds [@mirin2021], and from applicants' own declarations [@haverfield2021]. Each measures something different. Automated MeSH indexing can assign sex terms differently from human indexers; this was seen in a pilot of 20 citations using a tool version that has since been discontinued [@chen2023].

For diseases, available frameworks include the International Classification of Diseases, 11th Revision (ICD-11) [@who2022icd11]; the cause list of the Global Burden of Disease (GBD) study, which covered 371 diseases and injuries in its 2021 round [@gbd2024]; and the Mondo Disease Ontology, which links terms across several source vocabularies [@vasilevsky2026]. A comparison of mapping methods reported 94.9% article-level accuracy for an LLM and 67.0% for a crosswalk (a code-to-code mapping table) based on the International Classification of Diseases, 10th Revision [@schmallenbach2025].

### Known limits of the data sources

- **OpenAlex**, an open index of scholarly works accessed through an application programming interface (API) [@priem2022]: for a shared set of recent publications it had reference coverage comparable to two commercial databases but fewer abstracts [@culbert2025]. Many works have no identified affiliation or country [@alperin2024; @zhang2024]. Two authors of the suitability analysis work for the organization that maintains OpenAlex [@alperin2024].
- **openFDA and Drugs@FDA**: openFDA is the FDA's public API platform [@kasshout2016]. Its Drugs@FDA data include most drug products approved since 1939, while labels and approval letters are mostly available from 1998 [@openfdadrugsfda].
- **EMA**: downloadable medicine tables relate to medicines handled at European Union level and are updated overnight [@emadownload]. Nationally authorized medicines therefore need other sources. Reuse terms should be checked in the agency's legal notice, which this review did not read.
- **NIH RePORTER** (Research Portfolio Online Reporting Tools Expenditures and Results): funding amounts are available only for projects of the NIH and three other US agencies, and spending categories for a fiscal year are published the following year [@nihreporterapi2026]. Research, Condition, and Disease Categorization (RCDC) categories overlap, so their totals cannot be added [@nihrcdc2026].
- **GBD results from the Institute for Health Metrics and Evaluation (IHME)**: the free non-commercial user agreement dated May 2020 limits use to non-commercial users and does not permit redistributing the data [@ihme2020agreement].

### Relation of the atlas to this work

The atlas overlaps substantially with prior work: comparisons of publications, trials, approvals or funding with disease burden, including by sex, are well established. Among the sources found here, the Women's Health Innovation Radar [@wefradar2026] and the IQVIA report [@iqvia2025] are closest in the number of dimensions covered, Zaaijer and Groen [@zaaijer2026] is closest on drug approvals by sex predominance, and the publication-to-disease mappings of Schmallenbach and colleagues [@schmallenbach2025] and the related preprint [@lerchenmuller2026] are closest in method.

The atlas may add the following, to the extent its implementation delivers them: (1) female, male, shared and unstratified categories reported side by side, separating conditions restricted by anatomy from those that differ in prevalence; (2) cancers reported by type rather than pooled; (3) approval jurisdiction, affiliation country and funder country recorded separately; (4) published query parameters and file checksums so that counts can be reproduced; (5) missing-data rates reported for each dimension; and (6) a scheduled monthly update. This targeted search did not identify an open resource combining all six; that is not evidence that none exists.

The atlas reports counts and coverage. It does not by itself estimate whether any allocation is appropriate, and it does not support causal conclusions.

## 3. Methods

### 3.1 Sources

- **Papers:** OpenAlex, an open index of scholarly works, queried through its application programming interface (API). Counts are works whose title or abstract matches the condition's name or synonyms.
- **United States (US) approvals:** openFDA, the public API of the US Food and Drug Administration (FDA), using the Drugs@FDA file of applications and the indication text of drug labels. Counts are New Drug Applications (NDA) and Biologics License Applications (BLA); generic applications are excluded.
- **European Union (EU) approvals:** the table of centrally authorised human medicines published by the European Medicines Agency (EMA). National authorisations are not included.
- **Grants:** the US National Institutes of Health (NIH) Research Portfolio Online Reporting Tools (RePORTER); UK Research and Innovation (UKRI) Gateway to Research; the EU Community Research and Development Information Service (CORDIS); Wellcome; and other publishers in the 360Giving registry of open grant data.

Terms of reuse for each source are listed in [`DATA_SOURCES.md`](../DATA_SOURCES.md).

### 3.2 Condition list

The first list holds 100 conditions: all site-specific cancers reported in the World Health Organization (WHO) Global Health Estimates (GHE) 2023, two sex-restricted non-cancer causes, a set of conditions that GHE does not report separately, and other GHE causes ranked by disability-adjusted life years (DALY), where one DALY is one year of healthy life lost. Conditions carry identifiers from the Mondo Disease Ontology (Mondo), Medical Subject Headings (MeSH) and the International Classification of Diseases, 10th and 11th Revisions (ICD-10, ICD-11) where one exists. Cancers are never pooled into a single row in the primary tables. The list and its selection rules are in [`config/conditions_top100.json`](../config/conditions_top100.json); WHO burden values are not redistributed and can be downloaded from [WHO](https://www.who.int/data/gho/data/themes/mortality-and-global-health-estimates/global-health-estimates-leading-causes-of-dalys).

### 3.3 Sex categories

The main sex measure is the **sex category of the condition**: female, male or shared, fixed for each condition by one rule. Conditions tied to female or male anatomy or pregnancy are labelled by anatomy. Other conditions that WHO GHE 2023 estimates are labelled from age-standardised DALY rates: female if the female rate is at least 1.5 times the male rate, male if the male rate is at least 1.5 times the female rate, shared otherwise. Rates use each sex's own population, with the age structure of both sexes together as the standard. The oldest age band is 70 years and over, so age differences within it are not adjusted. A rate of DALYs is not a rate of cases. The remaining conditions follow a cited public source, and rows whose source gives no figure are marked. The mapping, with the rule that decided each row, is in [`config/sex_mapping.csv`](../config/sex_mapping.csv).

A secondary measure, **records that mention sex**, reads sex words from each record alone: a paper's title or abstract, an approval's indication text, or a grant's title and, where the source publishes one, its abstract. A word shows that sex was mentioned, not that results were analysed by sex, and it does not say which sex a condition relates to.

### 3.4 Linking and counting

Records are linked to conditions by name and synonym matching against indication text, titles and abstracts, with identifiers kept for later code-based linking. One record can match several conditions and is counted under each. Approval dates belong to the application or product, not to each indication. NIH amounts are annual fiscal-year awards; most other funders report a whole multi-year commitment, and the two are never added. Amounts are converted to US dollars with one European Central Bank (ECB) reference-rate date per snapshot.

## 4. Results

<!-- BEGIN:results -->

Snapshot identifier: **2026-11**. Every table below is computed from files in [`data/snapshots/2026-11/`](../data/snapshots/2026-11/), where each row carries its source link. "n/c" means not collected. A record that matches several conditions is counted under each, so sums over conditions count condition-record pairs, not unique records.

### Sources in this snapshot

| Source | Status | Records collected | Retrieved (UTC) | Link |
|---|---:|---:|---:|---:|
| openalex | collected | 50,942 | 2026-12-31T01:25:03Z | <https://api.openalex.org/works> |
| fda | collected | 9,081 | 2026-12-31T03:17:08Z | <https://api.fda.gov/drug/label.json> |
| ema | collected | 1,533 | 2026-12-31T03:16:16Z | <https://www.ema.europa.eu/en/documents/report/medicines-output-medicines_json-report_en.json> |
| nih | collected | 177,054 | 2026-12-31T03:17:28Z | <https://api.reporter.nih.gov/v2/projects/search> |
| ukri | collected | 21,834 | 2026-12-31T03:18:04Z | <https://gtr.ukri.org/find-research-and-innovation/bulk-download> |
| cordis | collected | 5,553 | 2026-12-31T03:16:53Z | <https://cordis.europa.eu/data/> |
| wellcome | collected | 5,499 | 2026-12-31T03:16:24Z | <https://registry.threesixtygiving.org/data.json> |
| gates | not collected | n/c | n/c | <https://www.gatesfoundation.org/about/committed-grants> |
| 360giving | collected | 34,133 | 2026-12-31T03:32:44Z | <https://registry.threesixtygiving.org/data.json> |

### Activity by the sex category of the condition

| Category of condition | Conditions | Papers | US applications | EU medicines | Grants |
|---|---:|---:|---:|---:|---:|
| Female-specific or female-predominant | 27 | 4,695,629 | 474 | 243 | 30,446 |
| Male-specific or male-predominant | 36 | 4,210,439 | 575 | 359 | 19,375 |
| Shared by both sexes | 37 | 8,329,692 | 722 | 467 | 82,357 |
| Unassigned or missing | 0 | n/c | n/c | n/c | n/c |

Source file: [`condition_summary.csv`](../data/snapshots/2026-11/condition_summary.csv).

### Sex recorded on the record itself

| Record type | Female only | Male only | Both | No sex term |
|---|---:|---:|---:|---:|
| Papers (sex terms in title or abstract) | 1,754,171 | 1,102,959 | 933,349 | 13,445,281 |
| US applications (indication text) | 38 | 18 | 40 | 1,675 |
| EU medicines (indication text) | 22 | 27 | 41 | 979 |
| Grants (title and abstract where read) | 3,321 | 587 | 3,624 | 125,351 |

![Sex terms named on records, snapshot 2026-11](figures/sex_terms.svg)

Source file: [`condition_summary.csv`](../data/snapshots/2026-11/condition_summary.csv).

### Cancers by type

| Cancer type | Category | Papers | US applications | EU medicines | Grants |
|---|---:|---:|---:|---:|---:|
| Breast cancer | Female-specific or female-predominant | 791,528 | 89 | 64 | 4,316 |
| Trachea, bronchus and lung cancer | Male-specific or male-predominant | 453,288 | 84 | 63 | 2,307 |
| Colorectal cancer | Male-specific or male-predominant | 419,113 | 27 | 17 | 2,088 |
| Leukaemia | Shared by both sexes | 416,670 | 98 | 84 | 2,583 |
| Prostate cancer | Male-specific or male-predominant | 310,989 | 61 | 43 | 1,927 |
| Liver cancer | Male-specific or male-predominant | 265,726 | 17 | 11 | 1,307 |
| Stomach cancer | Male-specific or male-predominant | 157,746 | 17 | 19 | 288 |
| Brain and nervous system cancer | Shared by both sexes | 144,276 | 11 | 10 | 1,278 |
| Ovarian cancer | Female-specific or female-predominant | 141,720 | 17 | 7 | 1,009 |
| Cervical cancer | Female-specific or female-predominant | 139,022 | 10 | 4 | 574 |
| Pancreatic cancer | Shared by both sexes | 121,307 | 4 | 1 | 1,302 |
| Multiple myeloma | Shared by both sexes | 105,364 | 44 | 46 | 468 |
| Kidney cancer | Male-specific or male-predominant | 95,812 | 25 | 17 | 324 |
| Hodgkin lymphoma | Male-specific or male-predominant | 94,558 | 15 | 5 | 191 |
| Thyroid cancer | Female-specific or female-predominant | 90,304 | 25 | 9 | 157 |
| Bladder cancer | Male-specific or male-predominant | 83,252 | 13 | 5 | 395 |
| Non-Hodgkin lymphoma | Male-specific or male-predominant | 63,071 | 11 | 1 | 131 |
| Esophageal cancer | Male-specific or male-predominant | 56,768 | 6 | 1 | 146 |
| Gallbladder and biliary tract cancer | Shared by both sexes | 40,629 | 5 | 3 | 118 |
| Lip and oral cavity cancer | Male-specific or male-predominant | 38,506 | 0 | 0 | 236 |
| Mesothelioma | Male-specific or male-predominant | 29,337 | 10 | 8 | 135 |
| Cutaneous melanoma | Shared by both sexes | 18,022 | 1 | 0 | 64 |
| Oropharyngeal, hypopharyngeal and other pharyngeal cancer | Male-specific or male-predominant | 12,941 | 0 | 0 | 100 |
| Testicular cancer | Male-specific or male-predominant | 11,645 | 4 | 0 | 47 |
| Laryngeal cancer | Male-specific or male-predominant | 11,262 | 0 | 0 | 16 |
| Non-melanoma skin cancer | Male-specific or male-predominant | 9,109 | 0 | 0 | 47 |
| Uterine corpus (endometrial) cancer | Female-specific or female-predominant | 6,340 | 9 | 4 | 176 |
| Nasopharyngeal cancer | Male-specific or male-predominant | 5,514 | 2 | 2 | 62 |
| Penile cancer | Male-specific or male-predominant | 5,149 | 0 | 0 | 14 |
| Vulvar cancer | Female-specific or female-predominant | 4,790 | 0 | 0 | 1 |

Source file: [`condition_summary.csv`](../data/snapshots/2026-11/condition_summary.csv).

### Countries

![Author affiliation country (condition-paper pairs), snapshot 2026-11](figures/papers_by_country.svg)

![Author affiliation country (condition-paper pairs), world map, snapshot 2026-11](figures/papers_by_country_map.svg)

![Grant recipient country (condition-grant pairs), snapshot 2026-11](figures/grants_by_country.svg)

![Grant recipient country (condition-grant pairs), world map, snapshot 2026-11](figures/grants_by_country_map.svg)

| Approval jurisdiction | Condition-product pairs |
|---|---:|
| EU_EEA | 1,069 |
| US | 1,771 |

Source files: [`country_counts.csv`](../data/snapshots/2026-11/country_counts.csv) and [`approvals_by_year.csv`](../data/snapshots/2026-11/approvals_by_year.csv).

![Conditions with the most papers, snapshot 2026-11](figures/papers_by_condition.svg)

![Conditions with the most grants, snapshot 2026-11](figures/grants_by_condition.svg)

![Conditions with the most US applications, snapshot 2026-11](figures/approvals_by_condition.svg)

### Completeness

| Measure | Source | Count | Out of | Percent |
|---|---:|---:|---:|---:|
| condition-paper pairs with a sex term in title or abstract | openalex | 3,790,479 | 17,235,760 | 22.0 |
| condition-paper pairs with a sex-analysis phrase | openalex | 102,250 | 17,235,760 | 0.6 |
| condition-paper pairs with no affiliation country | openalex | 3,242,871 | 17,235,760 | 18.8 |
| NDA and BLA approvals mapped to a listed condition | fda | 1,178 | 5,880 | 20.0 |
| human medicines mapped to a listed condition | ema | 1,196 | 2,376 | 50.3 |
| mapped indications that name a sex | fda | 96 | 1,771 | 5.4 |
| mapped indications that name a sex | ema | 90 | 1,069 | 8.4 |
| award rows with a sex term in the title or abstract | nih | 13,869 | 177,054 | 7.8 |
| grant rows with a recipient country | nih | 177,054 | 177,054 | 100.0 |
| grant rows with an amount | nih | 152,042 | 177,054 | 85.9 |
| award rows with a sex term in the title or abstract | ukri | 1,114 | 21,834 | 5.1 |
| grant rows with a recipient country | ukri | 0 | 21,834 | 0.0 |
| grant rows with an amount | ukri | 16,240 | 21,834 | 74.4 |
| award rows with a sex term in the title or abstract | cordis | 181 | 5,553 | 3.3 |
| grant rows with a recipient country | cordis | 5,553 | 5,553 | 100.0 |
| grant rows with an amount | cordis | 5,553 | 5,553 | 100.0 |
| award rows with a sex term in the title or abstract | wellcome | 168 | 5,499 | 3.1 |
| grant rows with a recipient country | wellcome | 5,499 | 5,499 | 100.0 |
| grant rows with an amount | wellcome | 5,499 | 5,499 | 100.0 |
| award rows with a sex term in the title or abstract | 360giving | 614 | 34,133 | 1.8 |
| grant rows with a recipient country | 360giving | 10,274 | 34,133 | 30.1 |
| grant rows with an amount | 360giving | 34,133 | 34,133 | 100.0 |

Source file: [`coverage.csv`](../data/snapshots/2026-11/coverage.csv). The share of grants carrying a disease code is not measured: each collector retrieves only records that match a condition, so the total number of grants is not known.

<!-- END:results -->

## 5. Missing data and ascertainment

- **Reporting lags:** recent months are undercounted while sources catch up; NIH disease category tables are published about a year behind.
- **Language and region:** coverage of non-English and non-Western records is uneven. Approval data cover the US and the EU central procedure only, and grant data cover no Japanese, Chinese, Indian, Canadian or Australian funder yet.
- **Funding disclosure:** government funders disclose more than philanthropic funders, and no open, machine-readable source of company grants is collected, so private funding is absent from this version.
- **Sex fields:** most records carry no structured sex field. They are reported as having no sex term rather than assigned one.
- **Text matching:** matching can miss records that use other wording and can include records that mention a condition in passing.
- **Vaccines and cell therapies:** Drugs@FDA omits most products regulated by the FDA Center for Biologics Evaluation and Research.

## 6. Reproducibility

Each snapshot folder, `data/snapshots/YYYY-MM/`, holds the aggregate tables, a `snapshot.json` file with their Secure Hash Algorithm 256-bit (SHA-256) checksums, and one manifest per source with the query links (keys removed), retrieval times, response checksums and license note. The scripts are in [`scripts/`](../scripts/) and the schedule is in the repository's monthly workflow. Record-level files are kept as workflow artifacts for a limited time and are not committed.

## References

References are in [`references.bib`](references.bib).
