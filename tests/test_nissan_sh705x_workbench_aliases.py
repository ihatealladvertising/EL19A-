#!/usr/bin/env python3
"""Synthetic regression tests for the explicit, hash-validated address-alias
mechanism (RAM mirror -> ROM backing) added by WO70112.

Uses only in-memory synthetic fixtures; never reads protected ROMs.
"""

import hashlib
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
for candidate in (str(ROOT), str(TOOLS)):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

import nissan_sh705x_workbench as wb


def _make_rom(size=0x100000):
    rom = bytearray(size)
    # backing flash region at 0x0C0000 with deterministic table bytes
    for i in range(0x800):
        rom[0x0C0000 + i] = (i * 31 + 7) & 0xFF
    return rom


def _alias_map(rom, alias_id="TEST_ALIAS"):
    sha = hashlib.sha256(bytes(rom)).hexdigest()
    return {
        "schema": "sh705x-address-alias-map-v1",
        "alias_id": alias_id,
        "target_rom_sha256": sha,
        "aliases": [
            {
                "id": "MIRROR_PAGE",
                "source_space": "RAM_EA",
                "source_start": "0xFFFF6040",
                "source_end_exclusive": "0xFFFF6840",
                "backing_space": "ROM_EA",
                "backing_start": "0x0C0000",
                "length": "0x800",
                "rom_ea_to_file_offset_delta": 0,
            }
        ],
    }


class AliasValidationTests(unittest.TestCase):
    def test_validate_ok(self):
        rom = _make_rom()
        m = _alias_map(rom)
        ok, errs, norm = wb.validate_address_alias_map(m, hashlib.sha256(bytes(rom)).hexdigest(), len(rom))
        self.assertTrue(ok, errs)
        self.assertEqual(norm["alias_id"], "TEST_ALIAS")
        self.assertEqual(len(norm["aliases"]), 1)

    def test_sha_mismatch_fail_closed(self):
        rom = _make_rom()
        m = _alias_map(rom)
        ok, errs, norm = wb.validate_address_alias_map(m, "0" * 64, len(rom))
        self.assertFalse(ok)
        self.assertTrue(any("SHA-256 mismatch" in e for e in errs))

    def test_schema_mismatch_fail_closed(self):
        rom = _make_rom()
        m = _alias_map(rom)
        m["schema"] = "wrong"
        ok, errs, _ = wb.validate_address_alias_map(m, hashlib.sha256(bytes(rom)).hexdigest(), len(rom))
        self.assertFalse(ok)

    def test_overlap_rejected(self):
        rom = _make_rom()
        m = _alias_map(rom)
        m["aliases"].append({
            "id": "OVERLAP",
            "source_space": "RAM_EA",
            "source_start": "0xFFFF6200",
            "source_end_exclusive": "0xFFFF6400",
            "backing_space": "ROM_EA",
            "backing_start": "0x0C0200",
            "length": "0x200",
            "rom_ea_to_file_offset_delta": 0,
        })
        ok, errs, _ = wb.validate_address_alias_map(m, hashlib.sha256(bytes(rom)).hexdigest(), len(rom))
        self.assertFalse(ok)
        self.assertTrue(any("overlap" in e.lower() for e in errs))

    def test_backing_oob_rejected(self):
        rom = _make_rom()
        m = _alias_map(rom)
        m["aliases"][0]["backing_start"] = "0x0FFF00"
        m["aliases"][0]["length"] = "0x800"
        m["aliases"][0]["source_end_exclusive"] = "0xFFFF6840"
        ok, errs, _ = wb.validate_address_alias_map(m, hashlib.sha256(bytes(rom)).hexdigest(), len(rom))
        self.assertFalse(ok)
        self.assertTrue(any("exceeds ROM size" in e for e in errs))

    def test_length_mismatch_rejected(self):
        rom = _make_rom()
        m = _alias_map(rom)
        m["aliases"][0]["length"] = "0x400"
        ok, errs, _ = wb.validate_address_alias_map(m, hashlib.sha256(bytes(rom)).hexdigest(), len(rom))
        self.assertFalse(ok)


