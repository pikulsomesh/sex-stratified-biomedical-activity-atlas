#!/usr/bin/env python3
"""Repository acceptance checks: secrets, tone, schemas, cancer disaggregation.

Exit status 0 means every check passed. Run from anywhere in the repository.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent

SECRET_PATTERNS = {
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b|\bgithub_pat_[A-Za-z0-9_]{30,}"),
    "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "key in query string": re.compile(r"[?&](?:api_key|apikey|access_token)=[A-Za-z0-9_\-]{12,}"),
    "bearer token": re.compile(r"Bearer\s+[A-Za-z0-9_\-\.]{20,}"),
    "assigned key": re.compile(r"(?:OPENALEX_API_KEY|API_KEY|SECRET|TOKEN)\s*[=:]\s*['\"][A-Za-z0-9_\-]{16,}['\"]"),
}
EMAIL = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
EMAIL_ALLOWED_SUFFIXES = ("@users.noreply.github.com", "@noreply.github.com",
                          "@example.com", "@example.org")

# Words that assert a cause, an intent or a judgement. Project-authored prose only.
TONE = re.compile(
    r"\b(discriminat\w*|misogyn\w*|sexis[tm]\w*|malice|malicious\w*|neglect\w*|"
    r"under[- ]?fund\w*|under[- ]?research\w*|overlooked|unfair\w*|inequit\w*|"
    r"injustice|shameful\w*|alarming\w*|shocking\w*|patriarch\w*)\b",
    re.IGNORECASE,
)
TONE_GLOBS = ("README.md", "DATA_SOURCES.md", "paper/*.md", "docs/*.html", "docs/*.js")

SOURCE_ROW_COLUMNS = ("condition_id", "snapshot_id", "source_url")
GENERIC_CANCER = {"cancer", "cancers", "neoplasm", "neoplasms", "all cancers", "malignant neoplasms"}


def tracked_files() -> list[Path]:
    out = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=ROOT, check=True, capture_output=True,
    ).stdout.decode()
    return [ROOT / p for p in out.split("\0") if p and (ROOT / p).is_file()]


def scan_text(text: str, where: str) -> list[str]:
    problems = [f"{where}: possible {name}" for name, pat in SECRET_PATTERNS.items() if pat.search(text)]
    for match in EMAIL.finditer(text):
        if not match.group(0).lower().endswith(EMAIL_ALLOWED_SUFFIXES):
            problems.append(f"{where}: email address")
            break
    return problems


def check_secrets() -> list[str]:
    problems: list[str] = []
    for path in tracked_files():
        text = path.read_text(encoding="utf-8", errors="ignore")
        problems += scan_text(text, str(path.relative_to(ROOT)))
    # Added lines anywhere in history. Commit headers are not scanned here.
    log = subprocess.run(
        ["git", "log", "-p", "--all", "--no-color", "--format=commit %h"],
        cwd=ROOT, check=True, capture_output=True,
    ).stdout.decode("utf-8", errors="ignore")
    commit = "?"
    seen: set[str] = set()
    for line in log.splitlines():
        if line.startswith("commit "):
            commit = line.split()[1]
        elif line.startswith("+") and not line.startswith("+++"):
            for problem in scan_text(line, f"history commit {commit}"):
                if problem not in seen:
                    seen.add(problem)
                    problems.append(problem)
    return problems


def check_tone() -> list[str]:
    problems = []
    for pattern in TONE_GLOBS:
        for path in ROOT.glob(pattern):
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                for match in TONE.finditer(line):
                    problems.append(f"{path.relative_to(ROOT)}:{number}: wording '{match.group(0)}'")
    return problems


def load_conditions(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return data["conditions"] if isinstance(data, dict) else data


def check_config() -> list[str]:
    problems: list[str] = []
    for path in sorted((ROOT / "config").glob("*.json")):
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            problems.append(f"{path.relative_to(ROOT)}: invalid JSON ({exc})")
    top = ROOT / "config" / "conditions_top100.json"
    if problems or not top.exists():
        return problems
    schema = json.loads((ROOT / "schemas" / "condition.schema.json").read_text())
    validator = Draft202012Validator(schema)
    seen: set[str] = set()
    for row in load_conditions(top):
        label = row.get("id", "?")
        problems += [f"condition {label}: {e.message}" for e in validator.iter_errors(row)]
        if label in seen:
            problems.append(f"condition {label}: duplicate id")
        seen.add(label)
        if str(row.get("name", "")).strip().lower() in GENERIC_CANCER:
            problems.append(f"condition {label}: pooled cancer rows are not allowed in the primary list")
    return problems


def check_country_tables(manifest_path: Path, manifest: dict) -> list[str]:
    """The country tables are derived, not source rows: each value needs its own link."""
    problems: list[str] = []
    tables = (("country_condition.csv", "sha256", "dalys_thousands", "burden_source_url"),
              ("country_condition_funders.csv", "funder_sha256", "grant_count", "source_url"))
    for name, key, value_column, url_column in tables:
        path = manifest_path.with_name(name)
        rel = path.relative_to(ROOT)
        if not path.is_file():
            problems.append(f"{rel}: listed in the country manifest but missing")
            continue
        if manifest.get(key) != hashlib.sha256(path.read_bytes()).hexdigest():
            problems.append(f"{rel}: sha256 does not match its manifest")
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            missing = [c for c in ("snapshot_id", value_column, url_column)
                       if c not in (reader.fieldnames or [])]
            if missing:
                problems.append(f"{rel}: missing columns {missing}")
                continue
            for number, row in enumerate(reader, 2):
                if not row["snapshot_id"] or (row[value_column] and not row[url_column]):
                    problems.append(f"{rel}:{number}: value without snapshot_id or source link")
                    break
    return problems


def check_snapshots() -> list[str]:
    problems: list[str] = []
    schema = json.loads((ROOT / "schemas" / "manifest.schema.json").read_text())
    validator = Draft202012Validator(schema)
    for copied in sorted(ROOT.glob("data/snapshots/*/manifests/*.manifest.json")):
        try:
            manifest = json.loads(copied.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            problems.append(f"{copied.relative_to(ROOT)}: invalid JSON ({exc})")
            continue
        problems += [f"{copied.relative_to(ROOT)}: {e.message}"
                     for e in validator.iter_errors(manifest)]
    for manifest_path in sorted(ROOT.glob("data/snapshots/*/*.manifest.json")):
        rel = manifest_path.relative_to(ROOT)
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        problems += [f"{rel}: {e.message}" for e in validator.iter_errors(manifest)]
        if manifest_path.name == "country_condition.manifest.json":
            problems += check_country_tables(manifest_path, manifest)
            continue
        csv_path = manifest_path.with_name(manifest_path.name.replace(".manifest.json", ".csv"))
        if not csv_path.exists():
            continue
        digest = hashlib.sha256(csv_path.read_bytes()).hexdigest()
        if manifest.get("sha256") != digest:
            problems.append(f"{rel}: sha256 does not match {csv_path.name}")
        with csv_path.open(newline="", encoding="utf-8") as handle:
            header = next(csv.reader(handle), [])
        missing = [c for c in SOURCE_ROW_COLUMNS if c not in header]
        if missing:
            problems.append(f"{csv_path.relative_to(ROOT)}: missing columns {missing}")
    return problems


def check_aggregates() -> list[str]:
    """Every published table row carries a snapshot id and a source link."""
    problems: list[str] = []
    for index_path in sorted(ROOT.glob("data/snapshots/*/snapshot.json")):
        index = json.loads(index_path.read_text(encoding="utf-8"))
        for name, expected in index.get("tables", {}).items():
            path = index_path.parent / f"{name}.csv"
            rel = path.relative_to(ROOT)
            if not path.is_file():
                problems.append(f"{rel}: listed in snapshot.json but missing")
                continue
            if hashlib.sha256(path.read_bytes()).hexdigest() != expected["sha256"]:
                problems.append(f"{rel}: sha256 does not match snapshot.json")
            with path.open(newline="", encoding="utf-8") as handle:
                reader = csv.DictReader(handle)
                fields = reader.fieldnames or []
                if "snapshot_id" not in fields or "source_url" not in fields:
                    problems.append(f"{rel}: needs snapshot_id and source_url columns")
                    continue
                for number, row in enumerate(reader, 2):
                    if not row["snapshot_id"] or not row["source_url"]:
                        problems.append(f"{rel}:{number}: empty snapshot_id or source_url")
                        break
    return problems


def main() -> int:
    checks = {
        "secrets and emails": check_secrets,
        "tone": check_tone,
        "configuration": check_config,
        "snapshots": check_snapshots,
        "traceability": check_aggregates,
    }
    failed = False
    for name, check in checks.items():
        problems = check()
        print(f"[{'FAIL' if problems else ' ok '}] {name}")
        for problem in problems[:50]:
            print(f"       {problem}")
        failed = failed or bool(problems)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
