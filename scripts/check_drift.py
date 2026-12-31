#!/usr/bin/env python3
"""Decide whether this run's data may replace what is published.

Run twice by the monthly refresh:

  --rows DIR   before the tables are built, on the collector output. A required
               source that is missing, empty or far out of line stops the run. An
               optional one is set aside (recorded as failed) with a warning and
               publishing goes on.
  (no --rows)  after the build, on the new snapshot, as a second check of values.

With --published DIR (a copy of the same month as it is on main) a rerun may not
lose a source or shrink one past the limits. --accept names sources whose change a
person has looked at and accepts.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import pipeline_common as pc

ROOT = pc.ROOT
SNAPSHOTS = ROOT / "data" / "snapshots"
MAX_DROP = 0.30
MAX_RISE = 1.00
# Totals over all conditions, each owed to one required source.
TOTALS = {"papers_total": "openalex", "fda_applications": "fda", "ema_medicines": "ema"}
# A condition that had at least this many records and now has none means a fault.
MIN_TO_VANISH = 5
TABLES = ("condition_summary", "papers_by_year", "approvals_by_year", "grants_by_year",
          "country_counts", "topics", "coverage")


def records(folder: Path) -> dict[str, int]:
    """Records collected per source, from the snapshot's source table."""
    path = folder / "source_rows.csv"
    if not path.is_file():
        return {}
    with path.open(newline="", encoding="utf-8") as handle:
        return {r["source"]: int(r["records"]) for r in csv.DictReader(handle) if r["records"]}


def earlier_snapshots(month: str, snapshots: Path) -> list[Path]:
    """Snapshot folders before this month, oldest first."""
    if not snapshots.is_dir():
        return []
    return sorted(p for p in snapshots.iterdir()
                  if p.is_dir() and p.name < month and p.name != "latest")


def baseline(month: str, snapshots: Path) -> dict[str, int]:
    """For each source, its count in the newest earlier snapshot that has it."""
    out: dict[str, int] = {}
    for folder in earlier_snapshots(month, snapshots):
        out.update({s: n for s, n in records(folder).items() if n > 0})
    return out


def moved(old: int, new: int) -> str:
    """A description of the change when it is outside the limits, else ''."""
    if old <= 0:
        return ""
    change = (new - old) / old
    if change < -MAX_DROP or change > MAX_RISE:
        return f"{old} to {new} ({change:+.0%})"
    return ""


def collected_rows(folder: Path, source: str) -> int | None:
    """Rows a collector delivered, or None when it did not deliver a table."""
    manifest = pc.read_json(folder / f"{source}.manifest.json")
    table = folder / f"{source}.csv"
    if not manifest or manifest.get("status") == "failed" or not table.is_file():
        return None
    return len(pc.read_csv(table))


def set_aside(folder: Path, source: str, month: str, reason: str) -> None:
    """Make every later step treat the source as failed."""
    (folder / f"{source}.csv").unlink(missing_ok=True)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{source}.manifest.json").write_text(json.dumps(
        {"snapshot_id": month, "source": source, "status": "failed",
         "error": f"not used: {reason}"}, indent=2) + "\n", encoding="utf-8")


def gate(month: str, rows: Path, snapshots: Path, published: Path | None,
         accept: set[str]) -> tuple[list[str], list[str]]:
    """Errors stop the run; warnings are reported. Optional sources may be set aside."""
    errors: list[str] = []
    warnings: list[str] = []
    before = baseline(month, snapshots)
    now_public = records(published) if published else {}
    for source in pc.ALL_SOURCES:
        count = collected_rows(rows, source)
        required = source in pc.REQUIRED_SOURCES
        public = now_public.get(source, 0)
        reference = public or before.get(source, 0)
        if count is None:
            problem = "not collected"
        elif count == 0:
            problem = "the table is empty"
        else:
            problem = moved(reference, count)
        if not problem:
            continue
        if count is None and not required and not reference:
            continue  # never collected, so nothing is lost
        if source in accept:
            warnings.append(f"{source}: {problem} (accepted for this run)")
        elif public:
            errors.append(f"{source}: {problem}; this rerun would replace published {month} "
                          f"data ({public} records)")
        elif required:
            errors.append(f"{source}: {problem}; this source is required")
        else:
            warnings.append(f"{source}: {problem}; publishing without it")
            if count is not None:
                set_aside(rows, source, month, problem)
    # Country-table sources have no published row count: the manifest says if they were read.
    read_before = pc.read_json(published / "country_condition.manifest.json") \
        .get("grant_sources", {}) if published else {}
    for source in pc.COUNTRY_SOURCES:
        count = collected_rows(rows, source)
        if count:
            continue
        problem = "not collected" if count is None else "the table is empty"
        public = read_before.get(source) == "ok"
        if not public and not (rows / f"{source}.manifest.json").is_file():
            continue
        if source in accept:
            warnings.append(f"{source}: {problem} (accepted for this run)")
        elif public:
            errors.append(f"{source}: {problem}; this rerun would remove it from published {month}")
        else:
            warnings.append(f"{source}: {problem}; publishing without it")
            if count is not None:
                set_aside(rows, source, month, problem)
    return errors, warnings


