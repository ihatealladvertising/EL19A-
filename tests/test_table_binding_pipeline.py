import json
import struct
import tempfile
import unittest
from pathlib import Path

from lib.romtool.axis_isolation import (
    _score_binding_edge,
    adjudicate_table_dimensions,
    build_axis_isolation_records,
    load_table_binding_decisions,
    selected_table_bindings_by_vector,
)
from lib.romtool.pattern_axis_discovery import (
    associate_vectors_to_tables,
    discover_pattern_vectors,
    discover_target_local_table_candidates,
    extract_table_descriptors_with_diagnostics,
)


def _pack_u16(vals):
    return b"".join(struct.pack(">H", v) for v in vals)


def _vector(
    vector_id="patvec:t:0x01000:16:uint16:aaaa",
    address=0x1000,
    count=8,
    element_type="uint16",
    payload_sha256="aaaa",
    pattern_class="strictly_increasing",
    plausibility_tier="high",
):
    width = 2 if element_type in ("uint16", "int16") else 1
    return {
        "vector_id": vector_id,
        "target_rom_sha256": "t" * 64,
        "address_space": "file_offset",
        "address": address,
        "address_hex": f"0x{address:05X}",
        "end_exclusive": address + count * width,
        "byte_length": count * width,
        "element_type": element_type,
        "element_width_bytes": width,
        "count": count,
        "payload_sha256": payload_sha256,
        "raw_bytes_hex": "00" * count * width,
        "raw_values": list(range(count)),
        "monotonicity": "strictly_increasing",
        "pattern_class": pattern_class,
        "plausibility_tier": plausibility_tier,
        "is_standard_length": count in (8, 16, 32),
    }


