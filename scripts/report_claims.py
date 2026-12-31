#!/usr/bin/env python3
"""Turn the result tables of analyze_claims.py into config/claims.json (read by the
website) and the paper section between the claims markers.

Only female-to-male multiples and counts are written: no per-condition ratios or
group DALY totals, which would let a reader work the WHO values back out.

    python3 scripts/report_claims.py --results <folder outside the repository>
"""
import argparse
import csv
import json
import statistics as st
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BEGIN, END = "<!-- BEGIN:claims -->", "<!-- END:claims -->"

DEFS = [("A", "A female anatomy vs male anatomy", "Sex organs and pregnancy"),
        ("B", "B female anatomy + breast vs male anatomy", "The same, plus breast cancer"),
        ("C", "C female-skewed vs male-skewed", "Conditions more common in one sex"),
        ("D", "D all female vs all male", "All female-linked against all male-linked")]
MEASURES = [("nih_usd", "funding", "US NIH award dollars"),
            ("papers", "research", "Papers, 2019 to 2023"),
            ("fda", "drugs", "FDA applications, all years"),
            ("fda_recent", "drugs", "FDA applications, 2015 to 2025"),
            ("ema", "drugs", "EU centrally authorised medicines")]
MAIN_MEASURE = {"funding": "nih_usd", "research": "papers", "drugs": "fda"}
CLAIM_TEXT = {"funding": "Less funding", "research": "Less research", "drugs": "Fewer drugs"}


