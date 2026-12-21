import unittest

from lib.romtool.axis_isolation import build_axis_isolation_records
from lib.romtool.query_site import SCHEMA_VERSION, normalize_query_sites


class QuerySiteAdapterTests(unittest.TestCase):
    def test_normalizes_observations_without_overlay_and_feeds_axis_isolation(self):
        observations = [
            {
                "base": 0x10000,
                "function": "sub_472DC",
                "ram_signal": "FFFF859C+0x16",
                "source_kind": "ram_reg",
                "width": 1,
                "confidence": 0.85,
            }
        ]
        ctx_by_addr = normalize_query_sites(observations)
        self.assertIn(0x10000, ctx_by_addr)
        self.assertEqual(ctx_by_addr[0x10000]["schema_version"], SCHEMA_VERSION)
        self.assertFalse(ctx_by_addr[0x10000]["is_target_proof"])

        vectors = [
            {
                "vector_id": "patvec:qs:0x10000",
                "address": 0x10000,
                "address_hex": "0x10000",
                "count": 8,
                "raw_bytes_hex": "00010002",
                "payload_sha256": "abcd",
                "plausibility_tier": "high",
            }
        ]
        records = build_axis_isolation_records(vectors, context_by_address=ctx_by_addr)
        self.assertEqual(records[0]["context"]["functions"], ["sub_472DC"])
        self.assertGreater(records[0]["confidence"]["semantic_meaning"], 0.40)

    def test_preserves_full_portable_query_context(self):
        observations = [
            {
                "base": 0x10000,
                "function_ea": "sub_12345",
                "callsite": "0x54321",
                "call_event_source": "cfg_traced",
                "query_source": "FFFF859C+0x16",
                "index_expression": "R4 * 2",
                "argument_evidence_method": "cfg_register_tracking",
                "helper_kind": "map_reader_16",
                "reader_function": "sub_READ",
                "axis_role": "axis2",
                "query_domain_transform": "index*2",
                "query_domain_status": "known",
                "query_domain_range": "0..31",
                "confidence": 0.72,
            }
        ]
        ctx = normalize_query_sites(observations)[0x10000]
        site = ctx["query_sites"][0]
        self.assertEqual(site["function"], "sub_12345")
        self.assertEqual(site["callsite"], "0x54321")
        self.assertEqual(site["query_source"], "FFFF859C+0x16")
        self.assertEqual(site["index_expression"], "R4 * 2")
        self.assertEqual(site["index_expression_provenance"], "cfg_register_tracking")
        self.assertEqual(site["reader_consumer_relationship"], "sub_READ->sub_12345")
        self.assertEqual(site["axis_role"], "axis2")
        self.assertEqual(site["query_domain_transform"], "index*2")
        self.assertEqual(site["query_domain_range"], "0..31")
        self.assertEqual(site["evidence_source"], "cfg_traced")
        self.assertEqual(site["confidence"], 0.72)
        self.assertFalse(ctx["unknown_semantics"])
        self.assertFalse(site["is_target_proof"])
        self.assertFalse(site["semantic_equivalence_asserted"])

    def test_unknown_query_semantics_stay_unknown(self):
        ctx = normalize_query_sites([{"base": 0x20000}])[0x20000]
        site = ctx["query_sites"][0]
        self.assertTrue(ctx["unknown_semantics"])
        for field in (
            "function",
            "callsite",
            "query_source",
            "index_expression",
            "index_expression_provenance",
            "reader_consumer_relationship",
            "axis_role",
            "query_domain_transform",
            "query_domain_range",
            "confidence",
        ):
            self.assertIsNone(site[field], field)
        self.assertFalse(ctx["is_target_proof"])
        self.assertFalse(ctx["semantic_equivalence_asserted"])

    def test_overlay_normalization_preserves_unknown_confidence_and_non_promotion(self):
        overlay = {
            0x30000: {
                "function_ea": "sub_ABC",
                "call_pc": "0x12345",
                "query_source": "FFFF9999",
                "index_expression_provenance": "EL19A_AXIS_QUERY_REGISTER_V3",
                "reader_function": "sub_READ",
                "consumer_function": "sub_CONSUMER",
                "axis_role": "Y",
                "query_domain_status": "unknown",
                "evidence_class": "axis_query_register",
                "is_target_proof": True,
                "semantic_equivalence_asserted": True,
            }
        }
        ctx = normalize_query_sites([], overlay_context=overlay)[0x30000]
        site = ctx["query_sites"][0]
        self.assertEqual(site["function"], "sub_ABC")
        self.assertEqual(site["callsite"], "0x12345")
        self.assertEqual(site["index_expression_provenance"], "EL19A_AXIS_QUERY_REGISTER_V3")
        self.assertEqual(site["reader_consumer_relationship"], "sub_READ->sub_CONSUMER")
        self.assertEqual(site["axis_role"], "Y")
        self.assertEqual(site["query_domain_status"], "unknown")
        self.assertIsNone(site["confidence"])
        self.assertFalse(ctx["is_target_proof"])
        self.assertFalse(ctx["semantic_equivalence_asserted"])
        self.assertFalse(site["is_target_proof"])
        self.assertFalse(site["semantic_equivalence_asserted"])
        self.assertFalse(ctx["overlays"][0]["is_target_proof"])
        self.assertFalse(ctx["overlays"][0]["semantic_equivalence_asserted"])


if __name__ == "__main__":
    unittest.main()
