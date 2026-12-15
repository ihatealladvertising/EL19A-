import hashlib
import unittest

from lib.romtool.profiles.sh705x_layout import detect_sh705x_layout_evidence


class SH705xLayoutEvidenceTests(unittest.TestCase):
    def test_multiple_active_regions_and_erased_gaps_are_preserved(self):
        rom = (
            b"\xFF" * 0x100
            + bytes(range(256)) * 2
            + b"\xFF" * 0x200
            + b"\xA5" * 0x180
            + b"\xFF" * 0x100
        )
        result = detect_sh705x_layout_evidence(
            rom, min_fill_run_bytes=0x100, occupancy_block_bytes=0x100
        )
        self.assertEqual(len(result["byte_regions"]["erased_fill_runs"]), 3)
        self.assertEqual(len(result["byte_regions"]["active_regions_complement_of_reported_fill"]), 2)
        self.assertFalse(result["boundary_resolution"]["single_calibration_boundary_selected"])

    def test_checksum_coverage_is_not_promoted_to_calibration_object_boundary(self):
        rom = b"\x00" * 0x40000
        result = detect_sh705x_layout_evidence(
            rom,
            fingerprint={
                "active_end": 0x30000,
                "checksums": {
                    "cal16": {"addr": 0x8200, "end": 0x20000, "status": "OK"},
                    "main16": {"addr": 0x20000, "status": "OK"},
                },
            },
            user_supplied_boundaries=[{
                "start": 0x8200,
                "end_exclusive": 0x19260,
                "name": "user_inspected_reference_envelope",
                "basis": "prior manual binary inspection",
            }],
        )
        spans = {
            row["checksum_kind"]: (row["coverage_start"], row["coverage_end_exclusive"])
            for row in result["checksum_coverage"]
        }
        self.assertEqual(spans["cal16"], (0x8202, 0x20000))
        self.assertEqual(spans["main16"], (0x20002, 0x40000))
        self.assertEqual(
            result["user_supplied_boundaries"][0]["end_exclusive"], 0x19260
        )
        self.assertFalse(result["checksum_coverage"][0]["is_calibration_object_boundary"])
        self.assertFalse(result["boundary_resolution"]["checksum_end_is_calibration_end"])

    def test_member_offset_mapping_requires_exact_hash_and_size(self):
        rom = b"\xFF" * 0x100 + b"\x00" * 0x200
        digest = hashlib.sha256(rom).hexdigest()
        matched = detect_sh705x_layout_evidence(
            rom,
            source_identity={
                "selected_member_sha256": digest,
                "selected_member_size_bytes": len(rom),
            },
        )
        self.assertEqual(
            matched["address_maps"][0]["status"],
            "IDENTITY_PROVEN_MEMBER_BYTES_EQUAL_DECODED_IMAGE",
        )
        mismatched = detect_sh705x_layout_evidence(
            rom,
            source_identity={
                "selected_member_sha256": "0" * 64,
                "selected_member_size_bytes": len(rom),
            },
        )
        self.assertEqual(mismatched["address_maps"][0]["status"], "UNRESOLVED")

    def test_reader_references_create_local_points_not_global_map(self):
        rom = b"\x00" * 0x400
        result = detect_sh705x_layout_evidence(
            rom,
            helper_scan={
                "helpers": [{"address": 0x280}],
                "calls": [{"call_pc": 0x300}],
                "tables": [{
                    "table": 0x100,
                    "call_pcs": [0x300],
                    "geometry_variants": [{
                        "end_exclusive": 0x120,
                        "byte_length": 0x20,
                        "in_bounds": True,
                    }],
                    "axis1_variants": [{"address": 0x180, "count": 8, "type": "uint8"}],
                }],
            },
            direct_reader={
                "candidate_data_window": {"start": 0x80, "end_exclusive": 0x200},
                "candidates": [{
                    "object_base": 0x1A0,
                    "extent_bytes": None,
                    "element_width_bytes": 2,
                    "discovery_class": "DIRECT_INDEXED_READ",
                    "reader_sites": [0x310],
                }],
                "observations": [{"discovery_class": "DIRECT_INDEXED_READ"}],
                "coverage": {"routine_omitted_by_budget": 0},
            },
        )
        mapping = next(
            row for row in result["address_maps"]
            if row["from_space"] == "rom_ea_candidate"
        )
        self.assertEqual(mapping["status"], "OBSERVED_REFERENCE_POINTS_ONLY")
        self.assertFalse(mapping["global_mapping"])
        self.assertIn(0x100, {row["rom_ea_candidate"] for row in mapping["points"]})
        self.assertIn(0x1A0, {row["rom_ea_candidate"] for row in mapping["points"]})
        direct = result["direct_reader_reference_evidence"]["candidate_references"][0]
        self.assertIsNone(direct["end_exclusive"])
        self.assertEqual(direct["extent_status"], "NOT_PROVEN")

    def test_metadata_anchors_remain_separate_from_ascii_candidates(self):
        rom = bytearray(b"\xFF" * 0x40000)
        rom[0x1000:0x1009] = b"LOADER80X"
        rom[0x2000:0x2008] = b"8CMCKRN5"
        rom[0x8204:0x821A] = b"1BB23C000001BB23C00000"
        result = detect_sh705x_layout_evidence(
            bytes(rom),
            metadata={
                "loader": "LOADER80",
                "loader_addr": 0x1000,
                "fid": "8CMCKRN5",
                "fid_addr": 0x2000,
                "fid_cpu": "SH705822N",
                "bootblock_ff": False,
                "ramf_ptrs": 16,
                "ivt_unique": 4,
            },
        )
        kinds = {row["kind"] for row in result["identifier_anchors"]}
        self.assertEqual(kinds, {"LOADER_ID", "APPLICATION_FID"})
        self.assertIn("1BB23C000001BB23C00000", {
            row["value"] for row in result["ascii_identifier_candidates"]
        })
        self.assertEqual(
            result["processor_and_metadata"]["processor"], "SH705822N"
        )

    def test_zip_container_and_member_spaces_are_not_conflated(self):
        rom = b"\\x00" * 0x200
        digest = hashlib.sha256(rom).hexdigest()
        result = detect_sh705x_layout_evidence(
            rom,
            source_identity={
                "container_format": "ZIP",
                "selected_member_sha256": digest,
                "selected_member_size_bytes": len(rom),
            },
        )
        self.assertEqual(result["address_maps"][0]["from_space"], "archive_container_offset")
        self.assertEqual(result["address_maps"][0]["status"], "UNRESOLVED_CONTAINER_TO_MEMBER_MAPPING")
        self.assertEqual(result["address_maps"][1]["from_space"], "archive_member_offset")
        self.assertEqual(
            result["address_maps"][1]["status"],
            "IDENTITY_PROVEN_MEMBER_BYTES_EQUAL_DECODED_IMAGE",
        )
        self.assertFalse(result["address_maps"][0]["global_mapping"])
        self.assertTrue(result["address_maps"][1]["global_mapping"])


if __name__ == "__main__":
    unittest.main()
