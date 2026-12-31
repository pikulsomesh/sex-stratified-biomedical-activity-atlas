import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import ci_checks  # noqa: E402


def test_detects_key_in_query_string():
    url = "https://api.openalex.org/works?" + "api_key=" + "a" * 24
    assert ci_checks.scan_text(url, "x")


def test_detects_email_but_allows_noreply():
    address = "someone" + "@" + "mail.test"
    assert ci_checks.scan_text(address, "x")
    assert not ci_checks.scan_text("41898282+bot" + "@users.noreply.github.com", "x")


def test_tone_pattern():
    assert ci_checks.TONE.search("This shows " + "neg" + "lect")
    assert not ci_checks.TONE.search("Records with a missing sex field are reported as missing.")