def read(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def verdict(row):
    """Stated rule on the share of analysis choices pointing one way."""
    n = int(row["choices"])
    lower, higher = int(row["female_lower"]) / n, int(row["female_higher"]) / n
    if lower >= 0.8:
        return "supported"
    if lower >= 0.65:
        return "mostly supported"
    if higher >= 0.8:
        return "not supported"
    if higher >= 0.65:
        return "mostly not supported"
    return "cannot tell"


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    return out + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", required=True, type=Path)
    ap.add_argument("--repo", type=Path, default=ROOT)
    args = ap.parse_args()
    r = args.results
    run = json.loads((r / "run.json").read_text())
    summary = {(x["claim"], x["definition"][0], x["metric"]): x for x in read(r / "robustness_summary.csv")}
    main_rows = {(x["metric"], x["definition"][0]): x for x in read(r / "per_burden_by_definition.csv")
                 if x["subset"] == "all"}
    cancers = {(x["metric"], x["definition"][0]): x for x in read(r / "per_burden_by_definition.csv")
               if x["subset"] == "cancers only"}
    counts = read(r / "group_counts.csv")[0]
    links = {(x["x"], x["y"]): x for x in read(r / "activity_links.csv")}
    countries = read(r / "countries_by_condition.csv")

    verdicts = [{"claim": c, "definition": d, "definition_text": text,
                 "verdict": verdict(summary[(c, d, MAIN_MEASURE[c])])}
                for c in MAIN_MEASURE for d, _, text in DEFS]
    multiples = []
    for m, claim, label in MEASURES:
        for d, _, text in DEFS:
            x, s = main_rows[(m, d)], summary[(claim, d, m)]
            multiples.append({"measure": m, "label": label, "claim": claim, "definition": d,
                              "median": float(x["median_ratio"]), "pooled": float(x["pooled_ratio"]),
                              "size_adjusted": float(x["vs_burden_fit_ratio"]),
                              "choices_lower": int(s["female_lower"]), "choices_equal": int(s["about_equal"]),
                              "choices_higher": int(s["female_higher"])})
    cell = {(v["claim"], v["definition"]): v["verdict"] for v in verdicts}
    mult = {(v["measure"], v["definition"]): v for v in multiples}
    med = lambda k: st.median(float(x[k]) for x in countries)
    a = lambda m: float(cancers[(m, "A")]["median_ratio"])
    extra = {"cancers": {m: a(m) for m in ("nih_usd", "papers", "fda")},
             "links": {"conditions": int(links[("nih_usd", "fda")]["conditions"]),
                       "nih_fda": float(links[("nih_usd", "fda")]["spearman_raw"]),
                       "papers_fda": float(links[("papers", "fda")]["spearman_raw"])},
             "groups": {k: int(v) for k, v in counts.items() if k != "mapping"}}
    (args.repo / "config" / "claims.json").write_text(json.dumps(
        {**run, "verdicts": verdicts, "multiples": multiples, **extra}, indent=2) + "\n")

    md = [
        "### Testing three statements about conditions that affect women", "",
        f"Snapshot {run['snapshot']}, repository commit `{run['repository_commit'][:7]}`.", "",
        "A common remark is that diseases of women receive less funding and less research, and so have fewer drugs. "
        "We treat this as three statements to test: less funding, less research and fewer drugs. "
        "We report what the records show and make no statement about why.", "",
        "#### Measures", "",
        "*Burden* is the number of DALYs a condition causes, taken from the WHO Global Health Estimates for 2023. "
        "Each activity is divided by burden. Funding is the annual value of NIH awards, fiscal years 2023 to 2025, "
        "per US DALY. Research is the number of papers per year, 2019 to 2023, per global DALY. Drugs are new drug and "
        "biologics applications approved by the FDA and still marketed, per US DALY, and centrally authorised medicines "
        "in the EU, per EU DALY. An application is not the same as a distinct drug.", "",
        "#### Which conditions count", "",
        "\"Diseases of women\" can mean several sets, so each is reported. "
        "**A**: conditions of the sex organs and pregnancy, female against male. "
        "**B**: A with breast cancer added to the female side. "
        "**C**: conditions whose burden rate is higher in one sex under the atlas mapping rule, breast cancer excluded. "
        "**D**: A, B and C together. Endometriosis, uterine fibroids and polycystic ovary syndrome have no burden figure "
        "of their own, so they are in none of the per-burden comparisons.", "",
        f"The mapping places {counts['F_anat']} conditions under female anatomy, {counts['M_anat']} under male anatomy, "
        f"{counts['F_skew']} as female-predominant besides breast cancer, {counts['M_skew']} as male-predominant and "
        f"{counts['shared']} as shared. Only conditions with a burden figure enter the comparisons.", "",
        "#### How each comparison is made", "",
        "A *multiple* is the female value divided by the male value: below 1 means less on the female side. "
        "It is computed three ways: from the *median* (the middle condition of each group), from the *pooled* figure "
        "(group total activity over group total DALYs) and *size-adjusted* (each condition against what is typical "
        "for its burden, from a straight-line fit of the logarithm of activity on the logarithm of burden). "
        "An *analysis choice* is one combination of these three, the burden region (US or global, EU or global), the "
        "mapping (the atlas rule at a cut-off of 1.5, the same rule at 1.25 or 1.85, US rates, or case counts where a source gives them) and the condition set "
        "(all, or leaving out conditions whose search terms are known to be weak or are everyday words). "
        "A statement is called *supported* when at least 80 percent of choices show less on the female side, "
        "*mostly supported* from 65 percent, *not supported* when at least 80 percent show more, *mostly not supported* "
        "from 65 percent, and *cannot tell* otherwise. This is a description of agreement, not a statistical test.", "",
        "#### Results", "",
    ]
    md += table(["Statement"] + [f"{d}. {t}" for d, _, t in DEFS],
                [[CLAIM_TEXT[c]] + [cell[(c, d)] for d, _, _ in DEFS] for c in MAIN_MEASURE])
    md += ["", "Female-to-male multiples (median / pooled / size-adjusted), atlas mapping rule:", ""]
    md += table(["Measure", "A", "B", "C", "D"],
                [[label] + ["{median:.2f} / {pooled:.2f} / {size_adjusted:.2f}".format(**mult[(m, d)]) for d, _, _ in DEFS]
                 for m, _, label in MEASURES])
    md += ["", "Analysis choices with the female side lower / within 10 percent / higher:", ""]
    md += table(["Measure", "A", "B", "C", "D"],
                [[label] + ["{choices_lower} / {choices_equal} / {choices_higher}".format(**mult[(m, d)]) for d, _, _ in DEFS]
                 for m, _, label in MEASURES])
    md += ["", "#### Cancers of the sex organs", "",
           "Cancers of the cervix, ovary and uterus against cancers of the prostate and testis give median multiples of "
           f"{a('nih_usd'):.2f} for NIH dollars, {a('papers'):.2f} for papers and {a('fda'):.2f} for FDA applications.", "",
           "#### Do research and drugs go together?", "",
           f"Across {links[('nih_usd', 'fda')]['conditions']} conditions, those with more NIH money or more papers also "
           f"have more FDA applications (rank correlation {links[('nih_usd', 'fda')]['spearman_raw']} and "
           f"{links[('papers', 'fda')]['spearman_raw']}, where 1 means the same ordering), also with burden held fixed. "
           "This is an association. These records cannot show that less research leads to fewer drugs.", "",
           "#### Countries", "",
           f"For the middle condition, the US accounts for {med('us_share_papers'):.0%} of author-country entries and "
           f"{med('us_share_dalys'):.0%} of DALYs. Countries that each supply under 1 percent of a condition's papers hold "
           f"{med('dalys_in_countries_under_1pct_of_papers'):.0%} of its DALYs. The author country is unknown for "
           f"{med('unknown_country_share'):.0%}.", "",
           "#### Limits", "",
           "- Records are matched to conditions by words, which misses some and includes passing mentions.",
           "- A whole NIH award is credited to every condition it mentions. Mirin (2021) used the NIH's own spending "
           "categories and reported that in 25 of 34 sex-dominant diseases, a female-dominant one was funded below what "
           "its burden predicts or a male-dominant one above it [@mirin2021].",
           "- Burden is measured in DALYs only. Deaths are not analysed.",
           "- FDA dates are an application's first approval, not the date a use was added. Products no longer marketed are not counted.",
           "- Conditions without their own burden figure, among them several female-skewed ones, are left out.",
           "- Menopause, contraception and infertility are not in the condition list.",
           "- Group A compares very few conditions.", ""]
    paper = args.repo / "paper" / "manuscript.md"
    text = paper.read_text(encoding="utf-8")
    block = f"{BEGIN}\n\n" + "\n".join(md) + f"\n{END}"
    if BEGIN in text:
        text = text[:text.index(BEGIN)] + block + text[text.index(END) + len(END):]
    else:
        at = text.index("## 5. ")
        text = text[:at] + block + "\n\n" + text[at:]
    paper.write_text(text, encoding="utf-8")
    for v in verdicts:
        print(v["claim"], v["definition"], v["verdict"])


if __name__ == "__main__":
    main()
