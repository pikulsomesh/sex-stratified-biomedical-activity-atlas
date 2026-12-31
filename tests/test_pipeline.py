"""End-to-end check of join, metrics and paper rendering on made-up records.

The values here are test fixtures. They are written to a temporary folder only.
"""
import csv
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_metrics  # noqa: E402
import normalize_and_join  # noqa: E402
import pipeline_common as pc  # noqa: E402
import render_paper  # noqa: E402

MONTH = "2026-11"


def write(folder: Path, name: str, rows: list[dict], manifest: dict) -> None:
    pc.write_csv(folder / f"{name}.csv", list(rows[0]), rows)
    (folder / f"{name}.manifest.json").write_text(json.dumps(manifest))


def make_root(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    shutil.copytree(ROOT / "config", root / "config")
    (root / "paper").mkdir()
    shutil.copy(ROOT / "paper" / "manuscript.md", root / "paper" / "manuscript.md")
    rows = pc.rows_dir(MONTH, root / "data" / "raw")
    base = {"condition_id": "breast-cancer", "snapshot_id": MONTH}
    openalex = [{**base, "query_variant": v, "metric": "total", "key": "all", "key_label": "",
                 "count": n, "source_url": "https://api.openalex.org/works?q=" + v}
                for v, n in (("condition_only", 100), ("female_terms", 60), ("male_terms", 10),
                             ("female_and_male_terms", 5), ("sex_analysis_terms", 2))]
    openalex.append({**base, "query_variant": "condition_only", "metric": "country", "key": "US",
                     "key_label": "United States", "count": 40,
                     "source_url": "https://api.openalex.org/works?g=c"})
    write(rows, "openalex", openalex, {"license_note": "CC0", "generated_at": "t"})
    fda = [{**base, "application_number": n, "application_type": t, "mapping_status": "mapped",
            "original_approval_date": "2020-01-02", "indication_sex_terms": "female_only",
            "source_url": "https://api.fda.gov/x"} for n, t in (("NDA1", "NDA"), ("ANDA2", "ANDA"))]
    write(rows, "fda", fda, {"license_note": "CC0", "coverage": {
        "nda_bla_mapped_to_a_condition": 1, "nda_bla_with_original_approval": 4,
        "rows_per_condition": {"breast-cancer": 2, "prostate-cancer": 0}}})
    grant = {**base, "record_type": "award", "funder_type": "government", "funder_country": "US",
             "recipient_country": "UNITED STATES", "fiscal_year": "2026", "grant_id": "R01X",
             "grant_count": 1, "annual_award_usd": "1000", "total_commitment_usd": "",
             "title": "Outcomes in women", "source_url": "https://reporter.nih.gov/1"}
    write(rows, "nih", [grant, {**grant, "annual_award_usd": "500"}], {"license": "public domain"})
    (rows / "ukri.manifest.json").write_text(json.dumps({"status": "failed", "source": "ukri"}))
    return root


def run(root: Path) -> Path:
    rows = pc.rows_dir(MONTH, root / "data" / "raw")
    normalized = rows.parent / "normalized"
    normalize_and_join.main(["--month", MONTH, "--rows", str(rows), "--out", str(normalized)])
    return build_metrics.build(MONTH, rows, normalized, root)


def test_counts_and_missing_values(tmp_path):
    out = run(make_root(tmp_path))
    summary = {r["condition_id"]: r for r in pc.read_csv(out / "condition_summary.csv")}
    breast = summary["breast-cancer"]
    assert breast["papers_no_sex_terms"] == "35"  # 100 - 60 - 10 + 5
    assert breast["fda_applications"] == "1"      # the generic application is left out
    assert breast["grants_count"] == "1"          # two award-years, one grant
    assert breast["nih_awarded_usd"] == "1500"
    assert breast["ema_medicines"] == ""          # not collected is empty, not zero
    assert summary["prostate-cancer"]["fda_applications"] == "0"
    status = {r["source"]: r["status"] for r in pc.read_csv(out / "source_rows.csv")}
    assert status["ukri"] == "failed" and status["ema"] == "not_collected"


def test_every_published_row_is_traceable(tmp_path):
    out = run(make_root(tmp_path))
    index = json.loads((out / "snapshot.json").read_text())
    for name in index["tables"]:
        with (out / f"{name}.csv").open() as handle:
            for row in csv.DictReader(handle):
                assert row["snapshot_id"] and row["source_url"], name


def test_manuscript_results_are_filled(tmp_path, monkeypatch):
    root = make_root(tmp_path)
    run(root)
    monkeypatch.setattr(pc, "ROOT", root)
    assert render_paper.main(["--month", MONTH]) == 0
    text = (root / "paper" / "manuscript.md").read_text()
    assert "Cancers by type" in text and "No snapshot has been built yet" not in text
