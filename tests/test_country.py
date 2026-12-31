"""Offline tests for the burden collector and country table. Fixtures are synthetic."""
import csv
import io
import json
import shutil
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "scripts"))

import build_country_table as table  # noqa: E402
import ci_checks  # noqa: E402
import fetch_burden as burden  # noqa: E402

openpyxl = pytest.importorskip("openpyxl")

CONDITIONS = [{"id": "malaria", "name": "Malaria", "ghe_codes": [220]},
              {"id": "tuberculosis", "name": "Tuberculosis", "ghe_codes": [30]},
              {"id": "endometriosis", "name": "Endometriosis", "ghe_codes": []}]


def workbook():
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "All ages"
    sheet.append(["Estimated DALY ('000) by cause, sex and country or area, 2023"])
    sheet.append(["Sex", "GHE code", None, "GHE cause", None, None, "Country or area", "India", "Nigeria"])
    sheet.append([None, None, None, None, None, None, "ISO-3 Code", "IND", "NGA"])
    sheet.append([None, None, None, None, None, None, None, 2, 3])
    for label, factor in (("Persons", 2), ("Males", 1), ("Females", 1)):
        sheet.append([label, None, None, "Population ('000) (2)", None, None, None, 1000 * factor, 500 * factor])
        sheet.append([label, 220, None, None, None, "Malaria", None, 5 * factor, 40 * factor])
        sheet.append([label, 30, None, None, "Tuberculosis", None, None, 7 * factor, 9 * factor])
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def transport(url, headers):
    if url.startswith(burden.GHE_URL.split("?")[0]):
        return 200, {}, workbook()
    if url.endswith("MALARIA_EST_INCIDENCE"):
        def item(year, value, **extra):
            return {"SpatialDimType": "COUNTRY", "SpatialDim": "IND", "TimeDim": year,
                    "NumericValue": value, **extra}
        return 200, {}, json.dumps({"value": [item(2022, 9), item(2023, 1.5)]}).encode()
    return 404, {}, b"gone"


def collect(tmp_path):
    (tmp_path / "config").mkdir(exist_ok=True)
    path = tmp_path / "config" / "conditions_top100.json"
    path.write_text(json.dumps({"conditions": CONDITIONS}))
    rows = tmp_path / "data" / "raw" / "2026-11" / "rows"
    code = burden.main(["--month", "2026-11", "--conditions", str(path), "--out", str(rows),
                        "--raw", str(tmp_path / "raw")], transport=transport, sleep=lambda s: None)
    return code, rows


def read(path):
    with path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def test_burden_parses_sexes_and_records_gaps(tmp_path):
    code, rows = collect(tmp_path)
    assert code == 0
    found = {(r["condition_id"], r["iso3"], r["measure"], r["sex"]): r["value"]
             for r in read(rows / "burden_country.csv")}
    assert found[("malaria", "IND", "dalys_thousands", "both")] == "10"
    assert found[("malaria", "NGA", "dalys_thousands", "female")] == "40"
    assert found[("malaria", "IND", "incidence", "both")] == "1.5"
    gaps = " ".join(json.loads((rows / "burden_country.manifest.json").read_text())["gaps"])
    assert "endometriosis" in gaps and "MDG_0000000020 not collected" in gaps


def test_wrong_layout_writes_no_table(tmp_path):
    def empty(url, headers):
        book = openpyxl.Workbook()
        book.active.title = "All ages"
        buffer = io.BytesIO()
        book.save(buffer)
        return 200, {}, buffer.getvalue()

    conditions = tmp_path / "c.json"
    conditions.write_text(json.dumps(CONDITIONS))
    out = tmp_path / "out"
    assert burden.main(["--month", "2026-11", "--conditions", str(conditions), "--out", str(out),
                        "--raw", str(tmp_path / "raw")], transport=empty, sleep=lambda s: None) == 2
    assert not (out / "burden_country.csv").exists()


def grant(**fields):
    base = {"condition_id": "malaria", "record_type": "award", "funder_type": "government",
            "grant_count": "1", "source_url": "https://example.org"}
    return {**base, **fields}


