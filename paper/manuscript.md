# A Sex-Stratified Atlas of Public Biomedical Activity Records Across Conditions and Countries

**Author:** Somesh Mohapatra, Independent Researcher

## Abstract

It is often said that diseases of women receive less research and funding, and so have fewer drugs. The claim is hard to check, because public records classify diseases differently and many carry no information on sex or country. We built an open atlas, updated monthly, that places research publications, drug approvals and research grants on one list of 100 conditions, with cancers listed by type. A published rule assigns each condition to one of five categories, from female anatomy to male anatomy. We compare female-linked with male-linked conditions relative to disease burden, measured in disability-adjusted life years (DALYs; one DALY is one year of healthy life lost), under four definitions of each side. For publications, research funding and drug approvals, every 95% interval includes equal activity, and none of the 44 female-to-male comparisons differs from a random relabelling of the conditions. The intervals are wide, so this does not show that the two sides are equal. The estimates also depend on which conditions are counted and whose burden is used: for conditions of the sex organs and pregnancy, the median multiple of United States (US) National Institutes of Health funding is 1.41 with US burden and 0.39 with global burden. The atlas makes these choices visible and lets readers repeat the comparisons.

## 1. Introduction

It is often said that diseases of women receive less funding and less research, and that fewer drugs follow. Public records can speak to this. Funders publish their awards, regulators publish their approvals, and open indexes list the scientific literature. The difficulty lies in putting them side by side: each source describes diseases in its own way, sex is rarely recorded as a field, and country information is uneven.

We built an atlas for this purpose. It links publications, drug approvals and research grants to one list of 100 conditions, assigns each condition a sex category by a stated rule, and is updated monthly. This paper describes how the atlas is built, reports what it contains, and uses it to compare female-linked with male-linked conditions. We measure levels of activity; we do not study why they differ or what they should be.

## 2. Related work

*Sex* refers to biological attributes and *gender* to socially constructed roles and norms [@heidari2016; @mauvaisjarvis2020]. Funders, journals and regulators increasingly ask researchers to consider sex: the United States (US) National Institutes of Health (NIH) since 2016 [@clayton2014; @nih2015sabv], the Sex and Gender Equity in Research guidelines for authors [@heidari2016], and draft guidance from the US Food and Drug Administration (FDA) in 2025 [@fda2025draft]. Reporting of sex in publications has risen over time [@sugimoto2019], although in a sample of biology journals the share of studies that analyzed results by sex did not rise [@woitowich2020].

Findings on trial participation and drug approvals depend on what is compared. Female participation has been found to be below prevalence in several disease areas [@feldman2019], and about half overall but uneven across areas [@steinberg2021; @sosinsky2022]. Among FDA approvals from 2015 to 2023, female-predominant indications received about 1.5 times as many as male-predominant ones [@zaaijer2026], and an industry report on US launches from 2015 to 2024 likewise counted more for female-focused than for male-focused diseases [@iqvia2025].

Disease burden, the health loss a disease causes, is often measured in disability-adjusted life years (DALYs; one DALY is one year of healthy life lost). It explains only part of the variation in NIH funding [@gross1999; @gillum2011; @ballreich2021; @carter2024]. Results by sex depend on the method. One study found that in 25 of 34 sex-dominant diseases, either a female-dominant condition was funded below the level expected from its burden or a male-dominant one above it [@mirin2021]. A National Academies committee estimated that the share of NIH grant funding for women's health research fell from 9.7% to 7.9% between fiscal years 2013 and 2023 [@nasem2025]. Other work compares cancer funding with lethality [@spencer2019; @haghighat2023] or across countries [@mcintosh2023; @du2025], publications with global burden [@evans2014; @yegros2020; @schmallenbach2025], and sex and gender terms across papers and grants [@kim2024].

Existing observatories cover parts of this picture. The World Health Organization (WHO) Global Observatory on Health Research and Development summarizes research grants and trial registrations [@whoobservatory2026; @whotrials2021], and the World Economic Forum tracks funding, publications, trials and product launches for selected women's health conditions [@wefradar2026]. Our aim is to combine regulatory approvals, publications and grants on one open condition list, with cancers kept by type, a published sex mapping and regular updates.

## 3. Data and methods

### 3.1 Sources

