"""WHO figures reach the built site and never the repository's data folder."""
import csv
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import add_burden_to_site as site  # noqa: E402

TABLE = ["iso3", "condition_id", "burden_status", "burden_year", "dalys_thousands",
         "dalys_thousands_female", "dalys_thousands_male", "dalys_per_100k", "rate_measure",
         "rate_value", "rate_unit", "rate_year", "burden_source_url"]


def write(path, columns, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, columns, restval="")
        writer.writeheader()
        writer.writerows(rows)


def test_merge_fills_site_copy(tmp_path):
    write(tmp_path / "country_condition.csv", TABLE,
          [{"iso3": "IND", "condition_id": "malaria", "burden_status": "see_source"}])
    columns = ["iso3", "condition_id", "measure", "sex", "value", "unit", "year", "source_url"]
    base = {"iso3": "IND", "condition_id": "malaria", "year": "2023", "source_url": "https://w"}
    write(tmp_path / "burden_country.csv", columns, [
        {**base, "measure": "dalys_thousands", "sex": "both", "value": "10"},
        {**base, "condition_id": "", "measure": "population_thousands", "sex": "both",
         "value": "2000"}])
    assert site.main([str(tmp_path), str(tmp_path)]) == 0
    with (tmp_path / "country_condition.csv").open(encoding="utf-8") as handle:
        [row] = list(csv.DictReader(handle))
    assert row["dalys_thousands"] == "10" and row["dalys_per_100k"] == "500.0"
    assert row["burden_status"] == "estimated"


def test_refuses_the_repository_data_folder(tmp_path):
    with pytest.raises(SystemExit):
        site.main([str(tmp_path), str(ROOT / "data" / "snapshots" / "latest")])
