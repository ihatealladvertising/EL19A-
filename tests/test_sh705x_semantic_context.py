#!/usr/bin/env python3
"""Synthetic unit tests for tools/sh705x_semantic_context.py (no external ROMs)."""

from __future__ import annotations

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

from tools.sh705x_semantic_context import (  # noqa: E402
    build_semantic_context_report,
    classify_cal_scalar_candidates,
    detect_ram_snapshot_aliases,
    extract_binary_function_contexts,
    join_index_semantics,
    load_axis_query_register,
    attach_axis_query_register,
    merge_pinned_snapshot_alias_map,
    load_index_semantic_tables,
    main as cli_main,
    trace_lookup_call_contexts,
)


def _make_blank_rom(size: int = 0x30000) -> bytearray:
    return bytearray(b"\xFF" * size)


def _put_u16(buf: bytearray, pc: int, word: int) -> None:
    struct.pack_into(">H", buf, pc, word & 0xFFFF)


def _put_u32(buf: bytearray, pc: int, val: int) -> None:
    struct.pack_into(">I", buf, pc, val & 0xFFFFFFFF)


class SemanticContextTests(unittest.TestCase):
    def _build_synthetic_rom(self, *, relocated_pool: bool = False) -> bytearray:
        """Construct a small deterministic SH-2 ROM exercising GBR, RAM flow, pools, and scalars."""
        rom = _make_blank_rom(0x30000)

        # Calibration area constants (>= 0x08200)
        rom[0x09000] = 0x2A  # scalar_bitmask target
        _put_u16(rom, 0x09020, 0x0BB8)  # scalar_compare target (3000)
        _put_u16(rom, 0x09040, 0x0100)  # scalar_arith target
        rom[0x09060:0x09064] = b"\x10\x20\x30\x40"  # unhelpered_array target
        _put_u32(rom, 0x09080, 0x12345678)  # pointer_or_deferred target

        # Helper stub at 0x02000 (referenced by bsr/jsr calls in tests)
        _put_u16(rom, 0x02000, 0x000B)  # rts
        _put_u16(rom, 0x02002, 0x0009)  # nop

        # Function A at 0x20000 (inside default scan_start >= 0x20000 when helpers={}):
        # 20000: 4F22  sts.l pr, @-r15
        # 20002: D009  mov.l @(pool_gbr), r0 -> 0xFFFF1000
        # 20004: 401E  ldc r0, gbr
        # 20006: C504  mov.w @(8, gbr), r0 -> reads 0xFFFF1008
        # 20008: D808  mov.l @(pool_ram), r8 -> 0xFFFF2000 (callee-saved across jsr)
        # 2000A: 7804  add #4, r8 -> 0xFFFF2004
        # 2000C: 6282  mov.l @r8, r2 -> reads 0xFFFF2004
        # 2000E: 4208  shll2 r2 (pre-call transform)
        # 20010: D307  mov.l @(pool_helper), r3 -> 0x00002000
        # 20012: 430B  jsr @r3  <-- lookup call site at 0x20012
        # 20014: 0009  nop
        # 20016: 6403  mov r0, r4 (post-call r0 copy -> r0_tainted=True)
        # 20018: C002  mov.b r0, @(2, gbr) -> writes 0xFFFF1002 (r0_tainted=True)
        # 2001A: 1841  mov.l r4, @(4, r8) -> writes 0xFFFF2008 (r0_tainted=True)
        # 2001C: BFF0  bsr -32 (clears r0_tainted)
        # 2001E: 0009  nop
        # 20020: C003  mov.b r0, @(3, gbr) -> writes 0xFFFF1003 (r0_tainted=False)
        # 20022: 000B  rts
        # 20024: 0009  nop
        # 20026: 0009  nop (align to 4 bytes before 0x20028 literal pool)
        pool_base = 0x20028
        if not relocated_pool:
            # 0x20028=GBR, 0x2002C=RAM, 0x20030=helper
            disp_gbr, disp_ram, disp_hlp = 9, 8, 7
            _put_u32(rom, pool_base + 0x00, 0xFFFF1000)
            _put_u32(rom, pool_base + 0x04, 0xFFFF2000)
            _put_u32(rom, pool_base + 0x08, 0x00002000)
        else:
            # Rotated literal-pool layout: helper=0x20028, GBR=0x2002C, RAM=0x20030
            disp_gbr, disp_ram, disp_hlp = 10, 9, 5
            _put_u32(rom, pool_base + 0x00, 0x00002000)
            _put_u32(rom, pool_base + 0x04, 0xFFFF1000)
            _put_u32(rom, pool_base + 0x08, 0xFFFF2000)
        # Fake 0x9xxx/0xDxxx data word in literal pool
        _put_u32(rom, pool_base + 0x0C, 0x91009200)

        words_a = [
            (0x20000, 0x4F22),
            (0x20002, 0xD000 + disp_gbr),
            (0x20004, 0x401E),
            (0x20006, 0xC504),
            (0x20008, 0xD800 + disp_ram),
            (0x2000A, 0x7804),
            (0x2000C, 0x6282),
            (0x2000E, 0x4208),
            (0x20010, 0xD300 + disp_hlp),
            (0x20012, 0x430B),
            (0x20014, 0x0009),
            (0x20016, 0x6403),
            (0x20018, 0xC002),
            (0x2001A, 0x1841),
            (0x2001C, 0xBFF0),
            (0x2001E, 0x0009),
            (0x20020, 0xC003),
            (0x20022, 0x000B),
            (0x20024, 0x0009),
            (0x20026, 0x0009),
        ]
        for pc, w in words_a:
            _put_u16(rom, pc, w)

        # Function B at 0x20100: exercises scalar classifications + mov.w pool filtering
        _put_u16(rom, 0x20100, 0x4F22)
        # Load 0x09000 -> byte deref -> tst #0x04, r0 (scalar_bitmask)
        _put_u16(rom, 0x20102, 0xD20F)  # @(0x20140) -> 0x09000
        _put_u16(rom, 0x20104, 0x6020)  # mov.b @r2, r0
        _put_u16(rom, 0x20106, 0xC804)  # tst #4, r0
        # Load 0x09020 -> word deref -> cmp/hs r3, r0 (scalar_compare)
        _put_u16(rom, 0x20108, 0xD40E)  # @(0x20144) -> 0x09020
        _put_u16(rom, 0x2010A, 0x6041)  # mov.w @r4, r0
        _put_u16(rom, 0x2010C, 0x3032)  # cmp/hs r3, r0
        # Load 0x09040 -> word deref -> extu.w + mulu.w (scalar_arith)
        _put_u16(rom, 0x2010E, 0xD50E)  # @(0x20148) -> 0x09040
        _put_u16(rom, 0x20110, 0x6651)  # mov.w @r5, r6
        _put_u16(rom, 0x20112, 0x666D)  # extu.w r6, r6
        _put_u16(rom, 0x20114, 0x267E)  # mulu.w r7, r6
        # Load 0x09060 -> indexed @(r0, Rm) (unhelpered_array)
        _put_u16(rom, 0x20116, 0xD80D)  # @(0x2014C) -> 0x09060
        _put_u16(rom, 0x20118, 0x098C)  # mov.b @(r0, r8), r9
        # Load 0x09080 without dereference before clobber (pointer_or_deferred)
        _put_u16(rom, 0x2011A, 0xD90D)  # @(0x20150) -> 0x09080
        _put_u16(rom, 0x2011C, 0xE901)  # mov #1, r9 (clobbers r9)
        # Immediate mov.w constant (should be filtered as mov_w_immediate_constant)
        _put_u16(rom, 0x2011E, 0x9A18)  # @(0x20152) -> 0x1234
        _put_u16(rom, 0x20120, 0x7A01)  # add #1, r10 (not dereferenced)
        # Below min_cal_addr immediate pointer without deref (0x01234)
        _put_u16(rom, 0x20122, 0xD80C)  # @(0x20154) -> 0x00001234
        _put_u16(rom, 0x20124, 0xE800)  # clobber r8
        _put_u16(rom, 0x20126, 0x000B)  # rts
        _put_u16(rom, 0x20128, 0x0009)  # nop

        _put_u32(rom, 0x20140, 0x00009000)
        _put_u32(rom, 0x20144, 0x00009020)
        _put_u32(rom, 0x20148, 0x00009040)
        _put_u32(rom, 0x2014C, 0x00009060)
        _put_u32(rom, 0x20150, 0x00009080)
        _put_u16(rom, 0x20152, 0x1234)
        _put_u32(rom, 0x20154, 0x00001234)

        return rom

    def test_function_contexts_pool_exclusion_gbr_and_invariant_shape(self) -> None:
        rom1 = bytes(self._build_synthetic_rom(relocated_pool=False))
        rom2 = bytes(self._build_synthetic_rom(relocated_pool=True))

        ctxs1, pools1 = extract_binary_function_contexts(rom1, scan_start=0x20000, helpers={})
        ctxs2, _ = extract_binary_function_contexts(rom2, scan_start=0x20000, helpers={})

        self.assertIn(0x20000, ctxs1)
        self.assertIn(0x20100, ctxs1)
        fc_a = ctxs1[0x20000]
        self.assertEqual(fc_a["gbr_bases"], [0xFFFF1000])
        self.assertEqual(fc_a["unique_ram_reads"], [0xFFFF1008, 0xFFFF2004])
        self.assertEqual(fc_a["unique_ram_writes"], [0xFFFF1002, 0xFFFF1003, 0xFFFF2008])

        # Literal pool PCs marked & excluded from instruction count
        self.assertIn(0x20028, pools1)
        self.assertIn(0x2002C, pools1)
        self.assertIn(0x20140, pools1)
        self.assertIn(0x20152, pools1)

        # Normalized code shape is identical even when PC-relative pool offsets move
        self.assertEqual(fc_a["code_shape_sha256"], ctxs2[0x20000]["code_shape_sha256"])

    def test_lookup_call_trace_and_r0_taint_barrier(self) -> None:
        rom = bytes(self._build_synthetic_rom())
        ctxs, pools = extract_binary_function_contexts(rom, scan_start=0x20000, helpers={})
        calls = [
            {
                "call_pc": 0x20012,
                "helper": 0x02000,
                "kind": "2D",
                "table": 0x09020,
                "axis1": 0x09000,
                "axis2": None,
                "dim1": 4,
                "dim2": None,
                "elem_type": "uint8",
            }
        ]
        traced = trace_lookup_call_contexts(rom, calls, ctxs, pool_pcs=pools)
        self.assertEqual(len(traced), 1)
        row = traced[0]
        self.assertEqual(row["evidence_class"], "binary_static_flow")
        self.assertFalse(row["is_target_proof"])
        self.assertEqual([r["ram_hex"] for r in row["pre_call_ram_reads"]], ["0xFFFF1008", "0xFFFF2004"])
        self.assertTrue(any(t["op"] == "shll2" for t in row["pre_call_transforms"]))
        # First two writes are tainted by r0/r4; third write after bsr barrier is not reached
        writes = {w["ram_hex"]: w["r0_tainted"] for w in row["post_call_ram_writes"]}
        self.assertEqual(writes["0xFFFF1002"], True)
        self.assertEqual(writes["0xFFFF2008"], True)
        self.assertNotIn("0xFFFF1003", writes)

    def test_scalar_classification_and_pool_noise_filtering(self) -> None:
        rom = bytes(self._build_synthetic_rom())
        ctxs, pools = extract_binary_function_contexts(rom, scan_start=0x20000, helpers={})
        raw_scalars = [
            {"address": 0x09000, "load_forms": ["mov.l"], "deref_hints": ["uint8"], "ref_pcs": [0x20102]},
            {"address": 0x09020, "load_forms": ["mov.l"], "deref_hints": ["uint16"], "ref_pcs": [0x20108]},
            {"address": 0x09040, "load_forms": ["mov.l"], "deref_hints": ["uint16"], "ref_pcs": [0x2010E]},
            {"address": 0x09060, "load_forms": ["mov.l"], "deref_hints": [], "ref_pcs": [0x20116]},
            {"address": 0x09080, "load_forms": ["mov.l"], "deref_hints": [], "ref_pcs": [0x2011A]},
            {"address": 0x01234, "load_forms": ["mov.w"], "deref_hints": [], "ref_pcs": [0x2011E]},
            {"address": 0x01235, "load_forms": ["mov.l"], "deref_hints": [], "ref_pcs": [0x20122]},
            # Simulated false decode inside literal pool 0x20140
            {"address": 0x09999, "load_forms": ["mov.l"], "deref_hints": ["uint8"], "ref_pcs": [0x20140]},
        ]
        res = classify_cal_scalar_candidates(
            rom,
            helpers={},
            calls=[],
            func_contexts=ctxs,
            pool_pcs=pools,
            raw_scalars=raw_scalars,
        )
        self.assertEqual(res["filtered_counts"].get("inside_literal_pool"), 1)
        self.assertEqual(res["filtered_counts"].get("mov_w_immediate_constant"), 1)
        self.assertEqual(res["filtered_counts"].get("below_min_cal_addr"), 1)
        by_addr = {s["address"]: s for s in res["scalars"]}
        self.assertEqual(by_addr[0x09000]["usage_class"], "scalar_bitmask")
        self.assertEqual(by_addr[0x09020]["usage_class"], "scalar_compare")
        self.assertEqual(by_addr[0x09040]["usage_class"], "scalar_arith")
        self.assertEqual(by_addr[0x09060]["usage_class"], "unhelpered_array")
        self.assertEqual(by_addr[0x09080]["usage_class"], "pointer_or_deferred")

    def test_index_hash_validation_and_joins(self) -> None:
        rom = bytes(self._build_synthetic_rom())
        rom_sha = hashlib.sha256(rom).hexdigest().lower()

        mismatch = load_index_semantic_tables(rom, index_dir=Path("INDEX"), expected_rom_sha256="0" * 64)
        self.assertEqual(mismatch["status"], "unavailable")
        self.assertEqual(mismatch["reason"], "rom_hash_mismatch")

        with tempfile.TemporaryDirectory() as tmp:
            idx_dir = Path(tmp)
            (idx_dir / "obd_mode01_pid_map.tsv").write_text(
                "pid_hex\tsae_name\tunit\tsae_formula\tkline_ram_sources\tcan_ram_sources\trom_constants\n"
                "0x0C\tEngine speed\trpm\t(A*256+B)/4\t0xFFFF1008\t0xFFFF1008\t0x09020\n",
                encoding="utf-8",
            )
            (idx_dir / "consult_mode22_pid_map.tsv").write_text(
                "cid_hex\tmode01_cross_match\thandler_format\tptr1_space\tptr1_addr\tptr2_addr\n"
                "0x1100\t0x0C\tWORD\tRAM\t0xFFFF2008\t\n",
                encoding="utf-8",
            )
            (idx_dir / "dtc_198_and_writers.tsv").write_text(
                "pcode\taccess_kind\tvia\ttarget_ram\tfunction\n"
                "P0101\twrite\tldr\t0xFFFF1002\tsub_20000\n",
                encoding="utf-8",
            )
            (idx_dir / "sh7058_mmio_census.tsv").write_text(
                "mmio_addr\tida_symbol\tsubsystem\tsample_sites\n"
                "0xFFFFE400\tAT0_CR\tATU\tsub_20000@0x20020\n",
                encoding="utf-8",
            )
            (idx_dir / "function_gbr_map.tsv").write_text(
                "function\tgbr_base\tspace\tpc\n"
                "sub_20000\t0xFFFF1000\tRAM\t0x20004\n",
                encoding="utf-8",
            )

            tables = load_index_semantic_tables(rom, index_dir=idx_dir, expected_rom_sha256=rom_sha)
            self.assertEqual(tables["status"], "available")
            joined = join_index_semantics(
                index_tables=tables,
                ram_reads=[0xFFFF1008],
                ram_writes=[0xFFFF1002, 0xFFFF2008],
                func_ea=0x20000,
                rom_ea=0x09020,
            )
            self.assertEqual(joined["evidence_class"], "index_pid_join")
            self.assertFalse(joined["is_target_proof"])
            self.assertEqual(joined["query_obd_pids"][0]["pid_hex"], "0x0C")
            self.assertEqual(joined["dest_consult_cids"][0]["cid_hex"], "0x1100")
            self.assertEqual(joined["function_dtcs"][0]["pcode"], "P0101")
            self.assertEqual(joined["function_mmios"][0]["symbol"], "AT0_CR")
            self.assertEqual(joined["rom_obd_consts"][0]["pid_hex"], "0x0C")

    def test_end_to_end_report_and_cli_zip_determinism(self) -> None:
        rom = bytes(self._build_synthetic_rom())
        report_a = build_semantic_context_report(rom, rom_label="synth_a.bin", index_dir=None)
        report_b = build_semantic_context_report(rom, rom_label="synth_a.bin", index_dir=None)
        self.assertEqual(report_a, report_b)
        self.assertEqual(report_a["schema"], "sh705x-semantic-context-v1")
        self.assertEqual(report_a["index_adapter"]["status"], "unavailable")
        self.assertGreaterEqual(report_a["summary"]["function_count"], 2)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            zip_path = tmp_dir / "synth.zip"
            out_path = tmp_dir / "out.json"
            with zipfile.ZipFile(zip_path, "w") as zf:
                zf.writestr("synth.bin", rom)
            rc = cli_main(["--rom", str(zip_path), "--out", str(out_path), "--no-index"])
            self.assertEqual(rc, 0)
            loaded = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual(loaded["schema"], "sh705x-semantic-context-v1")
            self.assertGreaterEqual(loaded["summary"]["function_count"], 2)

    def test_ram_snapshot_aliases_and_obd_propagation(self) -> None:
        rom = bytearray(_make_blank_rom(0x30000))
        # Helper at 0x02100: bytewise memcpy pattern (@r2+ -> @r1)
        # mov.b @r2+, r0 (0x6024); mov.b r0, @r1 (0x2100); rts (0x000B); nop (0x0009)
        for off, word in enumerate((0x6024, 0x2100, 0x000B, 0x0009)):
            _put_u16(rom, 0x02100 + off * 2, word)

        # Fake dispatch table at 0x02200 (not a RAM copy helper)
        _put_u16(rom, 0x02200, 0x000B)
        _put_u16(rom, 0x02202, 0x0009)

        # Function S at 0x20200:
        # 20200: 4F22  sts.l pr, @-r15
        # 20202: D00A  mov.l @(0x2022C), r0 -> 0xFFFF1000 (GBR)
        # 20204: 401E  ldc r0, gbr
        # 20206: C408  mov.b @(8, gbr), r0 -> reads 0xFFFF1008
        # 20208: C030  mov.b r0, @(0x30, gbr) -> scalar mirror 0xFFFF1008 -> 0xFFFF1030
        # 2020A: D209  mov.l @(0x20230), r2 -> 0xFFFF1008 (src)
        # 2020C: D109  mov.l @(0x20234), r1 -> 0xFFFF1020 (dst)
        # 2020E: D30A  mov.l @(0x20238), r3 -> 0x00002100 (memcpy helper)
        # 20210: 430B  jsr @r3
        # 20212: E004  mov #4, r0  (delay slot sets length=4 BEFORE call!)
        # 20214: 000B  rts
        # 20216: 0009  nop
        snap_words = [
            (0x20200, 0x4F22),
            (0x20202, 0xD00A),
            (0x20204, 0x401E),
            (0x20206, 0xC408),
            (0x20208, 0xC030),
            (0x2020A, 0xD209),
            (0x2020C, 0xD109),
            (0x2020E, 0xD30A),
            (0x20210, 0x430B),
            (0x20212, 0xE004),
            (0x20214, 0x000B),
            (0x20216, 0x0009),
        ]
        for pc, word in snap_words:
            _put_u16(rom, pc, word)
        _put_u32(rom, 0x2022C, 0xFFFF1000)
        _put_u32(rom, 0x20230, 0xFFFF1008)
        _put_u32(rom, 0x20234, 0xFFFF1020)
        _put_u32(rom, 0x20238, 0x00002100)

        # Lookup function L at 0x20300 reading snapshot destination 0xFFFF1020
        # 20300: 4F22  sts.l pr, @-r15
        # 20302: D005  mov.l @(0x20318), r0 -> 0xFFFF1000 (GBR)
        # 20304: 401E  ldc r0, gbr
        # 20306: C510  mov.w @(0x20, gbr), r0 -> reads 0xFFFF1020
        # 20308: D304  mov.l @(0x2031C), r3 -> 0x00002200 (lookup helper)
        # 2030A: 430B  jsr @r3  <-- call site 0x2030A
        # 2030C: 0009  nop
        # 2030E: 000B  rts
        # 20310: 0009  nop
        for pc, word in (
            (0x20300, 0x4F22),
            (0x20302, 0xD005),
            (0x20304, 0x401E),
            (0x20306, 0xC510),
            (0x20308, 0xD304),
            (0x2030A, 0x430B),
            (0x2030C, 0x0009),
            (0x2030E, 0x000B),
            (0x20310, 0x0009),
        ):
            _put_u16(rom, pc, word)
        _put_u32(rom, 0x20318, 0xFFFF1000)
        _put_u32(rom, 0x2031C, 0x00002200)

        rom_bytes = bytes(rom)
        rom_sha = hashlib.sha256(rom_bytes).hexdigest().lower()
        ctxs, pools = extract_binary_function_contexts(rom_bytes, scan_start=0x20000, helpers={})
        aliases = detect_ram_snapshot_aliases(rom_bytes, ctxs, pool_pcs=pools)

        self.assertEqual(len(aliases["block_copies"]), 1)
        bc = aliases["block_copies"][0]
        self.assertEqual(bc["src_ea"], 0xFFFF1008)
        self.assertEqual(bc["dst_ea"], 0xFFFF1020)
        self.assertEqual(bc["length_bytes"], 4)
        self.assertTrue(any(sc["src_ea"] == 0xFFFF1008 and sc["dst_ea"] == 0xFFFF1030 for sc in aliases["scalar_copies"]))

        with tempfile.TemporaryDirectory() as tmp:
            idx_dir = Path(tmp)
            (idx_dir / "obd_mode01_pid_map.tsv").write_text(
                "pid_hex\tsae_name\tunit\tsae_formula\tkline_ram_sources\tcan_ram_sources\trom_constants\n"
                "0x0C\tEngine speed\trpm\t(A*256+B)/4\t0xFFFF1008\t0xFFFF1008\t\n",
                encoding="utf-8",
            )
            idx_tables = load_index_semantic_tables(rom_bytes, index_dir=idx_dir, expected_rom_sha256=rom_sha)
            traced = trace_lookup_call_contexts(
                rom_bytes,
                [{
                    "call_pc": 0x2030A,
                    "helper": 0x02200,
                    "kind": "2D",
                    "table": 0x09020,
                    "axis1": 0x09000,
                    "axis2": None,
                    "dim1": 4,
                    "dim2": None,
                    "elem_type": "uint8",
                }],
                ctxs,
                pool_pcs=pools,
                index_tables=idx_tables,
                ram_snapshot_aliases=aliases,
            )
            joined = traced[0]["index_joins"]
            self.assertFalse(joined["is_target_proof"])
            self.assertEqual(joined["query_obd_pids"][0]["pid_hex"], "0x0C")
            self.assertEqual(joined["query_obd_pids"][0]["via_snapshot_alias"], "0xFFFF1020<-0xFFFF1008")
            self.assertTrue(joined["snapshot_alias_links"])


    def test_pinned_snapshot_alias_map_merges_only_hash_pinned_target_rows(self) -> None:
        target_sha = "a" * 64
        evidence = {
            "schema": "el19a-snapshot-and-query-domain-map-v1",
            "target_rom_sha256": target_sha,
            "sub_20DCE_range": "0x20000..0x21000",
            "block_copies": [{
                "call_pc": "0x20020",
                "helper_pc": "0x02100",
                "src_ram": "0xFFFF1000",
                "dst_ram": "0xFFFF2000",
                "length_bytes": 4,
            }],
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "snapshot-map.json"
            raw = json.dumps(evidence, sort_keys=True).encode("utf-8")
            path.write_bytes(raw)
            blob_sha1 = hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()
            detected = {
                "block_copies": [],
                "scalar_copies": [],
                "dst_to_src": {},
                "src_to_dsts": {},
                "aliased_dst_count": 0,
                "aliased_src_count": 0,
            }
            merged = merge_pinned_snapshot_alias_map(
                detected,
                path,
                expected_rom_sha256=target_sha,
                func_contexts={0x20000: {"end_pc": 0x21000}},
                expected_blob_sha1=blob_sha1,
            )
            self.assertEqual(merged["pinned_snapshot_map"]["status"], "available")
            self.assertEqual(merged["pinned_snapshot_map"]["merged_block_copy_rows"], 1)
            self.assertEqual(len(merged["block_copies"]), 1)
            self.assertEqual(merged["dst_to_src"][0xFFFF2000]["src_ea"], 0xFFFF1000)
            self.assertFalse(merged["pinned_snapshot_map"]["is_target_proof"])

            mismatch = merge_pinned_snapshot_alias_map(
                detected,
                path,
                expected_rom_sha256="b" * 64,
                func_contexts={0x20000: {"end_pc": 0x21000}},
                expected_blob_sha1=blob_sha1,
            )
            self.assertEqual(mismatch["pinned_snapshot_map"]["status"], "target_rom_mismatch")
            self.assertEqual(mismatch["block_copies"], [])

    def test_v3_axis_register_separates_target_supplemental_and_source_only_rows(self) -> None:
        target_sha = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"
        header = [
            "register_row", "map_id", "map_address", "map_source_class", "dimension",
            "call_pc_or_range", "reader_variant", "axis_address_or_grid",
            "axis_source_kind", "query_operand", "query_transform", "lookup_contract",
            "physical_domain_status", "supported_physical_conversion", "target_rom_sha256",
            "producer_lineage_status", "confidence", "unresolved_boundary",
        ]
        base = {
            "reader_variant": "reader", "axis_address_or_grid": "0,1,2,3",
            "axis_source_kind": "INLINE", "query_operand": "U8[FFFF84CA]",
            "query_transform": "raw index", "lookup_contract": "bounded sample",
            "physical_domain_status": "RAW_INDEX_ONLY", "supported_physical_conversion": "NONE",
            "target_rom_sha256": target_sha, "producer_lineage_status": "unresolved",
            "confidence": "HIGH", "unresolved_boundary": "physical meaning unresolved",
        }
        rows = []
        for row_num, map_id, map_addr, source_class, pc in (
            ("1", "MAP-9B2E", "0X9B2E", "TARGET_CANDIDATE", "0X473C0"),
            ("2", "MAP-0B002", "0X0B002", "TARGET_SUPPLEMENTAL_FND", "0x5B3B0"),
            ("3", "SRC-119C4", "0X119C4", "DEFINITION_XML_ONLY_NOT_IN_TARGET_EXPORT", "0X69CC4"),
        ):
            row = dict(base)
            row.update({
                "register_row": row_num, "map_id": map_id, "map_address": map_addr,
                "map_source_class": source_class, "dimension": "X",
                "call_pc_or_range": pc,
            })
            rows.append(row)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            register_path = root / "register.tsv"
            import csv
            with register_path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=header, delimiter="\t")
                writer.writeheader()
                writer.writerows(rows)
            crosswalk_path = root / "crosswalk.tsv"
            crosswalk_header = [
                "map_address", "dimension", "call_pc", "helper_axis_multiplier",
                "helper_axis_expression", "helper_profile_present", "helper_mode",
            ]
            crosswalk_rows = [
                {"map_address": "0x9B2E", "dimension": "X", "call_pc": "0X473C0",
                 "helper_axis_multiplier": "1", "helper_axis_expression": "stored * 1",
                 "helper_profile_present": "true", "helper_mode": "sub_233CC(u8*1)"},
                {"map_address": "0x0B002", "dimension": "X", "call_pc": "0x5B3B0",
                 "helper_axis_multiplier": "", "helper_axis_expression": "UNRESOLVED",
                 "helper_profile_present": "false", "helper_mode": ""},
                {"map_address": "0x119C4", "dimension": "X", "call_pc": "0X69CC4",
                 "helper_axis_multiplier": "", "helper_axis_expression": "UNRESOLVED",
                 "helper_profile_present": "false", "helper_mode": ""},
            ]
            with crosswalk_path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=crosswalk_header, delimiter="\t")
                writer.writeheader()
                writer.writerows(crosswalk_rows)
            raw_crosswalk = crosswalk_path.read_bytes()
            blob_sha1 = hashlib.sha1(f"blob {len(raw_crosswalk)}\0".encode("ascii") + raw_crosswalk).hexdigest()
            register = load_axis_query_register(
                register_path,
                expected_rom_sha256=target_sha,
                helper_axis_crosswalk_path=crosswalk_path,
                expected_helper_axis_crosswalk_blob_sha1=blob_sha1,
            )
            self.assertEqual(register["row_count"], 3)
            self.assertEqual(register["target_exact_row_count"], 2)
            self.assertEqual(register["non_target_source_rows"], 1)
            self.assertEqual(register["target_supplemental_rows"], 1)
            self.assertEqual(register["helper_axis_crosswalk_rows_key_matched"], 3)
            self.assertEqual(register["helper_axis_crosswalk_rows_matched"], 2)
            self.assertEqual(register["helper_axis_crosswalk_rows_excluded_non_target"], 1)
            self.assertEqual(register["helper_axis_crosswalk_unmatched_rows"], 0)
            self.assertEqual(register["helper_axis_multiplier_counts"], {
                "1": 1, "4": 0, "16": 0, "unresolved": 1,
            })
            calls = [{"call_pc": 0x473C0, "table": 0x09B2E}]
            summary = attach_axis_query_register(calls, register)
            self.assertEqual(summary["matched_row_count"], 1)
            self.assertEqual(summary["target_rows_not_attached_to_lookup_calls"], 1)
            self.assertEqual(summary["non_target_source_rows_not_attached"], 1)

    def test_v3_axis_query_register_joins_exact_map_call_and_keeps_multiplier_provenance(self) -> None:
        target_sha = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"
        header = [
            "register_row", "map_id", "map_address", "map_source_class", "dimension",
            "call_pc_or_range", "reader_variant", "helper", "axis_vector_id",
            "axis_source_kind", "axis_address_space", "axis_address_or_grid",
            "axis_storage_type", "axis_width_bytes", "axis_signedness", "axis_count",
            "axis_raw_values", "query_source_class", "query_operand", "query_width",
            "query_transform", "producer_lineage_status", "lookup_contract",
            "physical_domain_status", "supported_physical_conversion",
            "result_or_consumer_boundary", "target_rom_sha256", "listing_sha256",
            "axis_register_blob", "axis_vectors_blob", "evidence_anchors", "confidence",
            "unresolved_boundary",
        ]
        base = {
            "register_row": "1", "map_id": "MAP-9B2E", "map_address": "0X9B2E",
            "map_source_class": "TARGET_CANDIDATE", "call_pc_or_range": "0X473C0",
            "reader_variant": "sub_22CB8@0X473C0", "helper": "sub_22CB8",
            "axis_vector_id": "V-ROM-0E4AC-1-16", "axis_source_kind": "ROM",
            "axis_address_space": "rom_ea", "axis_address_or_grid": "0x0E4AC",
            "axis_storage_type": "uint8", "axis_width_bytes": "1",
            "axis_signedness": "unsigned_raw_decode", "axis_count": "16",
            "axis_raw_values": "8,16,24", "query_source_class": "TRANSFORMED_RAM",
            "query_operand": "U8[FFFF849A]", "query_width": "UBYTE",
            "query_transform": "raw; no caller transform",
            "producer_lineage_status": "producer unresolved",
            "lookup_contract": "16x16 UBYTE reader",
            "physical_domain_status": "RPM",
            "supported_physical_conversion": "axis * 4 * 12.5 RPM",
            "result_or_consumer_boundary": "first sink unresolved",
            "target_rom_sha256": target_sha, "listing_sha256": "0" * 64,
            "axis_register_blob": "a" * 40, "axis_vectors_blob": "b" * 40,
            "evidence_anchors": "WO70085", "confidence": "HIGH",
            "unresolved_boundary": "producer unresolved",
        }
        rows = []
        for dimension, vector, pc in (
            ("X", "V-ROM-0E4AC-1-16", "0X473C0"),
            ("Y", "V-ROM-0E4BC-1-16", "0X473C0"),
            ("X", "V-ROM-0E4AC-1-16", "0X47430"),
            ("Y", "V-ROM-0E4BC-1-16", "0X473C0"),
        ):
            row = dict(base)
            row.update({
                "dimension": dimension,
                "axis_vector_id": vector,
                "call_pc_or_range": pc,
            })
            rows.append(row)
        rows[3]["target_rom_sha256"] = "f" * 64

        with tempfile.TemporaryDirectory() as tmp:
            register_path = Path(tmp) / "map_reader_query_register_v3.tsv"
            with register_path.open("w", encoding="utf-8", newline="") as handle:
                import csv
                writer = csv.DictWriter(handle, fieldnames=header, delimiter="\t")
                writer.writeheader()
                writer.writerows(rows)

            crosswalk_path = Path(tmp) / "helper_axis_crosswalk_v3.tsv"
            crosswalk_header = [
                "map_address", "dimension", "call_pc",
                "helper_axis_multiplier", "helper_axis_expression",
            ]
            crosswalk_rows = [
                {"map_address": "0x9B2E", "dimension": "X", "call_pc": "0X473C0", "helper_axis_multiplier": "1", "helper_axis_expression": "stored_breakpoint * 1"},
                {"map_address": "0x9B2E", "dimension": "Y", "call_pc": "0X473C0", "helper_axis_multiplier": "4", "helper_axis_expression": "stored_breakpoint * 4"},
                {"map_address": "0x9B2E", "dimension": "X", "call_pc": "0X47430", "helper_axis_multiplier": "16", "helper_axis_expression": "stored_breakpoint * 16"},
            ]
            with crosswalk_path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=crosswalk_header, delimiter="\t")
                writer.writeheader()
                writer.writerows(crosswalk_rows)
            raw_crosswalk = crosswalk_path.read_bytes()
            crosswalk_blob_sha1 = hashlib.sha1(
                f"blob {len(raw_crosswalk)}\0".encode("ascii") + raw_crosswalk
            ).hexdigest()

            register = load_axis_query_register(
                register_path,
                expected_rom_sha256=target_sha,
                helper_axis_crosswalk_path=crosswalk_path,
                expected_helper_axis_crosswalk_blob_sha1=crosswalk_blob_sha1,
            )
            self.assertEqual(register["status"], "available")
            self.assertEqual(register["row_count"], 3)
            self.assertEqual(register["target_mismatch_rows"], 1)
            self.assertEqual(register["helper_axis_crosswalk_status"], "available")
            self.assertEqual(register["helper_axis_crosswalk_rows_matched"], 3)
            self.assertEqual(register["helper_axis_multiplier_counts"], {"1": 1, "4": 1, "16": 1, "unresolved": 0})

            calls = [
                {"call_pc": 0x473C0, "table": 0x09B2E},
                {"call_pc": 0x47430, "table": 0x09B2E},
                {"call_pc": 0x473C0, "table": 0x09C2E},
            ]
            summary = attach_axis_query_register(calls, register)
            self.assertEqual(summary["matched_call_count"], 2)
            self.assertEqual(summary["matched_row_count"], 3)
            self.assertEqual(summary["helper_axis_crosswalk_status"], "available")
            self.assertEqual(summary["helper_axis_multiplier_counts"], {"1": 1, "4": 1, "16": 1, "unresolved": 0})
            joined = calls[0]["axis_query_register"]
            self.assertEqual(joined["status"], "matched_exact_map_and_callsite")
            by_dim = {row["_dimension"]: row for row in joined["rows"]}
            self.assertEqual(by_dim["X"]["reader_multiplier"], 1)
            self.assertEqual(by_dim["Y"]["reader_multiplier"], 4)
            self.assertEqual(by_dim["Y"]["helper_axis_expression"], "stored_breakpoint * 4")
            self.assertEqual(by_dim["Y"]["supported_physical_conversion"], "axis * 4 * 12.5 RPM")
            self.assertFalse(joined["is_target_proof"])
            self.assertEqual(calls[1]["axis_query_register"]["rows"][0]["reader_multiplier"], 16)
            self.assertEqual(calls[2]["axis_query_register"]["status"], "no_exact_map_and_callsite_row")



    def test_displaced_read_via_unmodified_base_ptr_extracts_direct_scalar(self) -> None:
        rom = bytearray(_make_blank_rom(0x30000))
        _put_u16(rom, 0x09100, 0x1122)
        _put_u16(rom, 0x09106, 0x04D2)
        # 0x20400: sts.l pr,@-r15; mov.l @(pool),r2 -> 0x09100; mov.w @(6,r2),r0; rts; nop
        for pc, w in (
            (0x20400, 0x4F22),
            (0x20402, 0xD203),  # (0x20402&~3)+4 + 3*4 = 0x20410
            (0x20404, 0x8523),  # mov.w @(3*2, r2), r0 -> 0x09106
            (0x20406, 0x000B),
            (0x20408, 0x0009),
        ):
            _put_u16(rom, pc, w)
        _put_u32(rom, 0x20410, 0x00009100)
        ctxs, pools = extract_binary_function_contexts(bytes(rom), scan_start=0x20400, helpers={})
        raw_scalars = [
            {"address": 0x09100, "load_forms": ["mov.l"], "deref_hints": ["uint16"], "ref_pcs": [0x20402]},
        ]
        res = classify_cal_scalar_candidates(
            bytes(rom),
            helpers={},
            calls=[],
            func_contexts=ctxs,
            pool_pcs=pools,
            raw_scalars=raw_scalars,
        )
        by_addr = {s["address"]: s for s in res["scalars"]}
        self.assertIn(0x09106, by_addr)
        sc = by_addr[0x09106]
        self.assertEqual(sc["usage_class"], "scalar_direct_read")
        self.assertEqual(sc["load_forms"], ["displaced_read"])
        self.assertEqual(sc["deref_widths"], ["uint16"])
        self.assertIn("0x09100", sc["derived_from_bases_hex"])
        self.assertFalse(sc["is_target_proof"])


if __name__ == "__main__":
    unittest.main()
