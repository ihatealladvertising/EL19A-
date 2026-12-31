#!/usr/bin/env python3
"""
Synthetic unit & CLI integration tests for UpRev live-SCI1 patch extraction
and MR18 porting (`tools/uprev_live_sci_port.py`, `tools/nissan_sh705x_workbench.py`).

Uses in-memory / TemporaryDirectory synthetic SH-2 ROM fixtures; the Warm
Ignition layout check additionally runs against the pinned stock EL19A ROM when
`VERSA f501.bin` is present in the repository root.
"""
from __future__ import annotations

import hashlib
import json
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
ROOT_DIR = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from sh705x_rom_loader import parse_nissan_metadata  # noqa: E402
from uprev_live_sci_port import (  # noqa: E402
    UPREV_MAX_CONTIGUOUS_PAGE_BYTES,
    UPREV_MAX_DESCRIPTORS,
    UPREV_RAM_GUARD_MAGIC,
    build_relocated_live_sci_patch,
    extract_uprev_patch_bundle,
    find_free_ram_windows,
    is_ram_window_free,
    parse_map_page_spec,
    parse_map_page_specs,
    parse_map_table_spec,
    parse_map_table_specs,
    port_live_sci_to_rom,
    probe_mr18_port_target,
    scan_ram_references,
    u16,
    u32,
    update_nissan_checksums,
    verify_all_checksums,
)


def _emit_words(buf: bytearray, addr: int, words: list[int]) -> None:
    for idx, w in enumerate(words):
        struct.pack_into(">H", buf, addr + idx * 2, w & 0xFFFF)


def _emit_u32(buf: bytearray, addr: int, val: int) -> None:
    struct.pack_into(">I", buf, addr, val & 0xFFFFFFFF)


def _build_synthetic_loader80_rom(
    *,
    table_addr: int = 0x09600,
    table_payload: bytes = bytes(range(16, 80)),  # 64B (8x8 uint8)
    inject_ram_collision: int | None = None,
    inject_gbr_collision: int | None = None,
    include_can_dispatch: bool = True,
    occupy_can_sid: int | None = None,
) -> dict:
    """Construct a valid 1 MiB synthetic SH705822N LOADER80 ROM with verified checksums."""
    rom = bytearray([0xFF] * 0x100000)

    # Reset vector + OEM stack pointers + LOADER80 + CPU + FID
    _emit_u32(rom, 0x00000, 0x00020100)
    _emit_u32(rom, 0x00004, 0xFFFF7FFC)
    _emit_u32(rom, 0x20004, 0x00020100)
    _emit_u32(rom, 0x20008, 0xFFFF7FFC)
    _emit_u32(rom, 0x2000C, 0x00020100)
    _emit_u32(rom, 0x20010, 0xFFFF7FFC)

    rom[0x04FB4 : 0x04FB4 + 22] = b"LOADER80\x00\x00DATABASE\x00\x00\x00\x00"
    rom[0x04FCA : 0x04FCA + 9] = b"SH705822N"
    rom[0x22D58 : 0x22D58 + 22] = b"SYN80TST\x00\x00DATABASE\x00\x00\x00\x00"
    rom[0x22D6E : 0x22D6E + 9] = b"SH705822N"
    rom[0xFFFF8 : 0xFFFF8 + 8] = b"9XSYNTH0"

    # Calibration table + extra OEM RAM variable above 0xFFFF7000
    rom[table_addr : table_addr + len(table_payload)] = table_payload

    # 1. OEM init bit-setter function @ 0x081500 (`600C 006C CB01 6203 000B 0009`)
    orig_init_fn = 0x081500
    _emit_words(rom, orig_init_fn, [0x600C, 0x006C, 0xCB01, 0x6203, 0x000B, 0x0009])

    # Scheduler wrapper @ 0x024E80:
    #   0x024E80: 4F22 sts.l pr,@-r15
    #   0x024E82: D203 mov.l @(pool=0x024E94), r2  (disp = (0x024E94 - ((0x024E82&~3)+4))//4 = 0x10//4 = 4!)
    # Wait: (0x024E82 & ~3) + 4 = 0x024E84. disp=4 -> 0x024E84 + 16 = 0x024E94.
    #   0x024E84: 420B jsr @r2
    #   0x024E86: 0009 nop
    #   0x024E88: D203 mov.l @(0x024E98), r2  -> (0x024E88+4) + 3*4 = 0x024E98
    #   0x024E8A: 422B jmp @r2
    #   0x024E8C: 4F26 lds.l @r15+,pr
    wrap_addr = 0x024E80
    init_slot_ea = 0x024E94
    tail_slot_ea = 0x024E98
    tail_fn = 0x024F00
    _emit_words(rom, tail_fn, [0x000B, 0x0009])
    _emit_words(rom, wrap_addr, [0x4F22, 0xD204, 0x420B, 0x0009, 0xD203, 0x422B, 0x4F26, 0x0009])
    _emit_u32(rom, init_slot_ea, orig_init_fn)
    _emit_u32(rom, tail_slot_ea, tail_fn)

    # 2. KWP2000 NRC dispatch + orig_nrc_fn + SCI1_TX with exact ABI constants
    sci1_tx_fn = 0x02B734
    _emit_words(rom, sci1_tx_fn, [0x9003, 0x9103, 0x9203, 0x000B, 0x0009])  # +6..+10 pools
    # mov.w @(disp, pc): disp from pc + 4:
    #   0x02B734: 9004 -> pc+4+8 = 0x02B740
    #   0x02B736: 9104 -> pc+4+8 = 0x02B742
    #   0x02B738: 9204 -> pc+4+8 = 0x02B744
    _emit_words(rom, sci1_tx_fn, [0x9004, 0x9104, 0x9204, 0x000B, 0x0009, 0x0009, 0x810A, 0x820E, 0xF008])

    orig_nrc_fn = 0x030830
    # Contains mov.w -> 0x8105, 0x8212 and mov.l -> sci1_tx_fn
    #   0x030830: 9003 -> 0x03083A (0x8105)
    #   0x030832: 9103 -> 0x03083C (0x8212)
    #   0x030834: D202 -> (0x030838)+8 = 0x030840 (sci1_tx_fn)
    _emit_words(rom, orig_nrc_fn, [0x9003, 0x9103, 0xD202, 0x000B, 0x0009, 0x8105, 0x8212, 0x0009])
    _emit_u32(rom, 0x030840, sci1_tx_fn)

    # Dispatch pattern @ 0x02C500 matching _find_nrc_and_sci1_hooks:
    # w[0]=8827, w[1]=8B04, w[2]=D2xx, w[3]=420B, w[4]=0009, w[5]=A000, w[6]=0009,
    # w[7]=D2yy (-> nrc_slot_ea), w[8]=A007, w[9]=E511, ... w[15]=D2zz (-> same nrc_slot_ea), w[16]=E510, w[17]=420B
    disp_base = 0x02C500
    nrc_slot_ea = 0x02C540
    # insn w[7] is at disp_base + 14 = 0x02C50E -> (0x02C50E & ~3)+4 = 0x02C510 -> diff=0x30 -> disp=12 (0xD20C)
    # insn w[15] is at disp_base + 30 = 0x02C51E -> (0x02C51E & ~3)+4 = 0x02C520 -> diff=0x20 -> disp=8 (0xD208)
    _emit_words(
        rom,
        disp_base,
        [
            0x8827, 0x8B04, 0xD20E, 0x420B, 0x0009, 0xA000, 0x0009,
            0xD20C, 0xA007, 0xE511, 0xD20C, 0x420B, 0x0009, 0xA000, 0x0009,
            0xD208, 0xE510, 0x420B,
        ],
    )
    _emit_u32(rom, disp_base + 18 * 2 + 12, 0x00020100)  # benign branch/jsr literal for w[2]/w[10]
    _emit_u32(rom, nrc_slot_ea, orig_nrc_fn)

    # Include KWP RX 0xFFFF8000 literal
    kwp_lit_ea = 0x02C580
    _emit_u32(rom, kwp_lit_ea, 0xFFFF8000)

    # 3. pattern_b 2D helper + call referencing table_addr (for `--table 0x9600` auto-size testing!)
    # Signature in sh7058_cross_rom_scanner: 2F96 2F86 4F22 684C 695C ... E208 ...
    helper_addr = 0x041000
    _emit_words(
        rom,
        helper_addr,
        [
            0x2F96, 0x2F86, 0x4F22,
            0x684C, 0x695C,  # extu.b r4,r8 / extu.b r5,r9
            0xD004,          # mov.l @(helper_pool), r0
            0xE208,          # mov #8, r2 (cols=8)
            0x382C,          # dummy padding
            0x4F26, 0x000B, 0x0009, 0x0009,
        ],
    )
    _emit_u32(rom, helper_addr + 0x18, 0xFFFF7200)  # safe >=0xFFFF7000 RAM ref
    # Helper reads cols from @(...) or pattern_b literal -> let's emit standard call site @ 0x050000:
    # Caller sets r4, r5, r6=0x09600, r7=0x09640, jsr helper
    caller_addr = 0x050000
    # Emit clean mov.l @pool, r6 (0xD604 -> 0x050014), mov.l @pool, r2 (0xD204 -> 0x050018), jsr @r2
    _emit_words(rom, caller_addr, [0xD604, 0xD204, 0x420B, 0x0009, 0x000B, 0x0009, 0x0009, 0x0009, 0x0009, 0x0009])
    table_lit_ea = 0x050014
    _emit_u32(rom, table_lit_ea, table_addr)
    _emit_u32(rom, 0x050018, helper_addr)

    # Extra explicit mov.l to table_addr from another routine
    table_lit_ea2 = 0x060010
    _emit_words(rom, 0x060000, [0xD603, 0x000B, 0x0009, 0x0009])
    _emit_u32(rom, table_lit_ea2, table_addr)

    # Optional RAM / GBR collisions for negative tests
    if inject_ram_collision is not None:
        _emit_words(rom, 0x070000, [0xD301, 0x000B, 0x0009, 0x0009])
        _emit_u32(rom, 0x070008, inject_ram_collision)
    if inject_gbr_collision is not None:
        # mov.l @(0x070028), r0 ; ldc r0, gbr
        _emit_words(rom, 0x070020, [0xD001, 0x401E, 0x000B, 0x0009])
        _emit_u32(rom, 0x070028, inject_gbr_collision)

    # 4. HCAN0 ISO-TP CAN SID dispatcher + 716B service descriptor/LUT block + 6 mov.l refs
    can_meta: dict = {}
    if include_can_dispatch:
        can_struct_base = 0x0163A4
        can_lut0 = can_struct_base + 0x24C
        can_lut1 = can_struct_base + 0x28C
        can_ch_var = 0xFFFF3BA0
        can_nrc_buf = 0xFFFF3DB4
        _emit_u32(rom, can_struct_base + 0, can_ch_var + 4)  # rx_buf_0 -> ch_var = 0xFFFF3BA0
        _emit_u32(rom, can_struct_base + 4, can_ch_var + 4)
        _emit_u32(rom, can_struct_base + 8, 0xFFFF3CB0)
        for d_idx in range(24):
            off = can_struct_base + 12 + d_idx * 24
            _emit_u32(rom, off + 0, ((0x50 + d_idx) & 0xFF) << 24)
            _emit_u32(rom, off + 4, 0x7F800000)
            _emit_u32(rom, off + 12, 0x000BC000 + d_idx * 0x10)
        if occupy_can_sid is not None:
            if 0x00 <= occupy_can_sid <= 0x3F:
                rom[can_lut0 + occupy_can_sid] = 5
            elif 0x80 <= occupy_can_sid <= 0xBF:
                rom[can_lut1 + (occupy_can_sid - 0x80)] = 5

        can_nrc_set = 0x0B49BE
        can_disp = 0x0B49D0
        can_tx_send = 0x0B512A
        # 0x0B49BE: D650 -> mov.l @(0x0B4B00), r6
        _emit_words(rom, can_nrc_set, [0xD650])
        sig_bytes = bytes.fromhex("604C026C22288B01000B0654000B00092F962FA62FB62FC62FD64F22")
        rom[can_nrc_set + 2 : can_nrc_set + 2 + len(sig_bytes)] = sig_bytes
        # 6 mov.l references after disp + 12 (0x0B49DC..0x0B49E6) pointing to 0x0B4B04..0x0B4B18
        _emit_words(rom, 0x0B49DC, [0xD949, 0xD24A, 0xD54A, 0xD94B, 0xD04B, 0xD14C, 0x000B, 0x0009])
        _emit_u32(rom, 0x0B4B00, can_nrc_buf)
        _emit_u32(rom, 0x0B4B04, can_struct_base)
        _emit_u32(rom, 0x0B4B08, can_lut1)
        _emit_u32(rom, 0x0B4B0C, can_lut0)
        _emit_u32(rom, 0x0B4B10, can_struct_base)
        _emit_u32(rom, 0x0B4B14, can_struct_base + 8)
        _emit_u32(rom, 0x0B4B18, can_struct_base + 12)
        _emit_words(rom, can_tx_send, [0x2FC6, 0x2FD6, 0x2FE6, 0x4F22, 0x4F13, 0x0009, 0x0009, 0x7FF4, 0x6E4C, 0x000B, 0x0009])
        can_meta = {
            "can_struct_base": can_struct_base,
            "can_lut0": can_lut0,
            "can_lut1": can_lut1,
            "can_nrc_set": can_nrc_set,
            "can_disp": can_disp,
            "can_tx_send": can_tx_send,
            "can_pool_sites": [0x0B4B04, 0x0B4B08, 0x0B4B0C, 0x0B4B10, 0x0B4B14, 0x0B4B18],
        }

    # Place ck_style1 slots inside [0x8204 .. 0x20000): xort@0x099DC, sumt@0x099E4
    plan = {
        "main16": {"addr": 0x20000},
        "ck_style1": {"start": 0x8204, "end": 0x100000, "skip_word": 0x20000, "xort": 0x099DC, "sumt": 0x099E4},
        "cal16": {"addr": 0x08200, "end": 0x20000},
    }
    update_nissan_checksums(rom, plan)
    return {
        "rom": bytes(rom),
        "table_addr": table_addr,
        "table_lit_eas": [table_lit_ea, table_lit_ea2],
        "init_slot_ea": init_slot_ea,
        "orig_init_fn": orig_init_fn,
        "nrc_slot_ea": nrc_slot_ea,
        "orig_nrc_fn": orig_nrc_fn,
        "sci1_tx_fn": sci1_tx_fn,
        **can_meta,
    }


