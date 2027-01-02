"""The monthly run: a failed optional source, a bad rerun and the merge step.

All records are made-up fixtures in temporary folders.
"""
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
import build_metrics  # noqa: E402
import check_drift  # noqa: E402
import pipeline_common as pc  # noqa: E402
from test_pipeline import make_root, run  # noqa: E402

MONTH = "2026-11"


def rows_folder(folder: Path, counts: dict) -> Path:
    """Collector output: a count of rows, None for a failed source."""
    folder.mkdir(parents=True, exist_ok=True)
    for source, count in counts.items():
        status = {"status": "failed" if count is None else "ok"}
        (folder / f"{source}.manifest.json").write_text(json.dumps(status))
        if count is not None:
            (folder / f"{source}.csv").write_text("id\n" + "x\n" * count)
    return folder


def snapshot(folder: Path, records: dict) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    body = "".join(f"{s},{n}\n" for s, n in records.items())
    (folder / "source_rows.csv").write_text("source,records\n" + body)
    return folder


GOOD = {"openalex": 100, "fda": 100, "ema": 100, "nih": 100, "ukri": 100}


def gate(tmp_path, counts, published=None, accept=()):
    snapshot(tmp_path / "snap" / "2026-10", GOOD)
    rows = rows_folder(tmp_path / "rows", counts)
    public = snapshot(tmp_path / "public", published) if published else None
    errors, warnings = check_drift.gate(MONTH, rows, tmp_path / "snap", public, set(accept))
    return errors, warnings, rows


@pytest.mark.parametrize("ukri", [None, 0, 5])
def test_bad_optional_source_is_set_aside_and_publishing_goes_on(tmp_path, ukri):
    errors, warnings, rows = gate(tmp_path, {**GOOD, "ukri": ukri})
    assert errors == []
    assert any(w.startswith("ukri:") for w in warnings)
    assert check_drift.collected_rows(rows, "ukri") is None


@pytest.mark.parametrize("fda", [None, 0, 5])
def test_bad_required_source_stops_the_run(tmp_path, fda):
    errors, _, _ = gate(tmp_path, {**GOOD, "fda": fda})
    assert len(errors) == 1 and errors[0].startswith("fda:")


@pytest.mark.parametrize("ukri", [None, 0, 5])
def test_rerun_never_replaces_published_data_with_less(tmp_path, ukri):
    errors, _, rows = gate(tmp_path, {**GOOD, "ukri": ukri}, published=GOOD)
    assert len(errors) == 1 and "rerun would replace" in errors[0]
    if ukri:
        assert check_drift.collected_rows(rows, "ukri") == ukri  # nothing was deleted


def test_accept_lets_a_looked_at_change_through(tmp_path):
    errors, warnings, _ = gate(tmp_path, {**GOOD, "ukri": None}, published=GOOD, accept=["ukri"])
    assert errors == [] and any("accepted" in w for w in warnings)


def test_optional_source_never_collected_is_silent(tmp_path):
    errors, warnings, _ = gate(tmp_path, GOOD)
    assert errors == [] and warnings == []


def test_country_only_source_is_optional_but_kept_on_a_rerun(tmp_path):
    errors, warnings, _ = gate(tmp_path, {**GOOD, "dst_india": None})
    assert errors == [] and any(w.startswith("dst_india:") for w in warnings)
    public = snapshot(tmp_path / "public", GOOD)
    (public / "country_condition.manifest.json").write_text(
        json.dumps({"grant_sources": {"dst_india": "ok"}}))
    errors, _ = check_drift.gate(MONTH, tmp_path / "rows", tmp_path / "snap", public, set())
    assert len(errors) == 1 and errors[0].startswith("dst_india:")


def test_vanished_condition_and_empty_table_are_errors(tmp_path):
    before, after = tmp_path / "a", tmp_path / "b"
    for folder, value in ((before, "40"), (after, "0")):
        snapshot(folder, GOOD)
        (folder / "condition_summary.csv").write_text(
            f"condition_id,papers_total,fda_applications,ema_medicines\nasthma,100,{value},3\n"
            f"gout,100,40,3\n")
        (folder / "topics.csv").write_text("a\n" + ("x\n" if folder == before else ""))
    problems = check_drift.compare_values(before, after, set())
    assert any("asthma" in p for p in problems)
    assert any(p.startswith("topics.csv") for p in problems)
    assert any(p.startswith("total fda_applications") for p in problems)


