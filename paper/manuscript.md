# A Sex-Stratified Atlas of Public Biomedical Activity Records Across Conditions and Countries

**Author:** Somesh Mohapatra, Independent Researcher

## Abstract

Public records of biomedical research, drug approvals and research funding classify diseases in different ways, and many carry no information on sex or country. We describe an open atlas, with record counts updated monthly, that places research publications, drug approvals and research grants on one list of 100 conditions, with cancers listed by type. A published rule assigns each condition to one of five sex-based categories, from female anatomy to male anatomy. The atlas reports activity by condition, category, funder and country. It also compares female-linked with male-linked conditions relative to disease burden, measured in disability-adjusted life years (DALYs; one DALY is one year of healthy life lost), under four definitions of each side. With each measure divided by the burden of its own region, none of the 56 female-to-male comparisons differs from a random relabeling, in which the two sides' labels are reassigned among the same conditions by chance, and each 95% interval includes equal activity. The intervals are wide, so this does not show that the two sides are equal. The figures depend on the choices made: for conditions of the sex organs and pregnancy, the median multiple (the female-side median divided by the male-side median) of United States (US) National Institutes of Health funding per DALY is 1.41 with US burden and 0.39 with global burden, and both intervals include 1.

## 1. Introduction

Research funders publish their awards, regulators publish their approvals, and open indexes list the scientific literature. Putting these records side by side is difficult: each source describes diseases in its own way, sex is rarely recorded as a field, and country information is uneven.

We built an atlas for this purpose. It links publications, drug approvals and research grants to one list of 100 conditions, and assigns each condition a sex category by a stated rule. Its record counts are updated monthly. This paper describes how the atlas is built and reports what it contains, including a comparison of female-linked and male-linked conditions. For research evaluation, it shows how far such a comparison moves with the set of conditions, the burden used as denominator and the unit counted. It describes levels of activity and does not study why they differ or what they should be.

## 2. Related work

*Sex* refers to biological attributes and *gender* to socially constructed roles and norms [@heidari2016; @mauvaisjarvis2020]. Funders, journals and regulators increasingly ask researchers to consider sex: the United States (US) National Institutes of Health (NIH) since 2016 [@clayton2014; @nih2015sabv], the Sex and Gender Equity in Research guidelines for authors [@heidari2016], and draft guidance from the US Food and Drug Administration (FDA) in 2025 [@fda2025draft]. Reporting of sex in publications has risen over time [@sugimoto2019], although in a sample of biology journals the share of studies that analyzed results by sex did not rise [@woitowich2020].

Findings on trial participation and drug approvals depend on what is compared. Female participation has been found to be below prevalence in several disease areas [@feldman2019], and about half overall but uneven across areas [@steinberg2021; @sosinsky2022]. Among FDA approvals from 2015 to 2023, indications (the diseases a drug is approved to treat) that are female-predominant received about 1.5 times as many approvals as male-predominant ones, and female-specific ones about 5.5 times as many as male-specific ones [@zaaijer2026], and an industry report on US launches from 2015 to 2024 likewise counted more for female-focused than for male-focused diseases [@iqvia2025].

Disease burden, the health loss a disease causes, is often measured in disability-adjusted life years (DALYs; one DALY is one year of healthy life lost). It explains only part of the variation in NIH funding [@gross1999; @gillum2011; @ballreich2021; @carter2024], and results by sex depend on how conditions are classed and how the expected level of funding is defined [@mirin2021]. Other work compares cancer funding with lethality [@spencer2019; @haghighat2023] or across countries [@mcintosh2023; @du2025], publications with global burden [@evans2014; @yegros2020; @schmallenbach2025], and sex and gender terms across publications and grants [@kim2024].

Existing observatories cover parts of this picture. The World Health Organization (WHO) Global Observatory on Health Research and Development summarizes research grants and trial registrations [@whoobservatory2026; @whotrials2021], and the World Economic Forum tracks funding, publications, trials and product launches for selected women's health conditions [@wefradar2026]. Our aim is to combine regulatory approvals, publications and grants on one open condition list, with cancers kept by type, a published sex mapping and regular updates.

## 3. Data and methods

### 3.1 Sources

- **Publications:** items published since 2000 and indexed in OpenAlex, an open index of research literature [@priem2022], whose title or abstract names the condition.
- **Drug approvals:** US new drug and biologics license applications from the FDA's Drugs@FDA database, read through openFDA, the agency's public data service [@openfdadrugsfda; @kasshout2016]; and medicines authorized centrally in the European Union (EU), listed by the European Medicines Agency (EMA) [@emadownload]. Products still marketed or authorized are counted, dated by their first approval. Generics are left out, and biosimilars (close copies of approved biological medicines) are counted. Drugs@FDA omits most vaccines and cell and gene therapies. Because one medicine can have several applications, we also count distinct active ingredients.
- **Grants:** NIH RePORTER (Research Portfolio Online Reporting Tools Expenditures and Results), for the six most recent US fiscal years [@nihreporterapi2026]; UK Research and Innovation (UKRI), the main public research funder in the United Kingdom (UK) [@gtr2026]; CORDIS (Community Research and Development Information Service), the EU research database [@cordis2026]; Wellcome; and other funders that publish through the 360Giving registry of open grant data [@threesixtygiving2026].

