"""The condition-to-sex rule, its corrections and the site copy. Figures are synthetic."""
import io
import json
import sys
from pathlib import Path

import openpyxl
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import sex_mapping as sm  # noqa: E402


def workbook() -> bytes:
    """Two age bands. Cause 1 has equal rates but twice as many older women."""
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "Global 2023"
    sheet.append([None, None, "Sex", "Both sexes", "Male", "Female", "Male", None, "Female", None])
    sheet.append([None, None, "Age group", "Total", None, None, "young", "old", "young", "old"])
    sheet.append(["Population (thousands)", None, None, 500, 200, 300, 100, 100, 100, 200])
    sheet.append([1, "crowded", None, 0, 0, 0, 10, 100, 10, 200])
    sheet.append([2, "female", None, 0, 0, 0, 10, 10, 30, 60])
    sheet.append([3, "male", None, 0, 0, 0, 30, 30, 10, 20])
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def condition(cid, codes, bucket="shared_or_sex_neutral", basis="none", evidence=None):
    return {"id": cid, "name": cid, "ghe_codes": codes, "sex_bucket": bucket,
            "sex_basis": basis, "sex_evidence": evidence}


CONDITIONS = [
    condition("even", [1]), condition("her", [2]), condition("him", [3]),
    condition("womb", [], "female_predominant_or_specific", "anatomical"),
    condition("cited", [], "female_predominant_or_specific", "prevalence_skew",
              {"url": "https://example.org", "note": "Nine times more often in women."}),
]


def setup(root: Path):
    (root / "config").mkdir()
    (root / "config" / "conditions_top100.json").write_text(json.dumps({"conditions": CONDITIONS}))


def test_rates_are_adjusted_for_age(tmp_path):
    _, found = sm.ratios(CONDITIONS, workbook())
    assert found["even"] == pytest.approx(1.0)  # raw counts are 1.9 to 1 female
    assert sm.category_of(found["her"]) == "female" and sm.category_of(found["him"]) == "male"
    assert "womb" not in found


def test_table_keeps_corrections_and_applies_them(tmp_path):
    setup(tmp_path)
    assert sm.write_table(tmp_path, workbook(), "https://w") == 5
    rows = sm.read_mapping(tmp_path)
    assert [rows[k]["rule_category"] for k in ("even", "her", "him", "womb", "cited")] == [
        "both", "female", "male", "female", "female"]
    assert rows["cited"]["basis"] == "cited_ratio" and rows["womb"]["basis"] == "anatomical"
    path = sm.mapping_path(tmp_path)
    path.write_text(path.read_text().replace(
        "her,her,female,burden_rate,Female DALY rate at least 1.5 times the male rate,https://w,,",
        "her,her,female,burden_rate,Female DALY rate at least 1.5 times the male rate,https://w,"
        "both,my call"))
    effective = {c["id"]: c for c in sm.apply(sm.stored_conditions(tmp_path),
                                              sm.read_mapping(tmp_path))}
    assert effective["her"]["sex_bucket"] == "shared_or_sex_neutral"
    assert effective["her"]["sex_basis"] == "user_correction"
    sm.write_table(tmp_path, workbook(), "https://w")
    assert sm.read_mapping(tmp_path)["her"]["your_category"] == "both"
    assert sm.check(tmp_path, workbook(), "https://w") == []


def test_bad_correction_is_refused():
    with pytest.raises(ValueError):
        sm.apply(CONDITIONS, {"even": {"your_category": "women", "rule_category": "both",
                                       "basis": "burden_rate", "evidence": "",
                                       "evidence_url": ""}})


def test_site_gets_ratios_and_repository_does_not(tmp_path):
    setup(tmp_path)
    sm.write_table(tmp_path, workbook(), "https://w")
    site = tmp_path / "_site"
    site.mkdir()
    sm.build_site(tmp_path, site, fetch=lambda: (workbook(), "https://w"))
    ratios = json.loads((site / "data" / "sex_ratios.json").read_text())["ratios"]
    assert ratios["her"] == 3.0 and json.loads((site / "conditions.json").read_text())
    assert "3.0" not in sm.mapping_path(tmp_path).read_text()
    with pytest.raises(SystemExit):
        sm.build_site(tmp_path, tmp_path / "data" / "x", fetch=lambda: (workbook(), ""))


def test_all_ages_comparison_does_not_change_the_category(tmp_path):
    setup(tmp_path)
    sm.write_table(tmp_path, workbook(), "https://w")
    rows = sm.read_mapping(tmp_path)
    assert (rows["even"]["rule_category"], rows["even"]["all_ages_category"]) == ("both", "female")
    assert rows["womb"]["all_ages_category"] == rows["cited"]["all_ages_category"] == ""
    effective = {c["id"]: c for c in sm.apply(sm.stored_conditions(tmp_path), rows)}
    assert effective["even"]["sex_bucket"] == "shared_or_sex_neutral"
    assert effective["even"]["sex_all_ages"] == "female"
    path = sm.mapping_path(tmp_path)
    path.write_text(path.read_text().replace(",,female\n", ",,both\n", 1))
    assert any("All-age comparison" in line for line in sm.check(tmp_path, workbook(), "https://w"))


def test_near_cutoff_note_is_added_without_changing_how_the_row_was_decided():
    evidence = {"url": "https://example.org", "note": "More common in women.",
                "near_cutoff": {"note": "Near the cut-off: ratios of about 1.5 times."}}
    row = sm.rule_row(condition("near", [], "female_predominant_or_specific", "prevalence_skew",
                                evidence), None, "https://w")
    assert row["basis"] == "cited_statement" and row["rule_category"] == "female"
    assert row["evidence"] == "More common in women. Near the cut-off: ratios of about 1.5 times."