- **Publications:** works published since 2000 in OpenAlex, an open index of scholarly works [@priem2022], whose title or abstract names the condition.
- **Drug approvals:** US new drug and biologics license applications from the FDA's Drugs@FDA database, read through openFDA, the agency's public data service [@openfdadrugsfda; @kasshout2016]; and medicines authorised centrally in the European Union (EU), listed by the European Medicines Agency (EMA) [@emadownload]. Products still marketed or authorised are counted. Generics are left out and biosimilars are counted. Because one medicine can have several applications, we also count distinct active ingredients.
- **Grants:** NIH RePORTER (Research Portfolio Online Reporting Tools Expenditures and Results), for the six most recent US fiscal years [@nihreporterapi2026]; UK Research and Innovation (UKRI), the main public research funder in the United Kingdom (UK); CORDIS (Community Research and Development Information Service), the EU research database; Wellcome; and other funders that publish through the 360Giving registry of open grant data.

Reuse terms for each source are given in the project repository.

### 3.2 Conditions

The list holds 100 conditions: every site-specific cancer in the WHO Global Health Estimates (GHE) 2023, causes that affect only one sex, conditions that GHE does not report separately, and other leading causes of burden. Cancers are never pooled into a single row. Where they exist, each condition carries identifiers from standard vocabularies, including the Mondo Disease Ontology [@vasilevsky2026] and the International Classification of Diseases [@who2022icd11]. Pre-eclampsia and postpartum haemorrhage are listed separately and are also part of maternal conditions, so category totals count them once.

### 3.3 Sex categories

Each condition is placed in one of five categories. Conditions tied to female or male anatomy, or to pregnancy, are labelled by anatomy. Other conditions with WHO estimates are labelled from age-standardised DALY rates, which adjust for differences in age structure: female-predominant if the female rate is at least 1.5 times the male rate, male-predominant in the reverse case, and shared otherwise. The remaining conditions follow a cited public source. The label describes the condition, not the people in a particular study or grant. Because the 1.5 cut-off is a choice, we also report results at 1.25 and 1.85. The mapping, with the rule that decided each condition, is published with the code.

We also record whether a record mentions sex, using female and male words in a paper's title or abstract, an approval's indication text, or a grant's title and abstract. A grant counts if such a word is in its title or appears at least four times in its abstract, following a published search filter [@moerman2009]. A mention does not show that results were analyzed by sex.

### 3.4 Linking records to conditions

Records are matched to conditions by name and synonyms, using a published list of search terms and exclusions. In approval texts, statements that a product is not indicated for a condition are ignored. A record that matches several conditions is counted under each, so category totals count condition-record pairs rather than unique records. A grant paid over several years counts once in a total and once in each year of a yearly count (grant-years). NIH reports annual awards and most other funders report multi-year commitments; the two are kept apart and converted to US dollars. COVID-19 grants from 360Giving publishers other than Wellcome mostly paid for relief and community services, so they are left out of all grant figures.

### 3.5 Matching accuracy

Samples of matches were checked by an artificial intelligence (AI) model, not by people. Of the sampled drug approvals, 98% were related to the condition and 83% were approvals to treat it. Recall, the share of true links that the matching found, was 85% for US approvals, 92% for EU medicines and 97% for NIH grants. For grants, we asked whether the condition was a central or real part of the funded work. This held for 71% of sampled NIH matches and for 57% to 93% of matches from the other grant sources used here. A count is therefore best read as the number of records that name a condition. Publication matches were not checked.

### 3.6 Comparisons relative to burden

Burden, in DALYs, is taken from GHE 2023. The activity measures are NIH award dollars a year (fiscal years 2023 to 2025), publications a year (2019 to 2023), FDA applications (all years, and 2015 to 2025), EU medicines and distinct active ingredients. NIH and FDA figures are divided by US DALYs, EU figures by the DALYs of the 27 EU member states, and publications by global DALYs.

"Diseases of women" can mean different sets of conditions, so we use four definitions:

- **A:** conditions of the sex organs and pregnancy, female against male.
- **B:** as A, with breast cancer added to the female side.
- **C:** female-predominant against male-predominant conditions, without breast cancer.
- **D:** A, B and C together, all female-linked against all male-linked conditions.

Endometriosis, uterine fibroids and polycystic ovary syndrome have no burden estimate of their own and are not part of these comparisons.