Reuse terms for each source are given in the project repository.

### 3.2 Conditions

The list holds 100 conditions: every site-specific cancer in the WHO Global Health Estimates (GHE) 2023 [@whoghe2023], maternal conditions, benign prostatic hyperplasia, a set of conditions that GHE does not report separately, and other leading causes of burden. Cancers are never pooled into a single row. Where they exist, each condition carries identifiers from standard vocabularies, including the Mondo Disease Ontology [@vasilevsky2026] and the International Classification of Diseases [@who2022icd11]. Pre-eclampsia and postpartum haemorrhage are listed separately and are also part of maternal conditions, so category totals count them once.

### 3.3 Sex categories

Each condition is placed in one of five categories. Conditions tied to female or male anatomy, or to pregnancy, are labeled by anatomy. Other conditions with WHO estimates are labeled from global age-standardized DALY rates, which adjust for differences in age structure: female-predominant if the female rate is at least 1.5 times the male rate, male-predominant in the reverse case, and shared otherwise. The remaining conditions follow a cited public source. The label describes the condition, not the people in a particular study or grant. Because the 1.5 cutoff is a choice, we also report results at 1.25 and 1.85. The mapping, with the rule that decided each condition, is published with the code.

We also note whether a record mentions sex, using female and male words in a publication's title or abstract, an approval's indication text, or a grant's title and abstract. A grant counts if such a word is in its title or appears at least four times in its abstract, or if words for both sexes appear close together, following a published search filter [@moerman2009]. A mention does not show that results were analyzed by sex.

### 3.4 Linking records to conditions

Records are matched to conditions by name and synonyms, using a published list of search terms and exclusions. In approval texts, statements that a product is not indicated for a condition are ignored. A record that matches several conditions is counted under each, so category totals count condition-record pairs rather than unique records. A grant paid over several years counts once in a total and once in each year of a yearly count (grant-years). NIH reports annual awards and most other funders report multi-year commitments; the two are kept apart and converted to US dollars. COVID-19 grants from 360Giving publishers other than Wellcome mostly paid for relief and community services, so they are left out of all grant figures.

### 3.5 Matching accuracy

Samples of matches were checked by an artificial intelligence (AI) model, not by people. Of 300 sampled drug approvals, 98% (95% interval 97 to 100) were related to the condition and 83% (78 to 88) were approvals to treat it, weighted by number of matches. Recall, the share of true links that the matching found, was 85% (76 to 91) for US approvals, 92% (85 to 96) for EU medicines and 97% (86 to 99) for NIH grants, the last from 35 true links. For grants, we asked whether the condition was a central or real part of the funded work. This held for 71% (64 to 78) of 300 sampled NIH matches and for 57% to 93% of matches from UKRI, CORDIS, Wellcome and 360Giving (55 to 90 matches each, COVID-19 grants from 360Giving excluded). A count is therefore best read as the number of records that name a condition. Publication matches were not checked.

### 3.6 Comparisons relative to burden

Burden is the DALYs of both sexes combined in 2023, taken from GHE 2023. The activity measures are NIH award dollars a year (fiscal years 2023 to 2025), publications a year (2019 to 2023), FDA applications (all years, and 2015 to 2025), EU medicines and distinct active ingredients (all years). NIH and FDA figures are divided by US DALYs, EU figures by the DALYs of the 27 EU member states, and publications by global DALYs.

The two sides of a comparison can be drawn in different ways, so we use four definitions:

- **A:** conditions of the sex organs and pregnancy, female against male.
- **B:** as A, with breast cancer added to the female side.
- **C:** female-predominant against male-predominant conditions, without breast cancer.
- **D:** B and C together, all female-linked against all male-linked conditions.

Apart from pre-eclampsia and postpartum haemorrhage, which are covered by maternal conditions, sixteen conditions have no WHO burden estimate: 11 female-linked, including endometriosis, uterine fibroids and polycystic ovary syndrome, and 5 male-linked. They count in raw totals but not in the per-burden multiples.

