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
        # WO90366 target-local missing placement and scalars are emitted explicitly.
        by_addr = {r["root_address"].upper(): r for r in report["records"]}
        self.assertIn("0X10AA4", by_addr)
        self.assertFalse(by_addr["0X10AA4"]["in_v22_inventory"])
        self.assertEqual(by_addr["0X10AA4"]["promotion_class"], "CONSUMER_CONFIRMED")
        for addr in ("0X87C6", "0X8811", "0X88CE"):
            self.assertIn(addr, by_addr)
            self.assertEqual(by_addr[addr]["role"], "SCALAR")
            self.assertFalse(by_addr[addr]["in_v22_inventory"])
        # Ignition x-64 degree scaling is flagged on all three maps.
        for addr in ("0X09B2E", "0X09C2E", "0X09DAE"):
            self.assertTrue(by_addr[addr].get("ignition_scaling_flagged"))
            self.assertIn("map_data_value_units", by_addr[addr]["unresolved_attributes"])
        # sub_5425C destination correction is present.
        corr = report["wo90366_findings"]["trace_corrections"][0]
        self.assertEqual(corr["correct_destination"], "FFFF15C8+2*ch")
        self.assertIn("FFFF15C8+2*ch", corr["corrected_claim"])
        self.assertEqual(report["summary"]["new_placement_proposals"], 1)
        self.assertEqual(report["summary"]["new_scalar_proposals"], 3)
        self.assertEqual(report["summary"]["ignition_scaling_flags"], 3)
        self.assertEqual(report["summary"]["el91a_calibration_status"], "DEFERRED_MISSING_EL91A_PACKAGE")


if __name__ == "__main__":
    unittest.main()
