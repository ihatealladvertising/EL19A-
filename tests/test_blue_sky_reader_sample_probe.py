import unittest

from tools.blue_sky_reader_sample_probe import (
    build_reader_sample_report,
    evaluate_occurrences_after_discovery,
)


def hypotheses(rom: bytes) -> dict:
    import hashlib
    return {
        "target_rom_sha256": hashlib.sha256(rom).hexdigest(),
        "direct_reader_candidate_discovery": {
            "configuration": {"enabled": True, "eligible_address_space": "file_offset"},
            "roots": [{
                "root_id": "root:200",
                "base": 0x200,
                "address_space": "file_offset",
                "root_status": "sparse_reader_root_lower_bound_only",
                "element_width_bytes": 2,
                "observed_offsets": [0, 4],
                "minimum_observed_span_bytes": 6,
                "observation_count": 2,
                "reader_site_count": 2,
                "geometry_synthesized": False,
            }],
            "rejected": [{
                "object_base": 0x600,
                "address_space": "file_offset",
                "element_width_bytes": 2,
                "reason_code": "insufficient_distinct_vector_offsets",
                "details": {"observed_offsets": [0, 2], "reader_sites": ["0x350"]},
            }],
        },
        "candidates": [{
            "candidate_id": "scalar:100",
            "candidate_kind": "direct_reader_candidate",
            "address": 0x100,
            "address_space": "file_offset",
            "discovery_evidence": {
                "basis": "explicit_ram_alias_translated_resolved_direct_pointer_reads",
                "candidate_extent_status": "observed_scalar_load_width_only",
                "candidate_byte_length": 2,
                "observation_count": 3,
                "reader_site_count": 2,
                "reader_sites": ["0x310", "0x320"],
            },
        }],
    }


class ReaderSampleOccurrenceProbeTests(unittest.TestCase):
    def test_scalar_and_sparse_observed_word_patterns_are_location_hypotheses_only(self):
        rom = bytearray([0xFF]) * 0x1000
        rom[0x100:0x102] = b"\x12\x34"
        rom[0x300:0x302] = b"\x12\x34"
        rom[0x200:0x202] = b"\x01\x02"
        rom[0x204:0x206] = b"\x03\x04"
        rom[0x400:0x402] = b"\x01\x02"
        rom[0x404:0x406] = b"\x03\x04"
        rom[0x600:0x602] = b"\x05\x06"
        rom[0x602:0x604] = b"\x07\x08"
        rom[0x700:0x702] = b"\x05\x06"
        rom[0x702:0x704] = b"\x07\x08"

        report = build_reader_sample_report(bytes(rom), hypotheses(bytes(rom)))
        scalar = next(row for row in report["samples"] if row["sample_kind"] == "direct_reader_scalar_load")
        sparse = next(row for row in report["samples"] if row["sample_kind"] == "sparse_reader_observed_word_pattern")
        control = report["low_support_controls"][0]

        self.assertIn(0x300, scalar["occurrence_search"]["match_offsets"])
        self.assertIn(0x400, sparse["occurrence_search"]["match_offsets"])
        self.assertIn(0x700, control["occurrence_search"]["match_offsets"])
        self.assertEqual(report["summary"]["candidate_count_added"], 0)
        self.assertEqual(report["summary"]["xml_declarations_added"], 0)
        self.assertFalse(report["input_contract"]["known_good_anchor_input"])
        self.assertFalse(sparse["complete_object_extent_proven"])
        self.assertFalse(sparse["geometry_synthesized"])

    def test_evaluation_labels_are_joined_only_after_probe(self):
        rom = bytearray([0xFF]) * 0x1000
        rom[0x100:0x102] = b"\x12\x34"
        rom[0x300:0x302] = b"\x12\x34"
        report = build_reader_sample_report(bytes(rom), hypotheses(bytes(rom)))
        evaluation = evaluate_occurrences_after_discovery(
            report,
            {"anchors": [{
                "anchor_id": "label-300",
                "anchor_class": "uprev_oem_source",
                "address_space": "file_offset",
                "address": "0x00300",
                "provider_expectation": {},
            }]},
        )
        self.assertTrue(evaluation["labels_attached_after_sample_search"])
        self.assertFalse(evaluation["anchors_used_as_sample_seeds"])
        self.assertEqual(evaluation["anchors_with_sample_occurrence_match"], 1)
        self.assertFalse(evaluation["anchor_rows"][0]["is_scanner_detection"])

    def test_rejects_hypotheses_for_a_different_image(self):
        rom = bytes([0xFF]) * 0x100
        wrong = hypotheses(rom)
        wrong["target_rom_sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            build_reader_sample_report(rom, wrong)


if __name__ == "__main__":
    unittest.main()