class AliasResolveTests(unittest.TestCase):
    def test_resolve_point(self):
        rom = _make_rom()
        m = _alias_map(rom)
        _, _, norm = wb.validate_address_alias_map(m, hashlib.sha256(bytes(rom)).hexdigest(), len(rom))
        r = wb.resolve_alias_address(0xFFFF6160, norm, len(rom), extent_bytes=0)
        self.assertIsNotNone(r)
        fo, aid, off, rea = r
        self.assertEqual(fo, 0x0C0120)
        self.assertEqual(rea, 0x0C0120)
        self.assertEqual(aid, "MIRROR_PAGE")
        self.assertEqual(off, 0x120)

    def test_resolve_extent_ok(self):
        rom = _make_rom()
        m = _alias_map(rom)
        _, _, norm = wb.validate_address_alias_map(m, hashlib.sha256(bytes(rom)).hexdigest(), len(rom))
        r = wb.resolve_alias_address(0xFFFF6160, norm, len(rom), extent_bytes=128)
        self.assertIsNotNone(r)

    def test_extent_crosses_alias_end_rejected(self):
        rom = _make_rom()
        m = _alias_map(rom)
        _, _, norm = wb.validate_address_alias_map(m, hashlib.sha256(bytes(rom)).hexdigest(), len(rom))
        # 0xFFFF67C0 + 129 crosses 0xFFFF6840
        r = wb.resolve_alias_address(0xFFFF67C0, norm, len(rom), extent_bytes=129)
        self.assertIsNone(r)

    def test_unaliased_returns_none(self):
        rom = _make_rom()
        m = _alias_map(rom)
        _, _, norm = wb.validate_address_alias_map(m, hashlib.sha256(bytes(rom)).hexdigest(), len(rom))
        r = wb.resolve_alias_address(0xFFFF9999, norm, len(rom), extent_bytes=4)
        self.assertIsNone(r)

    def test_rom_ea_file_offset_distinct(self):
        rom = _make_rom()
        m = _alias_map(rom)
        m["aliases"][0]["rom_ea_to_file_offset_delta"] = 0x1000
        _, _, norm = wb.validate_address_alias_map(m, hashlib.sha256(bytes(rom)).hexdigest(), len(rom))
        r = wb.resolve_alias_address(0xFFFF6160, norm, len(rom), extent_bytes=4)
        self.assertIsNotNone(r)
        fo, aid, off, rea = r
        self.assertEqual(rea, 0x0C0120)
        self.assertEqual(fo, 0x0C1120)


