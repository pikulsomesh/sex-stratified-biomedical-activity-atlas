# A Sex-Stratified Atlas of Public Biomedical Activity Records Across Conditions and Countries

**Author:** Somesh Mohapatra, Independent Researcher

## Abstract

This paper describes a reproducible, monthly observatory of public records on biomedical activity. It counts research publications, drug approvals and research grants for 100 conditions, with cancers kept by type, and reports them by country and by five groups of conditions: female anatomy, female-predominant, shared, male-predominant and male anatomy. Each condition is assigned to a group by a published rule. Publications are counted from 2000 onward, approvals in the United States and through the European Union's central procedure over the full period each regulator's file covers, and grants from funders mainly in the United States, the European Union and the United Kingdom over the years each source provides. Because these periods differ, the main tables use only complete years that every dated source covers. Coverage is partial: most records do not mention sex, some lack a country, and most approvals from other regulators and most funders elsewhere are not included. The observatory reports counts, coverage rates and missing data. Its contribution is a method: one condition list and a published grouping rule, with the sensitivity of each comparison to the conditions included, the disease burden used and the unit counted. In the main comparisons of research, funding and drug approvals per unit of disease burden, every 95 percent interval includes 1 and none of the 44 multiples differs from random relabelling at the 5 percent level. These records show neither less nor more activity for female-linked conditions, and do not show equality. The observatory does not estimate causes and does not judge whether any level of activity is appropriate.

## 1. Introduction

Public databases record what research was published, which medicines regulators approved and which projects funders paid for. They classify diseases differently and often leave sex and country fields empty, which makes side-by-side reading difficult. This atlas puts those records on one set of conditions and states how much of each field is missing.

## 2. Related work

This is a targeted narrative review, not a systematic one, so relevant work may be missing. *Sex* refers to biological attributes and *gender* to socially constructed roles and norms [@heidari2016; @mauvaisjarvis2020]. *Disease burden* is the health loss a disease causes; a common measure is the disability-adjusted life year (DALY), one year of healthy life lost.

### Policy and reporting

The United States (US) National Institutes of Health (NIH) expects sex to be factored into the design, analysis and reporting of vertebrate animal and human studies for applications due from 25 January 2016 [@clayton2014; @nih2015sabv]. The Sex and Gender Equity in Research (SAGER) guidelines ask authors to report sex and gender [@heidari2016], and in January 2025 the US Food and Drug Administration (FDA) issued draft, non-binding guidance on studying sex differences [@fda2025draft]. The value of mandates in preclinical work is debated [@richardson2015]. Reporting of sex in publications has risen over time [@sugimoto2019]. In a sample of journals in nine biological disciplines, the share of mammalian studies using both sexes rose from 28% in 2009 to 49% in 2019; the share of those that analyzed results by sex went from 50% to 42%, a change that was not statistically significant [@woitowich2020].

### Trials, approvals and safety

Findings on participation depend on the data and the comparison. Female fractions below prevalence were reported in 7 of 11 disease categories when each study counted equally, with smaller gaps when each participant counted equally [@feldman2019], and in 20,020 US trials female enrollment was about half overall but below burden in some areas, with male enrollment below burden in others [@steinberg2021]. An analysis of US drug and device trials from 2016 to 2019 in cardiovascular disease, cancer and psychiatry found 41.2% female participants [@sosinsky2022]. For 195 FDA-approved drugs across 98 indications (2015 to 2023), female-predominant indications received about 1.5 times as many approvals as male-predominant ones, female-specific indications about 5.5 times as many as male-specific ones, and in 67% of pivotal trials women's enrollment either did not differ from the share expected from prevalence or exceeded it [@zaaijer2026]. A commercial research institute reported that 31% of US launches of new active substances from 2015 to 2024 were for female-focused or female-specific diseases and 26% for male-focused ones [@iqvia2025]. Sex-stratified results are often missing from drug labels [@hong2022], and whether sex differences in adverse drug events are large is contested: one study found that pharmacokinetic differences (in how the body handles a drug) predicted the direction of adverse reactions in 88% of cases, 96% when the difference pointed to women but 2 of 7 when it pointed to men [@zucker2020], while adjusting reports for how often each sex used the drugs narrowed the female excess to 15% with an uncertainty interval that included no difference [@rushovich2023].

### Funding, research output and burden

Studies of NIH funding have generally found that burden explains only part of the variation in funding [@gross1999; @gillum2011; @ballreich2021; @carter2024]. Results by sex differ with the method. Classing a disease as female- or male-dominant when at least 60% of those affected were of one gender, Mirin found that in 25 of 34 such diseases in 2019 a female-dominant condition was funded below the level fitted from burden or a male-dominant one above it [@mirin2021]. For cancers, funding relative to lethality was highest for prostate cancer with breast cancer almost level, while ovarian, cervical and uterine cancers ranked 10th, 12th and 14th of 18 [@spencer2019]; a later study with a similar score placed breast cancer first [@haghighat2023]. A National Academies committee estimated that the share of NIH grant funding for women's health research fell from 9.7% in fiscal year 2013 to 7.9% in 2023 [@nasem2025]. Across funders and countries, public and philanthropic cancer awards from 2016 to 2020 have been classified by cancer type [@mcintosh2023], cancer funding and publications compared by type and country for 2016 to 2023 [@du2025], and sex and gender terms tracked in papers and grants by country [@kim2024].

Comparisons of global burden with publication output report mismatches, with research concentrated on conditions common in high-income countries [@evans2014; @yegros2020]. A large language model (a program trained to read and write text) linked publications to disease causes and found that divergence from burden fell between 1999 and 2019, mainly because burden changed; its accuracy check, 94.9% against 67.0% for a code-based mapping, covered cardiovascular diseases only [@schmallenbach2025]. A related preprint (not yet peer reviewed) added sex-specific burden for 125 causes [@lerchenmuller2026], and another mapped diseases in OpenAlex records to study where medical research is done [@zhou2025].

### Observatories and classification

The World Health Organization (WHO) Global Observatory on Health Research and Development summarizes research grants by funder, health category and country [@whoobservatory2026] and trial registrations by disease, country and participant sex [@whotrials2021]. The World Economic Forum's Women's Health Innovation Radar reports funding, publications, trials, products in development and launches for ten conditions with prostate cancer as a reference; it counts launches rather than regulatory approvals, reports funding by world region rather than country, and states no update schedule [@wefradar2026]. The Forum's Women's Health Impact Tracking platform began with nine conditions [@wefwhit2026]. An independent observatory maps publications on polyendocrine metabolic ovarian syndrome, formerly polycystic ovary syndrome [@pmosatlas]. Earlier studies have assigned sex from indexing terms [@sugimoto2019], participant counts [@feldman2019], molecular measurements [@valtadoros2026], prevalence thresholds [@mirin2021] or applicants' declarations [@haverfield2021]; each measures something different. Disease lists include the International Classification of Diseases, 11th Revision [@who2022icd11], the cause list of the Global Burden of Disease (GBD) study [@gbd2024] and the Mondo Disease Ontology [@vasilevsky2026].

### Data sources

OpenAlex, an open index of scholarly works [@priem2022], has fewer abstracts than some commercial databases and many works without an identified country [@culbert2025; @alperin2024; @zhang2024]. Drugs@FDA covers most drug products approved since 1939 [@openfdadrugsfda; @kasshout2016], and the European Medicines Agency (EMA) tables cover medicines handled at European Union (EU) level only [@emadownload]. NIH RePORTER (Research Portfolio Online Reporting Tools Expenditures and Results) gives amounts for NIH and a few other US agencies, and its spending categories overlap, so they cannot be added [@nihreporterapi2026; @nihrcdc2026]. Burden results from the Institute for Health Metrics and Evaluation may not be redistributed under its free agreement [@ihme2020agreement].

### What this atlas may add

Comparisons of publications, trials, approvals or funding with disease burden, including by sex, are well established. What this work offers is a combination: conditions mapped to a sex category by a stated and correctable rule, approvals, papers and grants counted on the same condition list with cancers kept by type, country fields and missing data reported, and a monthly public update. A targeted search found no open resource combining all of these; that is not evidence that none exists. The atlas reports counts and coverage and does not support causal conclusions.

## 3. Methods

### 3.1 Sources

