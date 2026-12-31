#!/usr/bin/env python3
"""Map each condition to female, male or both by one stated rule.

1. Conditions tied to female or male anatomy or pregnancy are labelled by anatomy.
2. Other conditions with a World Health Organization (WHO) Global Health Estimates (GHE)
   cause are labelled from age-standardised disability-adjusted life year (DALY) rates:
   female if the female rate is at least 1.5 times the male rate, male if the male rate is
   at least 1.5 times the female rate, both otherwise. Rates use each sex's own population,
   and the both-sex age structure as the standard.
3. The rest follow a cited public source.
A value in the `your_category` column of config/sex_mapping.csv overrides the rule.

A row whose sources come close to the cut-off carries `near_cutoff` in config/conditions_top100.json,
and its evidence says so. The `all_ages_category` column repeats rule 2 on all-age DALY totals,
without age adjustment, as a comparison. It never changes a condition's category.

The committed table holds labels only. WHO ratios are computed for the built website
(--site) and are never written to the repository.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THRESHOLD = 1.5
COLUMNS = ["condition_id", "condition_name", "rule_category", "basis", "evidence",
           "evidence_url", "your_category", "your_reason", "all_ages_category"]
BUCKET = {"female": "female_predominant_or_specific", "male": "male_predominant_or_specific",
          "both": "shared_or_sex_neutral"}
CATEGORY = {v: k for k, v in BUCKET.items()}
RULE_TEXT = (
    "Anatomy or pregnancy first. Otherwise, for WHO GHE causes, the ratio of female to male "
    "age-standardised DALY rates: 1.5 or more is female, 1/1.5 or less is male, else both. "
    "Other rows follow a cited source. Corrections go in config/sex_mapping.csv.")


def mapping_path(root: Path = ROOT) -> Path:
    return root / "config" / "sex_mapping.csv"


def read_mapping(root: Path = ROOT) -> dict:
    path = mapping_path(root)
    if not path.is_file():
        return {}
    with path.open(newline="", encoding="utf-8") as handle:
        return {row["condition_id"]: row for row in csv.DictReader(handle)}


def apply(conditions: list[dict], mapping: dict) -> list[dict]:
    """Conditions with the effective category: a user's correction, else the rule."""
    out = []
    for condition in conditions:
        row = mapping.get(condition["id"])
        if not row:
            out.append(condition)
            continue
        yours = (row.get("your_category") or "").strip().lower()
        if yours and yours not in BUCKET:
            raise ValueError(f"{condition['id']}: your_category must be female, male or both")
        category = yours or row["rule_category"]
        if yours:
            basis = "user_correction"
        elif row["basis"] == "anatomical":
            basis = "anatomical"
        else:
            basis = "none" if category == "both" else "prevalence_skew"
        out.append({**condition, "sex_bucket": BUCKET[category], "sex_basis": basis,
                    "sex_rule_basis": "user_correction" if yours else row["basis"],
                    "sex_reason": (row.get("your_reason") or "") if yours else row["evidence"],
                    "sex_url": "" if yours else row["evidence_url"],
                    "sex_all_ages": row.get("all_ages_category") or ""})
    return out


def read_workbook(data: bytes):
    """(year, {cause code: (male counts, female counts)}, male pops, female pops) by age."""
    import openpyxl

    book = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    sheets = sorted((int(m.group(1)), name) for name in book.sheetnames
                    if (m := re.fullmatch(r"Global (\d{4})", name)))
    if not sheets:
        raise ValueError("no 'Global <year>' sheet")
    year, name = sheets[-1]
    sheet = book[name]
    sheet.reset_dimensions()
    male = female = None
    pops, causes = None, {}
    for row in sheet.iter_rows(values_only=True):
        cells = list(row)
        if male is None:
            if "Sex" in cells:
                males = [i for i, v in enumerate(cells) if v == "Male"]
                females = [i for i, v in enumerate(cells) if v == "Female"]
                if len(males) < 2 or len(females) < 2:
                    raise ValueError("age blocks for both sexes not found")
                width = females[-1] - males[-1]
                male = slice(males[-1], males[-1] + width)
                female = slice(females[-1], females[-1] + width)
            continue
        if cells and str(cells[0]).startswith("Population"):
            pops = (cells[male], cells[female])
        elif cells and isinstance(cells[0], (int, float)):
            causes[int(cells[0])] = ([v or 0 for v in cells[male]], [v or 0 for v in cells[female]])
    if pops is None or not causes or not all(pops[0]) or not all(pops[1]):
        raise ValueError("population or cause rows not found")
    return year, causes, pops[0], pops[1]


