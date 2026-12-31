#!/usr/bin/env python3
"""Collect EU centrally authorised human medicines from EMA's JSON data file."""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

import atlas_common as common

URL = ("https://www.ema.europa.eu/en/documents/report/"
       "medicines-output-medicines_json-report_en.json")
SOURCE = "ema"
LICENSE_NOTE = ("Source: European Medicines Agency. Reuse is permitted for commercial and "
                "non-commercial purposes provided EMA is acknowledged "
                "(ema.europa.eu/en/about-us/legal-notice). EMA logo and third-party content "
                "are excluded.")
REQUIRED = {"category", "name_of_medicine", "therapeutic_indication", "medicine_url"}
COLUMNS = ["condition_id", "snapshot_id", "approval_jurisdiction", "ema_product_number",
           "name_of_medicine", "inn", "active_substance", "atc_code", "medicine_status",
           "marketing_authorisation_date", "date_field", "holder", "generic_or_hybrid",
           "biosimilar", "match_basis", "matched_term", "match_flag",
           "indication_sex_terms", "mapping_status", "source_url"]
EVENT_COLUMNS = [*COLUMNS, "event_type", "event_date"]
DATE_FIELDS = ("marketing_authorisation_date", "european_commission_decision_date")


def snake(key: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", key.lower()).strip("_")


def parse_date(value) -> str:
    text = str(value or "").strip()
    for fmt, size in (("%d/%m/%Y", 10), ("%Y-%m-%d", 10)):
        try:
            return dt.datetime.strptime(text[:size], fmt).date().isoformat()
        except ValueError:
            pass
    return ""


def parse_payload(payload) -> tuple[list[dict], dict]:
    """Accept a bare list or {"meta": ..., "data": [...]}; fail loudly on drift."""
    meta, records = {}, payload
    if isinstance(payload, dict):
        meta = payload.get("meta") or {k: v for k, v in payload.items() if k != "data"}
        records = payload.get("data")
    if not isinstance(records, list) or not records:
        raise common.FetchError("EMA file has no record list: format changed")
    records = [{snake(k): v for k, v in r.items()} for r in records]
    missing = REQUIRED - set().union(*(r.keys() for r in records[:200]))
    if missing:
        raise common.FetchError(f"EMA file lacks fields {sorted(missing)}: format changed")
    return records, meta


def mesh_names(value) -> set[str]:
    parts = value if isinstance(value, list) else str(value or "").split(";")
    names = [p.strip() for p in parts if p and p.strip()]
    # MeSH writes "Lupus Erythematosus, Systemic"; also try it the other way round.
    names += [" ".join(reversed(n.split(", "))) for n in names if ", " in n]
    return {common.normalise(common.clean_term(n)).lower() for n in names}


def rows_for(condition: dict, records: list[dict], snapshot_id: str) -> list[dict]:
    terms = common.condition_terms(condition)
    pattern = common.condition_matcher(condition)
    wanted = {common.normalise(t).lower() for t in terms}
    rows = []
    for record in records:
        if str(record.get("category", "")).strip().lower() != "human":
            continue
        found = common.analyse_indication(str(record.get("therapeutic_indication") or ""),
                                          pattern)
        mesh = sorted(wanted & mesh_names(record.get("therapeutic_area_mesh")))
        if not found and not mesh:
            continue
        negated = bool(found and found["negated"]) and not mesh
        field = next((f for f in DATE_FIELDS if parse_date(record.get(f))), "")
        rows.append({
            "condition_id": condition["id"], "snapshot_id": snapshot_id,
            "approval_jurisdiction": "EU/EEA",
            "ema_product_number": record.get("ema_product_number", ""),
            "name_of_medicine": record.get("name_of_medicine", ""),
            "inn": record.get("international_non_proprietary_name_common_name", ""),
            "active_substance": record.get("active_substance", ""),
            "atc_code": record.get("atc_code_human", ""),
            "medicine_status": record.get("medicine_status", ""),
            "marketing_authorisation_date": parse_date(record.get(field)) if field else "",
            "date_field": field,
            "holder": record.get("marketing_authorisation_developer_applicant_holder", ""),
            "generic_or_hybrid": record.get("generic_or_hybrid",
                                            record.get("generic", "")),
            "biosimilar": record.get("biosimilar", ""),
            "match_basis": "+".join(n for n, hit in (("mesh_term", mesh),
                                                     ("indication_text", found)) if hit),
            "matched_term": found["matched_term"] if found else mesh[0],
            "match_flag": "negated_or_limitation_only" if negated else "positive",
            "indication_sex_terms": common.sex_label(
                bool(found and not found["negated"] and found["female"]),
                bool(found and not found["negated"] and found["male"])),
            "mapping_status": "needs_review" if negated else "mapped",
            "source_url": record.get("medicine_url", ""),
        })
    return rows


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    common.add_snapshot_args(parser)
    parser.add_argument("--lookback", type=int, default=3)
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--limit", type=int)
    return common.finish_args(parser.parse_args(argv))


def main(argv=None, transport=common.urllib_transport, sleep=None) -> int:
    args = parse_args(argv)
    conditions = common.load_conditions(args.conditions, args.offset, args.limit)
    options = {"sleep": sleep} if sleep else {}
    client = common.Client(cache_dir=args.raw / args.month / SOURCE,
                           transport=transport, **options)
    payload, _ = client.get_json(URL)
    records, meta = parse_payload(payload)
    human = [r for r in records if str(r.get("category", "")).strip().lower() == "human"]
    rows = [row for c in conditions for row in rows_for(c, records, args.month)]
    mapped = {r["source_url"] for r in rows if r["mapping_status"] == "mapped"}
    manifest = {
        "source": SOURCE, "license_note": LICENSE_NOTE,
        "source_meta": meta, "fields_seen": sorted(set().union(*(r.keys() for r in records))),
        "complete": not args.offset and not args.limit,
        "coverage": {"records_total": len(records), "human_medicines": len(human),
                     "human_mapped_to_a_condition": len(mapped),
                     "rows_per_condition": {
                         c["id"]: sum(r["condition_id"] == c["id"] for r in rows)
                         for c in conditions}},
        "inputs": [common.file_record(args.conditions)],
        "count_notes": [
            "Centrally authorised medicines only; national authorisations are not included.",
            "Filter medicine_status before counting medicines as currently authorised.",
            "The date is the product's authorisation, not when an indication was added.",
        ],
    }
    common.write_outputs(args.out, args.month, SOURCE, COLUMNS, rows, manifest,
                         client.requests)
    window = common.month_window(args.month, args.lookback)
    first, last = window[0][1], window[-1][2]
    new = [{**r, "event_type": "marketing_authorisation",
            "event_date": r["marketing_authorisation_date"]}
           for r in rows if first <= (r["marketing_authorisation_date"] or "") <= last]
    common.write_outputs(
        args.out, args.month, f"{SOURCE}_incremental", EVENT_COLUMNS, new,
        {"source": SOURCE, "license_note": LICENSE_NOTE,
         "window_start": first, "window_end": last}, client.requests)
    print(f"ema: {len(rows)} rows from {len(human)} human medicines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
