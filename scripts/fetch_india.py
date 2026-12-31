#!/usr/bin/env python3
"""India: Directory of Extramural R&D Projects 2022-23 (Department of Science and Technology).

Reads the PDF (projects paid for by DST, ICMR, DBT and other central agencies) and
writes <out>/dst_india.csv and <out>/dst_india.manifest.json. The CSV holds counts and
sums per condition and agency only. The DST website allows free reproduction with the
source acknowledged (read 31 December 2026); no record detail is copied anyway.

Investigator names, gender and addresses are skipped while parsing and are never stored.
Anything this script prints about the page layout has every word masked.

Needs pypdf. No key. Exit codes: 0 written, 2 failed (failed manifest, no CSV).
"""
from __future__ import annotations

import argparse
import collections
import json
import logging
import re
import sys
import traceback
from pathlib import Path

import fetch_grants as fg
from atlas_common import (FetchError, add_snapshot_args, file_record, finish_args,
                          load_conditions, month_window, sha256_bytes, utcnow, write_outputs)

SOURCE = "dst_india"
PDF_URL = "https://www.dst.gov.in/static/uploads/2026/12/26f0aad877908cee201df0bac9eb88a0.pdf"
# The file whose masked layout this parser was written against.
PDF_SHA256 = "5a563eb6507b9344fe9a491b7690ae9bfd07ff332532a4dddc4533e8b24cb9cb"
EDITION, AWARD_YEAR = "2022-23", "2022"
PUBLISHED = {"projects": 4255, "cost_crore": 2498.78,
             "by_agency": {"DST": 2421, "ICMR": 1266, "DBT": 259}}
MIN_SHARE = 0.9           # of projects, readable titles, readable costs and total cost
LAKH, LAKH_PER_CRORE = 100_000, 100
MAX_MONTHS = 120
MAX_GAP = 120             # serial numbers that may be missing in a row (about ten pages)

META = {"license": "DST website copyright policy: free reproduction, source acknowledged",
        "note": "https://dst.gov.in/policies/copyright-policy, read 2026-12-31. Only "
                "condition-level counts and sums are written."}

# Codes accepted as a funder name. Any other code is reported as "other agency".
AGENCIES = {c.lower(): c for c in (
    "DST DBT ICMR CSIR SERB MoES MeitY DeitY DRDO AYUSH ICAR UGC AICTE DAE BRNS ISRO DOS "
    "MoEF MoEFCC MNRE DHR MoWR MoJS MoFPI CPRI PCRA ICSSR MoC MoM MoP MoS MoT MoRTH MoHFW "
    "MoPNG MSME NMHS IMD DSIR INCOIS MoRD MHRD MoE").split()}

STATES = sorted((
    "Andaman and Nicobar Islands;Andaman & Nicobar Islands;Andhra Pradesh;Arunachal Pradesh;"
    "Assam;Bihar;Chandigarh;Chhattisgarh;Chattisgarh;Dadra and Nagar Haveli and Daman and Diu;"
    "Dadra and Nagar Haveli;Dadra & Nagar Haveli;Daman and Diu;Daman & Diu;New Delhi;Delhi;"
    "Goa;Gujarat;Haryana;Himachal Pradesh;Jammu and Kashmir;Jammu & Kashmir;Jharkhand;"
    "Karnataka;Kerala;Ladakh;Lakshadweep;Madhya Pradesh;Maharashtra;Manipur;Meghalaya;Mizoram;"
    "Nagaland;Odisha;Orissa;Puducherry;Pondicherry;Punjab;Rajasthan;Sikkim;Tamil Nadu;"
    "Tamilnadu;Telangana;Tripura;Uttar Pradesh;Uttarakhand;Uttaranchal;West Bengal").split(";"),
    key=len, reverse=True)

