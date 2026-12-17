from __future__ import annotations

import hashlib
import unittest

from lib.romtool.payload_duplicate_discovery import discover_exact_payload_duplicate_candidates


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def scanner_catalogue(rom: bytes, address: int, payload: bytes, *, dim1: int, dim2: int, storage: str = "uint8") -> dict:
    width = 1 if storage in ("uint8", "int8") else 2
    geom = {
        "helper_kind": "3D_AXIS" if dim1 > 1 and dim2 > 1 else "2D_IMPL",
        "element_type": storage,
        "dim1": dim1,
        "dim2": dim2,
        "byte_length": len(payload),
        "end_exclusive": address + len(payload),
        "in_bounds": True,
        "payload_sha256": sha(payload),
        "distinct_byte_values": len(set(payload)),
    }
    span = {
        "start": address,
        "end_exclusive": address + len(payload),
        "byte_length": len(payload),
        "count": dim1 * dim2,
        "element_type": storage,
        "sha256": sha(payload),
        "in_bounds": True,
    }
    return {
        "candidates": [{
            "candidate_id": "scanner-root-1",
            "base": address,
            "base_hex": f"0x{address:06X}",
            "address": address,
            "address_hex": f"0x{address:06X}",
            "address_space": "file_offset",
            "geometry_variants": [geom],
            "spans": [span],
            "helper_kinds": [geom["helper_kind"]],
            "call_pcs": [0x200],
            "axis_links": [],
        }],
        "observations": [],
    }


class ExactPayloadDuplicateDiscoveryTests(unittest.TestCase):
    def test_finds_a_relocated_copy_from_a_scanner_seed_without_anchor_input(self):
        rom = bytearray([0xFF]) * 0x3000
        payload = bytes((index * 19 + 5) & 0xFF for index in range(64))
        source, relocated = 0x100, 0x1800
        rom[source:source + len(payload)] = payload
        rom[relocated:relocated + len(payload)] = payload
        catalogue = scanner_catalogue(bytes(rom), source, payload, dim1=8, dim2=8)

        report = discover_exact_payload_duplicate_candidates(catalogue, bytes(rom))
        self.assertEqual(report["summary"]["source_candidate_count"], 1)
        self.assertEqual(report["summary"]["exact_payload_duplicate_candidate_count"], 1)
        candidate = report["candidates"][0]
        self.assertEqual(candidate["base"], relocated)
        self.assertEqual(candidate["discovery_class"], "EXACT_PAYLOAD_DUPLICATE")
        self.assertEqual(candidate["geometry_variants"][0]["dim1"], 8)
        self.assertEqual(candidate["geometry_variants"][0]["dim2"], 8)
        self.assertEqual(candidate["geometry_variants"][0]["axes"], [])
        self.assertFalse(candidate["semantic_equivalence_asserted"])
        self.assertFalse(candidate["is_target_proof"])
        self.assertFalse(report["configuration"]["known_good_anchor_input"])

    def test_short_and_uniform_payloads_remain_filtered_and_are_counted(self):
        rom = bytearray([0xFF]) * 0x3000
        short = b"\x11\x22\x33\x44\x55\x66\x77\x88"
        uniform = b"\x5A" * 32
        rom[0x100:0x108] = short
        rom[0x200:0x220] = uniform
        rom[0x1100:0x1108] = short
        rom[0x1200:0x1220] = uniform
        catalogue = {
            "candidates": [
                scanner_catalogue(bytes(rom), 0x100, short, dim1=8, dim2=1)["candidates"][0],
                scanner_catalogue(bytes(rom), 0x200, uniform, dim1=32, dim2=1)["candidates"][0],
            ],
            "observations": [],
        }
        report = discover_exact_payload_duplicate_candidates(catalogue, bytes(rom))
        self.assertEqual(report["candidates"], [])
        self.assertEqual(report["summary"]["skipped_source_geometry"]["below_minimum_extent"], 1)
        self.assertEqual(report["summary"]["skipped_source_geometry"]["below_minimum_byte_diversity"], 1)

    def test_exact_copy_inside_an_existing_candidate_extent_is_not_added(self):
        rom = bytearray([0xEE]) * 0x3000
        payload = bytes((index * 7 + 2) & 0xFF for index in range(32))
        rom[0x100:0x120] = payload
        other = bytes((index * 11 + 1) & 0xFF for index in range(0x100))
        rom[0x1000:0x1100] = other
        rom[0x1008:0x1028] = payload
        source_catalogue = scanner_catalogue(bytes(rom), 0x100, payload, dim1=32, dim2=1)
        covering = scanner_catalogue(bytes(rom), 0x1000, other, dim1=256, dim2=1)["candidates"][0]
        source_catalogue["candidates"].append(covering)

        report = discover_exact_payload_duplicate_candidates(source_catalogue, bytes(rom))
        self.assertEqual(report["candidates"], [])
        pattern = next(row for row in report["patterns"] if row["payload_sha256"] == sha(payload))
        self.assertIn("0x001008", pattern["overlapping_candidate_addresses_not_added"])
        self.assertEqual(report["summary"]["overlapping_matches_not_added"], 1)


if __name__ == "__main__":
    unittest.main()
