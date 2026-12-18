import unittest

from lib.romtool.axis_isolation import SCHEMA_VERSION, build_axis_isolation_records


class AxisIsolationRecordTests(unittest.TestCase):
    def test_separates_four_confidence_dimensions_and_adjudicates(self):
        vectors = [
            {
                "vector_id": "patvec:abc:file_offset:0x10000:16:UWORD:big:1111",
                "target_rom_sha256": "abc123",
                "address_space": "file_offset",
                "address": 0x10000,
                "address_hex": "0x10000",
                "end_exclusive": 0x10010,
                "byte_length": 16,
                "element_type": "UWORD",
                "element_width_bytes": 2,
                "signedness": "unsigned",
                "byte_order": "big",
                "count": 8,
                "raw_bytes_hex": "00010002000300040005000600070008",
                "raw_values": [1, 2, 3, 4, 5, 6, 7, 8],
                "payload_sha256": "1111",
                "monotonicity": "strictly_increasing",
                "is_standard_length": True,
                "plausibility_tier": "high",
                "retention_reason": "monotonic_run",
            },
            {
                "vector_id": "patvec:abc:file_offset:0x20000:16:UWORD:big:2222",
                "target_rom_sha256": "abc123",
                "address_space": "file_offset",
                "address": 0x20000,
                "address_hex": "0x20000",
                "end_exclusive": 0x20010,
                "byte_length": 16,
                "element_type": "UWORD",
                "element_width_bytes": 2,
                "signedness": "unsigned",
                "byte_order": "big",
                "count": 8,
                "raw_bytes_hex": "00010002000300040005000600070008",
                "raw_values": [1, 2, 3, 4, 5, 6, 7, 8],
                "payload_sha256": "2222",
                "monotonicity": "strictly_increasing",
                "is_standard_length": True,
                "plausibility_tier": "medium",
                "retention_reason": "monotonic_run",
            },
            {
                "vector_id": "patvec:abc:file_offset:0x30000:16:UWORD:big:3333",
                "target_rom_sha256": "abc123",
                "address_space": "file_offset",
                "address": 0x30000,
                "address_hex": "0x30000",
                "end_exclusive": 0x30010,
                "byte_length": 16,
                "element_type": "UWORD",
                "element_width_bytes": 2,
                "signedness": "unsigned",
                "byte_order": "big",
                "count": 8,
                "raw_bytes_hex": "00010002000300040005000600070008",
                "raw_values": [1, 2, 3, 4, 5, 6, 7, 8],
                "payload_sha256": "3333",
                "monotonicity": "strictly_increasing",
                "is_standard_length": True,
                "plausibility_tier": "low",
                "retention_reason": "monotonic_run",
            },
        ]

        associations = {
            "edges": [
                # Selected: strong reader + exact address + type/count
                {
                    "vector_id": vectors[0]["vector_id"],
                    "table_id": "tbl_1",
                    "dimension": "axis1",
                    "exact_address_match": True,
                    "type_compatible": True,
                    "count_compatible": True,
                    "reader_confirmed": True,
                },
                # Ambiguous: two tied tables
                {
                    "vector_id": vectors[1]["vector_id"],
                    "table_id": "tbl_2",
                    "dimension": "axis1",
                    "exact_address_match": True,
                    "type_compatible": True,
                    "count_compatible": True,
                },
                {
                    "vector_id": vectors[1]["vector_id"],
                    "table_id": "tbl_3",
                    "dimension": "axis2",
                    "exact_address_match": True,
                    "type_compatible": True,
                    "count_compatible": True,
                },
                # Abstained: proximity only
                {
                    "vector_id": vectors[2]["vector_id"],
                    "table_id": "tbl_4",
                    "dimension": "axis1",
                    "proximity_weak_only": True,
                },
            ]
        }

        records = build_axis_isolation_records(vectors, associations=associations)
        self.assertEqual(len(records), 3)
        self.assertEqual(records[0]["schema_version"], SCHEMA_VERSION)

        # 1. Selected
        r0 = records[0]
        self.assertEqual(r0["adjudication"]["status"], "selected")
        self.assertEqual(r0["adjudication"]["selected_bindings"][0]["table_id"], "tbl_1")
        self.assertGreater(r0["confidence"]["vector_existence"], 0.95)
        self.assertGreater(r0["confidence"]["breakpoint_likelihood"], 0.85)
        self.assertGreater(r0["confidence"]["table_binding"], 0.90)
        self.assertLess(r0["confidence"]["semantic_meaning"], 0.30)

        # 2. Ambiguous (tied tables preserved)
        r1 = records[1]
        self.assertEqual(r1["adjudication"]["status"], "ambiguous")
        self.assertEqual(len(r1["adjudication"]["competing_candidates"]), 1)
        self.assertIn("tied_table_candidates", r1["unresolved_reasons"])
        self.assertEqual(set(r1["adjudication"]["shared_axis_tables"]), {"tbl_2", "tbl_3"})

        # 3. Abstained (proximity-only capped)
        r2 = records[2]
        self.assertEqual(r2["adjudication"]["status"], "abstained")
        self.assertIn("insufficient_binding_evidence", r2["unresolved_reasons"])
        self.assertLessEqual(r2["confidence"]["table_binding"], 0.25)

    def test_real_pattern_axis_discovery_edge_schema(self):
        vectors = [
            {
                "vector_id": "patvec:real:file_offset:0x10000:16:UWORD:big:aaaa",
                "target_rom_sha256": "real123",
                "address_space": "file_offset",
                "address": 0x10000,
                "address_hex": "0x10000",
                "end_exclusive": 0x10010,
                "byte_length": 16,
                "element_type": "UWORD",
                "element_width_bytes": 2,
                "signedness": "unsigned",
                "byte_order": "big",
                "count": 8,
                "raw_bytes_hex": "00010002000300040005000600070008",
                "raw_values": [1, 2, 3, 4, 5, 6, 7, 8],
                "payload_sha256": "aaaa",
                "monotonicity": "strictly_increasing",
                "is_standard_length": True,
                "plausibility_tier": "high",
                "retention_reason": "monotonic_run",
            }
        ]
        associations = {
            "edges": [
                {
                    "edge_id": "edge:cand_1:axis1:patvec:real",
                    "table_candidate_id": "cand_1",
                    "dimension_role": "axis1",
                    "vector_id": vectors[0]["vector_id"],
                    "type_compatibility": "exact",
                    "count_dimension_compatibility": "exact",
                    "address_or_extent_link": "exact_address",
                    "reader_or_consumer_context_linked": True,
                    "proximity_weak_only": False,
                    "contradictions": [],
                }
            ]
        }
        records = build_axis_isolation_records(vectors, associations=associations)
        self.assertEqual(len(records), 1)
        r = records[0]
        self.assertEqual(r["adjudication"]["status"], "selected")
        self.assertEqual(r["adjudication"]["selected_bindings"][0]["table_id"], "cand_1")
        self.assertEqual(r["adjudication"]["selected_bindings"][0]["dimension"], "axis1")
        # Corrected scoring: reader_or_consumer_context_linked alone grants no
        # reader bonus, so exact address + type + count = 0.45 + 0.15 + 0.15.
        self.assertAlmostEqual(r["confidence"]["table_binding"], 0.75, places=4)
        self.assertNotIn("reader_confirmed", r["adjudication"]["selected_bindings"][0]["reasons"])
        self.assertIn(
            "context_linked_without_independent_callsite",
            r["adjudication"]["selected_bindings"][0]["reasons"],
        )


if __name__ == "__main__":
    unittest.main()
