#!/usr/bin/env python3
"""Fill the manuscript's results section and figures from a committed snapshot."""
from __future__ import annotations

import argparse
import collections
import re
import statistics
from pathlib import Path

import pipeline_common as pc
from figure_style import (GRAY, GRAY_DARK, GROUP_LEGEND, bar_chart, group_chart, group_fill,
                          median_text, sex_split_chart, world_map)

BEGIN, END = "<!-- BEGIN:results -->", "<!-- END:results -->"
# The table of every condition. The section is added at the end of the manuscript if absent.
APPENDIX = ("<!-- BEGIN:appendix -->", "<!-- END:appendix -->")
# Main tables compare only complete years that every dated source covers.
WINDOW = (2022, 2025)
SOURCE_NAME = {"openalex": "OpenAlex", "fda": "openFDA", "ema": "EMA", "nih": "NIH RePORTER",
               "ukri": "UK Research and Innovation", "cordis": "CORDIS (EU)",
               "wellcome": "Wellcome", "gates": "Gates Foundation", "360giving": "360Giving"}
JURISDICTION = {"US": "United States", "EU_EEA": "EU and European Economic Area (EEA)"}
GROUPS = ["Female, by anatomy", "Female-predominant", "Shared by both sexes",
          "Male-predominant", "Male, by anatomy"]
UNKNOWN = "No country recorded"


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


def percent(part: float, whole: float) -> str:
    return f"{100 * part / whole:.1f}%" if whole else "n/c"


def country_name(code: str) -> str:
    names = pc.read_json(pc.ROOT / "config" / "countries.json").get("countries", [])
    found = {c["alpha2"]: c["name"] for c in names}
    return UNKNOWN if code == "unknown" else found.get(code, code)


def nih_shortfall(folder: Path) -> str:
    """How many results NIH RePORTER counted but the collector did not receive, or nothing."""
    gaps = pc.read_json(folder / "manifests" / "nih.manifest.json").get("gaps", [])
    found = [re.match(r"NIH: (\d+) of (\d+) results not retrieved", g) for g in gaps]
    found = [(int(m[1]), int(m[2])) for m in found if m]
    if not found:
        return ""
    missing, stated = (sum(column) for column in zip(*found))
    queries = "1 query" if len(found) == 1 else f"{len(found)} queries"
    return (f"In {queries}, NIH RePORTER returned fewer distinct projects than the total it "
            f"stated: {missing:,} of {stated:,} results were not retrieved.")


def funders(grants, nested, base) -> list[str]:
    """Grants by source and funder type. Annual and multi-year amounts never share a column."""
    groups = collections.defaultdict(list)
    for r in grants:
        if r["condition_id"] not in nested and r["year"] \
                and WINDOW[0] <= int(r["year"]) <= WINDOW[1]:
            groups[r["source"], r["funder_type"]].append(r)
    if not groups:
        return []
    order = {s: i for i, s in enumerate(pc.GRANT_SOURCES)}
    body = []
    for (source, kind), rows in sorted(groups.items(), key=lambda g: (order[g[0][0]], g[0][1])):
        nih = source == "nih"
        body.append([SOURCE_NAME.get(source, source), kind or "not stated",
                     cell(total(rows, "grant_count")),
                     cell(total(rows, "annual_awarded_usd")) if nih else "not applicable",
                     "not applicable" if nih else cell(total(rows, "commitment_usd"))])
    return [f"### Grants by source and type of funder, {WINDOW[0]} to {WINDOW[1]}",
            table(["Source", "Type of funder", "Grant-years", "NIH annual awards, US dollars",
                   "Multi-year commitments, US dollars"], body),
            "The two amount columns are different measures and are not added: NIH reports the money "
            "awarded for each fiscal year, and the other sources report a whole commitment, placed "
            "in its start or award year. A grant that matches several conditions is counted, with "
            "its full amount, under each, so amounts are not unique spending. Grants without a "
            "published amount are in the count and not in the amounts. " + LEFT_OUT,
            f"Source file: [`grants_by_year.csv`]({base}/grants_by_year.csv)."]


def set_apart(summary) -> list[str]:
    """Grants left out of every total (pipeline_common.apart), stated once, over all years."""
    rows = [r for r in summary if r.get("grants_count_apart") not in ("", None)]
    if not rows:
        return []
    count = sum(int(pc.number(r["grants_count_apart"])) for r in rows)
    amount = sum(pc.number(r["commitment_usd_apart"]) for r in rows)
    return [f"Shown apart and not in any grant figure in this paper: {count:,} COVID-19 grants "
            f"from 360Giving publishers other than Wellcome (all years, {amount / 1e9:.2f} billion "
            "US dollars of commitments). Most of those checked paid for relief and running "
            "services rather than work on the disease (section 3.5)."]