class UprevLiveSciPortTests(unittest.TestCase):
    def test_extract_uprev_patch_bundle_synthetic(self):
        fx = _build_synthetic_loader80_rom()
        stock = bytearray(fx["rom"])
        tuned = bytearray(stock)

        # Inject UpRev banner + signature + 1 bank at 0x0C0000
        banner_addr = 0x0BE3F0
        banner = b"MK-Ultra ROM Patch v 1.03 Synthetic Test\x00\x00"
        tuned[banner_addr : banner_addr + len(banner)] = banner
        code_start = banner_addr + len(banner)
        nrc_off = code_start + 0x20
        _emit_words(tuned, code_start, [0x2F46, 0x000B, 0x0009])
        _emit_words(tuned, nrc_off, [0x6053, 0x8811, 0x000B, 0x0009])
        sig_off = code_start + 0x50
        tuned[sig_off : sig_off + 32] = b"UPRV" + (b"\xff" * 24) + b"OSRS"
        tuned[0x0C0000 : 0x0C0040] = fx["rom"][fx["table_addr"] : fx["table_addr"] + 64]

        # Hook redirects + RAM retarget in tuned vs stock
        _emit_u32(tuned, fx["init_slot_ea"], code_start)
        _emit_u32(tuned, fx["nrc_slot_ea"], nrc_off)
        _emit_u32(tuned, fx["table_lit_eas"][0], 0xFFFF6040)

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "extract"
            manifest = extract_uprev_patch_bundle(bytes(tuned), bytes(stock), out_dir=out_dir)
            self.assertEqual(manifest["banner_addr"], banner_addr)
            self.assertEqual(manifest["components"]["init_ram_loader_hex"], f"0x{code_start:06X}")
            self.assertEqual(manifest["components"]["sci1_live_rw_handler_hex"], f"0x{nrc_off:06X}")
            self.assertEqual(len(manifest["hook_redirects"]), 2)
            self.assertEqual(len(manifest["ram_retargets"]), 1)
            self.assertEqual(manifest["ram_retargets"][0]["stock_addr"], fx["table_addr"])
            self.assertEqual(manifest["ram_retargets"][0]["ram_addr"], 0xFFFF6040)
            self.assertEqual(manifest["ram_retargets"][0]["effective_bytes"], 64)
            self.assertTrue((out_dir / "uprev_patch_block.bin").is_file())
            self.assertTrue((out_dir / "uprev_cal_banks.bin").is_file())
            self.assertTrue((out_dir / "uprev_extract_manifest.json").is_file())

    def test_probe_accepts_clean_and_detects_ram_collisions(self):
        clean_fx = _build_synthetic_loader80_rom()
        probe = probe_mr18_port_target(
            clean_fx["rom"], table_specs=[f"0x{clean_fx['table_addr']:05X}:64"]
        )
        self.assertTrue(probe["compatible"])
        self.assertEqual(probe["target"]["loader"], "LOADER80")
        self.assertEqual(probe["target"]["cpu"], "SH705822N")
        self.assertEqual(probe["ram_allocation"]["selected_ram_base"], 0xFFFF6800)
        self.assertTrue(probe["ram_allocation"]["zero_ref_verified"])
        self.assertEqual(probe["checksums"]["ck_style1"]["status"], "OK")
        self.assertEqual(probe["checksums"]["cal16"]["status"], "OK")
        self.assertEqual(probe["checksums"]["main16"]["status"], "OK")

        # Direct literal collision inside 0xFFFF6800..0xFFFF6FFF
        coll_fx = _build_synthetic_loader80_rom(inject_ram_collision=0xFFFF6910)
        refs_coll = scan_ram_references(coll_fx["rom"])
        ok_6800, reasons_6800 = is_ram_window_free(refs_coll, 0xFFFF6800, 0x800)
        self.assertFalse(ok_6800)
        self.assertTrue(any("0xFFFF6910" in r for r in reasons_6800))

        # Probe warns about 0xFFFF6800 collision and picks an alternate free 2 KiB window (e.g. 0xFFFF4000)
        probe_coll = probe_mr18_port_target(
            coll_fx["rom"],
            preferred_ram_base=0xFFFF6800,
            table_specs=[f"0x{coll_fx['table_addr']:05X}:64"],
        )
        self.assertTrue(probe_coll["compatible"])
        self.assertNotEqual(probe_coll["ram_allocation"]["selected_ram_base"], 0xFFFF6800)
        self.assertTrue(any("unavailable" in w for w in probe_coll["warnings"]))

        # GBR+0x100 window collision check (`ldc r0, gbr` @ 0xFFFF6780 reaches 0xFFFF687F)
        gbr_fx = _build_synthetic_loader80_rom(inject_gbr_collision=0xFFFF6780)
        refs_gbr = scan_ram_references(gbr_fx["rom"])
        ok_gbr, reasons_gbr = is_ram_window_free(refs_gbr, 0xFFFF6800, 0x800)
        self.assertFalse(ok_gbr)
        self.assertTrue(any("GBR" in r for r in reasons_gbr))

    def test_probe_rejects_512k_loader40_sh7055(self):
        rom_512k = bytearray([0xFF] * 0x80000)
        _emit_u32(rom_512k, 0x00000, 0x00010100)
        _emit_u32(rom_512k, 0x00004, 0xFFFF9FFC)
        rom_512k[0x04FB4 : 0x04FB4 + 30] = b"LOADER40\x00\x00DATABASE\x00\x00\x00SH705520N"
        rom_512k[0x12000 : 0x12000 + 30] = b"SYN55TST\x00\x00DATABASE\x00\x00\x00SH705520N"
        probe = probe_mr18_port_target(bytes(rom_512k))
        self.assertFalse(probe["compatible"])
        joined = " | ".join(probe["blockers"])
        self.assertIn("524,288", joined)
        self.assertIn("LOADER40", joined)
        self.assertIn("SH705520N", joined)

    def test_port_live_sci_relocation_and_checksums(self):
        fx = _build_synthetic_loader80_rom()
        patched, manifest = port_live_sci_to_rom(
            fx["rom"],
            sid=0xA1,
            table_specs=[f"0x{fx['table_addr']:05X}:64"],
        )

        self.assertEqual(len(patched), len(fx["rom"]))
        # Check hooks updated properly
        new_init = int(manifest["patch_layout"]["init_hook_hex"], 16)
        new_nrc = int(manifest["patch_layout"]["nrc_hook_hex"], 16)
        self.assertEqual(u32(patched, fx["init_slot_ea"]), new_init)
        self.assertEqual(u32(patched, fx["nrc_slot_ea"]), new_nrc)

        # Check both table mov.l literals now point to RAM base + 0x40
        ram_tbl = int(manifest["ram_layout"]["table_data_base_hex"], 16)
        self.assertEqual(ram_tbl, 0xFFFF6840)
        for ea in fx["table_lit_eas"]:
            self.assertEqual(u32(patched, ea), ram_tbl)

        # Check flash map pages: 5 x 0x800, page 1 matches original table payload + 0xFF padding
        page_flash = int(manifest["patch_layout"]["cal_page_flash_hex"], 16)
        self.assertEqual(manifest["patch_layout"]["cal_page_bytes"], 0x800)
        self.assertEqual(manifest["patch_layout"]["cal_pages_total_bytes"], 5 * 0x800)
        page_payload = bytes(fx["rom"][fx["table_addr"] : fx["table_addr"] + 64]) + bytes([0xFF] * (0x800 - 64))
        self.assertEqual(patched[page_flash : page_flash + 0x800], page_payload)
        pages = manifest["map_switcher"]["pages"]
        self.assertEqual(len(pages), 5)
        self.assertEqual(manifest["map_switcher"]["page_count"], 5)
        self.assertEqual(manifest["map_switcher"]["page_size_bytes"], 0x800)
        for idx, pg in enumerate(pages, start=1):
            pg_addr = int(pg["flash_addr_hex"], 16)
            self.assertEqual(pg_addr, page_flash + (idx - 1) * 0x800)
            self.assertEqual(pg["bytes"], 0x800)
            self.assertEqual(patched[pg_addr : pg_addr + 0x800], page_payload)
            self.assertEqual(int(pg["crc32_hex"], 16), zlib.crc32(page_payload) & 0xFFFFFFFF)
            self.assertTrue(pg["identical_to_page1"])

        # Verify PC-relative literal pool entries inside assembled init_ram_copy_hook
        seen_init_lits: list[int] = []
        for pc in range(new_init, new_nrc, 2):
            op = u16(patched, pc)
            if (op & 0xF000) == 0xD000:
                ea = (pc & ~3) + 4 + (op & 0xFF) * 4
                seen_init_lits.append(u32(patched, ea))
            if op == 0x422B:  # jmp @r2 (tail jump to orig init) terminates hook code
                break
        crc_helper = int(manifest["patch_layout"]["crc_helper_hex"], 16)
        copy_helper = int(manifest["patch_layout"]["copy_helper_hex"], 16)
        page1_crc = int(manifest["map_switcher"]["pages"][0]["crc32_hex"], 16)
        self.assertEqual(
            seen_init_lits,
            [
                0xFFFF6800,
                UPREV_RAM_GUARD_MAGIC,
                page_flash,
                copy_helper,
                page_flash,
                crc_helper,
                page1_crc,
                0xFFFF6800,
                UPREV_RAM_GUARD_MAGIC,
                fx["orig_init_fn"],
            ],
        )

        # Verify signature block & SID compare literal inside sci1_live_rw_handler
        sig_addr = int(manifest["patch_layout"]["sig_block_hex"], 16)
        self.assertEqual(patched[sig_addr : sig_addr + 4], b"UPRV")
        self.assertEqual(patched[sig_addr + 28 : sig_addr + 32], b"OSRS")
        self.assertEqual(u32(patched, sig_addr + 24), 0xFFFFFFA1)
        self.assertEqual(patched[sig_addr + 32 : sig_addr + 36], b"MR18")

        # Verify all active checksums pass 100%
        cks = verify_all_checksums(patched, parse_nissan_metadata(patched))
        self.assertEqual(cks["ck_style1"]["status"], "OK")
        self.assertEqual(cks["cal16"]["status"], "OK")
        self.assertEqual(cks["main16"]["status"], "OK")

    def test_map_switcher_page_count_and_can_protocol_manifest(self):
        fx = _build_synthetic_loader80_rom()
        patched, manifest = port_live_sci_to_rom(
            fx["rom"],
            table_specs=[f"0x{fx['table_addr']:05X}:64"],
            transport="can",
            can_sid=0xA2,
            map_page_count=3,
        )
        pages = manifest["map_switcher"]["pages"]
        self.assertEqual(len(pages), 3)
        self.assertEqual(manifest["map_switcher"]["page_count"], 3)
        self.assertEqual(manifest["patch_layout"]["cal_pages_total_bytes"], 3 * 0x800)
        page_flash = int(manifest["patch_layout"]["cal_page_flash_hex"], 16)
        page_payload = bytes(fx["rom"][fx["table_addr"] : fx["table_addr"] + 64]) + bytes([0xFF] * (0x800 - 64))
        page_crc = zlib.crc32(page_payload) & 0xFFFFFFFF
        for idx, pg in enumerate(pages, start=1):
            pg_addr = int(pg["flash_addr_hex"], 16)
            self.assertEqual(pg_addr, page_flash + (idx - 1) * 0x800)
            self.assertEqual(patched[pg_addr : pg_addr + 0x800], page_payload)
            self.assertEqual(int(pg["crc32_hex"], 16), page_crc)

        proto = manifest["can_obd2_protocol"]
        for key in ("map_control", "extended_status", "page_crc_query", "table_descriptor_query"):
            self.assertIn(key, proto)
        self.assertIn(" 04 ", proto["map_control"]["response"])
        self.assertEqual(manifest["ram_layout"]["active_map_addr_hex"], manifest["ram_layout"]["ram_base_hex"])
        self.assertEqual(manifest["ram_layout"]["ram_end_exclusive_hex"], "0xFFFF7040")

        with self.assertRaises(ValueError):
            port_live_sci_to_rom(
                fx["rom"],
                table_specs=[f"0x{fx['table_addr']:05X}:64"],
                transport="can",
                map_page_count=6,
            )
        # Invalid page sizes (non-4B aligned or out of 4..0xFFFC range) raise ValueError;
        # custom aligned sizes like 0x804 / 0x8C0 assemble cleanly.
        for bad_ps in (0, 0x802, 0x10000):
            with self.assertRaises(ValueError):
                build_relocated_live_sci_patch(
                    patch_base=0x0B0000,
                    page_addr=0x0B1000,
                    page_size=bad_ps,
                    ram_base=0xFFFF4100,
                    orig_init_addr=0x081500,
                    orig_nrc_addr=0x030830,
                    sci1_tx_addr=0x02B734,
                )
        for ok_ps in (0x804, UPREV_MAX_CONTIGUOUS_PAGE_BYTES):
            ok_patch = build_relocated_live_sci_patch(
                patch_base=0x0B0000,
                page_addr=0x0B1000,
                page_size=ok_ps,
                ram_base=0xFFFF4100,
                orig_init_addr=0x081500,
                orig_nrc_addr=0x030830,
                sci1_tx_addr=0x02B734,
            )
            self.assertEqual(u32(ok_patch["patch_bytes"], ok_patch["sig_block_addr"] - 0x0B0000 + 32 + 12), ok_ps)

        # Descriptor table scales from 17..32 descriptors; 33 exceeds UPREV_MAX_DESCRIPTORS.
        max_ok = tuple((0x010000 + i * 4, 0xFFFF4140 + i * 4, 4) for i in range(UPREV_MAX_DESCRIPTORS))
        p_max = build_relocated_live_sci_patch(
            patch_base=0x0B0000,
            page_addr=0x0B1000,
            page_size=0x8C0,
            ram_base=0xFFFF4100,
            orig_init_addr=0x081500,
            table_descriptors=max_ok,
            transport="can",
            can_sid=0xA2,
            can_hooks={
                "can_abi_verified": True,
                "ch_var_addr": 0xFFFF3BA0,
                "can_nrc_set_fn": fx["can_nrc_set"],
                "can_tx_send_fn": fx["can_tx_send"],
            },
            orig_can_table_bytes=fx["rom"][fx["can_struct_base"] : fx["can_struct_base"] + 0x2CC],
        )
        self.assertEqual(u32(p_max["patch_bytes"], p_max["sig_block_addr"] - 0x0B0000 + 32 + 28), UPREV_MAX_DESCRIPTORS)

        too_many = tuple((0x010000, 0xFFFF7000, 4) for _ in range(UPREV_MAX_DESCRIPTORS + 1))
        with self.assertRaises(ValueError):
            build_relocated_live_sci_patch(
                patch_base=0x0B0000,
                page_addr=0x0B1000,
                page_size=0x800,
                ram_base=0xFFFF4100,
                orig_init_addr=0x081500,
                table_descriptors=too_many,
                transport="can",
                can_sid=0xA2,
                can_hooks={
                    "can_abi_verified": True,
                    "ch_var_addr": 0xFFFF3BA0,
                    "can_nrc_set_fn": fx["can_nrc_set"],
                    "can_tx_send_fn": fx["can_tx_send"],
                },
                orig_can_table_bytes=fx["rom"][fx["can_struct_base"] : fx["can_struct_base"] + 0x2CC],
            )

    def test_map_page_variants_raw_pages_crcs_and_slot1_semantics(self):
        fx = _build_synthetic_loader80_rom()
        spec = f"0x{fx['table_addr']:05X}:64"
        base_payload = bytes(fx["rom"][fx["table_addr"] : fx["table_addr"] + 64]) + bytes([0xFF] * (0x800 - 64))
        base_crc = zlib.crc32(base_payload) & 0xFFFFFFFF

        v2 = bytearray(base_payload)
        v2[0] = (v2[0] ^ 0x5A) & 0xFF
        v2 = bytes(v2)
        v5 = bytearray(base_payload)
        v5[0x700:0x704] = b"\xDE\xAD\xBE\xEF"  # outside matched table slots
        v5 = bytes(v5)

        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            p2 = td / "map2.bin"
            p5 = td / "map5.bin"
            p2.write_bytes(v2)
            p5.write_bytes(v5)

            parsed = parse_map_page_specs([f"2={p2}", f"5={p5}"])
            self.assertEqual(parsed, {2: p2, 5: p5})
            self.assertEqual(parse_map_page_spec("0x03=map.bin"), (3, Path("map.bin")))

            patched, manifest = port_live_sci_to_rom(
                fx["rom"],
                table_specs=[spec],
                transport="can",
                can_sid=0xA2,
                map_page_variants=parsed,
            )
            ms = manifest["map_switcher"]
            pages = ms["pages"]
            self.assertEqual(ms["variant_pages"], [2, 5])
            self.assertFalse(ms["all_pages_identical"])
            self.assertEqual(ms["base_page_crc32_hex"], f"0x{base_crc:08X}")

            expected_pages = [base_payload, v2, base_payload, base_payload, v5]
            expected_crcs = [zlib.crc32(p) & 0xFFFFFFFF for p in expected_pages]
            page_flash = int(manifest["patch_layout"]["cal_page_flash_hex"], 16)
            for idx, (pg, exp, exp_crc) in enumerate(zip(pages, expected_pages, expected_crcs), start=1):
                addr = page_flash + (idx - 1) * 0x800
                self.assertEqual(patched[addr : addr + 0x800], exp)
                self.assertEqual(int(pg["crc32_hex"], 16), exp_crc)
                self.assertEqual(pg["variant"], idx in (2, 5))
                self.assertEqual(pg["identical_to_page1"], idx in (1, 3, 4))
                self.assertEqual(pg["identical_to_base_page"], idx in (1, 3, 4))
                self.assertEqual(
                    pg["bytes_different_from_base_page"],
                    sum(a != b for a, b in zip(exp, base_payload)),
                )
            self.assertEqual(pages[1]["source"], str(p2))
            self.assertEqual(pages[4]["source"], str(p5))
            self.assertEqual(pages[0]["source"], "matched_target_tables")
            self.assertTrue(pages[1]["changed_tables"])
            self.assertEqual(pages[2]["changed_tables"], [])
            self.assertEqual(pages[4]["changed_tables"], [])

            # Build-time CRC table must carry the recomputed per-page CRCs.
            crc_tbl = int(manifest["patch_layout"]["map_page_crcs_table_hex"], 16)
            for i, exp_crc in enumerate(expected_crcs):
                self.assertEqual(u32(patched, crc_tbl + i * 4), exp_crc)

            # Inline bytes + slot-1 override: unspecified slots keep the base page.
            patched1, man1 = port_live_sci_to_rom(
                fx["rom"],
                table_specs=[spec],
                transport="can",
                map_page_count=3,
                map_page_variants={1: v2},
            )
            ms1 = man1["map_switcher"]
            self.assertEqual(ms1["variant_pages"], [1])
            pg1 = ms1["pages"]
            self.assertEqual(int(pg1[0]["crc32_hex"], 16), zlib.crc32(v2) & 0xFFFFFFFF)
            self.assertTrue(pg1[0]["variant"])
            self.assertEqual(pg1[0]["source"], "inline_bytes")
            for i in (1, 2):
                self.assertFalse(pg1[i]["variant"])
                self.assertEqual(int(pg1[i]["crc32_hex"], 16), base_crc)
                self.assertFalse(pg1[i]["identical_to_page1"])
                self.assertTrue(pg1[i]["identical_to_base_page"])
            page_flash1 = int(man1["patch_layout"]["cal_page_flash_hex"], 16)
            self.assertEqual(patched1[page_flash1 : page_flash1 + 0x800], v2)
            self.assertEqual(patched1[page_flash1 + 0x800 : page_flash1 + 0x1000], base_payload)

            # Validation failures: malformed spec, duplicate, out-of-range, wrong size, missing file.
            for bad_spec in ("2", "=map.bin", "2=", "x=map.bin"):
                with self.assertRaises(ValueError):
                    parse_map_page_spec(bad_spec)
            with self.assertRaises(ValueError):
                parse_map_page_specs([f"2={p2}", f"2={p5}"])
            with self.assertRaises(ValueError):
                port_live_sci_to_rom(fx["rom"], table_specs=[spec], map_page_variants={6: v2})
            with self.assertRaises(ValueError):
                port_live_sci_to_rom(fx["rom"], table_specs=[spec], map_page_variants={2: b"\x00" * 4})
            with self.assertRaises(ValueError):
                port_live_sci_to_rom(fx["rom"], table_specs=[spec], map_page_variants={2: td / "missing.bin"})

    def test_map_table_overrides_selectors_composition_and_validation(self):
        fx = _build_synthetic_loader80_rom()
        spec = f"0x{fx['table_addr']:05X}:64"
        base_table = bytes(fx["rom"][fx["table_addr"] : fx["table_addr"] + 64])
        base_payload = base_table + bytes([0xFF] * (0x800 - 64))

        # Confirm the resolved live-table label + metadata the selectors address.
        _, base_man = port_live_sci_to_rom(fx["rom"], table_specs=[spec], transport="can")
        tm = base_man["live_tables"][0]
        label = tm["label"]
        self.assertEqual(tm["ram_offset_in_page"], 0)
        self.assertEqual(tm["byte_length"], 64)

        tbl_a = bytes((b ^ 0x5A) for b in base_table)
        tbl_b = bytes(reversed(base_table))
        raw_v3 = bytearray(base_payload)
        raw_v3[0x700:0x704] = b"\x11\x22\x33\x44"
        raw_v3 = bytes(raw_v3)

        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            p_tbl_a = td / "table_a.bin"
            p_tbl_a.write_bytes(tbl_a)

            self.assertEqual(parse_map_table_spec(f"2={label}={p_tbl_a}"), (2, label, p_tbl_a))
            self.assertEqual(parse_map_table_spec(f"0x02=0x{fx['table_addr']:05X}=tbl.bin"), (2, f"0x{fx['table_addr']:05X}", Path("tbl.bin")))
            self.assertEqual(parse_map_table_spec("3=@0x0=tbl.bin"), (3, "@0x0", Path("tbl.bin")))
            # Paths may contain '=' because only the first two separators are split.
            self.assertEqual(parse_map_table_spec("4=@0=t=a.bin"), (4, "@0", Path("t=a.bin")))

            overrides = parse_map_table_specs(
                [
                    f"2={label}={p_tbl_a}",
                    f"3=0x{fx['table_addr']:05X}={p_tbl_a}",
                    "4=@0x0=inline",  # replaced with inline bytes below
                    "5=@0=inline",
                ]
            )
            self.assertEqual(len(overrides), 4)
            # Replace inline path entries with raw bytes.
            overrides[2] = (overrides[2][0], overrides[2][1], tbl_b)
            overrides[3] = (overrides[3][0], overrides[3][1], tbl_b)

            patched, manifest = port_live_sci_to_rom(
                fx["rom"],
                table_specs=[spec],
                transport="can",
                can_sid=0xA2,
                map_page_variants={3: raw_v3},
                map_table_overrides=overrides,
            )
            ms = manifest["map_switcher"]
            self.assertEqual(ms["variant_pages"], [3])
            self.assertEqual(ms["table_override_pages"], [2, 3, 4, 5])
            self.assertFalse(ms["all_pages_identical"])
            pages = ms["pages"]

            def with_table(base: bytes, tbl: bytes, keep_tail: bool = False) -> bytes:
                out = bytearray(tbl + bytes([0xFF] * (0x800 - 64)))
                if keep_tail:
                    out[0x700:0x704] = base[0x700:0x704]
                return bytes(out)

            expected_pages = [
                base_payload,
                with_table(base_payload, tbl_a),
                with_table(raw_v3, tbl_a, keep_tail=True),
                with_table(base_payload, tbl_b),
                with_table(base_payload, tbl_b),
            ]
            expected_crcs = [zlib.crc32(p) & 0xFFFFFFFF for p in expected_pages]
            page_flash = int(manifest["patch_layout"]["cal_page_flash_hex"], 16)
            for idx, (pg, exp, exp_crc) in enumerate(zip(pages, expected_pages, expected_crcs), start=1):
                addr = page_flash + (idx - 1) * 0x800
                self.assertEqual(patched[addr : addr + 0x800], exp)
                self.assertEqual(int(pg["crc32_hex"], 16), exp_crc)
                self.assertEqual(pg["variant"], idx != 1)
                self.assertEqual(pg["raw_page_variant"], idx == 3)
                self.assertEqual(pg["has_table_overrides"], idx != 1)
                self.assertEqual(pg["changed_tables"], [] if idx == 1 else [label])
                self.assertEqual(pg["bytes_different_from_base_page"], sum(a != b for a, b in zip(exp, base_payload)))
                self.assertEqual(pg["identical_to_page1"], idx == 1)
                self.assertEqual(pg["identical_to_base_page"], idx == 1)

            # Manifest provenance and selector resolution.
            self.assertEqual(pages[0]["table_overrides"], [])
            self.assertEqual(pages[1]["source"], "matched_target_tables")
            self.assertEqual(len(pages[1]["table_overrides"]), 1)
            self.assertEqual(pages[1]["table_overrides"][0]["table"], label)
            self.assertEqual(pages[1]["table_overrides"][0]["selector"], label)
            self.assertEqual(pages[1]["table_overrides"][0]["source"], str(p_tbl_a))
            self.assertEqual(pages[2]["source"], "inline_bytes")  # raw page supplied as inline bytes
            self.assertEqual(pages[2]["raw_page_variant"], True)
            self.assertEqual(pages[2]["table_overrides"][0]["source"], str(p_tbl_a))
            self.assertEqual(pages[3]["table_overrides"][0]["source"], "inline_bytes")
            self.assertEqual(pages[4]["table_overrides"][0]["source"], "inline_bytes")
            self.assertEqual(pages[4]["table_overrides"][0]["selector"], "@0")

            # Build-time CRC table must carry the recomputed per-page CRCs.
            crc_tbl = int(manifest["patch_layout"]["map_page_crcs_table_hex"], 16)
            for i, exp_crc in enumerate(expected_crcs):
                self.assertEqual(u32(patched, crc_tbl + i * 4), exp_crc)

            # Integer address selector works through the Python API as well.
            patched2, man2 = port_live_sci_to_rom(
                fx["rom"],
                table_specs=[spec],
                transport="can",
                map_page_count=2,
                map_table_overrides=[(2, fx["table_addr"], tbl_a)],
            )
            pg2 = man2["map_switcher"]["pages"]
            self.assertEqual(pg2[1]["table_overrides"][0]["selector"], f"0x{fx['table_addr']:05X}")
            page_flash2 = int(man2["patch_layout"]["cal_page_flash_hex"], 16)
            self.assertEqual(patched2[page_flash2 + 0x800 : page_flash2 + 0x800 + 64], tbl_a)
            self.assertEqual(int(pg2[1]["crc32_hex"], 16), zlib.crc32(with_table(base_payload, tbl_a)) & 0xFFFFFFFF)

            # Validation failures: malformed spec, out-of-range, unknown selector,
            # wrong length, missing file, duplicate table slot via alias selector.
            for bad_spec in ("2", "2=label", "=label=path", "2==path", "x=label=path"):
                with self.assertRaises(ValueError):
                    parse_map_table_spec(bad_spec)
            with self.assertRaises(ValueError):
                port_live_sci_to_rom(fx["rom"], table_specs=[spec], map_table_overrides=[(6, label, tbl_a)])
            with self.assertRaises(ValueError):
                port_live_sci_to_rom(fx["rom"], table_specs=[spec], map_table_overrides=[(2, "no_such_table", tbl_a)])
            with self.assertRaises(ValueError):
                port_live_sci_to_rom(fx["rom"], table_specs=[spec], map_table_overrides=[(2, label, b"\x00" * 4)])
            with self.assertRaises(ValueError):
                port_live_sci_to_rom(fx["rom"], table_specs=[spec], map_table_overrides=[(2, label, td / "missing.bin")])
            with self.assertRaises(ValueError):
                port_live_sci_to_rom(
                    fx["rom"],
                    table_specs=[spec],
                    map_table_overrides=[(2, label, tbl_a), (2, "@0x0", tbl_b)],
                )
            with self.assertRaises(ValueError):
                port_live_sci_to_rom(
                    fx["rom"],
                    table_specs=[spec],
                    map_table_overrides=[(2, label, tbl_a), (2, f"0x{fx['table_addr']:05X}", tbl_b)],
                )
            with self.assertRaises(ValueError):
                port_live_sci_to_rom(fx["rom"], table_specs=[spec], map_table_overrides=[(2, label)])  # type: ignore[list-item]

    def test_el19a_warm_ignition_hole_reuse_and_shared_alias(self):
        rom_path = ROOT_DIR / "VERSA f501.bin"
        if not rom_path.is_file():
            self.skipTest("EL19A stock ROM not present")
        rom = rom_path.read_bytes()
        self.assertEqual(
            hashlib.sha256(rom).hexdigest(),
            "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a",
        )

        # 0x09C2E and 0x09DAE are byte-identical 256 B Warm Ignition payloads.
        wi_a = rom[0x09C2E : 0x09C2E + 256]
        wi_b = rom[0x09DAE : 0x09DAE + 256]
        self.assertEqual(wi_a, wi_b)
        self.assertEqual(
            hashlib.sha256(wi_a).hexdigest(),
            "f3fe03f015ea7f764c711ea37c1552bea7731bdf19d6d879c0ff06c2d7b7d0f6",
        )

        wi_override = bytes((b ^ 0x5A) for b in wi_a)
        patched, manifest = port_live_sci_to_rom(
            rom,
            transport="can",
            can_sid=0xA2,
            ram_base=0xFFFF4100,
            map_table_overrides=[(2, "warm_ignition_map_16x16_u8_b", wi_override)],
        )
        rl = manifest["ram_layout"]
        self.assertEqual(rl["table_count"], 17)
        self.assertEqual(rl["table_descriptor_count"], 15)
        self.assertEqual(rl["mirror_payload_bytes_used"], 1924)
        self.assertEqual(rl["mirror_payload_bytes_free"], 124)
        self.assertEqual(rl["patched_movl_literals"], 39)

        ms = manifest["map_switcher"]
        self.assertEqual(ms["table_override_pages"], [2])
        page1, page2 = ms["pages"][0], ms["pages"][1]
        page1_flash = int(page1["flash_addr_hex"], 16)
        page2_flash = int(page2["flash_addr_hex"], 16)
        base_page = patched[page1_flash : page1_flash + 0x800]
        # Warm Ignition reuses the 0x01E..0x11F hole; the dead 2 B template
        # slot at 0x01E is not restored, so 0x01E..0x01F remains 0xFF padding.
        self.assertEqual(base_page[0x020:0x120], wi_a)
        self.assertEqual(base_page[0x1E:0x20], b"\xff\xff")
        self.assertEqual(patched[page2_flash + 0x20 : page2_flash + 0x120], wi_override)
        self.assertEqual(page2["changed_tables"], ["warm_ignition_map_16x16_u8_a"])
        self.assertEqual(
            page2["table_overrides"],
            [
                {
                    "table": "warm_ignition_map_16x16_u8_a",
                    "selector": "warm_ignition_map_16x16_u8_b",
                    "ram_offset_in_page_hex": "0x020",
                    "byte_length": 256,
                    "source": "inline_bytes",
                }
            ],
        )

        tables = {t["label"]: t for t in manifest["live_tables"]}
        a = tables["warm_ignition_map_16x16_u8_a"]
        b = tables["warm_ignition_map_16x16_u8_b"]
        self.assertEqual(a["orig_flash_addr"], "0x09C2E")
        self.assertEqual(b["orig_flash_addr"], "0x09DAE")
        self.assertEqual(a["ram_offset_in_page"], 0x020)
        self.assertFalse(a["shared_slot"])
        self.assertTrue(b["shared_slot"])
        self.assertEqual(a["ram_addr"], b["ram_addr"])
        self.assertEqual(a["flash_copy_addr"], b["flash_copy_addr"])
        # Tables following the 256 B Warm Ignition slot shift up by 0x100.
        self.assertEqual(tables["engine_op_curve_64x1_u16"]["ram_offset_in_page"], 0x120)
        self.assertEqual(tables["throttle_map_16x16_u16_a"]["ram_offset_in_page"], 0x1E0)
        self.assertEqual(tables["engine_op_map_16x16_u16"]["ram_offset_in_page"], 0x3E0)
        self.assertEqual(
            manifest["can_obd2_protocol"]["example_atcaf1_commands"]["status_layout"],
            "A20301 -> E2030F08000103",
        )
        # No live table maps to the dead EM43A 0xFFFF605E / 0xFFFF6060 slots.
        self.assertFalse(
            any(t["ram_addr"] in ("0xFFFF605E", "0xFFFF6060") for t in manifest["live_tables"])
        )

        # Canonical and shared-alias Warm Ignition selectors collide as duplicates.
        with self.assertRaises(ValueError):
            port_live_sci_to_rom(
                rom,
                transport="can",
                can_sid=0xA2,
                ram_base=0xFFFF4100,
                map_table_overrides=[
                    (2, "warm_ignition_map_16x16_u8_a", wi_override),
                    (2, "warm_ignition_map_16x16_u8_b", wi_override),
                ],
            )

    def test_update_nissan_checksums_ck_std_and_ck_alt2(self):
        # Verify synthetic 512 KiB ROM with ck_std + ck_alt2 recalculation
        rom = bytearray([0xAA] * 0x80000)
        fid_off = 0x22000
        rom[fid_off : fid_off + 8] = b"SYNALT20"
        _emit_u32(rom, fid_off + 0x94, 0x008000)
        _emit_u32(rom, fid_off + 0x98, 0x07FFFF)
        plan = {
            "ck_alt2": {"start": 0x08000, "end": 0x7FFFF, "sumt": fid_off - 8, "xort": fid_off - 4},
            "ck_std": {"sumt": 0x10000, "xort": 0x10008},
        }
        res = update_nissan_checksums(rom, plan)
        self.assertIn("ck_alt2", res["updated"])
        self.assertIn("ck_std", res["updated"])
        # Confirm ck_std math manually
        sum_w, xor_w = 0, 0
        for off in range(0, len(rom), 4):
            if off in (0x10000, 0x10008):
                continue
            w = struct.unpack_from(">I", rom, off)[0]
            sum_w = (sum_w + w) & 0xFFFFFFFF
            xor_w ^= w
        self.assertEqual(u32(bytes(rom), 0x10000), sum_w)
        self.assertEqual(u32(bytes(rom), 0x10008), xor_w)

    def test_refuses_protected_directories(self):
        fx = _build_synthetic_loader80_rom()
        bad_out = ROOT_DIR / "CALIBRATIONS" / "should_never_write.bin"
        with self.assertRaises(ValueError):
            port_live_sci_to_rom(
                fx["rom"],
                table_specs=[f"0x{fx['table_addr']:05X}:64"],
                out_rom_path=bad_out,
            )

    def test_refuses_in_place_source_overwrite_and_writes_atomically(self):
        fx = _build_synthetic_loader80_rom()
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            src = td / "stock.bin"
            src.write_bytes(fx["rom"])
            with self.assertRaises(ValueError):
                port_live_sci_to_rom(
                    fx["rom"],
                    table_specs=[f"0x{fx['table_addr']:05X}:64"],
                    out_rom_path=src,
                    source_rom_path=src,
                )
            self.assertEqual(src.read_bytes(), fx["rom"])

            out = td / "ported.bin"
            patched, man = port_live_sci_to_rom(
                fx["rom"],
                table_specs=[f"0x{fx['table_addr']:05X}:64"],
                out_rom_path=out,
                source_rom_path=src,
                transport="can",
                can_sid=0xA2,
            )
            self.assertTrue(out.is_file())
            self.assertEqual(out.read_bytes(), patched)
            self.assertEqual(man["ram_layout"]["table_descriptor_count"], 1)
            self.assertEqual(man["ram_layout"]["mirror_payload_bytes_used"], 64)
            self.assertEqual(list(td.glob("*.tmp-*")), [])

    def test_workbench_cli_extract_uprev_and_port_live_sci(self):
        fx = _build_synthetic_loader80_rom()
        stock_bytes = fx["rom"]
        tuned = bytearray(stock_bytes)
        banner = b"MK-Ultra ROM Patch CLI Test\x00\x00\x00"
        tuned[0x0BE3F0 : 0x0BE3F0 + len(banner)] = banner
        _emit_words(tuned, 0x0BE3F0 + len(banner), [0x6053, 0x8811, 0x000B, 0x0009])
        tuned[0x0BE450 : 0x0BE470] = b"UPRV" + (b"\xff" * 24) + b"OSRS"
        tuned[0x0C0000 : 0x0C0040] = stock_bytes[fx["table_addr"] : fx["table_addr"] + 64]
        _emit_u32(tuned, fx["table_lit_eas"][0], 0xFFFF6040)

        wb = TOOLS_DIR / "nissan_sh705x_workbench.py"
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            stock_p = td / "stock.bin"
            tuned_p = td / "tuned.bin"
            out_rom = td / "ported.bin"
            ext_dir = td / "extracted"
            port_json = td / "port_manifest.json"
            stock_p.write_bytes(stock_bytes)
            tuned_p.write_bytes(bytes(tuned))
            base_page = bytes(stock_bytes[fx["table_addr"] : fx["table_addr"] + 64]) + bytes([0xFF] * (0x800 - 64))
            variant2 = bytearray(base_page)
            variant2[3] ^= 0x7F
            map2_p = td / "map2.bin"
            map2_p.write_bytes(bytes(variant2))
            table3 = bytes((b ^ 0x33) for b in base_page[:64])
            table3_p = td / "table3.bin"
            table3_p.write_bytes(table3)
            expected_page3 = table3 + bytes([0xFF] * (0x800 - 64))

            p1 = subprocess.run(
                [
                    sys.executable,
                    str(wb),
                    "extract-uprev",
                    str(tuned_p),
                    "--stock",
                    str(stock_p),
                    "--out-dir",
                    str(ext_dir),
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            ext_rep = json.loads(p1.stdout)
            self.assertEqual(ext_rep["banner_addr_hex"], "0x0BE3F0")
            self.assertEqual(len(ext_rep["ram_retargets"]), 1)

            p2 = subprocess.run(
                [
                    sys.executable,
                    str(wb),
                    "port-live-sci",
                    str(stock_p),
                    "--table",
                    f"0x{fx['table_addr']:05X}:64",
                    "--map-page",
                    f"2={map2_p}",
                    "--map-table",
                    f"3=@0x0={table3_p}",
                    "--out-rom",
                    str(out_rom),
                    "--json-out",
                    str(port_json),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("Ported UpRev SCI1 Live RW", p2.stdout)
            self.assertIn("Page variants: 2", p2.stdout)
            self.assertIn("Table override pages: 3", p2.stdout)
            self.assertTrue(out_rom.is_file())
            self.assertEqual(list(td.glob("*.tmp-*")), [])
            man = json.loads(port_json.read_text(encoding="utf-8"))
            self.assertEqual(man["ram_layout"]["patched_movl_literals"], 2)
            self.assertEqual(man["checksums_verified"]["ck_style1"]["status"], "OK")
            self.assertEqual(man["map_switcher"]["variant_pages"], [2])
            self.assertEqual(man["map_switcher"]["table_override_pages"], [3])
            self.assertTrue(man["map_switcher"]["pages"][1]["variant"])
            self.assertTrue(man["map_switcher"]["pages"][1]["raw_page_variant"])
            self.assertEqual(man["map_switcher"]["pages"][1]["source"], str(map2_p))
            self.assertTrue(man["map_switcher"]["pages"][2]["variant"])
            self.assertFalse(man["map_switcher"]["pages"][2]["raw_page_variant"])
            self.assertTrue(man["map_switcher"]["pages"][2]["has_table_overrides"])
            self.assertEqual(man["map_switcher"]["pages"][2]["table_overrides"][0]["source"], str(table3_p))
            page_flash = int(man["patch_layout"]["cal_page_flash_hex"], 16)
            rom_bytes = out_rom.read_bytes()
            self.assertEqual(rom_bytes[page_flash + 0x800 : page_flash + 0x1000], bytes(variant2))
            self.assertEqual(rom_bytes[page_flash + 0x1000 : page_flash + 0x1800], expected_page3)


    def test_probe_and_port_can_and_both_transports(self):
        fx = _build_synthetic_loader80_rom()
        # Probe CAN and BOTH transports on clean ROM
        for tr in ("can", "both"):
            pr = probe_mr18_port_target(
                fx["rom"],
                table_specs=[f"0x{fx['table_addr']:05X}:64"],
                transport=tr,
                can_sid=0xA2,
            )
            self.assertTrue(pr["compatible"], msg=f"Unexpected blockers for {tr}: {pr['blockers']}")
            self.assertTrue(pr["hooks"]["can_sid_dispatch"]["can_abi_verified"])
            self.assertTrue(pr["hooks"]["can_sid_dispatch"]["can_sid_slot_free"])
            self.assertEqual(pr["hooks"]["can_sid_dispatch"]["struct_base"], fx["can_struct_base"])
            self.assertEqual(pr["hooks"]["can_sid_dispatch"]["can_tx_send_fn"], fx["can_tx_send"])

        # Negative probe checks: occupied CAN SID and missing CAN dispatcher
        occ_fx = _build_synthetic_loader80_rom(occupy_can_sid=0xA2)
        pr_occ = probe_mr18_port_target(
            occ_fx["rom"],
            table_specs=[f"0x{occ_fx['table_addr']:05X}:64"],
            transport="can",
            can_sid=0xA2,
        )
        self.assertFalse(pr_occ["compatible"])
        self.assertTrue(any("already occupied" in b for b in pr_occ["blockers"]))

        no_can_fx = _build_synthetic_loader80_rom(include_can_dispatch=False)
        pr_nocan = probe_mr18_port_target(
            no_can_fx["rom"],
            table_specs=[f"0x{no_can_fx['table_addr']:05X}:64"],
            transport="both",
        )
        self.assertFalse(pr_nocan["compatible"])
        self.assertTrue(any("HCAN0" in b for b in pr_nocan["blockers"]))

        # Port transport='can' only (must leave SCI1 NRC slot untouched)
        patched_can, man_can = port_live_sci_to_rom(
            fx["rom"],
            table_specs=[f"0x{fx['table_addr']:05X}:64"],
            transport="can",
            can_sid=0xA2,
        )
        self.assertIsNone(man_can["patch_layout"]["nrc_hook_hex"])
        self.assertIsNotNone(man_can["patch_layout"]["can_handler_hex"])
        self.assertNotIn("kwp_sci1_protocol", man_can)
        self.assertIn("can_obd2_protocol", man_can)
        self.assertEqual(u32(patched_can, fx["nrc_slot_ea"]), fx["orig_nrc_fn"])

        can_hook_man = man_can["hooks_patched"]["can_sid_dispatch"]
        reloc_sb = int(can_hook_man["reloc_struct_base_hex"], 16)
        reloc_lut0 = int(can_hook_man["reloc_lut0_hex"], 16)
        reloc_lut1 = int(can_hook_man["reloc_lut1_hex"], 16)
        can_handler = int(can_hook_man["can_handler_hex"], 16)
        self.assertEqual(len(can_hook_man["patched_pool_sites"]), 6)
        self.assertEqual(u32(patched_can, 0x0B4B04), reloc_sb)
        self.assertEqual(u32(patched_can, 0x0B4B10), reloc_sb)
        self.assertEqual(u32(patched_can, 0x0B4B14), reloc_sb + 8)
        self.assertEqual(u32(patched_can, 0x0B4B18), reloc_sb + 12)
        self.assertEqual(u32(patched_can, 0x0B4B0C), reloc_lut0)
        self.assertEqual(u32(patched_can, 0x0B4B08), reloc_lut1)
        self.assertEqual(patched_can[reloc_lut1 + (0xA2 - 0x80)], 24)
        desc24 = reloc_sb + 12 + 24 * 24
        self.assertEqual(u32(patched_can, desc24 + 0), 0xE2000000)
        self.assertEqual(u32(patched_can, desc24 + 4), 0x7F800000)
        self.assertEqual(u32(patched_can, desc24 + 12), can_handler)
        cks_can = verify_all_checksums(patched_can, parse_nissan_metadata(patched_can))
        self.assertEqual(cks_can["ck_style1"]["status"], "OK")
        self.assertEqual(cks_can["cal16"]["status"], "OK")
        self.assertEqual(cks_can["main16"]["status"], "OK")

        # Port transport='both' (patches init, SCI1 NRC, AND CAN SID 0xA2)
        patched_both, man_both = port_live_sci_to_rom(
            fx["rom"],
            table_specs=[f"0x{fx['table_addr']:05X}:64"],
            transport="both",
            sid=0xA1,
            can_sid=0xA2,
        )
        self.assertIn("kwp_sci1_protocol", man_both)
        self.assertIn("can_obd2_protocol", man_both)
        self.assertEqual(u32(patched_both, fx["nrc_slot_ea"]), int(man_both["patch_layout"]["nrc_hook_hex"], 16))
        self.assertEqual(
            u32(patched_both, int(man_both["hooks_patched"]["can_sid_dispatch"]["reloc_struct_base_hex"], 16) + 12 + 24 * 24 + 12),
            int(man_both["patch_layout"]["can_handler_hex"], 16),
        )
        cks_both = verify_all_checksums(patched_both, parse_nissan_metadata(patched_both))
        self.assertEqual(cks_both["ck_style1"]["status"], "OK")
        self.assertEqual(cks_both["cal16"]["status"], "OK")
        self.assertEqual(cks_both["main16"]["status"], "OK")

        # Verify workbench CLI with --transport can and --transport both
        wb = TOOLS_DIR / "nissan_sh705x_workbench.py"
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            stock_p = td / "stock.bin"
            out_can = td / "ported_can.bin"
            out_both = td / "ported_both.bin"
            stock_p.write_bytes(fx["rom"])

            p_can = subprocess.run(
                [
                    sys.executable,
                    str(wb),
                    "port-live-sci",
                    str(stock_p),
                    "--transport",
                    "can",
                    "--can-sid",
                    "0xA2",
                    "--table",
                    f"0x{fx['table_addr']:05X}:64",
                    "--out-rom",
                    str(out_can),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("Ported UpRev CAN Live RW (SID=0xA2)", p_can.stdout)
            self.assertTrue(out_can.is_file())

            p_both = subprocess.run(
                [
                    sys.executable,
                    str(wb),
                    "port-live-sci",
                    str(stock_p),
                    "--transport",
                    "both",
                    "--table",
                    f"0x{fx['table_addr']:05X}:64",
                    "--out-rom",
                    str(out_both),
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            j_both = json.loads(p_both.stdout)
            self.assertEqual(j_both["transport"], "both")
            self.assertEqual(j_both["can_obd2_protocol"]["sid_hex"], "0xA2")
            self.assertTrue(out_both.is_file())

            # Verify every mov.l / mov.w literal pool inside can_live_rw_handler stays in [can_handler, reloc_sb)
            can_h = int(man_can["patch_layout"]["can_handler_hex"], 16)
            can_sb = int(man_can["hooks_patched"]["can_sid_dispatch"]["reloc_struct_base_hex"], 16)
            seen_l32: set[int] = set()
            seen_l16: set[int] = set()
            for pc in range(can_h, can_sb, 2):
                op = u16(patched_can, pc)
                hi = (op >> 12) & 0xF
                if hi == 0xD:
                    ea = (pc & ~3) + 4 + (op & 0xFF) * 4
                    if can_h <= ea < can_sb:
                        seen_l32.add(u32(patched_can, ea))
                elif hi == 0x9:
                    ea = pc + 4 + (op & 0xFF) * 2
                    if can_h <= ea < can_sb:
                        seen_l16.add(u16(patched_can, ea))
            can_layout = man_can["patch_layout"]
            self.assertEqual(
                seen_l32,
                {
                    int(man_can["ram_layout"]["ram_base_hex"], 16),
                    int(man_can["ram_layout"]["table_data_base_hex"], 16),
                    UPREV_RAM_GUARD_MAGIC,
                    0xFFFF3BA0,
                    fx["can_nrc_set"],
                    fx["can_tx_send"],
                    int(can_layout["cal_page_flash_hex"], 16),
                    int(can_layout["map_page_crcs_table_hex"], 16),
                    int(can_layout["crc_helper_hex"], 16),
                    int(can_layout["copy_helper_hex"], 16),
                    int(can_layout["sig_block_hex"], 16),
                    0xFFFFFF0F,
                    0x800,
                    man_can["ram_layout"]["table_count"],
                    man_can["map_switcher"]["page_count"],
                },
            )
            self.assertEqual(seen_l16, set())

            # Verify standalone uprev_live_sci_port.py CLI (probe-only & port across sci1/can/both + extract)
            standalone = TOOLS_DIR / "uprev_live_sci_port.py"
            for tr in ("sci1", "can", "both"):
                p_pr = subprocess.run(
                    [
                        sys.executable,
                        str(standalone),
                        "port",
                        str(stock_p),
                        "--transport",
                        tr,
                        "--can-sid",
                        "0xA2",
                        "--table",
                        f"0x{fx['table_addr']:05X}:64",
                        "--probe-only",
                        "--json",
                    ],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                j_pr = json.loads(p_pr.stdout)
                self.assertTrue(j_pr["compatible"])
                self.assertEqual(j_pr["transport"], tr)

            out_sa = td / "sa_both.bin"
            p_sa = subprocess.run(
                [
                    sys.executable,
                    str(standalone),
                    "port",
                    str(stock_p),
                    "--transport",
                    "both",
                    "--can-sid",
                    "0xA2",
                    "--table",
                    f"0x{fx['table_addr']:05X}:64",
                    "--out-rom",
                    str(out_sa),
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            j_sa = json.loads(p_sa.stdout)
            self.assertEqual(j_sa["transport"], "both")
            self.assertTrue(out_sa.is_file())

    def test_el19a_stage2_profile_19_slots_0x8C0_and_3_maps(self):
        rom_path = ROOT_DIR / "VERSA f501.bin"
        if not rom_path.is_file():
            self.skipTest("EL19A stock ROM not present")
        rom = rom_path.read_bytes()

        # Verify 0x0AC62 and 0x0ACA2 (Accel Fuel Comp 1A/1B) are byte-identical on stock EL19A.
        ac_a = rom[0x0AC62 : 0x0AC62 + 64]
        ac_b = rom[0x0ACA2 : 0x0ACA2 + 64]
        self.assertEqual(ac_a, ac_b)

        # Probe with el19a-stage2 profile at 0xFFFF4100 (0x900B total RAM allocation).
        probe = probe_mr18_port_target(
            rom,
            preferred_ram_base=0xFFFF4100,
            transport="both",
            can_sid=0xA2,
            profile="el19a-stage2",
        )
        self.assertTrue(probe["compatible"], msg=f"Unexpected blockers: {probe['blockers']}")
        self.assertEqual(probe["profile"], "el19a-stage2")
        self.assertEqual(probe["ram_allocation"]["allocated_bytes"], 0x900)
        self.assertEqual(probe["ram_allocation"]["max_table_bytes"], 0x8C0)
        self.assertEqual(probe["ram_allocation"]["selected_ram_base_hex"], "0xFFFF4100")

        # Port 3 maps (Page 1=Sport default, Page 2=Normal, Page 3=Ludicrous) with per-table overrides.
        wi_normal = bytes((b ^ 0x11) for b in rom[0x09C2E : 0x09C2E + 256])
        wi_ludicrous = bytes((b ^ 0x22) for b in rom[0x09C2E : 0x09C2E + 256])
        ac_normal = bytes((b ^ 0x33) for b in ac_a)
        th_ludicrous = bytes((b ^ 0x44) for b in rom[0x0CD56 : 0x0CD56 + 512])

        patched, man = port_live_sci_to_rom(
            rom,
            transport="both",
            sid=0xA1,
            can_sid=0xA2,
            ram_base=0xFFFF4100,
            profile="el19a-stage2",
            map_page_count=3,
            map_table_overrides=[
                (2, "warm_ignition_map_16x16_u8_a", wi_normal),
                (2, "accel_fuel_comp_1b_8x8_u8", ac_normal),
                (3, "warm_ignition_map_16x16_u8_b", wi_ludicrous),
                (3, "throttle_map_16x16_u16_b", th_ludicrous),
            ],
        )
        rl = man["ram_layout"]
        self.assertEqual(rl["ram_base_hex"], "0xFFFF4100")
        self.assertEqual(rl["ram_end_exclusive_hex"], "0xFFFF4A00")
        self.assertEqual(rl["table_count"], 22)
        self.assertEqual(rl["table_descriptor_count"], 19)
        self.assertEqual(rl["mirror_payload_bytes_used"], 2144)
        self.assertEqual(rl["mirror_payload_bytes_free"], 96)
        self.assertEqual(rl["patched_movl_literals"], 41)
        self.assertEqual(sum(t["movl_site_count"] for t in man["live_tables"]), 59)

        pl = man["patch_layout"]
        self.assertEqual(pl["cal_page_bytes"], 0x8C0)
        self.assertEqual(pl["cal_pages_total_bytes"], 3 * 0x8C0)

        ms = man["map_switcher"]
        self.assertEqual(ms["page_count"], 3)
        self.assertEqual(ms["page_size_bytes"], 0x8C0)
        self.assertEqual(ms["flash_page_rule"], "page_addr + (map_index - 1) * 0x8C0")
        self.assertEqual(ms["table_override_pages"], [2, 3])
        self.assertEqual(
            man["can_obd2_protocol"]["example_atcaf1_commands"]["status_layout"],
            "A20301 -> E2031308C00103",
        )

        # Shared pairs reuse canonical RAM addresses; retargeted mov.l sites resolve to exact RAM addresses.
        tables = {t["label"]: t for t in man["live_tables"]}
        self.assertEqual(tables["warm_ignition_map_16x16_u8_a"]["ram_offset_in_page"], 0)
        self.assertEqual(
            tables["warm_ignition_map_16x16_u8_a"]["ram_addr"],
            tables["warm_ignition_map_16x16_u8_b"]["ram_addr"],
        )
        self.assertEqual(
            tables["accel_fuel_comp_1a_8x8_u8"]["ram_addr"],
            tables["accel_fuel_comp_1b_8x8_u8"]["ram_addr"],
        )
        self.assertEqual(
            tables["throttle_map_16x16_u16_a"]["ram_addr"],
            tables["throttle_map_16x16_u16_b"]["ram_addr"],
        )
        self.assertEqual(tables["throttle_map_16x16_u16_a"]["ram_offset_in_page"], 1632)
        self.assertEqual(tables["throttle_map_16x16_u16_a"]["ram_offset_in_page"] + 512, 2144)

        for tm in man["live_tables"]:
            ram_a = int(tm["ram_addr"], 16)
            for lit_hex in tm["movl_sites_hex"]:
                self.assertEqual(u32(patched, int(lit_hex, 16)), ram_a)

        # Canonical/alias duplicate check works on shared accel pair as well.
        with self.assertRaises(ValueError):
            port_live_sci_to_rom(
                rom,
                transport="can",
                ram_base=0xFFFF4100,
                profile="el19a-stage2",
                map_page_count=3,
                map_table_overrides=[
                    (2, "accel_fuel_comp_1a_8x8_u8", ac_normal),
                    (2, "accel_fuel_comp_1b_8x8_u8", ac_normal),
                ],
            )

        # Verify CLI parity on workbench (--profile, --page-size, --map-count) + `+` alias syntax.
        wb = TOOLS_DIR / "nissan_sh705x_workbench.py"
        standalone = TOOLS_DIR / "uprev_live_sci_port.py"
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            p_wb = subprocess.run(
                [
                    sys.executable,
                    str(wb),
                    "port-live-sci",
                    str(rom_path),
                    "--profile",
                    "el19a-stage2",
                    "--page-size",
                    "0x8C0",
                    "--map-count",
                    "3",
                    "--ram-base",
                    "0xFFFF4100",
                    "--transport",
                    "can",
                    "--probe-only",
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            j_wb = json.loads(p_wb.stdout)
            self.assertTrue(j_wb["compatible"])
            self.assertEqual(j_wb["ram_allocation"]["allocated_bytes"], 0x900)
            self.assertEqual(j_wb["ram_allocation"]["max_table_bytes"], 0x8C0)
            self.assertEqual(len(j_wb["matched_tables"]), 22)

            out_plus = td / "plus_alias.bin"
            p_sa = subprocess.run(
                [
                    sys.executable,
                    str(standalone),
                    "port",
                    str(rom_path),
                    "--ram-base",
                    "0xFFFF4100",
                    "--transport",
                    "can",
                    "--map-count",
                    "3",
                    "--page-size",
                    "0x8C0",
                    "--table",
                    "0x09C2E+0x09DAE:256",
                    "--table",
                    "0x0CD56+0x11FC4:512",
                    "--out-rom",
                    str(out_plus),
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            j_sa = json.loads(p_sa.stdout)
            self.assertEqual(j_sa["ram_layout"]["table_count"], 4)
            self.assertEqual(j_sa["ram_layout"]["table_descriptor_count"], 2)
            self.assertEqual(j_sa["ram_layout"]["mirror_payload_bytes_used"], 768)
            self.assertTrue(out_plus.is_file())

    def test_sh2_emulator_stage2_boot_crc_live_rw_and_map_switch(self):
        """Execute actual assembled SH-2 opcodes of patched EL19A Stage-2 ROM."""
        rom_path = ROOT_DIR / "VERSA f501.bin"
        if not rom_path.is_file():
            self.skipTest("EL19A stock ROM not present")
        stock = rom_path.read_bytes()

        wi_sport = stock[0x09C2E : 0x09C2E + 256]
        wi_normal = bytes((b ^ 0x15) for b in wi_sport)
        wi_ludicrous = bytes((b ^ 0x2A) for b in wi_sport)
        th_sport = stock[0x0CD56 : 0x0CD56 + 512]
        th_ludicrous = bytes((b ^ 0x55) for b in th_sport)

        patched, man = port_live_sci_to_rom(
            stock,
            transport="can",
            can_sid=0xA2,
            ram_base=0xFFFF4100,
            profile="el19a-stage2",
            map_page_count=3,
            map_table_overrides=[
                (2, "warm_ignition_map_16x16_u8_a", wi_normal),
                (3, "warm_ignition_map_16x16_u8_a", wi_ludicrous),
                (3, "throttle_map_16x16_u16_a", th_ludicrous),
            ],
        )

        probe = probe_mr18_port_target(
            stock,
            preferred_ram_base=0xFFFF4100,
            transport="can",
            can_sid=0xA2,
            profile="el19a-stage2",
        )
        can_hooks = probe["hooks"]["can_sid_dispatch"]
        ch_var_addr = int(can_hooks["ch_var_addr"])
        nrc_set_fn = int(can_hooks["can_nrc_set_fn"])
        tx_send_fn = int(can_hooks["can_tx_send_fn"])
        orig_init_fn = int(probe["hooks"]["init_wrapper"]["orig_init_fn"])
        rx_buf_addr = 0xFFFF3BA5

        class MiniSh2Emu:
            def __init__(self, rom_bytes: bytes) -> None:
                self.rom = bytearray(rom_bytes)
                self.ram = bytearray(0xC000)  # covers 0xFFFF0000..0xFFFFBFFF
                self.r = [0] * 16
                self.pc = 0
                self.pr = 0
                self.sr = 0x00000000
                self.gbr = 0
                self.sent_frames: list[tuple[int, int, bytes]] = []
                self.nrcs: list[tuple[int, int]] = []
                self.orig_init_calls = 0

            @staticmethod
            def _s8(v: int) -> int:
                v &= 0xFF
                return v - 0x100 if (v & 0x80) else v

            @staticmethod
            def _s12(v: int) -> int:
                v &= 0xFFF
                return v - 0x1000 if (v & 0x800) else v

            def _ram_off(self, addr: int) -> int:
                addr &= 0xFFFFFFFF
                if 0xFFFF0000 <= addr < 0xFFFFC000:
                    return addr - 0xFFFF0000
                raise AssertionError(f"RAM address out of bounds: 0x{addr:08X}")

            def rd8(self, addr: int) -> int:
                addr &= 0xFFFFFFFF
                if addr < len(self.rom):
                    return self.rom[addr]
                return self.ram[self._ram_off(addr)]

            def rd16(self, addr: int) -> int:
                addr &= 0xFFFFFFFF
                if addr < len(self.rom):
                    return struct.unpack_from(">H", self.rom, addr)[0]
                return struct.unpack_from(">H", self.ram, self._ram_off(addr))[0]

            def rd32(self, addr: int) -> int:
                addr &= 0xFFFFFFFF
                if addr < len(self.rom):
                    return struct.unpack_from(">I", self.rom, addr)[0]
                return struct.unpack_from(">I", self.ram, self._ram_off(addr))[0]

            def wr8(self, addr: int, val: int) -> None:
                self.ram[self._ram_off(addr)] = val & 0xFF

            def wr16(self, addr: int, val: int) -> None:
                struct.pack_into(">H", self.ram, self._ram_off(addr), val & 0xFFFF)

            def wr32(self, addr: int, val: int) -> None:
                struct.pack_into(">I", self.ram, self._ram_off(addr), val & 0xFFFFFFFF)

            def _set_t(self, bit: int) -> None:
                self.sr = (self.sr & ~1) | (1 if bit else 0)

            def _step_insn(self, pc: int) -> int:
                op = self.rd16(pc)
                hi = (op >> 12) & 0xF
                n = (op >> 8) & 0xF
                m = (op >> 4) & 0xF
                lo = op & 0xF

                if op == 0x0009:  # nop
                    return pc + 2
                if op == 0x000B:  # rts (handled via delay slot by caller if needed, here direct helper)
                    return None  # sentinel
                if op == 0x0002:  # stc sr, r0
                    self.r[0] = self.sr
                    return pc + 2
                if hi == 0x0 and lo == 0x9 and m == 0x2:  # movt rn
                    self.r[n] = self.sr & 1
                    return pc + 2
                if hi == 0xE:  # mov #imm, rn
                    self.r[n] = self._s8(op) & 0xFFFFFFFF
                    return pc + 2
                if hi == 0x7:  # add #imm, rn
                    self.r[n] = (self.r[n] + self._s8(op)) & 0xFFFFFFFF
                    return pc + 2
                if hi == 0x9:  # mov.w @(disp,pc), rn
                    ea = pc + 4 + (op & 0xFF) * 2
                    val = self.rd16(ea)
                    self.r[n] = (val - 0x10000 if (val & 0x8000) else val) & 0xFFFFFFFF
                    return pc + 2
                if hi == 0xD:  # mov.l @(disp,pc), rn
                    ea = (pc & ~3) + 4 + (op & 0xFF) * 4
                    self.r[n] = self.rd32(ea)
                    return pc + 2
                if hi == 0x6:
                    if lo == 0x0:  # mov.b @rm, rn
                        v = self.rd8(self.r[m])
                        self.r[n] = (v - 0x100 if (v & 0x80) else v) & 0xFFFFFFFF
                    elif lo == 0x1:  # mov.w @rm, rn
                        v = self.rd16(self.r[m])
                        self.r[n] = (v - 0x10000 if (v & 0x8000) else v) & 0xFFFFFFFF
                    elif lo == 0x2:  # mov.l @rm, rn
                        self.r[n] = self.rd32(self.r[m])
                    elif lo == 0x3:  # mov rm, rn
                        self.r[n] = self.r[m]
                    elif lo == 0x6:  # mov.l @rm+, rn
                        self.r[n] = self.rd32(self.r[m])
                        self.r[m] = (self.r[m] + 4) & 0xFFFFFFFF
                    elif lo == 0x7:  # not rm, rn
                        self.r[n] = (~self.r[m]) & 0xFFFFFFFF
                    elif lo == 0xC:  # extu.b rm, rn
                        self.r[n] = self.r[m] & 0xFF
                    elif lo == 0xD:  # extu.w rm, rn
                        self.r[n] = self.r[m] & 0xFFFF
                    else:
                        raise AssertionError(f"Unimplemented 0x6xxx opcode 0x{op:04X} @ 0x{pc:06X}")
                    return pc + 2
                if hi == 0x2:
                    if lo == 0x0:  # mov.b rm, @rn
                        self.wr8(self.r[n], self.r[m])
                    elif lo == 0x1:  # mov.w rm, @rn
                        self.wr16(self.r[n], self.r[m])
                    elif lo == 0x2:  # mov.l rm, @rn
                        self.wr32(self.r[n], self.r[m])
                    elif lo == 0x6:  # mov.l rm, @-rn
                        self.r[n] = (self.r[n] - 4) & 0xFFFFFFFF
                        self.wr32(self.r[n], self.r[m])
                    elif lo == 0x8:  # tst rm, rn
                        self._set_t((self.r[n] & self.r[m]) == 0)
                    elif lo == 0x9:  # and rm, rn
                        self.r[n] &= self.r[m]
                    elif lo == 0xA:  # xor rm, rn
                        self.r[n] ^= self.r[m]
                    elif lo == 0xB:  # or rm, rn
                        self.r[n] |= self.r[m]
                    else:
                        raise AssertionError(f"Unimplemented 0x2xxx opcode 0x{op:04X} @ 0x{pc:06X}")
                    return pc + 2
                if hi == 0x5:  # mov.l @(disp, rm), rn
                    self.r[n] = self.rd32(self.r[m] + lo * 4)
                    return pc + 2
                if hi == 0x1:  # mov.l rm, @(disp, rn)
                    self.wr32(self.r[n] + lo * 4, self.r[m])
                    return pc + 2
                if hi == 0x8:
                    sub = (op >> 8) & 0xF
                    disp = op & 0xF
                    if sub == 0x0:  # mov.b r0, @(disp, rn)
                        self.wr8(self.r[m] + disp, self.r[0])
                        return pc + 2
                    if sub == 0x4:  # mov.b @(disp, rm), r0
                        v = self.rd8(self.r[m] + disp)
                        self.r[0] = (v - 0x100 if (v & 0x80) else v) & 0xFFFFFFFF
                        return pc + 2
                    if sub == 0x5:  # mov.w @(disp, rm), r0
                        v = self.rd16(self.r[m] + disp * 2)
                        self.r[0] = (v - 0x10000 if (v & 0x8000) else v) & 0xFFFFFFFF
                        return pc + 2
                    if sub == 0x8:  # cmp/eq #imm, r0
                        self._set_t(self.r[0] == (self._s8(op) & 0xFFFFFFFF))
                        return pc + 2
                    if sub in (0x9, 0xB):  # bt / bf
                        take = ((self.sr & 1) == 1) if sub == 0x9 else ((self.sr & 1) == 0)
                        return (pc + 4 + self._s8(op) * 2) if take else (pc + 2)
                    raise AssertionError(f"Unimplemented 0x8xxx opcode 0x{op:04X} @ 0x{pc:06X}")
                if hi == 0x3:
                    if lo == 0x0:  # cmp/eq rm, rn
                        self._set_t(self.r[n] == self.r[m])
                    elif lo == 0x2:  # cmp/hs rm, rn
                        self._set_t(self.r[n] >= self.r[m])
                    elif lo == 0x6:  # cmp/hi rm, rn
                        self._set_t(self.r[n] > self.r[m])
                    elif lo == 0xC:  # add rm, rn
                        self.r[n] = (self.r[n] + self.r[m]) & 0xFFFFFFFF
                    else:
                        raise AssertionError(f"Unimplemented 0x3xxx opcode 0x{op:04X} @ 0x{pc:06X}")
                    return pc + 2
                if hi == 0x4:
                    sub = op & 0xFF
                    if sub == 0x00:  # shll rn
                        self._set_t((self.r[n] >> 31) & 1)
                        self.r[n] = (self.r[n] << 1) & 0xFFFFFFFF
                    elif sub == 0x08:  # shll2 rn
                        self.r[n] = (self.r[n] << 2) & 0xFFFFFFFF
                    elif sub == 0x09:  # shlr2 rn
                        self.r[n] = (self.r[n] >> 2) & 0xFFFFFFFF
                    elif sub == 0x0E:  # ldc rm, sr
                        self.sr = self.r[n] & 0x3F3
                    elif sub == 0x10:  # dt rn
                        self.r[n] = (self.r[n] - 1) & 0xFFFFFFFF
                        self._set_t(self.r[n] == 0)
                    elif sub == 0x18:  # shll8 rn
                        self.r[n] = (self.r[n] << 8) & 0xFFFFFFFF
                    elif sub == 0x19:  # shlr8 rn
                        self.r[n] = (self.r[n] >> 8) & 0xFFFFFFFF
                    elif sub == 0x22:  # sts.l pr, @-rn
                        self.r[n] = (self.r[n] - 4) & 0xFFFFFFFF
                        self.wr32(self.r[n], self.pr)
                    elif sub == 0x26:  # lds.l @rm+, pr
                        self.pr = self.rd32(self.r[n])
                        self.r[n] = (self.r[n] + 4) & 0xFFFFFFFF
                    elif sub == 0x29:  # shlr16 rn
                        self.r[n] = (self.r[n] >> 16) & 0xFFFFFFFF
                    else:
                        raise AssertionError(f"Unimplemented 0x4xxx opcode 0x{op:04X} @ 0x{pc:06X}")
                    return pc + 2
                if hi == 0xC:
                    sub = (op >> 8) & 0xF
                    imm = op & 0xFF
                    if sub == 0x8:  # tst #imm, r0
                        self._set_t((self.r[0] & imm) == 0)
                    elif sub == 0x9:  # and #imm, r0
                        self.r[0] &= imm
                    elif sub == 0xB:  # or #imm, r0
                        self.r[0] |= imm
                    else:
                        raise AssertionError(f"Unimplemented 0xCxxx opcode 0x{op:04X} @ 0x{pc:06X}")
                    return pc + 2
                if hi == 0xA:  # bra disp
                    target = pc + 4 + self._s12(op) * 2
                    d_res = self._step_insn(pc + 2)
                    assert d_res is not None
                    return target
                raise AssertionError(f"Unimplemented SH-2 opcode 0x{op:04X} @ 0x{pc:06X}")

            def call(self, entry: int, *, stop_addrs: set[int] | None = None, max_steps: int = 80000) -> int:
                sentinel = 0xFFFFFFFC
                ret_stack: list[int] = [sentinel]
                self.pr = sentinel
                pc = entry
                stop_set = stop_addrs or set()
                for _ in range(max_steps):
                    if pc == sentinel:
                        return pc
                    if pc == orig_init_fn:
                        self.orig_init_calls += 1
                        pc = self.pr
                        continue
                    if pc == nrc_set_fn:
                        self.nrcs.append((self.r[4] & 0xFF, self.r[5] & 0xFF))
                        pc = self.pr
                        continue
                    if pc == tx_send_fn:
                        ch = self.r[4] & 0xFF
                        ln = self.r[5] & 0xFFFF
                        payload = bytes(self.ram[self._ram_off(rx_buf_addr) : self._ram_off(rx_buf_addr) + ln])
                        self.sent_frames.append((ch, ln, payload))
                        pc = self.pr
                        continue
                    if pc in stop_set:
                        return pc

                    op = self.rd16(pc)
                    if op == 0x000B:  # rts + delay slot
                        target = self.pr
                        d_res = self._step_insn(pc + 2)
                        assert d_res is not None
                        pc = target
                        if ret_stack:
                            ret_stack.pop()
                        continue
                    if (op & 0xF0FF) == 0x400B:  # jsr @rn + delay slot
                        target = self.r[(op >> 8) & 0xF]
                        self.pr = pc + 4
                        ret_stack.append(self.pr)
                        d_res = self._step_insn(pc + 2)
                        assert d_res is not None
                        pc = target
                        continue
                    if (op & 0xF0FF) == 0x402B:  # jmp @rn + delay slot
                        target = self.r[(op >> 8) & 0xF]
                        d_res = self._step_insn(pc + 2)
                        assert d_res is not None
                        pc = target
                        continue
                    nxt = self._step_insn(pc)
                    assert nxt is not None
                    pc = nxt
                raise AssertionError(f"Exceeded max steps ({max_steps}) at PC=0x{pc:06X}")

        init_hook = int(man["patch_layout"]["init_hook_hex"], 16)
        can_handler = int(man["patch_layout"]["can_handler_hex"], 16)
        ram_base = int(man["ram_layout"]["ram_base_hex"], 16)
        ram_data_base = int(man["ram_layout"]["table_data_base_hex"], 16)

        emu = MiniSh2Emu(patched)
        emu.r[15] = 0xFFFF8000
        emu.r[4], emu.r[5], emu.r[6], emu.r[7] = 0x11112222, 0x33334444, 0x55556666, 0x77778888
        emu.wr8(ch_var_addr, 0x05)

        # 1. Cold boot executes init_ram_copy_hook -> copies 0x8C0 bytes of Page 1 (Sport) & verifies CRC-32.
        emu.call(init_hook)
        self.assertEqual(emu.orig_init_calls, 1)
        self.assertEqual((emu.r[4], emu.r[5], emu.r[6], emu.r[7], emu.r[15]),
                         (0x11112222, 0x33334444, 0x55556666, 0x77778888, 0xFFFF8000))
        self.assertEqual(emu.rd32(ram_base + 0), 1)
        self.assertEqual(emu.rd32(ram_base + 4), UPREV_RAM_GUARD_MAGIC)
        self.assertEqual(emu.rd32(ram_base + 8), int(man["map_switcher"]["pages"][0]["crc32_hex"], 16))
        self.assertEqual(emu.rd32(ram_base + 12), 1)
        p1_off = emu._ram_off(ram_data_base)
        self.assertEqual(bytes(emu.ram[p1_off : p1_off + 256]), wi_sport)
        self.assertEqual(bytes(emu.ram[p1_off + 1632 : p1_off + 1632 + 512]), th_sport)

        def send_can(req: bytes) -> tuple[list[tuple[int, int]], list[tuple[int, int, bytes]]]:
            emu.nrcs.clear()
            emu.sent_frames.clear()
            for idx, b in enumerate(req):
                emu.wr8(rx_buf_addr + idx, b)
            emu.r[4] = rx_buf_addr
            emu.r[5] = len(req)
            emu.r[10], emu.r[11], emu.r[12], emu.r[13], emu.r[14] = 0xAA, 0xBB, 0xCC, 0xDD, 0xEE
            emu.sr = 0x00000020  # non-zero initial SR IMASK=2 to verify SR restore
            emu.call(can_handler)
            self.assertEqual((emu.r[10], emu.r[11], emu.r[12], emu.r[13], emu.r[14]),
                             (0xAA, 0xBB, 0xCC, 0xDD, 0xEE))
            self.assertEqual(emu.sr & 0xF0, 0x20)
            self.assertEqual(emu.r[15], 0xFFFF8000)
            return list(emu.nrcs), list(emu.sent_frames)

        # 2. Subcommands 0x03, 0x05, 0x06, 0x07 (including descriptor #18 near top of 0x8C0 window).
        nrcs, frames = send_can(b"\x03")
        self.assertEqual(nrcs, [])
        self.assertEqual(frames[0], (5, 6, b"\x03\x01" + struct.pack(">I", ram_data_base)))

        nrcs, frames = send_can(b"\x03\x01")
        self.assertEqual(frames[0], (5, 6, bytes.fromhex("031308C00103")))

        nrcs, frames = send_can(b"\x05")
        self.assertEqual(frames[0], (5, 6, b"\x05\x01\x01\x03\x01\x01"))

        for page_i, pg in enumerate(man["map_switcher"]["pages"], start=1):
            nrcs, frames = send_can(bytes([0x06, page_i]))
            self.assertEqual(frames[0], (5, 6, bytes([0x06, page_i]) + struct.pack(">I", int(pg["crc32_hex"], 16))))

        nrcs, frames = send_can(b"\x07\x12")  # descriptor 18 = throttle_map_16x16_u16_a @ +1632, len 512
        self.assertEqual(frames[0], (5, 6, struct.pack(">BBHH", 0x07, 18, 1632, 512)))
        nrcs, frames = send_can(b"\x07\x13")  # out of range (>= 19) -> NRC 0x31
        self.assertEqual(nrcs, [(5, 0x31)])

        # 3. Live 2-byte write & readback at top of 0x8C0 mirror (>= 0x800, offset 2142 = 0x85E)
        nrcs, frames = send_can(b"\x12\x00\x08\x5E\xCA\xFE")
        self.assertEqual(nrcs, [])
        self.assertEqual(frames[0], (5, 6, b"\x12\x00\xCA\xFE\x00\x00"))
        nrcs, frames = send_can(b"\x11\x00\x08\x5E")
        self.assertEqual(frames[0], (5, 6, b"\x11\x00\xCA\xFE\x00\x00"))

        # Boundary check: 2-byte read at 0x8C0 exceeds 0x8C0 -> NRC 0x31
        nrcs, _ = send_can(b"\x11\x00\x08\xC0")
        self.assertEqual(nrcs, [(5, 0x31)])

        # 4. Warm restart preserves live RAM edit at +0x85E
        emu.call(init_hook)
        self.assertEqual(emu.rd16(ram_data_base + 0x85E), 0xCAFE)

        # 5. Subcommand 0x04 map toggle/select across 3 maps of stride 0x8C0 (Sport -> Normal -> Ludicrous -> Sport)
        nrcs, frames = send_can(b"\x04\x02")  # select Page 2 (Normal)
        self.assertEqual(nrcs, [])
        self.assertEqual(frames[0], (5, 6, b"\x04\x00\x02\x01\x03\x01"))
        self.assertEqual(bytes(emu.ram[p1_off : p1_off + 256]), wi_normal)
        self.assertEqual(emu.rd32(ram_base + 0), 2)
        self.assertEqual(emu.rd32(ram_base + 8), int(man["map_switcher"]["pages"][1]["crc32_hex"], 16))

        nrcs, frames = send_can(b"\x04\x00")  # toggle 2 -> 3 (Ludicrous)
        self.assertEqual(frames[0], (5, 6, b"\x04\x00\x03\x02\x03\x01"))
        self.assertEqual(bytes(emu.ram[p1_off : p1_off + 256]), wi_ludicrous)
        self.assertEqual(bytes(emu.ram[p1_off + 1632 : p1_off + 1632 + 512]), th_ludicrous)

        nrcs, frames = send_can(b"\x04\x00")  # toggle wraps 3 -> 1 (Sport)
        self.assertEqual(frames[0], (5, 6, b"\x04\x00\x01\x03\x03\x01"))
        self.assertEqual(bytes(emu.ram[p1_off : p1_off + 256]), wi_sport)

        # 6. Corrupted Page 2 CRC in flash rejects switch with NRC 0x22 without clobbering Page 1 RAM
        page2_flash = int(man["map_switcher"]["pages"][1]["flash_addr_hex"], 16)
        emu.rom[page2_flash + 10] ^= 0xFF
        nrcs, _ = send_can(b"\x04\x02")
        self.assertEqual(nrcs, [(5, 0x22)])
        self.assertEqual(bytes(emu.ram[p1_off : p1_off + 256]), wi_sport)
        self.assertEqual(emu.rd32(ram_base + 0), 1)


if __name__ == "__main__":
    unittest.main()