def compare(previous: Path, current: Path) -> list[str]:
    """Required sources that went missing or moved too far since `previous`."""
    problems = []
    before, after = records(previous), records(current)
    for source in pc.REQUIRED_SOURCES:
        old = before.get(source)
        if old is None:
            continue
        if not after.get(source):
            problems.append(f"{source}: collected in {previous.name}, not in {current.name}")
        elif moved(old, after[source]):
            problems.append(f"{source}: {moved(old, after[source])} records")
    return problems


def summary(folder: Path) -> dict[str, dict]:
    return {r["condition_id"]: r for r in pc.read_csv(folder / "condition_summary.csv")}


def table_rows(folder: Path) -> dict[str, int]:
    return {name: len(pc.read_csv(folder / f"{name}.csv")) for name in TABLES
            if (folder / f"{name}.csv").is_file()}


def compare_values(previous: Path, current: Path, accept: set[str]) -> list[str]:
    """Totals, per-condition counts and table sizes against an earlier state."""
    problems = []
    before, after = summary(previous), summary(current)
    for column, source in TOTALS.items():
        if source in accept:
            continue
        old = sum(int(pc.number(r.get(column))) for r in before.values())
        new = sum(int(pc.number(r.get(column))) for r in after.values())
        if moved(old, new):
            problems.append(f"total {column}: {moved(old, new)}")
        gone = sorted(cid for cid, row in before.items()
                      if cid in after and pc.number(row.get(column)) >= MIN_TO_VANISH
                      and pc.number(after[cid].get(column)) == 0)
        if gone:
            problems.append(f"{column}: now zero or blank for {', '.join(gone[:5])}"
                            f"{' and others' if len(gone) > 5 else ''}")
    new_sizes = table_rows(current)
    for name, size in table_rows(previous).items():
        if size and not new_sizes.get(name):
            problems.append(f"{name}.csv: had {size} rows, now none")
    return problems


def check_snapshot(month: str, snapshots: Path, published: Path | None,
                   accept: set[str]) -> tuple[list[str], list[str]]:
    current = snapshots / month
    errors: list[str] = []
    warnings: list[str] = []
    after = records(current)
    for source in pc.REQUIRED_SOURCES:
        if not after.get(source) and source not in accept:
            errors.append(f"{source}: required, and missing from {month}")
    against = [p for p in earlier_snapshots(month, snapshots)[-1:]]
    if published and (published / "source_rows.csv").is_file():
        against.append(published)
    for previous in against:
        for problem in compare(previous, current):
            if problem.split(":")[0] not in accept:
                errors.append(problem)
        errors += compare_values(previous, current, accept)
        for source, old in records(previous).items():
            if source not in pc.REQUIRED_SOURCES and old and not after.get(source):
                warnings.append(f"{source}: had {old} records before, not in {month}")
    for cid, row in summary(current).items():
        if row.get("fda_applications") == "0" and pc.number(row.get("ema_medicines")) >= 10:
            warnings.append(f"{cid}: no US application but {row['ema_medicines']} EU medicines; "
                            "check the search terms")
    return list(dict.fromkeys(errors)), list(dict.fromkeys(warnings))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--month", required=True, help="snapshot id, YYYY-MM")
    parser.add_argument("--rows", type=Path, help="collector output; checks it before the build")
    parser.add_argument("--published", type=Path, help="copy of this month as published")
    parser.add_argument("--accept", default="", help="sources, comma separated")
    args = parser.parse_args(argv)
    accept = {s.strip() for s in args.accept.split(",") if s.strip()}
    unknown = accept - set(pc.ALL_SOURCES) - set(pc.COUNTRY_SOURCES)
    if unknown:
        print(f"unknown source in --accept: {', '.join(sorted(unknown))}")
        return 1
    published = args.published if args.published and args.published.is_dir() else None
    if args.rows:
        errors, warnings = gate(args.month, args.rows, SNAPSHOTS, published, accept)
    else:
        current = SNAPSHOTS / args.month
        if not current.is_dir():
            print(f"no snapshot folder for {args.month}")
            return 1
        if not records(current):
            print(f"snapshot {args.month} holds no collected source")
            return 1
        errors, warnings = check_snapshot(args.month, SNAPSHOTS, published, accept)
    for warning in warnings:
        print(f"::warning::{warning}")
    for error in errors:
        print(f"::error::drift: {error}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
