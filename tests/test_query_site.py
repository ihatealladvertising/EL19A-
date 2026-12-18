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


if __name__ == "__main__":
    unittest.main()
