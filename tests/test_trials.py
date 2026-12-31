"""Offline tests with made-up study records."""
import csv
import json
import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import atlas_common as common  # noqa: E402
import fetch_trials as ft  # noqa: E402

CONDITIONS = common.load_conditions(ROOT / "config" / "conditions_top100.json")
GROUPS = ft.condition_groups(CONDITIONS, ROOT)


def study(nct, conditions, sex="ALL", phases=("PHASE3",), kind="INTERVENTIONAL", title="A study",
          mesh=()):
    return {"protocolSection": {
        "identificationModule": {"nctId": nct, "briefTitle": title},
        "conditionsModule": {"conditions": list(conditions)},
        "eligibilityModule": {"sex": sex},
        "designModule": {"studyType": kind, "phases": list(phases)},
        "statusModule": {"startDateStruct": {"date": "2020-03"}},
        "sponsorCollaboratorsModule": {"leadSponsor": {"class": "INDUSTRY"}},
        "contactsLocationsModule": {"locations": [{"country": "United States"}]}},
        "derivedSection": {"conditionBrowseModule": {"meshes": [{"id": m} for m in mesh]}}}


class Matching(unittest.TestCase):
    def test_index_agrees_with_every_matcher(self):
        """The first-word shortcut must not lose a match."""
        index = ft.Index(CONDITIONS, common)
        texts = []
        for c in CONDITIONS:
            lists = common.lists_for(c)
            for term in [*common.condition_terms(c), *lists.get("abbreviations", [])]:
                texts += [term, term.upper(), f"Patients with {term}s", term.replace(" ", "-")]
        random.Random(1).shuffle(texts)
        for text in texts[:2500]:
            brute = frozenset(i for i, m in index.matchers.items() if m.search(text))
            self.assertEqual(index.match(text), brute, text)

    def test_a_study_adds_to_the_right_columns(self):
        row = ft.flatten(study("NCT1", ["Breast Cancer"], sex="FEMALE", phases=("PHASE2", "PHASE3")))
        flags = ft.flags(row)
        for name in ("studies", "interventional", "female_only", "phase2", "phase3", "industry",
                     "us_site", "recent", "us_recent"):
            self.assertIn(name, flags)
        self.assertNotIn("all_sexes", flags)

    def test_observational_studies_are_not_trials(self):
        row = ft.flatten(study("NCT2", ["Asthma"], kind="OBSERVATIONAL"))
        self.assertEqual(ft.flags(row), ["studies", "observational"])


class Run(unittest.TestCase):
    def fake(self, studies, total):
        def get(url):
            if url.endswith("/version"):
                return {"apiVersion": "2", "dataTimestamp": "2026-12-30T00:00:00"}
            if "pageToken" in url:
                return {"studies": studies[1:]}
            return {"studies": studies[:1], "totalCount": total, "nextPageToken": "x"}
        return get

    def test_outputs(self):
        studies = [study("NCT1", ["Breast Cancer"], sex="FEMALE"),
                   study("NCT2", ["Something unrelated"], title="Asthma in adults")]
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            manifest = ft.run(CONDITIONS, common, out, GROUPS, self.fake(studies, 2), pause=0)
            self.assertEqual(manifest["studies_read"], 2)
            with open(out / "trials_by_condition.csv", newline="") as handle:
                rows = {(r["condition_id"], r["method"]): r for r in csv.DictReader(handle)}
            self.assertEqual(rows[("breast-cancer", "conditions")]["female_only"], "1")
            self.assertEqual(rows[("asthma", "conditions")]["studies"], "0")
            self.assertEqual(rows[("asthma", "broad")]["studies"], "1")
            with open(out / "distinct_totals.csv", newline="") as handle:
                totals = {(r["method"], r["group"]): r for r in csv.DictReader(handle)}
            self.assertEqual(totals[("conditions", "breast")]["sex_FEMALE"], "1")
            self.assertEqual(totals[("conditions", "female-linked")]["trials"], "1")
            self.assertEqual(sorted(p.name for p in out.iterdir()),
                             ["distinct_totals.csv", "manifest.json", "trials_by_condition.csv"])
            self.assertEqual(ft.shrunk(out, out), [])
            self.assertEqual(json.loads((out / "manifest.json").read_text())["registry_total"], 2)

    def test_a_short_read_stops_the_run(self):
        with tempfile.TemporaryDirectory() as folder, self.assertRaises(SystemExit):
            ft.run(CONDITIONS, common, Path(folder), GROUPS,
                   self.fake([study("NCT1", ["Asthma"])], 100), pause=0)


if __name__ == "__main__":
    unittest.main()