For each measure we report the female-to-male multiple: below 1, the female-linked side has less activity, and above 1 it has more. The median multiple divides the female side’s median activity per DALY by the male side’s. The pooled multiple compares total activity divided by total DALYs. The 95% intervals are bootstrap intervals, obtained by resampling the conditions on each side 10,000 times. To judge chance, we relabel the same conditions at random 10,000 times. A multiple differs from random relabeling at the 5% level if fewer than 5% of those relabelings give a multiple at least as far from 1. Distance is measured on a log scale, so that 0.5 and 2 are equally far from 1. Definitions A and B allow only 35 and 56 distinct relabelings, so the test can detect only large differences there, and their intervals are approximate.

## 4. Results

<!-- BEGIN:results -->

### 4.1 Records in the atlas

Data were collected on 31 December 2026 (snapshot 2026-11, a monthly copy named for the last complete month). Tables marked 2022 to 2025 use only complete years that every dated source covers.

| Source | Rows collected | Years covered |
|---|---:|---:|
| OpenAlex | counts only | 2000 to 2026 |
| openFDA | 11,715 | 1942 to 2026 |
| EMA | 1,960 | 1995 to 2026 |
| NIH RePORTER | 240,265 | 2022 to 2027 |
| UK Research and Innovation | 28,040 | 2006 to 2027 |
| CORDIS (EU) | 7,167 | 2014 to 2026 |
| Wellcome | 7,418 | 2000 to 2026 |
| 360Giving | 52,128 | 1998 to 2026 |

Rows are counted as collected, before exclusions.

### 4.2 Activity by category of condition, 2022 to 2025

At the 1.5 cutoff, conditions shared by both sexes have the highest median publications and grant-years, and conditions of male anatomy the lowest.

![Shared conditions lead on median publications and grant-years at the 1.5 cutoff. Median records per condition, by category, 2022 to 2025. Each bar is the median; its label gives the median and, in parentheses, the category total. The number after a category is its number of conditions. Each panel has its own scale. Snapshot 2026-11.](figures/sex_groups.svg "Median records per condition, by category, 2022 to 2025")

Category totals are shown with the median per condition in parentheses; a few large conditions can dominate a total.

| Category of condition | Conditions | Publications | FDA applications | EU medicines | Grant-years |
|---|---:|---:|---:|---:|---:|
| Female, by anatomy | 8 | 222,351 (19,824) | 17 (0) | 8 (0.5) | 5,789 (326) |
| Female-predominant | 17 | 1,064,974 (23,465) | 74 (2) | 44 (0) | 32,012 (623) |
| Shared by both sexes | 37 | 3,002,894 (38,275) | 142 (2) | 84 (0) | 103,232 (1,253) |
| Male-predominant | 31 | 1,183,078 (22,541) | 136 (2) | 52 (0) | 40,085 (522) |
| Male, by anatomy | 5 | 90,198 (8,315) | 20 (0) | 21 (0) | 3,290 (80) |

The order of the categories depends on the cutoff and on whether global or US rates are used.

| Cutoff and category | Conditions | Publications, median | FDA applications, median | Grant-years, median |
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

### 4.3 Grants by source and type of funder, 2022 to 2025

NIH RePORTER has the most grant-years of any source.

| Source | Type of funder | Grant-years | NIH annual awards, US$ billions | Multi-year commitments, US$ billions |
|---|---|---:|---:|---:|
| NIH RePORTER | government | 167,588 | 112.79 | not applicable |
| UK Research and Innovation | government | 7,872 | not applicable | 4.89 |
| CORDIS (EU) | government | 2,458 | not applicable | 6.33 |
| Wellcome | philanthropic | 980 | not applicable | 2.35 |
| 360Giving | government | 2,955 | not applicable | 0.18 |
| 360Giving | philanthropic | 2,555 | not applicable | 0.17 |

NIH reports the money awarded in each fiscal year and the other sources report whole commitments, so the two amount columns are not added. A grant that matches several conditions is counted, with its full amount, under each.

Grant figures leave out 34,133 COVID-19 grants from 360Giving publishers other than Wellcome (1.29 billion US dollars, all years; section 3.4).

### 4.4 Cancers by type, 2022 to 2025

The three cancer types with the most publications are breast cancer; trachea, bronchus and lung cancer; and colorectal cancer.

