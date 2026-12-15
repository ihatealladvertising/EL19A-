from __future__ import annotations

import unittest

from tools.v22_direct_read_join import classify_candidate


class DirectReadV22JoinRegressionTests(unittest.TestCase):
    def setUp(self):
        # Fixture follows the producer's real candidate field names:
        # base/base_hex, address/address_hex, and address_space.
        self.inventory = [
            {"role": "ROOT", "address_numeric": "4096", "address_space": "file_offset"},
            {"role": "AXIS", "address_numeric": "8192", "address_space": "file_offset"},
            {"role": "ROOT", "address_numeric": "12288", "address_space": "rom_ea"},
        ]

    def test_known_root_match_uses_producer_address_fields(self):
        candidate = {
            "base": 4096, "base_hex": "0x01000",
            "address": 4096, "address_hex": "0x01000",
            "address_space": "file_offset",
        }
        self.assertEqual(classify_candidate(candidate, self.inventory), "ROOT_MATCH")

    def test_axis_only_match(self):
        candidate = {
            "base": 8192, "base_hex": "0x02000",
            "address": 8192, "address_hex": "0x02000",
            "address_space": "file_offset",
        }
        self.assertEqual(classify_candidate(candidate, self.inventory), "AXIS_MATCH")

    def test_absent_address(self):
        candidate = {
            "base": 16384, "base_hex": "0x04000",
            "address": 16384, "address_hex": "0x04000",
            "address_space": "file_offset",
        }
        self.assertEqual(classify_candidate(candidate, self.inventory), "ABSENT_FROM_V22")

    def test_same_numeric_address_in_incompatible_space_is_not_joined(self):
        candidate = {
            "base": 4096, "base_hex": "0x01000",
            "address": 4096, "address_hex": "0x01000",
            "address_space": "rom_ea",
        }
        self.assertEqual(
            classify_candidate(candidate, self.inventory),
            "UNJOINABLE_SCHEMA_OR_ADDRESS_SPACE",
        )

    def test_obsolete_target_hex_is_not_silently_accepted(self):
        candidate = {"target_hex": "0x01000", "address_space": "file_offset"}
        self.assertEqual(
            classify_candidate(candidate, self.inventory),
            "UNJOINABLE_SCHEMA_OR_ADDRESS_SPACE",
        )


if __name__ == "__main__":
    unittest.main()
