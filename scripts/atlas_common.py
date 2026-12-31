"""Shared helpers for the atlas collectors (standard library only)."""
from __future__ import annotations

import base64
import calendar
import csv
import datetime as dt
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

USER_AGENT = "biomedical-activity-atlas/0.1"
SECRET_PARAMS = {"api_key", "mailto"}


class FetchError(RuntimeError):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class BudgetExhausted(FetchError):
    """Raised when the daily or per-run budget is used up."""


def utcnow() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_env(name: str, dotenv: Path = Path(".env")) -> str | None:
    """Environment variable first, then a local (gitignored) .env file."""
    value = os.environ.get(name)
    if value:
        return value.strip()
    if dotenv.is_file():
        for line in dotenv.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("export "):
                line = line[7:]
            key, sep, val = line.partition("=")
            if sep and key.strip() == name:
                return val.strip().strip("\"'") or None
    return None


def redact_url(url: str) -> str:
    """Drop secret query parameters before a URL is stored or printed."""
    parts = urllib.parse.urlsplit(url)
    query = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
             if k.lower() not in SECRET_PARAMS]
    netloc = parts.netloc.rsplit("@", 1)[-1]
    return urllib.parse.urlunsplit(
        (parts.scheme, netloc, parts.path, urllib.parse.urlencode(query, safe=":,*"), ""))


def build_url(base: str, params: dict) -> str:
    return f"{base}?{urllib.parse.urlencode(params, safe=':,*')}" if params else base


def basic_auth(user: str) -> dict:
    token = base64.b64encode(f"{user}:".encode()).decode()
    return {"Authorization": f"Basic {token}"}


def urllib_transport(url: str, headers: dict):
    """Return (status, headers, body). Tests replace this."""
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            return response.status, dict(response.headers), response.read()
    except urllib.error.HTTPError as err:
        return err.code, dict(err.headers), err.read()
    except (urllib.error.URLError, TimeoutError, ConnectionError) as err:
        return 0, {}, str(err).encode()


class Client:
    """Throttled GET with retry, on-disk resume cache and a request log."""

    def __init__(self, cache_dir: Path | None = None, headers: dict | None = None,
                 min_interval: float = 0.3, transport=urllib_transport,
                 max_retries: int = 5, max_requests: int | None = None, sleep=time.sleep):
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.headers = {"User-Agent": USER_AGENT, **(headers or {})}
        self.min_interval = min_interval
        self.transport = transport
        self.max_retries = max_retries
        self.max_requests = max_requests
        self.sleep = sleep
        self.requests: list[dict] = []
        self.sent = 0
        self._last = 0.0

    def get(self, url: str) -> tuple[bytes, dict]:
        """Return (body, record). record = url, retrieved_at, sha256, bytes, link."""
        safe = redact_url(url)
        body_path = meta_path = None
        if self.cache_dir:
            stem = sha256_bytes(safe.encode())[:32]
            body_path = self.cache_dir / f"{stem}.body"
            meta_path = self.cache_dir / f"{stem}.meta.json"
            if body_path.is_file() and meta_path.is_file():
                body = body_path.read_bytes()
                record = json.loads(meta_path.read_text())
                if record.get("sha256") == sha256_bytes(body):
                    self.requests.append(record)
                    return body, record
        body, headers = self._send(url, safe)
        link = next((v for k, v in headers.items() if k.lower() == "link"), None)
        record = {"url": safe, "retrieved_at": utcnow(),
                  "sha256": sha256_bytes(body), "bytes": len(body)}
        if link:
            record["link"] = re.sub(r"<([^>]+)>", lambda m: f"<{redact_url(m.group(1))}>", link)
        if body_path:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            body_path.write_bytes(body)
            meta_path.write_text(json.dumps(record))
        self.requests.append(record)
        return body, record

    def get_json(self, url: str) -> tuple[dict, dict]:
        body, record = self.get(url)
        return json.loads(body.decode("utf-8-sig")), record

    def _send(self, url: str, safe: str) -> tuple[bytes, dict]:
        for attempt in range(self.max_retries + 1):
            if self.max_requests is not None and self.sent >= self.max_requests:
                raise BudgetExhausted(f"per-run request cap of {self.max_requests} reached")
            wait = self.min_interval - (time.monotonic() - self._last)
            if wait > 0:
                self.sleep(wait)
            self._last = time.monotonic()
            self.sent += 1
            status, headers, body = self.transport(url, self.headers)
            if status == 200:
                return body, headers
            text = body[:500].decode("utf-8", "replace")
            if status == 429 and ("daily_budget" in text or "Insufficient budget" in text):
                raise BudgetExhausted("daily budget exhausted", status)
            if status in (0, 429, 500, 502, 503, 504) and attempt < self.max_retries:
                retry_after = next((v for k, v in headers.items() if k.lower() == "retry-after"), "")
                delay = float(retry_after) if str(retry_after).isdigit() else 2 ** attempt
                self.sleep(min(delay, 120))
                continue
            raise FetchError(f"HTTP {status} for {safe}: {text[:200]}", status)
        raise FetchError(f"no response for {safe}")


