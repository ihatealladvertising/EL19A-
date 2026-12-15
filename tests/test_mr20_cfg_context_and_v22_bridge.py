#!/usr/bin/env python3
"""Unit and smoke tests for tools/mr20_cfg_context_and_v22_bridge.py."""
from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import mr20_cfg_context_and_v22_bridge as bridge  # noqa: E402


class TestMr20CfgContextAndV22Bridge(unittest.TestCase):
    def test_nontrivial_payload_filter_rejects_constant_fill(self) -> None:
        self.assertFalse(bridge.is_nontrivial_payload(b"\x00" * 16))
        self.assertFalse(bridge.is_nontrivial_payload(b"\x01\x02\x03\x04"))
        self.assertTrue(bridge.is_nontrivial_payload(bytes(range(8))))

    def test_v22_catalog_indexing_pinned_el19a(self) -> None:
        rom = (ROOT / "VERSA f501.bin").read_bytes()
        entries, idx = bridge.load_v22_catalog(rom, bridge.DEFAULT_V22_XML)
        self.assertEqual(len(entries), 374)
        self.assertGreater(len(idx), 100)
        # 0x0F406 NTC curve (32B) must be indexed as a non-trivial TABLE
        ntc = rom[0x0F406 : 0x0F406 + 32]
        hits = idx.get((bridge.sha256_bytes(ntc), 32), [])
        self.assertTrue(any(h["el19a_table_addr"] == "0x0F406" and h["role"] == "TABLE" for h in hits))

    def test_el19a_cfg_lookup_reconciles_stage4_anchor(self) -> None:
        lookup = bridge.build_el19a_cfg_lookup(bridge.DEFAULT_EL19A_CFG_TSV)
        self.assertIn("0x0A452", lookup)
        self.assertIn("0xFFFF84BA", lookup["0x0A452"]["q_rams"])
        self.assertIn("0xFFFF85A4", lookup["0x0A452"]["q_rams"])

    def test_el19a_cfg_lookup_rejects_unrecognized_custom_schema(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bad_tsv = Path(td) / "wrong_schema.tsv"
            bad_tsv.write_text("addr_type\taddress\taxis1_addr\nTABLE\t0x0A452\t0x0B000\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                bridge.build_el19a_cfg_lookup(bad_tsv)


if __name__ == "__main__":
    unittest.main()