| Cancer type | Category | Publications | FDA applications | EU medicines | Grant-years |
|---|---|---:|---:|---:|---:|
| Breast cancer | Female-predominant | 196,393 | 25 | 10 | 6,676 |
| Trachea, bronchus and lung cancer | Male-predominant | 141,067 | 34 | 12 | 4,027 |
| Colorectal cancer | Male-predominant | 109,623 | 7 | 3 | 2,973 |
| Brain and nervous system cancer | Shared by both sexes | 86,306 | 9 | 3 | 3,754 |
| Leukaemia | Shared by both sexes | 81,827 | 22 | 13 | 3,709 |
| Liver cancer | Male-predominant | 71,573 | 4 | 1 | 2,122 |
| Prostate cancer | Male, by anatomy | 66,837 | 19 | 21 | 2,999 |
| Cutaneous melanoma | Shared by both sexes | 49,700 | 6 | 1 | 2,584 |
| Pancreatic cancer | Shared by both sexes | 44,157 | 4 | 0 | 2,632 |
| Non-Hodgkin lymphoma | Male-predominant | 42,020 | 19 | 9 | 1,036 |
| Stomach cancer | Male-predominant | 40,247 | 7 | 5 | 469 |
| Cervical cancer | Female, by anatomy | 39,198 | 4 | 2 | 975 |
| Ovarian cancer | Female, by anatomy | 36,778 | 12 | 4 | 1,504 |
| Bladder cancer | Male-predominant | 28,503 | 6 | 2 | 647 |
| Kidney cancer | Male-predominant | 28,116 | 5 | 3 | 733 |
| Multiple myeloma | Shared by both sexes | 27,442 | 19 | 9 | 813 |
| Thyroid cancer | Female-predominant | 23,465 | 3 | 0 | 276 |
| Lip and oral cavity cancer | Male-predominant | 22,063 | 0 | 0 | 522 |
| Esophageal cancer | Male-predominant | 21,715 | 4 | 3 | 327 |
| Uterine corpus (endometrial) cancer | Female, by anatomy | 18,092 | 1 | 0 | 296 |
| Gallbladder and biliary tract cancer | Shared by both sexes | 16,918 | 4 | 3 | 190 |
| Non-melanoma skin cancer | Male-predominant | 11,729 | 2 | 0 | 257 |
| Nasopharyngeal cancer | Male-predominant | 7,167 | 2 | 2 | 96 |
| Hodgkin lymphoma | Male-predominant | 6,611 | 2 | 0 | 166 |
| Oropharyngeal, hypopharyngeal and other pharyngeal cancer | Male-predominant | 6,333 | 0 | 0 | 219 |
| Mesothelioma | Male-predominant | 5,392 | 5 | 0 | 170 |
| Testicular cancer | Male, by anatomy | 4,647 | 0 | 0 | 80 |
| Laryngeal cancer | Male-predominant | 3,874 | 0 | 0 | 15 |
| Vulvar cancer | Female, by anatomy | 1,975 | 0 | 0 | 5 |
| Penile cancer | Male, by anatomy | 1,754 | 0 | 0 | 25 |

### 4.5 Countries

The United States has the largest share of any country: 22.3% of condition-publication pairs and 58.4% of condition-grant pairs.

**Author affiliation country, publications, 2000 to 2026.**

| Country | Condition-publication pairs | Percent of pairs |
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
| No country recorded | 3,963,364 | 19.1% |

A record counts once for each country it lists, so percentages can add to more than 100.

![The United States has the most condition-publication pairs. Author affiliation country, publications, 2000 to 2026, by country. White means none found; gray shapes have no country code. Not adjusted for population. k, thousand; M, million. Map: Natural Earth. Snapshot 2026-11.](figures/papers_by_country_map.svg "Author affiliation country, publications, 2000 to 2026, world map")

**Grant recipient country, grants, 1998 to 2027.**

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
| No country recorded | 44,631 | 30.3% |

As in the publication table, percentages can add to more than 100. Years differ by funder, and the shares reflect the funders collected, not world research funding.

UK Research and Innovation records no recipient country, so its grants count as "No country recorded".

![The United States has the most condition-grant pairs. Grant recipient country, grants, 1998 to 2027, by country. White means none in the funders collected; gray shapes have no country code. Not adjusted for population. k, thousand; M, million. Map: Natural Earth. Snapshot 2026-11.](figures/grants_by_country_map.svg "Grant recipient country, grants, 1998 to 2027, world map")

### 4.6 Records that mention sex

Most records name neither sex. The table covers the 85 conditions that are not tied to female or male anatomy or pregnancy.

| Record type | Years | Female only | Male only | Both | No sex term |
|---|---:|---:|---:|---:|---:|
| Publications (title or abstract) | 2000 to 2026 | 1,754,410 | 1,238,578 | 1,066,795 | 15,367,271 |
| FDA applications (indication text) | 1942 to 2026 | 37 | 3 | 29 | 1,846 |
| EU medicines (indication text) | 1995 to 2026 | 11 | 0 | 29 | 970 |
| Grants (title and abstract where read) | 1998 to 2027 | 3,363 | 605 | 5,053 | 131,982 |

<!-- END:results -->

<!-- BEGIN:comparisons -->

### 4.7 Female-linked and male-linked conditions relative to burden

