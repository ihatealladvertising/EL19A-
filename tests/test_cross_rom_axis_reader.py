#!/usr/bin/env python3
"""Synthetic regression tests for lib/romtool/cross_rom_axis_reader.py,
lib/romtool/queue_triage.py, and tools/cross_rom_axis_reader.py.

Uses strictly synthetic SH-2 binaries, XMLs, TSVs, and ZIP archives (zero real ROMs).
"""

from __future__ import annotations

import csv
import hashlib
import json
import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from lib.romtool.cross_rom_axis_reader import (  # noqa: E402
    audit_xml_against_rom_profile,
    classify_monotonicity,
    compare_rom_profiles,
    decode_axis_vector,
    profile_rom_tables_and_readers,
)
from lib.romtool.queue_triage import (  # noqa: E402
    scan_and_dedup_against_image_index,
    triage_unmatched_queue,
)
from tools.cross_rom_axis_reader import main as cli_main  # noqa: E402


def _put_u16(buf: bytearray, pc: int, val: int) -> None:
    struct.pack_into(">H", buf, pc, val & 0xFFFF)


def _put_u32(buf: bytearray, pc: int, val: int) -> None:
    struct.pack_into(">I", buf, pc, val & 0xFFFFFFFF)


def _build_synth_rom(
    *,
    fid_tag: str = "1SYNTH01",
    tbl1_addr: int = 0x09000,
    tbl1_vals: tuple[int, ...] = (100, 200, 300, 400),
    ax1_addr: int = 0x09100,
    ax1_vals: bytes = bytes((10, 20, 30, 40)),
    tbl2_addr: int = 0x09200,
    tbl2_vals: tuple[int, ...] = (555, 555, 555, 555),  # uniform when 0x00 or 0xFF
    include_uniform_fill: bool = True,
    scalar_val: int = 0x1234,
) -> bytearray:
    """Build a valid synthetic 192 KiB SH7058-like binary with 2D_AXIS helper + scalar + RAM flow."""
    rom = bytearray([0xFF] * 0x30000)
    hdr = fid_tag.encode("ascii") + b"\x00\x00DATABASE\x00SH705822N"
    rom[0x08300 : 0x08300 + len(hdr)] = hdr
    _put_u32(rom, 0x00000, 0x00000400)
    _put_u32(rom, 0x00004, 0xFFFF7FFC)

    # Sub-search stub @ 0x20800
    _put_u16(rom, 0x20800, 0x000C)
    _put_u16(rom, 0x20802, 0x000B)

    # Pattern B 2D_AXIS helper @ 0x20000 (4 x uint16 + uint8 axis)
    for idx, w in enumerate([0x4F22, 0x2F46, 0x6053, 0x656C, 0xD702, 0x470B, 0xE403, 0x8560, 0x000B, 0x0009]):
        _put_u16(rom, 0x20000 + idx * 2, w)
    _put_u32(rom, 0x20014, 0x00020800)

    # Tables & axes in calibration band [0x08200 .. 0x20000)
    struct.pack_into(">4H", rom, tbl1_addr, *tbl1_vals)
    rom[ax1_addr : ax1_addr + len(ax1_vals)] = ax1_vals

    if include_uniform_fill:
        rom[tbl2_addr : tbl2_addr + 8] = bytes([0xAA] * 8)
    else:
        struct.pack_into(">4H", rom, tbl2_addr, *tbl2_vals)

    # Direct literal-pool scalar @ 0x09400
    _put_u16(rom, 0x09400, scalar_val)
    # Unreferenced calibration bytes @ 0x09500
    rom[0x09500:0x09504] = bytes((1, 2, 3, 4))

    # Caller 1 @ 0x21000: sets GBR=0xFFFF1000, reads GBR+8, calls 2D_AXIS on (tbl1, ax1), writes GBR+2, reads scalar @ 0x09400 + compares
    _put_u16(rom, 0x21000, 0x4F22)  # sts.l pr, @-r15
    _put_u16(rom, 0x21002, 0xD009)  # mov.l @(pool_gbr), r0 -> 0x21028
    _put_u16(rom, 0x21004, 0x401E)  # ldc r0, gbr
    _put_u16(rom, 0x21006, 0xC504)  # mov.w @(8, gbr), r0 (reads 0xFFFF1008)
    _put_u16(rom, 0x21008, 0xD408)  # mov.l @(pool_tbl1), r4 -> 0x2102C
    _put_u16(rom, 0x2100A, 0xD509)  # mov.l @(pool_ax1), r5 -> 0x21030
    _put_u16(rom, 0x2100C, 0xD709)  # mov.l @(pool_hlp), r7 -> 0x21034
    _put_u16(rom, 0x2100E, 0x470B)  # jsr @r7  (call_pc=0x2100E)
    _put_u16(rom, 0x21010, 0x0009)  # nop
    _put_u16(rom, 0x21012, 0xC002)  # mov.b r0, @(2, gbr) -> writes 0xFFFF1002
    _put_u16(rom, 0x21014, 0xD108)  # mov.l @(pool_sc), r1 -> 0x21038
    _put_u16(rom, 0x21016, 0x6211)  # mov.w @r1, r2
    _put_u16(rom, 0x21018, 0x3206)  # cmp/hi r0, r2
    _put_u16(rom, 0x2101A, 0x000B)  # rts
    _put_u16(rom, 0x2101C, 0x0009)  # nop
    _put_u32(rom, 0x21028, 0xFFFF1000)
    _put_u32(rom, 0x2102C, tbl1_addr)
    _put_u32(rom, 0x21030, ax1_addr)
    _put_u32(rom, 0x21034, 0x00020000)
    _put_u32(rom, 0x21038, 0x00009400)

    # Caller 2 @ 0x21100: calls 2D_AXIS on (tbl2, ax1)
    _put_u16(rom, 0x21100, 0x4F22)
    _put_u16(rom, 0x21102, 0xD406)  # -> 0x2111C
    _put_u16(rom, 0x21104, 0xD506)  # -> 0x21120
    _put_u16(rom, 0x21106, 0xD707)  # -> 0x21124
    _put_u16(rom, 0x21108, 0x470B)  # jsr @r7
    _put_u16(rom, 0x2110A, 0x0009)
    _put_u16(rom, 0x2110C, 0x000B)
    _put_u16(rom, 0x2110E, 0x0009)
    _put_u32(rom, 0x2111C, tbl2_addr)
    _put_u32(rom, 0x21120, ax1_addr)
    _put_u32(rom, 0x21124, 0x00020000)
    return rom


