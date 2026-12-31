#!/usr/bin/env python3
"""Turn the result tables of analyze_comparisons.py into config/comparisons.json (read by the
website) and the paper section between the comparisons markers.

Only female-to-male multiples, their intervals and raw record totals are written:
no per-condition ratios or group DALY totals, which would let a reader work the WHO
values back out.

    python3 scripts/report_comparisons.py --results <folder outside the repository>

--without-research leaves out the statement about papers, for a snapshot whose
publication counts are due to be collected again.
"""
import argparse
import collections
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "paper"))
import figures  # noqa: E402
import style  # noqa: E402
FIGURE_NAME = "Female-to-male multiples per unit of burden"
BEGIN, END = "<!-- BEGIN:comparisons -->", "<!-- END:comparisons -->"
DEFS = [("A", "A female anatomy vs male anatomy", "Sex organs and pregnancy"),
        ("B", "B female anatomy + breast vs male anatomy", "The same, plus breast cancer"),
        ("C", "C female-skewed vs male-skewed", "Conditions more common in one sex"),
        ("D", "D all female vs all male", "All female-linked against all male-linked")]
# metric, subject, label, burden used in the main comparison, raw total unit
MEASURES = [("nih_usd", "funding", "NIH award dollars a year", "US", "US dollars"),
            ("papers", "research", "Publications a year, 2019 to 2023", "global", "papers"),
            ("fda", "drugs", "FDA applications, all years", "US", "applications"),
            ("fda_recent", "drugs", "FDA applications, 2015 to 2025", "US", "applications"),
            ("fda_ingr", "drugs", "Distinct active ingredients, FDA", "US", "ingredients"),
            ("ema", "drugs", "EU medicines", "EU", "medicines"),
            ("ema_ingr", "drugs", "Distinct active ingredients, EU", "EU", "ingredients")]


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
    """The multiple and its interval. A comparison whose interval has no upper limit
    cannot be read either way."""
    if entry["ratio"] is None:
        return "n/e"
    high = "∞" if entry["high"] is None else shown(entry["high"])
    return f"{shown(entry['ratio'])} ({shown(entry['low'])} to {high})"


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
    main = [c for c in comparisons if c["burden"] == "main" and c["ratio"] is not None]
    counts = read(results / "group_counts.csv")[0]
    return {**run, "includes_research": not without_research,
            "definitions": {d: text for d, _, text in DEFS},
            "measures": [{"id": m, "subject": s, "label": label, "burden": burden, "unit": unit}
                         for m, s, label, burden, unit in measures],
            "comparisons": comparisons, "totals": totals,
            "tests": len(main), "tests_below_5_percent": sum(c["p"] < 0.05 for c in main),
            "groups": {k: int(v) for k, v in counts.items() if k != "mapping"}}


def publication_sentence(d: dict) -> str:
    found = [c for c in d["comparisons"] if c["measure"] == "papers" and c["burden"] == "main"
             and c["low"] is not None and c["high"] is not None]
    if not found:
        return ""
    below = [c for c in found if c["p"] < 0.05]
    if not below:
        return f" The same holds for the {len(found)} publication multiples."
    names = "; ".join(f"definition {c['definition']}, {c['estimator']} {shown(c['ratio'])} "
                      f"({shown(c['low'])} to {shown(c['high'])})" for c in below)
    return (f" For publications, {len(below)} of {len(found)} multiples differ from random "
            f"relabelling at that level: {names}.")


def includes_one(entry: dict) -> bool:
    return entry["low"] <= 1 and (entry["high"] is None or entry["high"] >= 1)


def finding_sentence(d: dict, main: list[dict], below: int, apart: int) -> str:
    """The headline of the main comparison; publications join it when they read the same way."""
    papers = [c for c in d["comparisons"] if c["measure"] == "papers" and c["burden"] == "main"
              and c["ratio"] is not None]
    regions = "US for NIH and FDA, EU for EU medicines" + (", global for publications" if papers else "")
    lead = f"With each measure divided by the burden of its own region ({regions}), "
    if papers and not below and not apart \
            and all(c["p"] >= 0.05 and includes_one(c) for c in papers):
        return (lead + f"none of the {len(main) + len(papers)} median and pooled multiples differs from "
                "random relabeling at the 5% level, and each of their 95% intervals includes 1.")
    return (lead + f"{below or 'none'} of the {len(main)} median and pooled multiples for research funding and "
            "drugs differ from random relabeling at the 5% level, and "
            + ("each of their 95% intervals includes 1." if not apart else f"{apart} of their 95% intervals exclude 1.")
            + publication_sentence(d))


def other_region_sentence(d: dict) -> list[str]:
    """Medians with the other region's burden whose interval excludes 1."""
    labels = {m["id"]: m["label"] for m in d["measures"]}
    found = [c for c in d["comparisons"] if c["burden"] == "other" and c["estimator"] == "median"
             and c["low"] is not None and c["high"] is not None and (c["high"] < 1 or c["low"] > 1)]
    if not found:
        return []
    by_measure = collections.defaultdict(list)
    for c in found:
        by_measure[c["measure"]].append(f"{c['definition']} ({shown(c['ratio'])})")
    names = "; ".join(f"for {labels[m][0].lower()}{labels[m][1:]} under {' and '.join(x)}"
                      for m, x in by_measure.items())
    passed = [c for c in found if c["p"] < 0.05]
    words = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten"]
    number_ = words[len(found)] if len(found) < len(words) else str(len(found))
    count = "One of these intervals excludes" if len(found) == 1 else f"{number_} of these intervals exclude"
    return ["", f"{count} 1: {names}. "
            + ("None of these multiples differs from random relabeling." if not passed
               else f"{len(passed)} of them differ from random relabeling at the 5% level.")]