With each measure divided by the burden of its own region (US for NIH and FDA, EU for EU medicines, global for publications), none of the 56 median and pooled multiples differs from random relabeling at the 5% level, and each of their 95% intervals includes 1.

![With each measure divided by its own region’s burden, every median interval includes 1. Median female-to-male multiple per unit of burden with its 95% interval, for definitions A to D. Circles use the measure’s own burden region and squares the other region (global in place of US and EU, US in place of global). Right of the dashed line, the female-linked side has more activity per unit of burden. Arrowheads mark intervals that run past the axis, including those with no upper limit.](figures/multiples.svg "Female-to-male multiples per unit of burden")

The intervals are wide, so these results do not show that the two sides are equal.

Under the broadest definition (D), the medians run from 0.68 for EU medicines to 2.05 for NIH award dollars a year.

| Measure | A (4 v 3) | B (5 v 3) | C (9 v 28) | D (14 v 31) |
|---|---|---|---|---|
| NIH award dollars a year | 1.41 (0.28 to 20.83) | 1.30 (0.28 to 11.56) | 1.27 (0.12 to 3.77) | 2.05 (0.67 to 3.90) |
| Publications a year, 2019 to 2023 | 0.67 (0.39 to 1.81) | 0.72 (0.39 to 1.82) | 1.52 (0.14 to 5.89) | 1.67 (0.85 to 3.25) |
| FDA applications, all years | 0.99 (0.31 to 1.89) | 0.87 (0.34 to 1.89) | 0.84 (0.35 to 16.06) | 1.48 (0.39 to 7.34) |
| FDA applications, 2015 to 2025 | 2.76 (0.38 to ∞) | 3.58 (0.46 to ∞) | 0.85 (0.13 to 20.96) | 1.57 (0.40 to 13.60) |
| Distinct active ingredients, FDA | 0.63 (0.20 to 2.15) | 0.61 (0.20 to 1.69) | 0.74 (0.22 to 14.14) | 1.10 (0.35 to 6.24) |
| EU medicines | 1.59 (0.00 to ∞) | 1.71 (0.00 to ∞) | 0.22 (0.00 to 16.69) | 0.68 (0.10 to 12.86) |
| Distinct active ingredients, EU | 1.73 (0.00 to ∞) | 1.50 (0.00 to ∞) | 0.22 (0.00 to 18.68) | 0.75 (0.10 to 9.30) |

Columns give the definition and the number of female-side and male-side conditions. The symbol ∞ means that the interval has no upper end, because in some resamples the male side has no activity. Pooled multiples lead to the same reading and are published with the data.

Using the other burden region (global in place of US and EU, and US in place of global) moves some medians up and others down.

| Measure | A (4 v 3) | B (5 v 3) | C (9 v 28) | D (14 v 31) |
|---|---|---|---|---|
| NIH award dollars a year | 0.39 (0.28 to 3.96) | 0.45 (0.28 to 4.64) | 0.97 (0.07 to 3.23) | 1.18 (0.62 to 2.65) |
| Publications a year, 2019 to 2023 | 1.81 (0.56 to 16.23) | 1.77 (0.60 to 16.23) | 1.33 (0.19 to 3.40) | 1.55 (0.81 to 3.18) |
| FDA applications, all years | 0.27 (0.08 to 1.26) | 0.43 (0.08 to 1.13) | 1.19 (0.24 to 37.92) | 1.06 (0.37 to 8.09) |
| FDA applications, 2015 to 2025 | 2.46 (0.09 to ∞) | 3.43 (0.15 to ∞) | 1.13 (0.08 to 52.99) | 1.45 (0.29 to 22.57) |
| Distinct active ingredients, FDA | 0.47 (0.05 to 0.99) | 0.64 (0.06 to 0.98) | 0.74 (0.21 to 33.17) | 0.66 (0.26 to 7.99) |
| EU medicines | 1.11 (0.00 to ∞) | 1.14 (0.00 to ∞) | 0.25 (0.00 to 61.88) | 1.52 (0.05 to 20.39) |
| Distinct active ingredients, EU | 1.45 (0.00 to ∞) | 1.56 (0.00 to ∞) | 0.23 (0.00 to 47.28) | 1.16 (0.04 to 16.54) |

Two of these intervals exclude 1: for distinct active ingredients, FDA under A (0.47) and B (0.64). None of these multiples differs from random relabeling.

Which side has the larger total before dividing by burden, counting conditions without a burden estimate, depends on the definition: under A the female-linked side is larger on five measures, equal on one and smaller on one; under B the female-linked side is larger on every measure; under C and D the male-linked side is larger on every measure.

