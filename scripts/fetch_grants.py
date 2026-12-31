#!/usr/bin/env python3
"""Grant collectors: NIH RePORTER, UKRI Gateway to Research, EU CORDIS,
Wellcome, Gates Foundation and other 360Giving publishers.

Writes data/snapshots/<month>/<source>.csv and <source>.manifest.json.
Needs atlas_common.py (shared with the other collectors) in the same folder;
openpyxl is needed only for XLSX files.

Exit codes: 0 all sources written, 2 at least one source failed (request cap included).
No source needs a key, so the workflow's "skipped" code 3 is never returned.
"""
from __future__ import annotations

import argparse
import bisect
import collections
import concurrent.futures
import csv
import datetime as dt
import hashlib
import http.client
import io
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

from atlas_common import (USER_AGENT, BudgetExhausted, Client, FetchError, add_snapshot_args,
                          build_url, condition_matcher, condition_terms,
                          finish_args, lists_for, load_conditions, month_window,
                          normalise, sha256_bytes, utcnow,
                          write_outputs,
                          record_sex_terms, urllib_transport, split_sentences)

SOURCES = ["nih", "ukri", "cordis", "wellcome", "gates", "360giving"]
# The Gates Foundation's terms of use bar automated collection and redistribution
# (read 2026-12-30), so it runs only when named, with a file or URL you may use.
DEFAULT_SOURCES = [s for s in SOURCES if s != "gates"]

COLUMNS = [
    "condition_id", "snapshot_id", "source", "record_type", "grant_id",
    "source_record_id", "title", "funder_name", "funder_type", "funder_country",
    "recipient_name", "recipient_country", "award_date", "start_date", "end_date",
    "fiscal_year", "amount_basis", "amount_reported", "reported_currency",
    "fx_rate_to_usd", "fx_snapshot_date", "annual_award_usd",
    "total_commitment_usd", "outlay_usd", "grant_count", "strict_count", "n_conditions_matched",
    "is_subproject", "matched_term", "license", "source_url", "record_sex_terms",
]

ANNUAL = "annual_fiscal_year_award"
TOTAL = "total_multi_year_commitment"

DEFAULT_CONFIG = {
    "nih_url": "https://api.reporter.nih.gov/v2/projects/search",
    "gtr_url": "https://gtr.ukri.org/api/v3",
    "gtr_bulk_url": "https://gtr.ukri.org/downloads/gtr-bulk.zip",
    "cordis_urls": {
        "HORIZON": "https://cordis.europa.eu/data/cordis-HORIZONprojects-csv.zip",
        "H2020": "https://cordis.europa.eu/data/cordis-h2020projects-csv.zip",
    },
    "gates_url": "",
    "registry_url": "https://registry.threesixtygiving.org/data.json",
    # Used only if the registry lists no Wellcome file. Wellcome renames it on update.
    "wellcome_url": "https://cms.wellcome.org/sites/default/files/2026-09/"
                    "Wellcome-grants-awarded-1-October-2000-to-9-September-2026.xlsx",
    "ecb_url": "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip",
    # Empty list = every 360Giving publisher with an open licence (except Wellcome).
    "360giving_publishers": [],
}

# rows_ok: record-level rows may be committed to a public repository.
LICENSES = {
    "nih": {"rows_ok": True, "license": "US government work (public domain)",
            "note": "nih.gov states most of its information is public domain (checked "
                    "2026-12-30). Abstract text is written by applicants and is not stored."},
    "ukri": {"rows_ok": True, "license": "Open Government Licence v3.0",
             "note": "gtr.ukri.org/terms-of-use-for-gtr (checked 2026-12-30). "
                     "Acknowledge Gateway to Research as the source."},
    "cordis": {"rows_ok": True, "license": "CC BY 4.0",
               "note": "cordis.europa.eu/about/legal (checked 2026-12-30). "
                       "Attribute European Union, CORDIS."},
    "wellcome": {"rows_ok": False, "license": "not verified",
                 "note": "Rows only if the 360Giving registry declares an open licence."},
    "gates": {"rows_ok": False, "license": "Gates Foundation Terms of Use (no redistribution)",
              "note": "gatesfoundation.org/terms-of-use (read 2026-12-30). Do not publish."},
    "360giving": {"rows_ok": False, "license": "per dataset (see datasets)",
                  "note": "Rows only for datasets the registry lists as CC0, CC BY or OGL."},
}

GOVERNMENT_WORDS = re.compile(
    r"\b(council|department|ministry|authority|lottery|government|borough|"
    r"executive|agency)\b", re.I)


class SchemaError(FetchError):
    """A source no longer has the fields the parser needs."""


# --- HTTP ---------------------------------------------------------------------

def urllib_post(url: str, headers: dict, data: bytes):
    request = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            return response.status, dict(response.headers), response.read()
    except urllib.error.HTTPError as err:
        return err.code, dict(err.headers), err.read()
    except (urllib.error.URLError, TimeoutError, ConnectionError) as err:
        return 0, {}, str(err).encode()


