#!/usr/bin/env python3
"""Country-level disease burden: WHO Global Health Estimates (DALYs) and a few
Global Health Observatory rates.

Writes <out>/burden_country.csv (long format) and burden_country.manifest.json.
A DALY is a disability-adjusted life year: one year of healthy life lost.
Conditions are linked through the GHE cause codes in the taxonomy; a condition
without a code gets no estimate. IHME estimates are not used (not redistributable).

Exit codes: 0 written, 2 failed.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import html
import io
import json
import re
import sys
from pathlib import Path

from atlas_common import (Client, FetchError, add_snapshot_args, finish_args,
                          load_conditions, utcnow, write_outputs)

COLUMNS = ["condition_id", "snapshot_id", "iso3", "measure", "sex", "value", "lower",
           "upper", "unit", "year", "source", "source_url"]

# The newest country workbook is looked up on GHE_PAGE; this one is used if the page
# cannot be read. WHO renames the file on each revision.
GHE_URL = ("https://cdn.who.int/media/docs/default-source/gho-documents/"
           "global-health-estimates/daly_bycountry_age_sex_2023_2026-10-01.xlsx"
           "?sfvrsn=ef0e85e4_2")
GHE_SHA256 = "6b8b44810f10a07b86954996ed036e1159e09baf588085b15756adda402658ac"
GHE_YEAR = 2023
GHE_PAGE = ("https://www.who.int/data/gho/data/themes/mortality-and-global-health-estimates/"
            "global-health-estimates-leading-causes-of-dalys")
GHO_API = "https://ghoapi.azureedge.net/api"
TERMS_URL = "https://www.who.int/about/policies/publishing/data-policy/terms-and-conditions"
WORKBOOK = re.compile(r"""https://cdn\.who\.int/[^"'\s<>]*daly_bycountry_age_sex_"""
                      r"""(\d{4})_(\d{4}-\d{2}-\d{2})\.xlsx[^"'\s<>]*""")
# condition id -> (indicator code, measure, unit). Optional extras: a failure is a gap.
GHO_RATES = {
    "malaria": ("MALARIA_EST_INCIDENCE", "incidence", "new cases per 1,000 at risk per year"),
    "tuberculosis": ("MDG_0000000020", "incidence", "new cases per 100,000 per year"),
    "hiv-aids": ("MDG_0000000029", "prevalence", "percent of ages 15-49"),
}
SEXES = {"persons": "both", "males": "male", "females": "female"}


class LayoutError(FetchError):
    pass


def newest_workbook(page: str):
    """(url, estimate year, release date) of the latest country workbook the page links."""
    found = [(int(m.group(1)), m.group(2), m.group(0)) for m in WORKBOOK.finditer(page)]
    if not found:
        return None
    year, released, url = max(found)
    return html.unescape(url), year, released


def text_digest(page: str) -> str:
    """Short checksum of the words on a page, ignoring scripts, menus and markup."""
    page = re.sub(r"(?is)<(script|style|noscript|nav|header|footer)\b.*?</\1>", " ", page)
    body = re.search(r"(?is)<div[^>]*class=\"[^\"]*sf-detail-body-wrapper[^\"]*\"[^>]*>.*", page)
    page = body.group(0) if body else page
    words = " ".join(html.unescape(re.sub(r"(?s)<[^>]+>", " ", page)).split())
    return hashlib.sha256(words.encode()).hexdigest()[:16]


def find_release(client: Client, gaps: list):
    try:
        page, _ = client.get(GHE_PAGE)
        newest = newest_workbook(page.decode("utf-8", "replace"))
    except FetchError as err:
        newest = None
        gaps.append(f"WHO download page not read: {str(err)[:150]}")
    if newest:
        return newest
    gaps.append("No workbook link found on the WHO page; used the last known file")
    return GHE_URL, GHE_YEAR, WORKBOOK.match(GHE_URL).group(2)


def parse_ghe(data: bytes, conditions: list[dict], sheet: str = "All ages"):
    """Yield (condition_id, iso3, measure, sex, value) from the GHE country workbook.

    Layout: column A sex, B GHE cause code, D population label, G "ISO-3 Code"
    above the countries, which start in column H. Values are thousands of DALYs;
    population rows (thousands) have no cause code.
    """
    import openpyxl
    book = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    if sheet not in book.sheetnames:
        raise LayoutError(f"GHE workbook has no sheet {sheet!r}: {book.sheetnames}")
    countries, daly, population = {}, collections.defaultdict(dict), collections.defaultdict(dict)
    table = book[sheet]
    # WHO's file declares a one-cell sheet size; read the cells that are there.
    table.reset_dimensions()
    for values in table.iter_rows(values_only=True):
        if len(values) < 8:
            continue
        if not countries:
            if str(values[6]).strip() == "ISO-3 Code":
                countries = {i: str(v).strip() for i, v in enumerate(values)
                             if i >= 7 and v and len(str(v).strip()) == 3}
            continue
        sex = SEXES.get(str(values[0]).strip().lower())
        if not sex:
            continue
        code = values[1]
        numbers = {iso: values[i] for i, iso in countries.items()
                   if i < len(values) and isinstance(values[i], (int, float))}
        if code in (None, ""):
            if "population" in " ".join(str(v) for v in values[2:7] if v).lower():
                population[sex] = numbers
            continue
        daly[int(code)][sex] = numbers
    if not countries or not daly:
        raise LayoutError("GHE workbook: ISO-3 header row or cause rows not found")

    for sex, numbers in population.items():
        for iso, value in numbers.items():
            yield "", iso, "population_thousands", sex, round(value, 3)
    missing = []
    for condition in conditions:
        codes = condition.get("ghe_codes") or []
        if not codes:
            continue
        if any(int(c) not in daly for c in codes):
            missing.append(condition["id"])
            continue
        for sex in ("both", "male", "female"):
            for iso in countries.values():
                parts = [daly[int(c)].get(sex, {}).get(iso) for c in codes]
                if all(p is not None for p in parts):
                    yield condition["id"], iso, "dalys_thousands", sex, round(sum(parts), 4)
    if missing:
        yield None, missing, None, None, None