| Measure | A | B | C | D |
|---|---|---|---|---|
| Conditions | 8 / 5 | 9 / 5 | 16 / 31 | 25 / 36 |
| NIH award dollars a year | $0.82 billion / $0.47 billion | $1.66 billion / $0.47 billion | $2.94 billion / $5.56 billion | $4.59 billion / $6.03 billion |
| Publications a year, 2019 to 2023 | 47,821 / 21,128 | 91,359 / 21,128 | 181,724 / 267,485 | 273,083 / 288,613 |
| FDA applications, all years | 71 / 82 | 158 / 82 | 333 / 614 | 491 / 696 |
| FDA applications, 2015 to 2025 | 35 / 35 | 84 / 35 | 112 / 279 | 196 / 314 |
| Distinct active ingredients, FDA | 50 / 43 | 102 / 43 | 200 / 411 | 302 / 454 |
| EU medicines | 47 / 43 | 98 / 43 | 140 / 334 | 238 / 377 |
| Distinct active ingredients, EU | 39 / 25 | 69 / 25 | 80 / 251 | 149 / 276 |

Across the 80 conditions with a US burden estimate above zero, those with more NIH funding also tend to have more FDA applications (rank correlation 0.57, where 1 means the same ordering). This is an association and does not show that funding determines approvals.

<!-- END:comparisons -->

## 5. Discussion

The atlas places three kinds of public record on one condition list, so that activity can be read side by side. Relative to the burden of each measure's own region, female-linked and male-linked conditions show no consistent direction: the multiples fall on both sides of 1, and none differs from a random relabeling. Raw totals depend on which conditions are included, and they count a record under each condition it matches. Under the broadest definition (D), the male-linked side is larger: $6.03 billion a year in NIH awards against $4.59 billion, about 289,000 publications a year against 273,000, and 696 FDA applications against 491, across 36 male-linked and 25 female-linked conditions. With breast cancer added to the conditions of the sex organs and pregnancy (B), the female-linked side is larger on every raw total.

The choice of burden region also matters. Dividing by global rather than US burden moves the median multiple for definition A from 1.41 to 0.39 for NIH award dollars, from 0.99 to 0.27 for FDA applications and from 0.63 to 0.47 for distinct active ingredients. Some intervals for definitions A and B then lie wholly below 1, but with so few conditions none differs from random relabeling. Publications move the same way, from 1.81 with US burden to 0.67 with global burden. The unit counted matters too: with US burden, the median multiple for FDA approvals under definition A is 0.99 when applications are counted and 0.63 when active ingredients are.

Other studies classify conditions and count activity differently. Mirin used the NIH's own spending categories [@mirin2021], whereas this atlas matches award text to conditions and credits each award in full to every condition it names, so the two sets of figures are not directly comparable. For approvals, Zaaijer and Groen counted about 1.5 times as many for female-predominant as for male-predominant indications [@zaaijer2026]. The closest measure here is definition C from 2015 to 2025, where the median multiple per unit of burden is 0.85 with an interval of 0.13 to 20.96.

The main limitation is word matching, which is imperfect, particularly for grants, and was checked only by an AI model (section 3.5). Definition A rests on very few conditions, and menopause, contraception and infertility are not on the condition list. Coverage of company funding and of activity outside the US, EU and UK is limited.

## 6. Conclusion

The atlas places publications, drug approvals and research grants for 100 conditions on one list, keeps cancers by type and updates its record counts monthly. Comparisons between female-linked and male-linked conditions depend on which conditions are included, whose burden they are divided by and what is counted, and the atlas shows each of these choices.

## 7. Statements

