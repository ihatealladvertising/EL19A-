from __future__ import annotations

import unittest

from tools.v22_cfg_candidate_screen import screen_candidate


class WidthAwareCandidateScreenTests(unittest.TestCase):
    def test_uint16_big_endian_counts_elements_not_bytes(self):
        # Four U16 values: 1, 1, 256, 2. There are 3 unique elements.
        rom = bytes([0x00, 0x01, 0x00, 0x01, 0x01, 0x00, 0x00, 0x02])
        row = {
            "address": "0",
            "address_hex": "0x00000",
            "classification": "ROOT_ABSENT",
            "helper": "1",
            "helper_hex": "0x00001",
            "helper_kind": "2D_IMPL",
            "call_pc": "2",
            "call_pc_hex": "0x00002",
            "dim1": "4",
            "dim2": "1",
            "elem_type": "uint16",
        }
        result = screen_candidate(rom, row, "big")
        self.assertEqual(result["window_bytes"], "8")
        self.assertEqual(result["distinct_byte_values"], "3")
        self.assertEqual(result["distinct_element_values"], "3")
        self.assertEqual(result["element_min"], "1")
        self.assertEqual(result["element_max"], "256")
        self.assertEqual(result["byte_order"], "big")
        self.assertEqual(result["extent_status"], "CFG_HELPER_SHAPE_ONLY_NOT_INDEPENDENTLY_VERIFIED")
        self.assertEqual(result["candidate_table_status"], "NOT_ESTABLISHED")
        self.assertEqual(result["semantic_disposition"], "UNRESOLVED")

    def test_flat_u16_values_not_confused_with_byte_diversity(self):
        # Same value 0x0101 repeated: two distinct byte values, one element value.
        rom = bytes([0x01, 0x01] * 4)
        row = {
            "address": "0", "address_hex": "0x00000",
            "classification": "HOLD", "helper": "", "helper_hex": "",
            "helper_kind": "3D_IMPL", "call_pc": "", "call_pc_hex": "",
            "dim1": "4", "dim2": "1", "elem_type": "uint16",
        }
        result = screen_candidate(rom, row, "big")
        self.assertEqual(result["distinct_byte_values"], "1")
        self.assertEqual(result["distinct_element_values"], "1")
        self.assertEqual(result["screening_result"], "FLAT_ELEMENT_PAYLOAD")

    def test_rejects_out_of_bounds_helper_shaped_window(self):
        rom = bytes([0] * 7)
        row = {
            "address": "0", "address_hex": "0x00000",
            "classification": "ROOT_ABSENT", "helper": "", "helper_hex": "",
            "helper_kind": "2D_IMPL", "call_pc": "", "call_pc_hex": "",
            "dim1": "4", "dim2": "1", "elem_type": "uint16",
        }
        with self.assertRaises(ValueError):
            screen_candidate(rom, row, "big")


if __name__ == "__main__":
    unittest.main()
