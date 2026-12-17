import hashlib
import unittest

from lib.romtool.reader_sample_occurrence_discovery import discover_reader_sample_occurrence_candidates


class ReaderSampleOccurrenceDiscoveryTests(unittest.TestCase):
    def test_minimum_reader_span_exact_occurrences_form_noncomplete_geometry_candidates(self):
        rom = bytearray([0xEE] * 0x2000)
        sample = bytes.fromhex("123456789abcdef01122334455667788")
        for address in (0x100, 0x500, 0x900):
            rom[address:address + len(sample)] = sample
        # Near miss shares the first 14 bytes but differs before byte 16.
        rom[0xD00:0xD10] = sample[:14] + b"\xAA\xBB"

        direct = {
            "target_rom_sha256": hashlib.sha256(rom).hexdigest(),
            "candidates": [],
            "roots": [{
                "root_id": "sparse-root:100",
                "base": 0x100,
                "address_space": "file_offset",
                "root_status": "sparse_reader_root_lower_bound_only",
                "element_width_bytes": 2,
                "element_type_hypothesis": "int16",
                "observed_offsets": [0, 6, 8, 14],
                "minimum_observed_span_bytes": 16,
                "reader_sites": ["0x310", "0x320"],
                "reader_site_count": 2,
                "observation_count": 5,
                "geometry_synthesized": False,
            }],
        }
        report = discover_reader_sample_occurrence_candidates(
            {"candidates": []}, bytes(rom), direct,
            enabled=True, include_minimum_span_roots=True,
            include_scalar_occurrences=False,
        )
        self.assertEqual(report["summary"]["formed_candidate_count"], 3)
        self.assertEqual(
            [row["base"] for row in report["candidates"]],
            [0x100, 0x500, 0x900],
        )
        self.assertTrue(all(row["complete_object_extent_proven"] is False for row in report["candidates"]))
        self.assertTrue(all(row["candidate_kind"] == "reader_sample_occurrence_candidate" for row in report["candidates"]))
        self.assertEqual(report["summary"]["total_exact_occurrence_hits"], 3)
        self.assertFalse(report["configuration"]["known_good_anchor_input"])

    def test_occurrence_alignment_and_per_pattern_cap_are_enforced(self):
        rom = bytearray([0xEE] * 0x1000)
        sample = bytes.fromhex("1020304050607080")
        for address in (0x100, 0x300, 0x500, 0x701):
            rom[address:address + len(sample)] = sample
        direct = {
            "target_rom_sha256": hashlib.sha256(rom).hexdigest(),
            "candidates": [],
            "roots": [{
                "root_id": "aligned-root",
                "base": 0x100,
                "address_space": "file_offset",
                "root_status": "sparse_reader_root_lower_bound_only",
                "element_width_bytes": 2,
                "element_type_hypothesis": "uint16",
                "observed_offsets": [0, 2, 6],
                "minimum_observed_span_bytes": 8,
                "reader_sites": ["0x310"],
                "observation_count": 2,
            }],
        }
        report = discover_reader_sample_occurrence_candidates(
            {"candidates": []}, bytes(rom), direct,
            enabled=True, include_minimum_span_roots=True,
            include_scalar_occurrences=False, max_occurrences_per_pattern=2,
        )
        pattern = report["patterns"][0]
        self.assertEqual(pattern["exact_occurrence_count"], 3)
        self.assertEqual(pattern["match_offsets"], ["0x000100", "0x000300"])
        self.assertTrue(pattern["match_list_truncated"])
        self.assertEqual(report["summary"]["truncated_pattern_count"], 1)
        self.assertEqual(report["summary"]["formed_candidate_count"], 2)
        self.assertEqual([row["base"] for row in report["candidates"]], [0x100, 0x300])
        self.assertNotIn("0x000701", pattern["match_offsets"])

    def test_scalar_occurrences_keep_value_collisions_as_explicit_review_load(self):
        rom = bytearray([0xFF] * 0x1000)
        for address in (0x100, 0x300, 0x500, 0x700):
            rom[address:address + 2] = b"\x12\x34"
        direct = {
            "target_rom_sha256": hashlib.sha256(rom).hexdigest(),
            "candidates": [{
                "candidate_id": "direct-reader:100",
                "candidate_kind": "direct_reader_candidate",
                "base": 0x100,
                "address_space": "file_offset",
                "reader_sites": [0x310, 0x320],
                "geometry_variants": [{"element_type": "int16", "dim1": 1, "dim2": 1}],
                "discovery_evidence": {
                    "basis": "explicit_ram_alias_translated_resolved_direct_pointer_reads",
                    "observation_count": 3,
                    "reader_site_count": 2,
                },
            }],
            "roots": [],
        }
        report = discover_reader_sample_occurrence_candidates(
            {"candidates": []}, bytes(rom), direct,
            enabled=True, include_minimum_span_roots=False,
            include_scalar_occurrences=True,
        )
        self.assertEqual([row["base"] for row in report["candidates"]], [0x300, 0x500, 0x700])
        self.assertEqual(report["summary"]["total_exact_occurrence_hits"], 4)
        self.assertTrue(all(row["extent_status"] == "observed_scalar_load_width_only" for row in report["candidates"]))
        self.assertEqual(report["configuration"]["known_good_anchor_input"], False)

    def test_existing_candidate_overlaps_suppress_sample_candidate(self):
        rom = bytearray([0xFF] * 0x1000)
        sample = b"\x10\x20\x30\x40\x50\x60"
        rom[0x100:0x106] = sample
        rom[0x300:0x306] = sample
        rom[0x500:0x600] = bytes(range(256))
        rom[0x508:0x50E] = sample
        direct = {
            "target_rom_sha256": hashlib.sha256(rom).hexdigest(),
            "candidates": [],
            "roots": [{
                "root_id": "root",
                "base": 0x100,
                "address_space": "file_offset",
                "root_status": "sparse_reader_root_lower_bound_only",
                "element_width_bytes": 1,
                "element_type_hypothesis": "uint8",
                "observed_offsets": [0, 2, 5],
                "minimum_observed_span_bytes": 6,
                "reader_sites": [0x400, 0x410],
                "observation_count": 2,
            }],
        }
        report = discover_reader_sample_occurrence_candidates(
            {"candidates": [{
                "base": 0x500,
                "spans": [{"start": 0x500, "byte_length": 0x100}],
            }]},
            bytes(rom), direct, enabled=True,
        )
        self.assertEqual([row["base"] for row in report["candidates"]], [0x100, 0x300])
        self.assertEqual(report["summary"]["skipped_existing_candidate_or_overlap_count"], 1)

    def test_rejects_stale_direct_reader_identity(self):
        rom = bytes([0xAA]) * 0x200
        direct = {"target_rom_sha256": "0" * 64, "candidates": [], "roots": []}
        with self.assertRaises(ValueError):
            discover_reader_sample_occurrence_candidates({"candidates": []}, rom, direct, enabled=True)


if __name__ == "__main__":
    unittest.main()
