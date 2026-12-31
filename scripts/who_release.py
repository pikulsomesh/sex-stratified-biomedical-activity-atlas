#!/usr/bin/env python3
"""Record which World Health Organization (WHO) burden release a monthly run saw.

Writes data/snapshots/<month>/who_release.json: the estimate year, the file's address and
checksum, and a checksum of the words on WHO's terms page. No WHO figures are written.
When any of these differ from the last record, --flag gets a short note for the pull
request. A WHO outage is flagged too and never stops the run.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import fetch_burden
from atlas_common import Client, sha256_bytes, utcnow

ROOT = Path(__file__).resolve().parent.parent
WATCHED = {"year": "estimate year", "released": "release date", "sha256": "data file",
           "terms_digest": "terms page"}


def observe(client: Client) -> dict:
    gaps: list[str] = []
    url, year, released = fetch_burden.find_release(client, gaps)
    workbook, _ = client.get(url)
    terms, _ = client.get(fetch_burden.TERMS_URL)
    return {"status": "ok", "year": year, "released": released, "url": url,
            "sha256": sha256_bytes(workbook), "terms_url": fetch_burden.TERMS_URL,
            "terms_digest": fetch_burden.text_digest(terms.decode("utf-8", "replace")),
            "notes": gaps}


def previous(root: Path, month: str) -> dict:
    """The newest readable record up to this month, else the baseline in config/."""
    records = sorted(root.glob("data/snapshots/*/who_release.json"), reverse=True)
    for path in [*records, root / "config" / "who_release.json"]:
        if not path.is_file() or (path.parent.name > month and path.parent.name != "config"):
            continue
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("status") == "ok":
            return record
    return {}


def changes(old: dict, new: dict) -> list[str]:
    return [f"WHO {label} changed: {old[key]} to {new[key]}" for key, label in WATCHED.items()
            if old.get(key) not in (None, "") and old[key] != new[key]]


def main(argv=None, root: Path = ROOT, transport=None, sleep=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--month", required=True)
    parser.add_argument("--flag", type=Path, help="file that gets the pull request note")
    args = parser.parse_args(argv)
    extra = {k: v for k, v in (("transport", transport), ("sleep", sleep)) if v}
    before = previous(root, args.month)
    try:
        record = observe(Client(None, min_interval=1.0, **extra))
        found = changes(before, record)
    except Exception as err:  # WHO being down must not stop the other data
        record = {"status": "failed", "error": f"{type(err).__name__}: {str(err)[:200]}"}
        found = [f"WHO could not be read this month ({record['error']})"]
    record = {"snapshot_id": args.month, "checked_at": utcnow(), **record, "changes": found}
    out = root / "data" / "snapshots" / args.month
    out.mkdir(parents=True, exist_ok=True)
    (out / "who_release.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    for line in found:
        print(f"::warning::{line}")
    if args.flag:
        note = "".join(f"- {line}\n" for line in found)
        args.flag.write_text(f"**Check WHO before relying on this update:**\n{note}"
                             if found else "", encoding="utf-8")
    print(f"who: {record['status']}, {len(found)} changes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
