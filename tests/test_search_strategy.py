"""Offline tests for the search terms and sex-word rules. Responses are synthetic."""
import csv
import json
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import atlas_common as common  # noqa: E402
import fetch_ema  # noqa: E402
import fetch_fda  # noqa: E402
import fetch_grants  # noqa: E402
import fetch_openalex  # noqa: E402
import fetch_pubmed  # noqa: E402
import sample_for_review  # noqa: E402

BREAST = {"id": "breast-cancer", "name": "Breast cancer", "synonyms": ["mammary cancer"],
          "is_cancer": True, "sex_basis": "prevalence_skew", "mesh_id": "D001943",
          "mesh_match": "exact"}


def test_parenthetical_names_are_split():
    terms = common.condition_terms(
        {"name": "Uterine corpus (endometrial) cancer", "is_cancer": True})
    assert "endometrial cancer" in terms and "Uterine corpus cancer" in terms
    assert "Hashimoto thyroiditis" in common.split_parenthetical(
        "Hashimoto (autoimmune) thyroiditis")


def test_cancer_wordings_and_plurals():
    terms = common.condition_terms(BREAST)
    assert terms[:2] == ["Breast cancer", "mammary cancer"]  # originals first
    assert {"Breast carcinoma", "cancer of the Breast"} <= set(terms)
    pattern = common.term_regex(terms)
    assert pattern.search("Breast neoplasms") and pattern.search("carcinoma of the breast")
    assert common.condition_terms({"name": "Migraine"}) == ["Migraine"]
    plain = common.condition_terms(BREAST, expand=False)
    assert "carcinoma of the breast" in plain and "Breast neoplasm" not in plain


def test_both_sexes_phrase():
    pattern = common.term_regex(["asthma"])
    found = common.analyse_indication("Asthma in patients of both sexes.", pattern)
    assert common.sex_label(found["female"], found["male"]) == "both"


def test_record_sex_terms_needs_repeats_in_abstracts():
    assert common.record_sex_terms("Asthma", "We enrolled women.") == "none"
    assert common.record_sex_terms("Asthma in women", "") == "female_only"
    assert common.record_sex_terms("Asthma", "women " * 4) == "female_only"
    assert common.record_sex_terms("Asthma", "We compare men and women.") == "both"


def test_openalex_variants():
    name_only, used = fetch_openalex.build_query(BREAST, "name_only")
    assert used == ["Breast cancer"] and "mammary" not in name_only
    assert '"women men"~8' in fetch_openalex.build_query(BREAST, "sexes_together")[0]
    assert '"sex factors"' in fetch_openalex.build_query(BREAST, "sex_analysis_terms")[0]


def test_openalex_sensitivity_mode(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENALEX_API_KEY", "k")
    config = tmp_path / "c.json"
    config.write_text(json.dumps([BREAST]))
    sent = []

    def transport(url, headers):
        sent.append(url)
        return 200, {}, json.dumps({"meta": {"count": 7}}).encode()

    assert fetch_openalex.main(
        ["--month", "2026-11", "--mode", "sensitivity", "--conditions", str(config),
         "--out", str(tmp_path / "out"), "--raw", str(tmp_path / "raw")],
        transport=transport, sleep=lambda _: None) == 0
    assert len(sent) == len(fetch_openalex.SENSITIVITY_VARIANTS)
    assert (tmp_path / "out" / "openalex_sensitivity.csv").is_file()


def test_label_sex_mention():
    assert fetch_fda.mentions_sex({}) == ""
    assert fetch_fda.mentions_sex(
        {"clinical_studies": ["No differences by sex were seen."]}) == "true"
    assert fetch_fda.mentions_sex({"clinical_studies": ["Adults were enrolled."]}) == "false"


def test_grant_columns_include_record_sex_terms():
    assert "record_sex_terms" in fetch_grants.COLUMNS
    matchers = fetch_grants.Matchers([BREAST])
    assert "Breast carcinoma" not in matchers.base["breast-cancer"]
    assert list(matchers.match("Study of breast carcinoma"))


def test_pubmed(tmp_path, monkeypatch):
    monkeypatch.setenv("NCBI_API_KEY", "SECRETKEY")
    config = tmp_path / "c.json"
    config.write_text(json.dumps([BREAST, {"id": "x", "name": "No heading"}]))

    def transport(url, headers):
        if "/lookup/label" in url:
            return 200, {}, b'["Breast Neoplasms"]'
        if "/lookup/details" in url:
            return 200, {}, json.dumps({"terms": [{"label": "Breast Cancer"},
                                                  {"label": "Mammary Neoplasms"}]}).encode()
        term = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))["term"]
        count = 100 if term.endswith('"humans"[mh]') else 40
        if "[tiab" in term:
            count = 80 if "[mh]" not in term else 60
        if term.endswith("medline[sb]") and "[tiab" not in term:
            count = 100
        return 200, {}, json.dumps({"esearchresult": {"count": str(count)}}).encode()

    assert fetch_pubmed.main(
        ["--month", "2026-11", "--conditions", str(config), "--out", str(tmp_path / "out"),
         "--raw", str(tmp_path / "raw")], transport=transport, sleep=lambda _: None) == 0

    def read(name):
        with (tmp_path / "out" / f"{name}.csv").open() as handle:
            return list(csv.DictReader(handle))

    overall = read("pubmed_checks")[0]
    assert overall["female_tag_share"] == "0.4000" and overall["text_recall_of_mesh"] == "0.6000"
    assert overall["text_precision_vs_mesh"] == "0.7500"
    assert [t["already_searched"] for t in read("mesh_terms")] == ["true", "false"]
    manifest = (tmp_path / "out" / "pubmed.manifest.json").read_text()
    assert "SECRETKEY" not in manifest and '"x"' in manifest


def test_pubmed_phrases_use_adjacency():
    assert fetch_pubmed.title_abstract("breast cancer") == '"breast cancer"[tiab:~0]'
    assert fetch_pubmed.title_abstract("asthma") == '"asthma"[tiab]'


def test_review_sample_is_repeatable(tmp_path):
    with (tmp_path / "fda.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, ["condition_id", "application_number", "mapping_status"])
        writer.writeheader()
        writer.writerows({"condition_id": "a", "application_number": f"NDA{i}",
                          "mapping_status": "mapped"} for i in range(9))
    first = sample_for_review.sample(tmp_path, 3)
    assert len(first) == 3 and first == sample_for_review.sample(tmp_path, 3)
