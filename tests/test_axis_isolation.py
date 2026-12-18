import unittest

from lib.romtool.axis_isolation import SCHEMA_VERSION, build_axis_isolation_records
from lib.romtool.pattern_axis_discovery import associate_vectors_to_tables


def _vector(address, vector_id="v1", payload="a" * 64):
    return {
        "vector_id": vector_id, "target_rom_sha256": "romsha",
        "address_space": "file_offset", "address": address,
        "address_hex": hex(address), "end_exclusive": address + 16,
        "byte_length": 16, "element_type": "uint16",
        "element_width_bytes": 2, "signedness": "unsigned",
        "byte_order": "big", "count": 8,
        "raw_bytes_hex": "00010002000300040005000600070008",
        "raw_values": list(range(1, 9)), "payload_sha256": payload,
        "monotonicity": "strictly_increasing", "is_standard_length": True,
        "plausibility_tier": "high", "retention_reason": "monotonic_run",
    }


class AxisIsolationRecordTests(unittest.TestCase):
    def test_consumes_actual_association_producer_schema(self):
        vector = _vector(0x1000)
        candidates = [{
            "candidate_id": "table-A", "address_space": "file_offset",
            "file_offset": 0x2000, "min_observed_span_bytes": 64,
            "geometry_variants": [{"dim1": 8, "dim2": 4, "element_width_bytes": 2}],
            "axis1_variants": [{
                "address": 0x1000, "count": 8, "type": "UWORD",
                "payload_sha256": vector["payload_sha256"],
            }],
        }]
        associations = associate_vectors_to_tables([vector], candidates=candidates)
        self.assertEqual(len(associations["edges"]), 1)
        edge = associations["edges"][0]
        self.assertIn("table_candidate_id", edge)
        self.assertIn("dimension_role", edge)
        self.assertIn("address_or_extent_link", edge)
        self.assertIn("type_compatibility", edge)
        self.assertIn("count_dimension_compatibility", edge)

        records = build_axis_isolation_records([vector], associations=associations)
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["schema_version"], SCHEMA_VERSION)
        self.assertEqual(record["adjudication"]["status"], "selected")
        selected = record["adjudication"]["selected_bindings"]
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0]["table_candidate_id"], "table-A")
        self.assertEqual(selected[0]["dimension_role"], "axis1")
        self.assertEqual(selected[0]["address_or_extent_link"], "exact_linked_axis_address_and_extent")
        self.assertEqual(selected[0]["type_compatibility"], "exact_storage_type_match")
        self.assertEqual(selected[0]["count_dimension_compatibility"], "exact_axis_count_match")
        # The producer sets its combined link flag for this declared axis link,
        # but no independent shared callsite was observed. Do not double-count it
        # as reader/context evidence.
        self.assertTrue(selected[0]["reader_or_consumer_context_linked"])
        self.assertEqual(selected[0]["shared_call_pcs"], [])
        self.assertAlmostEqual(selected[0]["binding_score"], 0.75)
        self.assertEqual(record["discovery_provenance"]["providers"], ["pattern"])
        self.assertEqual(record["reader_evidence"]["reader_or_consumer_linked_edge_count"], 0)
        self.assertEqual(record["confidence"]["score_calibration"], "heuristic_not_probability")

    def test_preserves_shared_axis_reuse_across_tables(self):
        vector = _vector(0x1000)
        candidates = []
        for table_id, base in (("table-A", 0x2000), ("table-B", 0x3000)):
            candidates.append({
                "candidate_id": table_id, "address_space": "file_offset",
                "file_offset": base, "min_observed_span_bytes": 64,
                "geometry_variants": [{"dim1": 8, "dim2": 4, "element_width_bytes": 2}],
                "axis1_variants": [{
                    "address": 0x1000, "count": 8, "type": "UWORD",
                    "payload_sha256": vector["payload_sha256"],
                }],
            })
        associations = associate_vectors_to_tables([vector], candidates=candidates)
        record = build_axis_isolation_records([vector], associations=associations)[0]
        self.assertEqual(record["adjudication"]["status"], "selected")
        self.assertEqual(set(record["adjudication"]["shared_axis_tables"]), {"table-A", "table-B"})
        self.assertEqual(len(record["adjudication"]["selected_bindings"]), 2)

    def test_proximity_only_edge_abstains(self):
        vector = _vector(0x1000)
        associations = {"edges": [{
            "edge_id": "weak", "vector_id": "v1",
            "table_candidate_id": "table-weak", "dimension_role": "axis1",
            "address_or_extent_link": "none",
            "type_compatibility": "no_table_axis_type_declared",
            "count_dimension_compatibility": "matches_table_dim1",
            "reader_or_consumer_context_linked": False,
            "proximity_weak_only": True, "contradictions": [],
        }]}
        record = build_axis_isolation_records([vector], associations=associations)[0]
        self.assertEqual(record["adjudication"]["status"], "abstained")
        self.assertLessEqual(record["confidence"]["table_binding"], 0.25)

    def test_same_table_dimension_conflict_is_ambiguous(self):
        vector = _vector(0x1000)
        associations = {
            "edges": [{
                "edge_id": "edge-v1", "vector_id": "v1",
                "table_candidate_id": "table-A", "dimension_role": "axis1",
                "address_or_extent_link": "exact_linked_axis_address_and_extent",
                "type_compatibility": "exact_storage_type_match",
                "count_dimension_compatibility": "exact_axis_count_match",
                "reader_or_consumer_context_linked": True,
                "proximity_weak_only": False, "contradictions": [],
            }],
            "dimension_ambiguities": [{
                "table_candidate_id": "table-A", "dimension_role": "axis1",
                "competing_vector_ids": ["v1", "v2"],
            }],
        }
        record = build_axis_isolation_records([vector], associations=associations)[0]
        self.assertEqual(record["adjudication"]["status"], "ambiguous")
        self.assertEqual(record["adjudication"]["selected_bindings"], [])
        self.assertIn("competing_vectors_for_table_dimension", record["unresolved_reasons"])


if __name__ == "__main__":
    unittest.main()
