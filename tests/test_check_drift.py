import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import check_drift  # noqa: E402


def write(folder: Path, name: str, rows: int) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text("condition_id\n" + "x\n" * rows, encoding="utf-8")


def test_flags_large_drop_and_missing_table(tmp_path):
    write(tmp_path / "a", "fda.csv", 100)
    write(tmp_path / "a", "ema.csv", 10)
    write(tmp_path / "b", "fda.csv", 20)
    problems = check_drift.compare(tmp_path / "a", tmp_path / "b")
    assert len(problems) == 2


def test_small_change_passes(tmp_path):
    write(tmp_path / "a", "fda.csv", 100)
    write(tmp_path / "b", "fda.csv", 110)
    assert check_drift.compare(tmp_path / "a", tmp_path / "b") == []
