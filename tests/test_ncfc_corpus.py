import unittest

from lib.romtool.ncfc_corpus import match_axis_isolation_to_ncfc


class NcfcCorpusBridgeTests(unittest.TestCase):
    def test_exact_payload_and_count_matches_are_non_promoting(self):
        records = [
            {
                "raw_vector": {"payload_sha256": "deadbeef", "count": 16},
                "cross_rom_identity": {"cluster_id": None, "correspondence_matches": []},
                "confidence": {
                    "vector_existence": 0.99,
                    "breakpoint_likelihood": 0.90,
                    "table_binding": 0.85,
                    "semantic_meaning": 0.15,
                },
            },
            {
                "raw_vector": {"payload_sha256": "nomatch", "count": 8},
                "cross_rom_identity": {"cluster_id": None, "correspondence_matches": []},
                "confidence": {
                    "vector_existence": 0.99,
                    "breakpoint_likelihood": 0.80,
                    "table_binding": 0.50,
                    "semantic_meaning": 0.15,
                },
            },
        ]
        templates = [
            {
                "template_id": "ncfc:rpm_16",
                "payload_sha256": "DEADBEEF",
                "count": 16,
                "distinct_image_count": 12,
            },
            {
                "template_id": "ncfc:load_8",
                "payload_sha256": "other",
                "count": 8,
                "distinct_image_count": 5,
            },
        ]

        out = match_axis_isolation_to_ncfc(records, static_axis_templates=templates)
        self.assertEqual(len(out), 2)

        m0 = out[0]["cross_rom_identity"]["ncfc_matches"][0]
        self.assertEqual(m0["match_layer"], "exact_payload")
        self.assertFalse(m0["is_target_proof"])
        self.assertFalse(m0["semantic_equivalence_asserted"])
        self.assertEqual(out[0]["confidence"]["semantic_meaning"], 0.4)
        self.assertEqual(out[0]["confidence"]["table_binding"], 0.85)

        m1 = out[1]["cross_rom_identity"]["ncfc_matches"][0]
        self.assertEqual(m1["match_layer"], "geometry_count_only")
        self.assertFalse(m1["is_target_proof"])
        self.assertEqual(out[1]["confidence"]["semantic_meaning"], 0.25)


if __name__ == "__main__":
    unittest.main()