def broadest_sentence(d: dict, cell: dict) -> str:
    """The range of the medians under the broadest definition."""
    found = sorted((cell[(m["id"], "D", "main", "median")]["ratio"], m["label"]) for m in d["measures"]
                   if cell[(m["id"], "D", "main", "median")]["ratio"] is not None)
    name = lambda label: label if label[:2].isupper() else label[0].lower() + label[1:]
    return (f"Under the broadest definition (D), the medians run from {shown(found[0][0])} for "
            f"{name(found[0][1])} to {shown(found[-1][0])} for {name(found[-1][1])}.")


def direction_sentence(d: dict, total: dict) -> str:
    """Which side has the larger raw total, definition by definition."""
    words = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight"]
    said = collections.defaultdict(list)
    for x, _, _ in DEFS:
        pairs = [(total[(m["id"], x)]["female"], total[(m["id"], x)]["male"]) for m in d["measures"]]
        higher, lower = sum(f > m for f, m in pairs), sum(f < m for f, m in pairs)
        equal = len(pairs) - higher - lower
        if higher == len(pairs):
            said["the female-linked side is larger on every measure"].append(x)
        elif lower == len(pairs):
            said["the male-linked side is larger on every measure"].append(x)
        else:
            text = f"the female-linked side is larger on {words[higher]} measures"
            if equal:
                text += f", equal on {words[equal]}"
            said[text + f" and smaller on {words[lower]}"].append(x)
    parts = [f"under {' and '.join(letters)} {text}" for text, letters in said.items()]
    return ("Which side has the larger total before dividing by burden, counting conditions without a burden estimate, "
            "depends on the definition: "
            + "; ".join(parts) + ".")


def paper_section(d: dict, results: Path) -> str:
    cell = {(c["measure"], c["definition"], c["burden"], c["estimator"]): c for c in d["comparisons"]}
    total = {(t["measure"], t["definition"]): t for t in d["totals"]}
    letters = [x for x, _, _ in DEFS]
    first = d["measures"][0]["id"]
    sides = [f"{cell[(first, x, 'main', 'median')]['n_female']} v {cell[(first, x, 'main', 'median')]['n_male']}"
             for x in letters]
    head = ["Measure"] + [f"{x} ({n})" for x, n in zip(letters, sides)]
    rows = lambda burden: [[m["label"]] + [interval(cell[(m["id"], x, burden, "median")]) for x in letters]
                           for m in d["measures"]]
    main = [c for c in d["comparisons"] if c["burden"] == "main" and c["measure"] != "papers"
            and c["ratio"] is not None]
    below = sum(c["p"] < 0.05 for c in main)
    apart = sum(not includes_one(c) for c in main)
    link = {(x["x"], x["y"]): x for x in read(results / "activity_links.csv")}[("nih_usd", "fda")]
    note = ("Columns give the definition and the number of female-side and male-side conditions. "
            "The symbol ∞ means that the interval has no upper end, because in some resamples the male side has no activity.")
    if not apart:
        note += " Pooled multiples lead to the same reading and are published with the data."
    md = [
        "### 4.7 Female-linked and male-linked conditions relative to burden", "",
        finding_sentence(d, main, below, apart), "",
        f'![{figures.ratio_caption(d)}](figures/multiples.svg "{FIGURE_NAME}")', "",
        "The intervals are wide, so these results do not show that the two sides are equal.", "",
        broadest_sentence(d, cell), "",
    ]
    md += table(head, rows("main"))
    md += ["", note, "",
           "Using the other burden region (global in place of US and EU"
           + (", and US in place of global)" if d["includes_research"] else ")") + " moves some medians up and "
           "others down.", ""]
    md += table(head, rows("other"))
    md += other_region_sentence(d)
    md += ["", direction_sentence(d, total), ""]
    md += table(head[:1] + letters, [["Conditions"] + [
        f"{total[(first, x)]['n_female']} / {total[(first, x)]['n_male']}" for x in letters]] + [[m["label"]] + [
        f"{money_or_count(total[(m['id'], x)]['female'], m['unit'])} / "
        f"{money_or_count(total[(m['id'], x)]['male'], m['unit'])}" for x in letters] for m in d["measures"]])
    md += ["", f"Across the {link['conditions']} conditions with a US burden estimate above zero, those with more NIH funding also tend to have more FDA "
           f"applications (rank correlation "
           f"{float(link['spearman_raw']):.2f}, where 1 means the same ordering). This is an association and does not "
           "show that funding determines approvals.", ""]
    return "\n".join(md)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", required=True, type=Path)
    ap.add_argument("--repo", type=Path, default=ROOT)
    ap.add_argument("--without-research", action="store_true")
    args = ap.parse_args()
    data = collect(args.results, args.without_research)
    (args.repo / "config" / "comparisons.json").write_text(json.dumps(data, indent=1) + "\n")
    paper = args.repo / "paper" / "manuscript.md"
    text = paper.read_text(encoding="utf-8")
    block = f"{BEGIN}\n\n{paper_section(data, args.results)}\n{END}"
    if BEGIN in text:
        text = text[:text.index(BEGIN)] + block + text[text.index(END) + len(END):]
    else:
        at = text.index("## 5. ")
        text = text[:at] + block + "\n\n" + text[at:]
    paper.write_text(text, encoding="utf-8")
    (args.repo / "paper" / "figures").mkdir(exist_ok=True)
    style.save(figures.ratio_chart(data), args.repo / "paper" / "figures" / "multiples.svg")
    print(f"{data['tests_below_5_percent']} of {data['tests']} main comparisons below p 0.05")


if __name__ == "__main__":
    main()