def appendix(month: str, folder: Path) -> str:
    """Every condition in the common window. The text is self-explanatory: it may be read alone."""
    summary = pc.read_csv(folder / "condition_summary.csv")
    measures = window_measures(folder)
    grants = pc.read_csv(folder / "grants_by_year.csv")
    measures["NIH grant-years"] = window_counts(grants, "grant_count",
                                                lambda r: r["source"] == "nih")
    nested = nested_conditions()
    rows = sorted(summary, key=lambda r: (
        GROUPS.index(group_of(r)) if group_of(r) in GROUPS else len(GROUPS),
        r["condition_name"].lower()))
    base = f"../data/snapshots/{month}"
    return "\n\n".join([
        f"All {len(rows)} conditions, {WINDOW[0]} to {WINDOW[1]}, snapshot {month}. \"n/c\" means not "
        "collected. Grant-years count a grant once in each year it is recorded, for all funders "
        "collected; NIH grant-years are the part from NIH RePORTER. A zero means that no record "
        "matched the condition's terms, not that none exists."
        + (" Conditions marked * are also contained in maternal conditions." if nested else ""),
        table(["Condition", "Category", *measures], [
            [r["condition_name"].replace("|", "/") + (" \\*" if r["condition_id"] in nested else ""),
             group_of(r)] + ["n/c" if counts is None else cell(counts[r["condition_id"]])
                             for counts in measures.values()] for r in rows]),
        f"Source files: [`papers_by_year.csv`]({base}/papers_by_year.csv), "
        f"[`approvals_by_year.csv`]({base}/approvals_by_year.csv) and "
        f"[`grants_by_year.csv`]({base}/grants_by_year.csv)."])


# Rows that sit inside another row would be counted twice when conditions are added.
LEFT_OUT = ("Pre-eclampsia and postpartum haemorrhage are left out because maternal conditions "
            "already contains them.")


def nested_conditions() -> set[str]:
    return {c["id"] for c in pc.load_conditions() if c.get("parent_id")}


STRICT = "Grant-years, stricter rule"


def window_measures(folder: Path) -> dict[str, dict | None]:
    papers = pc.read_csv(folder / "papers_by_year.csv")
    approvals = pc.read_csv(folder / "approvals_by_year.csv")
    grants = pc.read_csv(folder / "grants_by_year.csv")
    return {
        "Papers": window_counts(papers, "count", lambda r: r["query_variant"] == "condition_only"),
        "US applications": window_counts(approvals, "count", lambda r: r["jurisdiction"] == "US"),
        "EU medicines": window_counts(approvals, "count", lambda r: r["jurisdiction"] == "EU_EEA"),
        "Grant-years": window_counts(grants, "grant_count"),
        **({STRICT: window_counts(grants, "grant_count_strict")}
           if grants and all(g.get("grant_count_strict", "") != "" for g in grants) else {}),
    }


def sensitivity(summary, measures, nested) -> list[str]:
    """Medians by group when the rate cut-off moves; anatomy and cited rows stay put."""
    other = {r["condition_id"]: r
             for r in pc.read_csv(pc.ROOT / "config" / "sex_cutoff_labels.csv")}
    if not other:
        return []
    shown = [n for n in ("Papers", "US applications", "Grant-years") if measures[n] is not None]
    body = []
    has_us = any(r.get("group_us_at_1_5") for r in other.values())
    no_us = [r["condition_name"].lower() for r in summary
             if other.get(r["condition_id"], {}).get("group_us_at_1_5") == "no_us_estimate"]
    for cutoff, column in (("1.25", "group_at_1_25"), ("1.5", None), ("1.85", "group_at_1_85"),
                           *([("1.5, US rates", "group_us_at_1_5")] if has_us else [])):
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
                median_text(statistics.median(measures[n][i] for i in ids)) if ids else "n/c"
                for n in shown])
    return [f"**Other cut-offs.** The groups decided by a rate change when the cut-off moves from "
            f"1.5"
            + (", or when it is applied to rates for the US instead of worldwide rates" if has_us
               else "")
            + (f" (no US rate is available for {', '.join(no_us)}, which keeps its worldwide group)"
               if no_us else "")
            + f". Medians per condition, {WINDOW[0]} to {WINDOW[1]}:",
            table(["Cut-off and group", "Conditions"] + [f"{n}, median" for n in shown], body)]


