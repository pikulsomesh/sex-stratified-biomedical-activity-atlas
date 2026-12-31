#!/usr/bin/env python3
"""Turn one month's collector output into the committed aggregate tables.

Writes data/snapshots/<month>/ (CSV tables, source manifests, snapshot.json) and
data/snapshots/latest/ (JSON slices for the dashboard). A value is left empty,
never zero, when its source was not collected.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import shutil
import urllib.parse
from pathlib import Path

import pipeline_common as pc

SOURCE_HOME = {
    "openalex": "https://api.openalex.org/works",
    "fda": "https://api.fda.gov/drug/label.json",
    "ema": "https://www.ema.europa.eu/en/documents/report/medicines-output-medicines_json-report_en.json",
    "nih": "https://api.reporter.nih.gov/v2/projects/search",
    "ukri": "https://gtr.ukri.org/find-research-and-innovation/bulk-download",
    "cordis": "https://cordis.europa.eu/data/",
    "wellcome": "https://registry.threesixtygiving.org/data.json",
    "gates": "https://www.gatesfoundation.org/about/committed-grants",
    "360giving": "https://registry.threesixtygiving.org/data.json",
}
SOURCE_DIMENSION = {"openalex": "papers", "fda": "approvals", "ema": "approvals",
                    **{s: "grants" for s in pc.GRANT_SOURCES}}
SUMMARY_COLUMNS = [
    "snapshot_id", "condition_id", "condition_name", "category", "is_cancer", "sex_bucket",
    "sex_basis", "mondo_id", "mesh_id",
    "papers_total", "papers_female_terms", "papers_male_terms", "papers_female_and_male_terms",
    "papers_no_sex_terms", "papers_sex_analysis_terms", "papers_open_access",
    "fda_applications", "fda_female", "fda_male", "fda_both", "fda_none", "fda_ingredients",
    "ema_medicines", "ema_female", "ema_male", "ema_both", "ema_none", "ema_ingredients",
    "grants_count", "grants_female", "grants_male", "grants_both", "grants_none",
    "grants_count_strict",
    "nih_fiscal_year", "nih_awarded_usd", "commitment_usd",
    "grants_count_apart", "commitment_usd_apart",
    "source_url_papers", "source_url_fda", "source_url_ema", "source_url_grants", "source_url",
]
PAPER_YEAR_COLUMNS = ["snapshot_id", "condition_id", "year", "query_variant", "count", "source_url"]
APPROVAL_YEAR_COLUMNS = ["snapshot_id", "condition_id", "jurisdiction", "year",
                         "record_sex_bucket", "count", "source_url"]
GRANT_YEAR_COLUMNS = ["snapshot_id", "condition_id", "source", "funder_type", "year",
                      "record_sex_bucket", "grant_count", "grant_count_strict", "annual_awarded_usd",
                      "commitment_usd", "source_url"]
COUNTRY_COLUMNS = ["snapshot_id", "condition_id", "dimension", "country", "count", "source_url"]
TOPIC_COLUMNS = ["snapshot_id", "condition_id", "topic_id", "topic_name", "count", "source_url"]
COVERAGE_COLUMNS = ["snapshot_id", "dimension", "source", "metric", "numerator", "denominator",
                    "percent", "source_url"]
SOURCE_COLUMNS = ["snapshot_id", "source", "dimension", "status", "records", "retrieved_at",
                  "license", "source_url"]


def source_status(folder: Path, name: str) -> dict:
    manifest = pc.read_json(folder / f"{name}.manifest.json")
    if not manifest:
        return {"status": "not_collected", "records": "", "retrieved_at": "", "license": "",
                "manifest": {}}
    csv_path = folder / f"{name}.csv"
    if manifest.get("status") == "failed" or not csv_path.is_file():
        status, records = "failed", ""
    else:
        status = "partial" if manifest.get("complete") is False else "collected"
        records = len(pc.read_csv(csv_path))
    license_value = manifest.get("license_note") or manifest.get("license") or ""
    if isinstance(license_value, dict):
        license_value = license_value.get("license", "")
    return {"status": status, "records": records,
            "retrieved_at": manifest.get("generated_at", ""), "license": license_value,
            "manifest": manifest}


def fda_query_url(manifest: dict, condition_id: str) -> str:
    query = manifest.get("queries", {}).get(condition_id)
    if not query:
        return SOURCE_HOME["fda"]
    return f"{SOURCE_HOME['fda']}?{urllib.parse.urlencode({'search': query})}"


class Papers:
    """Index of the OpenAlex table by condition."""

    def __init__(self, rows: list[dict]):
        self.total: dict = {}
        self.url: dict = {}
        self.years: list[dict] = []
        self.countries: list[dict] = []
        self.topics = collections.defaultdict(list)
        self.open_access: dict = {}
        for row in rows:
            cid, variant, metric = row["condition_id"], row["query_variant"], row["metric"]
            if metric == "total":
                self.total[cid, variant] = int(row["count"])
                if variant == "condition_only":
                    self.url[cid] = row["source_url"]
            elif metric == "year":
                self.years.append({**row, "year": row["key"]})
            elif metric == "country" and variant == "condition_only":
                self.countries.append(row)
            elif metric == "topic" and variant == "condition_only":
                self.topics[cid].append(row)
            elif metric == "open_access" and row["key"] == "true":
                self.open_access[cid] = int(row["count"])

    def summary(self, cid: str) -> dict:
        total = self.total.get((cid, "condition_only"))
        if total is None:
            return {}
        female = self.total.get((cid, "female_terms"))
        male = self.total.get((cid, "male_terms"))
        both = self.total.get((cid, "female_and_male_terms"))
        out = {"papers_total": total, "papers_female_terms": female, "papers_male_terms": male,
               "papers_female_and_male_terms": both,
               "papers_sex_analysis_terms": self.total.get((cid, "sex_analysis_terms")),
               "papers_open_access": self.open_access.get(cid, 0),
               "source_url_papers": self.url.get(cid, SOURCE_HOME["openalex"])}
        if None not in (female, male, both):
            out["papers_no_sex_terms"] = max(total - female - male + both, 0)
        return out


def approval_summary(rows, prefix: str) -> dict:
    products: dict = {}
    for row in rows:
        products[row["product_id"]] = row["record_sex_bucket"]
    counts = collections.Counter(products.values())
    total_key = "fda_applications" if prefix == "fda" else "ema_medicines"
    active = {name for row in rows for name in (row.get("ingredients") or "").split("; ") if name}
    return {total_key: len(products), f"{prefix}_ingredients": len(active),
            **{f"{prefix}_{pc.BUCKET_SHORT[b]}": counts.get(b, 0) for b in pc.BUCKETS}}


def one_bucket_per_grant(rows: list[dict]) -> None:
    """A grant with several award-years or recipients gets one sex group (in place)."""
    female, male, both, none = pc.BUCKETS[0], pc.BUCKETS[1], pc.BUCKETS[2], pc.BUCKETS[3]
    seen = collections.defaultdict(set)
    for row in rows:
        if row["grant_key"]:
            seen[row["source"], row["grant_key"]].add(row["record_sex_bucket"])
    for row in rows:
        found = seen.get((row["source"], row["grant_key"]))
        if not found:
            continue
        if both in found or {female, male} <= found:
            row["record_sex_bucket"] = both
        else:
            row["record_sex_bucket"] = next((b for b in (female, male) if b in found), none)


def amount_sum(rows, column: str):
    """Blank, not zero, when no row carries this kind of amount."""
    values = [pc.number(r[column]) for r in rows if r[column] not in ("", None)]
    return round(sum(values)) if values else ""


def grant_groups(rows):
    """Collapse award-years into grants: {(source, key): [rows]}; aggregates stay apart."""
    groups = collections.defaultdict(list)
    for index, row in enumerate(rows):
        groups[row["source"], row["grant_key"] or f"row-{index}"].append(row)
    return groups


def count_grants(rows) -> int:
    total = 0
    for (_, key), members in grant_groups(rows).items():
        total += sum(int(pc.number(m["grant_count"])) for m in members) \
            if key.startswith("row-") else 1
    return total


def count_strict(rows):
    """Grants that pass the stricter rule in any of their years; blank when some row was
    collected without the rule, so a partial figure is never shown."""
    if any(str(r.get("strict_count", "")) == "" for r in rows):
        return ""
    total = 0
    for (_, key), members in grant_groups(rows).items():
        values = [int(pc.number(m["strict_count"])) for m in members]
        total += sum(values) if key.startswith("row-") else int(any(values))
    return total


def grant_summary(rows, nih_year: str) -> dict:
    by_bucket = {b: count_grants([r for r in rows if r["record_sex_bucket"] == b])
                 for b in pc.BUCKETS}
    nih = [r for r in rows if r["source"] == "nih" and r["year"] == nih_year]
    other = [r for r in rows if r["source"] != "nih"]
    return {"grants_count": count_grants(rows),
            "grants_count_strict": count_strict(rows),
            **{f"grants_{pc.BUCKET_SHORT[b]}": v for b, v in by_bucket.items()},
            "nih_fiscal_year": nih_year,
            "nih_awarded_usd": amount_sum(nih, "annual_awarded_usd"),
            "commitment_usd": amount_sum(other, "commitment_usd")}


def last_complete_us_fiscal_year(month: str) -> str:
    """The US fiscal year ends on 30 September."""
    year, mon = int(month[:4]), int(month[5:7])
    return str(year if mon >= 9 else year - 1)


def group_count(rows, keys, value=lambda members: len(members)):
    groups = collections.defaultdict(list)
    for row in rows:
        groups[tuple(row[k] for k in keys)].append(row)
    return [(dict(zip(keys, key)), value(members), members)
            for key, members in sorted(groups.items())]


def build(month: str, rows_folder: Path, normalized: Path, root: Path) -> Path:
    conditions = pc.load_conditions(root)
    status = {name: source_status(rows_folder, name) for name in pc.ALL_SOURCES}
    usable = {n for n, s in status.items() if s["status"] in ("collected", "partial")}
    if not usable:
        raise SystemExit(f"no usable source output in {rows_folder}")
    openalex_rows = pc.read_csv(rows_folder / "openalex.csv") if "openalex" in usable else []
    papers = Papers(openalex_rows)
    approvals = pc.read_csv(normalized / "approvals.csv")
    all_grants = pc.read_csv(normalized / "grants.csv")
    one_bucket_per_grant(all_grants)
    grants = [r for r in all_grants if not pc.apart(r)]
    set_apart = collections.defaultdict(list)
    for row in all_grants:
        if pc.apart(row):
            set_apart[row["condition_id"]].append(row)
    by_condition = collections.defaultdict(list)
    for row in approvals:
        by_condition[row["condition_id"], row["source"]].append(row)
    grants_by = collections.defaultdict(list)
    for row in grants:
        grants_by[row["condition_id"]].append(row)
    grant_sources = [s for s in pc.GRANT_SOURCES if s in usable]
    nih_year = last_complete_us_fiscal_year(month) if "nih" in usable else ""
    done = {"fda": set(status["fda"]["manifest"].get("coverage", {}).get("rows_per_condition", {})),
            "ema": set(status["ema"]["manifest"].get("coverage", {}).get("rows_per_condition", {}))}
    manifest_ref = f"data/snapshots/{month}/manifests/"

    def approval_url(source, cid):
        return fda_query_url(status["fda"]["manifest"], cid) if source == "fda" \
            else SOURCE_HOME["ema"]

    summary = []
    for c in conditions:
        cid = c["id"]
        row = {"snapshot_id": month, "condition_id": cid, "condition_name": c["name"],
               "category": c["category"], "is_cancer": str(bool(c["is_cancer"])).lower(),
               "sex_bucket": c["sex_bucket"], "sex_basis": c["sex_basis"],
               "mondo_id": c.get("mondo_id") or "", "mesh_id": c.get("mesh_id") or "",
               "source_url": manifest_ref}
        row.update(papers.summary(cid))
        for source in ("fda", "ema"):
            members = by_condition.get((cid, source), [])
            if source in usable and (members or cid in done[source]):
                row.update(approval_summary(members, source))
                row[f"source_url_{source}"] = approval_url(source, cid)
        if grant_sources:
            row.update(grant_summary(grants_by.get(cid, []), nih_year))
            if cid in set_apart:
                row["grants_count_apart"] = count_grants(set_apart[cid])
                row["commitment_usd_apart"] = amount_sum(set_apart[cid], "commitment_usd")
            row["source_url_grants"] = manifest_ref
        summary.append(row)

    paper_years = [{**{k: r[k] for k in ("condition_id", "query_variant", "count", "source_url")},
                    "snapshot_id": month, "year": r["year"]} for r in papers.years]
    approval_years = [
        {**key, "snapshot_id": month, "count": count,
         "source_url": approval_url(members[0]["source"], key["condition_id"])}
        for key, count, members in group_count(
            approvals, ["condition_id", "jurisdiction", "year", "record_sex_bucket"],
            lambda m: len({r["product_id"] for r in m}))]
    grant_years = []
    for key, count, members in group_count(
            grants, ["condition_id", "source", "funder_type", "year", "record_sex_bucket"],
            count_grants):
        grant_years.append({
            **key, "snapshot_id": month, "grant_count": count,
            "grant_count_strict": count_strict(members),
            "annual_awarded_usd": amount_sum(members, "annual_awarded_usd"),
            "commitment_usd": amount_sum(members, "commitment_usd"),
            "source_url": SOURCE_HOME[key["source"]]})

    countries = [{"snapshot_id": month, "condition_id": r["condition_id"],
                  "dimension": "paper_affiliation", "country": r["key"], "count": r["count"],
                  "source_url": r["source_url"]} for r in papers.countries]
    for dimension, field in (("grant_recipient", "recipient_country"),
                             ("grant_funder", "funder_country")):
        placed = [{**r, field: r[field] or "unknown"} for r in grants]
        for key, count, members in group_count(placed, ["condition_id", field], count_grants):
            # One source: its manifest holds the queries. Several: the folder of manifests.
            found = {m["source"] for m in members}
            link = manifest_ref + (f"{found.pop()}.manifest.json" if len(found) == 1 else "")
            countries.append({"snapshot_id": month, "condition_id": key["condition_id"],
                              "dimension": dimension, "country": key[field],
                              "count": count, "source_url": link})
    topics = []
    for cid, members in sorted(papers.topics.items()):
        for r in sorted(members, key=lambda r: -int(r["count"]))[:10]:
            topics.append({"snapshot_id": month, "condition_id": cid, "topic_id": r["key"],
                           "topic_name": r["key_label"], "count": r["count"],
                           "source_url": r["source_url"]})

    coverage = []

    def measure(dimension, source, metric, numerator, denominator, url):
        percent = round(100 * numerator / denominator, 1) if denominator else ""
        coverage.append({"snapshot_id": month, "dimension": dimension, "source": source,
                         "metric": metric, "numerator": numerator, "denominator": denominator,
                         "percent": percent, "source_url": url})

    if "openalex" in usable:
        with_sex = [r for r in summary if r.get("papers_no_sex_terms") is not None]
        total = sum(r["papers_total"] for r in with_sex)
        measure("papers", "openalex", "condition-paper pairs with a sex term in title or abstract",
                total - sum(r["papers_no_sex_terms"] for r in with_sex), total,
                SOURCE_HOME["openalex"])
        measure("papers", "openalex", "condition-paper pairs with a sex-analysis phrase",
                sum(r["papers_sex_analysis_terms"] or 0 for r in with_sex), total,
                SOURCE_HOME["openalex"])
        unknown = sum(int(r["count"]) for r in papers.countries if r["key"] == "unknown")
        measure("countries", "openalex", "condition-paper pairs with no affiliation country",
                unknown, sum(v for (_, variant), v in papers.total.items()
                             if variant == "condition_only"), SOURCE_HOME["openalex"])
    fda_cover = status["fda"]["manifest"].get("coverage", {})
    if "fda" in usable and fda_cover:
        measure("approvals", "fda", "NDA and BLA approvals mapped to a listed condition",
                fda_cover["nda_bla_mapped_to_a_condition"],
                fda_cover["nda_bla_with_original_approval"], SOURCE_HOME["fda"])
    ema_cover = status["ema"]["manifest"].get("coverage", {})
    if "ema" in usable and ema_cover:
        measure("approvals", "ema", "human medicines mapped to a listed condition",
                ema_cover["human_mapped_to_a_condition"], ema_cover["human_medicines"],
                SOURCE_HOME["ema"])
    for source in ("fda", "ema"):
        members = {(r["condition_id"], r["product_id"]): r["record_sex_bucket"]
                   for r in approvals if r["source"] == source}
        if source in usable:
            measure("sex", source, "mapped indications that name a sex",
                    sum(v != "unassigned_or_missing" for v in members.values()), len(members),
                    SOURCE_HOME[source])
    for source in grant_sources:
        members = [r for r in all_grants if r["source"] == source]
        awards = [r for r in members if not r["record_type"].startswith("aggregate")]
        url = SOURCE_HOME[source]
        measure("sex", source, "award rows with a sex term in the title or abstract",
                sum(r["record_sex_bucket"] != "unassigned_or_missing" for r in awards),
                len(awards), url)
        measure("countries", source, "grant rows with a recipient country",
                sum(r["recipient_country"] not in ("", "unknown") for r in members),
                len(members), url)
        measure("grants", source, "grant rows with an amount",
                sum(bool(r["annual_awarded_usd"] or r["commitment_usd"]) for r in members),
                len(members), url)

    sources = [{"snapshot_id": month, "source": n, "dimension": SOURCE_DIMENSION[n],
                "status": s["status"], "records": s["records"], "retrieved_at": s["retrieved_at"],
                "license": s["license"], "source_url": SOURCE_HOME[n]}
               for n, s in status.items()]

    out = root / "data" / "snapshots" / month
    if out.exists():
        shutil.rmtree(out)
    tables = {
        "condition_summary": (SUMMARY_COLUMNS, summary),
        "papers_by_year": (PAPER_YEAR_COLUMNS, paper_years),
        "approvals_by_year": (APPROVAL_YEAR_COLUMNS, approval_years),
        "grants_by_year": (GRANT_YEAR_COLUMNS, grant_years),
        "country_counts": (COUNTRY_COLUMNS, countries),
        "topics": (TOPIC_COLUMNS, topics),
        "coverage": (COVERAGE_COLUMNS, coverage),
        "source_rows": (SOURCE_COLUMNS, sources),
    }
    index = {"snapshot_id": month, "tables": {}}
    if os.environ.get("CODE_COMMIT"):
        index["code_commit"] = os.environ["CODE_COMMIT"]
    for name, (columns, rows) in tables.items():
        pc.write_csv(out / f"{name}.csv", columns, rows)
        index["tables"][name] = {
            "rows": len(rows),
            "sha256": hashlib.sha256((out / f"{name}.csv").read_bytes()).hexdigest()}
    (out / "manifests").mkdir()
    for path in sorted(rows_folder.glob("*.manifest.json")):
        shutil.copy(path, out / "manifests" / path.name)
    (out / "snapshot.json").write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    # Rebuilding an older month must not move the dashboard back to it.
    newest = max(p.name for p in out.parent.iterdir() if p.is_dir() and p.name != "latest")
    if month == newest:
        write_latest(out.parent / "latest", month, tables)
    return out


def write_latest(folder: Path, month: str, tables: dict) -> None:
    """Compact JSON for the dashboard: repeated source links are stored once."""
    folder.mkdir(parents=True, exist_ok=True)
    for name, (columns, rows) in tables.items():
        urls: list[str] = []
        position: dict[str, int] = {}
        url_columns = [c for c in columns if c.startswith("source_url")]
        kept = [c for c in columns if c != "snapshot_id"]
        packed = []
        for row in rows:
            values = []
            for column in kept:
                value = row.get(column, "")
                value = "" if value is None else value
                if column in url_columns and value:
                    if value not in position:
                        position[value] = len(urls)
                        urls.append(value)
                    value = position[value]
                elif column in ("count", "grant_count", "grant_count_strict", "annual_awarded_usd",
                                "commitment_usd") \
                        and value != "":
                    value = int(float(value))
                values.append(value)
            packed.append(values)
        payload = {"snapshot_id": month, "columns": kept, "url_columns": url_columns,
                   "urls": urls, "rows": packed}
        (folder / f"{name}.json").write_text(
            json.dumps(payload, separators=(",", ":")) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--month", required=True)
    parser.add_argument("--rows", type=Path, help="collector output folder")
    args = parser.parse_args(argv)
    folder = args.rows or pc.rows_dir(args.month)
    out = build(args.month, folder, folder.parent / "normalized", pc.ROOT)
    print(f"wrote {out.relative_to(pc.ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