def test_published_2026_11_passes_against_itself():
    current = ROOT / "data" / "snapshots" / MONTH
    errors, _ = check_drift.check_snapshot(MONTH, current.parent, current, set())
    assert errors == []


def test_amounts_are_blank_when_the_source_has_none(tmp_path):
    out = run(make_root(tmp_path))
    breast = {r["condition_id"]: r for r in pc.read_csv(out / "condition_summary.csv")}
    assert breast["breast-cancer"]["commitment_usd"] == ""
    assert {r["commitment_usd"] for r in pc.read_csv(out / "grants_by_year.csv")} == {""}


def test_one_sex_group_per_grant():
    female, male, both, none = pc.BUCKETS
    rows = [{"source": "nih", "grant_key": key, "record_sex_bucket": bucket} for key, bucket in
            (("a", female), ("a", none), ("b", female), ("b", male), ("", none), ("", female))]
    build_metrics.one_bucket_per_grant(rows)
    assert [r["record_sex_bucket"] for r in rows] == [female, female, both, both, none, female]


def test_rebuilding_an_older_month_keeps_latest(tmp_path):
    root = make_root(tmp_path)
    newer = root / "data" / "snapshots" / "2026-12"
    newer.mkdir(parents=True)
    run(root)
    assert not (root / "data" / "snapshots" / "latest").exists()
    shutil.rmtree(newer)
    run(root)
    assert (root / "data" / "snapshots" / "latest").is_dir()


# The merge step of the workflow, run with a stand-in for the GitHub command line.

def workflow(name: str) -> dict:
    return yaml.safe_load((ROOT / ".github" / "workflows" / name).read_text())


def merge_script() -> str:
    steps = workflow("monthly_refresh.yml")["jobs"]["publish"]["steps"]
    return next(s["run"] for s in steps if s.get("name", "").startswith("Open a pull request"))


FAKE_GH = """#!/bin/sh
echo "$@" >> "$LOG"
case "$1 $2" in
  "pr create") echo https://example.invalid/pr/1 ;;
  "pr view") echo MERGED ;;
  api*) echo "$RESULT" ;;
esac
"""


def run_merge_step(tmp_path, result: str):
    bin_dir, repo, origin = tmp_path / "bin", tmp_path / "work", tmp_path / "origin.git"
    bin_dir.mkdir()
    for name, body in (("gh", FAKE_GH), ("sleep", "#!/bin/sh\n")):
        (bin_dir / name).write_text(body)
        (bin_dir / name).chmod(0o755)
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
           "LOG": str(tmp_path / "gh.log"), "RESULT": result, "MONTH": MONTH,
           "GITHUB_RUN_ID": "1", "GITHUB_RUN_ATTEMPT": "2", "GITHUB_REPOSITORY": "o/r"}
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run([*git, "init", "-q", "--bare", str(origin)], check=True)
    subprocess.run([*git, "clone", "-q", str(origin), str(repo)], check=True)
    for folder in ("data/snapshots", "paper"):
        (repo / folder).mkdir(parents=True)
        (repo / folder / "f").write_text("new")
    done = subprocess.run(["bash", "-e", "-c", merge_script()], cwd=repo, env=env,
                          capture_output=True, text=True)
    return done, (tmp_path / "gh.log").read_text()


def test_merges_only_after_the_checks_status_succeeds(tmp_path):
    done, log = run_merge_step(tmp_path, "success")
    assert done.returncode == 0, done.stdout + done.stderr
    assert log.index("workflow run ci.yml") < log.index("pr merge") < log.index("pages.yml")


@pytest.mark.parametrize("result", ["failure", ""])
def test_leaves_the_pull_request_open_without_a_pass(tmp_path, result):
    done, log = run_merge_step(tmp_path, result)
    assert done.returncode == 1
    assert "pr merge" not in log and "pages.yml" not in log