- **Data availability:** the aggregate data, code, search terms and sex mapping are available in the project repository (<https://github.com/pikulsomesh/sex-stratified-biomedical-activity-atlas>), which is updated monthly. WHO burden estimates are available from WHO under its own terms and are not redistributed.
- **Funding:** the author received no funding for this work.
- **Competing interests:** the author declares no competing interests.
- **Use of AI:** AI tools were used to search the literature, collect and analyze the data, write code, and draft the manuscript; all materials were reviewed and authorized by the author.

## References

## Appendix: all conditions

<!-- BEGIN:appendix -->

All 100 conditions, 2022 to 2025. A zero means that no counted record is dated 2022 to 2025. Conditions marked * are also part of maternal conditions.

| Condition | Category | Publications | FDA applications | EU medicines | Grant-years |
|---|---|---:|---:|---:|---:|
| Cervical cancer | Female, by anatomy | 39,198 | 4 | 2 | 975 |
| Endometriosis | Female, by anatomy | 18,716 | 0 | 1 | 356 |
| Maternal conditions | Female, by anatomy | 78,502 | 0 | 0 | 2,249 |
| Ovarian cancer | Female, by anatomy | 36,778 | 12 | 4 | 1,504 |
| Polycystic ovary syndrome (polyendocrine metabolic ovarian syndrome) | Female, by anatomy | 20,931 | 0 | 0 | 226 |
| Postpartum haemorrhage \* | Female, by anatomy | 8,962 | 0 | 0 | 85 |
| Pre-eclampsia \* | Female, by anatomy | 27,415 | 0 | 0 | 807 |
| Uterine corpus (endometrial) cancer | Female, by anatomy | 18,092 | 1 | 0 | 296 |
| Uterine fibroids | Female, by anatomy | 8,159 | 0 | 1 | 178 |
| Vulvar cancer | Female, by anatomy | 1,975 | 0 | 0 | 5 |
| Anxiety disorders | Female-predominant | 285,028 | 2 | 0 | 7,465 |
| Back and neck pain | Female-predominant | 45,702 | 0 | 0 | 718 |
| Breast cancer | Female-predominant | 196,393 | 25 | 10 | 6,676 |
| Depressive disorders | Female-predominant | 280,932 | 9 | 0 | 9,603 |
| Eating disorders | Female-predominant | 21,774 | 1 | 0 | 623 |
| Fibromyalgia | Female-predominant | 6,713 | 1 | 0 | 252 |
| Hashimoto (autoimmune) thyroiditis | Female-predominant | 5,026 | 0 | 0 | 12 |
| Iron-deficiency anaemia | Female-predominant | 8,892 | 0 | 0 | 107 |
| Migraine | Female-predominant | 19,646 | 5 | 4 | 422 |
| Multiple sclerosis | Female-predominant | 36,738 | 4 | 2 | 1,873 |
| Osteoporosis | Female-predominant | 42,151 | 9 | 19 | 1,344 |
| Primary biliary cholangitis | Female-predominant | 3,083 | 2 | 2 | 37 |
| Rheumatoid arthritis | Female-predominant | 42,304 | 12 | 5 | 1,130 |
| Sjogren syndrome | Female-predominant | 7,898 | 0 | 0 | 157 |
| Systemic lupus erythematosus | Female-predominant | 28,425 | 1 | 2 | 984 |
| Systemic sclerosis | Female-predominant | 10,804 | 0 | 0 | 333 |
| Thyroid cancer | Female-predominant | 23,465 | 3 | 0 | 276 |
| Acute viral hepatitis | Shared by both sexes | 24,708 | 1 | 0 | 633 |
| Alzheimer disease and other dementias | Shared by both sexes | 166,416 | 5 | 3 | 16,323 |
| Asthma | Shared by both sexes | 64,889 | 3 | 3 | 3,006 |
| Bipolar disorder | Shared by both sexes | 19,498 | 4 | 0 | 778 |
| Birth asphyxia and birth trauma | Shared by both sexes | 6,982 | 0 | 0 | 255 |
| Brain and nervous system cancer | Shared by both sexes | 86,306 | 9 | 3 | 3,754 |
| Chronic kidney disease | Shared by both sexes | 113,739 | 5 | 4 | 3,395 |
| Congenital heart anomalies | Shared by both sexes | 31,335 | 0 | 0 | 999 |
| COVID-19 | Shared by both sexes | 1,018,501 | 5 | 8 | 11,951 |
| Cutaneous melanoma | Shared by both sexes | 49,700 | 6 | 1 | 2,584 |
| Diabetes mellitus | Shared by both sexes | 472,804 | 20 | 22 | 16,013 |
| Diarrhoeal diseases | Shared by both sexes | 64,208 | 2 | 0 | 1,476 |
| Edentulism (tooth loss) | Shared by both sexes | 14,088 | 0 | 0 | 225 |
| Epilepsy | Shared by both sexes | 62,298 | 5 | 1 | 3,357 |
| Gallbladder and biliary diseases | Shared by both sexes | 26,004 | 2 | 0 | 205 |
| Gallbladder and biliary tract cancer | Shared by both sexes | 16,918 | 4 | 3 | 190 |
| Hearing loss | Shared by both sexes | 52,280 | 0 | 0 | 2,448 |
| HIV/AIDS | Shared by both sexes | 112,834 | 7 | 5 | 13,667 |
| Hypertensive heart disease | Shared by both sexes | 1,282 | 1 | 0 | 45 |
| Ischaemic stroke | Shared by both sexes | 60,641 | 0 | 0 | 1,253 |
| Leukaemia | Shared by both sexes | 81,827 | 22 | 13 | 3,709 |
| Lower respiratory infections | Shared by both sexes | 96,240 | 5 | 8 | 2,164 |
| Malaria | Shared by both sexes | 38,275 | 1 | 0 | 2,330 |
| Measles | Shared by both sexes | 7,370 | 0 | 0 | 174 |
| Meningitis | Shared by both sexes | 16,978 | 2 | 0 | 504 |
| Multiple myeloma | Shared by both sexes | 27,442 | 19 | 9 | 813 |
| Neonatal sepsis and infections | Shared by both sexes | 6,153 | 0 | 0 | 171 |
| Non-migraine headache | Shared by both sexes | 3,435 | 0 | 0 | 45 |
| Osteoarthritis | Shared by both sexes | 57,068 | 2 | 0 | 1,598 |
| Pancreatic cancer | Shared by both sexes | 44,157 | 4 | 0 | 2,632 |
| Periodontal disease | Shared by both sexes | 32,378 | 0 | 0 | 746 |
| Preterm birth complications | Shared by both sexes | 50,997 | 0 | 0 | 2,064 |
| Protein-energy malnutrition | Shared by both sexes | 12,465 | 0 | 0 | 195 |
| Rheumatic heart disease | Shared by both sexes | 3,358 | 0 | 0 | 53 |
| Schizophrenia | Shared by both sexes | 42,417 | 7 | 1 | 3,121 |
| Upper respiratory infections | Shared by both sexes | 12,816 | 1 | 0 | 174 |
| Whooping cough (pertussis) | Shared by both sexes | 4,087 | 0 | 0 | 182 |
| Abdominal aortic aneurysm | Male-predominant | 7,091 | 0 | 0 | 159 |
| Alcohol use disorders | Male-predominant | 22,541 | 0 | 0 | 2,996 |
| Amphetamine use disorders | Male-predominant | 1,476 | 0 | 0 | 204 |
| Ankylosing spondylitis | Male-predominant | 9,165 | 7 | 1 | 48 |
| Autism and Asperger syndrome | Male-predominant | 70,242 | 1 | 0 | 6,148 |
| Bladder cancer | Male-predominant | 28,503 | 6 | 2 | 647 |
| Cardiomyopathy, myocarditis and endocarditis | Male-predominant | 68,038 | 11 | 2 | 2,091 |
| Chronic obstructive pulmonary disease | Male-predominant | 53,481 | 3 | 1 | 1,698 |
| Cirrhosis of the liver | Male-predominant | 41,025 | 1 | 2 | 1,513 |
| Cocaine use disorders | Male-predominant | 1,275 | 0 | 0 | 492 |
| Colorectal cancer | Male-predominant | 109,623 | 7 | 3 | 2,973 |
| Esophageal cancer | Male-predominant | 21,715 | 4 | 3 | 327 |
| Gout | Male-predominant | 8,596 | 0 | 0 | 111 |
| Haemophilia A | Male-predominant | 4,463 | 3 | 5 | 147 |
| Haemorrhagic stroke | Male-predominant | 25,844 | 0 | 0 | 461 |
| Hodgkin lymphoma | Male-predominant | 6,611 | 2 | 0 | 166 |
| Ischaemic heart disease | Male-predominant | 159,954 | 11 | 0 | 3,878 |
| Kidney cancer | Male-predominant | 28,116 | 5 | 3 | 733 |
| Laryngeal cancer | Male-predominant | 3,874 | 0 | 0 | 15 |
| Lip and oral cavity cancer | Male-predominant | 22,063 | 0 | 0 | 522 |
| Liver cancer | Male-predominant | 71,573 | 4 | 1 | 2,122 |
| Mesothelioma | Male-predominant | 5,392 | 5 | 0 | 170 |
| Nasopharyngeal cancer | Male-predominant | 7,167 | 2 | 2 | 96 |
| Non-Hodgkin lymphoma | Male-predominant | 42,020 | 19 | 9 | 1,036 |
| Non-melanoma skin cancer | Male-predominant | 11,729 | 2 | 0 | 257 |
| Opioid use disorders | Male-predominant | 12,089 | 0 | 0 | 1,253 |
| Oropharyngeal, hypopharyngeal and other pharyngeal cancer | Male-predominant | 6,333 | 0 | 0 | 219 |
| Parkinson disease | Male-predominant | 76,090 | 2 | 0 | 2,226 |
| Stomach cancer | Male-predominant | 40,247 | 7 | 5 | 469 |
| Trachea, bronchus and lung cancer | Male-predominant | 141,067 | 34 | 12 | 4,027 |
| Tuberculosis | Male-predominant | 75,675 | 0 | 1 | 2,881 |
| Benign prostatic hyperplasia | Male, by anatomy | 8,315 | 0 | 0 | 130 |
| Erectile dysfunction | Male, by anatomy | 8,645 | 1 | 0 | 56 |
| Penile cancer | Male, by anatomy | 1,754 | 0 | 0 | 25 |
| Prostate cancer | Male, by anatomy | 66,837 | 19 | 21 | 2,999 |
| Testicular cancer | Male, by anatomy | 4,647 | 0 | 0 | 80 |

<!-- END:appendix -->