def no_recipient_note(coverage: list[dict]) -> list[str]:
    """Why the United Kingdom figure is low: its main funder names no recipient country."""
    for r in coverage:
        if (r["source"], r["metric"]) == ("ukri", "grant rows with a recipient country") \
                and int(pc.number(r["numerator"])) == 0 and int(pc.number(r["denominator"])):
            return [f"The United Kingdom figure is low for a reason in the records: UK Research and "
                    f"Innovation, its main public research funder, publishes no recipient country for "
                    f"any of its {int(pc.number(r['denominator'])):,} matched rows. Those awards are in "
                    f"the share with no recipient country, so the United Kingdom figure counts only "
                    f"awards from other funders."]
    return []


def results(month: str, folder: Path, figures: Path) -> str:
    summary = pc.read_csv(folder / "condition_summary.csv")
    coverage = pc.read_csv(folder / "coverage.csv")
    countries = pc.read_csv(folder / "country_counts.csv")
    approvals = pc.read_csv(folder / "approvals_by_year.csv")
    sources = pc.read_csv(folder / "source_rows.csv")
    base = f"../data/snapshots/{month}"
    note = f"Snapshot {month}. Sources and query links: data/snapshots/{month}/."
    out = [f"Snapshot identifier: **{month}**. Every table below is computed from files in "
           f"[`data/snapshots/{month}/`]({base}/), where each row links to its source or to the "
           "query records. "
           "\"n/c\" means not collected. A record that matches several conditions is counted "
           "under each, so sums over conditions count condition-record pairs, not unique records."]

    out.append("### Sources in this snapshot")
    out.append(table(["Source", "Status", "Records collected", "Retrieved (Coordinated Universal Time, UTC)", "Link"], [
        [SOURCE_NAME.get(s["source"], s["source"]), s["status"].replace("_", " "), cell(s["records"]),
         s["retrieved_at"] or "n/c", f"<{s['source_url']}>"] for s in sources]))

    papers = pc.read_csv(folder / "papers_by_year.csv")
    grants = pc.read_csv(folder / "grants_by_year.csv")
    measures = window_measures(folder)
    nested = nested_conditions()
    unnested = [r for r in summary if r["condition_id"] not in nested]
    span = {"openalex": years_covered(papers, lambda r: r["query_variant"] == "condition_only"),
            "fda": years_covered(approvals, lambda r: r["jurisdiction"] == "US"),
            "ema": years_covered(approvals, lambda r: r["jurisdiction"] == "EU_EEA"),
            "grants": years_covered(grants, lambda r: True)}
    dated = {"Papers (publication year)": span["openalex"],
             "US applications (approval year)": span["fda"],
             "EU medicines (authorisation year)": span["ema"]}
    for source in dict.fromkeys(r["source"] for r in grants):
        label = f"{SOURCE_NAME.get(source, source)} grants" + (
            " (US fiscal year)" if source == "nih" else " (start or award year)")
        span[source] = dated[label] = years_covered(grants, lambda r, s=source: r["source"] == s)
    out.append("### Years covered")
    out.append(table(["Records", "Years in the data"], [list(i) for i in dated.items()]))
    out.append(f"The snapshot label {month} names the data month; sources were read on the dates "
               f"above. Tables and figures marked {WINDOW[0]} to {WINDOW[1]} use only those complete "
               "years, which every dated source covers; the others state their own range, whose "
               "last year can be incomplete. Grant-years count a grant once in each year it "
               "is recorded.")

    out.append(f"### Activity by the sex category of the condition, {WINDOW[0]} to {WINDOW[1]}")
    body = []
    panels = {name: [] for name, counts in measures.items() if counts is not None and name != STRICT}
    for group in GROUPS:
        ids = [r["condition_id"] for r in summary
               if group_of(r) == group and r["condition_id"] not in nested]
        row = [group, len(ids)]
        for name, counts in measures.items():
            values = [counts[i] for i in ids] if counts is not None and ids else []
            if values and name in panels:
                panels[name].append((f"{group} ({len(ids)})", statistics.median(values),
                                     sum(values)))
            row += [cell(sum(values)), median_text(statistics.median(values))] if values else ["n/c"] * 2
        body.append(row)
    out.append(table(["Category of condition", "Conditions"] + [
        h for name in measures for h in (name, "Median per condition")], body))
    out.append("Sums count condition-record pairs, so a large condition can dominate a group; "
               f"the median is the middle condition. {LEFT_OUT}")
    if panels:
        title = f"Median records per condition, by sex group, {WINDOW[0]} to {WINDOW[1]}"
        (figures / "sex_groups.svg").write_text(group_chart(title, list(panels.items()),
            "Number of conditions in brackets after each group; group total after each median. "
            "Each panel has its own scale. " + note), encoding="utf-8")
        out.append(f"![{title}, snapshot {month}](figures/sex_groups.svg)")
    out += sensitivity(summary, measures, nested)
    out.append(f"Source files: [`condition_summary.csv`]({base}/condition_summary.csv), "
               f"[`papers_by_year.csv`]({base}/papers_by_year.csv), "
               f"[`approvals_by_year.csv`]({base}/approvals_by_year.csv) and "
               f"[`grants_by_year.csv`]({base}/grants_by_year.csv).")

    out += funders(grants, nested, base)
    out += set_apart(summary)

    out.append("### Records that mention sex")
    # Sex words say little about a condition tied to one sex by anatomy or pregnancy.
    open_rows = [r for r in summary if r["sex_basis"] != "anatomical"
                 and r["condition_id"] not in nested]
    body, split = [], []
    for label, keys in (("Papers (sex terms in title or abstract)",
                         ("papers_female_terms", "papers_male_terms",
                          "papers_female_and_male_terms", "papers_no_sex_terms")),):
        female, male, both, none = (total(open_rows, k) for k in keys)
        if female != "":
            body.append([label, span["openalex"], cell(female - both), cell(male - both),
                         cell(both), cell(none)])
            split.append((f"Papers, {span['openalex']}", [female - both, male - both, both, none]))
    for label, prefix in (("US applications (indication text)", "fda"),
                          ("EU medicines (indication text)", "ema"),
                          ("Grants (title and abstract where read)", "grants")):
        values = [total(open_rows, f"{prefix}_{k}") for k in ("female", "male", "both", "none")]
        if values[0] != "":
            body.append([label, span[prefix], *map(cell, values)])
            split.append((f"{label.split(' (')[0]}, {span[prefix]}", values))
    out.append(table(["Record type", "Years", "Female only", "Male only", "Both", "No sex term"],
                     body))
    out.append(f"Condition-record pairs for {len(open_rows)} conditions. The "
               f"{len(summary) - len(open_rows)} conditions tied to female or male anatomy or "
               "pregnancy are left out, because sex words add little there. A word shows that sex "
               "was mentioned, not that results were analysed by sex.")
    if split:
        (figures / "sex_terms.svg").write_text(
            sex_split_chart("Sex terms named on records", split,
                            "Conditions tied to female or male anatomy or pregnancy are left "
                            "out. " + note), encoding="utf-8")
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
            ("paper_affiliation", f"Author affiliation country, papers, {span['openalex']}",
             "papers_by_country"),
            ("grant_recipient", f"Grant recipient country, grants, {span['grants']}",
             "grants_by_country")):
        grant = dimension == "grant_recipient"
        unit = "Condition-grant pairs" if grant else "Condition-paper pairs"
        counter: collections.Counter = collections.Counter()
        for r in countries:
            if r["dimension"] == dimension and r["condition_id"] not in nested:
                counter[r["country"]] += int(pc.number(r["count"]))
        if not counter:
            continue
        unknown = counter.get("unknown", 0)
        top = sorted(((country_name(c), n) for c, n in counter.items() if c != "unknown"),
                     key=lambda p: (-p[1], p[0]))[:15]
        shown = top + ([(UNKNOWN, unknown)] if unknown else [])
        whole = total(unnested, "grants_count" if grant else "papers_total") or 0
        out.append(f"**{title}.** The {len(top)} countries with the most records:")
        out.append(table(["Country", unit, "Percent of pairs"],
                         [[name, cell(n), percent(n, whole)] for name, n in shown]))
        out.append(f"A record counts once for each country it lists, so percentages of the "
                   f"{whole:,} pairs can add to more than 100."
                   + (" Years differ by funder; see Years covered." if grant else "")
                   + f" {LEFT_OUT}")
        unit_note = f"{unit}; a record counts once for each country. "
        (figures / f"{slug}.svg").write_text(
            bar_chart(title, shown, unit_note + note,
                      fills=[GRAY_DARK] * len(top) + [GRAY] * (len(shown) - len(top))),
            encoding="utf-8")
        out.append(f"![{title}, snapshot {month}](figures/{slug}.svg)")
        placed = {code: n for code, n in counter.items() if len(code) == 2 and code != "EU"}
        (figures / f"{slug}_map.svg").write_text(
            world_map(title, placed, unit_note + note,
                      white="none in the funders collected" if grant else "none found"),
            encoding="utf-8")
        out.append(f"![{title}, world map, snapshot {month}](figures/{slug}_map.svg)")
        if grant:
            out.append(
                f"On the grant map, white means none in the funders collected. Of the condition-grant "
                f"pairs, {percent(counter.get('US', 0), whole)} have a recipient in the US, "
                f"{percent(unknown, whole)} have no recipient country recorded and "
                f"{percent(counter.get('GB', 0), whole)} have a recipient in the United Kingdom.")
            out.extend(no_recipient_note(coverage))
    by_jurisdiction: collections.Counter = collections.Counter()
    for r in approvals:
        if r["condition_id"] not in nested:
            by_jurisdiction[r["jurisdiction"]] += int(pc.number(r["count"]))
    out.append(table(["Approval jurisdiction", "Years", "Condition-product pairs"],
                     [[JURISDICTION.get(k, k), years_covered(
                         approvals, lambda r, k=k: r["jurisdiction"] == k), cell(v)]
                      for k, v in sorted(by_jurisdiction.items())]))
    out.append(LEFT_OUT)
    out.append(f"Source files: [`country_counts.csv`]({base}/country_counts.csv) and "
               f"[`approvals_by_year.csv`]({base}/approvals_by_year.csv).")

    for metric, title, slug, prefix in (
            ("papers_total", "Conditions with the most papers", "papers_by_condition", "openalex"),
            ("grants_count", "Conditions with the most grants", "grants_by_condition", "grants"),
            ("fda_applications", "Conditions with the most US applications",
             "approvals_by_condition", "fda")):
        title += f", {span[prefix]}"
        bars = sorted((r for r in summary if r[metric] != ""),
                      key=lambda r: (-pc.number(r[metric]), r["condition_name"]))[:20]
        if bars:
            (figures / f"{slug}.svg").write_text(bar_chart(
                title, [(r["condition_name"], pc.number(r[metric])) for r in bars],
                "Color shows the sex group of the condition, not of the people in the records. "
                + note, fills=[group_fill(group_of(r)) for r in bars], legend=GROUP_LEGEND),
                encoding="utf-8")
            out.append(f"![{title}, snapshot {month}](figures/{slug}.svg)")

    out.append("### Completeness")
    out.append(table(["Measure", "Source", "Years of matched records", "Count", "Out of",
                      "Percent"], [
        [r["metric"], SOURCE_NAME.get(r["source"], r["source"]),
         span.get(r["source"], "n/c"), cell(r["numerator"]),
         cell(r["denominator"]),
         r["percent"] or "n/c"] for r in coverage]))
    out.append(f"Source file: [`coverage.csv`]({base}/coverage.csv). The share of grants "
               "carrying a disease code is not measured: each collector retrieves only records "
               "that match a condition, so the total number of grants is not known. Counts of pairs or rows in this table "
               "include pre-eclampsia and postpartum haemorrhage as well as maternal conditions, "
               "because the file does not separate them.")
    shortfall = nih_shortfall(folder)
    if shortfall:
        out.append(shortfall)
    return "\n\n".join(out)


