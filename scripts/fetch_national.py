#!/usr/bin/env python3
"""National research funders with an open project file: Canada, Norway and Switzerland.

--source cihr   Canadian Institutes of Health Research (Open Government Licence - Canada)
--source rcn    Research Council of Norway (Norwegian Licence for Open Government Data 2.0)
--source snsf   Swiss National Science Foundation (open use), from a file given with --file:
                data.snf.ch asks automated clients to stay out (robots.txt, "Disallow: /"),
                so this script never requests that site.

Writes <out>/<source>.csv and <source>.manifest.json. Investigator name columns are never
read. Column names were read from the live files on 2026-12-31; a file without them fails
the source and writes no CSV. The last six calendar years are kept (snapshot year and the
five before), by fiscal year of payment (cihr) or project start (rcn, snsf).

No key. Exit codes: 0 written, 2 failed (failed manifest, no CSV).
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
import traceback
from pathlib import Path

import fetch_grants as fg
from atlas_common import (FetchError, add_snapshot_args, finish_args, load_conditions,
                          month_window, sha256_bytes, urllib_transport, utcnow, write_outputs)

YEARS = 6
CIHR_DATASET = "49edb1d7-5cb4-4fa7-897c-515d1aad5da3"
CIHR_API = f"https://open.canada.ca/data/api/action/package_show?id={CIHR_DATASET}"
CIHR_PAGE = f"https://open.canada.ca/data/en/dataset/{CIHR_DATASET}"
CIHR_DELAY = 20          # seconds, the Crawl-delay in open.canada.ca/robots.txt
RCN_URL = ("https://raw.githubusercontent.com/Forskningsradet/open-data/main/"
           "datasets/soknader2/dataset.csv")
RCN_PAGE = ("https://data.norge.no/en/datasets/d23bbbfa-fdad-4dab-b31b-4daadbfa3299")
SNSF_PAGE = "https://data.snf.ch/datasets"

META = {
    "cihr": {"license": "Open Government Licence - Canada", "page": CIHR_PAGE,
             "scope": "title and abstract",
             "note": "Contains information licensed under the Open Government Licence - Canada."},
    "rcn": {"license": "Norwegian Licence for Open Government Data (NLOD) 2.0",
            "page": RCN_PAGE, "scope": "title",
            "note": "Contains data under NLOD distributed by the Research Council of Norway."},
    "snsf": {"license": "SNSF open data (listed as open use on opendata.swiss)",
             "page": SNSF_PAGE, "scope": "title and abstract",
             "note": "Source: Swiss National Science Foundation, SNSF Data Portal."},
}


def require(header: list, names: tuple, label: str) -> dict:
    index = {str(h).strip(): i for i, h in enumerate(header or [])}
    missing = [n for n in names if n not in index]
    if missing:
        raise fg.SchemaError(f"{label}: missing columns {missing}")
    return {n: index[n] for n in names}


def text_of(value) -> str:
    return "" if value is None else str(value).strip()


def sample(seen: set, source: str, condition_id: str, term: str, title: str) -> None:
    """Up to ten matched project titles, one per condition, as run notes for a hand check.
    Titles are public; investigator names are never read."""
    if len(seen) < 10 and condition_id not in seen:
        seen.add(condition_id)
        clean = " ".join(title.split())[:160].replace("%", "%25")
        print(f"::notice title={source} sample::{condition_id} | {term} | {clean}")


# --- Canada ------------------------------------------------------------------------

CIHR_COLUMNS = ("FundingReferenceNumber_NumeroReferenceFinancement",
                "FiscalYear_AnneeFinanciere", "AmountPaidFY_MontantPayeAF",
                "ApplicationTitle_TitreDemande", "ApplicationAbstract_ResumeDemande")


def cihr_files(listing: dict, first_year: int) -> list[str]:
    """Full-year files only: not the quarterly ones, the archive or the dictionary."""
    found = {}
    for res in listing.get("result", {}).get("resources", []):
        match = re.fullmatch(r"CIHR Investments (\d{4})-(\d{2})", text_of(res.get("name")))
        if match and int(match[1]) >= first_year:
            found[int(match[1])] = res["url"]
    if not found:
        raise fg.SchemaError("CIHR: no yearly investment file is listed")
    return [found[year] for year in sorted(found)]


def cihr_rows(path: Path, matchers, fx) -> list[dict]:
    import openpyxl
    handle = path.open("rb")     # the download has no .xlsx suffix
    book = openpyxl.load_workbook(handle, read_only=True, data_only=True)
    sheet = book.worksheets[0]
    sheet.reset_dimensions()
    raw = sheet.iter_rows(values_only=True)
    at = require(next(raw, []), CIHR_COLUMNS, "CIHR")
    number, year, paid, title, abstract = (at[n] for n in CIHR_COLUMNS)
    out, seen = [], set()
    for cells in raw:
        cells = list(cells) + [None] * (max(at.values()) + 1 - len(cells))
        ref, fiscal = text_of(cells[number]), text_of(cells[year])[:4]
        if not ref or not fiscal.isdigit():
            continue
        matched = dict(matchers.match(f"{text_of(cells[title])}\n{text_of(cells[abstract])}"))
        if not matched:
            continue
        row = fg.record(
            f"{ref}-{fiscal}", fx=fx, basis=fg.ANNUAL, currency="CAD", amount=cells[paid],
            grant_id=ref, funder_name="Canada: CIHR", funder_type="government",
            funder_country="CA", fiscal_year=fiscal, award_date=fiscal,
            license=META["cihr"]["license"], source_url=CIHR_PAGE)
        for cid, term in matched.items():
            sample(seen, "cihr", cid, term, text_of(cells[title]))
        out.extend(fg.tagged(row, cid, term) for cid, term in matched.items())
    book.close()
    handle.close()
    return out


def collect_cihr(client, matchers, fx, first_year, gaps, sleep):
    listing = client.get(CIHR_API)[0]
    rows = []
    for url in cihr_files(json.loads(listing.decode("utf-8-sig")), first_year):
        sleep(CIHR_DELAY)
        path = client.download(url)
        try:
            rows.extend(cihr_rows(path, matchers, fx))
        finally:
            path.unlink(missing_ok=True)
    gaps.append("Canada: amounts are what was paid in each fiscal year (April to March), "
                "not the whole award; CIHR only, not the other federal or provincial funders")
    return rows


# --- Norway and Switzerland ---------------------------------------------------------

def csv_rows(path: Path, delimiter: str, names: tuple, label: str):
    """Dicts of the named columns only, streamed."""
    csv.field_size_limit(10_000_000)
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, delimiter=delimiter)
        at = require(next(reader, []), names, label)
        for cells in reader:
            if len(cells) > max(at.values()):
                yield {n: cells[i].strip() for n, i in at.items()}


RCN_COLUMNS = ("prosjektnummer", "prosjekttittel", "prosjektstart", "tildelt_belop")
SNSF_COLUMNS = ("GrantNumber", "Title", "TitleEnglish", "Abstract", "AmountGrantedAllSets",
                "EffectiveGrantStartDate", "InstituteCountry")


def rcn_rows(path: Path, matchers, fx, first_year: int) -> list[dict]:
    out, seen = [], set()
    for line in csv_rows(path, ",", RCN_COLUMNS, "Research Council of Norway"):
        start, amount = fg.iso_date(line["prosjektstart"]), fg.money(line["tildelt_belop"])
        # The file also lists applications that were turned down; they have no award.
        if not amount or amount <= 0 or not start or int(start[:4]) < first_year:
            continue
        matched = dict(matchers.match(line["prosjekttittel"]))
        if not matched:
            continue
        row = fg.record(
            line["prosjektnummer"], fx=fx, basis=fg.TOTAL, currency="NOK", amount=amount,
            grant_id=line["prosjektnummer"], funder_name="Norway: Research Council",
            funder_type="government", funder_country="NO", award_date=start,
            license=META["rcn"]["license"], source_url=RCN_PAGE)
        for cid, term in matched.items():
            sample(seen, "rcn", cid, term, line["prosjekttittel"])
        out.extend(fg.tagged(row, cid, term) for cid, term in matched.items())
    return out


def snsf_rows(path: Path, matchers, fx, first_year: int) -> list[dict]:
    out = []
    for line in csv_rows(path, ";", SNSF_COLUMNS, "SNSF"):
        start = fg.iso_date(line["EffectiveGrantStartDate"])
        if not start or int(start[:4]) < first_year:
            continue
        matched = dict(matchers.match(
            f"{line['Title']}\n{line['TitleEnglish']}\n{line['Abstract']}"))
        if not matched:
            continue
        row = fg.record(
            line["GrantNumber"], fx=fx, basis=fg.TOTAL, currency="CHF",
            amount=line["AmountGrantedAllSets"], grant_id=line["GrantNumber"],
            funder_name="Switzerland: SNSF", funder_type="government", funder_country="CH",
            recipient_country=line["InstituteCountry"], award_date=start,
            license=META["snsf"]["license"], source_url=SNSF_PAGE)
        out.extend(fg.tagged(row, cid, term) for cid, term in matched.items())
    return out


# --- run ----------------------------------------------------------------------------

def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    add_snapshot_args(parser)
    parser.add_argument("--source", required=True, choices=sorted(META))
    parser.add_argument("--file", type=Path, help="snsf only: the grants_with_abstracts.csv")
    parser.add_argument("--fx-file", type=Path, help="local eurofxref-hist zip or csv")
    args = finish_args(parser.parse_args(argv))
    args.mode = "full"     # read by fetch_grants.finalise
    if (args.source == "snsf") != bool(args.file):
        parser.error("--file is required for snsf and not used otherwise")
    return args


def run(args, transport, sleep) -> None:
    source, meta = args.source, META[args.source]
    extra = {"transport": transport} if transport is not urllib_transport else {}
    client = fg.GrantClient(args.raw / args.month / "grants" / source, **extra)
    fx_bytes = (args.fx_file.read_bytes() if args.fx_file
                else client.get(fg.DEFAULT_CONFIG["ecb_url"])[0])
    fx = fg.Fx(fx_bytes, month_window(args.month)[0][2])
    matchers = fg.Matchers(load_conditions(args.conditions))
    first_year, gaps = int(args.month[:4]) - (YEARS - 1), []
    if source == "cihr":
        # The listing changes as years are added, so it is not cached between runs.
        client.cache_dir = None
        rows = collect_cihr(client, matchers, fx, first_year, gaps, sleep)
    elif source == "rcn":
        path = client.download(RCN_URL)
        try:
            rows = rcn_rows(path, matchers, fx, first_year)
        finally:
            path.unlink(missing_ok=True)
        gaps.append("Norway: matching uses the project title only, often in Norwegian, so "
                    "counts are a lower bound; the publisher marks this file as no longer "
                    "maintained")
    else:
        rows = snsf_rows(args.file, matchers, fx, first_year)
        gaps.append("Switzerland: read from a file saved by hand")
    rows = fg.finalise(rows, source, args)
    if not rows:
        raise fg.SchemaError(f"{source}: no project matches any condition")
    write_outputs(args.out, args.month, source, fg.COLUMNS, rows, {
        "status": "ok", "source": source, "mode": "full",
        "license": meta["license"], "license_note": f"{meta['note']} {meta['page']}",
        "redistribution": "rows", "matched_condition_records": len(rows),
        "conditions": len(matchers.items),
        "conditions_sha256": sha256_bytes(Path(args.conditions).read_bytes()),
        "match_scope": meta["scope"], "first_year": first_year,
        "fx": {"source_url": fg.DEFAULT_CONFIG["ecb_url"], "snapshot_date": fx.date},
        "gaps": gaps,
    }, client.requests)
    print(f"{source}: {len(rows)} rows, latest year "
          f"{max(str(r['award_date'])[:4] for r in rows)}")


def main(argv=None, transport=urllib_transport, sleep=time.sleep) -> int:
    args = parse_args(argv)
    try:
        run(args, transport, sleep)
    except Exception as err:  # write a failed manifest, never a partial CSV
        if isinstance(err, FetchError):
            message = f"{type(err).__name__}: {err}"
        else:  # a library error could quote a record, which names people
            last = traceback.extract_tb(err.__traceback__)[-1]
            message = f"{type(err).__name__} at {Path(last.filename).name}:{last.lineno}"
        print(f"{args.source}: FAILED {message}", file=sys.stderr)
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / f"{args.source}.csv").unlink(missing_ok=True)
        (args.out / f"{args.source}.manifest.json").write_text(json.dumps({
            "snapshot_id": args.month, "generated_at": utcnow(), "status": "failed",
            "source": args.source, "error": message}, indent=2) + "\n", encoding="utf-8")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
