#!/usr/bin/env python3
"""Compare approval matching before and after the term lists, on live data.

"Before" is the plain matcher (name, synonyms and cancer wordings, no term lists);
"after" is condition_matcher. Both read the same openFDA labels and EMA file.
Writes matching_counts.csv (per condition) and matching_sample.csv (records that
changed or stayed, with the sentence, for hand checking: fill "correct").
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import sys
from pathlib import Path

import atlas_common as common
import fetch_ema
import fetch_fda

COUNT_COLUMNS = ["condition_id", "source", "before", "after", "added", "removed"]
SAMPLE_COLUMNS = ["condition_id", "source", "change", "record_id", "sentence", "correct"]


def plain_pattern(condition: dict):
    """The matcher as it was before the term lists."""
    bare = {k: v for k, v in condition.items() if k not in ("id", "parts")}
    return common.term_regex(common.condition_terms(bare))


def positive(text: str, pattern) -> str:
    """The first sentence that states the use for the condition, or ""."""
    found = common.analyse_indication(text, pattern)
    if not found or found["negated"]:
        return ""
    return next(s for s in common.split_sentences(text) if pattern.search(s))


def compare(condition: dict, source: str, records: dict, per_group: int):
    """records: {record id: indication text}."""
    old, new = plain_pattern(condition), common.condition_matcher(condition)
    hits = {"before": {}, "after": {}}
    for record_id, text in records.items():
        for name, pattern in (("before", old), ("after", new)):
            sentence = positive(text, pattern)
            if sentence:
                hits[name][record_id] = sentence
    before, after = set(hits["before"]), set(hits["after"])
    groups = {"added": after - before, "removed": before - after, "kept": before & after}
    count = {"condition_id": condition["id"], "source": source, "before": len(before),
             "after": len(after), "added": len(groups["added"]),
             "removed": len(groups["removed"])}
    sample = []
    for change, ids in groups.items():
        chosen = sorted(ids, key=lambda i: hashlib.sha256(
            f"{condition['id']}|{i}".encode()).hexdigest())[:per_group]
        side = "before" if change == "removed" else "after"
        sample += [{"condition_id": condition["id"], "source": source, "change": change,
                    "record_id": i, "sentence": " ".join(hits[side][i].split())[:400],
                    "correct": ""} for i in chosen]
    return count, sample


def fda_search(condition: dict) -> str:
    """Labels that either matcher could accept."""
    bare = {k: v for k, v in condition.items() if k not in ("id", "parts")}
    terms = dict.fromkeys([*common.condition_terms(condition),
                           *common.condition_terms(bare)])
    any_term = " ".join(f'indications_and_usage:"{t}"'
                        for t in fetch_fda.ascii_terms(list(terms)[:fetch_fda.MAX_TERMS]))
    return f"({any_term}) AND _exists_:openfda.application_number"


def fda_records(client, condition) -> dict[str, str]:
    records: dict[str, list] = collections.defaultdict(list)
    for label, _ in fetch_fda.fetch_labels(client, fda_search(condition)):
        text = " ".join(label.get("indications_and_usage", []))
        for number in label.get("openfda", {}).get("application_number", []):
            if number.startswith(("NDA", "BLA")) and text not in records[number]:
                records[number].append(text)
    return {number: "\n".join(texts) for number, texts in records.items()}


def ema_records(client) -> dict[str, str]:
    payload, _ = client.get_json(fetch_ema.URL)
    records, _ = fetch_ema.parse_payload(payload)
    return {str(r.get("ema_product_number") or r.get("name_of_medicine")):
            str(r.get("therapeutic_indication") or "") for r in records
            if str(r.get("category", "")).strip().lower() == "human"}


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    common.add_snapshot_args(parser)
    parser.add_argument("--sources", default="fda,ema")
    parser.add_argument("--per-group", type=int, default=2, help="sampled records per change")
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--limit", type=int)
    return common.finish_args(parser.parse_args(argv))


def main(argv=None, transport=common.urllib_transport, sleep=None) -> int:
    args = parse_args(argv)
    conditions = common.load_conditions(args.conditions, args.offset, args.limit)
    options = {"sleep": sleep} if sleep else {}
    key = common.read_env("OPENFDA_API_KEY")
    client = common.Client(cache_dir=args.raw / args.month / "audit",
                           headers=common.basic_auth(key) if key else {},
                           transport=transport, **options)
    sources = args.sources.split(",")
    ema = ema_records(client) if "ema" in sources else {}
    counts, samples, failed = [], [], []
    for condition in conditions:
        for source in sources:
            try:
                records = ema if source == "ema" else fda_records(client, condition)
            except common.FetchError as err:
                if err.status in (0, 401, 403):
                    raise
                failed.append(f"{condition['id']} {source}: {err}")
                continue
            count, sample = compare(condition, source, records, args.per_group)
            counts.append(count)
            samples += sample
    manifest = {"source": "matching_audit", "failed": failed,
                "note": "US counts are NDA and BLA applications with a matching label; "
                        "EU counts are human medicines of any status, indication text only."}
    for name, columns, rows in (("matching_counts", COUNT_COLUMNS, counts),
                                ("matching_sample", SAMPLE_COLUMNS, samples)):
        common.write_outputs(args.out, args.month, name, columns, rows, manifest,
                             client.requests)
    for c in counts:
        print(f"{c['condition_id']:40} {c['source']}: {c['before']} -> {c['after']}")
    return 2 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
