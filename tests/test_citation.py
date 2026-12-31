"""The citation files parse, agree on the author and carry no email address."""
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def test_citation_files_agree():
    cff = yaml.safe_load((ROOT / "CITATION.cff").read_text(encoding="utf-8"))
    zenodo = json.loads((ROOT / ".zenodo.json").read_text(encoding="utf-8"))
    author = cff["authors"][0]
    assert zenodo["creators"] == [{"name": f"{author['family-names']}, {author['given-names']}",
                                   "affiliation": author["affiliation"]}]
    assert cff["title"] == zenodo["title"]
    for name in ("CITATION.cff", ".zenodo.json"):
        assert "@" not in (ROOT / name).read_text(encoding="utf-8")
