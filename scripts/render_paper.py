#!/usr/bin/env python3
"""Fill the manuscript's results section and figures from a committed snapshot."""
from __future__ import annotations

import argparse
import collections
import html
import re
from pathlib import Path

import pipeline_common as pc

BEGIN, END = "<!-- BEGIN:results -->", "<!-- END:results -->"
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


def bar_chart(title: str, pairs: list[tuple[str, float]], note: str) -> str:
    """A single-series horizontal bar chart as a self-contained SVG."""
    width, left, step = 760, 270, 24
    height = 62 + step * len(pairs)
    peak = max((v for _, v in pairs), default=0) or 1
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
             f'viewBox="0 0 {width} {height}" font-family="system-ui, sans-serif" font-size="12">',
             f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
             f'<text x="12" y="20" font-size="14" font-weight="600" fill="#191919">'
             f'{html.escape(title)}</text>']
    for index, (label, value) in enumerate(pairs):
        y = 34 + index * step
        length = max((width - left - 90) * value / peak, 1 if value else 0)
        parts.append(f'<text x="{left - 8}" y="{y + 12}" text-anchor="end" fill="#666666">'
                     f'{html.escape(label[:42])}</text>')
        parts.append(f'<rect x="{left}" y="{y + 2}" width="{length:.1f}" height="14" rx="3" '
                     f'fill="#257de0"/>')
        parts.append(f'<text x="{left + length + 6:.1f}" y="{y + 13}" fill="#191919">'
                     f'{int(value):,}</text>')
    parts.append(f'<text x="12" y="{height - 10}" fill="#666666">{html.escape(note)}</text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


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
        [s["source"], s["status"].replace("_", " "), cell(s["records"]),
         s["retrieved_at"] or "n/c", f"<{s['source_url']}>"] for s in sources]))

    out.append("### Activity by the sex category of the condition")
    body = []
    for bucket in pc.BUCKETS:
        rows = [r for r in summary if r["sex_bucket"] == bucket]
        body.append([BUCKET_LABEL[bucket], len(rows), cell(total(rows, "papers_total")),
                     cell(total(rows, "fda_applications")), cell(total(rows, "ema_medicines")),
                     cell(total(rows, "grants_count"))])
    out.append(table(["Category of condition", "Conditions", "Papers", "US applications",
                      "EU medicines", "Grants"], body))
    out.append(f"Source file: [`condition_summary.csv`]({base}/condition_summary.csv).")

    out.append("### Sex recorded on the record itself")
    body = []
    for label, keys in (("Papers (sex terms in title or abstract)",
                         ("papers_female_terms", "papers_male_terms",
                          "papers_female_and_male_terms", "papers_no_sex_terms")),):
        female, male, both, none = (total(summary, k) for k in keys)
        if female != "":
            body.append([label, cell(female - both), cell(male - both), cell(both), cell(none)])
    for label, prefix in (("US applications (indication text)", "fda"),
                          ("EU medicines (indication text)", "ema"),
                          ("Grants (title only)", "grants")):
        values = [total(summary, f"{prefix}_{k}") for k in ("female", "male", "both", "none")]
        if values[0] != "":
            body.append([label, *map(cell, values)])
    out.append(table(["Record type", "Female only", "Male only", "Both", "No sex term"], body))
    out.append(f"Source file: [`condition_summary.csv`]({base}/condition_summary.csv).")

    out.append("### Cancers by type")
    cancers = sorted((r for r in summary if r["is_cancer"] == "true"),
                     key=lambda r: -pc.number(r["papers_total"]))
    out.append(table(["Cancer type", "Category", "Papers", "US applications", "EU medicines",
                      "Grants"], [
        [r["condition_name"], BUCKET_LABEL[r["sex_bucket"]], cell(r["papers_total"]),
         cell(r["fda_applications"]), cell(r["ema_medicines"]), cell(r["grants_count"])]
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
    by_jurisdiction: collections.Counter = collections.Counter()
    for r in approvals:
        by_jurisdiction[r["jurisdiction"]] += int(pc.number(r["count"]))
    out.append(table(["Approval jurisdiction", "Condition-product pairs"],
                     [[k, cell(v)] for k, v in sorted(by_jurisdiction.items())]))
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
        [r["metric"], r["source"], cell(r["numerator"]), cell(r["denominator"]),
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
