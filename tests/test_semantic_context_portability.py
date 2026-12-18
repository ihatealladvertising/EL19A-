import unittest

from lib.romtool.semantic_context_portability import (
    ADAPTER_SCHEMA_VERSION,
    GENERIC_CONTEXT_FEATURES,
    ROM_SPECIFIC_CONTEXT_FEATURES,
    build_portable_query_context,
)


class SemanticContextPortabilityTests(unittest.TestCase):
    def test_classifies_generic_and_rom_specific_features(self):
        self.assertIn("binary_function_context", GENERIC_CONTEXT_FEATURES)
        self.assertIn("callsite_context", GENERIC_CONTEXT_FEATURES)
        self.assertIn("direct_reader_observation", GENERIC_CONTEXT_FEATURES)
        self.assertIn("el19a_index_semantic_tables", ROM_SPECIFIC_CONTEXT_FEATURES)
        self.assertIn("el19a_axis_query_register_v3", ROM_SPECIFIC_CONTEXT_FEATURES)
        self.assertIn("exact_callsite_pins", ROM_SPECIFIC_CONTEXT_FEATURES)

    def test_builds_portable_context_from_catalogue_without_promotion(self):
        catalogue = {
            "observations": [
                {
                    "base": 0x10000,
                    "function": "sub_12345",
                    "callsite": "0x54321",
                    "query_source": "FFFF859C",
                    "index_expression": "R4*2",
                    "helper_kind": "map_reader_16",
                    "axis_role": "X",
                    "confidence": 0.8,
                }
            ],
            "direct_reader_observations": [
                {"base": 0x20000, "source_kind": "direct_read", "width": 2}
            ],
        }
        bundle = build_portable_query_context(
            catalogue,
            target_rom_sha256="ABCDEF",
            processor_profile="SH7058",
        )
        self.assertEqual(bundle["schema_version"], ADAPTER_SCHEMA_VERSION)
        self.assertEqual(bundle["status"], "available")
        self.assertEqual(bundle["target_rom_sha256"], "abcdef")
        self.assertEqual(bundle["summary"]["observation_count"], 2)
        self.assertEqual(bundle["summary"]["address_count"], 2)
        self.assertTrue(bundle["overlay_policy"]["rom_specific_overlays_require_explicit_pinned_input"])
        self.assertTrue(bundle["overlay_policy"]["el19a_hash_gate_not_applied_to_generic_observations"])
        site = bundle["context_by_address"][0x10000]["query_sites"][0]
        self.assertEqual(site["index_expression"], "R4*2")
        self.assertEqual(site["axis_role"], "X")
        self.assertFalse(bundle["is_target_proof"])
        self.assertFalse(bundle["semantic_equivalence_asserted"])

    def test_empty_catalogue_is_explicit_not_success_with_fabricated_context(self):
        bundle = build_portable_query_context({})
        self.assertEqual(bundle["status"], "empty")
        self.assertEqual(bundle["summary"]["observation_count"], 0)
        self.assertEqual(bundle["context_by_address"], {})
        self.assertFalse(bundle["is_target_proof"])
        self.assertFalse(bundle["semantic_equivalence_asserted"])

    def test_overlay_is_accepted_as_explicit_non_promoting_evidence(self):
        bundle = build_portable_query_context(
            {},
            overlay_context={
                0x30000: {
                    "function_ea": "sub_ABC",
                    "query_source": "FFFF9999",
                    "index_expression_provenance": "EL19A_AXIS_QUERY_REGISTER_V3",
                    "is_target_proof": True,
                }
            },
        )
        self.assertEqual(bundle["status"], "available")
        ctx = bundle["context_by_address"][0x30000]
        self.assertEqual(ctx["functions"], ["sub_ABC"])
        self.assertFalse(ctx["is_target_proof"])
        self.assertFalse(ctx["overlays"][0]["is_target_proof"])


if __name__ == "__main__":
    unittest.main()
