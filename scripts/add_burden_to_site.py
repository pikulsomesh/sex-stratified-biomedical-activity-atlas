#!/usr/bin/env python3
"""Add World Health Organization (WHO) burden figures to the built website only.

The repository keeps these figures out (see DATA_SOURCES.md). The Pages workflow downloads
them from WHO with fetch_burden.py and this script fills the burden columns of the site's
copy of country_condition.csv. Nothing under data/ is changed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pipeline_common as pc


def merge(table: list[dict], burden: list[dict]) -> int:
    values, population = {}, {}
    for row in burden:
        if row["measure"] == "population_thousands":
            if row["sex"] == "both":
                population[row["iso3"]] = pc.number(row["value"])
        else:
            values[(row["iso3"], row["condition_id"], row["measure"], row["sex"])] = row
    filled = 0
    for row in table:
        key = (row["iso3"], row["condition_id"])
        both = values.get((*key, "dalys_thousands", "both"))
        if both:
            row.update(burden_status="estimated", burden_year=both["year"],
                       dalys_thousands=both["value"], burden_source_url=both["source_url"])
            for sex in ("female", "male"):
                part = values.get((*key, "dalys_thousands", sex))
                row[f"dalys_thousands_{sex}"] = part["value"] if part else ""
            if population.get(row["iso3"]):
                row["dalys_per_100k"] = round(
                    pc.number(both["value"]) / population[row["iso3"]] * 100_000, 2)
            filled += 1
        for measure in ("incidence", "prevalence"):
            rate = values.get((*key, measure, "both"))
            if rate:
                row.update(rate_measure=measure, rate_value=rate["value"],
                           rate_unit=rate["unit"], rate_year=rate["year"])
    return filled


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("rows", type=Path, help="folder holding burden_country.csv")
    parser.add_argument("site_data", type=Path, help="the built site's data folder")
    args = parser.parse_args(argv)
    if args.site_data.resolve().is_relative_to((pc.ROOT / "data").resolve()):
        parser.error("WHO values go into the built site only, never into data/")
    path = args.site_data / "country_condition.csv"
    table = pc.read_csv(path)
    burden = pc.read_csv(args.rows / "burden_country.csv")
    if not table or not burden:
        print("burden: nothing to add; the site shows grant records only", file=sys.stderr)
        return 3
    filled = merge(table, burden)
    pc.write_csv(path, list(table[0]), table)
    manifest = pc.read_json(args.rows / "burden_country.manifest.json") or {}
    (args.site_data / "burden_accessed.json").write_text(
        json.dumps({"accessed": str(manifest.get("generated_at", ""))[:10],
                    "year": manifest.get("release", {}).get("year", "")}) + "\n",
        encoding="utf-8")
    print(f"burden: added to {filled} of {len(table)} site rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