- **Papers:** OpenAlex, queried through its application programming interface (API). Counts are works published from 2000 onward whose title or abstract matches the condition's name, synonyms or added wordings. No filter on work type is applied, so some records counted as papers are not research articles.
- **US approvals:** openFDA, the FDA's public API, using the Drugs@FDA file of applications and the indication text of drug labels. Counts are New Drug Applications (NDA) and Biologics License Applications (BLA); generic applications are excluded, as are applications whose listed products are all discontinued or only tentatively approved. An application with no listed marketing status is kept.
- **EU approvals:** the EMA's table of centrally authorised human medicines. Only medicines whose status is currently authorised are counted, and national authorisations are not included. US and EU counts therefore both describe products still marketed or authorised, not every approval ever granted. Generics are not counted in either (US abbreviated applications; medicines the EMA file marks as generic; the file has no separate field for hybrid medicines, so any hybrids are counted); biosimilars are counted in both. Beside the product counts, the atlas counts the **distinct active ingredients** in each condition's products: the ingredient names of all counted products, with salt forms and biosimilar name suffixes removed. A combination product contributes each of its ingredients.
- **Grants:** NIH RePORTER, for the six most recent US fiscal years; the Gateway to Research of UK Research and Innovation (UKRI), the main public research funder in the United Kingdom (UK); the EU Community Research and Development Information Service (CORDIS); Wellcome; and other publishers in the 360Giving registry of open grant data. Four further sources feed only the repository's country table, not the tables in this paper: a directory of projects funded by Indian government agencies in 2022-23; the Canadian Institutes of Health Research; the Research Council of Norway, matched on project titles only; and the Austrian Science Fund.

Terms of reuse for each source are listed in the project repository.

### 3.2 Condition list

