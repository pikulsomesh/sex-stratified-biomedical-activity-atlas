"""Tables and figures of the manuscript, on made-up records in a temporary folder."""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
import figure_style as fs  # noqa: E402
import pipeline_common as pc  # noqa: E402
import render_paper  # noqa: E402
from test_pipeline import MONTH, make_root, run  # noqa: E402


@pytest.fixture
def root(tmp_path, monkeypatch):
    root = make_root(tmp_path)
    out = run(root)
    path = out / "manifests" / "nih.manifest.json"
    path.write_text(json.dumps({"gaps": [
        "NIH: 3 of 1000 results not retrieved for x", "NIH: 4 of 500 results not retrieved for y",
        "NIH: 9 API hits dropped because no term is in title or abstract"]}))
    monkeypatch.setattr(pc, "ROOT", root)
    return root


def manuscript(root: Path) -> str:
    return (root / "paper" / "manuscript.md").read_text(encoding="utf-8")


def test_tables_state_years_and_leave_out_contained_conditions(root):
    folder = root / "data" / "snapshots" / MONTH
    countries = pc.read_csv(folder / "country_counts.csv")
    countries.append({**countries[0], "condition_id": "preeclampsia", "country": "FR",
                      "dimension": "paper_affiliation", "count": "999"})
    pc.write_csv(folder / "country_counts.csv", list(countries[0]), countries)
    assert render_paper.main([]) == 0
    text = manuscript(root)
    assert "| United States | 40 | 40.0% |" in text and "| France | 999" not in text
    assert "counts once for each country" in text
    assert "In 2 queries" in text and "7 of 1,500 results were not retrieved" in text
    assert "1.5, US rates: Female-predominant" in text
    assert "each row links to its source or to the query records" in text


def test_appendix_lists_every_condition_and_is_replaced_not_repeated(root):
    render_paper.main([])
    render_paper.main([])
    text = manuscript(root)
    assert text.count("<!-- BEGIN:appendix -->") == 1
    part = text.split("<!-- BEGIN:appendix -->")[1]
    assert len(re.findall(r"^\| (?!Condition )", part, re.M)) == len(pc.load_conditions())


def test_an_older_month_never_rewrites_the_manuscript(root):
    newer = root / "data" / "snapshots" / "2026-12"
    newer.mkdir()
    (newer / "snapshot.json").write_text("{}")
    before = manuscript(root)
    assert render_paper.main(["--month", MONTH]) == 0
    assert manuscript(root) == before


def test_no_shortfall_sentence_without_gaps(tmp_path):
    assert render_paper.nih_shortfall(tmp_path) == ""


def test_funder_amounts_stay_in_separate_columns(monkeypatch):
    row = {"condition_id": "a", "year": "2023", "grant_count": "1", "funder_type": "government"}
    rows = [{**row, "source": "nih", "annual_awarded_usd": "100", "commitment_usd": ""},
            {**row, "source": "ukri", "annual_awarded_usd": "", "commitment_usd": "70"},
            {**row, "source": "ukri", "annual_awarded_usd": "", "commitment_usd": "5",
             "condition_id": "inside"}]
    text = "\n".join(render_paper.funders(rows, {"inside"}, "."))
    assert "| NIH RePORTER | government | 1 | 100 | not applicable |" in text
    assert "| UK Research and Innovation | government | 1 | not applicable | 70 |" in text


def test_grant_country_rows_link_to_the_manifest_of_a_single_source(root):
    rows = pc.read_csv(root / "data" / "snapshots" / MONTH / "country_counts.csv")
    links = {r["source_url"] for r in rows if r["dimension"].startswith("grant_")}
    assert links == {f"data/snapshots/{MONTH}/manifests/nih.manifest.json"}
    assert (root / links.pop()).is_file()


def test_map_steps_and_colors_match_the_website():
    script = (ROOT / "docs" / "map.js").read_text(encoding="utf-8")
    cuts = re.search(r"const CUTS = \[([\d, ]+)\]", script).group(1)
    assert [int(c) for c in cuts.split(",")] == fs.CUTS
    assert json.loads(re.search(r"const CLASSES = (\[.*?\]);", script).group(1)) == fs.CLASSES
    styles = (ROOT / "docs" / "style.css").read_text(encoding="utf-8")
    assert re.findall(r"--m[1-8]: (#\w{6})", styles)[:8] == fs.RAMP
    svg = fs.world_map("t", {"US": 1_200_000, "FR": 300_000}, "n", white="none here")
    assert svg.count(f'fill="{fs.RAMP[7]}"') >= 2 and "White = none here" in svg


def test_bars_use_one_solid_color_per_sex_group():
    assert [fs.group_fill(g) for g in render_paper.GROUPS] == [
        fs.RED, fs.RED, fs.GRAY, fs.BLUE, fs.BLUE]
    svg = fs.group_chart("t", [("Papers", [("Female, by anatomy (8)", 0.5, 5)])], "n")
    assert "0.5 (total 5)" in svg and "pattern" not in svg


def test_stricter_grant_count_is_blank_unless_every_row_has_it():
    import build_metrics
    row = {"source": "nih", "grant_key": "R01", "grant_count": 1, "strict_count": "0"}
    later = {**row, "strict_count": "1"}
    total = {"source": "wellcome", "grant_key": "", "grant_count": 5, "strict_count": "3"}
    assert build_metrics.count_strict([row, later, total]) == 4
    assert build_metrics.count_strict([row, {**row, "strict_count": ""}]) == ""


def test_relief_grants_are_set_apart_from_totals():
    assert pc.apart({"source": "360giving", "condition_id": "covid-19"})
    assert not pc.apart({"source": "wellcome", "condition_id": "covid-19"})
    assert not pc.apart({"source": "360giving", "condition_id": "asthma"})
    assert render_paper.set_apart([{"grants_count_apart": "", "commitment_usd_apart": ""}]) == []
    note = render_paper.set_apart([{"grants_count_apart": "3", "commitment_usd_apart": "2000000000"}])
    assert "3 COVID-19 grants" in note[0] and "2.00 billion" in note[0]
