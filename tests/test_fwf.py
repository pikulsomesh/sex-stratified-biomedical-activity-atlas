"""Offline tests for the Austrian Science Fund reader. All records are invented; the field
names follow the FWF Open API documentation 1.1."""
import csv
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "scripts"))

import fetch_fwf as fwf  # noqa: E402
import fetch_grants as fg  # noqa: E402

KEY = "not-a-real-read-key"


def project(n, title, summary="", amount=100_000, date="2024-03-01", german=False):
    """Dotted names are single keys, as the live service returns them."""
    lang = "de" if german else "en"
    return {"id": f"obj{n}", "_str.grantdoi": f"10.0000/P{n}",
            f"_str.projecttitle.{lang}": title, f"_str.prproposalsummary.{lang}": summary,
            "_str.principalinvestigator.lastname": "Zzname",
            "_long.approvedamount": amount, "_date.approvaldate": date}


class Api:
    def __init__(self, projects, page=2):
        self.projects, self.page, self.calls = projects, page, []

    def __call__(self, url, headers):
        self.calls.append((url, headers))
        if url.endswith("/fwfkey"):
            return 200, {}, KEY.encode()
        assert headers["Authorization"] == f"Bearer {KEY}"
        offset = int(url.split("offset=")[1])
        return 200, {}, json.dumps({"results": self.projects[offset:offset + self.page],
                                    "total": len(self.projects)}).encode()


@pytest.fixture
def setup(tmp_path):
    conditions = tmp_path / "conditions.json"
    conditions.write_text(json.dumps({"conditions": [
        {"id": "malaria", "name": "Malaria", "synonyms": []},
        {"id": "asthma", "name": "Asthma", "synonyms": []}]}))
    fx = tmp_path / "fx.csv"
    fx.write_text("Date,USD,\n2026-11-30,1.20,\n")
    out = tmp_path / "out"
    argv = ["--month", "2026-11", "--conditions", str(conditions), "--out", str(out),
            "--raw", str(tmp_path / "raw"), "--fx-file", str(fx)]
    return out, argv, tmp_path


def test_reads_all_pages_and_writes_counts_only(setup, capsys):
    out, argv, tmp_path = setup
    api = Api([project(1, "Malaria parasites", amount=100_000),
               project(2, "Soil physics", "A study of malaria in the tropics", 50_000),
               project(3, "Asthma und Allergie", amount=10_000, date=1_704_067_200, german=True),
               project(4, "Alpine geology"),
               project(5, "Malaria long ago", date="2015-01-01")])
    assert fwf.main(argv, transport=api) == 0
    text = (out / "fwf.csv").read_text()
    rows = {(r["condition_id"], r["fiscal_year"]): r for r in csv.DictReader(text.splitlines())}
    assert set(rows) == {("malaria", "2024"), ("asthma", "2024")}
    malaria = rows[("malaria", "2024")]
    assert malaria["grant_count"] == "2" and float(malaria["total_commitment_usd"]) == 180_000
    assert (malaria["funder_country"], malaria["recipient_country"], malaria["title"],
            list(malaria)) == ("AT", "", "", fg.COLUMNS)
    manifest = (out / "fwf.manifest.json").read_text()
    assert json.loads(manifest)["projects_read"] == 5
    printed = capsys.readouterr()
    for secret in (KEY, "Zzname", "Malaria parasites"):
        assert secret not in text + manifest + printed.out + printed.err
    assert not list((tmp_path / "raw").rglob("*.body"))


def test_changed_field_names_fail_without_a_table(setup, capsys):
    out, argv, _ = setup
    out.mkdir()
    (out / "fwf.csv").write_text("old")
    assert fwf.main(argv, transport=Api([{"id": "a", "title": "Malaria"}])) == 2
    assert not (out / "fwf.csv").exists()
    manifest = json.loads((out / "fwf.manifest.json").read_text())
    assert manifest["status"] == "failed" and "title" in manifest["error"]


def test_refused_key_fails_and_is_not_printed(setup, capsys):
    out, argv, _ = setup
    assert fwf.main(argv, transport=lambda url, headers: (403, {}, b"<html>no</html>")) == 2
    assert "403" in capsys.readouterr().err
    assert not (out / "fwf.csv").exists()
