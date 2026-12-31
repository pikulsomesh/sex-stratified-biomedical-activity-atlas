"""Condition matching: term lists, look-alikes and the failures the reviews found.
The sentences are written for the tests; they are not records from any source."""
import csv
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import atlas_common as common  # noqa: E402
import audit_matching  # noqa: E402
import fetch_fda  # noqa: E402

CONDITIONS = {c["id"]: c for c in common.load_conditions(ROOT / "config/conditions_top100.json")}
CASES = json.loads((ROOT / "tests/data/matching_cases.json").read_text(encoding="utf-8"))
MATCHERS = {}


def matches(condition_id: str, text: str) -> bool:
    matcher = MATCHERS.setdefault(condition_id,
                                  common.condition_matcher(CONDITIONS[condition_id]))
    return bool(matcher.search(text))


@pytest.mark.parametrize("case", CASES, ids=lambda c: f"{c['condition']}: {c['text'][:50]}")
def test_case(case):
    assert matches(case["condition"], case["text"]) is case["match"]


REVIEW_FAILURES = [
    ("parkinson-disease", "treatment of Parkinson\u2019s disease", True),
    ("hiv-aids", "for the treatment of HIV-1 infection in adults", True),
    ("melanoma-skin", "unresectable or metastatic melanoma", True),
    ("alcohol-use-disorders", "treatment of alcohol dependence", True),
    ("uterine-fibroids", "heavy bleeding associated with uterine leiomyomas", True),
    ("sjogren-syndrome", "Sj\u00f6gren\u2019s Syndrome", True),
    ("hashimoto-thyroiditis", "Hashimoto's thyroiditis", True),
    ("endometrial-cancer", "advanced endometrial carcinoma", True),
    ("maternal-conditions", "prevention of postpartum hemorrhage", True),
    ("depressive-disorders", "may cause respiratory depression", False),
    ("diabetes-mellitus", "central diabetes insipidus", False),
    ("hodgkin-lymphoma", "relapsed non-Hodgkin lymphoma", False),
    ("migraine", "non-migraine headache", False),
    ("melanoma-skin", "non-melanoma skin cancer", False),
    ("systemic-lupus-erythematosus", "wolf (Canis lupus) distribution", False),
]


@pytest.mark.parametrize("condition_id,text,expected", REVIEW_FAILURES)
def test_review_failures(condition_id, text, expected):
    assert matches(condition_id, text) is expected


def test_negation_is_limited_to_its_clause():
    pattern = common.condition_matcher(CONDITIONS["fibromyalgia"])
    assert common.analyse_indication("Not shown to be effective in fibromyalgia.",
                                     pattern)["negated"]
    assert not common.analyse_indication(
        "Indicated for fibromyalgia, but not for children.", pattern)["negated"]
    assert common.analyse_indication(
        "Indicated for neuropathic pain but has not been shown to be effective in fibromyalgia.",
        pattern)["negated"]


def test_term_lists_name_known_conditions():
    assert set(common.term_lists()) <= set(CONDITIONS)


def test_heldout_sentences():
    """Sentences written without sight of the term lists. A floor, not a measurement
    of precision on real records; do not tune the lists against this file."""
    cases = json.loads((ROOT / "tests/data/matching_heldout.json").read_text(encoding="utf-8"))
    wanted = [c for c in cases if c["match"]]
    found = sum(matches(c["condition"], c["text"]) for c in wanted)
    assert found / len(wanted) >= 0.80
    assert not [c for c in cases if not c["match"] and matches(c["condition"], c["text"])]


def test_audit_compares_old_and_new(tmp_path):
    payload = {"data": [
        {"category": "Human", "name_of_medicine": name, "medicine_url": "https://www.ema.europa.eu/x",
         "therapeutic_indication": text} for name, text in (
            ("a", "Treatment of Parkinson\u2019s disease."),
            ("b", "Relief of respiratory symptoms; may cause respiratory depression."))]}
    config = tmp_path / "c.json"
    config.write_text(json.dumps([CONDITIONS["parkinson-disease"],
                                  CONDITIONS["depressive-disorders"]]))
    assert audit_matching.main(
        ["--month", "2026-11", "--sources", "ema", "--conditions", str(config),
         "--out", str(tmp_path / "out"), "--raw", str(tmp_path / "raw")],
        transport=lambda url, headers: (200, {}, json.dumps(payload).encode())) == 0
    with (tmp_path / "out" / "matching_counts.csv").open() as handle:
        counts = {r["condition_id"]: (r["before"], r["after"]) for r in csv.DictReader(handle)}
    assert counts == {"parkinson-disease": ("0", "1"), "depressive-disorders": ("1", "0")}


def test_drug_label_search_is_ascii_only():
    """openFDA refuses accented search text."""
    search = fetch_fda.label_search({"id": "x", "name": "Sj\u00f6gren\u2019s syndrome",
                                     "synonyms": ["Sjogren's syndrome"]})
    assert search.isascii() and search.count("Sjogren's syndrome") == 1


def test_prevention_disclaimers_are_negations():
    text = "Diuretics do not prevent development of toxemia of pregnancy and there is no satisfactory evidence."
    assert common.analyse_indication(text, common.term_regex(["toxemia of pregnancy"]))["negated"]


def test_every_paper_query_variant_searches_the_same_terms():
    from pipeline_common import load_conditions
    import fetch_openalex
    for condition in load_conditions():
        used = {tuple(fetch_openalex.build_query(condition, v)[1]) for v in fetch_openalex.VARIANTS}
        assert len(used) == 1, condition["id"]
