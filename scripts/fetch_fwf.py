#!/usr/bin/env python3
"""Austria: projects of the Austrian Science Fund (FWF), from the FWF Open API.

Writes <out>/fwf.csv and <out>/fwf.manifest.json. The CSV holds counts and sums per
condition and approval year only. FWF publishes the data under CC0 and publishes the
read key itself at /fwfkey; the key is fetched at run time and never stored or printed.
Project records name investigators, so responses are not cached.

Field names and paging were checked against the live service on 2026-12-31: the reply
uses dotted names such as "_str.projecttitle.en" as single keys. The reader fails, writing
no CSV, if most records lack them. The last six calendar years of approvals are kept.

No key to set up. Exit codes: 0 written, 2 failed (failed manifest, no CSV).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import traceback
from pathlib import Path

import fetch_grants as fg
from fetch_national import sample
from atlas_common import (Client, FetchError, add_snapshot_args, finish_args, load_conditions,
                          month_window, sha256_bytes, urllib_transport, utcnow, write_outputs)

SOURCE = "fwf"
BASE = "https://openapi.fwf.ac.at"
DOCS_URL = "https://www.fwf.ac.at/en/discover/open-api"
PAGE = 500
MIN_SHARE = 0.9          # of projects with a title, an approval date and an amount
META = {"license": "CC0 1.0 (FWF Open API)",
        "note": f"{DOCS_URL}, read 2026-12-31. Only condition-level counts and sums are written."}


def read_key(transport) -> str:
    """The published read key. Not logged, cached or put in the manifest."""
    status, _, body = transport(f"{BASE}/fwfkey", {"User-Agent": "biomedical-activity-atlas/0.1"})
    key = body.decode("utf-8", "replace").strip().strip('"')
    if status != 200 or not key or len(key) > 200 or not key.isprintable() or " " in key:
        raise FetchError(f"no usable read key from {BASE}/fwfkey (HTTP {status})", status)
    return key


def field(document: dict, path: str):
    """Value at a dotted path, whether the reply nests it or uses the path as one key."""
    if path in document:
        return document[path]
    node = document
    for part in path.split("."):
        if not isinstance(node, dict):
            return None
        node = node.get(part)
    return node


def english(document: dict, path: str) -> str:
    """The English text, or the German one where there is no English."""
    value = field(document, f"{path}.en") or field(document, f"{path}.de") or ""
    if isinstance(value, list):
        value = " ".join(str(v) for v in value)
    return str(value).strip()


def approval_date(value) -> str:
    if isinstance(value, (int, float)) and value > 10_000:       # an epoch time
        seconds = value / 1000 if value > 1e11 else value
        return dt.datetime.fromtimestamp(seconds, dt.timezone.utc).strftime("%Y-%m-%d")
    return fg.iso_date(value)


def documents(client: Client):
    offset, total = 0, None
    while total is None or offset < total:
        reply, _ = client.get_json(f"{BASE}/indexes/projects/documents?limit={PAGE}&offset={offset}")
        results, total = reply.get("results"), reply.get("total")
        if not isinstance(results, list) or not isinstance(total, int):
            raise fg.SchemaError(f"FWF reply lacks results/total: {sorted(reply)}")
        if not results and offset < total:
            raise fg.SchemaError(f"FWF stopped at {offset} of {total} projects")
        yield from results
        offset += len(results)


def parse(document: dict) -> dict:
    title = english(document, "_str.projecttitle")
    return {
        "id": str(field(document, "_str.grantdoi") or field(document, "grantdoi")
                  or field(document, "id") or ""),
        "title": title,
        "text": f"{title}\n{english(document, '_str.prproposalsummary')}",
        "amount": fg.money(field(document, "_long.approvedamount")),
        "date": approval_date(field(document, "_date.approvaldate")),
    }


def check(projects: list[dict]) -> None:
    if not projects:
        raise fg.SchemaError("FWF returned no projects")
    for key in ("id", "title", "amount", "date"):
        have = sum(p[key] not in ("", None) for p in projects)
        if have < MIN_SHARE * len(projects):
            raise fg.SchemaError(f"FWF: only {have} of {len(projects)} projects have a {key}")


def build_rows(projects: list[dict], matchers, fx) -> list[dict]:
    rows, seen = [], set()
    for project in projects:
        matched = dict(matchers.match(project["text"]))
        if not matched:
            continue
        row = fg.record(
            project["id"], fx=fx, basis=fg.TOTAL, currency="EUR", amount=project["amount"],
            funder_name="Austria: FWF", funder_type="government", funder_country="AT",
            award_date=project["date"], license=META["license"],
            source_url=DOCS_URL)
        for cid, term in matched.items():
            sample(seen, SOURCE, cid, term, project["id"])  # id only: no record text in logs
        rows.extend(fg.tagged(row, cid, term) for cid, term in matched.items())
    return rows


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    add_snapshot_args(parser)
    parser.add_argument("--fx-file", type=Path, help="local eurofxref-hist zip or csv")
    args = finish_args(parser.parse_args(argv))
    args.mode = "full"     # read by fetch_grants.finalise
    return args


def run(args, transport=urllib_transport) -> None:
    key = read_key(transport)
    client = Client(headers={"Authorization": f"Bearer {key}"}, transport=transport,
                    min_interval=1.0)
    projects = [parse(d) for d in documents(client)]
    check(projects)
    read = len(projects)
    first_year = int(args.month[:4]) - 5
    projects = [p for p in projects if p["date"][:4] >= str(first_year)]
    if args.fx_file:
        fx_bytes = args.fx_file.read_bytes()
    else:
        fx_bytes = fg.GrantClient(args.raw / args.month / "grants" / SOURCE,
                                  transport=transport).get(fg.DEFAULT_CONFIG["ecb_url"])[0]
    fx = fg.Fx(fx_bytes, month_window(args.month)[0][2])
    matchers = fg.Matchers(load_conditions(args.conditions))
    rows = fg.finalise(build_rows(projects, matchers, fx), SOURCE, args)
    if not rows:
        raise fg.SchemaError(f"no FWF project matches any condition; {len(projects)} were read")
    out = fg.aggregate(rows, DOCS_URL)
    gaps = ["Austria: amounts are the approved sum over the whole project, converted at one "
            "recent exchange rate",
            "Austria: FWF only; universities' own funds and other agencies are not included"]
    write_outputs(args.out, args.month, SOURCE, fg.COLUMNS, out, {
        "status": "ok", "source": SOURCE, "mode": "full",
        "license": META["license"], "license_note": META["note"],
        "redistribution": "aggregates_only",
        "projects_read": read, "first_year": first_year, "matched_condition_records": len(rows),
        "conditions": len(matchers.items),
        "conditions_sha256": sha256_bytes(Path(args.conditions).read_bytes()),
        "match_scope": "title and proposal summary",
        "fx": {"source_url": fg.DEFAULT_CONFIG["ecb_url"], "snapshot_date": fx.date},
        "gaps": gaps,
    }, client.requests)
    print(f"{SOURCE}: {len(out)} rows (aggregates_only), {len(rows)} condition matches, "
          f"{read} projects read")


def main(argv=None, transport=urllib_transport) -> int:
    args = parse_args(argv)
    try:
        run(args, transport)
    except Exception as err:  # write a failed manifest, never a partial CSV
        if isinstance(err, FetchError):
            message = f"{type(err).__name__}: {err}"
        else:  # a library error could quote a record, which names people
            last = traceback.extract_tb(err.__traceback__)[-1]
            message = f"{type(err).__name__} at {Path(last.filename).name}:{last.lineno}"
        print(f"{SOURCE}: FAILED {message}", file=sys.stderr)
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / f"{SOURCE}.csv").unlink(missing_ok=True)
        (args.out / f"{SOURCE}.manifest.json").write_text(json.dumps({
            "snapshot_id": args.month, "generated_at": utcnow(), "status": "failed",
            "source": SOURCE, "error": message}, indent=2) + "\n", encoding="utf-8")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