class BindingEdgeScoringRegressionTests(unittest.TestCase):
    def test_exact_address_extent_only_gets_no_reader_bonus(self):
        edge = {
            "table_candidate_id": "tbl1",
            "dimension_role": "axis1",
            "address_or_extent_link": "exact_linked_axis_address_and_extent",
            "type_compatibility": "exact_storage_type_match",
            "count_dimension_compatibility": "exact_axis_count_match",
            "reader_or_consumer_context_linked": True,
            "shared_call_pcs": [],
            "contradictions": [],
        }
        score, reasons = _score_binding_edge(edge)
        self.assertAlmostEqual(score, 0.75, places=4)
        self.assertNotIn("reader_confirmed", reasons)
        self.assertIn("context_linked_without_independent_callsite", reasons)

    def test_same_declaration_shared_pcs_are_not_independent(self):
        edge = {
            "address_or_extent_link": "exact_linked_axis_address_and_extent",
            "type_compatibility": "exact_storage_type_match",
            "count_dimension_compatibility": "exact_axis_count_match",
            "reader_or_consumer_context_linked": True,
            "shared_call_pcs": ["0x22000"],
            "shared_call_pcs_evidence_class": "same_declaration_callsite_only",
            "reader_consumer_evidence_independent": False,
        }
        score, reasons = _score_binding_edge(edge)
        self.assertAlmostEqual(score, 0.75, places=4)
        self.assertNotIn("independent_shared_callsite", reasons)
        self.assertNotIn("reader_confirmed", reasons)

    def test_independent_shared_callsite_scores_only_without_address_double_count(self):
        base_edge = {
            "address_or_extent_link": "none",
            "type_compatibility": "compatible_with_table_payload_width",
            "count_dimension_compatibility": "matches_table_dim1",
            "reader_or_consumer_context_linked": True,
            "shared_call_pcs": ["0x23100"],
            "shared_call_pcs_evidence_class": "independent_shared_callsite",
            "reader_consumer_evidence_independent": True,
        }
        score, reasons = _score_binding_edge(base_edge)
        self.assertAlmostEqual(score, 0.60, places=4)
        self.assertIn("independent_shared_callsite", reasons)

        exact_edge = dict(base_edge)
        exact_edge["address_or_extent_link"] = "exact_linked_axis_address_and_extent"
        exact_score, exact_reasons = _score_binding_edge(exact_edge)
        self.assertAlmostEqual(exact_score, 0.75, places=4)
        self.assertIn("independent_shared_callsite_not_added_address_already_counted", exact_reasons)

    def test_duplicate_provider_evidence_is_collapsed_and_not_double_counted(self):
        vectors = [_vector()]
        shared_row = {
            "address_space": "file_offset",
            "base": 0x2000,
            "file_offset": 0x2000,
            "geometry_variants": [{"dim1": 8, "byte_length": 16, "element_width_bytes": 2}],
            "axis1_variants": [{"address": 0x1000, "count": 8, "type": "uint16"}],
            "spans": [{"start": 0x2000, "end_exclusive": 0x2010}],
        }
        helper_row = dict(shared_row, candidate_id="helper:0x2000", provider="helper_candidate")
        direct_row = dict(shared_row, candidate_id="direct:0x2000", provider="direct_reader_candidate")
        extraction = extract_table_descriptors_with_diagnostics(
            [helper_row],
            [direct_row],
            [],
            [],
        )
        self.assertEqual(len(extraction["descriptors"]), 1)
        self.assertEqual(set(extraction["descriptors"][0]["providers"]), {"helper_candidate", "direct_reader_candidate"})
        self.assertEqual(extraction["diagnostics"]["same_base_descriptors_merged"], 1)

        assoc = associate_vectors_to_tables(
            vectors,
            candidates=[helper_row],
            direct_reader_candidates=[direct_row],
        )
        self.assertEqual(assoc["summary"]["table_candidate_count"], 1)
        self.assertEqual(len(assoc["edges"]), 1)
        self.assertEqual(set(assoc["edges"][0]["table_providers"]), {"helper_candidate", "direct_reader_candidate"})

        single = associate_vectors_to_tables(vectors, candidates=[helper_row])
        self.assertEqual(single["edges"][0]["address_or_extent_link"], assoc["edges"][0]["address_or_extent_link"])
        records_dup = build_axis_isolation_records(vectors, associations=assoc)
        records_single = build_axis_isolation_records(vectors, associations=single)
        self.assertAlmostEqual(
            records_dup[0]["confidence"]["table_binding"],
            records_single[0]["confidence"]["table_binding"],
            places=4,
        )

    def test_competing_vectors_make_table_dimension_ambiguous(self):
        vectors = [
            _vector(vector_id="patvec:a", address=0x1000, payload_sha256="aaaa"),
            _vector(vector_id="patvec:b", address=0x1200, payload_sha256="bbbb"),
        ]
        rows = [
            {
                "candidate_id": "tblA",
                "address_space": "file_offset",
                "base": 0x2000,
                "geometry_variants": [{"dim1": 8, "dim2": 8}],
                "axes": [
                    {"role": "x", "address": 0x1000, "count": 8, "type": "uint16"},
                    {"role": "x", "address": 0x1200, "count": 8, "type": "uint16"},
                ],
            }
        ]
        assoc = associate_vectors_to_tables(vectors, candidates=rows)
        records = build_axis_isolation_records(vectors, associations=assoc)
        dec = adjudicate_table_dimensions(records)
        axis1 = [d for d in dec["decisions"] if d["proposed_dimension_role"] == "axis1"]
        self.assertEqual(len(axis1), 2)
        self.assertTrue(all(d["disposition"] == "ambiguous" for d in axis1))
        self.assertTrue(all(d["competing_associations"] for d in axis1))
        self.assertTrue(all("competing_association_tied" in d["reason_codes"] for d in axis1))
        self.assertTrue(all(d["proposed_dimension_label"] == "X" for d in axis1))

    def test_multiple_candidate_tables_make_vector_binding_ambiguous(self):
        vectors = [_vector()]
        rows = [
            {
                "candidate_id": "tblA",
                "address_space": "file_offset",
                "base": 0x2000,
                "geometry_variants": [{"dim1": 8}],
                "axis1_variants": [{"address": 0x1000, "count": 8, "type": "uint16"}],
            },
            {
                "candidate_id": "tblB",
                "address_space": "file_offset",
                "base": 0x3000,
                "geometry_variants": [{"dim1": 8}],
                "axis1_variants": [{"address": 0x1000, "count": 8, "type": "uint16"}],
            },
        ]
        assoc = associate_vectors_to_tables(vectors, candidates=rows)
        records = build_axis_isolation_records(vectors, associations=assoc)
        self.assertEqual(records[0]["adjudication"]["status"], "ambiguous")
        dec = adjudicate_table_dimensions(records)
        self.assertEqual({d["table_candidate"]["candidate_id"] for d in dec["decisions"]}, {"tblA", "tblB"})
        for d in dec["decisions"]:
            self.assertEqual(d["disposition"], "ambiguous")
            self.assertTrue(any(c["kind"] == "competing_table_or_role_for_same_vector" for c in d["competing_associations"]))

    def test_missing_context_is_provisional_and_has_reason_code(self):
        vectors = [_vector()]
        rows = [
            {
                "candidate_id": "tblA",
                "address_space": "file_offset",
                "base": 0x2000,
                # No declared type; count is declared only.
                "axis1_variants": [{"address": 0x1000, "count": 8}],
            }
        ]
        assoc = associate_vectors_to_tables(vectors, candidates=rows)
        records = build_axis_isolation_records(vectors, associations=assoc)
        dec = adjudicate_table_dimensions(records)
        self.assertEqual(dec["decisions"][0]["disposition"], "provisional")
        self.assertIn("missing_geometry_context", dec["decisions"][0]["reason_codes"])

    def test_unsupported_or_contradictory_geometry_is_rejected(self):
        vectors = [_vector(count=8, element_type="uint16")]
        rows = [
            {
                "candidate_id": "tblConflict",
                "address_space": "file_offset",
                "base": 0x2000,
                "geometry_variants": [{"dim1": 16}],
                "axis1_variants": [{"address": 0x1000, "count": 16, "type": "uint32"}],
            }
        ]
        assoc = associate_vectors_to_tables(vectors, candidates=rows)
        records = build_axis_isolation_records(vectors, associations=assoc)
        self.assertEqual(records[0]["adjudication"]["status"], "abstained")
        self.assertEqual(records[0]["adjudication"]["disposition"], "rejected")
        dec = adjudicate_table_dimensions(records)
        self.assertEqual(dec["decisions"][0]["disposition"], "rejected")
        self.assertIn("contradictory_or_unsupported_geometry", dec["decisions"][0]["reason_codes"])
        self.assertTrue(dec["decisions"][0]["contradictions"])

    def test_extraction_captures_direct_reader_records_and_reports_implicit_grid_shape(self):
        extraction = extract_table_descriptors_with_diagnostics(
            candidates=[],
            direct_reader_candidates=[
                {
                    "candidate_id": "dr:0x3000",
                    "object_base": 0x3000,
                    "address_space": "file_offset",
                    "element_width_bytes": 2,
                    "extent_bytes": 16,
                    "spans": [],
                },
                {
                    "candidate_id": "dr:rom_ea",
                    "object_base": 0x4000,
                    "address_space": "rom_ea",
                    "element_width_bytes": 2,
                },
            ],
            observations=[],
            helper_axes=[],
            implicit_grids={
                "0x22AB8": {
                    "helper": 0x22AB8,
                    "kind": "3D_IMPL",
                    "axis1_grid": {"axis_count": 8},
                    "axis2_grid": {"axis_count": 8},
                }
            },
        )
        diag = extraction["diagnostics"]
        self.assertEqual(diag["providers"]["direct_reader_candidate"]["records_seen"], 2)
        self.assertEqual(diag["providers"]["direct_reader_candidate"]["descriptors_emitted"], 1)
        self.assertEqual(diag["providers"]["direct_reader_candidate"]["skipped_counts"].get("non_file_offset_address_space"), 1)
        self.assertEqual(diag["providers"]["implicit_grid_candidate"]["records_seen"], 1)
        self.assertEqual(diag["providers"]["implicit_grid_candidate"]["skipped_counts"].get("implicit_grid_has_no_table_base"), 1)
        desc = extraction["descriptors"][0]
        self.assertEqual(desc["base"], 0x3000)
        self.assertEqual(desc["payload_element_widths"], [2])
        self.assertEqual(desc["end_exclusive"], 0x3010)
        self.assertTrue(desc["geometry_provisional"])


