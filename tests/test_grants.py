"""Offline tests. Every fixture is synthetic, shaped after public documentation."""
import csv
import io
import json
import sys
import urllib.parse
import zipfile
from pathlib import Path

import pytest

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
# Staging layout: atlas_common.py still sits with the literature collectors.
if not (HERE.parents[1] / "scripts" / "atlas_common.py").is_file():
    sys.path.append(str(HERE.parents[2] / "literature-drugs" / "scripts"))

import fetch_grants as fg  # noqa: E402

CONDITIONS = [
    {"id": "breast_cancer", "name": "breast cancer", "synonyms": ["breast carcinoma"]},
    {"id": "ovarian_cancer", "name": "ovarian cancer", "synonyms": ["OC"]},
]

ECB = ("Date,USD,GBP,JPY,\n"
       "2026-12-01,2.00,1.00,100,\n"
       "2026-11-30,1.20,0.80,N/A,\n"
       "2026-11-27,1.10,0.80,160,\n")


def ecb_zip():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("eurofxref-hist.csv", ECB)
    return buffer.getvalue()


def cordis_zip():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("project.csv", (
            '"id";"title";"objective";"ecMaxContribution";"startDate";"endDate";"ecSignatureDate"\n'
            '"101";"Breast cancer study";"Also ovarian cancer; see ""aims""";"1000,50";'
            '"2026-11-01";"2030-10-31";"2026-11-15"\n'
            '"102";"Soil physics";"Nothing medical";"9";"2025-01-01";"2026-01-01";"2024-12-01"\n'))
        archive.writestr("organization.csv", (
            '"projectID";"role";"country";"name"\n'
            '"101";"participant";"FR";"Other"\n"101";"coordinator";"EL";"Athens Lab"\n'))
    return buffer.getvalue()


def xlsx(header, *rows):
    openpyxl = pytest.importorskip("openpyxl")
    book = openpyxl.Workbook()
    book.active.append(header)
    for row in rows:
        book.active.append(row)
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


GATES = ("Committed grants\n"
         "GRANT ID,GRANTEE,PURPOSE,DATE COMMITTED,AMOUNT COMMITTED,GRANTEE COUNTRY\n"
         'INV-1,Org A,to screen for breast cancer,2026-11,"$1,000",Kenya\n'
         "INV-2,Org B,to screen for breast cancer,2025-02,500,India\n"
         "INV-3,Org C,to grow maize,2026-11,9,India\n")


def registry():
    def entry(publisher, license_url, url):
        return {"publisher": {"name": publisher}, "license": license_url,
                "distribution": [{"downloadURL": url}]}
    by = "https://creativecommons.org/licenses/by/4.0/"
    return json.dumps([
        entry("The Wellcome Trust", by, "https://example.org/wellcome.xlsx"),
        entry("Open Fund", by, "https://example.org/open.json"),
        entry("Closed Fund", "https://creativecommons.org/licenses/by-nc/4.0/",
              "https://example.org/closed.csv"),
        entry("Broken Council", by, "https://example.org/broken.csv"),
    ]).encode()


def nih_project(appl_id, **extra):
    return {"appl_id": appl_id, "project_title": "Breast cancer biology", "abstract_text": "",
            "core_project_num": "R01CA1", "fiscal_year": 2026, "award_amount": 100,
            "organization": {"org_name": "U", "org_country": "UNITED STATES"},
            "agency_ic_admin": {"abbreviation": "NCI"},
            "award_notice_date": "2026-11-03T00:00:00", **extra}


def post_transport(url, headers, data):
    payload = json.loads(data)
    text = payload["criteria"]["advanced_text_search"]["search_text"]
    results = []
    if "breast" in text:
        results = [nih_project(1), nih_project(2, subproject_id="7", award_amount=40),
                   nih_project(3, project_title="Unrelated")]
    return 200, {}, json.dumps({"meta": {"total": len(results)},
                                "results": results[payload["offset"]:]}).encode()


def gtr_bulk():
    """The publisher's bulk file: one JSON document per line under "_source"."""
    def award(identifier, title, abstract):
        return json.dumps({"_id": identifier, "_source": {
            "awardListItem": {
                "id": identifier, "projectTitle": title, "fundingOrgName": "MRC",
                "grantRefNumber": "MR/X1/1", "totalGrantValue": 800,
                "startDate": "2026-11-01T00:00:00Z", "uiPath": f"/find/project/{identifier}"},
            "projectAdditionalData": {"abstractText": abstract},
            "lastDataRefreshDate": "2026-12-02"}})
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("gtr_awards.jsonl", award("P1", "Breast cancer imaging", "") + "\n"
                         + award("P2", "Soil microbes", "Nothing on a listed condition.") + "\n")
    return buffer.getvalue()


