#!/usr/bin/env python3
"""Fail a refresh when a table's row count moves too far from the last snapshot.

A large swing usually means an upstream schema or service change, so the run
stops before anything is published.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOTS = ROOT / "data" / "snapshots"
MAX_DROP = 0.30
MAX_RISE = 1.00


def records(folder: Path) -> dict[str, int]:
    """Records collected per source, from the snapshot's source table."""
    path = folder / "source_rows.csv"
    if not path.is_file():
        return {}
    with path.open(newline="", encoding="utf-8") as handle:
        return {r["source"]: int(r["records"]) for r in csv.DictReader(handle) if r["records"]}


def compare(previous: Path, current: Path) -> list[str]:
    problems = []
    before, after = records(previous), records(current)
    for source, old in sorted(before.items()):
        if source not in after:
            problems.append(f"{source}: collected in {previous.name}, not in {current.name}")
            continue
        if old == 0:
            continue
        change = (after[source] - old) / old
        if change < -MAX_DROP or change > MAX_RISE:
            problems.append(f"{source}: {old} records to {after[source]} ({change:+.0%})")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--month", required=True, help="snapshot id, YYYY-MM")
    args = parser.parse_args(argv)
    current = SNAPSHOTS / args.month
    if not current.is_dir():
        print(f"no snapshot folder for {args.month}")
        return 1
    if not records(current):
        print(f"snapshot {args.month} holds no collected source")
        return 1
    earlier = sorted(p for p in SNAPSHOTS.iterdir()
                     if p.is_dir() and p.name < args.month and p.name != "latest")
    if not earlier:
        print("first snapshot: nothing to compare against")
        return 0
    problems = compare(earlier[-1], current)
    for problem in problems:
        print(f"drift: {problem}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