The first list holds 100 conditions: all site-specific cancers reported in the WHO Global Health Estimates (GHE) 2023, two sex-restricted non-cancer causes, a set of conditions that GHE does not report separately, and other GHE causes ranked by DALYs. Conditions carry identifiers from the Mondo Disease Ontology (Mondo), Medical Subject Headings (MeSH) and the International Classification of Diseases, 10th and 11th Revisions (ICD-10, ICD-11) where one exists. Cancers are never pooled into a single row in the primary tables. The list and its selection rules are published with the code; WHO burden values are not redistributed and can be downloaded from [WHO](https://www.who.int/data/gho/data/themes/mortality-and-global-health-estimates/global-health-estimates-leading-causes-of-dalys).

### 3.3 Sex categories

The main sex measure is the **sex category of the condition**: female, male or shared, fixed for each condition by one rule. Female and male conditions are each split into those tied to anatomy and those that are predominant in one sex, which gives the five groups in the results. Conditions tied to female or male anatomy or pregnancy are labelled by anatomy. Other conditions that WHO GHE 2023 estimates are labelled from age-standardised DALY rates: female if the female rate is at least 1.5 times the male rate, male if the male rate is at least 1.5 times the female rate, shared otherwise. Rates use each sex's own population, with the age structure of both sexes together as the standard. The oldest age band is 70 years and over, so age differences within it are not adjusted. A rate of DALYs is not a rate of cases. The 1.5 cut-off is a choice, so results are also shown at 1.25 and 1.85, and an audit table sets each label beside case figures from US federal sources where one was found; figures not read from the source page itself are marked. The remaining conditions follow a cited public source, and rows whose source gives no figure are marked. The mapping, with the rule that decided each row, is in the project repository.

Two checks show where the categories are close. First, applying the same 1.5 cut-off to all-age DALY totals, with no age or population adjustment, changes six conditions: Alzheimer disease and other dementias and osteoarthritis move from shared to female, and colorectal cancer, chronic obstructive pulmonary disease, haemorrhagic stroke and Parkinson disease move from male to shared. Among conditions not tied to anatomy or pregnancy, the female, male and shared counts are then 19, 27 and 39, compared with 17, 31 and 37 in the main mapping. The comparison is recorded with the mapping and is not used in the tables. Second, sources for ankylosing spondylitis and fibromyalgia include ratios near or below the cut-off; both rows say so and list their sources.

A separate review by an artificial intelligence (AI) assistant proposed no label changes. Its two blind reviewers did not see the labels or any WHO figure; they were given the condition names and the all-age version of the rule. Their start-up context also held project notes, including that a mapping existed, so they were not blind to the aim, and both were the same model, so their agreement with each other is not independent evidence. They agreed with 91 of the 100 labels: six of the nine differences come from age adjustment and three from reviewer estimates that WHO's counts contradict. The review did not recompute the age-standardised ratios.

A secondary measure, **records that mention sex**, reads sex words from each record alone: a paper's title or abstract, an approval's indication text, or a grant's title and, where the source publishes one, its abstract. A paper or an approval counts as mentioning a sex when any female or male word appears. A grant counts as mentioning a sex when its words appear at least once in the title or at least four times in the abstract; it counts for both sexes when female and male words occur within eight words of each other, or when the text says "both sexes" or "both genders". The grant rule adapts a published search filter [@moerman2009]. A word shows that sex was mentioned, not that results were analysed by sex, and it does not say which sex a condition relates to.

### 3.4 Linking and counting

Records are linked to conditions by matching names, synonyms and a published list of added and excluded wordings against indication text, titles and abstracts, with identifiers kept for later code-based linking. EU matching also accepts a medicine whose MeSH therapeutic area has the same name as one of the condition's terms; US matching uses label text only, so the two are not fully comparable. One record can match several conditions and is counted under each.

In approval text, a mention does not count when its own clause negates the use, for example "not indicated for", "limitations of use", or a statement that a product does not prevent a condition. A negation applies to its clause, not to a whole sentence joined by words such as "but" or "however". An approval matched only through negated clauses is left out, unless, for EU medicines, the MeSH area also matches.

Grants are de-duplicated within each source by grant identifier, so a grant paid over several years counts once in totals and once in each year of a yearly count. For NIH the identifier is the core project number. The same grant listed by two sources is not detected. Each grant gets one sex group for the secondary measure: if its yearly records differ, any female and male mentions together make it "both", and a record with a sex word outweighs one without. Approval dates belong to the application or product, not to each indication. NIH amounts are annual fiscal-year awards; most other funders report a whole multi-year commitment, and the two are never added. Amounts are converted to US dollars with one European Central Bank reference-rate date per snapshot.

### 3.5 Matching accuracy

Two samples of matches from the 2026-11 snapshot were checked by two instances of an artificial intelligence (AI) model, not by people. The two graded almost every record the same way (for example 432 of 434 grant records on whether the grant was on topic), but they are the same model, so their agreement does not show that they are right. For drug approvals (60 records in each of the five condition groups), 98 percent of matched records were related to the condition (95 percent interval 97 to 100) and 83 percent were approvals to treat it (78 to 88). Recall, the share of true links that the matching found, was 85 percent for US approvals (76 to 91), 92 percent for EU medicines (85 to 96) and 97 percent for NIH grants (86 to 99).

For grants, a match counts as right when the condition is a central or real part of the funded work, not a passing mention. The NIH sample was drawn by condition group (60 per group); the second sample was drawn by source.

| Grant source | Records checked | Central or a real part, percent (95% interval) | Central subject, percent (95% interval) |
|---|---:|---:|---:|
| NIH | 300 | 71 (64 to 78) | 56 (48 to 63) |
| UK Research and Innovation (UKRI) | 90 | 57 (47 to 67) | 45 (35 to 55) |
| Canadian Institutes of Health Research | 79 | 72 (61 to 81) | 53 (42 to 63) |
| Wellcome | 80 | 74 (64 to 83) | 53 (42 to 63) |
| European Union research database (CORDIS) | 61 | 80 (69 to 88) | 56 (43 to 68) |
| Other 360Giving publishers, COVID-19 left out | 55 | 93 (83 to 97) | 66 (52 to 77) |
| Research Council of Norway | 30 | 100 (89 to 100) | 97 (83 to 99) |

Almost all the errors were passing mentions. Most of the 35 COVID-19 grants sampled from 360Giving publishers other than Wellcome paid for food banks, hardship funds, core costs or keeping a service running, so those grants are shown apart and left out of every grant total. The second check of recall was too small to give a rate for each source. It found some misses, among them Norwegian-language titles that name a listed condition. Grants from Austria and India were not checked, and neither were paper counts. Three search wordings added after the first check and three exclusions added after the second are not reflected in these figures.

Because grant errors are mostly passing mentions, a stricter grant count is given beside the current one: the condition must be named in the title, or in at least two sentences of the abstract or description. In the NIH sample (unweighted), this rule was right in 98 percent of cases (94 to 99), against 76 percent for any mention, and kept 73 percent of the grants that were on topic. Across the six other sources checked, with 360Giving COVID-19 left out, it was right in 97 percent (94 to 99), against 75 percent for any mention, and kept 65 percent. It is not a correction of the current count: the current count includes work that only touches a condition, and the stricter count leaves out some real work.

## 4. Results

<!-- BEGIN:results -->

Snapshot identifier: **2026-11**. Every table below is computed from this snapshot, where each row links to its source or to the query records. "n/c" means not collected. A record that matches several conditions is counted under each, so sums over conditions count condition-record pairs, not unique records.

### Sources in this snapshot

| Source | Status | Records collected | Retrieved (Coordinated Universal Time, UTC) |
|---|---:|---:|---:|
| OpenAlex | collected | 52,480 | 2026-12-31T14:12:35Z |
| openFDA | collected | 11,715 | 2026-12-31T14:53:50Z |
| EMA | collected | 1,960 | 2026-12-31T14:52:43Z |
| NIH RePORTER | collected | 240,265 | 2026-12-31T14:55:39Z |
| UK Research and Innovation | collected | 28,040 | 2026-12-31T15:17:20Z |
| CORDIS (EU) | collected | 7,167 | 2026-12-31T14:59:02Z |
| Wellcome | collected | 7,418 | 2026-12-31T14:53:59Z |
| Gates Foundation | not collected | n/c | n/c |
| 360Giving | partial | 52,128 | 2026-12-31T15:11:17Z |

### Years covered

| Records | Years in the data |
|---|---:|
| Papers (publication year) | 2000 to 2026 |
| US applications (approval year) | 1942 to 2026 |
| EU medicines (authorisation year) | 1995 to 2026 |
| 360Giving grants (start or award year) | 1998 to 2026 |
| CORDIS (EU) grants (start or award year) | 2014 to 2026 |
| NIH RePORTER grants (US fiscal year) | 2022 to 2027 |
| UK Research and Innovation grants (start or award year) | 2006 to 2027 |
| Wellcome grants (start or award year) | 2000 to 2026 |

The snapshot label 2026-11 names the data month; sources were read on the dates above. Tables and figures marked 2022 to 2025 use only those complete years, which every dated source covers; the others state their own range, whose last year can be incomplete. Grant-years count a grant once in each year it is recorded.

### Activity by the sex category of the condition, 2022 to 2025

| Category of condition | Conditions | Papers | Median per condition | US applications | Median per condition | EU medicines | Median per condition | Grant-years | Median per condition | Grant-years, stricter rule | Median per condition |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Female, by anatomy | 8 | 222,351 | 19,824 | 17 | 0 | 8 | 0.5 | 5,789 | 326 | 3,327 | 194 |
| Female-predominant | 17 | 1,064,974 | 23,465 | 74 | 2 | 44 | 0 | 32,012 | 623 | 14,469 | 332 |
| Shared by both sexes | 37 | 3,002,894 | 38,275 | 142 | 2 | 84 | 0 | 103,232 | 1,253 | 61,049 | 577 |
| Male-predominant | 31 | 1,183,078 | 22,541 | 136 | 2 | 52 | 0 | 40,085 | 522 | 19,793 | 341 |
| Male, by anatomy | 5 | 90,198 | 8,315 | 20 | 0 | 21 | 0 | 3,290 | 80 | 2,260 | 25 |

Sums count condition-record pairs, so a large condition can dominate a group; the median is the middle condition. Pre-eclampsia and postpartum haemorrhage are left out because maternal conditions already contains them.

![Median records per condition, by sex group, 2022 to 2025, snapshot 2026-11](figures/sex_groups.svg)

**Other cut-offs.** The groups decided by a rate change when the cut-off moves from 1.5, or when it is applied to rates for the US instead of worldwide rates (no US rate is available for malaria, which keeps its worldwide group). Medians per condition, 2022 to 2025:

| Cut-off and group | Conditions | Papers, median | US applications, median | Grant-years, median |
|---|---:|---:|---:|---:|
| 1.25: Female-predominant | 22 | 24,734 | 2 | 522 |
| 1.25: Shared by both sexes | 21 | 19,498 | 0 | 633 |
| 1.25: Male-predominant | 42 | 40,636 | 4 | 1,253 |
| 1.5: Female-predominant | 17 | 23,465 | 2 | 623 |
| 1.5: Shared by both sexes | 37 | 38,275 | 2 | 1,253 |
| 1.5: Male-predominant | 31 | 22,541 | 2 | 522 |
| 1.85: Female-predominant | 11 | 19,646 | 1 | 422 |
| 1.85: Shared by both sexes | 52 | 40,148 | 2 | 1,253 |
| 1.85: Male-predominant | 22 | 21,889 | 2.5 | 480 |
| 1.5, US rates: Female-predominant | 15 | 21,774 | 2 | 623 |
| 1.5, US rates: Shared by both sexes | 39 | 38,275 | 2 | 999 |
| 1.5, US rates: Male-predominant | 31 | 22,541 | 2 | 633 |

### Grants by source and type of funder, 2022 to 2025

| Source | Type of funder | Grant-years | NIH annual awards, US dollars | Multi-year commitments, US dollars |
|---|---:|---:|---:|---:|
| NIH RePORTER | government | 167,588 | 112,789,824,561 | not applicable |
| UK Research and Innovation | government | 7,872 | not applicable | 4,894,350,049 |
| CORDIS (EU) | government | 2,458 | not applicable | 6,331,915,725 |
| Wellcome | philanthropic | 980 | not applicable | 2,350,385,552 |
| 360Giving | government | 2,955 | not applicable | 178,148,474 |
| 360Giving | philanthropic | 2,555 | not applicable | 172,612,103 |

The two amount columns are different measures and are not added: NIH reports the money awarded for each fiscal year, and the other sources report a whole commitment, placed in its start or award year. A grant that matches several conditions is counted, with its full amount, under each, so amounts are not unique spending. Grants without a published amount are in the count and not in the amounts. Pre-eclampsia and postpartum haemorrhage are left out because maternal conditions already contains them.

Shown apart and not in any grant figure in this paper: 34,133 COVID-19 grants from 360Giving publishers other than Wellcome (all years, 1.29 billion US dollars of commitments). Most of those checked paid for relief and running services rather than work on the disease (section 3.5).

### Records that mention sex

| Record type | Years | Female only | Male only | Both | No sex term |
|---|---:|---:|---:|---:|---:|
| Papers (sex terms in title or abstract) | 2000 to 2026 | 1,754,410 | 1,238,578 | 1,066,795 | 15,367,271 |
| US applications (indication text) | 1942 to 2026 | 37 | 3 | 29 | 1,846 |
| EU medicines (indication text) | 1995 to 2026 | 11 | 0 | 29 | 970 |
| Grants (title and abstract where read) | 1998 to 2027 | 3,363 | 605 | 5,053 | 131,982 |

Condition-record pairs for 85 conditions. The 15 conditions tied to female or male anatomy or pregnancy are left out, because sex words add little there. A word shows that sex was mentioned, not that results were analysed by sex.

![Sex terms named on records, snapshot 2026-11](figures/sex_terms.svg)

### Cancers by type, 2022 to 2025

| Cancer type | Category | Papers | US applications | EU medicines | Grant-years |
|---|---:|---:|---:|---:|---:|
| Breast cancer | Female-predominant | 196,393 | 25 | 10 | 6,676 | 4,698 |
| Trachea, bronchus and lung cancer | Male-predominant | 141,067 | 34 | 12 | 4,027 | 2,723 |
| Colorectal cancer | Male-predominant | 109,623 | 7 | 3 | 2,973 | 1,599 |
| Brain and nervous system cancer | Shared by both sexes | 86,306 | 9 | 3 | 3,754 | 2,844 |
| Leukaemia | Shared by both sexes | 81,827 | 22 | 13 | 3,709 | 1,986 |
| Liver cancer | Male-predominant | 71,573 | 4 | 1 | 2,122 | 854 |
| Prostate cancer | Male, by anatomy | 66,837 | 19 | 21 | 2,999 | 2,163 |
| Cutaneous melanoma | Shared by both sexes | 49,700 | 6 | 1 | 2,584 | 1,403 |
| Pancreatic cancer | Shared by both sexes | 44,157 | 4 | 0 | 2,632 | 2,028 |
| Non-Hodgkin lymphoma | Male-predominant | 42,020 | 19 | 9 | 1,036 | 578 |
| Stomach cancer | Male-predominant | 40,247 | 7 | 5 | 469 | 256 |
| Cervical cancer | Female, by anatomy | 39,198 | 4 | 2 | 975 | 635 |
| Ovarian cancer | Female, by anatomy | 36,778 | 12 | 4 | 1,504 | 984 |
| Bladder cancer | Male-predominant | 28,503 | 6 | 2 | 647 | 452 |
| Kidney cancer | Male-predominant | 28,116 | 5 | 3 | 733 | 407 |
| Multiple myeloma | Shared by both sexes | 27,442 | 19 | 9 | 813 | 364 |
| Thyroid cancer | Female-predominant | 23,465 | 3 | 0 | 276 | 187 |
| Lip and oral cavity cancer | Male-predominant | 22,063 | 0 | 0 | 522 | 341 |
| Esophageal cancer | Male-predominant | 21,715 | 4 | 3 | 327 | 160 |
| Uterine corpus (endometrial) cancer | Female, by anatomy | 18,092 | 1 | 0 | 296 | 133 |
| Gallbladder and biliary tract cancer | Shared by both sexes | 16,918 | 4 | 3 | 190 | 97 |
| Non-melanoma skin cancer | Male-predominant | 11,729 | 2 | 0 | 257 | 88 |
| Nasopharyngeal cancer | Male-predominant | 7,167 | 2 | 2 | 96 | 16 |
| Hodgkin lymphoma | Male-predominant | 6,611 | 2 | 0 | 166 | 54 |
| Oropharyngeal, hypopharyngeal and other pharyngeal cancer | Male-predominant | 6,333 | 0 | 0 | 219 | 127 |
| Mesothelioma | Male-predominant | 5,392 | 5 | 0 | 170 | 73 |
| Testicular cancer | Male, by anatomy | 4,647 | 0 | 0 | 80 | 17 |
| Laryngeal cancer | Male-predominant | 3,874 | 0 | 0 | 15 | 4 |
| Vulvar cancer | Female, by anatomy | 1,975 | 0 | 0 | 5 | 0 |
| Penile cancer | Male, by anatomy | 1,754 | 0 | 0 | 25 | 6 |

### Countries

**Author affiliation country, papers, 2000 to 2026.** The 15 countries with the most records:

| Country | Condition-paper pairs | Percent of pairs |
|---|---:|---:|
| United States | 4,630,000 | 22.3% |
| China | 2,121,396 | 10.2% |
| United Kingdom | 1,263,603 | 6.1% |
| India | 949,525 | 4.6% |
| Japan | 820,191 | 4.0% |
| Germany | 815,314 | 3.9% |
| Italy | 763,119 | 3.7% |
| Canada | 647,940 | 3.1% |
| France | 567,406 | 2.7% |
| Spain | 523,229 | 2.5% |
| Australia | 521,419 | 2.5% |
| Brazil | 505,582 | 2.4% |
| South Korea | 437,014 | 2.1% |
| Indonesia | 416,057 | 2.0% |
| Netherlands | 406,770 | 2.0% |
| No country recorded | 3,963,364 | 19.1% |

A record counts once for each country it lists, so percentages of the 20,744,667 pairs can add to more than 100. Pre-eclampsia and postpartum haemorrhage are left out because maternal conditions already contains them.

![Author affiliation country, papers, 2000 to 2026, snapshot 2026-11](figures/papers_by_country.svg)

![Author affiliation country, papers, 2000 to 2026, world map, snapshot 2026-11](figures/papers_by_country_map.svg)

**Grant recipient country, grants, 1998 to 2027.** The 15 countries with the most records:

| Country | Condition-grant pairs | Percent of pairs |
|---|---:|---:|
| United States | 86,005 | 58.4% |
| United Kingdom | 8,133 | 5.5% |
| Germany | 861 | 0.6% |
| Spain | 859 | 0.6% |
| Netherlands | 733 | 0.5% |
| France | 675 | 0.5% |
| Italy | 596 | 0.4% |
| Ireland | 413 | 0.3% |
| South Africa | 402 | 0.3% |
| Sweden | 347 | 0.2% |
| Belgium | 326 | 0.2% |
| Israel | 301 | 0.2% |
| Switzerland | 294 | 0.2% |
| Denmark | 265 | 0.2% |
| Kenya | 179 | 0.1% |
| No country recorded | 44,631 | 30.3% |

A record counts once for each country it lists, so percentages of the 147,206 pairs can add to more than 100. Years differ by funder; see Years covered. Pre-eclampsia and postpartum haemorrhage are left out because maternal conditions already contains them.

![Grant recipient country, grants, 1998 to 2027, snapshot 2026-11](figures/grants_by_country.svg)

![Grant recipient country, grants, 1998 to 2027, world map, snapshot 2026-11](figures/grants_by_country_map.svg)

On the grant map, white means none in the funders collected. Of the condition-grant pairs, 58.4% have a recipient in the US, 30.3% have no recipient country recorded and 5.5% have a recipient in the United Kingdom.

The United Kingdom figure is low for a reason in the records: UK Research and Innovation, its main public research funder, publishes no recipient country for any of its 28,040 matched rows. Those awards are in the share with no recipient country, so the United Kingdom figure counts only awards from other funders.

| Approval jurisdiction | Years | Condition-product pairs |
|---|---:|---:|
| EU and European Economic Area (EEA) | 1995 to 2026 | 1,100 |
| United States | 1942 to 2026 | 2,068 |

Pre-eclampsia and postpartum haemorrhage are left out because maternal conditions already contains them.

![Conditions with the most papers, 2000 to 2026, snapshot 2026-11](figures/papers_by_condition.svg)

![Conditions with the most grants, 1998 to 2027, snapshot 2026-11](figures/grants_by_condition.svg)

![Conditions with the most US applications, 1942 to 2026, snapshot 2026-11](figures/approvals_by_condition.svg)

### Completeness

| Measure | Source | Years of matched records | Count | Out of | Percent |
|---|---:|---:|---:|---:|---:|
| condition-paper pairs with a sex term in title or abstract | OpenAlex | 2000 to 2026 | 4,701,325 | 20,886,215 | 22.5 |
| condition-paper pairs with a sex-analysis phrase | OpenAlex | 2000 to 2026 | 138,763 | 20,886,215 | 0.7 |
| condition-paper pairs with no affiliation country | OpenAlex | 2000 to 2026 | 3,989,068 | 20,886,215 | 19.1 |
| NDA and BLA approvals mapped to a listed condition | openFDA | 1942 to 2026 | 1,377 | 5,880 | 23.4 |
| human medicines mapped to a listed condition | EMA | 1995 to 2026 | 1,429 | 2,376 | 60.1 |
| mapped indications that name a sex | openFDA | 1942 to 2026 | 104 | 2,076 | 5.0 |
| mapped indications that name a sex | EMA | 1995 to 2026 | 77 | 1,100 | 7.0 |
| award rows with a sex term in the title or abstract | NIH RePORTER | 2022 to 2027 | 27,762 | 240,265 | 11.6 |
| grant rows with a recipient country | NIH RePORTER | 2022 to 2027 | 240,265 | 240,265 | 100.0 |
| grant rows with an amount | NIH RePORTER | 2022 to 2027 | 207,081 | 240,265 | 86.2 |
| award rows with a sex term in the title or abstract | UK Research and Innovation | 2006 to 2027 | 1,496 | 28,040 | 5.3 |
| grant rows with a recipient country | UK Research and Innovation | 2006 to 2027 | 0 | 28,040 | 0.0 |
| grant rows with an amount | UK Research and Innovation | 2006 to 2027 | 20,693 | 28,040 | 73.8 |
| award rows with a sex term in the title or abstract | CORDIS (EU) | 2014 to 2026 | 218 | 7,167 | 3.0 |
| grant rows with a recipient country | CORDIS (EU) | 2014 to 2026 | 7,167 | 7,167 | 100.0 |
| grant rows with an amount | CORDIS (EU) | 2014 to 2026 | 7,167 | 7,167 | 100.0 |
| award rows with a sex term in the title or abstract | Wellcome | 2000 to 2026 | 256 | 7,418 | 3.5 |
| grant rows with a recipient country | Wellcome | 2000 to 2026 | 7,418 | 7,418 | 100.0 |
| grant rows with an amount | Wellcome | 2000 to 2026 | 7,418 | 7,418 | 100.0 |
| award rows with a sex term in the title or abstract | 360Giving | 1998 to 2026 | 934 | 52,128 | 1.8 |
| grant rows with a recipient country | 360Giving | 1998 to 2026 | 14,452 | 52,128 | 27.7 |
| grant rows with an amount | 360Giving | 1998 to 2026 | 52,128 | 52,128 | 100.0 |

The share of grants carrying a disease code is not measured: each collector retrieves only records that match a condition, so the total number of grants is not known. Counts of pairs or rows in this table include pre-eclampsia and postpartum haemorrhage as well as maternal conditions, because the file does not separate them.

In 42 queries, NIH RePORTER returned fewer distinct projects than the total it stated: 92 of 73,727 results were not retrieved.

<!-- END:results -->

<!-- BEGIN:claims -->

### Comparing conditions that affect women with conditions that affect men

Snapshot 2026-11, repository commit `3ff9b30`.

A common remark is that diseases of women receive less funding and less research, and so have fewer drugs. We compare what the records show for less funding, less research and fewer drugs. We report multiples with their uncertainty and make no statement about why.

#### Measures

*Burden* is the number of DALYs a condition causes, taken from the WHO Global Health Estimates for 2023. Each activity is divided by burden. Funding is the annual value of NIH awards, fiscal years 2023 to 2025. Research is the number of papers a year, 2019 to 2023. Drugs are new drug and biologics applications approved by the FDA and still marketed, centrally authorised medicines in the EU, and the distinct active ingredients each set contains (salt forms and biosimilar name suffixes removed). Generics are not counted in either; biosimilars are counted in both. The EMA file has no field for hybrid medicines, so any are counted. NIH and FDA figures are divided by US DALYs, EU figures by the DALYs of the 27 European Union member states (EU-27) and papers by global DALYs.

#### Which conditions count

"Diseases of women" can mean several sets, so each is reported. **A**: conditions of the sex organs and pregnancy, female against male. **B**: A with breast cancer added to the female side. **C**: conditions whose burden rate is higher in one sex under the atlas mapping rule, breast cancer excluded. **D**: A, B and C together. Endometriosis, uterine fibroids and polycystic ovary syndrome have no burden figure of their own, so they are in none of the per-burden comparisons.

The mapping places 8 conditions under female anatomy, 5 under male anatomy, 16 as female-predominant besides breast cancer, 31 as male-predominant and 37 as shared. Pre-eclampsia and postpartum haemorrhage are not counted separately, because maternal conditions contains them. Only conditions with a burden figure enter the comparisons.

#### How each comparison is made

A *multiple* is the female figure divided by the male figure: below 1 means less on the female side. The *median* multiple compares the middle condition of each group; the *pooled* multiple compares group total activity over group total DALYs. The interval in brackets is a 95 percent bootstrap interval (conditions redrawn with replacement within each side, 10,000 draws). The *p value* is the share of 10,000 random relabellings of the same conditions that give a multiple at least as far from 1. An interval that includes 1, or a large p value, means these conditions do not show a difference in either direction; it does not show that the two sides are equal.

#### Results

Of 44 median and pooled multiples in the main comparison that have a limited interval, 0 differ from random labelling at the 5 percent level; about 2 would be expected to by chance alone.

Median multiple (95 percent interval):

| Measure | A. Sex organs and pregnancy | B. The same, plus breast cancer | C. Conditions more common in one sex | D. All female-linked against all male-linked |
|---|---|---|---|---|
| NIH award dollars a year | 1.41 (0.28 to 20.83); 4 and 3 conditions | 1.30 (0.28 to 11.56); 5 and 3 conditions | 1.27 (0.12 to 3.77); 9 and 28 conditions | 2.05 (0.67 to 3.90); 14 and 31 conditions |
| Papers a year, 2019 to 2023 | 0.67 (0.39 to 1.81); 4 and 3 conditions | 0.72 (0.39 to 1.82); 5 and 3 conditions | 1.52 (0.14 to 5.89); 9 and 28 conditions | 1.67 (0.85 to 3.25); 14 and 31 conditions |
| FDA applications, all years | 0.99 (0.31 to 1.89); 4 and 3 conditions | 0.87 (0.34 to 1.89); 5 and 3 conditions | 0.84 (0.35 to 16.06); 9 and 28 conditions | 1.48 (0.39 to 7.34); 14 and 31 conditions |
| FDA applications, 2015 to 2025 | too uncertain to compare (4 and 3 conditions) | too uncertain to compare (5 and 3 conditions) | 0.85 (0.13 to 20.96); 9 and 28 conditions | 1.57 (0.40 to 13.60); 14 and 31 conditions |
| Distinct active ingredients, FDA | 0.63 (0.20 to 2.15); 4 and 3 conditions | 0.61 (0.20 to 1.69); 5 and 3 conditions | 0.74 (0.22 to 14.14); 9 and 28 conditions | 1.10 (0.35 to 6.24); 14 and 31 conditions |
| EU medicines | too uncertain to compare (4 and 3 conditions) | too uncertain to compare (5 and 3 conditions) | 0.22 (0.00 to 16.69); 9 and 28 conditions | 0.68 (0.10 to 12.86); 14 and 31 conditions |
| Distinct active ingredients, EU | too uncertain to compare (4 and 3 conditions) | too uncertain to compare (5 and 3 conditions) | 0.22 (0.00 to 18.68); 9 and 28 conditions | 0.75 (0.10 to 9.30); 14 and 31 conditions |

Pooled multiple (95 percent interval):

| Measure | A. Sex organs and pregnancy | B. The same, plus breast cancer | C. Conditions more common in one sex | D. All female-linked against all male-linked |
|---|---|---|---|---|
| NIH award dollars a year | 1.67 (0.54 to 6.92); 4 and 3 conditions | 1.50 (0.76 to 4.79); 5 and 3 conditions | 1.11 (0.27 to 3.00); 9 and 28 conditions | 1.49 (0.54 to 3.75); 14 and 31 conditions |
| Papers a year, 2019 to 2023 | 0.66 (0.46 to 1.45); 4 and 3 conditions | 0.84 (0.52 to 1.86); 5 and 3 conditions | 1.43 (0.46 to 3.23); 9 and 28 conditions | 1.72 (0.71 to 3.53); 14 and 31 conditions |
| FDA applications, all years | 0.83 (0.38 to 1.44); 4 and 3 conditions | 0.84 (0.48 to 1.23); 5 and 3 conditions | 1.17 (0.41 to 4.08); 9 and 28 conditions | 1.42 (0.55 to 4.24); 14 and 31 conditions |
| FDA applications, 2015 to 2025 | too uncertain to compare (4 and 3 conditions) | too uncertain to compare (5 and 3 conditions) | 0.88 (0.24 to 3.61); 9 and 28 conditions | 1.29 (0.41 to 4.55); 14 and 31 conditions |
| Distinct active ingredients, FDA | 0.96 (0.31 to 1.61); 4 and 3 conditions | 0.97 (0.33 to 1.36); 5 and 3 conditions | 1.01 (0.36 to 3.50); 9 and 28 conditions | 1.26 (0.50 to 3.71); 14 and 31 conditions |
| EU medicines | too uncertain to compare (4 and 3 conditions) | too uncertain to compare (5 and 3 conditions) | 0.67 (0.12 to 3.14); 9 and 28 conditions | 1.01 (0.29 to 3.53); 14 and 31 conditions |
| Distinct active ingredients, EU | too uncertain to compare (4 and 3 conditions) | too uncertain to compare (5 and 3 conditions) | 0.55 (0.12 to 2.42); 9 and 28 conditions | 0.86 (0.27 to 2.90); 14 and 31 conditions |

The result changes with whose burden is used. The same medians with the other burden region (global in place of US and EU, US in place of global):

| Measure | A. Sex organs and pregnancy | B. The same, plus breast cancer | C. Conditions more common in one sex | D. All female-linked against all male-linked |
|---|---|---|---|---|
| NIH award dollars a year | 0.39 (0.28 to 3.96); 4 and 3 conditions | 0.45 (0.28 to 4.64); 5 and 3 conditions | 0.97 (0.07 to 3.23); 9 and 28 conditions | 1.18 (0.62 to 2.65); 14 and 31 conditions |
| Papers a year, 2019 to 2023 | 1.81 (0.56 to 16.23); 4 and 3 conditions | 1.77 (0.60 to 16.23); 5 and 3 conditions | 1.33 (0.19 to 3.40); 9 and 28 conditions | 1.55 (0.81 to 3.18); 14 and 31 conditions |
| FDA applications, all years | 0.27 (0.08 to 1.26); 4 and 3 conditions | 0.43 (0.08 to 1.13); 5 and 3 conditions | 1.19 (0.24 to 37.92); 9 and 28 conditions | 1.06 (0.37 to 8.09); 14 and 31 conditions |
| FDA applications, 2015 to 2025 | too uncertain to compare (4 and 3 conditions) | too uncertain to compare (5 and 3 conditions) | 1.13 (0.08 to 52.99); 9 and 28 conditions | 1.45 (0.29 to 22.57); 14 and 31 conditions |
| Distinct active ingredients, FDA | 0.47 (0.05 to 0.99); 4 and 3 conditions | 0.64 (0.06 to 0.98); 5 and 3 conditions | 0.74 (0.21 to 33.17); 9 and 28 conditions | 0.66 (0.26 to 7.99); 14 and 31 conditions |
| EU medicines | too uncertain to compare (4 and 3 conditions) | too uncertain to compare (5 and 3 conditions) | 0.25 (0.00 to 61.88); 9 and 28 conditions | 1.52 (0.05 to 20.39); 14 and 31 conditions |
| Distinct active ingredients, EU | too uncertain to compare (4 and 3 conditions) | too uncertain to compare (5 and 3 conditions) | 0.23 (0.00 to 47.28); 9 and 28 conditions | 1.16 (0.04 to 16.54); 14 and 31 conditions |

Totals before dividing by burden (female side / male side):

| Measure | A. Sex organs and pregnancy | B. The same, plus breast cancer | C. Conditions more common in one sex | D. All female-linked against all male-linked |
|---|---|---|---|---|
| Conditions (female / male) | 8 / 5 | 9 / 5 | 16 / 31 | 25 / 36 |
| NIH award dollars a year | $0.82 billion / $0.47 billion | $1.66 billion / $0.47 billion | $2.94 billion / $5.56 billion | $4.59 billion / $6.03 billion |
| Papers a year, 2019 to 2023 | 47,821 / 21,128 | 91,359 / 21,128 | 181,724 / 267,485 | 273,083 / 288,613 |
| FDA applications, all years | 71 / 82 | 158 / 82 | 333 / 614 | 491 / 696 |
| FDA applications, 2015 to 2025 | 35 / 35 | 84 / 35 | 112 / 279 | 196 / 314 |
| Distinct active ingredients, FDA | 50 / 43 | 102 / 43 | 200 / 411 | 302 / 454 |
| EU medicines | 47 / 43 | 98 / 43 | 140 / 334 | 238 / 377 |
| Distinct active ingredients, EU | 39 / 25 | 69 / 25 | 80 / 251 | 149 / 276 |

#### Do research funding and drugs go together?

Across 80 conditions, those with more NIH money also have more FDA applications (rank correlation 0.57, where 1 means the same ordering). This is an association. These records cannot show that less funding leads to fewer drugs.

#### Countries

For the middle condition, the US accounts for 21% of author-country entries and 5% of DALYs. Countries that each supply under 1 percent of a condition's papers hold 40% of its DALYs. The author country is unknown for 15%.

#### Limits

- Records are matched to conditions by words, which misses some and includes passing mentions.
- A whole NIH award is credited to every condition it mentions, and in a check by an AI model about 3 in 10 matched NIH grants only mention the condition in passing (section 3.5). Mirin (2021) used the NIH's own spending categories and reported that in 25 of 34 sex-dominant diseases, a female-dominant one was funded below what its burden predicts or a male-dominant one above it [@mirin2021].
- Burden is measured in DALYs only, from all-age counts. Deaths are not analysed.
- Conditions with good treatments have fewer DALYs, which raises their drugs per DALY. These data cannot separate that.
- FDA dates are an application's first approval, not the date a use was added.
- Conditions without their own burden figure, among them several female-skewed ones, are left out.
- Menopause, contraception and infertility are not in the condition list.
- Group A compares very few conditions, and so does B on the male side. With fewer than five conditions on a side, read a multiple as a description of those conditions only.

<!-- END:claims -->

## 5. Missing data and ascertainment

- **Reporting lags:** recent months are undercounted while sources catch up; NIH disease category tables are published about a year behind.
- **Language and region:** coverage of non-English and non-Western records is uneven. Approval data cover the US and the EU central procedure only, and the grant tables here cover no Japanese, Chinese, Indian, Canadian or Australian funder. Indian, Canadian, Norwegian and Austrian records are in the country table only.
- **Funding disclosure:** government funders disclose more than philanthropic funders, and no open, machine-readable source of company grants is collected, so private funding is absent from this version.
- **Sex fields:** most records carry no structured sex field. They are reported as having no sex term rather than assigned one.
- **Text matching:** matching can miss records that use other wording and can include records that mention a condition in passing.
- **Vaccines and cell therapies:** Drugs@FDA omits most products regulated by the FDA Center for Biologics Evaluation and Research.

## 6. Discussion

### 6.1 What the comparisons show

The comparisons in section 4 were set up to examine a common remark: that diseases of women receive less funding and less research, and so have fewer drugs. In these records the answer is not a single number. In the main comparisons of research, funding and drugs, per unit of burden, the multiples fall on both sides of 1, every interval includes 1, and none of the 44 median and pooled multiples with a limited interval differs from random relabelling at the 5 percent level. The intervals are wide. For example, the median multiple for NIH award dollars in group A (sex organs and pregnancy) is 1.41, with an interval of 0.28 to 20.83. These records therefore do not show less or more on the female side, and they do not show that the two sides are equal.

### 6.2 How the choices change the figures

Three choices move the figures.

**Which conditions count as diseases of women.** Before dividing by burden, group A has 71 FDA applications on the female side and 82 on the male side. Adding breast cancer alone (group B) gives 158 and 82. Under the widest definition (group D), NIH award dollars are $4.59 billion a year on the female side and $6.03 billion on the male side, and FDA applications are 491 and 696, over 25 female-linked and 36 male-linked conditions. Per unit of burden, the point estimates for group D are above 1 for both measures, with intervals that include 1. A raw total and a multiple per burden answer different questions, and both are reported.

**Whose burden is used.** In the main comparison, NIH awards and FDA approvals are divided by US burden (EU medicines by EU burden). Dividing by global burden instead moves the group A median multiple from 1.41 to 0.39 for NIH award dollars, from 0.99 to 0.27 for FDA applications and from 0.63 to 0.47 for distinct active ingredients. Six of the group A and B intervals on global burden lie entirely below 1: the two median intervals for distinct active ingredients, shown in the table in section 4, and four pooled intervals that are not shown there. None of the six passes the relabelling test (p values 0.14 to 0.26), and they compare four or five female-side conditions with three male-side ones. They are read here as a reason to report both burden regions, not as evidence of a general difference. For publications the main comparison uses global burden; with US burden instead, the group A median moves from 0.67 to 1.81.

**What is counted.** One drug can have several applications, and the group A median for FDA approvals is 0.99 counting applications and 0.63 counting distinct active ingredients. For grants, the stricter matching rule keeps between 45 and 69 percent of grant-years in 2022 to 2025, depending on the group of conditions, so the rule for when a grant is about a condition can change how groups compare.

### 6.3 Research publications

Publications are compared as papers a year from 2019 to 2023, per unit of global burden. The median multiple is 0.67 (95 percent interval 0.39 to 1.81) for group A and 1.67 (0.85 to 3.25) for group D. Every interval in the main comparison includes 1, and none of the multiples differs from random relabelling. Before dividing by burden, group A has 47,821 papers a year on the female side and 21,128 on the male side, and group D has 273,083 and 288,613. As with funding and drugs, these records do not show less or more research on the female side.

### 6.4 Relation to earlier work

Using the NIH's own spending categories, Mirin reported that in 25 of 34 sex-dominant diseases, a female-dominant condition was funded below the level fitted from burden or a male-dominant one above it [@mirin2021]. This atlas matches award text to conditions by words and credits each award in full to every condition it names, so its funding multiples are not a replication of that analysis and neither confirm nor refute it.

Zaaijer and Groen reported about 1.5 times as many approvals for female-predominant indications as for male-predominant ones from 2015 to 2023 [@zaaijer2026]. The closest comparison here (group C, which leaves breast cancer out) counts 112 applications over 16 female-skewed conditions and 279 over 31 male-skewed ones for 2015 to 2025. Per unit of burden the median multiple is 0.85, with an interval of 0.13 to 20.96, which is too wide to agree or disagree with a ratio of 1.5. The two studies differ in what they count, which indications they include and how they group them.

### 6.5 What the counts measure

A count in this atlas is a record that names a condition. In checks by an AI model, 83 percent of matched drug approvals were approvals to treat the condition. For grants, the condition was a central or real part of the funded work in 71 percent of matched NIH grants, and in 57 to 100 percent across the sources checked (section 3.5). No person has checked these matches. Publication counts and grants from Austria and India were not checked. A record that names a sex is also not a record that analyses results by sex: in publications, 22.5 percent of condition-paper pairs have a sex word in the title or abstract and 0.7 percent have a phrase about sex analysis.

Coverage limits what the country figures can show. 19.1 percent of condition-paper pairs and 30.3 percent of condition-grant pairs have no recorded country. The grant figures reflect the funders whose records are collected, so a country with few or no grants here may fund research that the atlas does not read.

### 6.6 What would narrow the uncertainty

The uncertainty comes partly from the number of conditions, which more months of data will not change: group A compares only a handful. Other limits can be reduced. These include a check of sampled matches by people; grant sources from more countries and from private funders; approvals from more regulators; the date each new use of a drug was approved, rather than the date of the first approval; and burden figures for conditions that have none of their own, including endometriosis, uterine fibroids and polycystic ovary syndrome. Conditions outside the list, including menopause, contraception and infertility, are not counted at all.

## 7. Conclusion

This atlas places publications, drug approvals and research grants for 100 conditions on one condition list, keeps cancers by type, and states which fields are missing. For research, funding and drugs, the records in this snapshot do not support a general statement in either direction about conditions that affect women compared with conditions that affect men. What the figures show depends on which conditions are included, whose burden they are divided by and what is counted, and the intervals are wide. The atlas is intended to make those choices visible, so that a reader can see which of them a given statement rests on. It reports what public records contain and does not estimate why.

## 8. Reproducibility

Each monthly snapshot is kept in the [project repository](https://github.com/pikulsomesh/sex-stratified-biomedical-activity-atlas) with the aggregate tables, their Secure Hash Algorithm 256-bit (SHA-256) checksums and, for each source, the query links (keys removed), retrieval times, response checksums and license note. The collection scripts and the monthly schedule are in the same repository. Record-level files are kept for a limited time and are not published.

## 9. Statements

- **Data availability:** aggregate tables, code and the condition mapping are in the [project repository](https://github.com/pikulsomesh/sex-stratified-biomedical-activity-atlas). WHO figures are shown on the website under their own terms and are not included.
- **Funding:** this research did not receive any specific grant from funding agencies in the public, commercial, or not-for-profit sectors.
- **Competing interests:** the author declares no competing interests.
- **Use of AI:** AI tools were used to collect and analyze the data, write code, and draft the manuscript; all materials were reviewed and authorized by the author.

## References

References are in [`references.bib`](references.bib) and [`references_search.bib`](references_search.bib).

## Appendix: all conditions

<!-- BEGIN:appendix -->

All 100 conditions, 2022 to 2025, snapshot 2026-11. "n/c" means not collected. Grant-years count a grant once in each year it is recorded, for all funders collected; NIH grant-years are the part from NIH RePORTER. A zero means that no record matched the condition's terms, not that none exists. Conditions marked * are also contained in maternal conditions.

| Condition | Category | Papers | US applications | EU medicines | Grant-years | Grant-years, stricter rule | NIH grant-years |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cervical cancer | Female, by anatomy | 39,198 | 4 | 2 | 975 | 635 | 934 |
| Endometriosis | Female, by anatomy | 18,716 | 0 | 1 | 356 | 255 | 302 |
| Maternal conditions | Female, by anatomy | 78,502 | 0 | 0 | 2,249 | 1,094 | 2,144 |
| Ovarian cancer | Female, by anatomy | 36,778 | 12 | 4 | 1,504 | 984 | 1,405 |
| Polycystic ovary syndrome (polyendocrine metabolic ovarian syndrome) | Female, by anatomy | 20,931 | 0 | 0 | 226 | 114 | 206 |
| Postpartum haemorrhage \* | Female, by anatomy | 8,962 | 0 | 0 | 85 | 43 | 83 |
| Pre-eclampsia \* | Female, by anatomy | 27,415 | 0 | 0 | 807 | 372 | 767 |
| Uterine corpus (endometrial) cancer | Female, by anatomy | 18,092 | 1 | 0 | 296 | 133 | 284 |
| Uterine fibroids | Female, by anatomy | 8,159 | 0 | 1 | 178 | 112 | 169 |
| Vulvar cancer | Female, by anatomy | 1,975 | 0 | 0 | 5 | 0 | 5 |
| Anxiety disorders | Female-predominant | 285,028 | 2 | 0 | 7,465 | 2,628 | 5,992 |
| Back and neck pain | Female-predominant | 45,702 | 0 | 0 | 718 | 332 | 659 |
| Breast cancer | Female-predominant | 196,393 | 25 | 10 | 6,676 | 4,698 | 6,250 |
| Depressive disorders | Female-predominant | 280,932 | 9 | 0 | 9,603 | 3,696 | 8,550 |
| Eating disorders | Female-predominant | 21,774 | 1 | 0 | 623 | 333 | 521 |
| Fibromyalgia | Female-predominant | 6,713 | 1 | 0 | 252 | 70 | 211 |
| Hashimoto (autoimmune) thyroiditis | Female-predominant | 5,026 | 0 | 0 | 12 | 6 | 9 |
| Iron-deficiency anaemia | Female-predominant | 8,892 | 0 | 0 | 107 | 21 | 101 |
| Migraine | Female-predominant | 19,646 | 5 | 4 | 422 | 226 | 393 |
| Multiple sclerosis | Female-predominant | 36,738 | 4 | 2 | 1,873 | 531 | 1,666 |
| Osteoporosis | Female-predominant | 42,151 | 9 | 19 | 1,344 | 568 | 1,253 |
| Primary biliary cholangitis | Female-predominant | 3,083 | 2 | 2 | 37 | 8 | 32 |
| Rheumatoid arthritis | Female-predominant | 42,304 | 12 | 5 | 1,130 | 369 | 1,024 |
| Sjogren syndrome | Female-predominant | 7,898 | 0 | 0 | 157 | 77 | 152 |
| Systemic lupus erythematosus | Female-predominant | 28,425 | 1 | 2 | 984 | 532 | 965 |
| Systemic sclerosis | Female-predominant | 10,804 | 0 | 0 | 333 | 187 | 323 |
| Thyroid cancer | Female-predominant | 23,465 | 3 | 0 | 276 | 187 | 270 |
| Acute viral hepatitis | Shared by both sexes | 24,708 | 1 | 0 | 633 | 249 | 610 |
| Alzheimer disease and other dementias | Shared by both sexes | 166,416 | 5 | 3 | 16,323 | 11,775 | 13,977 |
| Asthma | Shared by both sexes | 64,889 | 3 | 3 | 3,006 | 1,730 | 2,825 |
| Bipolar disorder | Shared by both sexes | 19,498 | 4 | 0 | 778 | 241 | 696 |
| Birth asphyxia and birth trauma | Shared by both sexes | 6,982 | 0 | 0 | 255 | 103 | 218 |
| Brain and nervous system cancer | Shared by both sexes | 86,306 | 9 | 3 | 3,754 | 2,844 | 3,423 |
| Chronic kidney disease | Shared by both sexes | 113,739 | 5 | 4 | 3,395 | 2,101 | 3,295 |
| Congenital heart anomalies | Shared by both sexes | 31,335 | 0 | 0 | 999 | 455 | 965 |
| COVID-19 | Shared by both sexes | 1,018,501 | 5 | 8 | 11,951 | 5,834 | 10,014 |
| Cutaneous melanoma | Shared by both sexes | 49,700 | 6 | 1 | 2,584 | 1,403 | 2,469 |
| Diabetes mellitus | Shared by both sexes | 472,804 | 20 | 22 | 16,013 | 7,759 | 15,060 |
| Diarrhoeal diseases | Shared by both sexes | 64,208 | 2 | 0 | 1,476 | 577 | 1,341 |
| Edentulism (tooth loss) | Shared by both sexes | 14,088 | 0 | 0 | 225 | 34 | 217 |
| Epilepsy | Shared by both sexes | 62,298 | 5 | 1 | 3,357 | 1,706 | 3,064 |
| Gallbladder and biliary diseases | Shared by both sexes | 26,004 | 2 | 0 | 205 | 47 | 194 |
| Gallbladder and biliary tract cancer | Shared by both sexes | 16,918 | 4 | 3 | 190 | 97 | 171 |
| Hearing loss | Shared by both sexes | 52,280 | 0 | 0 | 2,448 | 1,320 | 2,067 |
| HIV/AIDS | Shared by both sexes | 112,834 | 7 | 5 | 13,667 | 11,253 | 13,262 |
| Hypertensive heart disease | Shared by both sexes | 1,282 | 1 | 0 | 45 | 14 | 45 |
| Ischaemic stroke | Shared by both sexes | 60,641 | 0 | 0 | 1,253 | 583 | 1,200 |
| Leukaemia | Shared by both sexes | 81,827 | 22 | 13 | 3,709 | 1,986 | 3,475 |
| Lower respiratory infections | Shared by both sexes | 96,240 | 5 | 8 | 2,164 | 837 | 2,066 |
| Malaria | Shared by both sexes | 38,275 | 1 | 0 | 2,330 | 1,648 | 1,998 |
| Measles | Shared by both sexes | 7,370 | 0 | 0 | 174 | 59 | 154 |
| Meningitis | Shared by both sexes | 16,978 | 2 | 0 | 504 | 198 | 449 |
| Multiple myeloma | Shared by both sexes | 27,442 | 19 | 9 | 813 | 364 | 782 |
| Neonatal sepsis and infections | Shared by both sexes | 6,153 | 0 | 0 | 171 | 74 | 153 |
| Non-migraine headache | Shared by both sexes | 3,435 | 0 | 0 | 45 | 23 | 43 |
| Osteoarthritis | Shared by both sexes | 57,068 | 2 | 0 | 1,598 | 839 | 1,460 |
| Pancreatic cancer | Shared by both sexes | 44,157 | 4 | 0 | 2,632 | 2,028 | 2,477 |
| Periodontal disease | Shared by both sexes | 32,378 | 0 | 0 | 746 | 504 | 727 |
| Preterm birth complications | Shared by both sexes | 50,997 | 0 | 0 | 2,064 | 985 | 1,950 |
| Protein-energy malnutrition | Shared by both sexes | 12,465 | 0 | 0 | 195 | 97 | 162 |
| Rheumatic heart disease | Shared by both sexes | 3,358 | 0 | 0 | 53 | 20 | 44 |
| Schizophrenia | Shared by both sexes | 42,417 | 7 | 1 | 3,121 | 1,117 | 2,935 |
| Upper respiratory infections | Shared by both sexes | 12,816 | 1 | 0 | 174 | 39 | 163 |
| Whooping cough (pertussis) | Shared by both sexes | 4,087 | 0 | 0 | 182 | 106 | 171 |
| Abdominal aortic aneurysm | Male-predominant | 7,091 | 0 | 0 | 159 | 111 | 150 |
| Alcohol use disorders | Male-predominant | 22,541 | 0 | 0 | 2,996 | 1,386 | 2,882 |
| Amphetamine use disorders | Male-predominant | 1,476 | 0 | 0 | 204 | 118 | 204 |
| Ankylosing spondylitis | Male-predominant | 9,165 | 7 | 1 | 48 | 18 | 40 |
| Autism and Asperger syndrome | Male-predominant | 70,242 | 1 | 0 | 6,148 | 2,455 | 4,265 |
| Bladder cancer | Male-predominant | 28,503 | 6 | 2 | 647 | 452 | 607 |
| Cardiomyopathy, myocarditis and endocarditis | Male-predominant | 68,038 | 11 | 2 | 2,091 | 1,040 | 2,021 |
| Chronic obstructive pulmonary disease | Male-predominant | 53,481 | 3 | 1 | 1,698 | 915 | 1,579 |
| Cirrhosis of the liver | Male-predominant | 41,025 | 1 | 2 | 1,513 | 541 | 1,477 |
| Cocaine use disorders | Male-predominant | 1,275 | 0 | 0 | 492 | 290 | 492 |
| Colorectal cancer | Male-predominant | 109,623 | 7 | 3 | 2,973 | 1,599 | 2,766 |
| Esophageal cancer | Male-predominant | 21,715 | 4 | 3 | 327 | 160 | 303 |
| Gout | Male-predominant | 8,596 | 0 | 0 | 111 | 46 | 107 |
| Haemophilia A | Male-predominant | 4,463 | 3 | 5 | 147 | 98 | 145 |
| Haemorrhagic stroke | Male-predominant | 25,844 | 0 | 0 | 461 | 210 | 437 |
| Hodgkin lymphoma | Male-predominant | 6,611 | 2 | 0 | 166 | 54 | 165 |
| Ischaemic heart disease | Male-predominant | 159,954 | 11 | 0 | 3,878 | 1,091 | 3,645 |
| Kidney cancer | Male-predominant | 28,116 | 5 | 3 | 733 | 407 | 712 |
| Laryngeal cancer | Male-predominant | 3,874 | 0 | 0 | 15 | 4 | 14 |
| Lip and oral cavity cancer | Male-predominant | 22,063 | 0 | 0 | 522 | 341 | 512 |
| Liver cancer | Male-predominant | 71,573 | 4 | 1 | 2,122 | 854 | 2,032 |
| Mesothelioma | Male-predominant | 5,392 | 5 | 0 | 170 | 73 | 151 |
| Nasopharyngeal cancer | Male-predominant | 7,167 | 2 | 2 | 96 | 16 | 96 |
| Non-Hodgkin lymphoma | Male-predominant | 42,020 | 19 | 9 | 1,036 | 578 | 1,009 |
| Non-melanoma skin cancer | Male-predominant | 11,729 | 2 | 0 | 257 | 88 | 247 |
| Opioid use disorders | Male-predominant | 12,089 | 0 | 0 | 1,253 | 721 | 1,245 |
| Oropharyngeal, hypopharyngeal and other pharyngeal cancer | Male-predominant | 6,333 | 0 | 0 | 219 | 127 | 214 |
| Parkinson disease | Male-predominant | 76,090 | 2 | 0 | 2,226 | 1,099 | 1,888 |
| Stomach cancer | Male-predominant | 40,247 | 7 | 5 | 469 | 256 | 441 |
| Trachea, bronchus and lung cancer | Male-predominant | 141,067 | 34 | 12 | 4,027 | 2,723 | 3,840 |
| Tuberculosis | Male-predominant | 75,675 | 0 | 1 | 2,881 | 1,922 | 2,654 |
| Benign prostatic hyperplasia | Male, by anatomy | 8,315 | 0 | 0 | 130 | 49 | 126 |
| Erectile dysfunction | Male, by anatomy | 8,645 | 1 | 0 | 56 | 25 | 52 |
| Penile cancer | Male, by anatomy | 1,754 | 0 | 0 | 25 | 6 | 24 |
| Prostate cancer | Male, by anatomy | 66,837 | 19 | 21 | 2,999 | 2,163 | 2,831 |
| Testicular cancer | Male, by anatomy | 4,647 | 0 | 0 | 80 | 17 | 73 |

<!-- END:appendix -->