def transport(url, headers):
    parsed = urllib.parse.urlsplit(url)
    path = parsed.path
    files = {"eurofxref-hist.zip": ecb_zip(), "cordis-HORIZONprojects-csv.zip": cordis_zip(),
             "cordis-h2020projects-csv.zip": cordis_zip(), "BMGF-Grants.csv": GATES.encode(),
             "data.json": registry()}
    name = path.rsplit("/", 1)[-1]
    if name in files:
        return 200, {}, files[name]
    if name == "wellcome.xlsx":
        return 200, {}, xlsx(
            ["Identifier", "Title", "Description", "Currency", "Amount Awarded", "Award Date",
             "Recipient Org:Name"],
            ["360G-Wellcome-1", "Ovarian cancer cells", "", "GBP", 800, "2026-11-20", "Uni"])
    if name == "open.json":
        return 200, {}, json.dumps({"grants": [{
            "id": "360G-open-1", "title": "Breast cancer support", "currency": "GBP",
            "amountAwarded": 80, "awardDate": "2026-11-02T00:00:00Z"}]}).encode()
    if name == "broken.csv":
        return 404, {}, b"gone"
    if name == "gtr-bulk.zip":
        return 200, {}, gtr_bulk()
    return 404, {}, b"not found"


def run(tmp_path, *extra, month="2026-11", t=transport, p=post_transport):
    conditions = tmp_path / "conditions.json"
    conditions.write_text(json.dumps(CONDITIONS))
    out = tmp_path / "out"
    if "--source-config" not in extra:
        override = tmp_path / "gates.json"
        override.write_text(json.dumps({"gates_url": "https://example.org/BMGF-Grants.csv"}))
        extra = (*extra, "--source-config", str(override))
    code = fg.main(["--month", month, "--conditions", str(conditions), "--out", str(out),
                    "--raw", str(tmp_path / "raw"), "--fiscal-years", "2026", *extra],
                   transport=t, post_transport=p, sleep=lambda s: None)
    return code, out


def rows(out, name):
    with (out / f"{name}.csv").open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def manifest(out, name):
    return json.loads((out / f"{name}.manifest.json").read_text())


def test_parsers():
    assert fg.money("$1,234,567") == 1234567
    assert fg.money("1000,50") == 1000.5
    assert fg.money("n/a") is None
    assert fg.iso_date("2026-11-03T00:00:00") == "2026-11-03"
    assert fg.iso_date("November 2026") == "2026-11"
    assert fg.iso_date(0) == "1970-01-01"
    assert fg.open_license("https://creativecommons.org/licenses/by/4.0/")
    assert not fg.open_license("https://creativecommons.org/licenses/by-sa/4.0/")


def test_fx_uses_last_rate_in_or_before_month():
    fx = fg.Fx(ecb_zip(), "2026-11-30")
    assert fx.date == "2026-11-30"
    assert fx.rate("GBP") == pytest.approx(1.5)
    assert fx.rate("EUR") == pytest.approx(1.2)
    assert fx.rate("JPY") is None  # "N/A" is not a rate


def test_full_run_all_sources(tmp_path):
    code, out = run(tmp_path, "--sources", ",".join(fg.SOURCES))
    assert code == 0

    nih = rows(out, "nih")
    assert [r["source_record_id"] for r in nih] == ["1", "2"]  # id 3 matches no term
    assert nih[0]["annual_award_usd"] == "100.0" and nih[0]["total_commitment_usd"] == ""
    assert nih[1]["is_subproject"] == "1" and nih[1]["annual_award_usd"] == ""
    assert nih[0]["funder_type"] == "government" and nih[0]["funder_country"] == "US"
    assert manifest(out, "nih")["queries"][0]["payload"]["criteria"]["fiscal_years"] == [2026]

    [ukri] = rows(out, "ukri")
    assert ukri["total_commitment_usd"] == "1200.0" and ukri["outlay_usd"] == ""
    assert ukri["reported_currency"] == "GBP" and ukri["fx_snapshot_date"] == "2026-11-30"
    assert ukri["source_url"] == "https://gtr.ukri.org/find/project/P1"

    cordis = rows(out, "cordis")
    assert {r["condition_id"] for r in cordis} == {"breast_cancer", "ovarian_cancer"}
    assert all(r["n_conditions_matched"] == "2" for r in cordis)
    assert cordis[0]["recipient_country"] == "GR"
    assert cordis[0]["total_commitment_usd"] == "1200.6"

    for name in ("nih", "ukri", "cordis", "wellcome", "gates", "360giving"):
        for row in rows(out, name):
            assert row["condition_id"] and row["snapshot_id"] == "2026-11"
            assert row["source_url"].startswith("https://")
            assert row["funder_type"] in {"government", "private", "philanthropic"}
            assert row["funder_country"]
        assert manifest(out, name)["output"]["sha256"]


def test_redistribution_rules(tmp_path):
    _, out = run(tmp_path, "--sources", ",".join(fg.SOURCES))
    gates = rows(out, "gates")
    assert manifest(out, "gates")["redistribution"] == "aggregates_only"
    assert {r["record_type"] for r in gates} == {"aggregate_by_award_year"}
    assert not any(r["grant_id"] or r["title"] or r["recipient_name"] for r in gates)
    assert sum(float(r["total_commitment_usd"]) for r in gates) == 1500

    [wellcome] = rows(out, "wellcome")  # registry declares CC BY, so rows are kept
    assert wellcome["record_type"] == "award" and wellcome["total_commitment_usd"] == "1200.0"

    [other] = rows(out, "360giving")
    assert other["grant_id"] == "360G-open-1"
    gaps = " | ".join(manifest(out, "360giving")["gaps"])
    assert "1 datasets skipped" in gaps and "Broken Council" in gaps


