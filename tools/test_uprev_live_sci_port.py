#!/usr/bin/env python3
"""
Synthetic unit & CLI integration tests for UpRev live-SCI1 patch extraction
and MR18 porting (`tools/uprev_live_sci_port.py`, `tools/nissan_sh705x_workbench.py`).

Uses only in-memory / TemporaryDirectory synthetic SH-2 ROM fixtures (no real ROMs).
"""
from __future__ import annotations

import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
ROOT_DIR = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from sh705x_rom_loader import parse_nissan_metadata  # noqa: E402
from uprev_live_sci_port import (  # noqa: E402
    UPREV_RAM_GUARD_MAGIC,
    build_relocated_live_sci_patch,
    extract_uprev_patch_bundle,
    find_free_ram_windows,
    is_ram_window_free,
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

        # Check flash copy matches original table bytes & guard literal in assembled init hook
        page_flash = int(manifest["patch_layout"]["cal_page_flash_hex"], 16)
        self.assertEqual(
            patched[page_flash : page_flash + 64],
            fx["rom"][fx["table_addr"] : fx["table_addr"] + 64],
        )

        # Verify PC-relative literal pool entries inside assembled init_hook and nrc_hook
        # Verify exact mov.l targets inside init_ram_copy_hook -> [ram_base, magic, page_flash, orig_init]
        seen_init_lits: list[int] = []
        for pc in range(new_init, new_nrc, 2):
            op = u16(patched, pc)
            if (op & 0xF000) == 0xD000:
                ea = (pc & ~3) + 4 + (op & 0xFF) * 4
                seen_init_lits.append(u32(patched, ea))
        self.assertEqual(
            seen_init_lits,
            [0xFFFF6800, UPREV_RAM_GUARD_MAGIC, page_flash, fx["orig_init_fn"]],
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
            self.assertTrue(out_rom.is_file())
            man = json.loads(port_json.read_text(encoding="utf-8"))
            self.assertEqual(man["ram_layout"]["patched_movl_literals"], 2)
            self.assertEqual(man["checksums_verified"]["ck_style1"]["status"], "OK")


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
            self.assertEqual(
                seen_l32,
                {
                    int(man_can["ram_layout"]["ram_base_hex"], 16),
                    int(man_can["ram_layout"]["table_data_base_hex"], 16),
                    UPREV_RAM_GUARD_MAGIC,
                    0xFFFF3BA0,
                    fx["can_nrc_set"],
                    fx["can_tx_send"],
                },
            )
            self.assertEqual(
                seen_l16,
                {
                    man_can["patch_layout"]["cal_page_bytes"],
                    man_can["ram_layout"]["table_count"],
                },
            )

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


if __name__ == "__main__":
    unittest.main()