For each measure we report the female-to-male multiple, where a value below 1 means less activity on the female side. The median multiple compares the middle condition of each side. The pooled multiple compares total activity divided by total DALYs. The 95% intervals are bootstrap intervals, obtained by resampling the conditions on each side 10,000 times. The p value is the share of 10,000 random relabellings of the same conditions that give a multiple at least as far from 1.

## 4. Results

<!-- BEGIN:results -->

### 4.1 Records in the atlas

The November 2026 snapshot was collected on 31 December 2026. Tables marked 2022 to 2025 use only complete years that every dated source covers.

| Source | Records collected | Years covered |
|---|---:|---:|
| OpenAlex | counts only | 2000 to 2026 |
| openFDA | 11,715 | 1942 to 2026 |
| EMA | 1,960 | 1995 to 2026 |
| NIH RePORTER | 240,265 | 2022 to 2027 |
| UK Research and Innovation | 28,040 | 2006 to 2027 |
| CORDIS (EU) | 7,167 | 2014 to 2026 |
| Wellcome | 7,418 | 2000 to 2026 |
| 360Giving | 52,128 | 1998 to 2026 |

### 4.2 Activity by category of condition, 2022 to 2025

Each cell gives the category total, with the median per condition in brackets. Totals add condition-record pairs, so a few large conditions can dominate a category.

| Category of condition | Conditions | Papers | US applications | EU medicines | Grant-years |
|---|---:|---:|---:|---:|---:|
| Female, by anatomy | 8 | 222,351 (19,824) | 17 (0) | 8 (0.5) | 5,789 (326) |
| Female-predominant | 17 | 1,064,974 (23,465) | 74 (2) | 44 (0) | 32,012 (623) |
| Shared by both sexes | 37 | 3,002,894 (38,275) | 142 (2) | 84 (0) | 103,232 (1,253) |
| Male-predominant | 31 | 1,183,078 (22,541) | 136 (2) | 52 (0) | 40,085 (522) |
| Male, by anatomy | 5 | 90,198 (8,315) | 20 (0) | 21 (0) | 3,290 (80) |

![Median records per condition, by category, 2022 to 2025](figures/sex_groups.svg)

Group medians depend on where the cut-off is set and on whose rates are used. Medians per condition, 2022 to 2025:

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

### 4.3 Grants by source and type of funder, 2022 to 2025

| Source | Type of funder | Grant-years | NIH annual awards, US dollars | Multi-year commitments, US dollars |
|---|---:|---:|---:|---:|
| NIH RePORTER | government | 167,588 | 112,789,824,561 | not applicable |
| UK Research and Innovation | government | 7,872 | not applicable | 4,894,350,049 |
| CORDIS (EU) | government | 2,458 | not applicable | 6,331,915,725 |
| Wellcome | philanthropic | 980 | not applicable | 2,350,385,552 |
| 360Giving | government | 2,955 | not applicable | 178,148,474 |
| 360Giving | philanthropic | 2,555 | not applicable | 172,612,103 |

NIH reports the money awarded in each fiscal year and the other sources report whole commitments, so the two amount columns are not added. A grant that matches several conditions is counted, with its full amount, under each.

Grant figures leave out 34,133 COVID-19 grants from 360Giving publishers other than Wellcome (1.29 billion US dollars, all years; section 3.4).

### 4.4 Cancers by type, 2022 to 2025

| Cancer type | Category | Papers | US applications | EU medicines | Grant-years |
|---|---:|---:|---:|---:|---:|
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

**Author affiliation country, papers, 2000 to 2026.**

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
| No country recorded | 3,963,364 | 19.1% |

A record counts once for each country it lists, so percentages can add to more than 100.

![Author affiliation country, papers, 2000 to 2026, world map](figures/papers_by_country_map.svg)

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

A record counts once for each country it lists, so percentages can add to more than 100. Years differ by funder.

UK Research and Innovation records no recipient country, so its grants count as "No country recorded".

![Grant recipient country, grants, 1998 to 2027, world map](figures/grants_by_country_map.svg)

### 4.6 Records that mention sex

Most records name neither sex. The table covers the 85 conditions that are not tied to female or male anatomy or pregnancy.

