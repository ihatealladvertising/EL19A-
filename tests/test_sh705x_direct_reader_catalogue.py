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


if __name__ == "__main__":
    unittest.main()
