#!/usr/bin/env python3
"""Draw a repeatable sample of matched approvals and grants for hand checking.

A reviewer fills in condition_correct and sex_correct (yes/no); the share of
"yes" is the matching precision to report beside the counts. The same input
gives the same sample.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
from pathlib import Path

import pipeline_common as pc

SOURCES = ["fda", "ema", "nih", "ukri", "cordis", "wellcome", "360giving"]
COLUMNS = ["source", "condition_id", "record_id", "matched_term", "title", "sex_terms",
           "source_url", "condition_correct", "sex_correct"]


def as_item(source: str, row: dict) -> dict:
    return {
        "source": source, "condition_id": row.get("condition_id", ""),
        "record_id": row.get("application_number") or row.get("ema_product_number")
        or row.get("source_record_id", ""),
        "matched_term": row.get("matched_term", ""),
        "title": row.get("title") or row.get("brand_names") or row.get("name_of_medicine", ""),
        "sex_terms": row.get("indication_sex_terms") or row.get("record_sex_terms", ""),
        "source_url": row.get("source_url", ""), "condition_correct": "", "sex_correct": "",
    }


def sample(rows_folder: Path, per_group: int) -> list[dict]:
    out = []
    for source in SOURCES:
        groups = collections.defaultdict(list)
        for row in pc.read_csv(rows_folder / f"{source}.csv"):
            if row.get("record_type", "").startswith("aggregate"):
                continue
            if row.get("mapping_status", "mapped") != "mapped":
                continue
            item = as_item(source, row)
            groups[item["condition_id"]].append(item)
        for _, items in sorted(groups.items()):
            items.sort(key=lambda i: hashlib.sha256(
                f"{i['condition_id']}|{i['record_id']}".encode()).hexdigest())
            out += items[:per_group]
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--month", required=True)
    parser.add_argument("--rows", type=Path, help="collector output folder")
    parser.add_argument("--per-condition", type=int, default=3)
    parser.add_argument("--out", type=Path, help="default: <rows>/review_sample.csv")
    args = parser.parse_args(argv)
    folder = args.rows or pc.rows_dir(args.month)
    rows = sample(folder, args.per_condition)
    out = args.out or folder / "review_sample.csv"
    pc.write_csv(out, COLUMNS, rows)
    print(f"{out}: {len(rows)} records to check")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
