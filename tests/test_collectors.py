"""Offline tests. All API responses below are synthetic, shaped after the documented
formats; they are not real data and do not prove the live schemas."""
import csv
import io
import json
import sys
import urllib.parse
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import atlas_common as common  # noqa: E402
import fetch_ema  # noqa: E402
import fetch_fda  # noqa: E402
import fetch_openalex  # noqa: E402

CONDITIONS = [
    {"id": "breast_cancer", "name": "Breast cancer", "synonyms": ["breast carcinoma"]},
    {"id": "prostate_cancer", "name": "Prostate cancer", "synonyms": []},
]


def no_sleep(_):
    return None


@pytest.fixture
def config(tmp_path):
    path = tmp_path / "conditions.json"
    path.write_text(json.dumps(CONDITIONS))
    return path


def run(module, config, tmp_path, transport, *extra):
    month = [] if "--month" in extra else ["--month", "2026-11"]
    return module.main(["--conditions", str(config), "--out", str(tmp_path / "out"),
                        "--raw", str(tmp_path / "raw"), *month, *extra],
                       transport=transport, sleep=no_sleep)


def read(tmp_path, name):
    folder = tmp_path / "out"
    with (folder / f"{name}.csv").open() as handle:
        rows = list(csv.DictReader(handle))
    return rows, json.loads((folder / f"{name}.manifest.json").read_text())


def ok(payload, headers=None):
    return 200, headers or {}, json.dumps(payload).encode()


# --- shared helpers ------------------------------------------------------------

def test_secrets_are_redacted():
    url = common.redact_url("https://user:pw" + "@" + "api.openalex.org/works?api_key=SECRET&page=2")
    assert "SECRET" not in url and "pw" not in url and url.endswith("?page=2")


