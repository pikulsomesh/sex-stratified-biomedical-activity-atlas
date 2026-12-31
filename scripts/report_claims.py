#!/usr/bin/env python3
"""Turn the result tables of analyze_claims.py into config/claims.json (read by the
website) and the paper section between the claims markers.

Only female-to-male multiples, their intervals and raw record totals are written:
no per-condition ratios or group DALY totals, which would let a reader work the WHO
values back out.

    python3 scripts/report_claims.py --results <folder outside the repository>

--without-research leaves out the statement about papers, for a snapshot whose
publication counts are due to be collected again.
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
# metric, statement, label, burden used in the main comparison, raw total unit
MEASURES = [("nih_usd", "funding", "NIH award dollars a year", "US", "US dollars"),
            ("papers", "research", "Papers a year, 2019 to 2023", "global", "papers"),
            ("fda", "drugs", "FDA applications, all years", "US", "applications"),
            ("fda_recent", "drugs", "FDA applications, 2015 to 2025", "US", "applications"),
            ("fda_ingr", "drugs", "Distinct active ingredients, FDA", "US", "ingredients"),
            ("ema", "drugs", "EU medicines", "EU", "medicines"),
            ("ema_ingr", "drugs", "Distinct active ingredients, EU", "EU", "ingredients")]
STATEMENTS = {"funding": "less funding", "research": "less research", "drugs": "fewer drugs"}


def read(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def number(value):
    value = float(value)
    return None if value == float("inf") else round(value, 3)


def shown(value):
    return "no upper limit" if value is None else f"{value:.2f}"


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    return out + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]


def interval(entry):
    """The multiple and its interval, with the number of conditions on each side. A
    comparison whose interval has no upper limit cannot be read either way."""
    sides = f"{entry['n_female']} and {entry['n_male']} conditions"
    if entry["high"] is None or entry["ratio"] is None:
        return f"too uncertain to compare ({sides})"
    return f"{shown(entry['ratio'])} ({shown(entry['low'])} to {shown(entry['high'])}); {sides}"


def money_or_count(value, unit):
    if unit == "US dollars":
        return f"${value / 1e9:.2f} billion"
    return f"{value:,.0f}"


def collect(results: Path, without_research: bool) -> dict:
    run = json.loads((results / "run.json").read_text())
    measures = [m for m in MEASURES if not (without_research and m[1] == "research")]
    found = read(results / "chance.csv")
    measures = [m for m in measures if any(r["metric"] == m[0] for r in found)]
    wanted = {m[0] for m in measures}
    comparisons = []
    for row in found:
        if row["metric"] not in wanted:
            continue
        comparisons.append({
            "measure": row["metric"], "definition": row["definition"][0],
            "burden": "main" if row["burden"] == "main" else "other",
            "estimator": row["estimator"], "ratio": number(row["ratio"]),
            "low": number(row["low"]), "high": number(row["high"]),
            "p": round(float(row["p"]), 4),
            "n_female": int(row["n_female"]), "n_male": int(row["n_male"])})
    totals = [{"measure": r["metric"], "definition": r["definition"][0],
               "n_female": int(r["n_female"]), "n_male": int(r["n_male"]),
               "female": float(r["female"]), "male": float(r["male"])}
              for r in read(results / "raw_totals.csv") if r["metric"] in wanted]
    main = [c for c in comparisons if c["burden"] == "main" and c["high"] is not None]
    counts = read(results / "group_counts.csv")[0]
    return {**run, "includes_research": not without_research,
            "definitions": {d: text for d, _, text in DEFS},
            "measures": [{"id": m, "statement": s, "label": label, "burden": burden, "unit": unit}
                         for m, s, label, burden, unit in measures],
            "comparisons": comparisons, "totals": totals,
            "tests": len(main), "tests_below_5_percent": sum(c["p"] < 0.05 for c in main),
            "groups": {k: int(v) for k, v in counts.items() if k != "mapping"}}


def paper_section(d: dict, results: Path) -> str:
    cell = {(c["measure"], c["definition"], c["burden"], c["estimator"]): c for c in d["comparisons"]}
    total = {(t["measure"], t["definition"]): t for t in d["totals"]}
    letters = [x for x, _, _ in DEFS]
    head = ["Measure"] + [f"{x}. {t}" for x, _, t in DEFS]
    rows = lambda burden, estimator: [
        [m["label"]] + [interval(cell[(m["id"], x, burden, estimator)]) for x in letters]
        for m in d["measures"]]
    counts = d["groups"]
    links = {(x["x"], x["y"]): x for x in read(results / "activity_links.csv")}
    countries = read(results / "countries_by_condition.csv")
    median = lambda k: st.median(float(x[k]) for x in countries)
    words = [STATEMENTS[m] for m in dict.fromkeys(m["statement"] for m in d["measures"])]
    statements = " and ".join([", ".join(words[:-1]), words[-1]] if len(words) > 1 else words)
    md = [
        "### Comparing conditions that affect women with conditions that affect men", "",
        f"Snapshot {d['snapshot']}, repository commit `{d['repository_commit'][:7]}`.", "",
        "A common remark is that diseases of women receive less funding and less research, and so have fewer drugs. "
        f"We compare what the records show for {statements}. We report multiples with their uncertainty and make no "
        "statement about why.", "",
    ]
    if not d["includes_research"]:
        md += ["Research publications are not compared here: publication counts are due to be collected again with "
               "the current term lists.", ""]
    md += [
        "#### Measures", "",
        "*Burden* is the number of DALYs a condition causes, taken from the WHO Global Health Estimates for 2023. "
        "Each activity is divided by burden. Funding is the annual value of NIH awards, fiscal years 2023 to 2025. "
        + ("Research is the number of papers a year, 2019 to 2023. " if d["includes_research"] else "")
        + "Drugs are new drug and biologics applications approved by the FDA and still marketed, centrally "
        "authorised medicines in the EU, and the distinct active ingredients each set contains (salt forms and "
        "biosimilar name suffixes removed). Generics are not counted in either; biosimilars are counted in both. "
        "The EMA file has no field for hybrid medicines, so any are counted. "
        "NIH and FDA figures are divided by US DALYs, EU figures by the DALYs of the 27 European Union member states (EU-27)"
        + (" and papers by global DALYs." if d["includes_research"] else "."), "",
        "#### Which conditions count", "",
        "\"Diseases of women\" can mean several sets, so each is reported. "
        "**A**: conditions of the sex organs and pregnancy, female against male. "
        "**B**: A with breast cancer added to the female side. "
        "**C**: conditions whose burden rate is higher in one sex under the atlas mapping rule, breast cancer excluded. "
        "**D**: A, B and C together. Endometriosis, uterine fibroids and polycystic ovary syndrome have no burden "
        "figure of their own, so they are in none of the per-burden comparisons.", "",
        f"The mapping places {counts['F_anat']} conditions under female anatomy, {counts['M_anat']} under male "
        f"anatomy, {counts['F_skew']} as female-predominant besides breast cancer, {counts['M_skew']} as "
        f"male-predominant and {counts['shared']} as shared. Pre-eclampsia and postpartum haemorrhage are not counted separately, because "
        "maternal conditions contains them. Only conditions with a burden figure enter the comparisons.", "",
        "#### How each comparison is made", "",
        "A *multiple* is the female figure divided by the male figure: below 1 means less on the female side. The "
        "*median* multiple compares the middle condition of each group; the *pooled* multiple compares group total "
        "activity over group total DALYs. The interval in brackets is a 95 percent bootstrap interval (conditions "
        "redrawn with replacement within each side, 10,000 draws). The *p value* is the share of 10,000 random "
        "relabellings of the same conditions that give a multiple at least as far from 1. An interval that "
        "includes 1, or a large p value, means these conditions do not show a difference in either direction; it "
        "does not show that the two sides are equal.", "",
        "#### Results", "",
        f"Of {d['tests']} median and pooled multiples in the main comparison that have a limited interval, {d['tests_below_5_percent']} differ "
        f"from random labelling at the 5 percent level; about {round(d['tests'] * 0.05)} would be expected to by "
        "chance alone.", "",
        "Median multiple (95 percent interval):", "",
    ]
    md += table(head, rows("main", "median"))
    md += ["", "Pooled multiple (95 percent interval):", ""]
    md += table(head, rows("main", "pooled"))
    md += ["", "The result changes with whose burden is used. The same medians with the other burden region (global "
               "in place of US and EU, US in place of global):", ""]
    md += table(head, rows("other", "median"))
    md += ["", "Totals before dividing by burden (female side / male side):", ""]
    md += table(head, [["Conditions (female / male)"] + [
        f"{total[(d['measures'][0]['id'], x)]['n_female']} / {total[(d['measures'][0]['id'], x)]['n_male']}" for x in letters]] + [[m["label"]] + [
        f"{money_or_count(total[(m['id'], x)]['female'], m['unit'])} / "
        f"{money_or_count(total[(m['id'], x)]['male'], m['unit'])}" for x in letters] for m in d["measures"]])
    link = links[("nih_usd", "fda")]
    md += ["", "#### Do research funding and drugs go together?", "",
           f"Across {link['conditions']} conditions, those with more NIH money also have more FDA applications (rank "
           f"correlation {link['spearman_raw']}, where 1 means the same ordering). This is an association. These "
           "records cannot show that less funding leads to fewer drugs.", ""]
    if d["includes_research"]:
        md += ["#### Countries", "",
               f"For the middle condition, the US accounts for {median('us_share_papers'):.0%} of author-country "
               f"entries and {median('us_share_dalys'):.0%} of DALYs. Countries that each supply under 1 percent of "
               f"a condition's papers hold {median('dalys_in_countries_under_1pct_of_papers'):.0%} of its DALYs. The "
               f"author country is unknown for {median('unknown_country_share'):.0%}.", ""]
    md += ["#### Limits", "",
           "- Records are matched to conditions by words, which misses some and includes passing mentions.",
           "- A whole NIH award is credited to every condition it mentions, and in a check by an AI model about 3 in 10 matched NIH grants only mention the condition in passing (section 3.5). Mirin (2021) used the NIH's own spending "
           "categories and reported that in 25 of 34 sex-dominant diseases, a female-dominant one was funded below "
           "what its burden predicts or a male-dominant one above it [@mirin2021].",
           "- Burden is measured in DALYs only, from all-age counts. Deaths are not analysed.",
           "- Conditions with good treatments have fewer DALYs, which raises their drugs per DALY. These data cannot "
           "separate that.",
           "- FDA dates are an application's first approval, not the date a use was added.",
           "- Conditions without their own burden figure, among them several female-skewed ones, are left out.",
           "- Menopause, contraception and infertility are not in the condition list.",
           "- Group A compares very few conditions, and so does B on the male side. With fewer than five conditions on a side, "
           "read a multiple as a description of those conditions only.", ""]
    return "\n".join(md)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", required=True, type=Path)
    ap.add_argument("--repo", type=Path, default=ROOT)
    ap.add_argument("--without-research", action="store_true")
    args = ap.parse_args()
    data = collect(args.results, args.without_research)
    (args.repo / "config" / "claims.json").write_text(json.dumps(data, indent=1) + "\n")
    paper = args.repo / "paper" / "manuscript.md"
    text = paper.read_text(encoding="utf-8")
    block = f"{BEGIN}\n\n{paper_section(data, args.results)}\n{END}"
    if BEGIN in text:
        text = text[:text.index(BEGIN)] + block + text[text.index(END) + len(END):]
    else:
        at = text.index("## 5. ")
        text = text[:at] + block + "\n\n" + text[at:]
    paper.write_text(text, encoding="utf-8")
    print(f"{data['tests_below_5_percent']} of {data['tests']} main comparisons below p 0.05")


if __name__ == "__main__":
    main()
