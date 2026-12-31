import csv
from pathlib import Path

import build_sex_audit as ba

ROOT = Path(__file__).resolve().parent.parent


def rows():
    with (ROOT / "config" / "sex_mapping_audit.csv").open(newline="", encoding="utf-8") as h:
        return list(csv.DictReader(h))


def test_every_condition_once_in_one_of_five_groups():
    table = rows()
    assert len(table) == 100 == len({r["condition_id"] for r in table})
    assert {r["sex_group"] for r in table} == set(ba.GROUPS)


def test_group_counts_always_add_to_100():
    assert all(c["total"] == 100 for c in ba.group_counts(rows()))


def test_cut_off_boundaries():
    assert ba.label_of(1.5) == "female" and ba.label_of(1 / 1.5) == "male"
    assert ba.label_of(1.49) == "both" and ba.label_of(1.3, 1.25) == "female"


def test_no_burden_values_in_the_table():
    assert not any("daly_share" in name or "daly_rate" in name for name in ba.AUDIT)
