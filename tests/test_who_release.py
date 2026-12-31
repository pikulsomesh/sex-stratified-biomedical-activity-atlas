"""The monthly run records the WHO release without its figures, and flags changes."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import fetch_burden  # noqa: E402
import who_release  # noqa: E402

BASE = "https://cdn.who.int/media/x/daly_bycountry_age_sex_"


def site(terms="Use for public health", files=("2021_2026-10-01", "2023_2026-10-01")):
    def transport(url, headers):
        if url == fetch_burden.GHE_PAGE:
            links = "".join(f'<a href="{BASE}{f}.xlsx?v=1">x</a>' for f in files)
            return 200, {}, links.encode()
        if url == fetch_burden.TERMS_URL:
            return 200, {}, f"<nav>menu</nav><p>{terms}</p>".encode()
        if url.startswith(BASE):
            return 200, {}, url.encode()
        return 404, {}, b""
    return transport


def run(root, month, transport):
    flag = root / "flag.md"
    who_release.main(["--month", month, "--flag", str(flag)], root=root, transport=transport,
                     sleep=lambda s: None)
    path = root / "data" / "snapshots" / month / "who_release.json"
    return json.loads(path.read_text()), flag.read_text()


def test_newest_release_is_recorded_and_changes_are_flagged(tmp_path):
    record, note = run(tmp_path, "2026-11", site())
    assert record["year"] == 2023 and record["changes"] == [] and note == ""
    record, note = run(tmp_path, "2026-12", site())
    assert record["changes"] == []
    record, note = run(tmp_path, "2027-01",
                       site(terms="New terms", files=("2023_2026-10-01", "2024_2027-01-09")))
    assert record["year"] == 2024
    assert "estimate year changed: 2023 to 2024" in note and "terms page changed" in note


def test_outage_is_flagged_and_does_not_fail(tmp_path):
    record, note = run(tmp_path, "2026-11", lambda url, headers: (404, {}, b""))
    assert record["status"] == "failed" and "could not be read" in note
