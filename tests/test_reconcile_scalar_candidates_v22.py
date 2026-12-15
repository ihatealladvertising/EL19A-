import unittest

from tools.reconcile_scalar_candidates_v22 import reconcile


class ScalarV22ReconciliationTests(unittest.TestCase):
    def test_root_axis_overlap_and_absence_are_separate(self):
        inventory = [
            {"record_id": "ROOT:0x100", "role": "ROOT", "address": "0x00100", "address_numeric": "256", "name": "R1", "type": "1D", "sizex": "4", "sizey": "", "storage_type": "uint16", "address_space": "file_offset"},
            {"record_id": "AXIS:0x100:1", "role": "AXIS", "root_address": "0x00100", "root_name": "R1", "slot_index": "1", "name": "X1", "type": "X Axis", "address": "0x00180", "address_numeric": "384", "address_space": "file_offset"},
            {"record_id": "ROOT:0x200", "role": "ROOT", "address": "0x00200", "address_numeric": "512", "name": "R2", "type": "2D", "sizex": "2", "sizey": "2", "storage_type": "uint8", "address_space": "file_offset"},
            {"record_id": "ROOT:0x300", "role": "ROOT", "address": "0x00300", "address_numeric": "768", "name": "R3", "type": "3D", "sizex": "8", "sizey": "8", "storage_type": "unknown", "address_space": "file_offset"},
        ]
        catalogue = {
            "scalar_candidates": [
                {"address": 0x100, "address_hex": "0x00100", "address_space": "file_offset", "ref_count": 2},
                {"address": 0x180, "address_hex": "0x00180", "address_space": "file_offset", "ref_count": 1},
                {"address": 0x104, "address_hex": "0x00104", "address_space": "file_offset", "ref_count": 3},
                {"address": 0x500, "address_hex": "0x00500", "address_space": "file_offset", "ref_count": 1},
            ]
        }
        rows, summary = reconcile(catalogue, inventory)
        by_addr = {row["address"]: row for row in rows}
        self.assertEqual(by_addr[0x100]["classification"], "ROOT_MATCH")
        self.assertEqual(by_addr[0x180]["classification"], "AXIS_MATCH")
        self.assertEqual(by_addr[0x104]["classification"], "ALIAS_OVERLAP")
        self.assertEqual(by_addr[0x104]["alias_overlaps"][0]["byte_offset"], 4)
        self.assertEqual(by_addr[0x500]["classification"], "NOT_REPRESENTED")
        self.assertTrue(all(row["is_target_proof"] is False for row in rows))
        self.assertTrue(all(row["semantic_disposition"] == "UNRESOLVED" for row in rows))
        self.assertEqual(summary["classification_counts"], {
            "ALIAS_OVERLAP": 1, "AXIS_MATCH": 1, "NOT_REPRESENTED": 1, "ROOT_MATCH": 1
        })
        self.assertEqual(summary["unresolved_root_extent_count"], 1)
        self.assertTrue(by_addr[0x500]["extent_checks_incomplete"])

    def test_coordinate_label_mismatch_is_explicit(self):
        inventory = [
            {"record_id": "ROOT:0x100", "role": "ROOT", "address": "0x00100", "address_numeric": "256", "name": "R1", "type": "1D", "sizex": "4", "sizey": "", "storage_type": "uint8", "address_space": "file_offset"},
        ]
        catalogue = {"scalar_candidates": [
            {"address": 0x100, "address_hex": "0x00100", "address_space": "rom_ea"}
        ]}
        rows, summary = reconcile(catalogue, inventory)
        self.assertTrue(rows[0]["coordinate_label_mismatch"])
        self.assertEqual(summary["coordinate_label_mismatch_count"], 1)


if __name__ == "__main__":
    unittest.main()