def _write_tsv(path: Path, fieldnames: list[str], rows: list[list[str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(fieldnames)
        w.writerows(rows)


class CrossRomAxisReaderTests(unittest.TestCase):
    def test_decode_axis_vector_and_monotonicity(self):
        rom = bytes([0] * 0x100) + bytes([10, 20, 30, 40]) + struct.pack(">4h", -200, -100, 0, 100) + bytes([0xAA] * 8)
        v_u8 = decode_axis_vector(rom, 0x100, 4, "uint8")
        self.assertIsNotNone(v_u8)
        self.assertEqual(v_u8["values"], [10, 20, 30, 40])
        self.assertEqual(v_u8["monotonicity"], "strictly_increasing")
        self.assertFalse(v_u8["is_uniform_constant_byte"])

        v_s16 = decode_axis_vector(rom, 0x104, 4, "int16")
        self.assertEqual(v_s16["values"], [-200, -100, 0, 100])
        self.assertEqual(v_s16["min_value"], -200)
        self.assertEqual(v_s16["max_value"], 100)
        self.assertEqual(classify_monotonicity([40, 30, 30, 10]), "non_increasing")

        v_uni = decode_axis_vector(rom, 0x10C, 8, "uint8")
        self.assertTrue(v_uni["is_uniform_constant_byte"])
        self.assertEqual(v_uni["constant_byte_value"], "aa")
        self.assertEqual(v_uni["monotonicity"], "constant")

    def test_profile_and_cross_rom_axis_reader_strata(self):
        rom_a = bytes(_build_synth_rom(fid_tag="1SYNTH01"))
        # ROM B: identical axis @ shifted addr 0x09120, tuned table @ same addr 0x09000!
        rom_b = bytes(_build_synth_rom(
            fid_tag="1SYNTH02",
            tbl1_vals=(105, 210, 315, 420),
            ax1_addr=0x09120,
            ax1_vals=bytes((10, 20, 30, 40)),
        ))
        # ROM C: exact relocated table @ 0x09040 with changed axis values!
        rom_c = bytes(_build_synth_rom(
            fid_tag="1SYNTH03",
            tbl1_addr=0x09040,
            tbl1_vals=(100, 200, 300, 400),
            ax1_vals=bytes((15, 25, 35, 45)),
        ))

        pa = profile_rom_tables_and_readers(rom_a, rom_label="ROM_A", index_dir=None)
        pb = profile_rom_tables_and_readers(rom_b, rom_label="ROM_B", index_dir=None)
        pc = profile_rom_tables_and_readers(rom_c, rom_label="ROM_C", index_dir=None)

        self.assertEqual(pa["summary"]["nonuniform_table_count"], 1)
        self.assertEqual(pa["summary"]["uniform_table_count"], 1)
        t_a = [t for t in pa["tables"] if t["table"] == 0x09000][0]
        self.assertEqual(t_a["axis1"]["values"], [10, 20, 30, 40])
        self.assertIn("0xFFFF1008", t_a["query_ram_addrs_hex"])
        self.assertIn("0xFFFF1002", t_a["dest_ram_addrs_hex"])
        self.assertFalse(pa["semantic_equivalence_asserted"])

        cmp_ab = compare_rom_profiles([pa, pb], include_uniform=False)
        pw_ab = cmp_ab["pairwise_comparisons"][0]
        self.assertFalse(cmp_ab["semantic_equivalence_asserted"])
        self.assertEqual(pw_ab["summary"]["uniform_filtered_a"], 1)
        self.assertEqual(pw_ab["summary"]["strata_counts"].get("tuned_table_identical_axes_same_addr"), 1)
        self.assertEqual(pw_ab["summary"]["shared_nonuniform_axis_vectors"], 1)
        self.assertEqual(pw_ab["summary"]["shared_nonuniform_axis_relocated"], 1)
        row_ab = pw_ab["table_pairs"][0]
        self.assertEqual(row_ab["axis1_status"], "exact_axis_payload_relocated")
        self.assertTrue(row_ab["code_shape_match"])
        self.assertTrue(row_ab["exact_query_ram_set_match"])
        self.assertTrue(row_ab["exact_dest_ram_set_match"])

        cmp_ac = compare_rom_profiles([pa, pc], include_uniform=False)
        pw_ac = cmp_ac["pairwise_comparisons"][0]
        self.assertEqual(pw_ac["summary"]["strata_counts"].get("exact_table_relocated_axes_changed"), 1)
        self.assertEqual(pw_ac["table_pairs"][0]["axis1_status"], "axis_breakpoints_changed_same_shape")

    def test_xml_audit_covers_helper_direct_scalar_slice_and_unreferenced(self):
        rom = bytes(_build_synth_rom(fid_tag="1SYNTH01"))
        xml_txt = "\n".join([
            "<roms>",
            "  <rom>",
            "    <table name='HelperTable' type='2D' storageaddress='0x09000' storagetype='uint16' sizex='4'>",
            "      <table type='X Axis' storageaddress='0x09100' storagetype='uint8' sizex='4'/>",
            "    </table>",
            "    <table name='DirectScalar' type='1D' storageaddress='0x09400' storagetype='uint16' sizex='1'/>",
            "    <table name='InsideHelperSlice' type='1D' storageaddress='0x09002' storagetype='uint16' sizex='1'/>",
            "    <table name='UnreferencedBytes' type='1D' storageaddress='0x09500' storagetype='uint8' sizex='4'/>",
            "  </rom>",
            "</roms>",
        ])
        audit = audit_xml_against_rom_profile(xml_txt, rom, rom_label="SYNTH_ROM", index_dir=None)
        by_addr = {o["address_hex"]: o for o in audit["xml_objects"]}
        self.assertEqual(by_addr["0x09000"]["binary_status"], "helper_lookup_confirmed")
        self.assertEqual(by_addr["0x09000"]["binary_evidence"]["axis1_hex"], "0x09100")
        self.assertEqual(by_addr["0x09400"]["binary_status"], "direct_literal_pool_reader_confirmed")
        self.assertEqual(by_addr["0x09400"]["binary_evidence"]["usage_class"], "scalar_compare")
        self.assertEqual(by_addr["0x09002"]["binary_status"], "inside_helper_table_span")
        self.assertEqual(by_addr["0x09500"]["binary_status"], "no_binary_reader_found")
        self.assertFalse(audit["semantic_equivalence_asserted"])

    def test_queue_triage_and_decoded_sha_dedup_and_cli(self):
        rom_a = bytes(_build_synth_rom(fid_tag="1SYNTH01"))
        rom_b = bytes(_build_synth_rom(fid_tag="1SYNTH02", tbl1_vals=(1, 2, 3, 4)))
        sha_a = hashlib.sha256(rom_a).hexdigest().lower()

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            idx_tsv = root / "nissan_rom_image_index.tsv"
            _write_tsv(
                idx_tsv,
                ["image_id", "decoded_rom_sha256", "cpu_tags", "fid_values", "loader_values", "observed_rom_codes", "source_paths"],
                [
                    ["IMG1", sha_a, "SH705828N", "1SYNTH01", "LOADER80", "5LJ0A", "archive/237105LJ0A.bin"],
                    ["IMG2", "b" * 64, "SH705513N", "1OTHER00", "", "", "archive/23710ZZ000.bin"],
                ],
            )
            unmatched_tsv = root / "UNMATCHED.tsv"
            _write_tsv(
                unmatched_tsv,
                [
                    "rank", "part_number", "suffix", "distinct_decoded_rom_hash_count",
                    "full_geometry_image_count", "full_geometry_table_observation_count",
                    "external_claim_count", "image_ids", "decoded_rom_sha256_values",
                ],
                [
                    ["1", "23710NOCALL", "NOCALL", "1", "0", "0", "0", "IMG_NONE", "c" * 64],
                    ["89", "237105LJ0A", "5LJ0A", "1", "1", "421", "0", "IMG1", sha_a],
                    ["95", "23710ZZ000", "ZZ000", "1", "1", "200", "1", "IMG2", "b" * 64],
                ],
            )
            triage = triage_unmatched_queue(
                unmatched_tsv=unmatched_tsv,
                image_index_tsv=idx_tsv,
                require_full_geometry=True,
                zero_claims_only=True,
                cpu_filter="SH7058",
            )
            self.assertEqual(triage["summary"]["selected_count"], 1)
            self.assertEqual(triage["targets"][0]["part_number"], "237105LJ0A")
            self.assertEqual(triage["targets"][0]["fid_values"], ["1SYNTH01"])

            rom_a_path = root / "known.bin"
            rom_a_path.write_bytes(rom_a)
            zip_path = root / "pack.zip"
            with zipfile.ZipFile(zip_path, "w") as zf:
                zf.writestr("dup_a.bin", rom_a)
                zf.writestr("brand_new.bin", rom_b)
                zf.writestr("bad.dat", b"not a valid consult dat payload")

            dedup = scan_and_dedup_against_image_index([rom_a_path, zip_path], image_index_tsv=idx_tsv)
            self.assertEqual(dedup["summary"]["already_indexed"], 2)
            self.assertEqual(dedup["summary"]["new_unindexed"], 1)
            self.assertEqual(dedup["summary"]["load_rejected"], 1)

            cmp_out = root / "cmp.json"
            rc = cli_main([
                "compare",
                "--rom", str(rom_a_path),
                "--rom", f"{zip_path}!brand_new.bin",
                "--no-index",
                "--out", str(cmp_out),
            ])
            self.assertEqual(rc, 0)
            cmp_doc = json.loads(cmp_out.read_text(encoding="utf-8"))
            self.assertEqual(len(cmp_doc["pairwise_comparisons"]), 1)


if __name__ == "__main__":
    unittest.main()