class GrantClient(Client):
    """atlas_common.Client plus a cached, throttled JSON POST."""

    def __init__(self, *args, post_transport=urllib_post, **kwargs):
        super().__init__(*args, **kwargs)
        self.post_transport = post_transport
        self.queries: list[dict] = []

    def post_json(self, url: str, payload: dict):
        data = json.dumps(payload, sort_keys=True).encode()
        path = None
        if self.cache_dir:
            path = self.cache_dir / f"{sha256_bytes(url.encode() + data)[:32]}.post"
        if path and path.is_file():
            body = path.read_bytes()
            stamp = dt.datetime.fromtimestamp(path.stat().st_mtime, dt.timezone.utc)
            retrieved = stamp.strftime("%Y-%m-%dT%H:%M:%SZ")
        else:
            previous, previous_headers = self.transport, self.headers
            self.headers = {**previous_headers, "Content-Type": "application/json",
                            "Accept": "application/json"}
            self.transport = lambda u, h: self.post_transport(u, h, data)
            try:
                body, _ = self._send(url, url)
            finally:
                self.transport, self.headers = previous, previous_headers
            retrieved = utcnow()
            if path:
                self.cache_dir.mkdir(parents=True, exist_ok=True)
                path.write_bytes(body)
        record = {"url": url, "retrieved_at": retrieved,
                  "sha256": sha256_bytes(body), "bytes": len(body)}
        self.requests.append(record)
        self.queries.append({"url": url, "payload": payload, "sha256": record["sha256"]})
        return json.loads(body.decode("utf-8-sig"))

    def download(self, url: str) -> Path:
        """Stream a large file to a temporary path, outside the response cache."""
        handle, name = tempfile.mkstemp(suffix=".download")
        os.close(handle)
        path = Path(name)
        if self.transport is not urllib_transport:  # tests
            body, _ = self._send(url, url)
            path.write_bytes(body)
        else:
            if self.max_requests is not None and self.sent >= self.max_requests:
                raise BudgetExhausted(f"per-run request cap of {self.max_requests} reached")
            self.sent += 1
            for attempt in range(3):
                try:
                    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
                    with urllib.request.urlopen(request, timeout=300) as response, \
                            path.open("wb") as target:
                        shutil.copyfileobj(response, target, 1 << 20)
                    break
                except (urllib.error.URLError, TimeoutError, ConnectionError,
                        http.client.HTTPException) as err:
                    if attempt == 2:
                        path.unlink(missing_ok=True)
                        raise FetchError(f"download failed for {url}: {err}", 0)
                    self.sleep(30)
        digest = hashlib.sha256()
        with path.open("rb") as source:
            for block in iter(lambda: source.read(1 << 20), b""):
                digest.update(block)
        self.requests.append({"url": url, "retrieved_at": utcnow(),
                              "sha256": digest.hexdigest(), "bytes": path.stat().st_size})
        return path


# --- small parsers ------------------------------------------------------------

