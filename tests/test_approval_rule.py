"""US and EU approvals are counted by the same rule: still marketed or authorised."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from normalize_and_join import on_us_market  # noqa: E402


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
