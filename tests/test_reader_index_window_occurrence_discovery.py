import hashlib
import unittest

from lib.romtool.reader_index_window_occurrence_discovery import (
    discover_reader_index_window_occurrence_candidates,
)


class ReaderIndexWindowOccurrenceDiscoveryTests(unittest.TestCase):
    def _fixture(self):
        rom = bytearray([0xEE] * 0x2000)
        window = bytes.fromhex("80808080ffff74ff")
        for address in (0x100, 0x500):
            rom[address:address + len(window)] = window
        rom[0x800:0x808] = b"\x80" * 8
        rom[0xA00:0xA06] = b"\x80" * 6
        window = bytes(rom[0x100:0x108])
        report = {
            "schema": "sh705x-reader-index-window-probe-v1",
            "target_rom_sha256": hashlib.sha256(rom).hexdigest(),
            "input_contract": {
                "known_good_anchor_input": False,
                "uprev_crosswalk_input": False,
                "donor_input": False,
            },
            "alias_translation": {
                "translation_basis": "explicit_rom_ea_to_file_offset_delta",
                "file_offset": "0x000100",
                "alias_id": "test-alias",
            },
            "reader_observation": {
                "reader_pc": "0x4AE64",
                "reader_instruction": "mov.b @(R0,R5),R2",
                "addressing_mode": "indexed",
                "element_width_bytes": 1,
                "base_ram_ea": "0xFFFF67A8",
            },
            "selector_code_envelope": {
                "values": [0, 1, 5, 7, 15, 31],
                "basis": "static-code-literals-only",
                "is_proven_runtime_index_domain": False,
                "window_is_complete_object_extent": False,
            },
            "extracted_window": {
                "start": "0x000100",
                "byte_length": len(window),
                "bytes_hex": window.hex(),
                "sha256": hashlib.sha256(window).hexdigest(),
            },
            "search_and_output_policy": {
                "evaluation_labels_used_during_extraction": False,
                "candidate_count_added": 0,
                "xml_declarations_added": 0,
            },
            "evaluation_after_extraction": None,
        }
        return bytes(rom), report

    def test_full_window_occurrences_are_exact_and_non_promoting(self):
        rom, report = self._fixture()
        result = discover_reader_index_window_occurrence_candidates(
            {"candidates": []}, rom, report,
            enabled=True, include_full_window=True,
            include_prefix_clusters=False,
        )
        self.assertEqual(result["summary"]["full_window_occurrence_count"], 2)
        self.assertEqual(result["summary"]["formed_candidate_count"], 2)
        self.assertEqual(
            [row["base"] for row in result["candidates"]],
            [0x100, 0x500],
        )
        for row in result["candidates"]:
            self.assertEqual(row["candidate_kind"], "reader_index_window_occurrence_candidate")
            self.assertEqual(row["extent_status"], "code_derived_possible_index_window_only")
            self.assertFalse(row["complete_object_extent_proven"])
            self.assertFalse(row["discovery_evidence"]["runtime_index_domain_proven"])
            self.assertFalse(row["discovery_evidence"]["known_good_anchor_input"])
            self.assertEqual(row["geometry_variants"][0]["axes"], [])

    def test_prefix_hits_collapse_to_overlapping_clusters_and_skip_full_windows(self):
        rom, report = self._fixture()
        result = discover_reader_index_window_occurrence_candidates(
            {"candidates": []}, rom, report,
            enabled=True, include_full_window=True,
            include_prefix_clusters=True,
        )
        summary = result["summary"]
        self.assertEqual(summary["full_window_occurrence_count"], 2)
        self.assertEqual(summary["prefix_exact_occurrence_count"], 10)
        self.assertEqual(summary["prefix_overlap_cluster_count"], 4)
        self.assertEqual(summary["formed_full_window_candidate_count"], 2)
        self.assertEqual(summary["formed_prefix_cluster_candidate_count"], 2)
        self.assertEqual(summary["formed_candidate_count"], 4)
        prefix_candidates = [
            row for row in result["candidates"]
            if row["candidate_kind"] == "reader_index_prefix_cluster_candidate"
        ]
        self.assertEqual([row["base"] for row in prefix_candidates], [0x800, 0xA00])
        self.assertTrue(all(row["extent_status"] == "reader_window_prefix_fingerprint_only" for row in prefix_candidates))
        self.assertTrue(all(not row["complete_object_extent_proven"] for row in prefix_candidates))
        prefix_pattern = next(row for row in result["patterns"] if row["sample_kind"].endswith("prefix_fingerprint"))
        self.assertEqual([row["start"] for row in prefix_pattern["clusters"]], ["0x000100", "0x000500", "0x000800", "0x000A00"])
        self.assertEqual(len(prefix_pattern["skipped_offsets"]), 2)

    def test_minimum_prefix_cluster_start_threshold_is_anchor_blind_and_audited(self):
        rom, report = self._fixture()
        result = discover_reader_index_window_occurrence_candidates(
            {"candidates": []}, rom, report,
            enabled=True, include_full_window=True,
            include_prefix_clusters=True,
            min_prefix_cluster_starts=3,
        )
        prefix = [
            row for row in result["candidates"]
            if row["candidate_kind"] == "reader_index_prefix_cluster_candidate"
        ]
        self.assertEqual([row["base"] for row in prefix], [0x800, 0xA00])
        pattern = next(
            row for row in result["patterns"]
            if row["sample_kind"].endswith("prefix_fingerprint")
        )
        self.assertEqual(pattern["minimum_match_start_count"], 3)
        self.assertEqual(pattern["all_cluster_count"], 4)
        self.assertEqual(pattern["eligible_cluster_count"], 2)
        self.assertEqual(pattern["filtered_below_minimum_count"], 2)
        self.assertEqual(
            {row["start"] for row in pattern["filtered_clusters_below_minimum"]},
            {"0x000100", "0x000500"},
        )
        self.assertEqual(result["summary"]["min_prefix_cluster_starts"], 3)
        self.assertEqual(result["summary"]["filtered_prefix_cluster_below_minimum_count"], 2)
        self.assertEqual(result["summary"]["eligible_prefix_cluster_count"], 2)
        self.assertFalse(result["configuration"]["known_good_anchor_input"])

        stricter = discover_reader_index_window_occurrence_candidates(
            {"candidates": []}, rom, report,
            enabled=True, include_full_window=True,
            include_prefix_clusters=True,
            min_prefix_cluster_starts=4,
        )
        stricter_prefix = [
            row for row in stricter["candidates"]
            if row["candidate_kind"] == "reader_index_prefix_cluster_candidate"
        ]
        self.assertEqual([row["base"] for row in stricter_prefix], [0x800])

    def test_contained_prefix_suppression_preserves_partial_overlaps_and_audits_source_span(self):
        rom, report = self._fixture()
        catalogue = {
            "candidates": [
                {
                    "candidate_id": "helper-span-test",
                    "base": 0x700,
                    "address_space": "file_offset",
                    "helper_kinds": ["2D_IMPL"],
                    "spans": [
                        {"start": 0x7F0, "byte_length": 0x20},
                        {"start": 0x9FE, "byte_length": 4},
                    ],
                },
                {
                    "candidate_id": "payload-duplicate-span-test",
                    "base": 0x900,
                    "address_space": "file_offset",
                    "helper_kinds": ["EXACT_PAYLOAD_DUPLICATE"],
                    "spans": [{"start": 0x9F0, "byte_length": 0x20}],
                }
            ]
        }
        result = discover_reader_index_window_occurrence_candidates(
            catalogue, rom, report,
            enabled=True, include_full_window=True,
            include_prefix_clusters=True,
            min_prefix_cluster_starts=3,
            suppress_prefix_clusters_fully_contained_by_helper_spans=True,
        )
        prefix = [
            row for row in result["candidates"]
            if row["candidate_kind"] == "reader_index_prefix_cluster_candidate"
        ]
        # 0x800 is fully contained by the helper span and is suppressed.
        # 0xA00 is fully contained by a payload-duplicate span but only
        # partially overlaps the helper span; this helper-only filter keeps it.
        self.assertEqual([row["base"] for row in prefix], [0xA00])
        self.assertEqual(result["summary"]["skipped_fully_contained_prefix_cluster_count"], 1)
        skipped = result["summary"]["skipped_fully_contained_prefix_clusters"]
        self.assertEqual(skipped[0]["candidate_offset"], "0x000800")
        self.assertEqual(
            skipped[0]["matched_existing_spans"][0]["candidate_id"],
            "helper-span-test",
        )
        self.assertEqual(
            skipped[0]["matched_existing_spans"][0]["start"],
            "0x0007F0",
        )
        pattern = next(
            row for row in result["patterns"]
            if row["sample_kind"].endswith("prefix_fingerprint")
        )
        self.assertEqual(len(pattern["skipped_fully_contained_clusters"]), 1)
        self.assertEqual(pattern["skipped_offsets"], ["0x000800"])


    def test_payload_duplicate_containment_is_independent_and_preserves_partial_overlaps(self):
        rom, report = self._fixture()
        rom2 = bytearray(rom)
        rom2[0xC00:0xC08] = b"\\x80" * 8
        rom2 = bytes(rom2)
        report = dict(report)
        report["target_rom_sha256"] = hashlib.sha256(rom2).hexdigest()
        catalogue = {
            "candidates": [
                {
                    "candidate_id": "helper-span-test",
                    "base": 0x700,
                    "address_space": "file_offset",
                    "helper_kinds": ["2D_IMPL"],
                    "spans": [{"start": 0x7F0, "byte_length": 0x20}],
                },
                {
                    "candidate_id": "payload-duplicate-span-test",
                    "base": 0x900,
                    "address_space": "file_offset",
                    "helper_kinds": ["EXACT_PAYLOAD_DUPLICATE"],
                    "spans": [
                        {"start": 0x9F0, "byte_length": 0x20},
                        {"start": 0xBFE, "byte_length": 4},
                    ],
                },
            ]
        }
        result = discover_reader_index_window_occurrence_candidates(
            catalogue, rom2, report,
            enabled=True, include_full_window=False,
            include_prefix_clusters=True,
            min_prefix_cluster_starts=3,
            suppress_prefix_clusters_fully_contained_by_payload_duplicate_spans=True,
        )
        prefix = [
            row for row in result["candidates"]
            if row["candidate_kind"] == "reader_index_prefix_cluster_candidate"
        ]
        # 0x800 is helper-contained but must survive the duplicate-only control.
        # 0xA00 is fully duplicate-contained and is suppressed.
        # 0xC00 only partially overlaps the duplicate span and must survive.
        self.assertEqual([row["base"] for row in prefix], [0x800, 0xC00])
        self.assertEqual(result["configuration"]["suppress_prefix_clusters_fully_contained_by_helper_spans"], False)
        self.assertTrue(result["configuration"]["suppress_prefix_clusters_fully_contained_by_payload_duplicate_spans"])
        self.assertEqual(result["summary"]["containment_filter"], "payload_duplicate_span")
        self.assertEqual(result["summary"]["skipped_fully_contained_by_helper_span_count"], 0)
        self.assertEqual(result["summary"]["skipped_fully_contained_by_payload_duplicate_span_count"], 1)
        skipped = result["summary"]["skipped_fully_contained_prefix_clusters"]
        self.assertEqual(skipped[0]["candidate_offset"], "0x000A00")
        self.assertEqual(skipped[0]["containment_filter"], "payload_duplicate_span")
        self.assertEqual(skipped[0]["matched_existing_spans"][0]["candidate_id"], "payload-duplicate-span-test")
        self.assertEqual(skipped[0]["matched_existing_spans"][0]["helper_kinds"], ["EXACT_PAYLOAD_DUPLICATE"])
        self.assertEqual(
            skipped[0]["rejection_reason"],
            "prefix_window_fully_contained_in_exact_payload_duplicate_file_offset_span",
        )

    def test_helper_and_payload_duplicate_containment_controls_cannot_be_combined(self):
        rom, report = self._fixture()
        with self.assertRaisesRegex(ValueError, "run independently"):
            discover_reader_index_window_occurrence_candidates(
                {"candidates": []}, rom, report,
                enabled=True, include_prefix_clusters=True,
                suppress_prefix_clusters_fully_contained_by_helper_spans=True,
                suppress_prefix_clusters_fully_contained_by_payload_duplicate_spans=True,
            )

    def test_rom_ea_numeric_collision_does_not_suppress_file_offset_match(self):
        rom, report = self._fixture()
        catalogue = {
            "candidates": [{
                "base": 0x500,
                "address_space": "rom_ea_candidate",
                "spans": [{"start": 0x500, "byte_length": 8}],
            }]
        }
        result = discover_reader_index_window_occurrence_candidates(
            catalogue, rom, report,
            enabled=True, include_full_window=True,
            include_prefix_clusters=False,
        )
        self.assertEqual([row["base"] for row in result["candidates"]], [0x100, 0x500])

    def test_explicit_file_offset_overlap_is_suppressed(self):
        rom, report = self._fixture()
        catalogue = {
            "candidates": [{
                "base": 0x500,
                "file_offset": 0x500,
                "address_space": "file_offset",
                "spans": [{"start": 0x500, "byte_length": 8}],
            }]
        }
        result = discover_reader_index_window_occurrence_candidates(
            catalogue, rom, report,
            enabled=True, include_full_window=True,
            include_prefix_clusters=False,
        )
        self.assertEqual([row["base"] for row in result["candidates"]], [0x100])
        self.assertEqual(result["summary"]["skipped_existing_candidate_or_overlap_count"], 1)

    def test_partial_file_offset_overlap_does_not_suppress_independent_window(self):
        rom, report = self._fixture()
        catalogue = {
            "candidates": [{
                "base": 0xF8,
                "file_offset": 0xF8,
                "address_space": "file_offset",
                "spans": [{"start": 0xF8, "byte_length": 16}],
            }]
        }
        result = discover_reader_index_window_occurrence_candidates(
            catalogue, rom, report,
            enabled=True, include_full_window=True,
            include_prefix_clusters=False,
        )
        self.assertEqual([row["base"] for row in result["candidates"]], [0x100, 0x500])
        self.assertEqual(result["summary"]["skipped_existing_candidate_or_overlap_count"], 0)

    def test_prefix_cluster_cap_is_reported(self):
        rom, report = self._fixture()
        rom2 = bytearray(rom)
        for address in (0xC00, 0xE00, 0x1000):
            rom2[address:address + 4] = b"\x80" * 4
        report["target_rom_sha256"] = hashlib.sha256(rom2).hexdigest()
        result = discover_reader_index_window_occurrence_candidates(
            {"candidates": []}, bytes(rom2), report,
            enabled=True, include_full_window=False,
            include_prefix_clusters=True, max_prefix_clusters=2,
        )
        self.assertEqual(result["summary"]["prefix_overlap_cluster_count"], 7)
        self.assertEqual(result["summary"]["formed_prefix_cluster_candidate_count"], 2)
        self.assertEqual(result["summary"]["truncated_prefix_cluster_count"], 1)

    def test_anchor_labeled_or_wrong_target_input_is_rejected(self):
        rom, report = self._fixture()
        bad = dict(report)
        bad["evaluation_after_extraction"] = {"labels_attached_after_window_extraction": True}
        with self.assertRaisesRegex(ValueError, "anchor-free"):
            discover_reader_index_window_occurrence_candidates(
                {"candidates": []}, rom, bad, enabled=True,
            )
        bad = dict(report)
        bad["target_rom_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "target SHA"):
            discover_reader_index_window_occurrence_candidates(
                {"candidates": []}, rom, bad, enabled=True,
            )

    def test_disabled_provider_does_not_require_report(self):
        rom, _ = self._fixture()
        result = discover_reader_index_window_occurrence_candidates(
            {"candidates": []}, rom, None, enabled=False,
        )
        self.assertEqual(result["summary"]["formed_candidate_count"], 0)
        self.assertFalse(result["configuration"]["enabled"])


if __name__ == "__main__":
    unittest.main()
