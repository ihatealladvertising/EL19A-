import unittest

from tools.reconcile_direct_reader_candidates_v22 import reconcile


class DirectReaderV22ReconciliationTests(unittest.TestCase):
    def test_numeric_membership_preserves_unverified_coordinate_and_extents(self):
        inventory = [
            {"record_id": "ROOT:0x100", "role": "ROOT", "address": "0x00100", "address_numeric": "256", "name": "R1", "type": "1D", "sizex": "4", "sizey": "", "storage_type": "uint16", "address_space": "file_offset"},
            {"record_id": "AXIS:0x100:1", "role": "AXIS", "root_address": "0x00100", "root_name": "R1", "slot_index": "1", "name": "X1", "type": "X Axis", "address": "0x00180", "address_numeric": "384", "address_space": "file_offset"},
            {"record_id": "ROOT:0x200", "role": "ROOT", "address": "0x00200", "address_numeric": "512", "name": "R2", "type": "2D", "sizex": "2", "sizey": "2", "storage_type": "uint8", "address_space": "file_offset"},
            {"record_id": "ROOT:0x300", "role": "ROOT", "address": "0x00300", "address_numeric": "768", "name": "R3", "type": "3D", "sizex": "8", "sizey": "8", "storage_type": "unknown", "address_space": "file_offset"},
        ]
        def candidate(base, width=1):
            return {
                "candidate_id": f"direct:{base:05X}:{width}",
                "object_base": base,
                "object_base_hex": f"0x{base:05X}",
                "address_space": "rom_ea_candidate",
                "element_width_bytes": width,
                "extent_bytes": None,
                "extent_status": "NOT_PROVEN",
                "minimum_observed_span_bytes": width,
                "observed_offsets": [0],
                "reader_sites": [0x200],
                "discovery_class": "DIRECT_POINTER_READ",
                "target_read_instruction_observed": True,
                "candidate_window": [0x4000, 0x20000],
                "observations": ["direct-read:test"],
                "physical_semantics": "UNRESOLVED",
                "is_target_proof": False,
            }
        direct_scan = {
            "candidates": [
                candidate(0x100, 1),
                candidate(0x180, 1),
                candidate(0x104, 2),
                candidate(0x500, 4),
                candidate(0x100, 4),
            ],
            "coverage": {"direct_rom_read_candidate_count": 5},
        }
        rows, summary = reconcile(direct_scan, inventory)
        self.assertEqual(len(rows), 5)
        self.assertEqual(rows[0]["classification"], "ROOT_NUMERIC_MATCH")
        self.assertEqual(rows[1]["classification"], "AXIS_NUMERIC_MATCH")
        self.assertEqual(rows[2]["classification"], "ALIAS_OVERLAP_NUMERIC")
        self.assertEqual(rows[2]["alias_overlaps"][0]["byte_offset"], 4)
        self.assertEqual(rows[3]["classification"], "NOT_REPRESENTED_NUMERIC")
        self.assertEqual(rows[4]["classification"], "ROOT_NUMERIC_MATCH")
        self.assertFalse(rows[0]["coordinate_mapping_verified"])
        self.assertEqual(rows[0]["candidate_address_space"], "rom_ea_candidate")
        self.assertEqual(rows[0]["v22_address_space"], "file_offset")
        self.assertEqual(rows[0]["extent_status"], "NOT_PROVEN")
        self.assertFalse(rows[0]["is_target_proof"])
        self.assertEqual(summary["direct_reader_candidate_rows"], 5)
        self.assertEqual(summary["unique_direct_reader_object_bases"], 4)
        self.assertEqual(summary["duplicate_base_rows"], 1)
        self.assertEqual(summary["unresolved_root_extent_count"], 1)
        self.assertTrue(rows[3]["extent_checks_incomplete"])
        self.assertEqual(summary["historical_count_delta_rows"], 5 - 2066)


if __name__ == "__main__":
    unittest.main()