# "36241 DST-SERB-POWER 59.02<name>": months and serial number run together.
START = re.compile(r"^\s*(?:(\d{1,3})\s+)?(\d{1,7})\s*([A-Za-z][A-Za-z&]+)(?=[\s\-/(.:]|\d|$)")
# The same, when the last title line was not broken off in front of it.
INSIDE = re.compile(r"(?<!\d)(\d{2,7}) +(" + "|".join(AGENCIES.values()) + r")(?=[\s\-/(])")
GENDER = re.compile(r"\(\s*(?:M|F|Male|Female)\s*\)")
COST = re.compile(r"\s(\d[\d,]*\.\d+)\s*(?=[^\W\d_])")
PIN = re.compile(r"[-\u2013]\s*\d{3}\s?\d{3}(?!\d)")
COLUMN_HEAD = re.compile(r"\(\s*M(?:ale)?\s*/\s*F(?:emale)?\s*\)")
HEADING = re.compile(r"^\s*([A-Z]{2,}(?:[ /&.]+[A-Z]{2,})*)\s*:\s")


class LayoutError(RuntimeError):
    """The pages do not look as expected. Messages hold counts and masked text only."""


# --- masking ------------------------------------------------------------------

def mask(line: str) -> str:
    """Layout without content: W = Capitalised, WW = ALL CAPS, w = lower case, ? = other.
    Digits become 9 except on project lines, where the parser depends on them."""
    start = START.match(line)
    keep = start if start and start[3].lower() in AGENCIES else None

    def word(match):
        text = match.group(0)
        if keep and match.start() == keep.start(3):
            return text
        return ("WW" if text.isupper() and len(text) > 1 else "W" if text[0].isupper() else "w")
    out = re.sub(r"[^\W\d_]+", word, line)
    if not keep:
        out = re.sub(r"\d", "9", out)
    return re.sub(r"[^\x20-\x7e]", "?", out)[:160]


# --- parsing ------------------------------------------------------------------

def split_serial(months: str | None, digits: str, previous: int, max_gap: int):
    """(serial, months) for run-together digits: the reading whose serial number comes
    soonest after the previous one. None if no reading fits, or if the line skips numbers
    and could just as well repeat an earlier project."""
    if months:
        readings = [(months, digits)]
    else:
        readings = [(digits[:cut], digits[cut:]) for cut in range(0, min(4, len(digits)))]
    fits, repeat = [], False
    for first, serial in readings:
        if serial.startswith("0") or (first and not 1 <= int(first) <= MAX_MONTHS):
            continue
        gap = int(serial) - previous
        if 1 <= gap <= max_gap and int(serial) <= PUBLISHED["projects"]:
            fits.append((gap, int(serial), int(first) if first else None))
        repeat = repeat or gap < 1
    if not fits or (repeat and min(fits)[0] > 1):
        return None
    return min(fits)[1:]


def find_cost(text: str) -> tuple[float, int] | None:
    """(lakh, position): the last decimal number before the investigator's name."""
    head = GENDER.split(text, maxsplit=1)[0]
    found = list(COST.finditer(head))
    return (float(found[-1][1].replace(",", "")), found[-1].start()) if found else None


def after_pin(tail: str, following: str) -> tuple[str, bool]:
    """Text after "<PIN>  <State>", and whether the next line belongs to the state."""
    tail = " ".join(tail.split())
    joined = " ".join(f"{tail} {following}".split())
    for state in STATES:
        if re.match(re.escape(state) + r"\b", tail, re.I):
            return tail[len(state):].strip(" ,.;"), False
        if joined.lower() == state.lower():
            return "", True
    return "", False      # an unknown spelling: treat the whole tail as the state


def join_title(lines: list[str]) -> str:
    text = ""
    for line in lines:
        line = " ".join(line.split())
        text += line if not text or text.endswith("-") else f" {line}"
    return text.strip()


def heading_label(pages: list[str]) -> str:
    """The words before the colon in the subject line under the column heads."""
    labels = collections.Counter()
    for page in pages:
        lines = page.splitlines()
        for i, line in enumerate(lines[:40]):
            if COLUMN_HEAD.search(line):
                labels.update(m[1] for m in map(HEADING.match, lines[i + 1:i + 4]) if m)
                break
    return labels.most_common(1)[0][0] if labels else ""


