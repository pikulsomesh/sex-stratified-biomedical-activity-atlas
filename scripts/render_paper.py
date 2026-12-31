#!/usr/bin/env python3
"""Fill the manuscript's results section and figures from a committed snapshot."""
from __future__ import annotations

import argparse
import collections
import re
import statistics
from pathlib import Path

import pipeline_common as pc
from figure_style import bar_chart, sex_split_chart, world_map

BEGIN, END = "<!-- BEGIN:results -->", "<!-- END:results -->"
# Main tables compare only complete years that every dated source covers.
WINDOW = (2022, 2025)
SOURCE_NAME = {"openalex": "OpenAlex", "fda": "openFDA", "ema": "EMA", "nih": "NIH RePORTER",
               "ukri": "UK Research and Innovation", "cordis": "CORDIS (EU)",
               "wellcome": "Wellcome", "gates": "Gates Foundation", "360giving": "360Giving"}
JURISDICTION = {"US": "United States", "EU_EEA": "EU and European Economic Area (EEA)"}
GROUPS = ["Female, by anatomy", "Female-predominant", "Shared by both sexes",
          "Male-predominant", "Male, by anatomy"]
BUCKET_LABEL = {
    "female_predominant_or_specific": "Female-specific or female-predominant",
    "male_predominant_or_specific": "Male-specific or male-predominant",
    "shared_or_sex_neutral": "Shared by both sexes",
    "unassigned_or_missing": "Unassigned or missing",
}


def cell(value) -> str:
    if value in ("", None):
        return "n/c"
    try:
        return f"{int(float(value)):,}"
    except ValueError:
        return str(value).replace("|", "/")


def total(rows, column):
    values = [pc.number(r[column]) for r in rows if r.get(column) not in ("", None)]
    return int(sum(values)) if values else ""


def table(headers: list[str], body: list[list]) -> str:
    lines = ["| " + " | ".join(headers) + " |",
             "|" + "|".join(["---"] + ["---:"] * (len(headers) - 1)) + "|"]
    lines += ["| " + " | ".join(str(v) for v in row) + " |" for row in body]
    return "\n".join(lines)


def group_of(row: dict) -> str:
    side = row["sex_bucket"].split("_")[0]
    if side == "shared":
        return "Shared by both sexes"
    if side not in ("female", "male"):
        return "Unassigned or missing"
    name = side.title()
    return f"{name}, by anatomy" if row["sex_basis"] == "anatomical" else f"{name}-predominant"


def window_counts(rows, column: str, keep=lambda r: True) -> dict[str, float] | None:
    """Sum of a by-year table inside the window, per condition; None if not collected."""
    rows = [r for r in rows if keep(r)]
    if not rows:
        return None
    out: collections.Counter = collections.Counter()
    for r in rows:
        if r["year"] and WINDOW[0] <= int(r["year"]) <= WINDOW[1]:
            out[r["condition_id"]] += pc.number(r[column])
    return out


def years_covered(rows, keep) -> str:
    years = [int(r["year"]) for r in rows if keep(r) and r["year"]]
    return f"{min(years)} to {max(years)}" if years else "n/c"


def sensitivity(summary, measures, nested) -> list[str]:
    """Medians by group when the rate cut-off moves; anatomy and cited rows stay put."""
    other = {r["condition_id"]: r
             for r in pc.read_csv(pc.ROOT / "config" / "sex_cutoff_labels.csv")}
    if not other:
        return []
    shown = [n for n in ("Papers", "US applications", "Grant-years") if measures[n] is not None]
    body = []
    for cutoff, column in (("1.25", "group_at_1_25"), ("1.5", None), ("1.85", "group_at_1_85")):
        groups = collections.defaultdict(list)
        for row in summary:
            cid = row["condition_id"]
            label = other.get(cid, {}).get(column or "", "")
            group = {"female": "Female-predominant", "male": "Male-predominant",
                     "both": "Shared by both sexes"}.get(label) or group_of(row)
            if cid not in nested:
                groups[group].append(cid)
        for group in GROUPS[1:4]:
            ids = groups[group]
            body.append([f"{cutoff}: {group}", len(ids)] + [
                f"{statistics.median(measures[n][i] for i in ids):,.0f}" if ids else "n/c"
                for n in shown])
    return [f"**Other cut-offs.** The groups decided by a rate change when the cut-off moves from "
            f"1.5. Medians per condition, {WINDOW[0]} to {WINDOW[1]}:",
            table(["Cut-off and group", "Conditions"] + [f"{n}, median" for n in shown], body)]