def rate_ratio(codes, causes, male_pop, female_pop):
    """Female over male age-standardised rate; None if no listed cause is in the file."""
    found = [causes[c] for c in codes if c in causes]
    if not found or len(found) != len(codes):
        return None
    standard = [m + f for m, f in zip(male_pop, female_pop)]
    rates = []
    for sex, pop in ((0, male_pop), (1, female_pop)):
        counts = [sum(values) for values in zip(*(cause[sex] for cause in found))]
        rates.append(sum(s * d / p for s, d, p in zip(standard, counts, pop)) / sum(standard))
    male, female = rates
    if male == 0:
        return float("inf") if female else None
    return female / male


def ratios(conditions, data: bytes):
    year, causes, male_pop, female_pop = read_workbook(data)
    found = {c["id"]: rate_ratio(c.get("ghe_codes") or [], causes, male_pop, female_pop)
             for c in conditions}
    return year, {k: v for k, v in found.items() if v is not None}


def all_age_ratios(conditions, data: bytes):
    """Female over male all-age DALY totals: no age or population adjustment."""
    _, causes, _, _ = read_workbook(data)
    found = {}
    for condition in conditions:
        codes = condition.get("ghe_codes") or []
        if not codes or any(c not in causes for c in codes):
            continue
        male, female = (sum(sum(causes[c][sex]) for c in codes) for sex in (0, 1))
        if male or female:
            found[condition["id"]] = female / male if male else float("inf")
    return found


def category_of(ratio: float) -> str:
    if ratio >= THRESHOLD:
        return "female"
    return "male" if ratio <= 1 / THRESHOLD else "both"


def rule_row(condition: dict, ratio, ghe_page: str) -> dict:
    """The rule's label for one condition. `condition` is the entry as stored in config."""
    base = {"condition_id": condition["id"], "condition_name": condition["name"]}
    stored = CATEGORY[condition["sex_bucket"]]
    if condition["sex_basis"] == "anatomical":
        return {**base, "rule_category": stored, "basis": "anatomical",
                "evidence": f"Tied to {stored} anatomy or pregnancy", "evidence_url": ""}
    if ratio is not None:
        category = category_of(ratio)
        evidence = {"female": "Female DALY rate at least 1.5 times the male rate",
                    "male": "Male DALY rate at least 1.5 times the female rate",
                    "both": "Female and male DALY rates within 1.5 times of each other"}[category]
        return {**base, "rule_category": category, "basis": "burden_rate",
                "evidence": evidence, "evidence_url": ghe_page}
    source = condition.get("sex_evidence")
    if source:
        numbered = re.search(r"per 100,000|\btimes\b|\btwice\b|\d%|registry participants", source["note"])
        near = source.get("near_cutoff")
        return {**base, "rule_category": stored,
                "basis": "cited_ratio" if numbered else "cited_statement",
                "evidence": f"{source['note']} {near['note']}" if near else source["note"],
                "evidence_url": source["url"]}
    return {**base, "rule_category": "both", "basis": "no_evidence",
            "evidence": "No burden rate or cited source", "evidence_url": ""}


def who_workbook():
    """(newest global burden workbook WHO links, the page that links it)."""
    import fetch_burden
    from atlas_common import Client

    client = Client(None, min_interval=1.0)
    page, _ = client.get(fetch_burden.GHE_PAGE)
    links = re.findall(r"""https://cdn\.who\.int/[^"'\s<>]*daly_global_(\d{4}-\d{2}-\d{2})"""
                       r"""(\.xlsx[^"'\s<>]*)""", page.decode("utf-8", "replace"))
    if not links:
        raise ValueError("no global workbook link on the WHO page")
    stem = fetch_burden.GHE_URL.split("daly_")[0]
    released, rest = max(links)
    data, _ = client.get(f"{stem}daly_global_{released}{rest.replace('&amp;', '&')}")
    return data, fetch_burden.GHE_PAGE


def stored_conditions(root: Path) -> list[dict]:
    return json.loads((root / "config" / "conditions_top100.json").read_text("utf-8"))["conditions"]