def parse_pages(pages: list[str]) -> tuple[list[dict], dict]:
    """Projects and parse statistics from pypdf's plain text, one string per page.

    A project prints as: title lines; months+serial, agency-scheme, cost and name on one
    line; institute lines; "City - PIN  State". So a title is what stands between the
    previous PIN line (or the column heads) and its project line. Where that start is
    missing the title is left blank, because it could hold an address or a name.
    """
    label = heading_label(pages)
    records: list[dict] = []
    rejected: list[tuple[int, str]] = []
    record_pages: list[int] = []
    previous, closed = 0, True
    for number, page in enumerate(pages):
        lines = page.splitlines()
        head = next((i for i, l in enumerate(lines[:40]) if COLUMN_HEAD.search(l)), None)
        i = 0
        if head is not None:
            i = head + 1
            if i < len(lines) and re.fullmatch(r"\s*[^\W\d_]+/\s*[^\W\d_]+\s*", lines[i]):
                i += 1
        # An address may run over from the last page, so that page must have ended cleanly.
        clean, region, before = head is not None and closed, [], len(records)
        while i < len(lines):
            line = lines[i]
            i += 1
            if not line.strip():
                continue
            if label and re.match(rf"\s*{re.escape(label)}\s*:", line):
                if len(records) > before:     # not the one under the column heads
                    clean, region = True, []
                continue
            start, lead = START.match(line), ""
            known = bool(start) and start[3].lower() in AGENCIES
            if not known:
                inside = INSIDE.search(line)
                if inside and find_cost(line[inside.start():]):
                    lead, line = line[:inside.start()], line[inside.start():]
                    start, known = START.match(line), True
            cost = find_cost(line) if start else None
            if start and (known or cost):
                split = split_serial(start[1], start[2], previous, MAX_GAP if known else 1)
                if split:
                    # A long scheme name can push the cost to a later line.
                    ahead = i
                    while (cost is None and not GENDER.search(line) and ahead < min(i + 3, len(lines))
                           and not PIN.search(lines[ahead]) and not START.match(lines[ahead])):
                        line = f"{line.rstrip()} {lines[ahead].strip()}"
                        ahead += 1
                        cost = find_cost(line)
                        if cost:
                            i = ahead
                    previous = split[0]
                    records.append({
                        "serial": split[0], "months": split[1],
                        "agency": AGENCIES.get(start[3].lower(), ""),
                        "scheme": " ".join(line[start.start(3):cost[1]].split()) if cost else "",
                        "cost_lakh": cost[0] if cost else None,
                        "title": join_title(region + ([lead] if lead else [])) if clean else "",
                    })
                    clean, region = False, []
                    continue
                if known:
                    rejected.append((number, mask(line)))
                    clean, region = False, []
                    continue
            pin = PIN.search(line)
            if pin:
                rest, used = after_pin(line[pin.end():], lines[i] if i < len(lines) else "")
                i += used
                clean, region = True, [rest] if rest else []
                continue
            region.append(lines[i - 1])
        if len(records) > before:
            closed = clean
            record_pages.append(number)

    costs = [r["cost_lakh"] for r in records if r["cost_lakh"] is not None]
    stats = {
        "pages": len(pages), "pages_with_projects": len(record_pages),
        "projects": len(records),
        "last_serial": previous, "missing_serials": previous - len(records),
        "titles_read": sum(bool(r["title"]) for r in records),
        "costs_read": len(costs),
        "durations_read": sum(r["months"] is not None for r in records),
        "total_cost_crore": round(sum(costs) / LAKH_PER_CRORE, 2),
        "largest_cost_lakh": max(costs, default=0),
        "by_agency": dict(collections.Counter(
            r["agency"] or "other" for r in records).most_common()),
        "project_lines_rejected": len(rejected),
    }
    return records, {"stats": stats, "rejected": rejected, "record_pages": record_pages}


