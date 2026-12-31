#!/usr/bin/env python3
"""Set each country's disease burden beside the grant records we found.

Reads data/raw/<month>/rows/: burden_country.csv and the grant collectors' CSVs
and manifests. Writes to data/snapshots/<month>/:

  country_condition.csv          one row per country and condition
  country_condition_funders.csv  the same grants by funder, domestic or international

"No record found" is never written as "not funded": see gov_record_status.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import sys
from pathlib import Path

import pipeline_common as pc
from normalize_and_join import country_index, to_iso2

GRANT_SOURCES = [*pc.GRANT_SOURCES, *pc.COUNTRY_SOURCES]
# World Health Organization (WHO) terms do not clearly allow republishing these values,
# so public tables carry this link and leave the burden and rate columns empty.
BURDEN_PAGE = ("https://www.who.int/data/gho/data/themes/mortality-and-global-health-estimates/"
               "global-health-estimates-leading-causes-of-dalys")

COLUMNS = [
    "snapshot_id", "iso2", "iso3", "country", "condition_id", "condition_name",
    "burden_status", "burden_year", "dalys_thousands", "dalys_thousands_female",
    "dalys_thousands_male", "dalys_per_100k", "rate_measure", "rate_value", "rate_unit",
    "rate_year", "gov_record_status", "gov_sources", "gov_record_years", "gov_grant_count",
    "gov_annual_award_usd", "gov_total_commitment_usd", "intl_grant_count",
    "intl_annual_award_usd", "intl_total_commitment_usd", "intl_funder_count",
    "burden_source_url",
]
FUNDER_COLUMNS = [
    "snapshot_id", "iso3", "condition_id", "relation", "funder_name", "funder_type",
    "funder_country", "source", "grant_count", "annual_award_usd",
    "total_commitment_usd", "record_years", "source_url",
]


def load_grants(rows: Path):
    """(records, status per source). A source is 'ok', 'failed' or 'not_run'."""
    records, status = [], {}
    for source in GRANT_SOURCES:
        path = rows / f"{source}.manifest.json"
        manifest = pc.read_json(path)
        status[source] = "not_run" if not manifest else manifest.get("status", "failed")
        if status[source] == "ok":
            records += [{**r, "source": source} for r in pc.read_csv(rows / f"{source}.csv")]
    return records, status


class Total:
    def __init__(self):
        self.count = 0
        self.ids, self.years, self.urls = set(), set(), []
        self.annual = self.commitment = None

    def add(self, row):
        if row.get("record_type") == "award":
            self.ids.add((row["source"], row.get("grant_id") or row.get("source_record_id")))
        else:
            self.count += int(pc.number(row.get("grant_count")))
        for name, column in (("annual", "annual_award_usd"),
                             ("commitment", "total_commitment_usd")):
            if row.get(column):
                setattr(self, name, (getattr(self, name) or 0) + pc.number(row[column]))
        year = str(row.get("fiscal_year") or "")[:4] or pc.year_of(row.get("award_date"))
        if year:
            self.years.add(year)
        if row.get("source_url"):
            self.urls.append(row["source_url"])

    @property
    def grants(self) -> int:
        return self.count + len(self.ids)

    @property
    def span(self) -> str:
        if not self.years:
            return ""
        low, high = min(self.years), max(self.years)
        return low if low == high else f"{low}-{high}"


def money(value):
    return "" if value is None else round(value, 2)


def build(month: str, burden: list[dict], records: list[dict], source_status: dict,
          registry: dict, countries: dict, conditions: list[dict]):
    index = country_index(countries)
    by_iso3 = {c["alpha3"]: c for c in countries["countries"]}
    values, population = {}, {}
    for row in burden:
        if row["measure"] == "population_thousands":
            if row["sex"] == "both":
                population[row["iso3"]] = pc.number(row["value"])
        else:
            values[(row["iso3"], row["condition_id"], row["measure"], row["sex"])] = row

    domestic = collections.defaultdict(Total)
    abroad = collections.defaultdict(Total)
    funders = collections.defaultdict(Total)
    unmapped: set[str] = set()
    no_recipient = collections.Counter()
    for row in records:
        if pc.apart(row):
            continue
        funder = row.get("funder_country") or ""
        funder = "EU" if funder == "EU" else to_iso2(funder, index, unmapped)
        recipient = to_iso2(row.get("recipient_country"), index, unmapped)
        condition = row["condition_id"]
        head = (row["funder_name"], row["funder_type"], funder, row["source"])
        if row["funder_type"] == "government" and funder not in ("", "EU", "unknown"):
            domestic[(funder, condition)].add(row)
            funders[(funder, condition, "domestic_government", *head)].add(row)
        if recipient in ("", "unknown"):
            no_recipient[row["source"]] += 1
        elif recipient != funder:
            abroad[(recipient, condition)].add(row)
            funders[(recipient, condition, "international", *head)].add(row)

    abroad_names = collections.defaultdict(set)
    for iso2, cid, relation, name, *_ in funders:
        if relation == "international":
            abroad_names[(iso2, cid)].add(name)

    table = []
    # With burden values (private use) keep the countries they cover; otherwise all.
    iso3s = sorted(({key[0] for key in values} & set(by_iso3)) if values else by_iso3)
    for iso3 in iso3s:
        country = by_iso3[iso3]
        iso2 = country["alpha2"]
        entry = registry.get("countries", {}).get(iso2, {})
        declared = entry.get("status", "not_searched")
        sources = entry.get("collected_sources", [])
        for condition in conditions:
            cid = condition["id"]
            row = dict.fromkeys(COLUMNS, "")
            row.update(snapshot_id=month, iso2=iso2, iso3=iso3, country=country["name"],
                       condition_id=cid, condition_name=condition["name"])
            both = values.get((iso3, cid, "dalys_thousands", "both"))
            if both:
                row.update(burden_status="estimated", burden_year=both["year"],
                           dalys_thousands=both["value"], burden_source_url=both["source_url"])
                for sex in ("female", "male"):
                    part = values.get((iso3, cid, "dalys_thousands", sex))
                    row[f"dalys_thousands_{sex}"] = part["value"] if part else ""
                if population.get(iso3):
                    row["dalys_per_100k"] = round(
                        pc.number(both["value"]) / population[iso3] * 100_000, 2)
            elif not condition.get("ghe_codes"):
                row["burden_status"] = "no_estimate_for_condition"
            elif values:
                row["burden_status"] = "no_estimate"
            else:
                row.update(burden_status="see_source", burden_source_url=BURDEN_PAGE)
            for measure in ("incidence", "prevalence"):
                rate = values.get((iso3, cid, measure, "both"))
                if rate:
                    row.update(rate_measure=measure, rate_value=rate["value"],
                               rate_unit=rate["unit"], rate_year=rate["year"])

            total = domestic.get((iso2, cid))
            row["gov_sources"] = ";".join(sources)
            if declared == "collected":
                ok = [s for s in sources if source_status.get(s) == "ok"]
                if total:
                    row["gov_record_status"] = "records_found"
                elif len(ok) == len(sources) and ok:
                    row["gov_record_status"] = "no_match_in_collected_source"
                elif any(source_status.get(s) == "failed" for s in sources):
                    row["gov_record_status"] = "collection_failed"
                else:
                    row["gov_record_status"] = "not_collected_this_run"
            else:
                row["gov_record_status"] = "records_found" if total else declared
            if total:
                row.update(gov_record_years=total.span, gov_grant_count=total.grants,
                           gov_annual_award_usd=money(total.annual),
                           gov_total_commitment_usd=money(total.commitment))
            other = abroad.get((iso2, cid))
            if other:
                row.update(intl_grant_count=other.grants,
                           intl_annual_award_usd=money(other.annual),
                           intl_total_commitment_usd=money(other.commitment),
                           intl_funder_count=len(abroad_names[(iso2, cid)]))
            table.append(row)

    iso3_of = {c["alpha2"]: c["alpha3"] for c in countries["countries"]}
    funder_rows = []
    for key in sorted(funders, key=str):
        iso2, cid, relation, name, kind, origin, source = key
        if iso2 not in iso3_of:
            continue
        total = funders[key]
        funder_rows.append({
            "snapshot_id": month, "iso3": iso3_of[iso2], "condition_id": cid,
            "relation": relation, "funder_name": name, "funder_type": kind,
            "funder_country": origin, "source": source, "grant_count": total.grants,
            "annual_award_usd": money(total.annual),
            "total_commitment_usd": money(total.commitment), "record_years": total.span,
            "source_url": total.urls[0] if total.urls else ""})
    return table, funder_rows, {"unmapped_countries": sorted(unmapped),
                                "records_without_recipient_country": dict(no_recipient)}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv=None, root: Path = pc.ROOT) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--month", required=True)
    parser.add_argument("--rows", type=Path, help="default data/raw/<month>/rows")
    parser.add_argument("--out", type=Path, help="default data/snapshots/<month>")
    parser.add_argument("--include-burden", action="store_true",
                        help="private use: add WHO values from burden_country.csv; "
                             "--out must be outside data/snapshots")
    args = parser.parse_args(argv)
    rows = args.rows or root / "data" / "raw" / args.month / "rows"
    out = args.out or root / "data" / "snapshots" / args.month

    burden = []
    if args.include_burden:
        if out.resolve().is_relative_to((root / "data" / "snapshots").resolve()):
            parser.error("--include-burden needs --out outside data/snapshots")
        burden = pc.read_csv(rows / "burden_country.csv")
        if not burden:
            print("country table: no burden_country.csv; run fetch_burden.py", file=sys.stderr)
            return 3
    records, status = load_grants(rows)
    registry = pc.read_json(root / "config" / "government_funders.json")
    countries = pc.read_json(root / "config" / "countries.json")
    table, funders, notes = build(args.month, burden, records, status, registry,
                                  countries, pc.load_conditions(root))
    out.mkdir(parents=True, exist_ok=True)
    pc.write_csv(out / "country_condition.csv", COLUMNS, table)
    pc.write_csv(out / "country_condition_funders.csv", FUNDER_COLUMNS, funders)
    (out / "country_condition.manifest.json").write_text(json.dumps({
        "snapshot_id": args.month, "status": "ok", "grant_sources": status,
        "government_registry_checked_on": registry.get("checked_on", ""),
        "rows": len(table), "funder_rows": len(funders), **notes,
        "sha256": digest(out / "country_condition.csv"),
        "funder_sha256": digest(out / "country_condition_funders.csv"),
        "caveats": [
            "A record found means a term appears in the grant text, not that the grant is "
            "mainly about the condition.",
            "No record found does not mean not funded: budgets for institutes, in-house "
            "research and health programmes are not grant records.",
            "Grant years differ between sources, so amounts are not comparable across "
            "countries.",
            "European Union grants count as international for every country.",
        ]}, indent=2) + "\n", encoding="utf-8")
    print(f"country table: {len(table)} rows, {len(funders)} funder rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