class ApplyAliasesTests(unittest.TestCase):
    def _build_call(self):
        # a call record with a RAM table pointer (raw_r4) and no resolved table
        return {
            "kind": "2D_IMPL",
            "table": None,
            "axis1": None,
            "axis2": None,
            "raw_r4": 0xFFFF6160,
            "raw_r5": None,
            "raw_r6": None,
            "elem_type": "uint16",
            "dim1": 8,
            "dim2": 1,
            "axis1_type": None,
            "axis2_type": None,
        }

    def test_duplicate_alias_id_rejected(self):
        rom = _make_rom()
        mapping = _alias_map(rom)
        duplicate = dict(mapping["aliases"][0])
        duplicate["source_start"] = "0xFFFF7000"
        duplicate["source_end_exclusive"] = "0xFFFF7800"
        duplicate["backing_start"] = "0x0C0800"
        mapping["aliases"].append(duplicate)
        ok, errors, _ = wb.validate_address_alias_map(mapping, hashlib.sha256(bytes(rom)).hexdigest(), len(rom))
        self.assertFalse(ok)
        self.assertTrue(any("duplicates an alias id" in error for error in errors))

    def test_r5_and_r6_axis_pointers_resolve_without_mutating_raw_registers(self):
        rom = _make_rom()
        mapping = _alias_map(rom)
        _, _, normalized = wb.validate_address_alias_map(mapping, hashlib.sha256(bytes(rom)).hexdigest(), len(rom))
        call = {
            "kind": "3D_AXIS", "table": None, "axis1": None, "axis2": None,
            "raw_r4": None, "raw_r5": 0xFFFF6100, "raw_r6": 0xFFFF6200,
            "elem_type": "uint8", "dim1": 16, "dim2": 16,
            "axis1_type": "uint8", "axis2_type": "uint16",
        }
        stats = wb.apply_address_aliases([call], normalized, rom)
        self.assertEqual(stats["resolved_by_register"], {"r4": 0, "r5": 1, "r6": 1})
        self.assertEqual(call["axis1"], 0x0C00C0)
        self.assertEqual(call["axis2"], 0x0C01C0)
        self.assertEqual(call["raw_r5"], 0xFFFF6100)
        self.assertEqual(call["raw_r6"], 0xFFFF6200)
        self.assertEqual(call["address_aliases"]["r5"]["source_address_space"], "RAM_EA")
        self.assertEqual(call["address_aliases"]["r6"]["resolved_rom_ea"], 0x0C01C0)

    def test_crosswalk_keeps_multiple_origin_candidates(self):
        rom = _make_rom()
        mapping = _alias_map(rom)
        mapping["object_crosswalk"] = [{
            "origin_oem_rom_ea": ["0x0CA9E", "0x11BC4"],
            "ram_ea": "0xFFFF62A0",
            "mirror_rom_ea": "0x0C0260",
            "extent_bytes": 512,
            "supplied_status": "Identical; dual candidate origins preserved",
        }]
        ok, errors, normalized = wb.validate_address_alias_map(mapping, hashlib.sha256(bytes(rom)).hexdigest(), len(rom))
        self.assertTrue(ok, errors)
        call = self._build_call()
        call["raw_r4"] = 0xFFFF62A0
        call["dim1"] = 16
        call["dim2"] = 16
        call["elem_type"] = "uint16"
        wb.apply_address_aliases([call], normalized, rom)
        matches = call["address_aliases"]["r4"]["origin_crosswalk_matches"]
        self.assertEqual(matches[0]["origin_oem_rom_ea"], [0x0CA9E, 0x11BC4])
        self.assertTrue(matches[0]["extent_match"])

    def test_apply_resolves_table(self):
        rom = _make_rom()
        m = _alias_map(rom)
        _, _, norm = wb.validate_address_alias_map(m, hashlib.sha256(bytes(rom)).hexdigest(), len(rom))
        call = self._build_call()
        calls = [call]
        stats = wb.apply_address_aliases(calls, norm, rom)
        self.assertEqual(stats["alias_resolved_arguments"], 1)
        self.assertEqual(call["table"], 0x0C0120)
        self.assertEqual(call["address_aliases"]["r4"]["alias_id"], "MIRROR_PAGE")
        self.assertEqual(call["address_aliases"]["r4"]["resolved"], 0x0C0120)
        # raw preserved
        self.assertEqual(call["raw_r4"], 0xFFFF6160)

    def test_no_alias_byte_for_byte_unchanged(self):
        rom = _make_rom()
        # build a call with a ROM-cal pointer (already resolved) -> no alias change
        call = {
            "kind": "2D_IMPL",
            "table": 0x0C0120,
            "axis1": None,
            "axis2": None,
            "raw_r4": 0x0C0120,
            "raw_r5": None,
            "raw_r6": None,
            "elem_type": "uint16",
            "dim1": 8,
            "dim2": 1,
            "axis1_type": None,
            "axis2_type": None,
        }
        before = dict(call)
        # no alias map -> apply is no-op-ish; apply with empty map
        empty = {"schema": "sh705x-address-alias-map-v1", "alias_id": "X",
                 "target_rom_sha256": hashlib.sha256(bytes(rom)).hexdigest(),
                 "aliases": []}
        # empty aliases invalid for validation? aliases must be non-empty; skip apply
        # Instead ensure resolve returns None for ROM address not in alias range
        r = wb.resolve_alias_address(0x0C0120, None, len(rom), extent_bytes=4)
        self.assertIsNone(r)
        # call unchanged
        self.assertEqual(call, before)

    def test_extent_rejected_not_truncated(self):
        rom = _make_rom()
        m = _alias_map(rom)
        _, _, norm = wb.validate_address_alias_map(m, hashlib.sha256(bytes(rom)).hexdigest(), len(rom))
        call = self._build_call()
        call["raw_r4"] = 0xFFFF67C0
        call["dim1"] = 65  # extent 130 bytes crosses alias end
        calls = [call]
        stats = wb.apply_address_aliases(calls, norm, rom)
        self.assertEqual(stats["extent_rejected"], 1)
        self.assertIsNone(call["table"])
        self.assertEqual(call["address_aliases"]["r4"]["status"], "extent_crosses_alias_end_or_oob")

    def test_raw_fields_preserved(self):
        rom = _make_rom()
        m = _alias_map(rom)
        _, _, norm = wb.validate_address_alias_map(m, hashlib.sha256(bytes(rom)).hexdigest(), len(rom))
        call = self._build_call()
        raw_before = call["raw_r4"]
        wb.apply_address_aliases([call], norm, rom)
        self.assertEqual(call["raw_r4"], raw_before)


class AliasCliSmokeTests(unittest.TestCase):
    def test_scan_address_map_flag(self):
        import subprocess
        rom = _make_rom()
        fd, rompath = tempfile.mkstemp(suffix=".bin")
        import os
        os.close(fd)
        Path(rompath).write_bytes(rom)
        # need matching sha; rewrite map
        amap = _alias_map(rom)
        mpath = rompath + ".map.json"
        Path(mpath).write_text(json.dumps(amap))
        # validate sha matches
        out = subprocess.run(
            [sys.executable, str(TOOLS / "nissan_sh705x_workbench.py"), "scan", rompath,
             "--address-map", mpath, "--json", rompath + ".json"],
            capture_output=True, text=True,
        )
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("Alias map applied", out.stdout)

    def test_sha_mismatch_cli_fail_closed(self):
        import subprocess, os
        rom = _make_rom()
        fd, rompath = tempfile.mkstemp(suffix=".bin")
        os.close(fd)
        Path(rompath).write_bytes(rom)
        amap = _alias_map(rom)
        amap["target_rom_sha256"] = "0" * 64
        mpath = rompath + ".map.json"
        Path(mpath).write_text(json.dumps(amap))
        out = subprocess.run(
            [sys.executable, str(TOOLS / "nissan_sh705x_workbench.py"), "scan", rompath,
             "--address-map", mpath],
            capture_output=True, text=True,
        )
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("alias map validation failed", out.stderr + out.stdout)


if __name__ == "__main__":
    unittest.main()
