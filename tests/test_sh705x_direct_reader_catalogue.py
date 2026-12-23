import unittest

from tools.sh705x_discovery_v2 import to_per_address_catalogue


ROM_SHA = "a" * 64


def helper_scan_document():
    return {
        "schema": "sh7058-cross-rom-scan-v1",
        "input": {
            "path": "synthetic-qashqai.bin",
            "decoded_rom_sha256": ROM_SHA,
            "decoded_rom_size_bytes": 0x40000,
        },
        "tool": {},
        "layout": {"code_start": 0x20000, "calibration_start": 0x8200, "calibration_end_exclusive": 0x20000},
        "summary": {"helper_count": 1, "call_count": 1},
        "helpers": [{"address": 0x18000, "kind": "2D_AXIS"}],
        "calls": [],
        "tables": [{
            "table": 0x100,
            "call_pcs": [0x2200],
            "helper_addresses": [0x18000],
            "helper_kinds": ["2D_AXIS"],
            "geometry_variants": [{
                "helper_kind": "2D_AXIS",
                "element_type": "uint8",
                "dim1": 4,
                "dim2": 1,
                "byte_length": 4,
                "end_exclusive": 0x104,
                "in_bounds": True,
                "payload_sha256": "b" * 64,
            }],
            "axis1_variants": [],
            "axis2_variants": [],
            "geometry_conflict": False,
        }],
    }


class DirectReaderCatalogueTests(unittest.TestCase):
    def test_helper_and_direct_candidates_share_start_without_being_merged(self):
        scan = helper_scan_document()
        direct = {
            "schema": "sh705x-direct-rom-read-discovery-v1",
            "decoded_rom_sha256": ROM_SHA,
            "coverage": {"direct_rom_read_candidate_count": 1},
            "candidates": [{
                "candidate_id": "direct:synthetic:00100:1",
                "discovery_class": "DIRECT_INDEXED_READ",
                "object_base": 0x100,
                "element_width_bytes": 1,
                "extent_bytes": None,
                "extent_status": "NOT_PROVEN",
                "reader_sites": [0x2400],
                "is_target_proof": False,
            }],
            "observations": [{
                "observation_id": "direct-read:event-1",
                "discovery_class": "DIRECT_INDEXED_READ",
                "reader_pc": 0x2400,
                "object_base": 0x100,
                "effective_ea": 0x103,
                "element_width_bytes": 1,
                "index_value": 3,
                "is_target_proof": False,
            }],
        }
        audit = {
            "schema": "sh705x-audited-direct-reader-evidence-v1",
            "status": "available",
            "target_identity": {"decoded_rom_sha256": ROM_SHA, "stage16_lst_sha256": "c" * 64},
            "sources": {"object_register": {"git_blob_sha1": "d" * 40}},
            "objects": [
                {"object_id": "DI-001", "address_value": 0x100, "end_exclusive_value": 0x120, "byte_extent": 0x20},
                {"object_id": "DI-002", "address_value": 0x110, "end_exclusive_value": 0x118, "byte_extent": 0x08},
            ],
            "reader_paths": [{"path_id": "AP-001", "object_ids": ["DI-001"]}],
            "regression_examples": [],
            "promotion_performed": False,
        }

        baseline = to_per_address_catalogue(scan)
        catalogue = to_per_address_catalogue(
            scan,
            direct_reader_discovery=direct,
            audited_direct_reader_evidence=audit,
        )

        self.assertEqual(catalogue["candidates"], baseline["candidates"])
        self.assertEqual(len(catalogue["direct_reader_candidates"]), 1)
        self.assertEqual(len(catalogue["direct_reader_observations"]), 1)
        self.assertEqual(len(catalogue["audited_direct_reader_objects"]), 2)
        self.assertEqual(catalogue["audited_direct_reader_paths"][0]["path_id"], "AP-001")

        start_row = next(row for row in catalogue["unified_address_index"] if row["address"] == 0x100)
        self.assertEqual(len(start_row["helper_candidate_ids"]), 1)
        self.assertEqual(start_row["direct_reader_candidate_ids"], ["direct:synthetic:00100:1"])
        self.assertEqual(start_row["audited_direct_reader_object_ids"], ["DI-001"])
        self.assertEqual(start_row["same_start_relation"], "SAME_DECODED_IMAGE_START_DISTINCT_OBJECTS")
        self.assertFalse(start_row["identity_asserted"])

        overlap = catalogue["overlap_relations"]
        self.assertEqual(len(overlap), 1)
        self.assertEqual(overlap[0]["overlap_start"], 0x110)
        self.assertEqual(overlap[0]["overlap_end_exclusive"], 0x118)
        self.assertEqual(overlap[0]["overlap_bytes"], 8)
        self.assertFalse(overlap[0]["merge_performed"])
        self.assertIsNone(catalogue["direct_reader_candidates"][0]["extent_bytes"])

    def test_audited_direct_reader_evidence_cannot_cross_rom_identity(self):
        audit = {
            "target_identity": {"decoded_rom_sha256": "different"},
            "objects": [],
            "reader_paths": [],
        }
        with self.assertRaisesRegex(ValueError, "target SHA-256"):
            to_per_address_catalogue(
                helper_scan_document(),
                audited_direct_reader_evidence=audit,
            )



