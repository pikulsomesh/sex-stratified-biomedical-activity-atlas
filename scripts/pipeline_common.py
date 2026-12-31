"""Helpers shared by the joining, metrics and paper scripts."""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

import sex_mapping

ROOT = Path(__file__).resolve().parent.parent

BUCKETS = ["female_predominant_or_specific", "male_predominant_or_specific",
           "shared_or_sex_neutral", "unassigned_or_missing"]
BUCKET_SHORT = {"female_predominant_or_specific": "female", "male_predominant_or_specific": "male",
                "shared_or_sex_neutral": "both", "unassigned_or_missing": "none"}
GRANT_SOURCES = ["nih", "ukri", "cordis", "wellcome", "gates", "360giving"]


def apart(row) -> bool:
    """A grant row shown on its own and left out of every grant total. COVID-19 grants from
    360Giving publishers other than Wellcome mostly paid for relief and running services, not
    work on the disease (second hand check, AI-graded)."""
    return row.get("source") == "360giving" and row.get("condition_id") == "covid-19"
ALL_SOURCES = ["openalex", "fda", "ema", *GRANT_SOURCES]
# Without these a month is not published. Every other source may fail and be left out.
REQUIRED_SOURCES = ["openalex", "fda", "ema", "nih"]
# Optional sources that feed the country table only, so they have no row in source_rows.csv.
COUNTRY_SOURCES = ["dst_india", "fwf", "cihr", "rcn"]


def rows_dir(month: str, raw: Path = ROOT / "data" / "raw") -> Path:
    """Record-level collector output. Git ignores it; aggregates are committed."""
    return raw / month / "rows"


def read_csv(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    csv.field_size_limit(10_000_000)
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, columns: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n",
                                extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def load_conditions(root: Path = ROOT) -> list[dict]:
    data = read_json(root / "config" / "conditions_top100.json")
    conditions = data["conditions"] if isinstance(data, dict) else data
    return sex_mapping.apply(conditions, sex_mapping.read_mapping(root))


def number(value) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def year_of(text: str) -> str:
    match = re.match(r"(19|20)\d{2}", str(text or ""))
    return match.group(0) if match else ""