def check(stats: dict) -> None:
    """Raise LayoutError unless the parse is close to the published totals."""
    found, want = stats["projects"], PUBLISHED["projects"]
    problems = []
    if found < MIN_SHARE * want:
        problems.append(f"{found} of {want} published projects found")
    for name in ("titles_read", "costs_read"):
        if stats[name] < MIN_SHARE * found:
            problems.append(f"{name} {stats[name]} of {found} projects")
    ratio = stats["total_cost_crore"] / PUBLISHED["cost_crore"]
    if not MIN_SHARE <= ratio <= 2 - MIN_SHARE:
        problems.append(f"total cost Rs {stats['total_cost_crore']} crore is "
                        f"{ratio:.0%} of the published Rs {PUBLISHED['cost_crore']} crore")
    if problems:
        raise LayoutError("; ".join(problems))


def show_layout(pages: list[str], details: dict, chosen: list[int] | None = None) -> None:
    """Print counts and masked pages, so the parser can be fixed from a public log."""
    print("layout:", json.dumps(details["stats"]))
    for number, shape in details["rejected"][:20]:
        print(f"  rejected, page {number}: {shape!r}")
    used = details["record_pages"]
    if chosen is None:
        chosen = ([used[0], used[len(used) // 2], used[-1]] if used
                  else [len(pages) // 4, len(pages) // 2])
        chosen += [n + 1 for n in used if n + 1 not in set(used)][:2]   # where parsing stopped
    for number in sorted({n for n in chosen if 0 <= n < len(pages)}):
        print(f"----- page {number}, masked")
        for line in pages[number].splitlines()[:80]:
            if line.strip():
                print(repr(mask(line)))


# --- output -------------------------------------------------------------------

def build_rows(records: list[dict], matchers, fx) -> list[dict]:
    rows = []
    for project in records:
        matched = dict(matchers.match(project["title"])) if project["title"] else {}
        if not matched:
            continue
        lakh = project["cost_lakh"]
        row = fg.record(
            f"{EDITION}-{project['serial']}", fx=fx, basis=fg.TOTAL, currency="INR",
            amount=None if lakh is None else lakh * LAKH,
            funder_name="India: " + (project["agency"] or "other agency"),
            funder_type="government", funder_country="IN", recipient_country="IN",
            award_date=AWARD_YEAR, license=META["license"], source_url=PDF_URL)
        rows.extend(fg.tagged(row, cid, term) for cid, term in matched.items())
    return rows


def read_pdf(path: Path) -> list[str]:
    from pypdf import PdfReader
    logging.getLogger("pypdf").setLevel(logging.CRITICAL)
    with path.open("rb") as handle:
        if b"%PDF" not in handle.read(1024):
            raise LayoutError("the downloaded file is not a PDF")
    return [page.extract_text() or "" for page in PdfReader(path).pages]


def notes(stats: dict, matched_blank: int, sha256: str) -> list[str]:
    out = [
        f"India: directory year {EDITION} (April 2022 to March 2023), stored as year "
        f"{AWARD_YEAR}; the directory prints no award dates",
        "India: matching uses the project title only, so counts are a lower bound",
        "India: amounts are the approved cost over the whole project, converted at one "
        "recent exchange rate",
        "India: outside projects only; budgets of in-house institutes are not included",
    ]
    if sha256 != PDF_SHA256:
        out.append("India: the PDF differs from the file this parser was written against")
    for key, text in (("titles_read", "title"), ("costs_read", "cost"),
                      ("durations_read", "duration")):
        missing = stats["projects"] - stats[key]
        if missing:
            out.append(f"India: {missing} projects have no readable {text}")
    if stats["projects"] != PUBLISHED["projects"]:
        out.append(f"India: {stats['projects']} of {PUBLISHED['projects']} published "
                   "projects were read")
    for agency, want in PUBLISHED["by_agency"].items():
        got = stats["by_agency"].get(agency, 0)
        if abs(got - want) > (1 - MIN_SHARE) * want:
            out.append(f"India: {got} {agency} projects read, {want} published")
    if matched_blank:
        out.append(f"India: {matched_blank} matched records have no amount")
    return out


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    add_snapshot_args(parser)
    parser.add_argument("--pdf-file", type=Path, help="local copy of the directory PDF")
    parser.add_argument("--fx-file", type=Path, help="local eurofxref-hist zip or csv")
    parser.add_argument("--probe", action="store_true",
                        help="print counts and the masked layout, write nothing")
    parser.add_argument("--probe-pages", type=lambda v: [int(n) for n in v.split(",")],
                        help="page indexes to show with --probe, e.g. 45,222")
    args = finish_args(parser.parse_args(argv))
    args.mode = "full"     # read by fetch_grants.finalise
    return args


def run(args, transport=None) -> None:
    extra = {"transport": transport} if transport else {}
    client = fg.GrantClient(args.raw / args.month / "grants" / SOURCE, **extra)
    # The PDF holds names, so it goes to a temporary file and never into the cache.
    path = args.pdf_file or client.download(PDF_URL)
    try:
        pdf = {**file_record(path), "file": "local file" if args.pdf_file else PDF_URL}
        pages = read_pdf(path)
    finally:
        if not args.pdf_file:
            path.unlink(missing_ok=True)
    records, details = parse_pages(pages)
    stats = details["stats"]
    if args.probe:
        show_layout(pages, details, args.probe_pages)
        return
    try:
        check(stats)
    except LayoutError:
        show_layout(pages, details)
        raise

    fx_bytes = (args.fx_file.read_bytes() if args.fx_file
                else client.get(fg.DEFAULT_CONFIG["ecb_url"])[0])
    fx = fg.Fx(fx_bytes, month_window(args.month)[0][2])
    if fx.rate("INR") is None:
        raise fg.SchemaError("ECB row has no INR rate")
    matchers = fg.Matchers(load_conditions(args.conditions))
    rows = fg.finalise(build_rows(records, matchers, fx), SOURCE, args)
    if not rows:
        raise LayoutError(f"no project title matches any condition; {stats['titles_read']} "
                          "titles were read")
    gaps = notes(stats, sum(r["amount_reported"] == "" for r in rows), pdf["sha256"])
    out = fg.aggregate(rows, PDF_URL)
    write_outputs(args.out, args.month, SOURCE, fg.COLUMNS, out, {
        "status": "ok", "source": SOURCE, "mode": "full",
        "license": META["license"], "license_note": META["note"],
        "redistribution": "aggregates_only",
        "matched_condition_records": len(rows),
        "conditions": len(matchers.items),
        "conditions_sha256": sha256_bytes(Path(args.conditions).read_bytes()),
        "match_scope": "title",
        "edition": EDITION, "pdf": pdf,
        "parsed": stats, "published": PUBLISHED,
        "parsed_share_of_published": {
            "projects": round(stats["projects"] / PUBLISHED["projects"], 4),
            "cost": round(stats["total_cost_crore"] / PUBLISHED["cost_crore"], 4)},
        "fx": {"source_url": fg.DEFAULT_CONFIG["ecb_url"], "snapshot_date": fx.date},
        "gaps": gaps,
    }, client.requests)
    print(f"{SOURCE}: {len(out)} rows (aggregates_only), {len(rows)} condition matches, "
          f"{stats['projects']} projects, Rs {stats['total_cost_crore']} crore")
    for gap in gaps:
        print(f"  gap: {gap}")


def safe_message(err: Exception) -> str:
    """Only messages written by this project; a library error could quote page text."""
    if isinstance(err, (LayoutError, FetchError)):
        return f"{type(err).__name__}: {err}"
    last = traceback.extract_tb(err.__traceback__)[-1]
    return f"{type(err).__name__} at {Path(last.filename).name}:{last.lineno}"


def main(argv=None, transport=None) -> int:
    args = parse_args(argv)
    try:
        run(args, transport)
    except Exception as err:  # write a failed manifest, never a partial CSV
        message = safe_message(err)
        print(f"{SOURCE}: FAILED {message}", file=sys.stderr)
        if not args.probe:
            args.out.mkdir(parents=True, exist_ok=True)
            (args.out / f"{SOURCE}.csv").unlink(missing_ok=True)
            (args.out / f"{SOURCE}.manifest.json").write_text(json.dumps({
                "snapshot_id": args.month, "generated_at": utcnow(), "status": "failed",
                "source": SOURCE, "error": message}, indent=2) + "\n", encoding="utf-8")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
