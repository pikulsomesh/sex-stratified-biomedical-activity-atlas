## Search strategy and sensitivity checks

This section states how records are found, what each check measures and how to report the results. "Term" means a word or phrase sent to a search. Medical Subject Headings (MeSH) is the controlled vocabulary of the US National Library of Medicine (NLM); a MeSH check tag is a standard heading, such as Female or Male, that records the sex of study subjects. Recall is the share of relevant records that a search finds, and precision is the share of found records that are relevant.

### Condition terms

Each condition is searched by its name and synonyms from the condition list. A name with a bracketed part is searched as two phrases. For names ending in "cancer", the forms "... carcinoma", "... neoplasm" and "cancer of the ..." are added; this is a rule of this project, not taken from a published filter, and the `name_only` count shows what the synonyms and added forms contribute. Approval and grant matching also accepts a plural "s". Sources map diseases differently: one study reported 94.9% article-level accuracy for a large language model and 67.0% for a code crosswalk, both checked for cardiovascular diseases only [@schmallenbach2025], so matching is checked rather than assumed.

For PubMed, each condition with a MeSH identifier is also searched by its heading, which by default includes narrower headings [@nlmretrieval]. Phrases are searched as adjacent words in any order. The counts give the recall and precision of the text terms measured against MeSH indexing. Indexing is not ground truth: it has been automated for all MEDLINE journals since April 2022, with human review of selected sets [@nlmindexfaq], so results are also split at 2022.

### Sex terms in papers

Three kinds of measure are reported and are not interchangeable.

1. **Sex mentioned:** female, male or sex words in a title or abstract (OpenAlex). Published MEDLINE filters built on such words vary widely in performance. The sex-specific filter of Moerman and colleagues had 83% recall and 65% precision on their validation set [@moerman2009]. In a later test on health promotion topics, their title and abstract keyword filter had 49.5% recall and 40.8% precision [@lorenzetti2017]. Neither figure is a measurement of the atlas's own queries.
2. **Sex of subjects recorded:** MeSH Female and Male check tags among records also indexed Humans (PubMed). Using MeSH as a proxy for sex reporting follows Sugimoto and colleagues [@sugimoto2019]. In the later test the Female check tag alone had high recall (90.1%) and low precision (25.0%) for sex-specific studies [@lorenzetti2017]. NLM applies the tags even when the subject is inherently male or female [@nlmchecktags], so tag shares for anatomical conditions say nothing about reporting. Automated indexing may assign the tags differently from people [@chen2023].
3. **Sex analysed:** phrases such as "sex differences" or "sex factors" (OpenAlex) and the headings Sex Factors and Sex Characteristics (PubMed). "Sex Factors" was the most precise single term in the later test [@lorenzetti2017]. Including both sexes is not the same as analysing by sex [@woitowich2020], and a claimed difference need not rest on a tested interaction [@garciasifuentes2021].

The `any_sex_word` count adds "sex" and "gender" to the female and male words, and `sexes_together` counts female and male words within eight words of each other; both adapt lines of the Moerman filter [@moerman2009]. OpenAlex has no word-frequency rule, so the filter cannot be reproduced there in full.

### Sex terms in approvals and grants

Approval text counts female and male words only in sentences that state the use, and "both sexes" counts as both. A separate flag records whether a label's clinical sections mention sex or gender; it does not show that results were stratified. A study of 39 approvals from 2019 and 2020 found sex-stratified safety results in 1 label and efficacy results in 20.5% [@hong2022].

Grant records count a sex when its words appear in the title, at least four times in the abstract, or close to words for the other sex. This adapts the Moerman filter [@moerman2009], which was built and tested on MEDLINE abstracts, not grant abstracts.

### Checking the matches

`scripts/sample_for_review.py` draws a repeatable sample of matched approvals and grants for hand labeling. Hand classification of awards has been used before [@head2016]. Report the share judged correct, with the number checked, for each source.

### Reporting rules

- Give numerator and denominator with every share.
- Lead with per-condition counts and the median condition of each group. One record can match several conditions, so a sum over conditions counts condition-record pairs, not unique records. Where a sum is shown, say so beside it, leave out conditions nested inside another listed condition, and never present it as a total of papers, products or grants. The US National Institutes of Health likewise notes that its own spending categories overlap and cannot be added [@nihrcdc2026].
- Keep "mentioned", "subjects recorded" and "analysed" in separate columns [@woitowich2020; @garciasifuentes2021].
- Say that the atlas counts records, not participants. In earlier trial work, results differed between counting each study once and counting each participant once [@feldman2019].
