#!/usr/bin/env python3
"""Fill the manuscript's results section and figures from a committed snapshot."""
from __future__ import annotations

import argparse
import collections
import datetime
import re
import statistics
import sys
from pathlib import Path

import pipeline_common as pc

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "paper"))
import style  # noqa: E402
from figures import group_chart, median_text, world_map  # noqa: E402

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


TEXT_COLUMNS = ("Category", "Type of funder")


def table(headers: list[str], body: list[list]) -> str:
    lines = ["| " + " | ".join(headers) + " |",
             "|" + "|".join(["---"] + ["---" if h in TEXT_COLUMNS else "---:" for h in headers[1:]]) + "|"]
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


def billions(value) -> str:
    return "n/c" if value in ("", None) else f"{value / 1e9:,.2f}"


def funders(grants, nested) -> list[str]:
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
                     billions(total(rows, "annual_awarded_usd")) if nih else "not applicable",
                     "not applicable" if nih else billions(total(rows, "commitment_usd"))])
    most = max(body, key=lambda row: int(row[2].replace(",", "")) if row[2] not in ("n/c", "") else 0)[0]
    return [f"### 4.3 Grants by source and type of funder, {WINDOW[0]} to {WINDOW[1]}",
            f"{most} has the most grant-years of any source.",
            table(["Source", "Type of funder", "Grant-years", "NIH annual awards, US$ billions",
                   "Multi-year commitments, US$ billions"], body),
            "NIH reports the money awarded in each fiscal year and the other sources report whole "
            "commitments, so the two amount columns are not added. A grant that matches several "
            "conditions is counted, with its full amount, under each."]


def set_apart(summary) -> list[str]:
    """Grants left out of every total (pipeline_common.apart), stated once, over all years."""
    rows = [r for r in summary if r.get("grants_count_apart") not in ("", None)]
    if not rows:
        return []
    count = sum(int(pc.number(r["grants_count_apart"])) for r in rows)
    amount = sum(pc.number(r["commitment_usd_apart"]) for r in rows)
    return [f"Grant figures leave out {count:,} COVID-19 grants from 360Giving publishers other "
            f"than Wellcome ({amount / 1e9:.2f} billion US dollars, all years; section 3.4)."]


def appendix(month: str, folder: Path) -> str:
    """Every condition in the common window. The text is self-explanatory: it may be read alone."""
    summary = pc.read_csv(folder / "condition_summary.csv")
    measures = window_measures(folder)
    measures.pop(STRICT, None)
    nested = nested_conditions()
    rows = sorted(summary, key=lambda r: (
        GROUPS.index(group_of(r)) if group_of(r) in GROUPS else len(GROUPS),
        r["condition_name"].lower()))
    return "\n\n".join([
        f"All {len(rows)} conditions, {WINDOW[0]} to {WINDOW[1]}. A zero means that no counted "
        f"record is dated {WINDOW[0]} to {WINDOW[1]}."
        + (" Conditions marked * are also part of maternal conditions." if nested else ""),
        table(["Condition", "Category", *measures], [
            [r["condition_name"].replace("|", "/") + (" \\*" if r["condition_id"] in nested else ""),
             group_of(r)] + ["n/c" if counts is None else cell(counts[r["condition_id"]])
                             for counts in measures.values()] for r in rows])])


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
        "Publications": window_counts(papers, "count", lambda r: r["query_variant"] == "condition_only"),
        "FDA applications": window_counts(approvals, "count", lambda r: r["jurisdiction"] == "US"),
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
    shown = [n for n in ("Publications", "FDA applications", "Grant-years") if measures[n] is not None]
    body = []
    has_us = any(r.get("group_us_at_1_5") for r in other.values())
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
    return ["The order of the categories depends on the cutoff"
            + (" and on whether global or US rates are used." if has_us else "."),
            table(["Cutoff and category", "Conditions"] + [f"{n}, median" for n in shown], body)]


def no_recipient_note(coverage: list[dict]) -> list[str]:
    """Why the United Kingdom figure is low: its main funder names no recipient country."""
    for r in coverage:
        if (r["source"], r["metric"]) == ("ukri", "grant rows with a recipient country") \
                and int(pc.number(r["numerator"])) == 0 and int(pc.number(r["denominator"])):
            return ["UK Research and Innovation records no recipient country, so its grants count "
                    "as \"No country recorded\"."]
    return []


def leading_categories(panels: dict) -> list[str]:
    """Which category has the highest and the lowest median, when both measures agree."""
    names = [n for n in ("Publications", "Grant-years") if panels.get(n)]
    if not names:
        return []
    high = {max(panels[n], key=lambda r: r[1])[0].rsplit(" (", 1)[0] for n in names}
    low = {min(panels[n], key=lambda r: r[1])[0].rsplit(" (", 1)[0] for n in names}
    if len(high) != 1 or len(low) != 1:
        return []
    words = {"Female, by anatomy": "conditions of female anatomy", "Male, by anatomy": "conditions of male anatomy",
             "Female-predominant": "female-predominant conditions", "Male-predominant": "male-predominant conditions",
             "Shared by both sexes": "conditions shared by both sexes"}
    top = words[high.pop()]
    return [f"At the 1.5 cutoff, {top} have the highest median {' and '.join(n.lower() for n in names)}, "
            f"and {words[low.pop()]} the lowest."]