def write_table(root: Path, data: bytes, ghe_page: str) -> int:
    """Regenerate the mapping table and the stored categories, keeping corrections."""
    path = root / "config" / "conditions_top100.json"
    catalogue = json.loads(path.read_text(encoding="utf-8"))
    conditions = catalogue["conditions"]
    _, found = ratios(conditions, data)
    all_ages = all_age_ratios(conditions, data)
    old = read_mapping(root)
    rows = []
    for condition in conditions:
        row = rule_row(condition, found.get(condition["id"]), ghe_page)
        kept = old.get(condition["id"], {})
        compared = row["basis"] == "burden_rate" and condition["id"] in all_ages
        rows.append({**row,
                     "all_ages_category": category_of(all_ages[condition["id"]]) if compared else "",
                     "your_category": kept.get("your_category", ""),
                     "your_reason": kept.get("your_reason", "")})
        condition["sex_bucket"] = BUCKET[row["rule_category"]]
        if row["basis"] != "anatomical":
            condition["sex_basis"] = "none" if row["rule_category"] == "both" else "prevalence_skew"
    catalogue["sex_rule"] = RULE_TEXT
    path.write_text(json.dumps(catalogue, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    with mapping_path(root).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def check(root: Path, data: bytes, ghe_page: str) -> list[str]:
    """Rows whose burden-rate label WHO's current file would change."""
    conditions = stored_conditions(root)
    _, found = ratios(conditions, data)
    all_ages = all_age_ratios(conditions, data)
    changed = []
    for cid, row in read_mapping(root).items():
        if row["basis"] != "burden_rate":
            continue
        now = category_of(found[cid]) if cid in found else "not in file"
        if now != row["rule_category"]:
            changed.append(f"Sex mapping for {cid}: the rule now gives {now}, "
                           f"the table says {row['rule_category']}")
        then = category_of(all_ages[cid]) if cid in all_ages else "not in file"
        if row.get("all_ages_category") and then != row["all_ages_category"]:
            changed.append(f"All-age comparison for {cid}: now {then}, "
                           f"the table says {row['all_ages_category']}")
    return changed


def stamp(root: Path, month: str) -> None:
    """Put the effective categories into an existing snapshot's condition summary."""
    import hashlib

    import pipeline_common as pc

    effective = {c["id"]: c for c in apply(stored_conditions(root), read_mapping(root))}
    folder = root / "data" / "snapshots" / month
    path = folder / "condition_summary.csv"
    rows = pc.read_csv(path)
    columns = list(rows[0])
    for row in rows:
        row.update({k: effective[row["condition_id"]][k] for k in ("sex_bucket", "sex_basis")})
    pc.write_csv(path, columns, rows)
    index = json.loads((folder / "snapshot.json").read_text(encoding="utf-8"))
    index["tables"]["condition_summary"]["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    (folder / "snapshot.json").write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    latest = root / "data" / "snapshots" / "latest" / "condition_summary.json"
    payload = json.loads(latest.read_text(encoding="utf-8"))
    if payload["snapshot_id"] == month:
        at = {name: i for i, name in enumerate(payload["columns"])}
        for values in payload["rows"]:
            for key in ("sex_bucket", "sex_basis"):
                values[at[key]] = effective[values[at["condition_id"]]][key]
        latest.write_text(json.dumps(payload, separators=(",", ":")) + "\n", encoding="utf-8")


def build_site(root: Path, site: Path, fetch=who_workbook) -> None:
    """Effective categories for the website, plus WHO ratios when WHO can be read."""
    site = site.resolve()
    if site.is_relative_to((root / "data").resolve()):
        raise SystemExit("WHO ratios are for the built site only, not the repository")
    conditions = apply(stored_conditions(root), read_mapping(root))
    (site / "conditions.json").write_text(
        json.dumps({"conditions": conditions}, ensure_ascii=False), encoding="utf-8")
    try:
        data, _ = fetch()
        year, found = ratios(conditions, data)
    except Exception as err:  # the labels still deploy without the numbers
        print(f"::warning::WHO rate ratios not added: {type(err).__name__}: {err}")
        return
    (site / "data").mkdir(exist_ok=True)
    (site / "data" / "sex_ratios.json").write_text(json.dumps({
        "year": year,
        "ratios": {k: (round(v, 2) if v != float("inf") else None) for k, v in found.items()},
    }), encoding="utf-8")
    print(f"WHO rate ratios added for {len(found)} conditions")


def main(argv=None, root: Path = ROOT) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="rebuild the table from WHO's file")
    mode.add_argument("--check", action="store_true", help="compare the table with WHO's file")
    mode.add_argument("--site", type=Path, help="built website folder")
    mode.add_argument("--stamp", metavar="YYYY-MM", help="update a snapshot's category columns")
    parser.add_argument("--flag", type=Path, help="with --check: append a pull request note")
    args = parser.parse_args(argv)
    if args.site:
        build_site(root, args.site)
    elif args.stamp:
        stamp(root, args.stamp)
    elif args.write:
        print(f"mapped {write_table(root, *who_workbook())} conditions")
    else:
        try:
            changed = check(root, *who_workbook())
        except Exception as err:  # never stops the monthly data
            changed = [f"Sex mapping could not be checked against WHO: {type(err).__name__}"]
        for line in changed:
            print(f"::warning::{line}")
        if changed and args.flag:
            text = args.flag.read_text("utf-8") if args.flag.is_file() else ""
            args.flag.write_text(
                (text or "**Check before relying on this update:**\n")
                + "".join(f"- {line}\n" for line in changed), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