def results(month: str, folder: Path, figures: Path) -> str:
    summary = pc.read_csv(folder / "condition_summary.csv")
    coverage = pc.read_csv(folder / "coverage.csv")
    countries = pc.read_csv(folder / "country_counts.csv")
    approvals = pc.read_csv(folder / "approvals_by_year.csv")
    sources = pc.read_csv(folder / "source_rows.csv")
    base = f"../data/snapshots/{month}"
    note = f"Snapshot {month}. Sources and query links: data/snapshots/{month}/."
    out = [f"Snapshot identifier: **{month}**. Every table below is computed from files in "
           f"[`data/snapshots/{month}/`]({base}/), where each row carries its source link. "
           "\"n/c\" means not collected. A record that matches several conditions is counted "
           "under each, so sums over conditions count condition-record pairs, not unique records."]

    out.append("### Sources in this snapshot")
    out.append(table(["Source", "Status", "Records collected", "Retrieved (UTC)", "Link"], [
        [SOURCE_NAME.get(s["source"], s["source"]), s["status"].replace("_", " "), cell(s["records"]),
         s["retrieved_at"] or "n/c", f"<{s['source_url']}>"] for s in sources]))

    papers = pc.read_csv(folder / "papers_by_year.csv")
    grants = pc.read_csv(folder / "grants_by_year.csv")
    measures = {
        "Papers": window_counts(papers, "count", lambda r: r["query_variant"] == "condition_only"),
        "US applications": window_counts(approvals, "count", lambda r: r["jurisdiction"] == "US"),
        "EU medicines": window_counts(approvals, "count", lambda r: r["jurisdiction"] == "EU_EEA"),
        "Grant-years": window_counts(grants, "grant_count"),
    }
    # Rows that sit inside another row would be counted twice in a group.
    nested = {c["id"] for c in pc.load_conditions() if c.get("parent_id")}
    dated = {"Papers (publication year)": years_covered(
                 papers, lambda r: r["query_variant"] == "condition_only"),
             "US applications (approval year)": years_covered(
                 approvals, lambda r: r["jurisdiction"] == "US"),
             "EU medicines (authorisation year)": years_covered(
                 approvals, lambda r: r["jurisdiction"] == "EU_EEA")}
    for source in dict.fromkeys(r["source"] for r in grants):
        label = f"{SOURCE_NAME.get(source, source)} grants" + (
            " (US fiscal year)" if source == "nih" else " (start or award year)")
        dated[label] = years_covered(grants, lambda r, s=source: r["source"] == s)
    out.append("### Years covered")
    out.append(table(["Records", "Years in the data"], [list(i) for i in dated.items()]))
    out.append(f"The snapshot label {month} names the data month; sources were read on the dates "
               f"above. The next two tables use {WINDOW[0]} to {WINDOW[1]} only, the complete "
               "years every dated source covers. Grant-years count a grant once in each year it "
               "is recorded.")

    out.append(f"### Activity by the sex category of the condition, {WINDOW[0]} to {WINDOW[1]}")
    body = []
    for group in GROUPS:
        ids = [r["condition_id"] for r in summary
               if group_of(r) == group and r["condition_id"] not in nested]
        row = [group, len(ids)]
        for counts in measures.values():
            values = [counts[i] for i in ids] if counts is not None and ids else []
            row += [cell(sum(values)), f"{statistics.median(values):,.0f}"] if values else ["n/c"] * 2
        body.append(row)
    out.append(table(["Category of condition", "Conditions"] + [
        h for name in measures for h in (name, "Median per condition")], body))
    out.append("Sums count condition-record pairs, so a large condition can dominate a group; "
               "the median is the middle condition. Pre-eclampsia and postpartum haemorrhage are "
               "left out because maternal conditions already contains them.")
    out += sensitivity(summary, measures, nested)
    out.append(f"Source files: [`condition_summary.csv`]({base}/condition_summary.csv), "
               f"[`papers_by_year.csv`]({base}/papers_by_year.csv), "
               f"[`approvals_by_year.csv`]({base}/approvals_by_year.csv) and "
               f"[`grants_by_year.csv`]({base}/grants_by_year.csv).")

    out.append("### Sex recorded on the record itself")
    body, split = [], []
    for label, keys in (("Papers (sex terms in title or abstract)",
                         ("papers_female_terms", "papers_male_terms",
                          "papers_female_and_male_terms", "papers_no_sex_terms")),):
        female, male, both, none = (total(summary, k) for k in keys)
        if female != "":
            body.append([label, cell(female - both), cell(male - both), cell(both), cell(none)])
            split.append(("Papers", [female - both, male - both, both, none]))
    for label, prefix in (("US applications (indication text)", "fda"),
                          ("EU medicines (indication text)", "ema"),
                          ("Grants (title and abstract where read)", "grants")):
        values = [total(summary, f"{prefix}_{k}") for k in ("female", "male", "both", "none")]
        if values[0] != "":
            body.append([label, *map(cell, values)])
            split.append((label.split(" (")[0], values))
    out.append(table(["Record type", "Female only", "Male only", "Both", "No sex term"], body))
    if split:
        (figures / "sex_terms.svg").write_text(
            sex_split_chart("Sex terms named on records", split, note), encoding="utf-8")
        out.append(f"![Sex terms named on records, snapshot {month}](figures/sex_terms.svg)")
    out.append(f"Source file: [`condition_summary.csv`]({base}/condition_summary.csv).")

    out.append(f"### Cancers by type, {WINDOW[0]} to {WINDOW[1]}")
    cancers = sorted((r for r in summary if r["is_cancer"] == "true"),
                     key=lambda r: -(measures["Papers"] or {}).get(r["condition_id"], 0))
    out.append(table(["Cancer type", "Category", "Papers", "US applications", "EU medicines",
                      "Grant-years"], [
        [r["condition_name"], group_of(r)] + [
            "n/c" if counts is None else cell(counts[r["condition_id"]])
            for counts in measures.values()]
        for r in cancers]))
    out.append(f"Source file: [`condition_summary.csv`]({base}/condition_summary.csv).")

    out.append("### Countries")
    for dimension, title, slug in (
            ("paper_affiliation", "Author affiliation country (condition-paper pairs)",
             "papers_by_country"),
            ("grant_recipient", "Grant recipient country (condition-grant pairs)",
             "grants_by_country")):
        counter: collections.Counter = collections.Counter()
        for r in countries:
            if r["dimension"] == dimension:
                counter[r["country"]] += int(pc.number(r["count"]))
        if not counter:
            continue
        (figures / f"{slug}.svg").write_text(
            bar_chart(title, counter.most_common(15), note), encoding="utf-8")
        out.append(f"![{title}, snapshot {month}](figures/{slug}.svg)")
        placed = {code: n for code, n in counter.items() if len(code) == 2 and code != "EU"}
        (figures / f"{slug}_map.svg").write_text(
            world_map(title, placed, note), encoding="utf-8")
        out.append(f"![{title}, world map, snapshot {month}](figures/{slug}_map.svg)")
    by_jurisdiction: collections.Counter = collections.Counter()
    for r in approvals:
        by_jurisdiction[r["jurisdiction"]] += int(pc.number(r["count"]))
    out.append(table(["Approval jurisdiction", "Condition-product pairs"],
                     [[JURISDICTION.get(k, k), cell(v)] for k, v in sorted(by_jurisdiction.items())]))
    out.append(f"Source files: [`country_counts.csv`]({base}/country_counts.csv) and "
               f"[`approvals_by_year.csv`]({base}/approvals_by_year.csv).")

    for metric, title, slug in (("papers_total", "Conditions with the most papers",
                                 "papers_by_condition"),
                                ("grants_count", "Conditions with the most grants",
                                 "grants_by_condition"),
                                ("fda_applications", "Conditions with the most US applications",
                                 "approvals_by_condition")):
        pairs = sorted(((r["condition_name"], pc.number(r[metric])) for r in summary
                        if r[metric] != ""), key=lambda p: -p[1])[:20]
        if pairs:
            (figures / f"{slug}.svg").write_text(bar_chart(title, pairs, note), encoding="utf-8")
            out.append(f"![{title}, snapshot {month}](figures/{slug}.svg)")

    out.append("### Completeness")
    out.append(table(["Measure", "Source", "Count", "Out of", "Percent"], [
        [r["metric"], SOURCE_NAME.get(r["source"], r["source"]), cell(r["numerator"]),
         cell(r["denominator"]),
         r["percent"] or "n/c"] for r in coverage]))
    out.append(f"Source file: [`coverage.csv`]({base}/coverage.csv). The share of grants "
               "carrying a disease code is not measured: each collector retrieves only records "
               "that match a condition, so the total number of grants is not known.")
    return "\n\n".join(out)


def latest_month() -> str | None:
    months = sorted(p.parent.name for p in (pc.ROOT / "data" / "snapshots").glob("*/snapshot.json"))
    return months[-1] if months else None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--month")
    args = parser.parse_args(argv)
    month = args.month or latest_month()
    if not month:
        print("no snapshot yet; manuscript left unchanged")
        return 0
    paper = pc.ROOT / "paper" / "manuscript.md"
    text = paper.read_text(encoding="utf-8")
    figures = pc.ROOT / "paper" / "figures"
    figures.mkdir(exist_ok=True)
    body = results(month, pc.ROOT / "data" / "snapshots" / month, figures)
    pattern = re.compile(re.escape(BEGIN) + ".*?" + re.escape(END), re.S)
    if not pattern.search(text):
        raise SystemExit("manuscript.md has lost its results markers")
    paper.write_text(pattern.sub(lambda _: f"{BEGIN}\n\n{body}\n\n{END}", text), encoding="utf-8")
    print(f"manuscript results updated from snapshot {month}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