def test_rows_ok_flag(tmp_path):
    _, out = run(tmp_path, "--sources", "gates", "--rows-ok", "gates")
    assert [r["grant_id"] for r in rows(out, "gates")] == ["INV-1", "INV-2"]


def test_incremental_keeps_only_the_month(tmp_path):
    code, out = run(tmp_path, "--mode", "incremental", "--sources", "gates,cordis,nih",
                    "--rows-ok", "gates")
    assert code == 0
    assert [r["grant_id"] for r in rows(out, "gates_incremental")] == ["INV-1"]
    assert len(rows(out, "cordis_incremental")) == 4  # two programmes share the fixture
    payload = manifest(out, "nih_incremental")["queries"][0]["payload"]
    assert payload["criteria"]["award_notice_date"] == {
        "from_date": "2026-11-01", "to_date": "2026-11-30"}


def test_schema_drift_fails_without_a_partial_csv(tmp_path):
    def drifted(url, headers):
        if url.endswith("BMGF-Grants.csv"):
            return 200, {}, b"id,something\n1,2\n"
        return transport(url, headers)

    code, out = run(tmp_path, "--sources", "gates,cordis", t=drifted)
    assert code == 2
    assert not (out / "gates.csv").exists()
    assert manifest(out, "gates")["status"] == "failed"
    assert manifest(out, "cordis")["status"] == "ok"


def test_request_cap_fails_the_source(tmp_path):
    code, out = run(tmp_path, "--sources", "cordis", "--max-requests", "1")
    assert code == 2 and not (out / "cordis.csv").exists()


def test_nih_splits_windows_over_the_paging_limit(monkeypatch):
    monkeypatch.setattr(fg, "NIH_MAX", 2)
    monkeypatch.setattr(fg, "NIH_PAGE", 2)

    class Fake:
        def post_json(self, url, payload):
            window = payload["criteria"].get("award_notice_date")
            ids = [1, 2, 3] if not window else (
                [1, 2] if window["from_date"] == "2025-10-01" else [3])
            return {"meta": {"total": len(ids)},
                    "results": [{"appl_id": i} for i in ids[payload["offset"]:][:2]]}

    gaps = []
    criteria = {"advanced_text_search": {"search_text": "x"}}
    window = (fg.dt.date(2025, 10, 1), fg.dt.date(2026, 9, 30))
    found = list(fg.nih_search(Fake(), "u", criteria, window, gaps))
    assert sorted(p["appl_id"] for p in found) == [1, 2, 3] and not gaps


def test_gates_is_off_unless_named_with_a_file(tmp_path):
    assert "gates" not in fg.parse_args(["--month", "2026-11"]).sources
    assert fg.DEFAULT_CONFIG["gates_url"] == ""


def test_grant_matching_follows_the_term_lists():
    conditions = fg.load_conditions(HERE.parents[1] / "config" / "conditions_top100.json")
    matchers = fg.Matchers(conditions)

    def found(text):
        return {cid for cid, _ in matchers.match(text)}

    assert "parkinson-disease" in found("Markers of Parkinson\u2019s disease")
    assert "hiv-aids" in found("HIV-1 reservoirs")
    assert "melanoma-skin" in found("Metastatic melanoma cells")
    assert "diabetes-mellitus" not in found("Water balance in diabetes insipidus")
    assert "depressive-disorders" not in found("Opioid respiratory depression")
    assert "hodgkin-lymphoma" not in found("A trial in non-Hodgkin lymphoma")
    # The quick word test never hides a match the matcher would make.
    cases = json.loads((HERE.parent / "data" / "matching_cases.json").read_text())
    by_id = {c["id"]: fg.condition_matcher(c) for c in conditions}
    missed = [c for c in cases if c["condition"] in by_id
              and bool(by_id[c["condition"]].search(c["text"])) != (c["condition"] in found(c["text"]))]
    assert not missed


def test_long_nih_queries_are_split():
    terms = [f"a long condition wording number {i}" for i in range(80)]
    queries = fg.nih_queries(terms)
    assert len(queries) > 1 and all(len(q) <= fg.NIH_TEXT_MAX for q in queries)
    assert sum(q.count('"') for q in queries) == 2 * len(terms)


def test_stricter_count_needs_the_title_or_two_sentences():
    matchers = fg.Matchers(fg.load_conditions(HERE.parents[1] / "config" / "conditions_top100.json"))
    assert matchers.strict("asthma", "Asthma in children", "") == 1
    assert matchers.strict("asthma", "Lung study", "We study asthma.") == 0
    assert matchers.strict("asthma", "Lung study", "We study asthma. Asthma is common.") == 1
