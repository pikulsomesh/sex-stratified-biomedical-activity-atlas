#!/usr/bin/env python3
"""Collect US approvals: openFDA Drugs@FDA joined to label indication text.

Writes fda.csv (one row per condition and application), fda_unmapped.csv
(NDA/BLA approvals with no condition match) and fda_incremental.csv (approval
events dated in the look-back window).
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import re
import sys
import unicodedata
import zipfile
from pathlib import Path

import atlas_common as common

API = "https://api.fda.gov"
SOURCE = "fda"
LICENSE_NOTE = ("openFDA content is CC0 1.0 unless otherwise noted (open.fda.gov/license). "
                "Do not imply FDA endorsement.")
PAGE_SIZE = 1000
MAX_SKIP = 25000
MAX_TERMS = 40

COLUMNS = ["condition_id", "snapshot_id", "approval_jurisdiction", "application_number",
           "application_type", "sponsor_name", "brand_names", "active_ingredients",
           "original_approval_date", "latest_efficacy_supplement_date",
           "n_efficacy_supplements", "marketing_statuses", "label_set_id",
           "label_effective_time", "matched_term", "match_flag", "indication_sex_terms",
           "mapping_status", "source_url", "label_source_url", "label_sex_in_clinical_sections"]
EVENT_COLUMNS = [*COLUMNS, "event_type", "event_date"]
UNMAPPED_COLUMNS = ["snapshot_id", "application_number", "application_type", "sponsor_name",
                    "brand_names", "active_ingredients", "original_approval_date",
                    "marketing_statuses", "source_url"]


def iso(date: str) -> str:
    date = date or ""
    return f"{date[:4]}-{date[4:6]}-{date[6:8]}" if re.fullmatch(r"\d{8}", date) else ""


def summarise_application(app: dict) -> dict:
    number = app["application_number"]
    approved = [s for s in app.get("submissions", []) if s.get("submission_status") == "AP"]
    originals = sorted(iso(s.get("submission_status_date")) for s in approved
                       if s.get("submission_type") == "ORIG" and s.get("submission_status_date"))
    efficacy = sorted(iso(s.get("submission_status_date")) for s in approved
                      if s.get("submission_type") == "SUPPL"
                      and str(s.get("submission_class_code", "")).upper() == "EFFICACY"
                      and s.get("submission_status_date"))
    products = app.get("products", [])

    def join(values):
        return "; ".join(sorted({v.strip() for v in values if v and v.strip()}))

    return {
        "application_number": number,
        "application_type": re.match(r"[A-Za-z]*", number).group(0).upper(),
        "sponsor_name": app.get("sponsor_name", ""),
        "brand_names": join(p.get("brand_name") for p in products),
        "active_ingredients": join(i.get("name") for p in products
                                   for i in p.get("active_ingredients", [])),
        "original_approval_date": originals[0] if originals else "",
        "latest_efficacy_supplement_date": efficacy[-1] if efficacy else "",
        "n_efficacy_supplements": len(efficacy),
        "efficacy_dates": efficacy,
        "marketing_statuses": join(p.get("marketing_status") for p in products),
        "source_url": common.build_url(
            f"{API}/drug/drugsfda.json", {"search": f'application_number:"{number}"'}),
    }


def load_applications(client: common.Client) -> tuple[dict, str]:
    """Whole Drugs@FDA dataset from the bulk files listed in download.json."""
    index, _ = client.get_json(f"{API}/download.json")
    dataset = index["results"]["drug"]["drugsfda"]
    apps = {}
    for part in dataset["partitions"]:
        body, _ = client.get(part["file"])
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            for member in archive.namelist():
                for app in json.loads(archive.read(member))["results"]:
                    if app.get("application_number"):
                        apps[app["application_number"]] = summarise_application(app)
    if not apps:
        raise common.FetchError("Drugs@FDA download contained no applications")
    return apps, dataset.get("export_date", "")


def ascii_terms(terms) -> list[str]:
    """openFDA answers HTTP 400 to non-ASCII search text: fold accents and curly
    apostrophes, and drop the duplicates that folding leaves."""
    out = {}
    for term in terms:
        folded = unicodedata.normalize("NFKD", term.replace("\u2019", "'"))
        folded = folded.encode("ascii", "ignore").decode()
        out.setdefault(folded.lower(), folded)
    return list(out.values())


def label_search(condition: dict) -> str:
    terms = ascii_terms(common.condition_terms(condition, MAX_TERMS))
    any_term = " ".join(f'indications_and_usage:"{t}"' for t in terms)
    return f"({any_term}) AND _exists_:openfda.application_number"


def fetch_labels(client: common.Client, search: str):
    """Yield (label, page_url). Follows the Link header, falling back to skip."""
    base = {"search": search, "sort": "effective_time:asc", "limit": PAGE_SIZE}
    url, skip, linked = common.build_url(f"{API}/drug/label.json", base), 0, False
    while url:
        try:
            data, record = client.get_json(url)
        except common.FetchError as err:
            if err.status == 404:  # openFDA answers 404 when nothing matches
                return
            raise
        for label in data.get("results", []):
            yield label, record["url"]
        total = data.get("meta", {}).get("results", {}).get("total", 0)
        next_link = re.search(r'<([^>]+)>;\s*rel="next"', record.get("link", ""))
        if next_link:
            url, linked = next_link.group(1), True
            continue
        if linked:  # search_after paging ends when the Link header stops
            return
        skip += PAGE_SIZE
        if skip >= total:
            return
        if skip > MAX_SKIP:
            raise common.FetchError(f"more than {MAX_SKIP + PAGE_SIZE} labels for one search")
        url = common.build_url(f"{API}/drug/label.json", {**base, "skip": skip})


CLINICAL_SECTIONS = ("clinical_studies", "clinical_pharmacology", "pharmacokinetics",
                     "use_in_specific_populations")
SEX_IN_CLINICAL = re.compile(
    r"\b(?:sex|gender)\b|\bmale and female (?:patients|subjects)\b", re.I)


def mentions_sex(label: dict) -> str:
    """"true"/"false" if the label has clinical sections, "" if it has none."""
    text = " ".join(part for key in CLINICAL_SECTIONS for part in label.get(key, []))
    if not text:
        return ""
    return "true" if SEX_IN_CLINICAL.search(text) or common.TOGETHER.search(text) else "false"


def match_condition(condition: dict, labels) -> dict:
    """Aggregate label matches by application number."""
    pattern = common.condition_matcher(condition)
    by_app: dict[str, dict] = {}
    for label, page_url in labels:
        text = " ".join(label.get("indications_and_usage", []))
        found = common.analyse_indication(text, pattern)
        if not found:
            continue
        for number in label.get("openfda", {}).get("application_number", []):
            entry = by_app.setdefault(number, {
                "negated": True, "female": False, "male": False, "label_effective_time": "",
                "label_set_id": "", "matched_term": "", "label_source_url": "",
                "sex_clinical": ""})
            better = (not found["negated"], iso(label.get("effective_time")))
            if better >= (not entry["negated"], entry["label_effective_time"]):
                entry.update(label_set_id=label.get("set_id", ""),
                             label_effective_time=better[1], label_source_url=page_url,
                             matched_term=found["matched_term"])
            entry["sex_clinical"] = max(entry["sex_clinical"], mentions_sex(label))
            if not found["negated"]:
                # sex words count only from labels where the use is stated positively
                entry["female"] |= found["female"]
                entry["male"] |= found["male"]
                entry["negated"] = False
    return by_app


def condition_rows(condition, matches, apps, snapshot_id) -> tuple[list[dict], int]:
    rows, orphan = [], 0
    for number in sorted(matches):
        app, entry = apps.get(number), matches[number]
        if not app or not (app["original_approval_date"] or app["efficacy_dates"]):
            orphan += 1  # monograph, unapproved, CBER or tentative: no approval record
            continue
        rows.append({
            "condition_id": condition["id"], "snapshot_id": snapshot_id,
            "approval_jurisdiction": "US",
            **{k: app[k] for k in app if k != "efficacy_dates"},
            "label_set_id": entry["label_set_id"],
            "label_effective_time": entry["label_effective_time"],
            "matched_term": entry["matched_term"],
            "match_flag": "negated_or_limitation_only" if entry["negated"] else "indication_text",
            "indication_sex_terms": common.sex_label(entry["female"], entry["male"]),
            "mapping_status": "needs_review" if entry["negated"] else "mapped",
            "label_source_url": entry["label_source_url"],
            "label_sex_in_clinical_sections": entry["sex_clinical"],
        })
    return rows, orphan


def events(rows, apps, first: str, last: str) -> list[dict]:
    out = []
    for row in rows:
        dates = [("original_approval", row["original_approval_date"])]
        dates += [("efficacy_supplement", d)
                  for d in apps[row["application_number"]]["efficacy_dates"]]
        out += [{**row, "event_type": kind, "event_date": date}
                for kind, date in dates if date and first <= date <= last]
    return out


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    common.add_snapshot_args(parser)
    parser.add_argument("--lookback", type=int, default=3,
                        help="months of approval events, ending at --month")
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--limit", type=int)
    return common.finish_args(parser.parse_args(argv))


def main(argv=None, transport=common.urllib_transport, sleep=None) -> int:
    args = parse_args(argv)
    key = common.read_env("OPENFDA_API_KEY")  # optional; raises the daily limit
    conditions = common.load_conditions(args.conditions, args.offset, args.limit)
    options = {"sleep": sleep} if sleep else {}
    # Sent as HTTP Basic user name so the key never appears in a URL.
    client = common.Client(cache_dir=args.raw / args.month / SOURCE,
                           headers=common.basic_auth(key) if key else {},
                           min_interval=0.3, transport=transport, **options)
    apps, export_date = load_applications(client)
    rows, per_condition, failed, pending, stopped, orphan = [], {}, {}, [], None, 0
    for index, condition in enumerate(conditions):
        try:
            matches = match_condition(condition, fetch_labels(client, label_search(condition)))
        except common.BudgetExhausted as err:
            stopped, pending = str(err), [c["id"] for c in conditions[index:]]
            break
        except common.FetchError as err:
            if err.status in (0, 401, 403):
                raise
            failed[condition["id"]] = str(err)
            continue
        new, skipped = condition_rows(condition, matches, apps, args.month)
        rows += new
        orphan += skipped
        per_condition[condition["id"]] = len(new)

    approved = [a for a in apps.values()
                if a["application_type"] in ("NDA", "BLA") and a["original_approval_date"]]
    mapped = {r["application_number"] for r in rows if r["mapping_status"] == "mapped"}
    complete = not failed and not pending and not args.offset and not args.limit
    coverage = {
        "applications_total": len(apps),
        "nda_bla_with_original_approval": len(approved),
        "nda_bla_mapped_to_a_condition": sum(a["application_number"] in mapped for a in approved),
        "label_matches_without_approval_record": orphan,
        "rows_per_condition": per_condition,
    }
    checked = {r["application_number"]: r["label_sex_in_clinical_sections"] for r in rows
               if r["application_type"] in ("NDA", "BLA") and r["mapping_status"] == "mapped"
               and r["label_sex_in_clinical_sections"]}
    coverage["mapped_nda_bla_with_clinical_label_sections"] = len(checked)
    coverage["mapped_nda_bla_mentioning_sex_in_them"] = sum(
        v == "true" for v in checked.values())
    manifest = {
        "source": SOURCE, "license_note": LICENSE_NOTE,
        "drugsfda_export_date": export_date, "keyed": bool(key), "complete": complete,
        "stopped_reason": stopped, "conditions_failed": failed, "conditions_pending": pending,
        "coverage": coverage, "inputs": [common.file_record(args.conditions)],
        "queries": {c["id"]: label_search(c) for c in conditions},
        "count_notes": [
            "Dates are application-level. openFDA does not date when an indication was added.",
            "Conditions are matched against current label text; withdrawn labels are absent.",
            "Drugs@FDA omits most CBER products (vaccines, blood, cell and gene therapies) "
            "and OTC monograph drugs.",
            "ANDA rows are generics; count active_ingredients or NDA/BLA for distinct drugs.",
        ],
    }
    common.write_outputs(args.out, args.month, SOURCE, COLUMNS, rows, manifest,
                         client.requests)
    if complete:  # an unmapped list is only meaningful after every condition ran
        unmapped = [{"snapshot_id": args.month,
                     **{k: a[k] for k in UNMAPPED_COLUMNS if k != "snapshot_id"}}
                    for a in sorted(approved, key=lambda a: a["application_number"])
                    if a["application_number"] not in mapped]
        common.write_outputs(args.out, args.month, f"{SOURCE}_unmapped", UNMAPPED_COLUMNS,
                             unmapped, {"source": SOURCE, "license_note": LICENSE_NOTE},
                             client.requests)
    window = common.month_window(args.month, args.lookback)
    first, last = window[0][1], window[-1][2]
    common.write_outputs(
        args.out, args.month, f"{SOURCE}_incremental", EVENT_COLUMNS,
        events(rows, apps, first, last),
        {"source": SOURCE, "license_note": LICENSE_NOTE,
         "window_start": first, "window_end": last, "complete": complete}, client.requests)
    print(f"fda: {len(rows)} rows, {len(apps)} applications, {len(failed)} failed, "
          f"{len(pending)} pending, {client.sent} requests sent")
    return 0 if not failed and not pending else 2


if __name__ == "__main__":
    sys.exit(main())
