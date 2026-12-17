import hashlib
import unittest

from tools.blue_sky_reader_context_probe import (
    build_context_report,
    evaluate_contexts_after_discovery,
)


def sample_report(rom):
    return {
        "target_rom_sha256": hashlib.sha256(rom).hexdigest(),
        "input_contract": {"known_good_anchor_input": False},
        "samples": [{
            "sample_id": "scalar:100",
            "sample_kind": "direct_reader_scalar_load",
            "seed_address": "0x00100",
            "seed_address_space": "file_offset",
            "element_width_bytes": 2,
            "sample_byte_length": 2,
        }],
    }


class ReaderContextDiscriminationTests(unittest.TestCase):
    def test_longer_context_reduces_ambiguous_two_byte_matches(self):
        rom = bytearray([0xEE]) * 0x1000
        rom[0x100:0x108] = bytes.fromhex("123456789abcdef0")
        rom[0x300:0x308] = bytes.fromhex("123456789abcdef0")
        rom[0x500:0x508] = bytes.fromhex("1234ffffffffffee")
        report = build_context_report(bytes(rom), sample_report(bytes(rom)), window_sizes=(2, 4, 8))
        rows = {row["context_window_bytes"]: row for row in report["contexts"]}
        self.assertEqual(rows[2]["occurrence_search"]["total_match_count"], 3)
        self.assertEqual(rows[4]["occurrence_search"]["total_match_count"], 2)
        self.assertEqual(rows[8]["occurrence_search"]["total_match_count"], 2)
        self.assertFalse(report["search_policy"]["context_window_is_object_extent"])
        self.assertEqual(report["summary"]["candidate_count_added"], 0)

    def test_anchor_labels_are_compared_only_after_context_search(self):
        rom = bytearray([0xEE]) * 0x1000
        rom[0x100:0x108] = bytes.fromhex("123456789abcdef0")
        rom[0x300:0x308] = bytes.fromhex("123456789abcdef0")
        report = build_context_report(bytes(rom), sample_report(bytes(rom)), window_sizes=(8,))
        evaluation = evaluate_contexts_after_discovery(report, {
            "anchors": [{
                "anchor_id": "test-location",
                "anchor_class": "uprev_oem_source",
                "address": "0x00300",
                "provider_expectation": {},
            }]
        })
        self.assertEqual(evaluation["anchors_with_context_occurrence_match"], 1)
        self.assertFalse(evaluation["anchors_used_as_context_seeds"])
        self.assertFalse(evaluation["anchor_rows"][0]["is_xml_recovery"])

    def test_rejects_sample_report_for_another_target(self):
        rom = bytes([0xEE]) * 0x1000
        wrong = sample_report(rom)
        wrong["target_rom_sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            build_context_report(rom, wrong)


if __name__ == "__main__":
    unittest.main()
