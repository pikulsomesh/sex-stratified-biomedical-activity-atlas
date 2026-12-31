#!/usr/bin/env python3
"""Compare the atlas sex groups on registered trials per disease burden, then try
to break the result (counts in data/trials/, written by fetch_trials.py). Reuses the repository's scripts/analyze_comparisons.py for the
groups, estimators, bootstrap and label shuffling.

Outputs hold WHO-derived ratios: keep them outside the repository.
"""
from __future__ import annotations

import argparse
import collections
import csv
import itertools
import json
import statistics as st
import subprocess
import sys
from pathlib import Path

# name -> (column of trials_by_condition.csv, burden geography, label)
MEASURES = {
    "trials": ("interventional", "glob", "trials per 1,000 global DALYs"),
    "trials_recent": ("recent", "glob", "trials started 2015-2025 per 1,000 global DALYs"),
    "trials_us": ("us_site", "us", "trials with a US site per 1,000 US DALYs"),
    "trials_us_recent": ("us_recent", "us", "US-site trials started 2015-2025 per 1,000 US DALYs"),
    "phase3": ("phase3", "glob", "phase 3 trials per 1,000 global DALYs"),
    "industry": ("industry", "glob", "industry-led trials per 1,000 global DALYs"),
    "nih": ("nih", "us", "NIH-led trials per 1,000 US DALYs"),
    "observational": ("observational", "glob", "observational studies per 1,000 global DALYs"),
}
METHODS = ("conditions", "broad", "mesh")


def read(path):
    with open(path, "r", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write(path, rows):
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--burden", required=True)
    ap.add_argument("--country", required=True)
    ap.add_argument("--audit", required=True)
    ap.add_argument("--trials", required=True, type=Path, help="folder written by fetch_trials.py")
    ap.add_argument("--snapshot", default="2026-11")
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(Path(args.repo).resolve() / "scripts"))
    import analyze_comparisons as ac
    data, _ = ac.load(args)

    counts = {(r["condition_id"], r["method"]): r
              for r in read(args.trials / "trials_by_condition.csv")}
    for cid, d in data.items():
        for method in METHODS:
            for name, (column, _, _) in MEASURES.items():
                d[f"{method}:{name}"] = float(counts[(cid, method)][column])
    for method in METHODS:
        for name, (_, geo, label) in MEASURES.items():
            ac.METRICS[f"{method}:{name}"] = (f"{method}:{name}", geo, 1e3, label)
    rows = ac.units(data)

    # 1. multiples with chance tests, definitions A to D
    main_rows = []
    for method, name, definition, burden, estimator in itertools.product(
            METHODS, MEASURES, list(ac.DEFINITIONS)[:4], ac.BURDENS, ("median", "pooled")):
        result = ac.chance(rows, f"{method}:{name}", definition, burden, estimator)
        if result is None:
            continue
        a, b = ac.compare(rows, f"{method}:{name}", definition, "all", burden, ac.MAIN)
        main_rows.append({"method": method, "measure": name, "definition": definition[0],
                          "burden": burden, "estimator": estimator,
                          "female_over_male": round(result["ratio"], 3),
                          "low95": round(result["low"], 3), "high95": round(result["high"], 3),
                          "p_shuffle": round(result["p"], 4),
                          "size_adjusted": ac.ratio(a["typical"], b["typical"]),
                          "n_female": result["n_female"], "n_male": result["n_male"]})
    write(args.out / "multiples.csv", main_rows)

    # 2. drop one or two conditions; other sex cut-offs; other condition sets
    attacks = []
    for method, name, definition, estimator in itertools.product(
            METHODS, ("trials", "trials_us"), list(ac.DEFINITIONS)[:4], ("median", "pooled")):
        metric = f"{method}:{name}"
        field, geo, _, _ = ac.METRICS[metric]
        left_groups, right_groups = ac.DEFINITIONS[definition]
        side = lambda groups, mapping=ac.MAIN, pool=rows: [
            d for d in pool if ac.group_of(d, mapping) in groups and d["daly_" + geo]]
        left, right = side(left_groups), side(right_groups)
        variants = []
        for k in (1, 2):
            values = []
            for dropped in itertools.combinations([d["id"] for d in left + right], k):
                l = [d for d in left if d["id"] not in dropped]
                r = [d for d in right if d["id"] not in dropped]
                if l and r:
                    values.append((ac.multiple(l, r, field, geo, estimator), " + ".join(dropped)))
                if len(values) > 3000:
                    break
            variants += [(f"drop {k}: lowest ({min(values)[1]})", min(values)[0]),
                         (f"drop {k}: highest ({max(values)[1]})", max(values)[0])]
        for mapping in ac.MAPPINGS[1:]:
            l, r = side(left_groups, mapping), side(right_groups, mapping)
            if l and r:
                variants.append((f"labels: {mapping}", ac.multiple(l, r, field, geo, estimator)))
        for subset, keep in ac.SUBSETS.items():
            l, r = side(left_groups, pool=list(filter(keep, rows))), side(right_groups, pool=list(filter(keep, rows)))
            if l and r:
                variants.append((f"conditions: {subset}", ac.multiple(l, r, field, geo, estimator)))
        attacks += [{"method": method, "measure": name, "definition": definition[0],
                     "estimator": estimator, "attack": text, "female_over_male": round(value, 3)}
                    for text, value in variants]
    write(args.out / "attacks.csv", attacks)

    group = {cid: ac.group_of(d) for cid, d in data.items()}
    # 3. sex eligibility and phase by condition
    per = []
    for cid, d in data.items():
        r = counts[(cid, "conditions")]
        n = float(r["interventional"])
        share = lambda k: round(float(r[k]) / n, 3) if n else ""
        other = float(counts[(cid, "mesh")]["interventional"])
        per.append({"condition_id": cid, "group": group[cid], "trials": int(n),
                    "trials_mesh": int(other), "mesh_over_text": round(other / n, 2) if n else "",
                    "share_female_only": share("female_only"), "share_male_only": share("male_only"),
                    "share_phase1": share("phase1"), "share_phase3": share("phase3"),
                    "share_industry": share("industry"),
                    "trials_per_1000_global_dalys": round(n / d["daly_glob"] * 1e3, 4) if d["daly_glob"] else "",
                    "trials_us_per_1000_us_dalys": round(float(r["us_site"]) / d["daly_us"] * 1e3, 4) if d["daly_us"] else ""})
    write(args.out / "per_condition.csv", per)

    commit = subprocess.run(["git", "-C", args.repo, "rev-parse", "HEAD"], capture_output=True,
                            text=True, check=True).stdout.strip()
    (args.out / "run.json").write_text(json.dumps({
        "repository_commit": commit,
        "trials_manifest": json.loads((args.trials / "manifest.json").read_text())}, indent=2) + "\n")

    # The group ratios the site shows. Ratios only: no burden figure.
    processed = json.loads((args.trials / "manifest.json").read_text())["data_processed_by_registry"]
    (args.out / "comparisons.json").write_text(json.dumps({
        "data_processed_by_registry": processed,
        "definitions": {k[0]: k[2:] for k in list(ac.DEFINITIONS)[:4]},
        "comparisons": [r for r in main_rows if r["method"] == "conditions" and r["burden"] == "main"
                        and r["measure"] in ("trials", "trials_us")]}, indent=1) + "\n")


if __name__ == "__main__":
    main()