def test_dotenv(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENALEX_API_KEY", raising=False)
    (tmp_path / ".env").write_text("export OPENALEX_API_KEY='abc'\n")
    assert common.read_env("OPENALEX_API_KEY", tmp_path / ".env") == "abc"


def test_month_window_crosses_year():
    assert common.month_window("2027-01", 2) == [
        ("2026-12", "2026-12-01", "2026-12-31"), ("2027-01", "2027-01-01", "2027-01-31")]


def test_short_abbreviations_dropped():
    terms = common.condition_terms({"name": "Multiple sclerosis", "synonyms": ["MS", "COPD"]})
    assert terms == ["Multiple sclerosis"]


def test_negation_and_sex_words():
    pattern = common.term_regex(["breast cancer"])
    found = common.analyse_indication(
        "Treatment of breast cancer in postmenopausal women. Not for men.", pattern)
    assert found["female"] and not found["male"] and not found["negated"]
    assert common.analyse_indication("Not indicated for breast cancer.", pattern)["negated"]
    assert common.analyse_indication("Treatment of asthma.", pattern) is None


def test_exhausted_budget_is_not_retried():
    calls = []

    def transport(url, headers):
        calls.append(url)
        return 429, {}, b'{"error": "daily_budget"}'

    with pytest.raises(common.BudgetExhausted):
        common.Client(transport=transport, sleep=no_sleep).get("https://example.org/a")
    assert len(calls) == 1


# --- OpenAlex ------------------------------------------------------------------

def openalex_transport(log):
    def transport(url, headers):
        log.append((url, headers))
        params = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
        group = params.get("group_by", "")
        keys = {"publication_year": ["2025", "2024"], "open_access.is_oa": ["1", "0"],
                "authorships.countries:include_unknown":
                    ["https://openalex.org/countries/US", "unknown"],
                "topics.id": ["https://openalex.org/T10001"]}.get(group, [])
        return ok({"meta": {"count": 10, "next_cursor": None},
                   "group_by": [{"key": k, "key_display_name": k, "count": 5} for k in keys]})
    return transport


def test_openalex_full(tmp_path, config, monkeypatch):
    monkeypatch.setenv("OPENALEX_API_KEY", "SECRET")
    log = []
    assert run(fetch_openalex, config, tmp_path, openalex_transport(log)) == 0
    rows, manifest = read(tmp_path, "openalex")
    assert {r["query_variant"] for r in rows} == set(fetch_openalex.VARIANTS)
    assert {r["key"] for r in rows if r["metric"] == "country"} == {"US", "unknown"}
    assert {r["key"] for r in rows if r["metric"] == "open_access"} == {"true", "false"}
    assert all(r["condition_id"] and r["snapshot_id"] == "2026-11" and r["source_url"]
               for r in rows)
    assert manifest["complete"] and len(manifest["requests"]) == len(log) == 16
    assert log[0][1]["Authorization"] == "Bearer SECRET"
    assert "SECRET" not in json.dumps(manifest) and all("SECRET" not in u for u, _ in log)


def test_openalex_resume_and_budget(tmp_path, config, monkeypatch):
    monkeypatch.setenv("OPENALEX_API_KEY", "k")
    log = []
    assert run(fetch_openalex, config, tmp_path, openalex_transport(log),
               "--max-cost-usd", "0.01") == 2
    _, manifest = read(tmp_path, "openalex")
    assert manifest["conditions_pending"] == ["prostate_cancer"] and not manifest["complete"]
    assert run(fetch_openalex, config, tmp_path, openalex_transport(log),
               "--max-cost-usd", "0.01") == 0
    assert len(log) == 16  # cached responses are not requested again


def test_openalex_continues_after_the_daily_allowance(tmp_path, config, monkeypatch):
    monkeypatch.setenv("OPENALEX_API_KEY", "k")
    log = []
    answer = openalex_transport(log)

    def allowance(url, headers):
        if len(log) >= 8:  # one condition done, then the allowance is used up
            return 429, {}, b'{"message": "Insufficient budget"}'
        return answer(url, headers)

    assert run(fetch_openalex, config, tmp_path, allowance) == 2
    _, manifest = read(tmp_path, "openalex")
    assert manifest["stopped_reason"] == "daily budget exhausted"
    assert manifest["conditions_done"] == 1
    assert run(fetch_openalex, config, tmp_path, openalex_transport(log)) == 0
    rows, manifest = read(tmp_path, "openalex")
    assert manifest["complete"] and manifest["stopped_reason"] is None
    assert len(log) == 16 and len({url for url, _ in log}) == 16  # nothing fetched twice
    assert len({r["condition_id"] for r in rows}) == 2


def test_openalex_incremental(tmp_path, config, monkeypatch):
    monkeypatch.setenv("OPENALEX_API_KEY", "k")
    log = []
    assert run(fetch_openalex, config, tmp_path, openalex_transport(log),
               "--mode", "incremental") == 0
    rows, _ = read(tmp_path, "openalex_incremental")
    totals = [r for r in rows if r["metric"] == "month_total"]
    assert len(totals) == 10 and totals[0]["window_end"] == "2026-11-30"
    assert "from_publication_date:2026-11-01" in log[0][0]


def test_openalex_without_key_skips(tmp_path, config, monkeypatch, capsys):
    monkeypatch.delenv("OPENALEX_API_KEY", raising=False)
    monkeypatch.chdir(tmp_path)  # no .env here
    log = []
    assert run(fetch_openalex, config, tmp_path, openalex_transport(log)) == 3
    assert not log and len(capsys.readouterr().err.strip().splitlines()) == 1


def test_default_out_folder():
    args = fetch_ema.parse_args(["--month", "2026-11"])
    assert args.out == Path("data/snapshots/2026-11")


def test_openalex_unreachable_aborts(tmp_path, config, monkeypatch):
    monkeypatch.setenv("OPENALEX_API_KEY", "k")
    with pytest.raises(common.FetchError):
        run(fetch_openalex, config, tmp_path, lambda u, h: (0, {}, b"tunnel failed"))


def test_openalex_query_stays_under_limit():
    condition = {"id": "x", "name": "Name", "synonyms": ["long synonym " * 20 + str(i)
                                                        for i in range(20)]}
    for variant in fetch_openalex.VARIANTS:
        assert len(fetch_openalex.build_query(condition, variant)[0]) <= 1500


# --- FDA -----------------------------------------------------------------------

def submission(kind, date, code=""):
    return {"submission_type": kind, "submission_status": "AP",
            "submission_status_date": date, "submission_class_code": code}


def fda_transport(url, headers):
    if url.endswith("download.json"):
        return ok({"results": {"drug": {"drugsfda": {
            "export_date": "2026-12-29",
            "partitions": [{"file": "https://download.open.fda.gov/x.json.zip"}]}}}})
    if url.endswith(".zip"):
        buffer = io.BytesIO()
        apps = [{"application_number": n, "sponsor_name": "ACME",
                 "products": [{"brand_name": "B", "marketing_status": "Prescription",
                               "active_ingredients": [{"name": "A"}]}],
                 "submissions": [submission("ORIG", "20200115"),
                                 submission("SUPPL", "20261110", "EFFICACY")]}
                for n in ("NDA000001", "BLA000002")]
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr("x.json", json.dumps({"results": apps}))
        return 200, {}, buffer.getvalue()
    if "breast" not in url:
        return 404, {}, b'{"error": {"code": "NOT_FOUND"}}'
    label = {"set_id": "s", "effective_time": "20260101",
             "indications_and_usage": ["For breast cancer in adult women."],
             "openfda": {"application_number": ["NDA000001", "M020"]}}
    if "search_after" not in url:
        return ok({"meta": {"results": {"total": 2}}, "results": [label]},
                  {"Link": '<https://api.fda.gov/drug/label.json?search=breast&search_after=1'
                           '&api_key=LEAK>; rel="next"'})
    return ok({"meta": {"results": {"total": 2}}, "results": [label]})


def test_fda_full_and_incremental(tmp_path, config):
    assert run(fetch_fda, config, tmp_path, fda_transport) == 0
    rows, manifest = read(tmp_path, "fda")
    assert [(r["condition_id"], r["application_number"]) for r in rows] == [
        ("breast_cancer", "NDA000001")]
    assert rows[0]["original_approval_date"] == "2020-01-15"
    assert rows[0]["indication_sex_terms"] == "female_only"
    assert rows[0]["source_url"].startswith("https://api.fda.gov/")
    assert manifest["coverage"]["nda_bla_with_original_approval"] == 2
    assert manifest["coverage"]["nda_bla_mapped_to_a_condition"] == 1
    assert manifest["coverage"]["label_matches_without_approval_record"] == 1
    assert "LEAK" not in json.dumps(manifest)
    assert [r["application_number"] for r in read(tmp_path, "fda_unmapped")[0]] == ["BLA000002"]
    events, _ = read(tmp_path, "fda_incremental")
    assert [(e["event_type"], e["event_date"]) for e in events] == [
        ("efficacy_supplement", "2026-11-10")]


# --- EMA -----------------------------------------------------------------------

def medicine(name, indication, mesh="", category="Human", date="05/11/2026"):
    return {"category": category, "name_of_medicine": name, "therapeutic_indication": indication,
            "therapeutic_area_mesh": mesh, "medicine_url": f"https://www.ema.europa.eu/{name}",
            "medicine_status": "Authorised", "marketing_authorisation_date": date}


def ema_transport(url, headers):
    return ok({"meta": {"timestamp": "2026-12-30T05:00:00Z"}, "data": [
        medicine("a", "Treatment of metastatic breast cancer in women."),
        medicine("b", "Advanced disease.", mesh="Prostate cancer; Neoplasm Metastasis",
                 date="01/02/2019"),
        medicine("c", "Breast cancer in dogs.", category="Veterinary"),
        medicine("d", "Should not be used in breast cancer."),
    ]})


def test_ema(tmp_path, config):
    assert run(fetch_ema, config, tmp_path, ema_transport) == 0
    rows, manifest = read(tmp_path, "ema")
    assert [(r["condition_id"], r["name_of_medicine"], r["mapping_status"]) for r in rows] == [
        ("breast_cancer", "a", "mapped"), ("breast_cancer", "d", "needs_review"),
        ("prostate_cancer", "b", "mapped")]
    assert manifest["coverage"]["human_medicines"] == 3
    assert manifest["coverage"]["human_mapped_to_a_condition"] == 2
    assert [r["name_of_medicine"] for r in read(tmp_path, "ema_incremental")[0]] == ["a", "d"]


def test_ema_format_drift_fails_loudly():
    with pytest.raises(common.FetchError):
        fetch_ema.parse_payload({"data": [{"Name": "x"}]})
