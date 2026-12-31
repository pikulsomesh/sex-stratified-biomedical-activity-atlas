import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import check_drift  # noqa: E402


def write(folder: Path, records: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    body = "".join(f"{source},{count}\n" for source, count in records.items())
    (folder / "source_rows.csv").write_text("source,records\n" + body, encoding="utf-8")


def test_flags_large_drop_and_missing_source(tmp_path):
    write(tmp_path / "a", {"fda": 100, "ema": 10})
    write(tmp_path / "b", {"fda": 20})
    assert len(check_drift.compare(tmp_path / "a", tmp_path / "b")) == 2


def test_small_change_passes(tmp_path):
    write(tmp_path / "a", {"fda": 100})
    write(tmp_path / "b", {"fda": 110})
    assert check_drift.compare(tmp_path / "a", tmp_path / "b") == []