def test_table_keeps_no_record_apart_from_not_funded(tmp_path, monkeypatch):
    _, rows = collect(tmp_path)
    real = HERE.parents[1] / "config"
    countries = real / "countries.json"
    if not countries.is_file():  # staging layout
        countries = HERE.parents[2] / "taxonomy" / "config" / "countries.json"
    shutil.copy(countries, tmp_path / "config" / "countries.json")
    shutil.copy(real / "government_funders.json", tmp_path / "config" / "government_funders.json")
    # The India directory has no collector in the repository yet; the test registers
    # one so the aggregate-only path is still exercised.
    registry = json.loads((tmp_path / "config" / "government_funders.json").read_text())
    registry["countries"]["IN"].update(status="collected", collected_sources=["dst_india"])
    (tmp_path / "config" / "government_funders.json").write_text(json.dumps(registry))
    grants = [
        grant(funder_name="NIH: NIAID", funder_country="US", recipient_country="INDIA",
              grant_id="R01", source_record_id="1", fiscal_year="2025", annual_award_usd="100"),
        grant(funder_name="NIH: NIAID", funder_country="US", recipient_country="INDIA",
              grant_id="R01", source_record_id="2", fiscal_year="2026", annual_award_usd="50"),
        grant(funder_name="ICMR", funder_country="IN", recipient_country="IN",
              condition_id="tuberculosis", record_type="aggregate_by_award_year",
              grant_count="3", fiscal_year="2022", total_commitment_usd="900"),
    ]
    for source, subset in (("nih", grants[:2]), ("dst_india", grants[2:])):
        table.pc.write_csv(rows / f"{source}.csv", sorted(set().union(*subset)), subset)
        (rows / f"{source}.manifest.json").write_text('{"status": "ok"}')

    # Public tables carry no WHO value, only the link to it.
    assert table.main(["--month", "2026-11"], root=tmp_path) == 0
    public = read(tmp_path / "data" / "snapshots" / "2026-11" / "country_condition.csv")
    assert not any(r["dalys_thousands"] or r["dalys_per_100k"] or r["rate_value"] for r in public)
    assert {r["burden_status"] for r in public} == {"see_source", "no_estimate_for_condition"}
    assert all(r["burden_source_url"] == table.BURDEN_PAGE
               for r in public if r["burden_status"] == "see_source")
    with pytest.raises(SystemExit):
        table.main(["--month", "2026-11", "--include-burden"], root=tmp_path)
    out = tmp_path / "local"
    assert table.main(["--month", "2026-11", "--include-burden", "--out", str(out)],
                      root=tmp_path) == 0
    # The repository check accepts what the builder writes, and catches an edited file.
    monkeypatch.setattr(ci_checks, "ROOT", tmp_path)
    manifest = json.loads((out / "country_condition.manifest.json").read_text())
    path = out / "country_condition.manifest.json"
    assert ci_checks.check_country_tables(path, manifest) == []
    assert ci_checks.check_country_tables(path, {**manifest, "sha256": "0"})
    by = {(r["iso3"], r["condition_id"]): r for r in read(out / "country_condition.csv")}
    malaria = by[("IND", "malaria")]
    assert malaria["gov_record_status"] == "no_match_in_collected_source"
    assert malaria["intl_grant_count"] == "1" and malaria["intl_annual_award_usd"] == "150.0"
    assert malaria["intl_funder_count"] == "1" and malaria["dalys_per_100k"] == "500.0"
    tb = by[("IND", "tuberculosis")]
    assert tb["gov_record_status"] == "records_found" and tb["gov_grant_count"] == "3"
    assert tb["gov_total_commitment_usd"] == "900.0" and tb["gov_record_years"] == "2022"
    assert by[("NGA", "malaria")]["gov_record_status"] == "no_open_record_found"
    assert by[("IND", "endometriosis")]["burden_status"] == "no_estimate_for_condition"
    relations = {r["relation"] for r in read(out / "country_condition_funders.csv")}
    assert relations == {"domestic_government", "international"}
    text = (out / "country_condition.csv").read_text()
    assert "not_funded" not in text