def gho_latest(payload: dict):
    """Latest year per country for both sexes."""
    latest = {}
    for item in payload.get("value", []):
        if item.get("SpatialDimType") != "COUNTRY" or item.get("NumericValue") is None:
            continue
        if item.get("Dim1") not in (None, "", "SEX_BTSX", "BTSX"):
            continue
        iso, year = item["SpatialDim"], item["TimeDim"]
        if iso not in latest or year > latest[iso]["TimeDim"]:
            latest[iso] = item
    return latest


def collect(client: Client, conditions: list[dict], month: str, ghe_url: str | None,
            gaps: list, release: dict):
    if ghe_url:
        named = WORKBOOK.match(ghe_url)
        year, released = (int(named.group(1)), named.group(2)) if named else (GHE_YEAR, "")
    else:
        ghe_url, year, released = find_release(client, gaps)
    body, record = client.get(ghe_url)
    release.update(year=year, released=released, url=ghe_url, sha256=record["sha256"])
    rows = []

    def add(condition_id, iso, measure, sex, value, **extra):
        rows.append({**dict.fromkeys(COLUMNS, ""), "condition_id": condition_id,
                     "snapshot_id": month, "iso3": iso, "measure": measure, "sex": sex,
                     "value": value, **extra})

    for condition_id, iso, measure, sex, value in parse_ghe(body, conditions):
        if condition_id is None:
            gaps.append(f"GHE cause code not found in workbook for: {', '.join(iso)}")
            continue
        unit = "thousands of people" if measure == "population_thousands" else "thousands of DALYs"
        add(condition_id, iso, measure, sex, value, unit=unit, year=year,
            source=f"WHO Global Health Estimates {year}", source_url=GHE_PAGE)
    no_code = [c["id"] for c in conditions if not c.get("ghe_codes")]
    if no_code:
        gaps.append(f"No GHE cause, so no burden estimate, for {len(no_code)} conditions: "
                    + ", ".join(no_code))

    wanted = {c["id"] for c in conditions}
    for condition_id, (code, measure, unit) in GHO_RATES.items():
        if condition_id not in wanted:
            continue
        url = f"{GHO_API}/{code}"
        try:
            payload, _ = client.get_json(url)
            latest = gho_latest(payload)
            if not latest:
                raise LayoutError("no country values")
        except (FetchError, ValueError, KeyError) as err:
            gaps.append(f"GHO {code} not collected: {str(err)[:150]}")
            continue
        for iso, item in latest.items():
            add(condition_id, iso, measure, "both", item["NumericValue"],
                lower=item.get("Low") if item.get("Low") is not None else "",
                upper=item.get("High") if item.get("High") is not None else "",
                unit=unit, year=item["TimeDim"], source=f"WHO GHO {code}", source_url=url)
    return sorted(rows, key=lambda r: (r["condition_id"], r["iso3"], r["measure"], r["sex"]))


def main(argv=None, transport=None, sleep=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    add_snapshot_args(parser)
    parser.add_argument("--ghe-url", help="use this workbook instead of the newest one")
    args = finish_args(parser.parse_args(argv))
    extra = {k: v for k, v in (("transport", transport), ("sleep", sleep)) if v}
    client = Client(args.raw / args.month / "burden", min_interval=1.0, **extra)
    gaps: list[str] = []
    release: dict = {}
    try:
        conditions = load_conditions(args.conditions)
        rows = collect(client, conditions, args.month, args.ghe_url, gaps, release)
    except Exception as err:  # failed manifest, never a partial table
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "burden_country.csv").unlink(missing_ok=True)
        (args.out / "burden_country.manifest.json").write_text(json.dumps({
            "snapshot_id": args.month, "generated_at": utcnow(), "status": "failed",
            "source": "burden_country", "error": f"{type(err).__name__}: {err}"},
            indent=2) + "\n", encoding="utf-8")
        print(f"burden: FAILED {type(err).__name__}: {err}", file=sys.stderr)
        return 2
    write_outputs(args.out, args.month, "burden_country", COLUMNS, rows, {
        "status": "ok", "source": "burden_country",
        "license": "WHO data terms (public health use with attribution; no additions or "
                   "deletions without written permission)",
        "license_note": "https://www.who.int/about/policies/publishing/data-policy/"
                        "terms-and-conditions. Confirm before publishing values. "
                        "WHO has not endorsed this project.",
        "release": release, "gaps": gaps}, client.requests)
    print(f"burden: {len(rows)} rows, {len(gaps)} gap notes")
    for gap in gaps:
        print(f"  gap: {gap[:200]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
