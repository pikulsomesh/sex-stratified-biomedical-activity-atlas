#!/usr/bin/env python3
"""Count ClinicalTrials.gov study records per atlas condition.

Reads every study once through the public API (v2), matches it to the atlas
conditions, and writes counts only: no record is kept. Standard library only.

Three ways of matching, so that one can be checked against another:
  conditions  the sponsor's own "conditions" list, atlas term lists (primary)
  broad       conditions, keywords and brief title, atlas term lists
  mesh        the registry's derived MeSH terms and ancestors against mesh_id

Terms: https://clinicaltrials.gov/about-site/terms-conditions (attribute the
source, keep the data current, show the date the registry processed it, state
modifications).
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://clinicaltrials.gov/api/v2"
FIELDS = ["NCTId", "BriefTitle", "Condition", "Keyword", "Sex", "GenderBased", "Phase",
          "StudyType", "LeadSponsorClass", "StartDate", "LocationCountry",
          "ConditionMeshId", "ConditionAncestorId"]
METHODS = ("conditions", "broad", "mesh")
PHASES = {"EARLY_PHASE1": "early_phase1", "PHASE1": "phase1", "PHASE2": "phase2",
          "PHASE3": "phase3", "PHASE4": "phase4", "NA": "phase_na"}
RECENT = range(2015, 2026)
FEMALE, MALE = ("F_anat", "breast", "F_skew"), ("M_anat", "M_skew")
GROUPS = {"female-linked": FEMALE, "male-linked": MALE, "female anatomy": ("F_anat",),
          "male anatomy": ("M_anat",), "breast": ("breast",), "female-skewed": ("F_skew",),
          "male-skewed": ("M_skew",), "shared": ("shared",)}
TOTAL_COLUMNS = ["trials", "sex_FEMALE", "sex_MALE", "sex_ALL", "sex_missing"]
COLUMNS = ["studies", "observational", "interventional", "female_only", "male_only", "all_sexes",
           "sex_missing", "gender_based", *PHASES.values(), "phase_missing", "industry", "nih",
           "other_sponsor", "us_site", "recent", "us_recent"]


def tokens(text: str) -> set[str]:
    found = re.findall(r"[a-z0-9]+", text.lower())
    return set(found) | {t[:-1] for t in found if t.endswith("s")}


class Index:
    """Condition ids whose term lists match a string. A first-word index picks the
    candidates, then the repository's own matcher decides."""

    def __init__(self, conditions: list[dict], common):
        self.common = common
        self.matchers = {c["id"]: common.condition_matcher(c) for c in conditions}
        self.first = collections.defaultdict(set)
        for c in conditions:
            lists = common.lists_for(c)
            terms = [*common.condition_terms(c), *lists.get("abbreviations", []),
                     *lists.get("always", [])]
            for term in terms:
                words = re.findall(r"[a-z0-9]+", common.normalise(term).lower())
                if not words:
                    continue
                key = words[0]
                self.first[key].add(c["id"])
                if len(words) == 1 and key.endswith("anomalies"):
                    self.first[key[:-3] + "y"].add(c["id"])
                # "disorders" is searched as "disorder(s)"
                if key.endswith("s"):
                    self.first[key[:-1]].add(c["id"])
        self.cache: dict[str, frozenset] = {}

    def match(self, text: str) -> frozenset:
        hit = self.cache.get(text)
        if hit is None:
            candidates = set()
            for token in tokens(self.common.normalise(text)):
                candidates |= self.first.get(token, set())
            hit = frozenset(i for i in candidates if self.matchers[i].search(text))
            self.cache[text] = hit
        return hit


def mesh_index(conditions: list[dict]) -> dict:
    out = collections.defaultdict(set)
    for c in conditions:
        for row in (c, *c.get("parts", [])):
            if row.get("mesh_id"):
                out[row["mesh_id"]].add(c["id"])
    return out