| Record type | Years | Female only | Male only | Both | No sex term |
|---|---:|---:|---:|---:|---:|
| Papers (title or abstract) | 2000 to 2026 | 1,754,410 | 1,238,578 | 1,066,795 | 15,367,271 |
| US applications (indication text) | 1942 to 2026 | 37 | 3 | 29 | 1,846 |
| EU medicines (indication text) | 1995 to 2026 | 11 | 0 | 29 | 970 |
| Grants (title and abstract where read) | 1998 to 2027 | 3,363 | 605 | 5,053 | 131,982 |

<!-- END:results -->

<!-- BEGIN:claims -->

### 4.7 Female-linked and male-linked conditions relative to burden

For publications, research funding and drugs, none of the 44 median and pooled multiples that can be estimated differs from random relabelling at the 5% level, and every 95% interval includes 1. The intervals are wide, so these results do not show that the two sides are equal.

Median female-to-male multiple per unit of burden (95% interval):

| Measure | A (4 v 3) | B (5 v 3) | C (9 v 28) | D (14 v 31) |
|---|---|---|---|---|
| NIH award dollars a year | 1.41 (0.28 to 20.83) | 1.30 (0.28 to 11.56) | 1.27 (0.12 to 3.77) | 2.05 (0.67 to 3.90) |
| Papers a year, 2019 to 2023 | 0.67 (0.39 to 1.81) | 0.72 (0.39 to 1.82) | 1.52 (0.14 to 5.89) | 1.67 (0.85 to 3.25) |
| FDA applications, all years | 0.99 (0.31 to 1.89) | 0.87 (0.34 to 1.89) | 0.84 (0.35 to 16.06) | 1.48 (0.39 to 7.34) |
| FDA applications, 2015 to 2025 | n/e | n/e | 0.85 (0.13 to 20.96) | 1.57 (0.40 to 13.60) |
| Distinct active ingredients, FDA | 0.63 (0.20 to 2.15) | 0.61 (0.20 to 1.69) | 0.74 (0.22 to 14.14) | 1.10 (0.35 to 6.24) |
| EU medicines | n/e | n/e | 0.22 (0.00 to 16.69) | 0.68 (0.10 to 12.86) |
| Distinct active ingredients, EU | n/e | n/e | 0.22 (0.00 to 18.68) | 0.75 (0.10 to 9.30) |

Columns give the definition and the number of female-side and male-side conditions. n/e: not estimable, because the interval has no upper limit. Pooled multiples lead to the same reading and are published with the data.

The same medians using the other burden region (global in place of US and EU, US in place of global):

| Measure | A (4 v 3) | B (5 v 3) | C (9 v 28) | D (14 v 31) |
|---|---|---|---|---|
| NIH award dollars a year | 0.39 (0.28 to 3.96) | 0.45 (0.28 to 4.64) | 0.97 (0.07 to 3.23) | 1.18 (0.62 to 2.65) |
| Papers a year, 2019 to 2023 | 1.81 (0.56 to 16.23) | 1.77 (0.60 to 16.23) | 1.33 (0.19 to 3.40) | 1.55 (0.81 to 3.18) |
| FDA applications, all years | 0.27 (0.08 to 1.26) | 0.43 (0.08 to 1.13) | 1.19 (0.24 to 37.92) | 1.06 (0.37 to 8.09) |
| FDA applications, 2015 to 2025 | n/e | n/e | 1.13 (0.08 to 52.99) | 1.45 (0.29 to 22.57) |
| Distinct active ingredients, FDA | 0.47 (0.05 to 0.99) | 0.64 (0.06 to 0.98) | 0.74 (0.21 to 33.17) | 0.66 (0.26 to 7.99) |
| EU medicines | n/e | n/e | 0.25 (0.00 to 61.88) | 1.52 (0.05 to 20.39) |
| Distinct active ingredients, EU | n/e | n/e | 0.23 (0.00 to 47.28) | 1.16 (0.04 to 16.54) |

Before dividing by burden, the female-side total depends on the definition: under A it is higher on some measures and lower on others; under B it is higher on every measure; under C and D it is lower on every measure.

Totals before dividing by burden (female side / male side):

