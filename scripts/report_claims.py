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
import collections
import csv
import json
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
    """The multiple and its interval. A comparison whose interval has no upper limit
    cannot be read either way."""
    if entry["high"] is None or entry["ratio"] is None:
        return "n/e"
    return f"{shown(entry['ratio'])} ({shown(entry['low'])} to {shown(entry['high'])})"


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


def finding_sentence(d: dict, main: list[dict], below: int, apart: int) -> str:
    """The headline of the main comparison; publications join it when they read the same way."""
    papers = [c for c in d["comparisons"] if c["measure"] == "papers" and c["burden"] == "main"
              and c["low"] is not None and c["high"] is not None]
    if papers and not below and not apart \
            and all(c["p"] >= 0.05 and c["low"] <= 1 <= c["high"] for c in papers):
        return (f"For publications, research funding and drugs, none of the {len(main) + len(papers)} median "
                "and pooled multiples that can be estimated differs from random relabelling at the 5% level, "
                "and every 95% interval includes 1.")
    return (f"For research funding and drugs, {below or 'none'} of the {len(main)} median and pooled multiples "
            "that can be estimated differ from random relabelling at the 5% level, and "
            + ("every 95% interval includes 1." if not apart else f"{apart} 95% intervals exclude 1.")
            + publication_sentence(d))


def direction_sentence(d: dict, total: dict) -> str:
    """Which side has the larger raw total, definition by definition."""
    said = collections.defaultdict(list)
    for x, _, _ in DEFS:
        pairs = [(total[(m["id"], x)]["female"], total[(m["id"], x)]["male"]) for m in d["measures"]]
        if all(f > m for f, m in pairs):
            said["is higher on every measure"].append(x)
        elif all(f < m for f, m in pairs):
            said["is lower on every measure"].append(x)
        else:
            said["is higher on some measures and lower on others"].append(x)
    parts = [f"under {' and '.join(letters)} it {words}" for words, letters in said.items()]
    text = "; ".join(parts)
    return "Before dividing by burden, the female-side total depends on the definition: " + text + "."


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
            and c["low"] is not None and c["high"] is not None]
    below = sum(c["p"] < 0.05 for c in main)
    apart = sum(c["low"] > 1 or c["high"] < 1 for c in main)
    link = {(x["x"], x["y"]): x for x in read(results / "activity_links.csv")}[("nih_usd", "fda")]
    note = ("Columns give the definition and the number of female-side and male-side conditions. "
            "n/e: not estimable, because the interval has no upper limit.")
    if not apart:
        note += " Pooled multiples lead to the same reading and are published with the data."
    md = [
        "### 4.7 Female-linked and male-linked conditions relative to burden", "",
        finding_sentence(d, main, below, apart)
        + " The intervals are wide, so these results do not show that the two sides are equal.", "",
        "Median female-to-male multiple per unit of burden (95% interval):", "",
    ]
    md += table(head, rows("main"))
    md += ["", note, "",
           "The same medians using the other burden region (global in place of US and EU"
           + (", US in place of global):" if d["includes_research"] else "):"), ""]
    md += table(head, rows("other"))
    md += ["", direction_sentence(d, total), "",
           "Totals before dividing by burden (female side / male side):", ""]
    md += table(head[:1] + letters, [["Conditions"] + [
        f"{total[(first, x)]['n_female']} / {total[(first, x)]['n_male']}" for x in letters]] + [[m["label"]] + [
        f"{money_or_count(total[(m['id'], x)]['female'], m['unit'])} / "
        f"{money_or_count(total[(m['id'], x)]['male'], m['unit'])}" for x in letters] for m in d["measures"]])
    md += ["", f"Across {link['conditions']} conditions, those with more NIH funding also tend to have more FDA "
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
