from __future__ import annotations

import hashlib
import unittest

from tools.el19a_context_reconciliation import (
    _compact_map_query,
    _compact_m4r_axis_context,
    _compact_scan_candidate,
    _external_reader_candidate,
    _normal_address,
    direct_reader_join_label,
    geometry_alignment,
)


class ContextReconciliationTests(unittest.TestCase):
    def test_geometry_accepts_explicit_xy_swap(self) -> None:
        root = {"sizex": "1", "sizey": "16"}
        self.assertEqual(geometry_alignment({"dim1": 16, "dim2": 1}, root), "XY_SWAPPED")
        self.assertEqual(geometry_alignment({"dim1": 1, "dim2": 16}, root), "EXACT")
        self.assertEqual(geometry_alignment({"dim1": 4, "dim2": 4}, root), "DIMENSION_DIFFERENT")

    def test_numeric_only_direct_reader_join_never_becomes_mapped(self) -> None:
        row = {
            "classification": "ROOT_NUMERIC_MATCH",
            "coordinate_mapping_verified": "False",
        }
        self.assertEqual(
            direct_reader_join_label(row),
            "NUMERIC_ONLY_UNVERIFIED:ROOT_NUMERIC_MATCH",
        )

    def test_same_call_pc_with_different_cfg_address_is_conflict(self) -> None:
        candidate = {
            "base": 0xE6F6,
            "candidate_id": "scan:e6f6",
            "call_pcs": [0x434FE],
            "geometry_variants": [{
                "byte_length": 32,
                "dim1": 16,
                "dim2": 1,
                "element_type": "uint16",
                "element_width_bytes": 2,
                "helper_kind": "2D_IMPL",
                "in_bounds": True,
            }],
        }
        cfg = {0x434FE: [{"address": str(0xDAB6)}]}
        result = _compact_scan_candidate(candidate, {}, {}, cfg, bytes(0x10000))
        self.assertEqual(result["status"], "CALLSITE_ADDRESS_CONFLICT")
        self.assertEqual(result["cfg_call_bases"], [0xDAB6])
        self.assertFalse(result["target_proof"])

    def test_axis_address_is_not_mislabeled_as_new_root(self) -> None:
        candidate = {
            "base": 0xFCBC,
            "candidate_id": "scan:fcbc",
            "call_pcs": [],
            "geometry_variants": [{"byte_length": 16, "dim1": 16, "dim2": 1}],
        }
        result = _compact_scan_candidate(candidate, {}, {0xFCBC: [{}]}, {}, bytes(0x10000))
        self.assertEqual(result["status"], "V22_AXIS_ADDRESS_MATCH")
        self.assertEqual(result["v22_root_match_count"], 0)
        self.assertEqual(result["v22_axis_match_count"], 1)

    def test_target_helper_extent_is_review_not_semantic_promotion(self) -> None:
        payload = bytes(range(32))
        candidate = {
            "base": 0x100,
            "candidate_id": "scan:100",
            "call_pcs": [0x200],
            "geometry_variants": [{
                "byte_length": len(payload),
                "dim1": 16,
                "dim2": 1,
                "element_type": "uint16",
                "element_width_bytes": 2,
                "helper_kind": "2D_IMPL",
                "in_bounds": True,
                "payload_sha256": hashlib.sha256(payload).hexdigest(),
            }],
        }
        result = _compact_scan_candidate(candidate, {}, {}, {0x200: [{"address": "256"}]}, bytes(0x100) + payload)
        self.assertEqual(result["status"], "TARGET_HELPER_EXTENT_REVIEW")
        self.assertTrue(result["rom_in_bounds"])
        self.assertTrue(result["payload_hash_matches_target"])
        self.assertFalse(result["semantic_equivalence_asserted"])

    def test_m4r_axis_similarity_stays_donor_only(self) -> None:
        context = _compact_m4r_axis_context([{
            "donor_source": "M4R-712",
            "donor_axis_name": "Ctb_is_n_d_dif",
            "comparison_class": "AFFINE_NORMALIZED_SHAPE_EXACT_NONLINEAR",
            "evidence_strength": "HIGH_SHAPE_ONLY",
            "evidence_rank_score": "74",
            "semantic_transfer": "False",
            "is_target_proof": "False",
        }])
        self.assertEqual(
            context["comparison_classes"],
            {"AFFINE_NORMALIZED_SHAPE_EXACT_NONLINEAR": 1},
        )
        self.assertFalse(context["donor_variants_are_independent_votes"])
        self.assertFalse(context["semantic_transfer_applied"])
        self.assertFalse(context["top_structural_leads"][0]["target_proof"])

    def test_legacy_query_context_preserves_source_only_boundary(self) -> None:
        context = _compact_map_query({
            "map_source_class": "DEFINITION_XML_ONLY_NOT_IN_TARGET_EXPORT",
            "dimension": "Y",
            "call_pc_or_range": "REUSED_NO_INDEPENDENT_CALLSITE",
            "axis_address_or_grid": "0x0F50A",
            "query_operand": "U16[FFFF8494] >> 8 or 0xFF",
            "physical_domain_status": "PHYSICAL_UNIT_UNRESOLVED",
        })
        self.assertEqual(context["map_source_class"], "DEFINITION_XML_ONLY_NOT_IN_TARGET_EXPORT")
        self.assertEqual(context["axis_address_or_grid"], "0x0F50A")
        self.assertEqual(context["physical_domain_status"], "PHYSICAL_UNIT_UNRESOLVED")

    def test_fixed_grid_is_not_parsed_as_a_rom_address(self) -> None:
        self.assertIsNone(_normal_address("0,1,2,3"))
        self.assertEqual(_normal_address("0x0F50A"), 0x0F50A)

    def test_source_only_reader_candidate_verifies_target_payload_without_donor_promotion(self) -> None:
        payload = bytes([4, 9, 15, 20])
        rom = bytearray(0x40)
        rom[0x10:0x14] = payload
        donor_axis = {
            "target_axis_address": "0x00030",
            "donor_source": "M4R-712",
            "donor_axis_name": "Ctb_is_n_d_dif",
            "comparison_class": "EXACT_RAW_VECTOR_COMPATIBLE_REPRESENTATION",
            "evidence_strength": "HIGH_STRUCTURAL",
            "evidence_rank_score": "90",
            "semantic_transfer": "False",
            "is_target_proof": "False",
        }
        row = {
            "cohort_id": "C001",
            "cohort_class": "DEFERRED_SOURCE_ONLY_NOT_TARGET_EXPORT",
            "curve_address": "0x00010",
            "curve_storage": "uint8",
            "curve_width": "1",
            "point_count": "4",
            "target_payload_sha256": hashlib.sha256(payload).hexdigest(),
            "reader_call_pc": "0x00100",
            "axis_kind": "Y Axis",
            "axis_rom_address": "0x00030",
        }

        result = _external_reader_candidate(row, set(), bytes(rom), {0x30: [donor_axis]})

        self.assertFalse(result["v22_member"])
        self.assertTrue(result["target_reader_observed"])
        self.assertTrue(result["payload_hash_matches_target"])
        self.assertEqual(result["distinct_element_count"], 4)
        self.assertFalse(result["semantic_transfer_applied"])
        self.assertFalse(result["m4r_axis_context"]["semantic_transfer_applied"])

        row["target_payload_sha256"] = "0" * 64
        mismatch = _external_reader_candidate(row, set(), bytes(rom), {})
        self.assertFalse(mismatch["payload_hash_matches_target"])


if __name__ == "__main__":
    unittest.main()