| Measure | A | B | C | D |
|---|---|---|---|---|
| Conditions | 8 / 5 | 9 / 5 | 16 / 31 | 25 / 36 |
| NIH award dollars a year | $0.82 billion / $0.47 billion | $1.66 billion / $0.47 billion | $2.94 billion / $5.56 billion | $4.59 billion / $6.03 billion |
| Papers a year, 2019 to 2023 | 47,821 / 21,128 | 91,359 / 21,128 | 181,724 / 267,485 | 273,083 / 288,613 |
| FDA applications, all years | 71 / 82 | 158 / 82 | 333 / 614 | 491 / 696 |
| FDA applications, 2015 to 2025 | 35 / 35 | 84 / 35 | 112 / 279 | 196 / 314 |
| Distinct active ingredients, FDA | 50 / 43 | 102 / 43 | 200 / 411 | 302 / 454 |
| EU medicines | 47 / 43 | 98 / 43 | 140 / 334 | 238 / 377 |
| Distinct active ingredients, EU | 39 / 25 | 69 / 25 | 80 / 251 | 149 / 276 |

Across 80 conditions, those with more NIH funding also tend to have more FDA applications (rank correlation 0.57, where 1 means the same ordering). This is an association and does not show that funding determines approvals.

<!-- END:claims -->

## 5. Discussion

These records do not support a general statement either way about whether conditions affecting women receive less research and funding, or have fewer drugs, than conditions affecting men. Relative to burden, the multiples fall on both sides of 1, and none differs from a random relabelling. Raw totals depend on which conditions are included. Under the broadest definition (D), female-linked conditions receive $4.59 billion a year in NIH awards against $6.03 billion for male-linked ones, account for about 273,000 publications a year against 289,000, and have 491 FDA applications against 696, across 25 female-linked and 36 male-linked conditions. Adding breast cancer to the conditions of the sex organs and pregnancy (B) puts the female side ahead on raw totals.

The choice of burden matters as much. Dividing by global rather than US burden moves the median multiple for definition A from 1.41 to 0.39 for NIH award dollars, from 0.99 to 0.27 for FDA applications and from 0.63 to 0.47 for distinct active ingredients. Some intervals for definitions A and B then lie wholly below 1, but with so few conditions none passes the relabelling test. Publications move the same way, from 1.81 with US burden to 0.67 with global burden. The unit counted matters too: with US burden, the multiple for FDA approvals under definition A is 0.99 when applications are counted and 0.63 when active ingredients are.

Earlier work reaches its results by other routes. Mirin used the NIH's own spending categories [@mirin2021], whereas this atlas matches award text to conditions and credits each award in full to every condition it names, so our funding multiples neither confirm nor refute that analysis. For approvals, the closest comparison with Zaaijer and Groen [@zaaijer2026] is definition C from 2015 to 2025, where the median multiple per unit of burden is 0.85 with an interval of 0.13 to 20.96, too wide to agree or disagree with their ratio of 1.5.

This study has limitations. Matching by words is imperfect, particularly for grants. Grant and approval matches were checked by an AI model rather than by people, and publication matches were not checked, so counts are not exact totals. Definition A rests on very few conditions, and menopause, contraception and infertility are not on the condition list. Coverage of company funding and of activity outside the US, EU and UK is limited.

## 6. Conclusion

The atlas places publications, drug approvals and research grants for 100 conditions on one list and keeps cancers by type. For publications, funding and drugs, what a comparison of conditions affecting women and men shows depends on which conditions are included, whose burden they are divided by and what is counted. The atlas lets a reader see which of these choices a given statement rests on.

## 7. Statements

- **Data availability:** the aggregate data, code, search terms and sex mapping are available in the [project repository](https://github.com/pikulsomesh/sex-stratified-biomedical-activity-atlas), which is updated monthly. WHO burden estimates are available from WHO under its own terms and are not redistributed.
- **Funding:** the author received no funding for this work.
- **Competing interests:** the author declares no competing interests.
- **Use of AI:** AI tools were used to search the literature, collect and analyze the data, write code, and draft the manuscript; all materials were reviewed and authorized by the author.

## References

## Appendix: all conditions

<!-- BEGIN:appendix -->

All 100 conditions, 2022 to 2025. A zero means that no record matched the condition's search terms. Conditions marked * are also part of maternal conditions.

| Condition | Category | Papers | US applications | EU medicines | Grant-years |
|---|---:|---:|---:|---:|---:|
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
