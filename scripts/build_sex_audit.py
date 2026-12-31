#!/usr/bin/env python3
"""Join the condition mapping with case figures into one readable audit table.

Inputs: config/sex_mapping.csv (the label and the rule that decided it),
config/sex_case_shares.csv (case figures from US federal sources) and
config/sex_cutoff_labels.csv (labels at other cut-offs). Writes config/sex_mapping_audit.csv
and config/sex_group_counts.csv. No World Health Organization (WHO) values are read or
written, except by --cutoffs, which downloads WHO's file and writes labels only.
"""
from __future__ import annotations

import argparse
import collections
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CUTOFF = 1.5
GROUPS = ["female_anatomical", "female_predominant", "shared", "male_predominant",
          "male_anatomical"]
LABEL_GROUP = {"female": "female_predominant", "male": "male_predominant", "both": "shared"}
RULE = {
    "anatomical": "Tied to {c} anatomy or pregnancy.",
    "burden_rate": "Age-standardised female and male DALY rates, WHO 2023, cut-off 1.5.",
    "cited_ratio": "A cited source gives a figure by sex.",
    "cited_statement": "A cited source states a direction without a figure.",
    "no_evidence": "No burden rate or cited source.",
}
# Case figures that count cases; deaths and direction-only statements are shown, not compared.
CASE_MEASURES = {"prevalence", "incidence", "diagnoses", "ratio_stated"}
AUDIT = ["condition_id", "condition_name", "sex_group", "decided_by", "sex_rule",
         "sex_source_url", "female_case_share", "share_basis", "case_measure",
         "female_to_male_case_ratio", "female_value", "male_value", "unit", "case_year",
         "case_source_name", "case_source_url", "case_check", "case_label_at_1_5",
         "case_agrees", "label_at_1_25", "label_at_1_85", "label_us_at_1_5",
         "sex_near_cutoff", "note"]


def read(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write(path: Path, columns: list, rows: list) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, columns, restval="", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def label_of(ratio: float, cutoff: float = CUTOFF) -> str:
    if ratio >= cutoff:
        return "female"
    return "male" if ratio <= 1 / cutoff else "both"


def group_of(label: str, anatomical: bool) -> str:
    return f"{label}_anatomical" if anatomical else LABEL_GROUP[label]


def audit_row(mapped: dict, case: dict, cut: dict) -> dict:
    label = mapped.get("your_category") or mapped["rule_category"]
    basis = "user_correction" if mapped.get("your_category") else mapped["basis"]
    anatomical = basis == "anatomical"
    ratio = case.get("female_to_male_ratio", "")
    compared = case.get("case_measure") in CASE_MEASURES and ratio and not anatomical
    case_label = label_of(float(ratio)) if compared else ""
    at_low, at_high = cut.get("group_at_1_25", ""), cut.get("group_at_1_85", "")
    return {
        "condition_id": mapped["condition_id"], "condition_name": mapped["condition_name"],
        "sex_group": group_of(label, anatomical), "decided_by": basis,
        "sex_rule": mapped.get("your_reason") if mapped.get("your_category")
        else RULE[basis].format(c=label),
        "sex_source_url": "" if mapped.get("your_category") else mapped["evidence_url"],
        "female_case_share": case.get("female_case_share", ""),
        "share_basis": case.get("share_basis", ""),
        "case_measure": case.get("case_measure", ""), "female_to_male_case_ratio": ratio,
        "female_value": case.get("female_value", ""), "male_value": case.get("male_value", ""),
        "unit": case.get("unit", ""), "case_year": case.get("year", ""),
        "case_source_name": case.get("source_name", ""),
        "case_source_url": case.get("source_url", ""), "case_check": case.get("checked", ""),
        "case_label_at_1_5": case_label,
        "case_agrees": ("yes" if case_label == label else "no") if case_label else "",
        "label_at_1_25": at_low, "label_at_1_85": at_high,
        "label_us_at_1_5": cut.get("group_us_at_1_5", ""),
        "sex_near_cutoff": str(any(x and x != label for x in (at_low, at_high))).lower(),
        "note": case.get("note", ""),
    }


def group_counts(rows: list[dict]) -> list[dict]:
    """Group sizes under each choice. Rows not decided by the rate rule keep their group."""
    out = []
    for name, column in (("cut_off_1.25", "label_at_1_25"), ("cut_off_1.5", None),
                         ("cut_off_1.85", "label_at_1_85"),
                         ("us_rates_cut_off_1.5", "label_us_at_1_5")):
        groups = collections.Counter()
        for row in rows:
            other = row[column] if column else ""
            if not other:
                groups[row["sex_group"]] += 1
            elif other in LABEL_GROUP:
                groups[LABEL_GROUP[other]] += 1
            else:
                groups["no_estimate"] += 1
        out.append({"choice": name, **{g: groups[g] for g in GROUPS},
                    "no_estimate": groups["no_estimate"], "total": sum(groups.values())})
    return out


def cutoff_labels(conditions: list[dict], mapping: list[dict], found: dict) -> list[dict]:
    """Global labels at 1.25 and 1.85 from WHO ratios; the US column is left as it was."""
    wanted = {r["condition_id"] for r in mapping if r["basis"] == "burden_rate"}
    return [{"condition_id": c["id"], "group_at_1_25": label_of(found[c["id"]], 1.25),
             "group_at_1_85": label_of(found[c["id"]], 1.85)}
            for c in conditions if c["id"] in wanted and c["id"] in found]


def main(argv=None, root: Path = ROOT) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cutoffs", action="store_true",
                        help="recompute the 1.25 and 1.85 labels from WHO's current file")
    args = parser.parse_args(argv)
    config = root / "config"
    mapping = read(config / "sex_mapping.csv")
    cut_path = config / "sex_cutoff_labels.csv"
    cuts = {r["condition_id"]: r for r in read(cut_path)}
    if args.cutoffs:
        import sex_mapping as sm

        conditions = sm.stored_conditions(root)
        data, _ = sm.who_workbook()
        _, found = sm.ratios(conditions, data)
        for row in cutoff_labels(conditions, mapping, found):
            cuts.setdefault(row["condition_id"], {}).update(row)
        write(cut_path, ["condition_id", "group_at_1_25", "group_at_1_85", "group_us_at_1_5"],
              list(cuts.values()))
    cases = {r["condition_id"]: r for r in read(config / "sex_case_shares.csv")}
    rows = [audit_row(m, cases.get(m["condition_id"], {}), cuts.get(m["condition_id"], {}))
            for m in mapping]
    write(config / "sex_mapping_audit.csv", AUDIT, rows)
    counts = group_counts(rows)
    write(config / "sex_group_counts.csv", list(counts[0]), counts)
    print(f"audit: {len(rows)} conditions")
    return 0


if __name__ == "__main__":
    sys.exit(main())
