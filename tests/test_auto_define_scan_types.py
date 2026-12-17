"""Regression tests for selectable standard and RAM/ROM alias-aware auto-definition scans."""
from __future__ import annotations
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from tools.auto_define_scan import resolve_scan_alias_map

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

class AutoDefineScanModeTests(unittest.TestCase):
    def setUp(self):
        self.rom = bytes([0xFF]) * 0x4000
        self.calls = [{
            "kind": "2D_AXIS", "raw_r4": 0xFFFF1008, "table": None,
            "elem_type": "uint8", "dim1": 4, "dim2": 1,
        }]
        self.alias_map = {
            "schema": "sh705x-address-alias-map-v1",
            "alias_id": "SYNTHETIC_RAM_MIRROR",
            "target_rom_sha256": sha(self.rom),
            "aliases": [{
                "id": "mirror0", "source_space": "RAM_EA",
                "source_start": "0xFFFF1000", "source_end_exclusive": "0xFFFF2000",
                "backing_space": "ROM_EA", "backing_start": "0x2000",
                "length": "0x1000", "rom_ea_to_file_offset_delta": 0,
                "provenance": {"status": "synthetic_test_fixture"},
            }],
        }

    def test_standard_scan_preserves_direct_addressing_without_aliases(self):
        calls = [dict(self.calls[0])]
        details, stats = resolve_scan_alias_map(calls, self.rom, scan_type="standard")
        self.assertIsNone(details)
        self.assertIsNone(stats)
        self.assertIsNone(calls[0]["table"])

    def test_alias_aware_scan_requires_explicit_map(self):
        with self.assertRaisesRegex(ValueError, "requires a hash-pinned address_map_path"):
            resolve_scan_alias_map([dict(self.calls[0])], self.rom, scan_type="alias-aware")

    def test_standard_scan_rejects_silently_ignored_map(self):
        with self.assertRaisesRegex(ValueError, "requires scan_type"):
            resolve_scan_alias_map([dict(self.calls[0])], self.rom,
                                   scan_type="standard", address_map_path="aliases.json")

    def test_alias_aware_scan_resolves_ram_table_pointer_before_grouping(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "aliases.json"
            path.write_text(json.dumps(self.alias_map), encoding="utf-8")
            calls = [dict(self.calls[0])]
            details, stats = resolve_scan_alias_map(
                calls, self.rom, scan_type="alias-aware",
                address_map_path=path, repo_root=Path(tmp))
        self.assertEqual(calls[0]["table"], 0x2008)
        self.assertEqual(calls[0]["address_aliases"]["r4"]["status"], "alias_resolved")
        self.assertEqual(details["alias_map_id"], "SYNTHETIC_RAM_MIRROR")
        self.assertEqual(stats["alias_resolved_arguments"], 1)

    def test_wrong_rom_pin_fails_closed_without_mutating_calls(self):
        bad = dict(self.alias_map)
        bad["target_rom_sha256"] = "0" * 64
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "aliases.json"
            path.write_text(json.dumps(bad), encoding="utf-8")
            calls = [dict(self.calls[0])]
            with self.assertRaisesRegex(ValueError, "target ROM SHA-256 mismatch"):
                resolve_scan_alias_map(calls, self.rom, scan_type="alias-aware",
                                        address_map_path=path, repo_root=Path(tmp))
        self.assertIsNone(calls[0]["table"])

if __name__ == "__main__":
    unittest.main()