def flatten(study: dict) -> dict:
    protocol = study.get("protocolSection", {})
    browse = study.get("derivedSection", {}).get("conditionBrowseModule", {})
    conditions = protocol.get("conditionsModule", {})
    design = protocol.get("designModule", {})
    eligibility = protocol.get("eligibilityModule", {})
    start = protocol.get("statusModule", {}).get("startDateStruct", {}).get("date", "")
    countries = {x.get("country") for x in
                 protocol.get("contactsLocationsModule", {}).get("locations", [])}
    return {
        "nct": protocol.get("identificationModule", {}).get("nctId", ""),
        "title": protocol.get("identificationModule", {}).get("briefTitle", ""),
        "conditions": conditions.get("conditions", []),
        "keywords": conditions.get("keywords", []),
        "sex": eligibility.get("sex", ""),
        "gender_based": bool(eligibility.get("genderBased")),
        "phases": design.get("phases", []),
        "type": design.get("studyType", ""),
        "sponsor": protocol.get("sponsorCollaboratorsModule", {}).get("leadSponsor", {}).get("class", ""),
        "year": int(start[:4]) if start[:4].isdigit() else None,
        "us": "United States" in countries,
        "mesh": {x.get("id") for x in [*browse.get("meshes", []), *browse.get("ancestors", [])]},
    }


def match_study(row: dict, index: Index, mesh: dict) -> dict:
    listed = frozenset().union(*(index.match(t) for t in row["conditions"]))
    broad = listed.union(*(index.match(t) for t in [*row["keywords"], row["title"]]))
    by_mesh = frozenset().union(*(mesh.get(i, ()) for i in row["mesh"]))
    return {"conditions": listed, "broad": broad, "mesh": by_mesh}


def flags(row: dict) -> list[str]:
    """Columns one study adds to. Everything after "interventional" counts
    interventional studies (trials) only."""
    out = ["studies"]
    if row["type"] == "OBSERVATIONAL":
        out.append("observational")
    if row["type"] != "INTERVENTIONAL":
        return out
    out.append("interventional")
    out.append({"FEMALE": "female_only", "MALE": "male_only", "ALL": "all_sexes"}
               .get(row["sex"], "sex_missing"))
    if row["gender_based"]:
        out.append("gender_based")
    out += [PHASES[p] for p in row["phases"] if p in PHASES] or ["phase_missing"]
    out.append({"INDUSTRY": "industry", "NIH": "nih"}.get(row["sponsor"], "other_sponsor"))
    recent = row["year"] in RECENT
    out += (["us_site"] if row["us"] else []) + (["recent"] if recent else [])
    if row["us"] and recent:
        out.append("us_recent")
    return out


def get_json(url: str, tries: int = 6) -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": "biomedical-activity-atlas/0.1",
                                                   "Accept": "application/json"})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                return json.load(response)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            status = getattr(error, "code", None)
            if attempt == tries - 1 or status in (400, 401, 403, 404):
                raise
            time.sleep(5 * 2 ** attempt)


def pages(get=get_json, pause: float = 1.3):
    params = {"pageSize": 1000, "fields": "|".join(FIELDS), "countTotal": "true"}
    token, first = None, True
    while True:
        query = {**params, **({"pageToken": token} if token else {})}
        data = get(f"{API}/studies?{urllib.parse.urlencode(query)}")
        yield data.get("studies", []), data.get("totalCount") if first else None
        token, first = data.get("nextPageToken"), False
        if not token:
            return
        time.sleep(pause)


def condition_groups(conditions: list[dict], repo: Path) -> dict:
    """Each condition's sex group, by the repository's own mapping."""
    import analyze_comparisons
    import sex_mapping
    mapped = sex_mapping.apply(conditions, sex_mapping.read_mapping(repo))
    return {c["id"]: analyze_comparisons.group_of({"id": c["id"], "bucket": c["sex_bucket"],
                                              "basis": c["sex_basis"], "labels": {}})
            for c in mapped}


