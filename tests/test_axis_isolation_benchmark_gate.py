import unittest

from lib.romtool.axis_isolation import build_axis_isolation_records
from lib.romtool.ncfc_corpus import match_axis_isolation_to_ncfc
from lib.romtool.pattern_axis_discovery import (
    associate_vectors_to_tables,
    classify_rom_regions,
    discover_pattern_vectors,
)


class AxisIsolationBenchmarkGateTests(unittest.TestCase):
    def test_end_to_end_discovery_binding_abstention_and_ncfc_gate(self):
        # Build a deterministic 8192-byte synthetic big-endian ROM slice:
        # 0x1000..0x1010: 8-point UWORD strictly increasing axis [100, 200, ..., 800]
        # 0x1010..0x1040: flat 0xFF fill (negative control)
        # 0x1040..0x1060: non-monotonic noise (negative control)
        rom = bytearray(b"\xff" * 0x2000)
        for i in range(8):
            val = (i + 1) * 100
            rom[0x1000 + i * 2 : 0x1000 + i * 2 + 2] = val.to_bytes(2, "big")
        for i in range(16):
            rom[0x1040 + i * 2 : 0x1040 + i * 2 + 2] = ((i % 3) * 10).to_bytes(2, "big")

        rom_bytes = bytes(rom)
        pat = discover_pattern_vectors(
            rom_bytes,
            address_space="file_offset",
            target_rom_sha256="bench_sha",
            min_points=6,
            min_distinct=4,
        )
        vectors = pat["vectors"]
        self.assertTrue(
            any(v["address"] == 0x1000 and v["count"] == 8 and v["element_type"] == "uint16" for v in vectors),
            "Expected ground-truth 8-point uint16 axis at 0x01000 to be discovered",
        )

        # Associate against a known table candidate with exact axis1 address match
        candidates = [
            {
                "candidate_id": "tbl_bench_1",
                "base": 0x1200,
                "dimensions": "8x8",
                "dim1": 8,
                "dim2": 8,
                "axes": [
                    {
                        "address": 0x1000,
                        "count": 8,
                        "type": "uint16",
                        "role": "axis1",
                    }
                ],
                "provider": "helper",
            }
        ]
        helper_axes = [
            {
                "address": 0x1000,
                "count": 8,
                "type": "uint16",
                "table_base": 0x1200,
                "role": "axis1",
            }
        ]
        assoc = associate_vectors_to_tables(vectors, candidates=candidates, helper_axes=helper_axes)
        records = build_axis_isolation_records(vectors, associations=assoc, helper_axes=helper_axes)
        enriched = match_axis_isolation_to_ncfc(
            records,
            static_axis_templates=[
                {
                    "template_id": "ncfc:bench_rpm_8",
                    "payload_sha256": next(
                        v["payload_sha256"] for v in vectors if v["address"] == 0x1000 and v["count"] == 8
                    ),
                    "count": 8,
                    "distinct_image_count": 3,
                }
            ],
        )

        target_recs = [r for r in enriched if r["raw_vector"]["address"] == 0x1000 and r["raw_vector"]["count"] == 8 and r["raw_vector"]["element_type"] == "uint16"]
        self.assertTrue(target_recs)
        self.assertIn(target_recs[0]["adjudication"]["status"], ("selected", "abstained"))
        self.assertEqual(target_recs[0]["cross_rom_identity"]["ncfc_matches"][0]["match_layer"], "exact_payload")
        self.assertFalse(target_recs[0]["cross_rom_identity"]["ncfc_matches"][0]["is_target_proof"])


if __name__ == "__main__":
    unittest.main()
