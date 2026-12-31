"""Offline tests for the India directory reader. All text is invented; the line layout
copies the masked probe of the real PDF (probe_dst2.log)."""
import csv
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "scripts"))

import fetch_grants as fg  # noqa: E402
import fetch_india as india  # noqa: E402

HEAD = ["Directory  of Extramural Research & Development Projects : 2022-23", "Sl ", "No.",
        "Title of Project ", "Agency -", "Scheme", "Cost  ", "(Rs.in ", "Lakh)", "Duration",
        "(in ", "Months)", "Investigator, Gender (M / F), Name and address ", "City/ State",
        "MAJOR SUBJECT AREA :    MEDICAL SCIENCES"]
SECRETS = ["Zzname", "Qqperson", "Zzstreet", "Zzcity"]


def project(serial, title, agency="ICMR-Adhoc", cost="29.43", months="36", gender="M",
            institute="ICMR-National Institute of Malaria Research",
            place="Zzcity - 110 077  Delhi"):
    return [*title, f"{months}{serial} {agency} {cost}Zzname,Q.Q., Dr.  ({gender}) ",
            institute, "Zzstreet 12, Sector 8", *([place] if place else [])]


def page(*projects, head=HEAD):
    return "\n".join([*head, *(line for p in projects for line in p)])


def parse(*pages):
    records, details = india.parse_pages(list(pages))
    return records, details["stats"]


def test_reads_fields_and_no_personal_data():
    records, stats = parse(
        page(project(1, ["Vector control for ", "malaria in rural ", "districts"]),
             project(2, ["Role of 25-", "hydroxy vitamin D"], "DBT-R&D", "1,136.82", "120")),
        page(project(3, ["COVID-19 follow up"], "DST-SERB-POWER", "7.5", "6", "F")))
    assert [(r["serial"], r["months"], r["agency"], r["cost_lakh"]) for r in records] == [
        (1, 36, "ICMR", 29.43), (2, 120, "DBT", 1136.82), (3, 6, "DST", 7.5)]
    assert [r["title"] for r in records] == [
        "Vector control for malaria in rural districts", "Role of 25-hydroxy vitamin D",
        "COVID-19 follow up"]
    assert records[2]["scheme"] == "DST-SERB-POWER"
    assert set(records[0]) == {"serial", "months", "agency", "scheme", "cost_lakh", "title"}
    assert not any(s in json.dumps(records) for s in SECRETS)
    assert stats["missing_serials"] == 0 and stats["total_cost_crore"] == 11.74


@pytest.mark.parametrize("digits,previous,expected", [
    ("36241", 240, (241, 36)), ("362464", 2463, (2464, 36)), ("120241", 240, (241, 120)),
    ("6241", 240, (241, 6)), ("123", 2, (3, 12)), ("123", 22, (23, 1)),
    ("241", 240, (241, None)), ("36243", 240, (243, 36)),       # two projects missed
    ("36240", 240, None), ("12005", 4, None)])
def test_months_and_serial_run_together(digits, previous, expected):
    assert india.split_serial(None, digits, previous, india.MAX_GAP) == expected


def test_title_is_blank_when_the_address_has_no_pin():
    records, stats = parse(page(
        project(1, ["First"], place=""), project(2, ["Second"]), project(3, ["Third"])))
    assert [r["title"] for r in records] == ["First", "", "Third"]
    assert stats["titles_read"] == 2


def test_address_running_over_the_page_does_not_enter_the_title():
    over = project(1, ["First"])
    records, _ = parse(page(over[:-1]), page([over[-1]], project(2, ["Second"])))
    assert [r["title"] for r in records] == ["First", "Second"]
    records, _ = parse(page(over[:-1]), page(["Zzcity"], project(2, ["Second"])))
    assert records[1]["title"] == ""


def test_state_wrapping_wrapped_scheme_and_heading_inside_a_page():
    records, _ = parse(page(
        project(1, ["First"], place="Zzcity - 744 101  Andaman and Nicobar"), ["Islands"],
        ["Second", "362 DST-Long Scheme ", "Name 2.0 12.50Zzname,Q., Dr.  (F) ", "Institute",
         "Zzcity - 700 010  West Bengal"],
        ["MAJOR SUBJECT AREA :    CHEMICAL SCIENCES"],
        ["Third title363 ICMR 10.00Zzname,Q., Dr.  (M) Dept 3", "Zzcity - 700 010  West Bengal"],
        project(4, ["Fourth"], agency="XYZ-New")))
    assert [r["title"] for r in records] == ["First", "Second", "Third title", "Fourth"]
    assert [r["cost_lakh"] for r in records] == [29.43, 12.5, 10.0, 29.43]
    assert records[1]["scheme"] == "DST-Long Scheme Name 2.0"
    assert records[3]["agency"] == ""


def test_number_without_decimals_is_not_taken_as_cost():
    records, stats = parse(page(project(1, ["First"], agency="DST-FIST", cost="2022")))
    assert records[0]["cost_lakh"] is None and stats["costs_read"] == 0


def test_repeated_listing_is_rejected_not_counted_twice():
    one = page(project(1, ["First"]), project(2, ["Second"]))
    records, stats = parse(one, one)
    assert len(records) == 2 and stats["project_lines_rejected"] == 2


def test_mask_hides_words_and_address_digits():
    text = "\n".join(map(india.mask, page(project(1, ["Malaria title"])).splitlines()))
    assert "361 ICMR-W 29.43W,W.W., W.  (W)" in text
    assert "W - 999 999  W" in text and "110" not in text
    assert not any(s in text for s in [*SECRETS, "Malaria", "(M)"])
    assert india.mask("\u0939\u093f\u0928") == "???" or "\u093f" not in india.mask("\u0939\u093f\u0928")