# --- taxonomy -----------------------------------------------------------------

def load_conditions(path: Path, offset: int = 0, limit: int | None = None) -> list[dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("conditions", [])
    seen, out = set(), []
    for row in data:
        if not row.get("id") or not row.get("name"):
            raise ValueError(f"condition without id or name: {row!r}")
        if row["id"] in seen:
            raise ValueError(f"duplicate condition id: {row['id']}")
        seen.add(row["id"])
        synonyms = row.get("synonyms") or []
        if isinstance(synonyms, str):
            synonyms = [s for s in synonyms.split(";")]
        row = {**row, "synonyms": [s.strip() for s in synonyms if s and s.strip()]}
        out.append(row)
    if not out:
        raise ValueError(f"no conditions in {path}")
    return out[offset: offset + limit if limit else None]


def clean_term(term: str) -> str:
    """Strip characters that would change the meaning of a quoted search phrase."""
    return " ".join(re.sub(r'["*?~\\():]', " ", term).split())


def split_parenthetical(name: str) -> list[str]:
    """"Uterine corpus (endometrial) cancer" never matches as one phrase, so search
    "Uterine corpus cancer" and "endometrial cancer" instead."""
    found = re.match(r"(.*?)\s*\(([^)]*)\)\s*(.*)$", name)
    if not found:
        return [name]
    before, inside, after = found.groups()
    return [f"{before} {after}".strip(), f"{inside} {after}".strip()]


def cancer_wordings(term: str) -> list[str]:
    """Other ways to write "<site> cancer", in the style of MeSH neoplasm headings."""
    if not term.lower().endswith(" cancer"):
        return []
    site = term[:-len(" cancer")]
    return [f"{site} carcinoma", f"{site} neoplasm", f"cancer of the {site}"]


def condition_terms(condition: dict, max_terms: int = 24, expand: bool = True) -> list[str]:
    """Name and synonyms first, then added cancer wordings, de-duplicated. Very short
    abbreviations are dropped because they collide with unrelated words ("MS", "ALL")."""
    base = [*split_parenthetical(condition["name"]), *condition.get("synonyms", [])]
    extra = []
    if expand and condition.get("is_cancer"):
        extra = [w for term in base for w in cancer_wordings(clean_term(term))]
    seen, out = set(), []
    for raw in [*base, *extra]:
        term = clean_term(raw)
        key = term.lower()
        if not term or key in seen or (len(term) <= 4 and term.isupper()):
            continue
        seen.add(key)
        out.append(term)
    return out[:max_terms]


def term_regex(terms: list[str]) -> re.Pattern:
    """Whole-word match that also accepts a plural "s" ("breast neoplasms")."""
    alternatives = "|".join(
        r"[\s\-]+".join(map(re.escape, re.split(r"[\s\-]+", t)))
        for t in sorted(terms, key=len, reverse=True))
    return re.compile(rf"(?<![A-Za-z0-9])(?:{alternatives})s?(?![A-Za-z0-9])", re.I)


# --- indication text ----------------------------------------------------------

NEGATION = re.compile(
    r"\bnot\s+(?:been\s+)?(?:indicated|recommended|approved|intended|established|for\s+use)\b"
    r"|\bshould\s+not\b|\bcontraindicated\b|\blimitations?\s+of\s+use\b"
    r"|\bis\s+not\s+effective\b|\bdo\s+not\s+use\b", re.I)
FEMALE = re.compile(r"\b(?:women|woman|females?|girls?)\b", re.I)
MALE = re.compile(r"\b(?:men|man|males?|boys?)\b", re.I)
BOTH_SEXES = re.compile(r"\bboth\s+(?:sexes|genders)\b", re.I)


def split_sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.;!?])\s+|\s*[•\n]\s*", text or "") if s.strip()]


