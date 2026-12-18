import unittest
from pathlib import Path

from tools.reconcile_wo90358_v23 import SCHEMA_VERSION, reconcile_v23_inventory


class Wo90358ReconcileTests(unittest.TestCase):
    def test_reconciles_v22_inventory_against_consumer_anchors(self):
        inv = Path("EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv")
        if not inv.is_file():
            self.skipTest("EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv not present")
        report = reconcile_v23_inventory(inv)
        self.assertEqual(report["schema_version"], SCHEMA_VERSION)
        self.assertGreater(report["summary"]["total_records"], 700)
        counts = report["summary"]["promotion_counts"]
        self.assertGreaterEqual(counts.get("CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED", 0), 9)
        self.assertGreaterEqual(counts.get("CONSUMER_CONFIRMED", 0), 1)


if __name__ == "__main__":
    unittest.main()