def us_share(countries, unnested, nested) -> list[str]:
    """The United States share of country pairs, for publications and grants."""
    parts = []
    for dimension, column, unit in (("paper_affiliation", "papers_total", "condition-publication pairs"),
                                    ("grant_recipient", "grants_count", "condition-grant pairs")):
        counter: collections.Counter = collections.Counter()
        for r in countries:
            if r["dimension"] == dimension and r["condition_id"] not in nested and r["country"] != "unknown":
                counter[r["country"]] += int(pc.number(r["count"]))
        whole = total(unnested, column) or 0
        if counter and whole and counter.most_common(1)[0][0] == "US":
            parts.append(f"{percent(counter['US'], whole)} of {unit}")
    if not parts:
        return []
    return [f"The United States has the largest share of any country: {' and '.join(parts)}."]


def collected_on(sources: list[dict]) -> str:
    """The day or days on which the collected sources were read."""
    days = sorted({s["retrieved_at"][:10] for s in sources
                   if re.match(r"\d{4}-\d{2}-\d{2}", s["retrieved_at"] or "")})
    if not days:
        return ""
    words = [f"{d.day} {d:%B %Y}" for d in (datetime.date.fromisoformat(x) for x in days)]
    return f"on {words[0]}" if len(words) == 1 else f"between {words[0]} and {words[-1]}"


