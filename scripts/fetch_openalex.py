#!/usr/bin/env python3
"""Collect OpenAlex work counts per condition.

full         yearly series, open-access split, affiliation countries, topics and
             sex-term sensitivity counts over --from-year..--to-year
incremental  counts for works published in one month (plus optional look-back)
sensitivity  extra counts that test the search terms (run on a different day from
             "full": both together exceed the free daily budget)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import atlas_common as common

BASE = "https://api.openalex.org/works"
SOURCE = "openalex"
LICENSE_NOTE = ("OpenAlex data is released under CC0 1.0; attribution is welcome, not "
                "required (help.openalex.org, \"How is OpenAlex open\", checked 2026-12-30).")
SEARCH_COST_USD = 0.001
MAX_QUERY_CHARS = 1400  # the API rejects search strings over 1,500 characters

SEX_QUERIES = {
    "female_terms": "(women OR woman OR female OR females OR girls)",
    "male_terms": "(men OR man OR male OR males OR boys)",
    "sex_analysis_terms": ('("sex difference" OR "sex differences" OR "gender difference" OR '
                           '"gender differences" OR "sex-specific" OR "sex-stratified" OR '
                           '"sex-disaggregated" OR "sex factors" OR "sex characteristics" OR '
                           '"sex distribution" OR "sex ratio")'),
    "any_sex_word": ("(sex OR sexes OR gender OR genders OR female OR females OR male OR "
                     "males OR woman OR women OR man OR men OR girls OR boys)"),
    "sexes_together": '("women men"~8 OR "female male"~8 OR "females males"~8)',
}
VARIANTS = {
    "condition_only": [],
    "female_terms": ["female_terms"],
    "male_terms": ["male_terms"],
    "female_and_male_terms": ["female_terms", "male_terms"],
    "sex_analysis_terms": ["sex_analysis_terms"],
}
# name_only drops synonyms and added wordings, to show what they contribute.
SENSITIVITY_VARIANTS = {
    "name_only": [],
    "condition_only": [],
    "any_sex_word": ["any_sex_word"],
    "sexes_together": ["sexes_together"],
}
COLUMNS = ["condition_id", "snapshot_id", "source", "query_variant", "metric", "key",
           "key_label", "count", "window_start", "window_end", "source_url"]


def build_query(condition: dict, variant: str) -> tuple[str, list[str]]:
    if variant == "name_only":
        terms = common.condition_terms({"name": condition["name"]}, expand=False)
    else:
        terms = common.condition_terms(condition)
    names = {**VARIANTS, **SENSITIVITY_VARIANTS}[variant]
    extra = "".join(f" AND {SEX_QUERIES[name]}" for name in names)
    # OpenAlex cannot mask a phrase: broad terms are searched as (broad NOT look-alikes),
    # specific ones as they are.
    lists = common.lists_for(condition) if variant != "name_only" else {}
    excluded = [common.clean_term(t) for t in lists.get("openalex_exclude", [])]
    broad = {t.lower() for t in lists.get("openalex_broad", [])} if excluded else set()

    # Every variant of a condition must search the same terms, so the length limit
    # is applied with the longest suffix of any variant, not with this variant's own.
    longest = max(("".join(f" AND {SEX_QUERIES[n]}" for n in suffix)
                   for suffix in [*VARIANTS.values(), *SENSITIVITY_VARIANTS.values()]), key=len)

    def assemble(chosen, extra=extra):
        plain = [t for t in chosen if t.lower() not in broad]
        narrowed = [t for t in chosen if t.lower() in broad]
        parts = [any_of(plain)] if plain else []
        if narrowed:
            parts.append(f"(({any_of(narrowed)}) NOT ({any_of(excluded)}))")
        return "(" + " OR ".join(parts) + ")" + extra

    used = []
    for term in terms:
        if used and len(assemble([*used, term], longest)) > MAX_QUERY_CHARS:
            break
        used.append(term)
    return assemble(used), used


def any_of(terms: list[str]) -> str:
    return " OR ".join(f'"{t}"' for t in terms)


def year_filter(condition: dict, base: str) -> str:
    extra = common.lists_for(condition).get("openalex_filter")
    return f"{base},{extra}" if extra else base


def query_url(search: str, filters: str, group_by: str | None, cursor: str | None = None) -> str:
    params = {"search.title_and_abstract": search, "filter": filters}
    if group_by:
        params.update({"group_by": group_by, "per_page": 200})
    else:
        params.update({"per_page": 1, "select": "id"})
    if cursor:
        params["cursor"] = cursor
    return common.build_url(BASE, params)


def normalise_key(metric: str, key) -> str:
    text = str(key).rstrip("/").rsplit("/", 1)[-1]
    if metric == "open_access":
        return {"1": "true", "0": "false", "True": "true", "False": "false"}.get(text, text)
    if metric == "country":
        return "unknown" if text.lower() in ("unknown", "null", "-111") else text.upper()
    return "unknown" if text == "-111" else text


class Collector:
    def __init__(self, client: common.Client, snapshot_id: str, can_page: bool):
        self.client = client
        self.snapshot_id = snapshot_id
        self.can_page = can_page  # cursor pages after the first need a key
        self.truncated: list[dict] = []

    def row(self, cid, variant, metric, key, label, count, window, url) -> dict:
        return {"condition_id": cid, "snapshot_id": self.snapshot_id, "source": SOURCE,
                "query_variant": variant, "metric": metric, "key": key, "key_label": label,
                "count": count, "window_start": window[0], "window_end": window[1],
                "source_url": url}

    def grouped(self, cid, variant, search, filters, metric, group_by, window):
        """Return (total_works, rows) for one group_by, following cursors for countries."""
        rows, total, cursor = [], None, "*" if metric == "country" and self.can_page else None
        while True:
            url = query_url(search, filters, group_by, cursor)
            data, record = self.client.get_json(url)
            total = data["meta"]["count"] if total is None else total
            groups = data.get("group_by") or []
            for group in groups:
                rows.append(self.row(cid, variant, metric, normalise_key(metric, group["key"]),
                                     group.get("key_display_name", ""), group["count"], window,
                                     record["url"]))
            next_cursor = data["meta"].get("next_cursor")
            if cursor and next_cursor and len(groups) >= 200:
                cursor = next_cursor
                continue
            if len(groups) >= 200 and not cursor:
                self.truncated.append({"condition_id": cid, "query_variant": variant,
                                       "metric": metric, "kept": len(groups)})
            return total, rows, record["url"]

    def full(self, condition: dict, from_year: int, to_year: int) -> list[dict]:
        cid, rows = condition["id"], []
        window = (f"{from_year}-01-01", f"{to_year}-12-31")
        filters = year_filter(condition, f"publication_year:{from_year}-{to_year}")
        for variant in VARIANTS:
            search, _ = build_query(condition, variant)
            total, year_rows, url = self.grouped(
                cid, variant, search, filters, "year", "publication_year", window)
            rows.append(self.row(cid, variant, "total", "all", "", total, window, url))
            rows.extend(sorted(year_rows, key=lambda r: r["key"]))
            if variant != "condition_only":
                continue
            for metric, group_by in (("open_access", "open_access.is_oa"),
                                     ("country", "authorships.countries:include_unknown"),
                                     ("topic", "topics.id")):
                rows.extend(self.grouped(cid, variant, search, filters, metric, group_by, window)[1])
        return rows

    def sensitivity(self, condition: dict, from_year: int, to_year: int) -> list[dict]:
        cid, rows = condition["id"], []
        window = (f"{from_year}-01-01", f"{to_year}-12-31")
        for variant in SENSITIVITY_VARIANTS:
            search, _ = build_query(condition, variant)
            data, record = self.client.get_json(
                query_url(search, year_filter(
                    condition, f"publication_year:{from_year}-{to_year}"), None))
            rows.append(self.row(cid, variant, "total", "all", "", data["meta"]["count"],
                                 window, record["url"]))
        return rows

    def incremental(self, condition: dict, month: str, lookback: int) -> list[dict]:
        cid, rows = condition["id"], []
        for label, first, last in common.month_window(month, lookback):
            filters = year_filter(
                condition, f"from_publication_date:{first},to_publication_date:{last}")
            for variant in VARIANTS:
                search, _ = build_query(condition, variant)
                if variant == "condition_only":
                    total, oa_rows, url = self.grouped(
                        cid, variant, search, filters, "open_access", "open_access.is_oa",
                        (first, last))
                    rows.extend(oa_rows)
                else:
                    data, record = self.client.get_json(query_url(search, filters, None))
                    total, url = data["meta"]["count"], record["url"]
                rows.append(self.row(cid, variant, "month_total", label, "", total,
                                     (first, last), url))
        return rows


def collect(conditions, client, snapshot_id, args, can_page):
    collector = Collector(client, snapshot_id, can_page)
    rows, done, failed, stopped = [], [], {}, None
    for condition in conditions:
        try:
            if args.mode == "full":
                new = collector.full(condition, args.from_year, args.to_year)
            elif args.mode == "sensitivity":
                new = collector.sensitivity(condition, args.from_year, args.to_year)
            else:
                new = collector.incremental(condition, args.month, args.lookback)
        except common.BudgetExhausted as err:
            stopped = str(err)
            break
        except common.FetchError as err:
            if err.status in (0, 401, 403):  # unreachable or refused: every call would fail
                raise
            failed[condition["id"]] = str(err)
            continue
        rows.extend(new)
        done.append(condition["id"])
    pending = [c["id"] for c in conditions if c["id"] not in done and c["id"] not in failed]
    return rows, done, failed, pending, stopped, collector.truncated


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    common.add_snapshot_args(parser)
    parser.add_argument("--mode", choices=["full", "incremental", "sensitivity"],
                        default="full")
    parser.add_argument("--from-year", type=int, default=2000)
    parser.add_argument("--to-year", type=int, help="default: year of --month")
    parser.add_argument("--lookback", type=int, default=1, help="months, ending at --month")
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--limit", type=int, help="conditions in this page")
    parser.add_argument("--max-cost-usd", type=float,
                        help="stop before spending more (default 1.00 with a key, 0.10 without)")
    parser.add_argument("--allow-unkeyed", action="store_true",
                        help="small test run without a key")
    args = common.finish_args(parser.parse_args(argv))
    args.to_year = args.to_year or int(args.month[:4])
    return args


def main(argv=None, transport=common.urllib_transport, sleep=None) -> int:
    args = parse_args(argv)
    key = common.read_env("OPENALEX_API_KEY")
    if not key and not args.allow_unkeyed:
        print("openalex: skipped, OPENALEX_API_KEY is not set", file=sys.stderr)
        return 3
    budget = args.max_cost_usd if args.max_cost_usd is not None else (1.0 if key else 0.10)
    conditions = common.load_conditions(args.conditions, args.offset, args.limit)
    options = {"sleep": sleep} if sleep else {}
    client = common.Client(
        cache_dir=args.raw / args.month / SOURCE,
        headers={"Authorization": f"Bearer {key}"} if key else {},
        min_interval=0.6 if key else 1.1,  # multi-operator searches: 2/s with a key, 1/s without
        transport=transport, max_requests=int(budget / SEARCH_COST_USD + 1e-9), **options)
    if not key:
        print("OPENALEX_API_KEY is not set: unkeyed budget is small and may stop early.",
              file=sys.stderr)
    rows, done, failed, pending, stopped, truncated = collect(
        conditions, client, args.month, args, bool(key))
    name = SOURCE if args.mode == "full" else f"{SOURCE}_{args.mode}"
    window = ({"month": args.month, "lookback": args.lookback} if args.mode == "incremental"
              else {"from_year": args.from_year, "to_year": args.to_year})
    variants = SENSITIVITY_VARIANTS if args.mode == "sensitivity" else VARIANTS
    manifest = {
        "source": SOURCE, "mode": args.mode, "window": window, "license_note": LICENSE_NOTE,
        "keyed": bool(key), "complete": not pending and not failed, "stopped_reason": stopped,
        "conditions_done": len(done), "conditions_failed": failed, "conditions_pending": pending,
        "truncated_groups": truncated, "inputs": [common.file_record(args.conditions)],
        "queries": {c["id"]: {v: build_query(c, v)[0] for v in variants} for c in conditions},
        "count_notes": ["Counts are works whose title or abstract matches the query (stemmed).",
                        "A sex word shows that sex was mentioned, not that it was analysed.",
                        "One work can match several conditions: do not add across conditions.",
                        "Country and topic counts are full counts; one work can count twice.",
                        "Recent months are undercounted while indexing catches up.",
                        "Works dated only to a year carry 1 January as publication date."],
    }
    path = common.write_outputs(args.out, args.month, name, COLUMNS, rows, manifest,
                                client.requests)
    print(f"{path}: {len(rows)} rows, {len(done)} conditions done, {len(failed)} failed, "
          f"{len(pending)} pending, {client.sent} requests sent")
    if stopped:
        print(f"stopped: {stopped}. Re-run with the same --month to resume.",
              file=sys.stderr)
    return 0 if not pending and not failed else 2


if __name__ == "__main__":
    sys.exit(main())
