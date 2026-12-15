from __future__ import annotations

import unittest

from tools.v22_cfg_role_audit import audit


class CfgRoleAuditTests(unittest.TestCase):
    def test_role_and_reconciliation_arithmetic(self):
        sweep = [
            {"addr_type": "table", "address": "4096"},
            {"addr_type": "axis1", "address": "8192"},
            {"addr_type": "axis2", "address": "12288"},
            {"addr_type": "table", "address": "8192"},
            {"addr_type": "axis1", "address": "16384"},
            {"addr_type": "axis2", "address": "16384"},
        ]
        recon = [
            {"address": "4096", "classification": "ROOT_MATCH", "is_top_level": "True", "is_axis_only": "False", "in_v22_root": "True", "in_v22_axis": "False"},
            {"address": "8192", "classification": "AXIS_MATCH", "is_top_level": "True", "is_axis_only": "False", "in_v22_root": "False", "in_v22_axis": "True"},
            {"address": "12288", "classification": "AXIS_MATCH", "is_top_level": "False", "is_axis_only": "True", "in_v22_root": "False", "in_v22_axis": "True"},
            {"address": "16384", "classification": "AXIS_MATCH", "is_top_level": "False", "is_axis_only": "True", "in_v22_root": "False", "in_v22_axis": "True"},
        ]
        result = audit(sweep, recon)
        self.assertEqual(result["observation_rows"], 6)
        self.assertEqual(result["unique_table_addresses"], 2)
        self.assertEqual(result["unique_axis1_addresses"], 2)
        self.assertEqual(result["unique_axis2_addresses"], 2)
        self.assertEqual(result["unique_combined_addresses"], 4)
        self.assertEqual(result["unique_axis_only_addresses"], 2)
        self.assertEqual(result["unique_addresses_with_multiple_observation_roles"], 2)
        self.assertEqual(result["multiple_role_patterns"], {"axis1+axis2": 1, "axis1+table": 1})
        self.assertEqual(result["cfg_role_partition"]["sum"], 4)
        self.assertEqual(result["reconciliation_classification_sum"], 4)
        self.assertEqual(result["v22_membership"]["represented_union"], 4)

    def test_rejects_reconciliation_address_set_mismatch(self):
        sweep = [{"addr_type": "table", "address": "4096"}]
        recon = []
        with self.assertRaises(ValueError):
            audit(sweep, recon)

    def test_rejects_duplicate_reconciliation_address(self):
        sweep = [{"addr_type": "table", "address": "4096"}]
        row = {"address": "4096", "classification": "ROOT_MATCH", "is_top_level": "True", "is_axis_only": "False", "in_v22_root": "True", "in_v22_axis": "False"}
        with self.assertRaises(ValueError):
            audit(sweep, [row, row])


if __name__ == "__main__":
    unittest.main()