def latest_month() -> str | None:
    months = sorted(p.parent.name for p in (pc.ROOT / "data" / "snapshots").glob("*/snapshot.json"))
    return months[-1] if months else None


def fill(text: str, markers: tuple[str, str], body: str) -> str:
    begin, end = markers
    pattern = re.compile(re.escape(begin) + ".*?" + re.escape(end), re.S)
    if not pattern.search(text):
        raise SystemExit(f"manuscript.md has lost its markers: {begin}")
    return pattern.sub(lambda _: f"{begin}\n\n{body}\n\n{end}", text)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--month")
    args = parser.parse_args(argv)
    month = args.month or latest_month()
    if not month:
        print("no snapshot yet; manuscript left unchanged")
        return 0
    newest = latest_month()
    if month != newest:
        print(f"{month} is not the newest snapshot ({newest}); manuscript left unchanged")
        return 0
    paper = pc.ROOT / "paper" / "manuscript.md"
    text = paper.read_text(encoding="utf-8")
    figures = pc.ROOT / "paper" / "figures"
    figures.mkdir(exist_ok=True)
    folder = pc.ROOT / "data" / "snapshots" / month
    text = fill(text, (BEGIN, END), results(month, folder, figures))
    if APPENDIX[0] not in text:
        text = (f"{text.rstrip()}\n\n## Appendix: all conditions\n\n"
                f"{APPENDIX[0]}\n{APPENDIX[1]}\n")
    paper.write_text(fill(text, APPENDIX, appendix(month, folder)), encoding="utf-8")
    print(f"manuscript results updated from snapshot {month}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
