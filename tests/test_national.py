"""Offline tests for the Canadian, Norwegian and Swiss readers. All records are invented;
the column names are those of the live files."""
import csv
import io
import json
import sys
from pathlib import Path

import openpyxl
import pytest

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "scripts"))

import fetch_grants as fg  # noqa: E402
import fetch_national as nat  # noqa: E402


@pytest.fixture
def setup(tmp_path):
    conditions = tmp_path / "conditions.json"
    conditions.write_text(json.dumps({"conditions": [
        {"id": "malaria", "name": "Malaria", "synonyms": []},
        {"id": "asthma", "name": "Asthma", "synonyms": []}]}))
    fx = tmp_path / "fx.csv"
    fx.write_text("Date,USD,CAD,NOK,CHF,\n2026-11-30,1.20,1.60,12.0,0.96,\n")
    out = tmp_path / "out"
    argv = ["--month", "2026-11", "--conditions", str(conditions), "--out", str(out),
            "--raw", str(tmp_path / "raw"), "--fx-file", str(fx)]
    return out, argv, tmp_path


def read(out, source):
    return list(csv.DictReader((out / f"{source}.csv").read_text().splitlines()))


def workbook(rows):
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.append([nat.CIHR_COLUMNS[0], nat.CIHR_COLUMNS[1], "FamilyName_NomFamille",
                  *nat.CIHR_COLUMNS[2:]])
    for ref, year, paid, title, abstract in rows:
        sheet.append([ref, year, "Zzname", paid, title, abstract])
    data = io.BytesIO()
    book.save(data)
    return data.getvalue()


def test_canada_reads_yearly_files_only(setup):
    out, argv, _ = setup
    names = ["CIHR Investments 2024-25", "CIHR Investments 2025-26",
             "CIHR Investments 2026-27 Q2", "CIHR Investments 2000-01",
             "ARCHIVE - CIHR Investments 2000-01 to 2022-23", "Metadata (data dictionary)"]
    listing = {"result": {"resources": [{"name": n, "url": f"https://x/{i}"}
                                        for i, n in enumerate(names)]}}
    files = {"https://x/0": workbook([("A_1", 202425, 16000, "Malaria vectors", "")]),
             "https://x/1": workbook([("A_1", 202526, 32000, "Malaria vectors", ""),
                                      ("B_1", 202526, 1600, "Lungs", "Childhood asthma"),
                                      ("C_1", 202526, 5, "Soil", "Physics")])}
    calls, waits = [], []

    def transport(url, headers):
        calls.append(url)
        return 200, {}, (json.dumps(listing).encode() if url == nat.CIHR_API else files[url])
    assert nat.main([*argv, "--source", "cihr"], transport=transport, sleep=waits.append) == 0
    assert calls == [nat.CIHR_API, "https://x/0", "https://x/1"]
    assert waits == [20, 20]
    rows = read(out, "cihr")
    assert list(rows[0]) == fg.COLUMNS
    malaria = [r for r in rows if r["condition_id"] == "malaria"]
    assert {r["grant_id"] for r in malaria} == {"A_1"}
    assert [float(r["annual_award_usd"]) for r in malaria] == [12000, 24000]
    assert {r["fiscal_year"] for r in rows} == {"2024", "2025"}
    assert "Zzname" not in (out / "cihr.csv").read_text()


def test_norway_keeps_awards_in_the_window(setup):
    out, argv, _ = setup
    head = "prosjektnummer,prosjekttittel,prosjektstart,prosjektleder,tildelt_belop\n"
    body = head + ('1,Malaria i Afrika,2024-01-01,Zzname,1200000\n'
                   '2,Malaria avslag,2024-01-01,Zzname,0.0\n'
                   '3,Gammel malaria,2015-01-01,Zzname,100\n'
                   '4,"Asthma, barn",2026-05-01,Zzname,600\n')

    def transport(url, headers):
        assert url == nat.RCN_URL
        return 200, {}, body.encode()
    assert nat.main([*argv, "--source", "rcn"], transport=transport) == 0
    rows = read(out, "rcn")
    assert [(r["condition_id"], r["grant_id"]) for r in rows] == [("asthma", "4"),
                                                                 ("malaria", "1")]
    assert float(rows[1]["total_commitment_usd"]) == 120000
    assert "Zzname" not in (out / "rcn.csv").read_text()


def test_switzerland_reads_a_saved_file_and_never_the_site(setup):
    out, argv, tmp_path = setup
    path = tmp_path / "grants.csv"
    path.write_text("\ufeff" + ";".join(nat.SNSF_COLUMNS) + ";ResponsibleApplicantName\n"
                    "7;Etude;Malaria study;;96000.00;2024-04-01T00:00:00Z;Kenya;Zzname\n",
                    encoding="utf-8")

    def transport(url, headers):
        raise AssertionError(url)
    assert nat.main([*argv, "--source", "snsf", "--file", str(path)],
                    transport=transport) == 0
    row = read(out, "snsf")[0]
    assert (row["funder_country"], row["recipient_country"]) == ("CH", "Kenya")
    assert float(row["total_commitment_usd"]) == 120000


def test_missing_columns_fail_without_a_table(setup):
    out, argv, _ = setup
    out.mkdir()
    (out / "rcn.csv").write_text("old")
    assert nat.main([*argv, "--source", "rcn"],
                    transport=lambda u, h: (200, {}, b"a,b\n1,2\n")) == 2
    assert not (out / "rcn.csv").exists()
    assert "missing columns" in json.loads((out / "rcn.manifest.json").read_text())["error"]
