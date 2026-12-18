import unittest

from lib.romtool.axis_clusters import SCHEMA_VERSION, build_axis_cluster_registry


class AxisClusterRegistryTests(unittest.TestCase):
    def test_clusters_across_roms_counts_distinct_roms_and_preserves_conflicts(self):
        vectors_by_rom = {
            "rom_a": [
                {"payload_sha256": "aaaa1111bbbb2222", "count": 16, "element_type": "uint16", "monotonicity": "strictly_increasing"},
            ],
            "rom_b": [
                {"payload_sha256": "aaaa1111bbbb2222", "count": 16, "element_type": "uint16", "monotonicity": "strictly_increasing"},
                {"payload_sha256": "aaaa1111bbbb2222", "count": 16, "element_type": "uint16", "monotonicity": "strictly_increasing"},
            ],
            "rom_c": [
                {"payload_sha256": "aaaa1111bbbb2222", "count": 8, "element_type": "uint32", "monotonicity": "strictly_increasing"},
            ],
        }
        reg = build_axis_cluster_registry(vectors_by_rom)
        self.assertEqual(reg["schema_version"], SCHEMA_VERSION)
        self.assertEqual(reg["cluster_count"], 1)
        c = reg["clusters"][0]
        self.assertEqual(c["cluster_id"], "cluster:exact:aaaa1111bbbb")
        self.assertEqual(c["distinct_rom_count"], 3)
        self.assertEqual(c["member_count"], 4)
        self.assertIn("mixed_point_counts", c["conflicts"])
        self.assertIn("mixed_element_types", c["conflicts"])
        self.assertFalse(c["is_target_proof"])


if __name__ == "__main__":
    unittest.main()