def money(value) -> float | None:
    """'$1,234,567', '1234567,50', 1234.5 -> float; blank or junk -> None."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = re.sub(r"[^\d,.\-]", "", str(value))
    if re.fullmatch(r"-?\d+,\d{1,2}", text):
        text = text.replace(",", ".")
    else:
        text = text.replace(",", "")
    try:
        return float(text)
    except ValueError:
        return None


def iso_date(value) -> str:
    """YYYY-MM-DD, or YYYY-MM / YYYY when the source gives no more precision."""
    if value in (None, ""):
        return ""
    if isinstance(value, (dt.datetime, dt.date)):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, (int, float)):
        if 1900 <= value <= 2100:
            return str(int(value))
        return (dt.datetime(1970, 1, 1) + dt.timedelta(milliseconds=value)).strftime("%Y-%m-%d")
    text = str(value).strip()
    match = re.match(r"(\d{4})-(\d{2})(?:-(\d{2}))?", text)
    if match:
        return "-".join(part for part in match.groups() if part)
    for pattern, out in (("%d/%m/%Y", "%Y-%m-%d"), ("%B %Y", "%Y-%m"), ("%b %Y", "%Y-%m"),
                         ("%d %B %Y", "%Y-%m-%d"), ("%Y%m", "%Y-%m")):
        try:
            return dt.datetime.strptime(text, pattern).strftime(out)
        except ValueError:
            pass
    return text if re.fullmatch(r"\d{4}", text) else ""


def pick(row: dict, *names):
    """First non-empty value among column aliases (case-insensitive)."""
    lowered = {str(k).strip().lower(): v for k, v in row.items() if k is not None}
    for name in names:
        value = lowered.get(name.lower())
        if value not in (None, ""):
            return value
    return ""


def table_rows(data: bytes, required: tuple, label: str):
    """Rows of a CSV or XLSX whose header may sit below a preamble.

    `required` is a tuple of alias tuples; each needs one matching header cell.
    """
    if data[:2] == b"PK":
        import openpyxl
        book = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        raw = book.worksheets[0].iter_rows(values_only=True)
    else:
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = data.decode("cp1252", "replace")
        csv.field_size_limit(10_000_000)
        raw = csv.reader(io.StringIO(text, newline=""))
    header, seen = None, []
    for index, values in enumerate(raw):
        cells = ["" if v is None else v for v in values]
        if header is None:
            names = [str(c).strip() for c in cells]
            lowered = {n.lower() for n in names}
            if all(any(a.lower() in lowered for a in group) for group in required):
                header = names
            else:
                seen.append(names[:8])
                if index >= 20:
                    break
            continue
        if any(str(c).strip() for c in cells):
            yield dict(zip(header, cells))
    if header is None:
        raise SchemaError(f"{label}: no header row with {required}; first rows {seen[:3]}")


# --- currency -----------------------------------------------------------------

class Fx:
    """One ECB reference-rate snapshot: the last published day on or before `as_of`."""

    def __init__(self, data: bytes, as_of: str):
        if data[:2] == b"PK":
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                data = archive.read(archive.namelist()[0])
        rows = [r for r in csv.DictReader(io.StringIO(data.decode("utf-8-sig"))) if r.get("Date")]
        rows.sort(key=lambda r: r["Date"])
        index = bisect.bisect_right([r["Date"] for r in rows], as_of)
        if not index:
            raise SchemaError(f"ECB file has no rate on or before {as_of}")
        row = rows[index - 1]
        self.date = row["Date"]
        per_eur = {k.strip(): money(v) for k, v in row.items() if k and k != "Date"}
        per_eur["EUR"] = 1.0
        if not per_eur.get("USD"):
            raise SchemaError("ECB row has no USD rate")
        self.to_usd = {c: per_eur["USD"] / v for c, v in per_eur.items() if v}

    def rate(self, currency: str) -> float | None:
        return self.to_usd.get((currency or "").upper())


def record(source_record_id, *, fx: Fx, basis: str, amount, currency: str, outlay=None, **fields):
    """Build one award record with USD columns. Blank money stays blank."""
    rate = fx.rate(currency)
    amount, outlay = money(amount), money(outlay)

    def usd(value):
        return "" if value is None or rate is None else round(value * rate, 2)

    row = dict.fromkeys(COLUMNS, "")
    row.update(fields)
    row.update({
        "record_type": "award", "source_record_id": str(source_record_id),
        "amount_basis": basis,
        "amount_reported": "" if amount is None else round(amount, 2),
        "reported_currency": (currency or "").upper(),
        "fx_rate_to_usd": "" if rate is None else round(rate, 6),
        "fx_snapshot_date": fx.date,
        "annual_award_usd": usd(amount) if basis == ANNUAL else "",
        "total_commitment_usd": usd(amount) if basis == TOTAL else "",
        "outlay_usd": usd(outlay), "grant_count": 1,
        "is_subproject": row.get("is_subproject") or 0,
    })
    return row


GENERIC_WORDS = {"a", "and", "cancer", "carcinoma", "disease", "disorder", "neoplasm",
                 "of", "or", "other", "syndrome", "the"}


def needle(term: str) -> str:
    """One word every match of the term must contain, preferring a telling one."""
    words = [w for w in re.split(r"[\s\-]+", normalise(term).lower()) if w]
    word = next((w for w in words if w not in GENERIC_WORDS), words[0])
    if word.endswith("anomalies"):
        return word[:-3]
    return word[:-1] if word.endswith("s") else word


class Matchers:
    def __init__(self, conditions: list[dict]):
        self.items = []
        self.needles = {}
        self.by_id = {}
        # Name and synonyms only, without the added cancer wordings.
        self.base = {c["id"]: condition_terms(c, expand=False) for c in conditions}
        for condition in conditions:
            terms = condition_terms(condition)
            if not terms:
                continue
            # The matcher applies the term lists: accents, possessives, "non-" and
            # look-alike phrases such as "diabetes insipidus".
            self.by_id[condition["id"]] = condition_matcher(condition)
            self.items.append((condition["id"], terms, self.by_id[condition["id"]]))
            # A cheap test before the slower pattern.
            always = lists_for(condition).get("always", [])
            self.needles[condition["id"]] = {needle(t) for t in [*terms, *always]}

    def match(self, text: str):
        lowered = normalise(text).lower()
        for condition_id, _, matcher in self.items:
            if not any(word in lowered for word in self.needles[condition_id]):
                continue
            found = matcher.search(text)
            if found:
                yield condition_id, found.group(0).lower()

    def strict(self, condition_id: str, title: str, text: str) -> int:
        """The stricter rule: the title names the condition, or two or more sentences of
        the abstract do. One passing mention is not enough."""
        matcher = self.by_id[condition_id]
        if matcher.search(title or ""):
            return 1
        return int(sum(1 for s in split_sentences(text or "") if matcher.search(s)) >= 2)


def tagged(row: dict, condition_id: str, term: str, strict="") -> dict:
    return {**row, "condition_id": condition_id, "matched_term": term, "strict_count": strict}


# --- NIH RePORTER -------------------------------------------------------------

NIH_FIELDS = ["ApplId", "SubprojectId", "FiscalYear", "ProjectNum", "CoreProjectNum",
              "ProjectTitle", "AbstractText", "Organization", "AwardAmount",
              "AgencyIcAdmin", "AwardNoticeDate", "ProjectStartDate",
              "ProjectEndDate", "ProjectDetailUrl"]
NIH_PAGE, NIH_MAX = 500, 15_000
# Longest search text sent in one request; a condition with many terms is split.
NIH_TEXT_MAX = 1_500


def nih_queries(terms: list[str]) -> list[str]:
    """'"a" OR "b"' strings no longer than NIH_TEXT_MAX."""
    queries: list[str] = []
    for term in terms:
        quoted = f'"{term}"'
        if queries and len(queries[-1]) + 4 + len(quoted) <= NIH_TEXT_MAX:
            queries[-1] += f" OR {quoted}"
        else:
            queries.append(quoted)
    return queries


def nih_search(client: GrantClient, url: str, criteria: dict, window: tuple, gaps: list):
    """All results for criteria, splitting the notice-date window above 15,000."""
    def page(offset, extra):
        reply = client.post_json(url, {
            "criteria": {**criteria, **extra}, "include_fields": NIH_FIELDS,
            "offset": offset, "limit": NIH_PAGE})
        if "results" not in reply or "total" not in reply.get("meta", {}):
            raise SchemaError(f"NIH reply lacks meta.total/results: {sorted(reply)}")
        return reply

    def run(extra, low, high, first=None):
        first = first or page(0, extra)
        total = first["meta"]["total"]
        if total > NIH_MAX and low < high:
            middle = low + (high - low) // 2
            for a, b in ((low, middle), (middle + dt.timedelta(days=1), high)):
                yield from run({"award_notice_date": {"from_date": a.isoformat(),
                                                      "to_date": b.isoformat()}}, a, b)
            return
        if total > NIH_MAX:
            gaps.append(f"NIH: {total} results on {low}; only {NIH_MAX} can be paged")
        yield from first["results"]
        for offset in range(NIH_PAGE, min(total, NIH_MAX), NIH_PAGE):
            yield from page(offset, extra)["results"]

    whole = page(0, {})
    expected, seen = whole["meta"]["total"], set()
    for project in run({}, *window, first=whole):
        if project.get("appl_id") not in seen:
            seen.add(project.get("appl_id"))
            yield project
    if len(seen) < expected:
        gaps.append(f"NIH: {expected - len(seen)} of {expected} results not retrieved "
                    f"for {criteria['advanced_text_search']['search_text'][:60]}")


def collect_nih(client, config, matchers, fx, args, gaps):
    out, dropped = [], 0
    if args.mode == "incremental":
        _, first, last = month_window(args.month)[0]
        periods = [({"award_notice_date": {"from_date": first, "to_date": last}},
                    (dt.date.fromisoformat(first), dt.date.fromisoformat(last)))]
    else:
        periods = [({"fiscal_years": [fy]}, (dt.date(fy - 1, 10, 1), dt.date(fy, 9, 30)))
                   for fy in args.fiscal_years]
    for condition_id, terms, matcher in matchers.items:
        for period, window in periods:
            seen = set()  # a project can answer more than one of the split queries
            for text in nih_queries(terms):
                criteria = {**period, "advanced_text_search": {
                    "operator": "advanced", "search_field": "projecttitle,abstracttext",
                    "search_text": text}}
                for project in nih_search(client, config["nih_url"], criteria, window, gaps):
                    if project.get("appl_id") in seen:
                        continue
                    seen.add(project.get("appl_id"))
                    found = matcher.search(f"{project.get('project_title') or ''}\n"
                                           f"{project.get('abstract_text') or ''}")
                    if not found:
                        dropped += 1
                        continue
                    org = project.get("organization") or {}
                    ic = project.get("agency_ic_admin") or {}
                    sub = bool(project.get("subproject_id"))
                    appl_id = project.get("appl_id")
                    row = record(
                        appl_id, fx=fx, basis=ANNUAL, currency="USD",
                        record_sex_terms=record_sex_terms(project.get("project_title"),
                                                          project.get("abstract_text")),
                        # A subproject's money is already inside its parent award.
                        amount=None if sub else project.get("award_amount"),
                        grant_id=project.get("core_project_num") or project.get("project_num") or "",
                        title=project.get("project_title") or "",
                        funder_name="NIH: " + (ic.get("abbreviation") or ic.get("name") or "unknown"),
                        funder_type="government", funder_country="US",
                        recipient_name=org.get("org_name") or "",
                        recipient_country=org.get("org_country") or "",
                        award_date=iso_date(project.get("award_notice_date")),
                        start_date=iso_date(project.get("project_start_date")),
                        end_date=iso_date(project.get("project_end_date")),
                        fiscal_year=project.get("fiscal_year") or "",
                        is_subproject=int(sub),
                        source_url=project.get("project_detail_url")
                        or f"https://reporter.nih.gov/project-details/{appl_id}")
                    out.append(tagged(row, condition_id, found.group(0).lower(), matchers.strict(
                        condition_id, project.get("project_title"), project.get("abstract_text"))))
    if dropped:
        gaps.append(f"NIH: {dropped} API hits dropped because no term is in title or abstract")
    return out


# --- UKRI Gateway to Research -------------------------------------------------

def bulk_awards(path: Path):
    """Yield each award document in the Gateway to Research bulk zip."""
    with zipfile.ZipFile(path) as archive:
        members = [m for m in archive.namelist() if m.rsplit("/", 1)[-1] == "gtr_awards.jsonl"]
        if not members:
            raise SchemaError(f"GtR bulk zip has no gtr_awards.jsonl: {archive.namelist()}")
        with archive.open(members[0]) as handle:
            for line in io.TextIOWrapper(handle, encoding="utf-8"):
                if line.strip():
                    yield json.loads(line)["_source"]


def collect_ukri(client, config, matchers, fx, args, gaps):
    """Gateway to Research bulk file: every award and its abstract in one download.

    The publisher offers it so that large users do not run into the API rate limits.
    """
    base = config["gtr_url"]
    path = client.download(config["gtr_bulk_url"])
    out, seen, unfunded, refreshed = [], 0, 0, ""
    try:
        for document in bulk_awards(path):
            item = document.get("awardListItem") or {}
            if not item.get("id"):
                raise SchemaError(f"GtR award lacks an id: {sorted(document)}")
            seen += 1
            refreshed = max(refreshed, iso_date(document.get("lastDataRefreshDate")))
            extra = document.get("projectAdditionalData") or {}
            abstract = extra.get("abstractText")
            matched = dict(matchers.match(f"{item.get('projectTitle') or ''}\n{abstract or ''}"))
            if not matched:
                continue
            commitment = money(item.get("totalGrantValue"))
            unfunded += commitment is None
            start = iso_date(item.get("startDate"))
            link = item.get("uiPath") or ""
            row = record(
                item["id"], fx=fx, basis=TOTAL, amount=commitment, currency="GBP",
                grant_id=item.get("grantRefNumber") or item["id"],
                title=item.get("projectTitle") or "",
                record_sex_terms=record_sex_terms(item.get("projectTitle"), abstract),
                funder_name="UKRI: " + (item.get("fundingOrgName") or "unknown"),
                funder_type="government", funder_country="GB",
                recipient_name=item.get("leadOrgName") or "", recipient_country="",
                award_date=start, start_date=start, end_date=iso_date(item.get("endDate")),
                source_url=f"https://gtr.ukri.org{link}" if link.startswith("/")
                else f"{base}/awards/{item['id']}")
            out.extend(tagged(row, cid, term, matchers.strict(cid, item.get("projectTitle"), abstract))
                       for cid, term in matched.items())
    finally:
        path.unlink(missing_ok=True)
    if not seen:
        raise SchemaError("GtR bulk file holds no awards")
    print(f"ukri: read {seen} awards", flush=True)
    gaps.append(f"UKRI: read from the Gateway to Research bulk file, {seen} awards, "
                f"data refreshed {refreshed or 'on an unstated date'}")
    if unfunded:
        gaps.append(f"UKRI: {unfunded} matched awards publish no grant value")
    gaps.append("UKRI: recipient_country is not published; award_date is the start date; "
                "spend to date is not published")
    return out


# --- EU CORDIS ----------------------------------------------------------------

def zip_table(archive: zipfile.ZipFile, name: str, required: tuple):
    members = [m for m in archive.namelist() if m.rsplit("/", 1)[-1].lower() == name]
    if not members:
        raise SchemaError(f"CORDIS zip has no {name}: {archive.namelist()}")
    csv.field_size_limit(10_000_000)
    with archive.open(members[0]) as handle:
        text = io.TextIOWrapper(handle, encoding="utf-8-sig", newline="")
        reader = csv.DictReader(text, delimiter=";", quotechar='"')
        missing = [c for c in required if c not in (reader.fieldnames or [])]
        if missing:
            raise SchemaError(f"CORDIS {name} lacks columns {missing}")
        yield from reader


def collect_cordis(client, config, matchers, fx, args, gaps):
    out, iso2 = [], {"EL": "GR", "UK": "GB"}
    for programme, url in config["cordis_urls"].items():
        body, _ = client.get(url)
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            coordinators = {}
            for org in zip_table(archive, "organization.csv",
                                 ("projectID", "role", "country", "name")):
                if org["role"].lower() == "coordinator":
                    coordinators[org["projectID"]] = (org["name"], org["country"])
            for project in zip_table(archive, "project.csv",
                                     ("id", "title", "objective", "ecMaxContribution")):
                matches = list(matchers.match(f"{project['title']}\n{project['objective']}"))
                if not matches:
                    continue
                name, country = coordinators.get(project["id"], ("", ""))
                row = record(
                    project["id"], fx=fx, basis=TOTAL, currency="EUR",
                    amount=project["ecMaxContribution"], grant_id=project["id"],
                    title=project["title"], funder_name=f"European Commission: {programme}",
                    record_sex_terms=record_sex_terms(project["title"], project["objective"]),
                    funder_type="government", funder_country="EU",
                    recipient_name=name, recipient_country=iso2.get(country, country),
                    award_date=iso_date(project.get("ecSignatureDate")),
                    start_date=iso_date(project.get("startDate")),
                    end_date=iso_date(project.get("endDate")),
                    source_url=f"https://cordis.europa.eu/project/id/{project['id']}")
                out.extend(tagged(row, cid, term,
                                  matchers.strict(cid, project["title"], project["objective"]))
                           for cid, term in matches)
    gaps.append("CORDIS: ecMaxContribution is the EU ceiling, not money paid; "
                "no outlays are published in these files")
    return out


# --- 360Giving, Wellcome, Gates -----------------------------------------------

def open_license(url: str) -> bool:
    url = (url or "").lower()
    if "creativecommons.org/publicdomain/zero" in url or "open-government-licence" in url:
        return True
    return "creativecommons.org/licenses/by/" in url


def registry_datasets(client, config) -> list[dict]:
    reply, _ = client.get_json(config["registry_url"])
    if not isinstance(reply, list) or not reply or "distribution" not in reply[0]:
        raise SchemaError("360Giving registry is not a list of datasets")
    out = []
    for item in reply:
        urls = [d.get("downloadURL") for d in item.get("distribution") or []]
        urls = [u for u in urls if u and u.lower().startswith("https://")]
        if urls:
            out.append({"publisher": (item.get("publisher") or {}).get("name") or "",
                        "title": item.get("title") or "", "license": item.get("license") or "",
                        "urls": urls})
    return out


def grant_rows_360(data: bytes, label: str):
    if data.lstrip()[:1] in (b"{", b"["):
        document = json.loads(data.decode("utf-8-sig"))
        grants = document.get("grants", []) if isinstance(document, dict) else document
        for grant in grants:
            org = (grant.get("recipientOrganization") or [{}])[0]
            funder = (grant.get("fundingOrganization") or [{}])[0]
            planned = (grant.get("plannedDates") or [{}])[0]
            yield {"Identifier": grant.get("id"), "Title": grant.get("title"),
                   "Description": grant.get("description"), "Currency": grant.get("currency"),
                   "Amount Awarded": grant.get("amountAwarded"),
                   "Award Date": grant.get("awardDate"),
                   "Planned Dates:Start Date": planned.get("startDate"),
                   "Planned Dates:End Date": planned.get("endDate"),
                   "Recipient Org:Name": org.get("name"),
                   "Recipient Org:Country": org.get("addressCountry"),
                   "Funding Org:Name": funder.get("name")}
    else:
        yield from table_rows(data, (("Title",), ("Amount Awarded", "Amount")), label)


def parse_360(data: bytes, matchers, fx, *, funder, funder_type, license_url, url, seen):
    out = []
    for grant in grant_rows_360(data, funder):
        title = str(pick(grant, "Title"))
        matches = list(matchers.match(f"{title}\n{pick(grant, 'Description')}"))
        if not matches:
            continue
        identifier = str(pick(grant, "Identifier", "Internal ID", "Grant ID"))
        key = identifier or sha256_bytes(json.dumps(grant, default=str).encode())[:16]
        if key in seen:
            continue
        seen.add(key)
        link = (f"https://grantnav.threesixtygiving.org/grant/{urllib.parse.quote(identifier)}"
                if identifier.startswith("360G-") else url)
        row = record(
            key, fx=fx, basis=TOTAL, currency=str(pick(grant, "Currency") or "GBP"),
            amount=pick(grant, "Amount Awarded", "Amount"), grant_id=identifier, title=title,
            record_sex_terms=record_sex_terms(title, str(pick(grant, "Description"))),
            funder_name=str(pick(grant, "Funding Org:Name") or funder),
            funder_type=funder_type, funder_country="GB",
            recipient_name=str(pick(grant, "Recipient Org:Name")),
            recipient_country=str(pick(grant, "Recipient Org:Country Code",
                                       "Recipient Org:Country")),
            award_date=iso_date(pick(grant, "Award Date")),
            start_date=iso_date(pick(grant, "Planned Dates:Start Date")),
            end_date=iso_date(pick(grant, "Planned Dates:End Date")),
            license=license_url, source_url=link)
        description = str(pick(grant, "Description"))
        out.extend(tagged(row, cid, term, matchers.strict(cid, title, description))
                   for cid, term in matches)
    return out


def collect_wellcome(client, config, matchers, fx, args, gaps, meta):
    url, license_url = config["wellcome_url"], ""
    try:
        found = [d for d in registry_datasets(client, config) if "wellcome" in d["publisher"].lower()]
    except (FetchError, ValueError) as err:
        found = []
        gaps.append(f"Wellcome: 360Giving registry unavailable ({err})")
    if found:
        url, license_url = found[0]["urls"][0], found[0]["license"]
    else:
        gaps.append("Wellcome: used the configured file URL; it may be out of date")
    body, _ = client.get(url)
    meta["datasets"] = [{"publisher": "Wellcome", "url": url, "license": license_url or "unknown"}]
    meta["license"] = license_url or "not verified"
    meta["rows_ok"] = open_license(license_url)
    return parse_360(body, matchers, fx, funder="Wellcome", funder_type="philanthropic",
                     license_url=license_url, url=url, seen=set())


def collect_360giving(client, config, matchers, fx, args, gaps, meta):
    wanted = [w.lower() for w in config["360giving_publishers"]]
    datasets = registry_datasets(client, config)
    out, seen, used, closed, failed = [], set(), [], 0, []
    files = []
    for dataset in datasets:
        name = dataset["publisher"].lower()
        if "wellcome" in name or (wanted and not any(w in name for w in wanted)):
            continue
        if not open_license(dataset["license"]):
            closed += 1
            continue
        funder_type = ("government" if GOVERNMENT_WORDS.search(dataset["publisher"])
                       else "philanthropic")
        files += [(dataset, funder_type, url) for url in dataset["urls"]]

    def fetch(entry):
        try:
            return client.get(entry[2])[0]
        except BudgetExhausted:
            raise
        except Exception as err:
            return err

    # Each file sits on its publisher's own site, so several can be read at once.
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for number, ((dataset, funder_type, url), body) in enumerate(
                zip(files, pool.map(fetch, files)), 1):
            if number % 50 == 0 or number == len(files):
                print(f"360giving: {number} of {len(files)} files read", flush=True)
            try:
                if isinstance(body, Exception):
                    raise body
                out += parse_360(body, matchers, fx, funder=dataset["publisher"],
                                 funder_type=funder_type, license_url=dataset["license"],
                                 url=url, seen=seen)
                used.append({"publisher": dataset["publisher"], "url": url,
                             "license": dataset["license"], "funder_type": funder_type})
            except BudgetExhausted:
                raise
            except Exception as err:  # one bad publisher file must not stop the rest
                failed.append(f"{dataset['publisher']}: {type(err).__name__}: {str(err)[:120]}")
    for name in wanted:
        if not any(name in d["publisher"].lower() for d in datasets):
            gaps.append(f"360Giving: configured publisher not in the registry: {name}")
    if closed:
        gaps.append(f"360Giving: {closed} datasets skipped, licence not CC0, CC BY or OGL")
    gaps.extend(f"360Giving file failed: {f}" for f in failed)
    gaps.append("360Giving: funder_type comes from the publisher name; grants include "
                "service and community awards, not only research")
    meta["datasets"], meta["rows_ok"] = used, True
    meta["failed_files"] = len(failed)
    return out


def collect_gates(client, config, matchers, fx, args, gaps):
    if not config["gates_url"]:
        raise SchemaError("Gates is off: set gates_url with --source-config only if you "
                          "have permission to use the file")
    body, _ = client.get(config["gates_url"])
    out = []
    rows = table_rows(body, (("PURPOSE",), ("AMOUNT COMMITTED",)), "Gates")
    for index, grant in enumerate(rows):
        purpose = str(pick(grant, "PURPOSE"))
        matches = list(matchers.match(purpose))
        if not matches:
            continue
        identifier = str(pick(grant, "GRANT ID")) or f"row-{index}"
        row = record(
            identifier, fx=fx, basis=TOTAL, currency="USD",
            amount=pick(grant, "AMOUNT COMMITTED"), grant_id=identifier, title=purpose,
            record_sex_terms=record_sex_terms(purpose),
            funder_name="Gates Foundation", funder_type="philanthropic", funder_country="US",
            recipient_name=str(pick(grant, "GRANTEE")),
            recipient_country=str(pick(grant, "GRANTEE COUNTRY")),
            award_date=iso_date(pick(grant, "DATE COMMITTED")),
            source_url=config["gates_url"])
        out.extend(tagged(row, cid, term) for cid, term in matches)
    gaps.append("Gates: matching uses the one-line purpose only, so counts are a lower bound")
    return out


# --- output -------------------------------------------------------------------

def aggregate(rows: list[dict], dataset_url: str) -> list[dict]:
    """Counts and sums per condition, funder, country and year; no record detail."""
    keys = ["condition_id", "snapshot_id", "source", "funder_name", "funder_type", "funder_country",
            "recipient_country", "fiscal_year", "amount_basis", "reported_currency",
            "fx_rate_to_usd", "fx_snapshot_date", "license"]
    sums = ["amount_reported", "annual_award_usd", "total_commitment_usd", "outlay_usd"]
    groups = {}
    for row in rows:
        year = str(row["award_date"])[:4]
        key = tuple(year if k == "fiscal_year" else row[k] for k in keys)
        group = groups.get(key)
        if group is None:
            group = groups[key] = {**dict.fromkeys(COLUMNS, ""), **dict(zip(keys, key)),
                                   "record_type": "aggregate_by_award_year",
                                   "grant_count": 0, "strict_count": 0, "source_url": dataset_url}
        group["grant_count"] += 1
        if row.get("strict_count", "") == "" or group["strict_count"] == "":
            group["strict_count"] = ""
        else:
            group["strict_count"] += int(row["strict_count"])
        for column in sums:
            if row[column] != "":
                group[column] = round((group[column] or 0) + row[column], 2)
    return [groups[k] for k in sorted(groups, key=str)]


def finalise(rows, source, args):
    """Month filter, snapshot id and multi-condition count."""
    if args.mode == "incremental" and source != "nih":
        rows = [r for r in rows if str(r["award_date"]).startswith(args.month)]
    matched = collections.defaultdict(set)
    for row in rows:
        matched[row["source_record_id"]].add(row["condition_id"])
    for row in rows:
        row.update(source=source, snapshot_id=args.month,
                   n_conditions_matched=len(matched[row["source_record_id"]]))
    return sorted(rows, key=lambda r: (r["condition_id"], r["source_record_id"]))


def run_source(source, client, config, matchers, fx, args) -> int:
    gaps: list[str] = []
    meta = dict(LICENSES[source])
    collector = {"nih": collect_nih, "ukri": collect_ukri, "cordis": collect_cordis,
                 "wellcome": collect_wellcome, "gates": collect_gates,
                 "360giving": collect_360giving}[source]
    extra = (meta,) if source in ("wellcome", "360giving") else ()
    rows = finalise(collector(client, config, matchers, fx, args, gaps, *extra), source, args)
    matched = len(rows)
    rows_ok = meta["rows_ok"] or source in args.rows_ok
    for row in rows:
        row["license"] = row["license"] or meta["license"]
    if not rows_ok:
        dataset = {"gates": config["gates_url"]}.get(source) or next(
            (d["url"] for d in meta.get("datasets", [])), config["registry_url"])
        rows = aggregate(rows, dataset)
    blank = sum(1 for r in rows if r["record_type"] == "award" and r["amount_reported"] == "")
    unconverted = sum(1 for r in rows if r["reported_currency"] and r["fx_rate_to_usd"] == "")
    if blank:
        gaps.append(f"{blank} rows have no amount")
    if unconverted:
        gaps.append(f"{unconverted} rows have a currency with no ECB rate; USD left blank")
    name = source + ("_incremental" if args.mode == "incremental" else "")
    manifest = {
        "status": "ok", "source": source, "mode": args.mode,
        "license": meta["license"], "license_note": meta["note"],
        "redistribution": "rows" if rows_ok else "aggregates_only",
        "matched_condition_records": matched,
        "conditions": len(matchers.items),
        "conditions_sha256": sha256_bytes(Path(args.conditions).read_bytes()),
        "match_scope": "purpose" if source == "gates" else "title and abstract or description",
        "fiscal_years": args.fiscal_years if source == "nih" and args.mode == "full" else None,
        "fx": {"source_url": config["ecb_url"], "snapshot_date": fx.date},
        "queries": client.queries, "datasets": meta.get("datasets", []), "gaps": gaps,
    }
    if meta.get("failed_files"):  # some publisher files did not load, so the source is partial
        manifest.update(complete=False, failed_files=meta["failed_files"])
    write_outputs(args.out, args.month, name, COLUMNS, rows, manifest, client.requests)
    print(f"{source}: {len(rows)} rows ({manifest['redistribution']}), "
          f"{matched} condition matches, {len(gaps)} gap notes")
    for gap in gaps[:8]:
        print(f"  gap: {gap}")
    return len(rows)


def fiscal_years(value: str) -> list[int]:
    first, _, last = value.partition("-")
    return list(range(int(first), int(last or first) + 1))


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    add_snapshot_args(parser)
    parser.add_argument("--mode", choices=["full", "incremental"], default="full")
    parser.add_argument("--sources", default=",".join(DEFAULT_SOURCES))
    parser.add_argument("--fiscal-years", type=fiscal_years,
                        help="NIH, e.g. 2021-2026 (default: the last six)")
    parser.add_argument("--offset", type=int, default=0, help="first condition")
    parser.add_argument("--limit", type=int, help="number of conditions")
    parser.add_argument("--source-config", type=Path, help="JSON overriding URLs and publishers")
    parser.add_argument("--fx-file", type=Path, help="local eurofxref-hist zip or csv")
    parser.add_argument("--rows-ok", default="", help="sources whose terms you have read, "
                        "e.g. gates; writes record rows for them")
    parser.add_argument("--max-requests", type=int, help="per source")
    args = finish_args(parser.parse_args(argv))
    args.sources = [s.strip() for s in args.sources.split(",") if s.strip()]
    args.rows_ok = {s.strip() for s in args.rows_ok.split(",") if s.strip()}
    unknown = (set(args.sources) | args.rows_ok) - set(SOURCES)
    if unknown:
        parser.error(f"unknown source(s): {sorted(unknown)}")
    if not args.fiscal_years:
        year, month = int(args.month[:4]), int(args.month[5:])
        current = year + (month >= 10)
        args.fiscal_years = list(range(current - 5, current + 1))
    return args


def main(argv=None, transport=None, post_transport=urllib_post, sleep=None) -> int:
    args = parse_args(argv)
    config = dict(DEFAULT_CONFIG)
    if args.source_config:
        config.update(json.loads(args.source_config.read_text(encoding="utf-8")))
    matchers = Matchers(load_conditions(args.conditions, args.offset, args.limit))
    extra = {}
    if transport:
        extra["transport"] = transport
    if sleep:
        extra["sleep"] = sleep

    def client(source, **kwargs):
        headers = {"Accept": "application/json"} if source == "ukri" else None
        interval = {"nih": 1.0, "ukri": 0.25}.get(source, 0.5)
        return GrantClient(args.raw / args.month / "grants" / source, headers=headers,
                           min_interval=interval, max_requests=args.max_requests,
                           post_transport=post_transport, **{**extra, **kwargs})

    as_of = month_window(args.month)[0][2]
    data = (args.fx_file.read_bytes() if args.fx_file
            else client("fx").get(config["ecb_url"])[0])
    fx = Fx(data, as_of)

    failures = []
    for source in args.sources:
        try:
            run_source(source, client(source), config, matchers, fx, args)
        except Exception as err:  # write a failed manifest, never a partial CSV
            failures.append(source)
            args.out.mkdir(parents=True, exist_ok=True)
            name = source + ("_incremental" if args.mode == "incremental" else "")
            (args.out / f"{name}.csv").unlink(missing_ok=True)
            (args.out / f"{name}.manifest.json").write_text(json.dumps({
                "snapshot_id": args.month, "generated_at": utcnow(), "status": "failed",
                "source": source, "error": f"{type(err).__name__}: {err}"}, indent=2) + "\n")
            print(f"{source}: FAILED {type(err).__name__}: {err}", file=sys.stderr)
    return 2 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
