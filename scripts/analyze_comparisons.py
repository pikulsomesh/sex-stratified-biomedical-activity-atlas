#!/usr/bin/env python3
"""Compare female-linked and male-linked conditions in one atlas snapshot.

Measures: (1) research funding, (2) research publications, (3) drugs, each raw and per
disability-adjusted life year (DALY, one year of healthy life lost).

Inputs (all read-only):
  --repo     checkout of the atlas repository (snapshot and config)
  --burden   burden_who_ghe2023.csv (World Health Organization Global Health Estimates 2023)
             (download it from WHO; its values are not kept in this repository)
  --audit    config/sex_mapping_audit.csv (labels at other cut-offs and from case figures)
  --country  country_condition.csv with country DALYs filled in: run fetch_burden.py,
             then build_country_table.py --include-burden (keep the result private)
  --out      folder for result tables

Standard library only. The result tables carry WHO values: keep them outside the
repository. scripts/report_comparisons.py turns them into group-level multiples.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import random
import statistics as st
import subprocess
import sys
from pathlib import Path

PAPER_YEARS = range(2019, 2024)      # five years ending in the burden year
NIH_YEARS = range(2023, 2026)        # last three complete US fiscal years
OTHER_YEARS = range(2019, 2026)
RECENT = range(2015, 2026)
OTHER_FUNDERS = {"cordis", "wellcome", "ukri", "360giving"}
MATERNAL_PARTS = {"preeclampsia", "postpartum-hemorrhage"}

# Search wording that misses the usual name, or cannot be text-matched at all.
QUERY_PROBLEMS = {"hiv-aids", "endometrial-cancer", "pertussis", "hashimoto-thyroiditis",
                  "neonatal-sepsis", "maternal-conditions", "melanoma-skin"}
# Names that are also everyday words or symptoms, so matches include passing mentions.
BROAD_WORDS = {"depressive-disorders", "anxiety-disorders", "preterm-birth-complications",
               "hearing-loss", "diabetes-mellitus", "covid-19"}

# metric -> (activity field, DALY geography, multiplier, unit)
METRICS = {
    "nih_usd": ("nih_usd", "us", 1.0, "US dollars per US DALY per year"),
    "nih_projects": ("nih_n", "us", 1e3, "NIH award rows per 1,000 US DALYs per year"),
    "other_grants": ("other_n", "glob", 1e3, "non-NIH grants 2019-2025 per 1,000 global DALYs"),
    "papers": ("papers", "glob", 1e3, "papers per year 2019-2023 per 1,000 global DALYs"),
    "papers_all": ("papers_all", "glob", 1e3, "papers 2000-2026 per 1,000 global DALYs"),
    "fda": ("fda", "us", 1e5, "FDA applications, all years, per 100,000 US DALYs"),
    "fda_recent": ("fda_recent", "us", 1e5, "FDA applications 2015-2025 per 100,000 US DALYs"),
    "ema": ("ema", "eu", 1e5, "EU medicines per 100,000 EU-27 DALYs"),
    "fda_ingr": ("fda_ingr", "us", 1e5, "distinct active ingredients in US applications per 100,000 US DALYs"),
    "ema_ingr": ("ema_ingr", "eu", 1e5, "distinct active ingredients in EU medicines per 100,000 EU-27 DALYs"),
}
MEASURE_SETS = {"funding": ["nih_usd", "nih_projects", "other_grants"],
          "research": ["papers", "papers_all"],
          "drugs": ["fda", "fda_recent", "fda_ingr", "ema", "ema_ingr"]}


def read(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def num(value):
    return float(value) if value not in (None, "") else 0.0


def load(args):
    repo = Path(args.repo)
    snap = repo / "data" / "snapshots" / args.snapshot
    conds = json.loads((repo / "config" / "conditions_top100.json").read_text())["conditions"]
    sys.path.insert(0, str(repo / "scripts"))
    import sex_mapping                      # the repository's own rule and corrections
    conds = sex_mapping.apply(conds, sex_mapping.read_mapping(repo))
    countries = json.loads((repo / "config" / "countries.json").read_text())["countries"]
    eu = {c["alpha2"] for c in countries if c["eu_member"]}
    burden = {int(r["ghe_code"]): r for r in read(args.burden)}
    country_rows = read(args.country)
    audit = {r["condition_id"]: r for r in read(args.audit)}

    data = {}
    for c in conds:
        data[c["id"]] = {"id": c["id"], "name": c["name"], "bucket": c["sex_bucket"],
                         "basis": c["sex_basis"], "codes": c.get("ghe_codes") or [],
                         "cancer": c["is_cancer"], "papers": 0.0, "papers_all": 0.0,
                         "nih_usd": 0.0, "nih_n": 0.0, "other_n": 0.0, "fda": 0.0,
                         "fda_recent": 0.0, "ema": 0.0, "ema_recent": 0.0,
                         "fda_ingr": 0.0, "ema_ingr": 0.0,
                         "labels": {m: audit.get(c["id"], {}).get(col) for m, col in AUDIT_COLUMNS.items()}}
    for r in read(snap / "condition_summary.csv"):
        d = data[r["condition_id"]]
        d["fda_ingr"], d["ema_ingr"] = num(r.get("fda_ingredients")), num(r.get("ema_ingredients"))
        d["papers_all"] = num(r["papers_total"])
        d["papers_sex_words"] = num(r["papers_total"]) - num(r["papers_no_sex_terms"])
    for r in read(snap / "papers_by_year.csv"):
        if r["query_variant"] == "condition_only" and int(r["year"]) in PAPER_YEARS:
            data[r["condition_id"]]["papers"] += num(r["count"]) / len(PAPER_YEARS)
    for r in read(snap / "grants_by_year.csv"):
        d, year = data[r["condition_id"]], int(float(r["year"] or 0))
        if r["source"] == "nih" and year in NIH_YEARS:
            d["nih_usd"] += num(r["annual_awarded_usd"]) / len(NIH_YEARS)
            d["nih_n"] += num(r["grant_count"]) / len(NIH_YEARS)
        elif r["source"] in OTHER_FUNDERS and year in OTHER_YEARS:
            d["other_n"] += num(r["grant_count"])
    for r in read(snap / "approvals_by_year.csv"):
        d = data[r["condition_id"]]
        key = "fda" if r["jurisdiction"] == "US" else "ema"
        d[key] += num(r["count"])
        if r["year"] and int(float(r["year"])) in RECENT:
            d[key + "_recent"] += num(r["count"])

    eu_daly = collections.defaultdict(float)
    for r in country_rows:
        if r["iso2"] in eu and r["dalys_thousands"]:
            eu_daly[r["condition_id"]] += num(r["dalys_thousands"]) * 1000

    for cid, d in data.items():
        rows = [burden[k] for k in d["codes"]]
        d["daly_glob"] = sum(num(x["daly_global_both"]) for x in rows) or None
        d["daly_us"] = sum(num(x["daly_us_both"]) for x in rows) or None
        d["daly_eu"] = eu_daly.get(cid) or None
        female = sum(num(x["daly_global_female"]) for x in rows)
        d["female_share_glob"] = female / d["daly_glob"] if d["daly_glob"] else None
        female_us = sum(num(x["daly_us_female"]) for x in rows)
        d["female_share_us"] = female_us / d["daly_us"] if d["daly_us"] else None

    return data, country_rows


def group_of(d, mapping="repository rule"):
    """Female, male or shared group. "repository rule" is the atlas mapping
    (config/sex_mapping.csv); the others come from the mapping audit table."""
    female = d["bucket"] == "female_predominant_or_specific"
    male = d["bucket"] == "male_predominant_or_specific"
    if d["basis"] == "anatomical":
        return "F_anat" if female else "M_anat"
    if d["id"] == "breast-cancer":
        return "breast"
    label = d["labels"].get(mapping) if mapping != "repository rule" else None
    if label in ("female", "male", "both"):
        return {"female": "F_skew", "male": "M_skew", "both": "shared"}[label]
    return "F_skew" if female else "M_skew" if male else "shared"


DEFINITIONS = {
    "A female anatomy vs male anatomy": (["F_anat"], ["M_anat"]),
    "B female anatomy + breast vs male anatomy": (["F_anat", "breast"], ["M_anat"]),
    "C female-skewed vs male-skewed": (["F_skew"], ["M_skew"]),
    "D all female vs all male": (["F_anat", "breast", "F_skew"], ["M_anat", "M_skew"]),
    "E all female vs shared": (["F_anat", "breast", "F_skew"], ["shared"]),
}


def units(data):
    """Conditions used for per-burden work: parts of maternal conditions are not
    counted twice. Endometriosis, fibroids and polycystic ovary syndrome have no WHO
    burden figure of their own (cause 1320 does not cover the last two)."""
    return [d for i, d in data.items() if i not in MATERNAL_PARTS]


def fit_residuals(rows, field, geo):
    """log10(activity + 0.5) on log10(DALY), ordinary least squares over all rows."""
    pts = [(d["id"], math.log10(d["daly_" + geo]), math.log10(d[field] + 0.5)) for d in rows
           if d["daly_" + geo]]
    mx, my = st.mean(p[1] for p in pts), st.mean(p[2] for p in pts)
    slope = sum((x - mx) * (y - my) for _, x, y in pts) / sum((x - mx) ** 2 for _, x, _ in pts)
    return {i: y - (my + slope * (x - mx)) for i, x, y in pts}, slope


def side_stats(rows, field, geo, mult, resid):
    have = [d for d in rows if d["daly_" + geo]]
    if not have:
        return None
    ratios = [d[field] / d["daly_" + geo] * mult for d in have]
    return {"n": len(have), "median": st.median(ratios),
            "pooled": sum(d[field] for d in have) / sum(d["daly_" + geo] for d in have) * mult,
            "typical": 10 ** st.median(resid[d["id"]] for d in have),
            "zero": sum(d[field] == 0 for d in have)}


SUBSETS = {
    "all": lambda d: True,
    "without query problems": lambda d: d["id"] not in QUERY_PROBLEMS,
    "without broad words": lambda d: d["id"] not in BROAD_WORDS,
    "without both": lambda d: d["id"] not in QUERY_PROBLEMS | BROAD_WORDS,
    "cancers only": lambda d: d["cancer"],
}
BURDENS = {"main": {}, "other geography": {"us": "glob", "glob": "us", "eu": "glob"}}
MAIN = "repository rule"
AUDIT_COLUMNS = {"cut-off 1.25": "label_at_1_25", "cut-off 1.85": "label_at_1_85",
                 "US rates": "label_us_at_1_5", "case figures": "case_label_at_1_5"}
MAPPINGS = [MAIN, *AUDIT_COLUMNS]


def compare(rows, metric, definition, subset, burden, mapping):
    field, geo, mult, _ = METRICS[metric]
    geo = BURDENS[burden].get(geo, geo)
    used = [d for d in rows if SUBSETS[subset](d)]
    resid, _ = fit_residuals(rows, field, geo)
    left, right = DEFINITIONS[definition]
    a = side_stats([d for d in used if group_of(d, mapping) in left], field, geo, mult, resid)
    b = side_stats([d for d in used if group_of(d, mapping) in right], field, geo, mult, resid)
    return a, b


def ratio(x, y):
    return round(x / y, 3) if y else ""


DRAWS = 10000


def multiple(left, right, field, geo, estimator):
    """Female figure over male figure per DALY; inf when the male figure is zero."""
    def figure(rows):
        if estimator == "median":
            return st.median(d[field] / d["daly_" + geo] for d in rows)
        return sum(d[field] for d in rows) / sum(d["daly_" + geo] for d in rows)
    top, bottom = figure(left), figure(right)
    return top / bottom if bottom else math.inf


def chance(rows, metric, definition, burden, estimator, seed=2026):
    """The multiple, a bootstrap 95% interval (conditions redrawn within each side)
    and a permutation p value (female and male labels shuffled between conditions)."""
    field, geo, _, _ = METRICS[metric]
    geo = BURDENS[burden].get(geo, geo)
    left, right = (
        [d for d in rows if group_of(d) in side and d["daly_" + geo]] for side in DEFINITIONS[definition])
    if not left or not right:
        return None
    observed = multiple(left, right, field, geo, estimator)
    def distance(x):
        return abs(math.log(min(max(x, 1e-9), 1e9)))
    rng = random.Random(seed)
    boot = sorted(multiple(rng.choices(left, k=len(left)), rng.choices(right, k=len(right)),
                           field, geo, estimator) for _ in range(DRAWS))
    pool, extreme = left + right, 0
    for _ in range(DRAWS):
        rng.shuffle(pool)
        extreme += distance(multiple(pool[:len(left)], pool[len(left):], field, geo, estimator)) \
            >= distance(observed) - 1e-12
    return {"ratio": observed, "low": boot[int(0.025 * DRAWS)], "high": boot[int(0.975 * DRAWS) - 1],
            "p": (extreme + 1) / (DRAWS + 1), "n_female": len(left), "n_male": len(right)}


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def spearman(x, y):
    def rank(v):
        order = sorted(range(len(v)), key=v.__getitem__)
        out, i = [0.0] * len(v), 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                out[order[k]] = (i + j) / 2
            i = j + 1
        return out
    return st.correlation(rank(x), rank(y))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--burden", required=True)
    ap.add_argument("--country", required=True)
    ap.add_argument("--audit", required=True)
    ap.add_argument("--snapshot", default="2026-11")
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    data, country_rows = load(args)
    rows = units(data)
    commit = subprocess.run(["git", "-C", args.repo, "rev-parse", "HEAD"], capture_output=True,
                            text=True, check=True).stdout.strip()

    # 1. per condition
    per = []
    for d in data.values():
        row = {"id": d["id"], "name": d["name"], "group": group_of(d),
               "cancer": d["cancer"], "female_daly_share_global": d["female_share_glob"] and round(d["female_share_glob"], 3),
               "female_daly_share_us": d["female_share_us"] and round(d["female_share_us"], 3),
               "daly_global": d["daly_glob"], "daly_us": d["daly_us"], "daly_eu27": d["daly_eu"] and round(d["daly_eu"])}
        for m, (field, geo, mult, _) in METRICS.items():
            row[field + "_raw"] = round(d[field], 1)
            row[m + "_per_daly"] = round(d[field] / d["daly_" + geo] * mult, 4) if d["daly_" + geo] else ""
        per.append(row)
    write(args.out / "per_condition.csv", per)

    # 2. raw totals and medians by group (no burden)
    raw = []
    for g in ["F_anat", "breast", "F_skew", "M_anat", "M_skew", "shared"]:
        members = [d for i, d in data.items() if group_of(d) == g and i not in MATERNAL_PARTS]
        for m in ["nih_usd", "nih_projects", "other_grants", "papers", "fda", "ema"]:
            field = METRICS[m][0]
            vals = [d[field] for d in members]
            raw.append({"group": g, "metric": m, "conditions": len(members),
                        "conditions_with_burden": sum(bool(d["daly_glob"]) for d in members),
                        "total": round(sum(vals)), "median_per_condition": round(st.median(vals), 1),
                        "mean_per_condition": round(st.mean(vals), 1),
                        "conditions_with_zero": sum(v == 0 for v in vals)})
    write(args.out / "raw_by_group.csv", raw)

    # 3. per burden, main choices
    main_rows = []
    for m, (field, geo, mult, unit) in METRICS.items():
        for name in DEFINITIONS:
            for subset in ["all", "without query problems", "without both", "cancers only"]:
                a, b = compare(rows, m, name, subset, "main", MAIN)
                if not a or not b:
                    continue
                main_rows.append({"metric": m, "unit": unit, "definition": name, "subset": subset,
                    "n_female": a["n"], "n_other": b["n"],
                    "median_female": round(a["median"], 4), "median_other": round(b["median"], 4), "median_ratio": ratio(a["median"], b["median"]),
                    "pooled_female": round(a["pooled"], 4), "pooled_other": round(b["pooled"], 4), "pooled_ratio": ratio(a["pooled"], b["pooled"]),
                    "vs_burden_fit_female": round(a["typical"], 3), "vs_burden_fit_other": round(b["typical"], 3), "vs_burden_fit_ratio": ratio(a["typical"], b["typical"]),
                    "zero_female": a["zero"], "zero_other": b["zero"]})
    write(args.out / "per_burden_by_definition.csv", main_rows)

    # 3b. main choices with intervals and a test against random labelling, and raw totals
    tests, totals = [], []
    for m in ["nih_usd", "papers", "fda", "fda_recent", "fda_ingr", "ema", "ema_ingr"]:
        if not any(d[METRICS[m][0]] for d in rows):   # this snapshot has no such column
            continue
        for name in list(DEFINITIONS)[:4]:
            for burden in BURDENS:
                for estimator in ("median", "pooled"):
                    found = chance(rows, m, name, burden, estimator)
                    if found:
                        tests.append({"metric": m, "definition": name, "burden": burden,
                                      "estimator": estimator, **found})
            field = METRICS[m][0]
            left, right = DEFINITIONS[name]
            totals.append({"metric": m, "definition": name,
                           "n_female": sum(group_of(d) in left for d in rows),
                           "n_male": sum(group_of(d) in right for d in rows),
                           "female": round(sum(d[field] for d in rows if group_of(d) in left), 1),
                           "male": round(sum(d[field] for d in rows if group_of(d) in right), 1)})
    write(args.out / "chance.csv", tests)
    write(args.out / "raw_totals.csv", totals)

    # 4. robustness: every combination of choices
    detail = []
    for subject, metrics in MEASURE_SETS.items():
        for m in metrics:
            for name in DEFINITIONS:
                for subset in ["all", "without query problems", "without broad words", "without both"]:
                    for burden in BURDENS:
                        # anatomy-only definitions do not move with the mapping rule
                        for mapping in ([MAIN] if name[0] in "AB" else MAPPINGS):
                            a, b = compare(rows, m, name, subset, burden, mapping)
                            if not a or not b:
                                continue
                            for est, key in [("median", "median"), ("pooled", "pooled"), ("burden fit", "typical")]:
                                if b[key]:
                                    detail.append({"subject": subject, "metric": m, "definition": name,
                                        "subset": subset, "burden": burden, "mapping": mapping,
                                        "estimator": est, "ratio": ratio(a[key], b[key])})
    write(args.out / "robustness_detail.csv", detail)
    summary = []
    for subject in MEASURE_SETS:
        for name in DEFINITIONS:
            for m in MEASURE_SETS[subject]:
                v = sorted(float(r["ratio"]) for r in detail if r["subject"] == subject and r["definition"] == name and r["metric"] == m)
                summary.append({"subject": subject, "definition": name, "metric": m, "choices": len(v),
                    "female_lower": sum(x < 0.9 for x in v), "about_equal": sum(0.9 <= x <= 1.1 for x in v),
                    "female_higher": sum(x > 1.1 for x in v), "median_of_ratios": round(st.median(v), 2),
                    "min": v[0], "max": v[-1]})
    write(args.out / "robustness_summary.csv", summary)

    # 5. leave one condition out (median ratio and pooled ratio, main choices)
    loo = []
    for m in ["nih_usd", "papers", "fda", "ema", "other_grants"]:
        for name in DEFINITIONS:
            sides = DEFINITIONS[name][0] + DEFINITIONS[name][1]
            for est in ["median", "pooled"]:
                values = []
                for d in rows:
                    if group_of(d) in sides:
                        a, b = compare([x for x in rows if x is not d], m, name, "all", "main", MAIN)
                        if a and b and b[est]:
                            values.append((a[est] / b[est], d["id"]))
                a, b = compare(rows, m, name, "all", "main", MAIN)
                loo.append({"metric": m, "definition": name, "estimator": est, "ratio_all": ratio(a[est], b[est]),
                    "lowest": round(min(values)[0], 3), "lowest_when_dropping": min(values)[1],
                    "highest": round(max(values)[0], 3), "highest_when_dropping": max(values)[1]})
    write(args.out / "leave_one_out.csv", loo)

    # 6. group membership under each mapping rule
    mem = []
    for mapping in MAPPINGS:
        c = collections.Counter(group_of(d, mapping) for d in rows)
        mem.append({"mapping": mapping, **{g: c[g] for g in ["F_anat", "breast", "F_skew", "M_anat", "M_skew", "shared"]}})
    write(args.out / "group_counts.csv", mem)

    # 7. does more research or funding go with more approvals, condition by condition?
    link = []
    for x, y in [("papers", "fda"), ("nih_usd", "fda"), ("papers", "ema"), ("nih_usd", "papers")]:
        pts = [d for d in rows if d["daly_us"] and d["daly_glob"]]
        def per_daly(d, m):
            field, geo, mult, _ = METRICS[m]
            return d[field] / d["daly_" + geo] if d["daly_" + geo] else None
        both = [(per_daly(d, x), per_daly(d, y), d[METRICS[x][0]], d[METRICS[y][0]]) for d in pts]
        both = [p for p in both if p[0] is not None and p[1] is not None]
        size = [d["daly_glob"] for d in pts if per_daly(d, x) is not None and per_daly(d, y) is not None]
        ab = spearman([p[2] for p in both], [p[3] for p in both])
        az, bz = spearman([p[2] for p in both], size), spearman([p[3] for p in both], size)
        link.append({"x": x, "y": y, "conditions": len(both),
                     "spearman_per_daly": round(spearman([p[0] for p in both], [p[1] for p in both]), 2),
                     "spearman_raw": round(ab, 2),
                     "spearman_raw_holding_burden_fixed": round((ab - az * bz) / math.sqrt((1 - az**2) * (1 - bz**2)), 2)})
    write(args.out / "activity_links.csv", link)

    # 8. countries: where burden falls against where papers come from
    daly_c = collections.defaultdict(dict)
    for r in country_rows:
        if r["dalys_thousands"]:
            daly_c[r["condition_id"]][r["iso2"]] = num(r["dalys_thousands"])
    papers_c, unknown = collections.defaultdict(dict), collections.Counter()
    for r in read(Path(args.repo) / "data" / "snapshots" / args.snapshot / "country_counts.csv"):
        if r["dimension"] != "paper_affiliation":
            continue
        if r["country"] == "unknown":
            unknown[r["condition_id"]] += num(r["count"])
        else:
            papers_c[r["condition_id"]][r["country"]] = num(r["count"])
    country = []
    for cid, burdens in daly_c.items():
        papers = papers_c.get(cid)
        if not papers:
            continue
        tp, td = sum(papers.values()), sum(burdens.values())
        low = sum(v for k, v in burdens.items() if papers.get(k, 0) / tp < 0.01) / td
        country.append({"id": cid, "group": group_of(data[cid]),
            "us_share_papers": round(papers.get("US", 0) / tp, 3), "us_share_dalys": round(burdens.get("US", 0) / td, 3),
            "dalys_in_countries_under_1pct_of_papers": round(low, 3),
            "unknown_country_share": round(unknown[cid] / (tp + unknown[cid]), 3)})
    write(args.out / "countries_by_condition.csv", country)

    meta = {"snapshot": args.snapshot, "repository_commit": commit, "paper_years": [2019, 2023],
            "nih_fiscal_years": [2023, 2025], "other_grant_years": [2019, 2025]}
    (args.out / "run.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(meta)


if __name__ == "__main__":
    main()