class IndependentTableProviderTests(unittest.TestCase):
    def test_pattern_first_provider_produces_real_binding_decisions_without_helper_seeds(self):
        # Non-constant alternating background so region coverage stays scanned
        # without introducing accidental pointer literals or pattern vectors.
        rom = bytearray((b"\xA5\x5A" * 0x4000))
        axis_vals = [100, 200, 300, 400, 500, 600, 700, 800]
        rom[0x1000:0x1010] = _pack_u16(axis_vals)
        # Distinct non-monotonic table payload block (not a pattern vector itself).
        rom[0x2000:0x2020] = bytes([
            90, 12, 200, 45, 130, 7, 255, 61, 33, 180, 22, 99,
            144, 3, 77, 210, 58, 168, 41, 120, 15, 233, 66, 101,
            27, 190, 84, 52, 149, 38, 222, 71,
        ])
        # Big-endian pointer literal pair: table base then axis address.
        rom[0x4000:0x4004] = struct.pack(">I", 0x2000)
        rom[0x4004:0x4008] = struct.pack(">I", 0x1000)
        rom_bytes = bytes(rom)

        pat = discover_pattern_vectors(
            rom_bytes,
            address_space="file_offset",
            target_rom_sha256="f" * 64,
            min_points=6,
            min_distinct=4,
        )
        vector = next(
            v for v in pat["vectors"]
            if v["address"] == 0x1000 and v["element_type"] == "uint16" and v["count"] == 8
        )
        table_provider = discover_target_local_table_candidates(
            rom_bytes,
            pat["vectors"],
            region_coverage=pat["region_coverage"],
            target_rom_sha256="f" * 64,
        )
        policy = table_provider["evidence_policy"]
        self.assertFalse(policy["helper_calls_used_as_seeds"])
        self.assertFalse(policy["expected_positive_addresses_used_as_seeds"])
        self.assertFalse(policy["helper_table_bases_used_as_seeds"])
        self.assertGreater(len(table_provider["candidates"]), 0)
        cand = next((c for c in table_provider["candidates"] if c["base"] == 0x2000), None)
        self.assertIsNotNone(cand)
        self.assertEqual(cand["provider"], "target_local_literal_descriptor")
        self.assertEqual(
            cand["generation_method"],
            "be32_pointer_literal_cluster_adjacent_to_pattern_vector_address",
        )
        self.assertFalse(cand["provider_provenance"]["helper_calls_used_as_seeds"])
        self.assertFalse(cand["role_order_confirmed"])
        self.assertEqual(cand["axis1_variants"][0]["address"], 0x1000)

        assoc = associate_vectors_to_tables(
            pat["vectors"],
            table_candidates=table_provider["candidates"],
        )
        edge = next(
            e for e in assoc["edges"]
            if e["table_candidate_id"] == cand["candidate_id"]
            and e["vector_id"] == vector["vector_id"]
            and e["dimension_role"] == "axis1"
        )
        self.assertEqual(edge["address_or_extent_link"], "exact_linked_axis_address_and_extent")
        self.assertEqual(edge["table_provider"], "target_local_literal_descriptor")
        self.assertEqual(edge["table_generation_methods"], [cand["generation_method"]])
        self.assertFalse(edge["role_order_confirmed"])
        self.assertEqual(edge["shared_call_pcs"], [])
        self.assertFalse(edge["reader_consumer_evidence_independent"])

        records = build_axis_isolation_records(pat["vectors"], associations=assoc)
        decisions_doc = adjudicate_table_dimensions(records)
        decision = next(
            d for d in decisions_doc["decisions"]
            if d["table_candidate"]["candidate_id"] == cand["candidate_id"]
            and d["vector_candidate"]["vector_id"] == vector["vector_id"]
            and d["proposed_dimension_role"] == "axis1"
        )
        self.assertEqual(decision["disposition"], "provisional")
        self.assertIn("dimension_role_order_unconfirmed", decision["reason_codes"])
        self.assertFalse(decision["evidence_independence"]["address_and_consumer_not_double_counted"] is False)
        self.assertFalse(decision["is_target_proof"])
        self.assertFalse(decision["semantic_equivalence_asserted"])

        # Durable round trip and downstream consumer helper.
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "table_binding_decisions.json"
            path.write_text(json.dumps(decisions_doc), encoding="utf-8")
            loaded = load_table_binding_decisions(path)
            self.assertTrue(loaded["present"])
            self.assertEqual(loaded["schema"], "sh705x-table-binding-decisions-v1")
            by_vec = selected_table_bindings_by_vector(loaded)
            self.assertIn(vector["vector_id"], by_vec)
            self.assertEqual(
                by_vec[vector["vector_id"]][0]["table_candidate"]["candidate_id"],
                cand["candidate_id"],
            )


if __name__ == "__main__":
    unittest.main()
