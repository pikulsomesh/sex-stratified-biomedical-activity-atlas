#!/usr/bin/env python3
"""Check the paper searches against MeSH indexing in PubMed.

For each condition with a MeSH identifier this counts (a) records indexed to the
heading, (b) records matching the atlas's text terms, and their overlap, and
(c) records carrying the Female and Male check tags. Writes pubmed.csv,
pubmed_checks.csv (shares per condition) and mesh_terms.csv (entry terms to
review as synonyms; nothing is added to the searches automatically).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import atlas_common as common

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
MESH = "https://id.nlm.nih.gov/mesh/lookup"
SOURCE = "pubmed"
TOOL = "biomedical-activity-atlas"  # NCBI also asks for an email; none is sent
LICENSE_NOTE = ("Counts from PubMed (US National Library of Medicine) and terms from MeSH. "
                "NLM and NCBI reuse terms were not read; confirm before publishing.")
AUTOMATED_FROM = 2022  # all MEDLINE journals indexed automatically since April 2022
HUMANS = '"humans"[mh]'
FEMALE = '"female"[mh]'
MALE = '"male"[mh]'
SEX_HEADINGS = '("sex factors"[mh] OR "sex characteristics"[mh])'
COLUMNS = ["condition_id", "snapshot_id", "source", "query_variant", "period", "count",
           "window_start", "window_end", "mesh_id", "mesh_label", "mesh_match", "source_url"]
CHECK_COLUMNS = ["condition_id", "snapshot_id", "period", "sex_basis",
                 "tags_forced_by_anatomy", "human_records", "female_tag_share",
                 "male_tag_share", "both_tag_share", "no_tag_share", "text_recall_of_mesh",
                 "text_precision_vs_mesh", "mesh_match", "source_url"]
TERM_COLUMNS = ["condition_id", "snapshot_id", "mesh_id", "mesh_match", "mesh_label",
                "entry_term", "already_searched", "source_url"]


def periods(from_year: int, to_year: int) -> list[tuple[str, int, int]]:
    out = [("all", from_year, to_year)]
    if from_year < AUTOMATED_FROM <= to_year:
        out += [("before_automated_indexing", from_year, AUTOMATED_FROM - 1),
                ("automated_indexing", AUTOMATED_FROM, to_year)]
    return out


def title_abstract(term: str) -> str:
    """Adjacency search for phrases: PubMed can split a quoted phrase that is not
    in its phrase index, which would widen the search."""
    return f'"{term}"[tiab:~0]' if " " in term else f'"{term}"[tiab]'


def text_query(condition: dict) -> str:
    """The atlas's text terms in PubMed syntax, look-alikes removed from broad ones."""
    lists = common.lists_for(condition)
    excluded = lists.get("openalex_exclude", [])
    broad = {t.lower() for t in lists.get("openalex_broad", [])} if excluded else set()
    terms = common.condition_terms(condition)
    plain = " OR ".join(title_abstract(t) for t in terms if t.lower() not in broad)
    narrowed = " OR ".join(title_abstract(t) for t in terms if t.lower() in broad)
    if not narrowed:
        return plain
    removed = " OR ".join(title_abstract(common.clean_term(t)) for t in excluded)
    return " OR ".join(p for p in (plain, f"(({narrowed}) NOT ({removed}))") if p)


def queries(condition: dict, label: str, period: str) -> dict[str, str]:
    heading = f'"{label}"[mh]'
    human = f"{heading} AND {HUMANS}"
    out = {"humans": human,
           "female_tag": f"{human} AND {FEMALE}",
           "male_tag": f"{human} AND {MALE}",
           "female_and_male_tags": f"{human} AND {FEMALE} AND {MALE}"}
    if period == "all":
        text = text_query(condition)
        out.update({
            "mesh": f"{heading} AND medline[sb]",
            "text": f"({text})",
            "text_medline": f"({text}) AND medline[sb]",
            "text_and_mesh": f"({text}) AND {heading} AND medline[sb]",
            "sex_headings": f"{human} AND {SEX_HEADINGS}",
        })
    return out


def esearch_url(term: str, first: int, last: int, key: str | None) -> str:
    params = {"db": "pubmed", "term": term, "rettype": "count", "retmode": "json",
              "datetype": "pdat", "mindate": f"{first}/01/01", "maxdate": f"{last}/12/31",
              "tool": TOOL}
    if key:
        params["api_key"] = key
    return common.build_url(EUTILS, params)


def share(part, whole) -> str:
    return f"{part / whole:.4f}" if whole else ""