def test_dispatched_checks_report_under_the_required_name():
    jobs = workflow("ci.yml")["jobs"]
    assert jobs["report"]["needs"] == "checks"
    # Only the monthly refresh's own branch, dispatched by the workflow.
    condition = " ".join(jobs["report"]["if"].split())
    for part in ("github.event_name == 'workflow_dispatch'",
                 "&& startsWith(github.ref, 'refs/heads/refresh/')",
                 "&& github.actor == 'github-actions[bot]'"):
        assert part in condition
    assert "||" not in condition
    assert jobs["report"]["permissions"] == {"statuses": "write"}
    assert "context=checks" in jobs["report"]["steps"][0]["run"]


def test_required_sources_stop_the_job_and_optional_ones_do_not():
    collect = workflow("monthly_refresh.yml")["jobs"]["collect"]
    optional = collect["continue-on-error"]
    for source in collect["strategy"]["matrix"]["source"]:
        name = "wellcome" if source == "charity" else source
        assert (f'"{source}"' in optional) != (name in pc.REQUIRED_SOURCES)


# A run that stops on OpenAlex's daily allowance leaves a note, and resume_refresh.yml acts on it.

def run_collect_step(tmp_path, manifest: dict, status: int):
    steps = workflow("monthly_refresh.yml")["jobs"]["collect"]["steps"]
    script = next(s["run"] for s in steps if s.get("name") == "Collect")
    fake = tmp_path / "bin" / "python"
    fake.parent.mkdir()
    rows = f"data/raw/{MONTH}/rows"
    fake.write_text(f"#!/bin/sh\necho '{json.dumps(manifest)}' > {rows}/openalex.manifest.json\n"
                    f"exit {status}\n")
    fake.chmod(0o755)
    env = {**os.environ, "PATH": f"{fake.parent}{os.pathsep}{os.environ['PATH']}",
           "MONTH": MONTH, "SOURCE": "openalex", "SKIP": "ukri,rcn", "ACCEPT": ""}
    done = subprocess.run(["bash", "-e", "-c", script], cwd=tmp_path, env=env,
                          capture_output=True, text=True)
    note = tmp_path / "resume" / "openalex.json"
    return done.returncode, json.loads(note.read_text()) if note.exists() else None


def test_a_stop_on_the_allowance_leaves_a_note(tmp_path):
    code, note = run_collect_step(tmp_path, {"stopped_reason": "daily budget exhausted"}, 2)
    assert code == 2  # still a failed job, so nothing partial is published
    assert note == {"month": MONTH, "skip": "ukri,rcn", "accept": ""}


def test_other_openalex_failures_leave_no_note(tmp_path):
    assert run_collect_step(tmp_path, {"stopped_reason": None}, 2) == (2, None)


def run_resume_step(tmp_path, status="completed", marker="7", month="2999-01"):
    script = workflow("resume_refresh.yml")["jobs"]["resume"]["steps"][0]["run"]
    with zipfile.ZipFile(tmp_path / "note.zip", "w") as archive:
        archive.writestr("openalex.json",
                         json.dumps({"month": month, "skip": "ukri,rcn", "accept": ""}))
    fake = tmp_path / "bin" / "gh"
    fake.parent.mkdir()
    fake.write_text('#!/bin/sh\necho "$@" >> "$LOG"\ncase "$*" in\n'
                    f'  *"/runs?"*) echo "11 {status}" ;;\n'
                    f'  *"/artifacts?"*) echo "{marker}" ;;\n'
                    f'  *"/zip") cat "{tmp_path / "note.zip"}" ;;\nesac\n')
    fake.chmod(0o755)
    env = {**os.environ, "PATH": f"{fake.parent}{os.pathsep}{os.environ['PATH']}",
           "LOG": str(tmp_path / "gh.log"), "GITHUB_REPOSITORY": "o/r"}
    done = subprocess.run(["bash", "-e", "-c", script], cwd=tmp_path, env=env,
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr
    return [line for line in (tmp_path / "gh.log").read_text().splitlines()
            if line.startswith("workflow run")]


def test_resumes_with_the_same_month_and_choices(tmp_path):
    assert run_resume_step(tmp_path) == [
        "workflow run monthly_refresh.yml --ref main -f month=2999-01 -f skip=ukri,rcn -f accept="]


@pytest.mark.parametrize("case", [{"status": "in_progress"}, {"marker": ""}, {"month": "2000-01"}])
def test_does_not_resume_a_running_finished_or_old_month(tmp_path, case):
    assert run_resume_step(tmp_path, **case) == []