def write_csv(path: Path, header: list[str], rows) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def run(conditions: list[dict], common, out: Path, groups: dict, get=get_json,
        pause: float = 1.3) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    version = get(f"{API}/version")
    index, mesh = Index(conditions, common), mesh_index(conditions)
    counts = collections.Counter()
    totals = collections.defaultdict(collections.Counter)
    matched, seen, total = 0, set(), None
    for studies, page_total in pages(get, pause):
        total = page_total if page_total is not None else total
        for study in studies:
            row = flatten(study)
            if not row["nct"] or row["nct"] in seen:
                continue
            seen.add(row["nct"])
            hits = match_study(row, index, mesh)
            add = flags(row)
            for method, ids in hits.items():
                for cid in ids:
                    counts.update((cid, method, column) for column in add)
            matched += any(hits.values())
            if row["type"] != "INTERVENTIONAL":
                continue
            sex = "sex_" + (row["sex"] or "missing")
            sex = sex if sex in TOTAL_COLUMNS else "sex_missing"
            for method, ids in hits.items():
                found = {groups[i] for i in ids}
                for label, members in GROUPS.items():
                    if found & set(members):  # once per group, however many conditions
                        totals[(method, label)].update(["trials", sex])
        print(f"read {len(seen)} of {total}", file=sys.stderr, flush=True)
    # The registry updates daily, so allow a very small difference, not a short read.
    if not total or abs(len(seen) - total) > total * 0.002:
        raise SystemExit(f"incomplete read: {len(seen)} studies of {total}")
    write_csv(out / "trials_by_condition.csv", ["condition_id", "condition_name", "method", *COLUMNS],
              ([c["id"], c["name"], m, *(counts[(c["id"], m, k)] for k in COLUMNS)]
               for c in conditions for m in METHODS))
    write_csv(out / "distinct_totals.csv", ["method", "group", *TOTAL_COLUMNS],
              ([m, g, *(totals[(m, g)][k] for k in TOTAL_COLUMNS)] for m in METHODS for g in GROUPS))
    manifest = {"source": "ClinicalTrials.gov", "api": API, "api_version": version.get("apiVersion"),
                "data_processed_by_registry": version.get("dataTimestamp"),
                "retrieved": common.utcnow(), "studies_read": len(seen), "registry_total": total,
                "studies_matched_any_method": matched, "fields": FIELDS,
                "modifications": "This project matched each record to its own condition list and "
                                 "counted the matches.",
                "terms": "https://clinicaltrials.gov/about-site/terms-conditions"}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def shrunk(previous: Path, out: Path) -> list[str]:
    """Why new counts should not replace the published ones; empty when they may."""
    def trials(folder):
        with open(folder / "trials_by_condition.csv", newline="", encoding="utf-8") as handle:
            return {r["condition_id"]: int(r["interventional"]) for r in csv.DictReader(handle)
                    if r["method"] == "conditions"}
    if not (previous / "manifest.json").exists():
        return []
    before, after = (json.loads((f / "manifest.json").read_text(encoding="utf-8"))["studies_read"]
                     for f in (previous, out))
    problems = [f"studies fell from {before} to {after}"] if after < before * 0.98 else []
    new = trials(out)
    problems += [f"{cid}: trials fell from {n} to {new.get(cid, 0)}"
                 for cid, n in trials(previous).items() if n >= 100 and new.get(cid, 0) < n * 0.8]
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", type=Path, default=Path("."), help="atlas repository checkout")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--previous", type=Path, help="published counts; stop if the new ones fall sharply")
    args = ap.parse_args(argv)
    sys.path.insert(0, str(args.repo.resolve() / "scripts"))
    import atlas_common as common
    conditions = common.load_conditions(args.repo / "config" / "conditions_top100.json")
    print(json.dumps(run(conditions, common, args.out, condition_groups(conditions, args.repo)), indent=2))
    problems = shrunk(args.previous, args.out) if args.previous else []
    for problem in problems:
        print(f"::error::{problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