# --- whole run ----------------------------------------------------------------

@pytest.fixture
def setup(tmp_path, monkeypatch):
    conditions = tmp_path / "conditions.json"
    conditions.write_text(json.dumps([
        {"id": "malaria", "name": "malaria", "synonyms": []},
        {"id": "breast_cancer", "name": "breast cancer", "synonyms": []}]))
    fx = tmp_path / "fx.csv"
    fx.write_text("Date,USD,INR,\n2026-11-30,1.20,100.0,\n")
    pdf = tmp_path / "in.pdf"
    pdf.write_bytes(b"%PDF-1.7 fake")
    pages = [page(project(1, ["Vector control for ", "malaria"], cost="10.00"),
                  project(2, ["Breast cancer after malaria"], cost="20.00")),
             page(project(3, ["Soil physics"], "DST-SERB", "30.00"),
                  project(4, ["Malaria vaccines"], "DBT-R&D", "40.00"))]
    monkeypatch.setattr(india, "read_pdf", lambda path: pages)
    monkeypatch.setattr(india, "PUBLISHED", {
        "projects": 4, "cost_crore": 1.0, "by_agency": {"ICMR": 2}})
    out = tmp_path / "out"
    argv = ["--month", "2026-11", "--conditions", str(conditions), "--out", str(out),
            "--raw", str(tmp_path / "raw"), "--pdf-file", str(pdf), "--fx-file", str(fx)]
    return out, argv, pages


def test_run_writes_aggregates_only(setup, capsys):
    out, argv, _ = setup
    assert india.main(argv) == 0
    text = (out / "dst_india.csv").read_text()
    rows = list(csv.DictReader(text.splitlines()))
    assert list(rows[0]) == fg.COLUMNS
    got = {(r["condition_id"], r["funder_name"]): r for r in rows}
    assert set(got) == {("malaria", "India: ICMR"), ("malaria", "India: DBT"),
                        ("breast_cancer", "India: ICMR")}
    row = got[("malaria", "India: ICMR")]
    assert row["grant_count"] == "2" and float(row["amount_reported"]) == 3_000_000
    assert float(row["total_commitment_usd"]) == 36_000
    assert (row["reported_currency"], row["funder_country"], row["recipient_country"],
            row["fiscal_year"], row["title"], row["recipient_name"]) == (
                "INR", "IN", "IN", "2022", "", "")
    raw = (out / "dst_india.manifest.json").read_text()
    manifest = json.loads(raw)
    assert manifest["status"] == "ok" and manifest["redistribution"] == "aggregates_only"
    assert manifest["parsed"]["projects"] == 4
    assert manifest["parsed_share_of_published"] == {"projects": 1.0, "cost": 1.0}
    printed = capsys.readouterr()
    assert not any(s in text + raw + printed.out + printed.err for s in SECRETS)


@pytest.mark.parametrize("published", [
    {"projects": 5, "cost_crore": 1.0, "by_agency": {}},
    {"projects": 4, "cost_crore": 2.0, "by_agency": {}}])
def test_far_from_published_totals_fails(setup, monkeypatch, capsys, published):
    out, argv, _ = setup
    out.mkdir()
    (out / "dst_india.csv").write_text("old")
    monkeypatch.setattr(india, "PUBLISHED", published)
    assert india.main(argv) == 2
    assert not (out / "dst_india.csv").exists()
    manifest = json.loads((out / "dst_india.manifest.json").read_text())
    assert manifest["status"] == "failed" and "published" in manifest["error"]
    printed = capsys.readouterr()
    assert "masked" in printed.out
    assert not any(s in printed.out + printed.err for s in [*SECRETS, "Vector", "Malaria"])


def test_no_projects_fails(setup, monkeypatch, capsys):
    out, argv, _ = setup
    monkeypatch.setattr(india, "read_pdf", lambda path: ["Zzname only", ""])
    assert india.main(argv) == 2
    assert "Zzname" not in "".join(capsys.readouterr())


def test_library_errors_do_not_quote_the_page(setup, monkeypatch, capsys):
    out, argv, _ = setup

    def broken(path):
        raise ValueError("bad text Zzname")
    monkeypatch.setattr(india, "read_pdf", broken)
    assert india.main(argv) == 2
    assert "Zzname" not in "".join(capsys.readouterr())
    assert "Zzname" not in (out / "dst_india.manifest.json").read_text()


def test_probe_writes_nothing(setup, capsys):
    out, argv, _ = setup
    assert india.main([*argv, "--probe", "--probe-pages", "0"]) == 0
    printed = capsys.readouterr().out
    assert "page 0, masked" in printed and not any(s in printed for s in SECRETS)
    assert not out.exists()


def test_download_is_not_kept(setup, monkeypatch, tmp_path):
    out, argv, _ = setup
    at = argv.index("--pdf-file")
    del argv[at:at + 2]
    calls = []

    def transport(url, headers):
        calls.append(url)
        return 200, {}, b"%PDF-1.7 fake"
    assert india.main(argv, transport=transport) == 0
    assert calls == [india.PDF_URL]
    assert not [p for p in (tmp_path / "raw").rglob("*") if p.is_file()]


def test_real_pdf_reader(tmp_path):
    pypdf = pytest.importorskip("pypdf")
    path = tmp_path / "blank.pdf"
    writer = pypdf.PdfWriter()
    writer.add_blank_page(100, 100)
    writer.write(path)
    assert india.read_pdf(path) == [""]
    path.write_bytes(b"<html>")
    with pytest.raises(india.LayoutError):
        india.read_pdf(path)