def results(month: str, folder: Path, figures: Path) -> str:
    summary = pc.read_csv(folder / "condition_summary.csv")
    coverage = pc.read_csv(folder / "coverage.csv")
    countries = pc.read_csv(folder / "country_counts.csv")
    approvals = pc.read_csv(folder / "approvals_by_year.csv")
    sources = pc.read_csv(folder / "source_rows.csv")
    note = f"Snapshot {month}."
    papers = pc.read_csv(folder / "papers_by_year.csv")
    grants = pc.read_csv(folder / "grants_by_year.csv")
    measures = window_measures(folder)
    measures.pop(STRICT, None)
    nested = nested_conditions()
    unnested = [r for r in summary if r["condition_id"] not in nested]
    span = {"openalex": years_covered(papers, lambda r: r["query_variant"] == "condition_only"),
            "fda": years_covered(approvals, lambda r: r["jurisdiction"] == "US"),
            "ema": years_covered(approvals, lambda r: r["jurisdiction"] == "EU_EEA"),
            "grants": years_covered(grants, lambda r: True)}
    for source in dict.fromkeys(r["source"] for r in grants):
        span[source] = years_covered(grants, lambda r, s=source: r["source"] == s)

    out = ["### 4.1 Records in the atlas"]
    day = collected_on(sources)
    out.append((f"Data were collected {day}" if day else "Data are those")
               + f" (snapshot {month}, a monthly copy named for the last complete month). Tables marked {WINDOW[0]} to "
                 f"{WINDOW[1]} use only complete years that every dated source covers.")
    out.append(table(["Source", "Rows collected", "Years covered"], [
        [SOURCE_NAME.get(s["source"], s["source"]),
         "counts only" if s["source"] == "openalex" else cell(s["records"]), span.get(s["source"], "n/c")]
        for s in sources if s["status"] in ("collected", "partial")]))
    out.append("Rows are counted as collected, before exclusions.")

    out.append(f"### 4.2 Activity by category of condition, {WINDOW[0]} to {WINDOW[1]}")
    body = []
    panels = {name: [] for name, counts in measures.items() if counts is not None}
    for group in GROUPS:
        ids = [r["condition_id"] for r in summary
               if group_of(r) == group and r["condition_id"] not in nested]
        row = [group, len(ids)]
        for name, counts in measures.items():
            values = [counts[i] for i in ids] if counts is not None and ids else []
            if values:
                panels[name].append((f"{group} ({len(ids)})", statistics.median(values),
                                     sum(values)))
            row.append(f"{cell(sum(values))} ({median_text(statistics.median(values))})"
                       if values else "n/c")
        body.append(row)
    leading = leading_categories(panels)
    out += leading
    if panels:
        title = f"Median records per condition, by category, {WINDOW[0]} to {WINDOW[1]}"
        style.save(group_chart(list(panels.items())), figures / "sex_groups.svg")
        takeaway = [t.replace("At the 1.5 cutoff, conditions shared by both sexes have the highest median publications "
                              "and grant-years, and conditions of male anatomy the lowest.",
                              "Shared conditions lead on median publications and grant-years at the 1.5 cutoff.")
                    for t in leading]
        caption = " ".join([*takeaway, f"{title}. Each bar is the median; its label gives the median and, in "
                            "parentheses, the category total. The number after a category is its number of "
                            "conditions. Each panel has its own scale.", note])
        out.append(f'![{caption}](figures/sex_groups.svg "{title}")')
    out.append("Category totals are shown with the median per condition in parentheses; a few large conditions "
               "can dominate a total.")
    out.append(table(["Category of condition", "Conditions", *measures], body))
    out += sensitivity(summary, measures, nested)

    out += funders(grants, nested)
    out += set_apart(summary)

    out.append(f"### 4.4 Cancers by type, {WINDOW[0]} to {WINDOW[1]}")
    cancers = sorted((r for r in summary if r["is_cancer"] == "true"),
                     key=lambda r: -(measures["Publications"] or {}).get(r["condition_id"], 0))
    if measures["Publications"] is not None and len(cancers) >= 3:
        first, second, third = (r["condition_name"][0].lower() + r["condition_name"][1:] for r in cancers[:3])
        out.append(f"The three cancer types with the most publications are {first}; {second}; and {third}.")
    out.append(table(["Cancer type", "Category", *measures], [
        [r["condition_name"], group_of(r)] + [
            "n/c" if counts is None else cell(counts[r["condition_id"]])
            for counts in measures.values()]
        for r in cancers]))

    out.append("### 4.5 Countries")
    out += us_share(countries, unnested, nested)
    for dimension, title, slug in (
            ("paper_affiliation", f"Author affiliation country, publications, {span['openalex']}",
             "papers_by_country"),
            ("grant_recipient", f"Grant recipient country, grants, {span['grants']}",
             "grants_by_country")):
        grant = dimension == "grant_recipient"
        unit = "Condition-grant pairs" if grant else "Condition-publication pairs"
        counter: collections.Counter = collections.Counter()
        for r in countries:
            if r["dimension"] == dimension and r["condition_id"] not in nested:
                counter[r["country"]] += int(pc.number(r["count"]))
        if not counter:
            continue
        unknown = counter.get("unknown", 0)
        top = sorted(((country_name(c), n) for c, n in counter.items() if c != "unknown"),
                     key=lambda p: (-p[1], p[0]))[:10]
        shown = top + ([(UNKNOWN, unknown)] if unknown else [])
        whole = total(unnested, "grants_count" if grant else "papers_total") or 0
        out.append(f"**{title}.**")
        out.append(table(["Country", unit, "Percent of pairs"],
                         [[name, cell(n), percent(n, whole)] for name, n in shown]))
        out.append("As in the publication table, percentages can add to more than 100. Years differ by funder, "
                   "and the shares reflect the funders collected, not world research funding." if grant else
                   "A record counts once for each country it lists, so percentages can add to more than 100.")
        if grant:
            out += no_recipient_note(coverage)
        placed = {code: n for code, n in counter.items() if len(code) == 2 and code != "EU"}
        style.save(world_map(placed), figures / f"{slug}_map.svg")
        lead = country_name(max((c for c in placed), key=lambda c: (placed[c], c)))
        lead = f"The {lead}" if lead.startswith("United ") else lead
        white = "none in the funders collected" if grant else "none found"
        caption = (f"{lead} has the most {unit.lower()}. {title}, by country. "
                   f"White means {white}; gray shapes have no country code. Not adjusted "
                   f"for population. k, thousand; M, million. Map: Natural Earth. {note}")
        out.append(f'![{caption}](figures/{slug}_map.svg "{title}, world map")')

    out.append("### 4.6 Records that mention sex")
    # Sex words say little about a condition tied to one sex by anatomy or pregnancy.
    open_rows = [r for r in summary if r["sex_basis"] != "anatomical"
                 and r["condition_id"] not in nested]
    body = []
    female, male, both, none = (total(open_rows, k) for k in (
        "papers_female_terms", "papers_male_terms",
        "papers_female_and_male_terms", "papers_no_sex_terms"))
    if female != "":
        body.append(["Publications (title or abstract)", span["openalex"], cell(female - both),
                     cell(male - both), cell(both), cell(none)])
    for label, prefix in (("FDA applications (indication text)", "fda"),
                          ("EU medicines (indication text)", "ema"),
                          ("Grants (title and abstract where read)", "grants")):
        values = [total(open_rows, f"{prefix}_{k}") for k in ("female", "male", "both", "none")]
        if values[0] != "":
            body.append([label, span[prefix], *map(cell, values)])
    out.append(f"Most records name neither sex. The table covers the {len(open_rows)} conditions "
               "that are not tied to female or male anatomy or pregnancy.")
    out.append(table(["Record type", "Years", "Female only", "Male only", "Both", "No sex term"],
                     body))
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