def analyse_indication(text: str, pattern: re.Pattern) -> dict | None:
    """None if no term matches; otherwise the matched term, a flag and sex words."""
    hits = [s for s in split_sentences(text) if pattern.search(s)]
    if not hits:
        return None
    positive = [s for s in hits if not NEGATION.search(s)]
    scope = " ".join(positive or hits)
    return {
        "matched_term": pattern.search(scope).group(0).lower(),
        "negated": not positive,
        "female": bool(FEMALE.search(scope) or BOTH_SEXES.search(scope)),
        "male": bool(MALE.search(scope) or BOTH_SEXES.search(scope)),
    }


def count_sex_words(text: str) -> tuple[int, int]:
    return len(FEMALE.findall(text or "")), len(MALE.findall(text or ""))


# "women/men" or "female/male" within eight words of each other.
TOGETHER = re.compile(
    r"\b(?:wom[ae]n|females?|girls?)\b(?:\W+\w+){0,8}?\W+(?:m[ae]n|males?|boys?)\b"
    r"|\b(?:m[ae]n|males?|boys?)\b(?:\W+\w+){0,8}?\W+(?:wom[ae]n|females?|girls?)\b", re.I)


def record_sex_terms(title: str, abstract: str = "", min_mentions: int = 4) -> str:
    """Sex words in a title and abstract, adapted from the Moerman et al. (2009)
    MEDLINE filter: any mention in the title, at least `min_mentions` in the
    abstract, or both sexes close together."""
    title, abstract = title or "", abstract or ""
    in_title, in_abstract = count_sex_words(title), count_sex_words(abstract)
    together = bool(TOGETHER.search(abstract) or TOGETHER.search(title)
                    or BOTH_SEXES.search(f"{title} {abstract}"))
    female = together or in_title[0] > 0 or in_abstract[0] >= min_mentions
    male = together or in_title[1] > 0 or in_abstract[1] >= min_mentions
    return sex_label(female, male)


def sex_label(female: bool, male: bool) -> str:
    if female and male:
        return "both"
    return "female_only" if female else "male_only" if male else "none"


# --- dates and output ---------------------------------------------------------

def previous_month(today: dt.date | None = None) -> str:
    first = (today or dt.date.today()).replace(day=1)
    return (first - dt.timedelta(days=1)).strftime("%Y-%m")


def month_window(month: str, lookback: int = 1) -> list[tuple[str, str, str]]:
    """[(YYYY-MM, first_day, last_day)] oldest first, ending at `month`."""
    year, mon = int(month[:4]), int(month[5:7])
    out = []
    for back in range(lookback - 1, -1, -1):
        y, m = divmod(year * 12 + mon - 1 - back, 12)
        m += 1
        out.append((f"{y:04d}-{m:02d}", f"{y:04d}-{m:02d}-01",
                    f"{y:04d}-{m:02d}-{calendar.monthrange(y, m)[1]:02d}"))
    return out


def add_snapshot_args(parser) -> None:
    """--month names the snapshot; --out is that snapshot's folder."""
    parser.add_argument("--month", default=previous_month(), type=valid_month,
                        help="snapshot month YYYY-MM (default: previous month)")
    parser.add_argument("--conditions", default="config/conditions_top100.json", type=Path)
    parser.add_argument("--out", type=Path, help="default data/snapshots/<month>")
    parser.add_argument("--raw", default="data/raw", type=Path, help="resume cache (gitignored)")


def valid_month(value: str) -> str:
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", value):
        raise ValueError(f"not YYYY-MM: {value}")
    return value


def finish_args(args):
    args.out = args.out or Path("data/snapshots") / args.month
    return args


def write_outputs(folder: Path, snapshot_id: str, name: str, columns: list[str],
                  rows: list[dict], manifest: dict, requests: list[dict]) -> Path:
    """Write <folder>/<name>.csv and <name>.manifest.json."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    csv_path = folder / f"{name}.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    manifest = {
        "snapshot_id": snapshot_id,
        "generated_at": utcnow(),
        **manifest,
        "output": {"file": csv_path.name, "rows": len(rows),
                   "sha256": sha256_bytes(csv_path.read_bytes())},
        "requests": [{k: r[k] for k in ("url", "retrieved_at", "sha256", "bytes")}
                     for r in requests],
    }
    (folder / f"{name}.manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return csv_path


def file_record(path: Path) -> dict:
    return {"file": Path(path).name, "sha256": sha256_bytes(Path(path).read_bytes())}
