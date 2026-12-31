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
# Tables that depend on the month's activity and may legitimately be small or empty.
EXEMPT_SUFFIXES = ("_incremental",)


def row_count(path: Path) -> int:
    with path.open(newline="", encoding="utf-8") as handle:
        return max(sum(1 for _ in csv.reader(handle)) - 1, 0)


def compare(previous: Path, current: Path) -> list[str]:
    problems = []
    for old in sorted(previous.glob("*.csv")):
        if old.stem.endswith(EXEMPT_SUFFIXES):
            continue
        new = current / old.name
        before = row_count(old)
        if not new.exists():
            problems.append(f"{old.name}: present in {previous.name}, missing in {current.name}")
            continue
        after = row_count(new)
        if before == 0:
            continue
        change = (after - before) / before
        if change < -MAX_DROP or change > MAX_RISE:
            problems.append(f"{old.name}: {before} rows to {after} ({change:+.0%})")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--month", required=True, help="snapshot id, YYYY-MM")
    args = parser.parse_args(argv)
    current = SNAPSHOTS / args.month
    if not current.is_dir():
        print(f"no snapshot folder for {args.month}")
        return 1
    if not any(current.glob("*.csv")):
        print(f"snapshot {args.month} holds no tables")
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