def checks(condition, snapshot_id, period, counts, url) -> dict:
    humans = counts["humans"]
    female, male, both = (counts["female_tag"], counts["male_tag"],
                          counts["female_and_male_tags"])
    return {
        "condition_id": condition["id"], "snapshot_id": snapshot_id, "period": period,
        "sex_basis": condition.get("sex_basis", ""),
        # NLM applies the tag even when the subject is inherently male or female.
        "tags_forced_by_anatomy": str(condition.get("sex_basis") == "anatomical").lower(),
        "human_records": humans,
        "female_tag_share": share(female, humans), "male_tag_share": share(male, humans),
        "both_tag_share": share(both, humans),
        "no_tag_share": share(max(humans - female - male + both, 0), humans),
        "text_recall_of_mesh": share(counts.get("text_and_mesh", 0), counts.get("mesh", 0)),
        "text_precision_vs_mesh": share(counts.get("text_and_mesh", 0),
                                        counts.get("text_medline", 0)),
        "mesh_match": condition.get("mesh_match", ""), "source_url": url,
    }


def collect(condition, client, args, key):
    cid, mesh_id = condition["id"], condition["mesh_id"]
    label_url = common.build_url(f"{MESH}/label", {"resource": mesh_id})
    labels, _ = client.get_json(label_url)
    if not labels:
        raise common.FetchError(f"no MeSH label for {mesh_id}")
    label = labels[0]
    details_url = common.build_url(f"{MESH}/details",
                                   {"descriptor": mesh_id, "includes": "terms"})
    details, _ = client.get_json(details_url)
    searched = {t.lower() for t in common.condition_terms(condition)}
    terms = [{"condition_id": cid, "snapshot_id": args.month, "mesh_id": mesh_id,
              "mesh_match": condition.get("mesh_match", ""), "mesh_label": label,
              "entry_term": t["label"],
              "already_searched": str(common.clean_term(t["label"]).lower() in searched).lower(),
              "source_url": details_url}
             for t in details.get("terms", [])]
    rows, check_rows = [], []
    for period, first, last in periods(args.from_year, args.to_year):
        counts, urls = {}, {}
        for variant, term in queries(condition, label, period).items():
            data, record = client.get_json(esearch_url(term, first, last, key))
            result = data.get("esearchresult", {})
            if "count" not in result:
                raise common.FetchError(f"PubMed reply has no count: {str(data)[:200]}")
            counts[variant], urls[variant] = int(result["count"]), record["url"]
            rows.append({"condition_id": cid, "snapshot_id": args.month, "source": SOURCE,
                         "query_variant": variant, "period": period,
                         "count": counts[variant], "window_start": f"{first}-01-01",
                         "window_end": f"{last}-12-31", "mesh_id": mesh_id,
                         "mesh_label": label, "mesh_match": condition.get("mesh_match", ""),
                         "source_url": record["url"]})
        check_rows.append(checks(condition, args.month, period, counts, urls["humans"]))
    return rows, check_rows, terms


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    common.add_snapshot_args(parser)
    parser.add_argument("--from-year", type=int, default=2000)
    parser.add_argument("--to-year", type=int, help="default: year of --month")
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--limit", type=int)
    args = common.finish_args(parser.parse_args(argv))
    args.to_year = args.to_year or int(args.month[:4])
    return args


def main(argv=None, transport=common.urllib_transport, sleep=None) -> int:
    args = parse_args(argv)
    key = common.read_env("NCBI_API_KEY")  # optional: 10 requests/s instead of 3
    conditions = common.load_conditions(args.conditions, args.offset, args.limit)
    options = {"sleep": sleep} if sleep else {}
    client = common.Client(cache_dir=args.raw / args.month / SOURCE,
                           min_interval=0.12 if key else 0.4, transport=transport, **options)
    rows, check_rows, terms, failed = [], [], [], {}
    unmapped = [c["id"] for c in conditions if not c.get("mesh_id")]
    for condition in conditions:
        if not condition.get("mesh_id"):
            continue
        try:
            new = collect(condition, client, args, key)
        except common.FetchError as err:
            if err.status in (0, 401, 403):
                raise
            failed[condition["id"]] = str(err)
            continue
        rows += new[0]
        check_rows += new[1]
        terms += new[2]
    manifest = {
        "source": SOURCE, "license_note": LICENSE_NOTE, "keyed": bool(key),
        "complete": not failed, "conditions_failed": failed,
        "conditions_without_mesh_id": unmapped,
        "window": {"from_year": args.from_year, "to_year": args.to_year},
        "inputs": [common.file_record(args.conditions)],
        "count_notes": [
            "Check tags describe the sex of study subjects, not whether results were "
            "analysed by sex. Restricted here to records also indexed Humans.",
            "Indexing is automated for recent years; compare the two periods.",
            "Recall and precision are agreement with MeSH indexing, which is not ground truth.",
            "Read mesh_match: a heading that is broader or narrower than the condition "
            "distorts recall and precision.",
        ],
    }
    for name, columns, data in ((SOURCE, COLUMNS, rows),
                                (f"{SOURCE}_checks", CHECK_COLUMNS, check_rows),
                                ("mesh_terms", TERM_COLUMNS, terms)):
        common.write_outputs(args.out, args.month, name, columns, data, manifest,
                             client.requests)
    print(f"pubmed: {len(rows)} rows, {len(failed)} failed, {len(unmapped)} without MeSH id")
    return 2 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