import gzip
import json
from pathlib import Path


class XDFDirectReaderCatalogueRegressionTests(unittest.TestCase):
    """Regression coverage for target direct-read evidence missing from helper scans."""

    FIXTURE = (
        Path(__file__).resolve().parent
        / "fixtures"
        / "romtool"
        / "237109BE2C_direct_reader_catalogue_regression.json.gz"
    )

    @classmethod
    def _load_fixture(cls):
        with gzip.open(cls.FIXTURE, "rt", encoding="utf-8") as handle:
            return json.load(handle)

    @classmethod
    def _catalogue(cls):
        fixture = cls._load_fixture()
        target = fixture["target"]
        scan_document = {
            "schema": "sh7058-cross-rom-scan-v1",
            "input": {
                "path": target["name"],
                "decoded_rom_sha256": target["decoded_rom_sha256"],
                "decoded_rom_size_bytes": target["decoded_rom_size_bytes"],
            },
            "tool": {},
            "layout": {
                "code_start": 0x20000,
                "calibration_start": target["data_window"]["start"],
                "calibration_end_exclusive": target["data_window"]["end_exclusive"],
            },
            "summary": {"helper_count": 0, "call_count": 0},
            "helpers": [],
            "calls": [],
            "tables": [],
        }
        direct_discovery = {
            "schema": fixture["discovery_schema"],
            "decoded_rom_sha256": target["decoded_rom_sha256"],
            "coverage": dict(fixture["coverage"]),
            "candidates": fixture["candidates"],
            "observations": fixture["observations"],
        }
        catalogue = to_per_address_catalogue(
            scan_document,
            address_space="file_offset",
            processor_profile="SH7058",
            direct_reader_discovery=direct_discovery,
        )
        return fixture, catalogue

    def test_xdf_misses_remain_separate_direct_reads_without_extent_promotion(self):
        fixture, catalogue = self._catalogue()
        review = fixture["post_scan_review"]
        direct_candidates = catalogue["direct_reader_candidates"]
        direct_observations = catalogue["direct_reader_observations"]

        self.assertEqual(len(direct_candidates), 47)
        self.assertEqual(len(direct_observations), 48)
        self.assertEqual(catalogue["candidates"], [])
        self.assertEqual(catalogue["observations"], [])
        self.assertEqual(catalogue["axes"], [])
        self.assertEqual(catalogue["direct_reader_coverage"]["direct_rom_read_candidate_count"], 47)
        self.assertEqual(catalogue["direct_reader_coverage"]["direct_rom_read_observation_count"], 48)
        self.assertTrue(catalogue["direct_reader_coverage"]["helper_candidates_are_separate"])

        by_pair = {
            (row["object_base"], row["element_width_bytes"]): row
            for row in direct_candidates
        }
        self.assertEqual(len(by_pair), 47)
        xdf_pairs = review["xdf_miss_candidate_pairs"]
        self.assertEqual(len(xdf_pairs), 46)
        self.assertEqual(
            {(row["object_base"], row["element_width_bytes"]) for row in xdf_pairs},
            {
                (row["object_base"], row["element_width_bytes"])
                for row in direct_candidates
                if row["object_base"] != fixture["interior_reference"]["direct_reader_object_base"]
            },
        )

        for base_width, row in by_pair.items():
            self.assertEqual(row["candidate_kind"], "DIRECT_ROM_READ")
            self.assertEqual(row["address_space"], "rom_ea_candidate")
            self.assertEqual(row["catalogue_address_space"], "file_offset")
            self.assertIn("decoded image coordinate only", row["address_space_basis"])
            self.assertEqual(row["extent_bytes"], None)
            self.assertEqual(row["dimensions"], None)
            self.assertEqual(row["extent_status"], "NOT_PROVEN")
            self.assertEqual(row["physical_semantics"], "UNRESOLVED")
            self.assertFalse(row["is_target_proof"])

        group_counts = {
            name: row["count"]
            for name, row in review["same_base_width_groups"].items()
        }
        self.assertEqual(group_counts["all_donor_cell_offsets_observed"], 5)
        self.assertEqual(group_counts["donor_extent_end_reached_but_incomplete"], 14)
        self.assertEqual(group_counts["base_width_only"], 27)
        self.assertEqual(
            sum(group_counts.values()),
            46,
        )
        for row in xdf_pairs:
            target_candidate = by_pair[(row["object_base"], row["element_width_bytes"])]
            self.assertIsNone(target_candidate["extent_bytes"])
            self.assertIsNone(target_candidate["dimensions"])
            self.assertEqual(target_candidate["extent_status"], "NOT_PROVEN")

        no_direct_pairs = review["no_direct_read_pairs"]
        self.assertEqual(len(no_direct_pairs), 15)
        for row in no_direct_pairs:
            self.assertNotIn(
                (row["object_base"], row["element_width_bytes"]),
                by_pair,
            )

        # The donor address 0x0DC97 is an interior read at +5 from 0x0DC92,
        # not a separate candidate root. The target reader events remain distinct.
        interior = fixture["interior_reference"]
        parent_base = interior["direct_reader_object_base"]
        interior_address = interior["donor_item_address"]
        self.assertEqual(parent_base, 0x0DC92)
        self.assertEqual(interior_address, 0x0DC97)
        self.assertFalse(interior["standalone_candidate_at_donor_item_address"])
        self.assertIn((parent_base, 1), by_pair)
        self.assertFalse(any(row["object_base"] == interior_address for row in direct_candidates))
        interior_reads = [
            row for row in direct_observations
            if row.get("object_base") == parent_base
            and row.get("effective_ea") == interior_address
            and row.get("byte_offset_from_base") == 5
        ]
        self.assertEqual(len(interior_reads), 2)
        address_index = {row["address"]: row for row in catalogue["unified_address_index"]}
        self.assertIn(parent_base, address_index)
        self.assertNotIn(interior_address, address_index)
        self.assertEqual(catalogue["extent_records"], [])
        self.assertEqual(catalogue["overlap_relations"], [])

        observation_ids = {row["observation_id"] for row in direct_observations}
        linked_observation_ids = {
            observation_id
            for row in direct_candidates
            for observation_id in row["observations"]
        }
        self.assertEqual(observation_ids, linked_observation_ids)

    def test_xdf_offset_coverage_is_review_metadata_not_target_extent_proof(self):
        fixture, catalogue = self._catalogue()
        groups = fixture["post_scan_review"]["same_base_width_groups"]
        complete_comparison_bases = set(groups["all_donor_cell_offsets_observed"]["addresses"])
        candidate_by_base = {
            row["object_base"]: row
            for row in catalogue["direct_reader_candidates"]
        }
        self.assertEqual(len(complete_comparison_bases), 5)
        for base in complete_comparison_bases:
            self.assertIn(base, candidate_by_base)
            self.assertIsNone(candidate_by_base[base]["extent_bytes"])
            self.assertIsNone(candidate_by_base[base]["dimensions"])
            self.assertEqual(candidate_by_base[base]["extent_status"], "NOT_PROVEN")

        # Repeated adaptation of the same frozen fixture must remain deterministic.
        _, repeated = self._catalogue()
        self.assertEqual(catalogue["deterministic_id"], repeated["deterministic_id"])


if __name__ == "__main__":
    unittest.main()
