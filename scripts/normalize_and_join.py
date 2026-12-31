#!/usr/bin/env python3
"""Put approval and grant records from every source into one shape each.

Records are joined to conditions by the condition identifier that each collector
assigned from the taxonomy (name and synonym matching against indication text,
titles and abstracts). This script adds ISO 3166 country codes and a
record-level sex category that comes from the record alone, never from the
condition it was matched to.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pipeline_common as pc

APPROVAL_COLUMNS = ["condition_id", "snapshot_id", "source", "jurisdiction", "product_id",
                    "approval_date", "year", "record_sex_bucket", "ingredients", "source_url"]
GRANT_COLUMNS = ["condition_id", "snapshot_id", "source", "record_type", "funder_type",
                 "funder_country", "recipient_country", "year", "year_basis", "grant_key",
                 "grant_count", "strict_count", "annual_awarded_usd", "commitment_usd", "record_sex_bucket",
                 "source_url"]
SEX_WORD_BUCKET = {"female_only": "female_predominant_or_specific",
                   "male_only": "male_predominant_or_specific",
                   "both": "shared_or_sex_neutral", "none": "unassigned_or_missing"}
EXTRA_NAMES = {
    "united states of america": "US", "united states": "US", "usa": "US",
    "korea, republic of": "KR", "south korea": "KR", "korea": "KR", "russia": "RU",
    "vietnam": "VN", "viet nam": "VN", "tanzania": "TZ", "iran": "IR", "bolivia": "BO",
    "venezuela": "VE", "ivory coast": "CI", "england": "GB", "scotland": "GB",
    "wales": "GB", "northern ireland": "GB", "czech republic": "CZ", "turkey": "TR",
    "taiwan": "TW", "the netherlands": "NL", "the gambia": "GM",
    # Spellings used by NIH RePORTER
    "burkina": "BF", "bosnia-herzegovina": "BA", "congo dem rep": "CD", "cote d'ivoire": "CI",
    "palestinian territories": "PS", "tanzania u rep": "TZ",
}


def country_index(config: dict) -> dict[str, str]:
    index = {}
    for row in config.get("countries", []):
        code = row["alpha2"]
        for value in (code, row.get("alpha3"), row.get("name"), row.get("iso_name")):
            if value:
                index[value.strip().lower()] = code
    for alias, code in config.get("entity_country_aliases", {}).items():
        index[alias.lower()] = code
    index.update(EXTRA_NAMES)
    return index


def to_iso2(value: str, index: dict, unmapped: set) -> str:
    """'' when the source gives nothing, 'unknown' when it cannot be mapped."""
    value = (value or "").strip()
    if not value:
        return ""
    code = index.get(value.lower())
    if not code:
        unmapped.add(value)
        return "unknown"
    return code


def title_bucket(title: str, terms: dict) -> str:
    def has(words):
        return any(re.search(rf"(?<![A-Za-z]){re.escape(w)}(?![A-Za-z])", title or "", re.I)
                   for w in words)

    female, male = has(terms["female"]), has(terms["male"])
    if has(terms.get("both", [])) or (female and male):
        return "shared_or_sex_neutral"
    if female:
        return "female_predominant_or_specific"
    return "male_predominant_or_specific" if male else "unassigned_or_missing"


def on_us_market(marketing_statuses: str) -> bool:
    """False when every listed product is discontinued or only tentatively approved.

    EU rows count only while authorised, so US rows need the matching rule. An
    application with no listed status is kept, because its status is unknown.
    """
    statuses = marketing_statuses.lower()
    if "prescription" in statuses or "over-the-counter" in statuses:
        return True
    return "discontinued" not in statuses and "tentative" not in statuses


# Salt, ester and water words that follow the name of an active ingredient.
SALTS = frozenset("""acetate anhydrous axetil benzoate besilate besylate bitartrate bromide calcium citrate
decanoate dihydrate dihydrochloride dimesylate dipivoxil dipropionate disodium disoproxil alafenamide ethanolate
ethylsuccinate fumarate furoate gluconate hcl hemifumarate hydrate hydrobromide hydrochloride lactate magnesium
maleate marboxil medoxomil mesilate mesylate mofetil monohydrate nitrate palmitate pamoate phosphate pivoxil
potassium propionate proxetil sodium stearate succinate sulfate sulphate tartrate tosylate trihydrate valerate
xinafoate""".split())
QUALIFIERS = frozenset("conjugated esterified recombinant human micronized micronised synthetic".split())
# FDA names biosimilars with a four-letter suffix: "aflibercept-jbvf" is aflibercept.
BIOSIMILAR_SUFFIX = re.compile(r"(?<=(?:mab|ept|tim|ase|tin|ide|fen|ant))-[a-z]{4}\b")


def ingredients(text: str, separators: str) -> list[str]:
    """Distinct active ingredients named in one product, without salt forms."""
    text = re.sub(r"\([^()]*\)", " ", (text or "").lower())
    found = []
    for part in re.split(separators, BIOSIMILAR_SUFFIX.sub("", text)):
        words = part.split()
        while len(words) > 1 and words[-1].strip(".") in SALTS:
            words.pop()
        if words and not all(w in QUALIFIERS for w in words):
            found.append(" ".join(words))
    return sorted(set(found))


def approvals(folder: Path) -> list[dict]:
    out = []
    for row in pc.read_csv(folder / "fda.csv"):
        # Generic applications (ANDA) repeat an approval already counted.
        if row.get("mapping_status") != "mapped" or row.get("application_type") not in ("NDA", "BLA"):
            continue
        if not on_us_market(row.get("marketing_statuses", "")):
            continue
        out.append(_approval(row, "fda", "US", row["application_number"],
                             row.get("original_approval_date", ""),
                             ingredients(row.get("active_ingredients", ""), r"[;/,]")))
    for row in pc.read_csv(folder / "ema.csv"):
        if row.get("mapping_status") != "mapped":
            continue
        if not row.get("medicine_status", "").strip().lower().startswith("authoris"):
            continue
        # US generics are left out above, so EU generics are too. EMA's file has no hybrid field.
        if row.get("generic_or_hybrid", "").strip().lower() in ("yes", "true", "1"):
            continue
        out.append(_approval(row, "ema", "EU_EEA",
                             row.get("ema_product_number") or row.get("name_of_medicine", ""),
                             row.get("marketing_authorisation_date", ""),
                             ingredients(row.get("active_substance") or row.get("inn", ""), r"[;+/]")))
    return out


def _approval(row, source, jurisdiction, product, date, active) -> dict:
    return {"condition_id": row["condition_id"], "snapshot_id": row["snapshot_id"],
            "source": source, "jurisdiction": jurisdiction, "product_id": product,
            "approval_date": date, "year": pc.year_of(date), "ingredients": "; ".join(active),
            "record_sex_bucket": SEX_WORD_BUCKET.get(row.get("indication_sex_terms", ""),
                                                     "unassigned_or_missing"),
            "source_url": row.get("source_url", "")}


def grants(folder: Path, index: dict, terms: dict, unmapped: set) -> list[dict]:
    out = []
    for source in pc.GRANT_SOURCES:
        for row in pc.read_csv(folder / f"{source}.csv"):
            fiscal = str(row.get("fiscal_year") or "").strip()
            year = pc.year_of(fiscal) or pc.year_of(row.get("award_date")) \
                or pc.year_of(row.get("start_date"))
            aggregate = row.get("record_type", "").startswith("aggregate")
            out.append({
                "condition_id": row["condition_id"], "snapshot_id": row["snapshot_id"],
                "source": source, "record_type": row.get("record_type", "award"),
                "funder_type": row.get("funder_type", ""),
                "funder_country": to_iso2(row.get("funder_country", ""), index, unmapped)
                if row.get("funder_country") != "EU" else "EU",
                "recipient_country": to_iso2(row.get("recipient_country", ""), index, unmapped),
                "year": year,
                "year_basis": "fiscal_year" if pc.year_of(fiscal) else "award_or_start_date",
                "grant_key": "" if aggregate else
                (row.get("grant_id") or row.get("source_record_id", "")),
                "grant_count": row.get("grant_count") or 1,
                "strict_count": row.get("strict_count", ""),
                "annual_awarded_usd": row.get("annual_award_usd", ""),
                "commitment_usd": row.get("total_commitment_usd", ""),
                "record_sex_bucket": "unassigned_or_missing" if aggregate
                else SEX_WORD_BUCKET.get(row.get("record_sex_terms", ""))
                or title_bucket(row.get("title", ""), terms),
                "source_url": row.get("source_url", ""),
            })
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--month", required=True)
    parser.add_argument("--rows", type=Path, help="collector output folder")
    parser.add_argument("--out", type=Path, help="normalized output folder")
    args = parser.parse_args(argv)
    folder = args.rows or pc.rows_dir(args.month)
    out = args.out or folder.parent / "normalized"
    index = country_index(pc.read_json(pc.ROOT / "config" / "countries.json"))
    terms = pc.read_json(pc.ROOT / "config" / "sex_taxonomy.json")["terms"]
    unmapped: set[str] = set()
    approval_rows = approvals(folder)
    grant_rows = grants(folder, index, terms, unmapped)
    pc.write_csv(out / "approvals.csv", APPROVAL_COLUMNS, approval_rows)
    pc.write_csv(out / "grants.csv", GRANT_COLUMNS, grant_rows)
    (out / "unmapped_countries.json").write_text(json.dumps(sorted(unmapped), indent=2) + "\n",
                                                 encoding="utf-8")
    print(f"normalized: {len(approval_rows)} approval rows, {len(grant_rows)} grant rows, "
          f"{len(unmapped)} unmapped country names")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
