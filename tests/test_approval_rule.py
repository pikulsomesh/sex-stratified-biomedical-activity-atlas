"""US and EU approvals are counted by the same rule: still marketed or authorised."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from normalize_and_join import on_us_market  # noqa: E402
import normalize_and_join  # noqa: E402


class UsMarketStatus(unittest.TestCase):
    def test_marketed_products_count(self):
        for statuses in ("Prescription", "Over-the-counter", "Discontinued; Prescription"):
            self.assertTrue(on_us_market(statuses), statuses)

    def test_discontinued_or_tentative_do_not_count(self):
        for statuses in ("Discontinued", "None (Tentative Approval)",
                         "Discontinued; None (Tentative Approval)"):
            self.assertFalse(on_us_market(statuses), statuses)

    def test_unknown_status_is_kept(self):
        self.assertTrue(on_us_market(""))


if __name__ == "__main__":
    unittest.main()


def test_ingredients_ignore_salts_and_biosimilar_suffixes():
    f = normalize_and_join.ingredients
    assert f("METFORMIN HYDROCHLORIDE; SITAGLIPTIN PHOSPHATE ANHYDROUS", r"[;/,]") == ["metformin", "sitagliptin"]
    assert f("AFLIBERCEPT-JBVF", r"[;/,]") == ["aflibercept"]
    assert f("ESTROGENS, CONJUGATED", r"[;/,]") == ["estrogens"]
    assert f("interferon beta-1a", r"[;+/]") == ["interferon beta-1a"]
    assert f("alendronic acid (as sodium trihydrate);colecalciferol", r"[;+/]") == ["alendronic acid", "colecalciferol"]
    assert f("potassium chloride", r"[;+/]") == ["potassium chloride"]


def test_eu_generics_are_not_counted(tmp_path):
    header = "condition_id,snapshot_id,mapping_status,medicine_status,generic_or_hybrid,ema_product_number,active_substance"
    (tmp_path / "ema.csv").write_text(header + "\nx,2026-11,mapped,Authorised,No,1,docetaxel\nx,2026-11,mapped,Authorised,Yes,2,docetaxel\n")
    assert [r["product_id"] for r in normalize_and_join.approvals(tmp_path)] == ["1"]
