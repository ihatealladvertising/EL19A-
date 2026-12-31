#!/usr/bin/env python3
"""
UpRev Osiris Live-Tuning Patch Extractor & MR18 SCI1 Porting Engine
(`tools/uprev_live_sci_port.py`)

Extracts the MK-Ultra / UpRev resident patch blocks from a tuned SH7058 ROM
(such as `EM43A.OsirisROM`) and ports the core real-time live calibration
read/write engine over SCI1 (KWP2000 SID 0xA1 subcommands 0x01/0x02/0x03 plus
boot/periodic RAM calibration page copy) onto compatible 1 MiB SH7058 LOADER80
MR18 ROMs (e.g., `VERSA f501.bin` / `EL19A`, `23710-EL13A`, `23710-8W83B`).

Explicit safety checks:
- Scans every `mov.l` literal, `mov.w` sign-extended literal, and `ldc rN,gbr`
  window across the entire target ROM before allocating the live RAM buffer.
- Never overwrites source ROMs, `CALIBRATIONS/`, or `FINDINGS/`.
- Verifies all relocated SH-2 instructions, PC-relative offsets, and Nissan
  checksums (`ck_style1` / `ck_std`, `ck_alt2`, `LOADER80` `cal16` & `main16`).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import struct
import sys
import zlib
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple, Union

TOOLS_DIR = Path(__file__).resolve().parent
ROOT_DIR = TOOLS_DIR.parent
for _p in (str(TOOLS_DIR), str(ROOT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from sh705x_rom_loader import load_any_rom, parse_nissan_metadata  # noqa: E402
from sh7058_cross_rom_scanner import discover_helpers, extract_calls  # noqa: E402

try:
    from lib.romtool.processors.sh705x import resolve_pc_relative_pool, u16, u32  # noqa: E402
except ImportError:  # pragma: no cover - fallback when tools/ imported standalone
    def u16(rom: bytes, pc: int) -> int:
        return struct.unpack(">H", rom[pc : pc + 2])[0]

    def u32(rom: bytes, pc: int) -> int:
        return struct.unpack(">I", rom[pc : pc + 4])[0]


UPREV_BANNER_PREFIX = b"MK-Ultra ROM Patch"
UPREV_RAM_GUARD_MAGIC = 0xAA5555AA
UPREV_DEFAULT_SID = 0xA1
UPREV_DEFAULT_CAN_SID = 0xA2
UPREV_VALID_TRANSPORTS = ("sci1", "can", "both")
UPREV_HDR_SIZE = 0x40
UPREV_MAP_PAGE_BYTES = 0x800
UPREV_MAX_CONTIGUOUS_PAGE_BYTES = 0x8C0
UPREV_MAX_PAGE_BYTES = 0xFFFC
UPREV_DEFAULT_MAP_PAGES = 5
UPREV_LEGACY_DESCRIPTORS = 16
UPREV_MAX_DESCRIPTORS = 32
UPREV_RAM_ALLOC_BYTES = UPREV_HDR_SIZE + UPREV_MAP_PAGE_BYTES
UPREV_VALID_PROFILES = ("em43a", "el19a-stage2")
# RAM header layout (relative to ram_base):
#   +0x00 u32 active_map (0 = not ready, 1..5 = active flash page)
#   +0x04 u32 guard magic (0xAA5555AA; written last so it implies a verified copy)
#   +0x08 u32 CRC32 of the active mirrored page (standard zlib/IEEE CRC-32)
#   +0x0C u32 state (0 = fault/not ready, 1 = ready/CRC-verified)
_M32 = 0xFFFFFFFF


def validate_map_page_size(page_size: int) -> int:
    """Validate 4-byte-aligned live mirror page size (`4 .. 0xFFFC`)."""
    ps = int(page_size)
    if ps < 4 or ps > UPREV_MAX_PAGE_BYTES or ps % 4 != 0:
        raise ValueError(
            f"page_size 0x{ps:X} ({ps}B) must be 4-byte aligned in 4..0x{UPREV_MAX_PAGE_BYTES:X}"
        )
    return ps


# Curated 19-descriptor (22-surface, 2,144 B aligned inside 0x8C0 B) Stage-2 live pool for EL19A.
EL19A_STAGE2_SLOT_SPECS: List[Dict[str, Any]] = [
    {"label": "warm_ignition_map_16x16_u8_a", "target_addr": 0x009C2E, "byte_length": 256, "shared_with_prev": False},
    {"label": "warm_ignition_map_16x16_u8_b", "target_addr": 0x009DAE, "byte_length": 256, "shared_with_prev": True},
    {"label": "ign_advance_ceiling_8x8_u8", "target_addr": 0x00A0F2, "byte_length": 64, "shared_with_prev": False},
    {"label": "mbt_flame_speed_4x4_u8", "target_addr": 0x00A0E2, "byte_length": 16, "shared_with_prev": False},
    {"label": "ign_clamp_thresh_4x4_u8", "target_addr": 0x00AC12, "byte_length": 16, "shared_with_prev": False},
    {"label": "vtc_intake_cam_a_8x8_u8", "target_addr": 0x00A342, "byte_length": 64, "shared_with_prev": False},
    {"label": "vtc_intake_cam_b_8x8_u8", "target_addr": 0x00A382, "byte_length": 64, "shared_with_prev": False},
    {"label": "engine_op_curve_64x1_u16", "target_addr": 0x00FEE0, "byte_length": 128, "shared_with_prev": False},
    {"label": "fuel_comp_map_16x16_u8", "target_addr": 0x00A552, "byte_length": 256, "shared_with_prev": False},
    {"label": "op_corr_map_8x8_u8", "target_addr": 0x00AB22, "byte_length": 64, "shared_with_prev": False},
    {"label": "warm_fuel_enrich_4x4_u8", "target_addr": 0x00A652, "byte_length": 16, "shared_with_prev": False},
    {"label": "accel_fuel_comp_1a_8x8_u8", "target_addr": 0x00AC62, "byte_length": 64, "shared_with_prev": False},
    {"label": "accel_fuel_comp_1b_8x8_u8", "target_addr": 0x00ACA2, "byte_length": 64, "shared_with_prev": True},
    {"label": "iat_comp_map_8x8_u8", "target_addr": 0x00A8A2, "byte_length": 64, "shared_with_prev": False},
    {"label": "afr_target_curve_a_1x16_u16", "target_addr": 0x00F692, "byte_length": 32, "shared_with_prev": False},
    {"label": "mabfcmpv_afr_clamp_u16", "target_addr": 0x009106, "byte_length": 2, "shared_with_prev": False},
    {"label": "air_charge_100_load_u16", "target_addr": 0x0097F4, "byte_length": 2, "shared_with_prev": False},
    {"label": "op_model_q15_gain_u16", "target_addr": 0x0094EE, "byte_length": 2, "shared_with_prev": False},
    {"label": "mafhmax_upper_bound_u16", "target_addr": 0x00913A, "byte_length": 2, "shared_with_prev": False},
    {"label": "engine_op_map_16x16_u16", "target_addr": 0x00D8D6, "byte_length": 512, "shared_with_prev": False},
    {"label": "throttle_map_16x16_u16_a", "target_addr": 0x00CD56, "byte_length": 512, "shared_with_prev": False},
    {"label": "throttle_map_16x16_u16_b", "target_addr": 0x011FC4, "byte_length": 512, "shared_with_prev": True},
]

# Verified EM43A stock calibration items shadowed into live RAM by the EM43A UpRev patch.
# Used for payload/adjacency matching when donor EM43A files are not explicitly passed.
EM43A_BUILTIN_SLOT_SPECS: List[Dict[str, Any]] = [
    {
        "label": "uprev_scalar_blk_16b",
        "em43a_stock_addr": 0x009568,
        "bank_offset": 0x000,
        "byte_length": 16,
        "sha256": "13f8772b9f73965875885594de57f0b4c448563797e2cbb529df75ee2f81f551",
        "shared_with_prev": False,
        "adjacent_next_em43a": None,
    },
    {
        "label": "uprev_scalar_blk_14b",
        "em43a_stock_addr": 0x0096D8,
        "bank_offset": 0x010,
        "byte_length": 14,
        "sha256": "3ec3caf8ac8e8902171b621ebdb05fd023e2948067b1b4794ef632c990d6adf5",
        "context_16b_hex": "000a0032fffe000038a407d00032ffff",
        "shared_with_prev": False,
        "adjacent_next_em43a": None,
    },
    # EL19A verified Warm Ignition 16x16 U8 maps: 0x09C2E and 0x09DAE are
    # byte-identical 256-byte payloads (shared RAM slot).  They reuse the
    # EM43A bank_offset 0x01E..0x11F hole; the dead 0xFFFF605E (bank_offset
    # 0x01E, 2 B) / 0xFFFF6060 template slots are NOT restored.  Packing the
    # canonical slot at page offset 0x020 keeps 0x01E..0x01F as 0xFF padding
    # and shifts the remaining compact tables up by 0x100.
    {
        "label": "warm_ignition_map_16x16_u8_a",
        "em43a_stock_addr": 0x009C2E,
        "bank_offset": 0x020,
        "byte_length": 256,
        "sha256": "f3fe03f015ea7f764c711ea37c1552bea7731bdf19d6d879c0ff06c2d7b7d0f6",
        "shared_with_prev": False,
        "adjacent_next_em43a": None,
    },
    {
        "label": "warm_ignition_map_16x16_u8_b",
        "em43a_stock_addr": 0x009DAE,
        "bank_offset": 0x020,
        "byte_length": 256,
        "sha256": "f3fe03f015ea7f764c711ea37c1552bea7731bdf19d6d879c0ff06c2d7b7d0f6",
        "shared_with_prev": True,
        "adjacent_next_em43a": None,
    },
    {
        "label": "engine_op_curve_64x1_u16",
        "em43a_stock_addr": 0x00FB0C,
        "bank_offset": 0x120,
        "byte_length": 128,
        "sha256": "71cf0268e20b79013e347f52ee20ee2c15839c0ffbb8f045e30327ad7fe87be7",
        "shared_with_prev": False,
        "adjacent_next_em43a": None,
    },
    {
        "label": "op_corr_map_8x8_u8",
        "em43a_stock_addr": 0x00AA6A,
        "bank_offset": 0x220,
        "byte_length": 64,
        "sha256": "b935687525ab388c3041c31d3fe44e073baa6722d40da6ea78c5deb3c5e52277",
        "shared_with_prev": False,
        "adjacent_next_em43a": None,
    },
    {
        "label": "throttle_map_16x16_u16_a",
        "em43a_stock_addr": 0x00CA9E,
        "bank_offset": 0x260,
        "byte_length": 512,
        "sha256": "ce2972def2fcd512d72135f96e0a023be05a529b83a06df3ee4af799001a303a",
        "shared_with_prev": False,
        "adjacent_next_em43a": None,
    },
    {
        "label": "throttle_map_16x16_u16_b",
        "em43a_stock_addr": 0x011BC4,
        "bank_offset": 0x260,
        "byte_length": 512,
        "sha256": "ce2972def2fcd512d72135f96e0a023be05a529b83a06df3ee4af799001a303a",
        "shared_with_prev": True,
        "adjacent_next_em43a": None,
    },
    {
        "label": "engine_op_map_16x16_u16",
        "em43a_stock_addr": 0x00D61E,
        "bank_offset": 0x460,
        "byte_length": 512,
        "sha256": "f04d825538a11d50f9ffae07606adb8cb2df5dea058fb8485fad9e2a071e00be",
        "shared_with_prev": False,
        "adjacent_next_em43a": None,
    },
    {
        "label": "fuel_comp_map_16x16_u8",
        "em43a_stock_addr": 0x00A49A,
        "bank_offset": 0x660,
        "byte_length": 256,
        "sha256": "15cddf2099e6689ef69aaa755d70b8c4a2dad69adba8b8b26161644cdab809d2",
        "shared_with_prev": False,
        "adjacent_next_em43a": None,
    },
    {
        "label": "uprev_scalar_u16_a",
        "em43a_stock_addr": 0x009784,
        "bank_offset": 0x760,
        "byte_length": 2,
        "sha256": "6e46228fbb8c67c085b68078d06d36c3a6062e9d08fba8f600b281654c6cd772",
        "shared_with_prev": False,
        "adjacent_next_em43a": None,
    },
    {
        "label": "uprev_scalar_u16_b",
        "em43a_stock_addr": 0x009486,
        "bank_offset": 0x762,
        "byte_length": 2,
        "sha256": "4721a443e7c67d214c1642a5a68e93b3edfd80f80f528c49d66b26a2fc01f9c6",
        "shared_with_prev": False,
        "adjacent_next_em43a": None,
    },
    {
        "label": "uprev_scalar_u16_mid",
        "em43a_stock_addr": 0x009692,
        "bank_offset": 0x764,
        "byte_length": 2,
        "sha256": "869f1dfb999a452f497a4cf7f44db2d6ee661f74a9e7e05251bc1420e50672d4",
        "context_16b_hex": "20000000ffff00007fff7fff00000a00",
        "shared_with_prev": False,
        "adjacent_next_em43a": None,
    },
    {
        "label": "uprev_scalar_u16_c",
        "em43a_stock_addr": 0x009724,
        "bank_offset": 0x766,
        "byte_length": 2,
        "sha256": "e8f1a7e7bd2af4cff5632d7d3b8863078bc4c7ea28064115144916dc63ac8c8a",
        "shared_with_prev": False,
        "adjacent_next_em43a": None,
    },
    {
        "label": "uprev_scalar_blk_4b",
        "em43a_stock_addr": 0x00ECF0,
        "bank_offset": 0x768,
        "byte_length": 4,
        "sha256": "8d65a89d33fc69d31f85fd8ed396d6dd5672cd59f80bd2ced560d4bbaeb43222",
        "context_16b_hex": "8080808080801a1a1008808080808080",
        "shared_with_prev": False,
        "adjacent_next_em43a": None,
    },
    {
        "label": "engine_op_curve_16x1_u8",
        "em43a_stock_addr": 0x00EAA0,
        "bank_offset": 0x770,
        "byte_length": 16,
        "sha256": "bc3639490d63763582a9719de4a311cc9642293cc9db052f420ef11555b612a6",
        "shared_with_prev": False,
        "adjacent_next_em43a": None,
    },
    {
        "label": "engine_op_map_8x8_u16",
        "em43a_stock_addr": 0x00D59E,
        "bank_offset": 0x780,
        "byte_length": 128,
        "sha256": "24cc375134281dcad4aa0b870746cbc9f9be5b2d4da75b4f53d9750e01b9457f",
        "shared_with_prev": False,
        "adjacent_next_em43a": 0x00D61E,
    },
]


# ---------------------------------------------------------------------------
# Nissan SH705x Checksum Verification & Recomputation (including LOADER80 Style 1)
# ---------------------------------------------------------------------------


def _nissan_32bit_style1_config(rom: bytes, meta: Optional[dict] = None) -> Optional[dict]:
    """
    Identify Nissan style-1 32-bit checksum scope (`[0x8204 .. len)` skipping `0x20000`)
    when 1 MiB LOADER80 signatures (`rom[0x20008] == rom[0x20010] == 0xFFFF7FFC`) hold,
    or fall back to full-ROM `ck_std` (`[0x0 .. len)`).
    """
    n = len(rom)
    if n >= 0x100000 and n % 4 == 0:
        sp1 = u32(rom, 0x20008)
        sp2 = u32(rom, 0x20010)
        if sp1 == 0xFFFF7FFC and sp2 == sp1:
            start_off = 0x8204
            skip_word = 0x20000
            words = struct.unpack_from(f">{(n - start_off) // 4}I", rom, start_off)
            skip_idx = (skip_word - start_off) // 4
            s = 0
            x = 0
            for idx, w in enumerate(words):
                if idx == skip_idx:
                    continue
                s = (s + w) & _M32
                x ^= w
            # Search [0x00010 .. 0x40000) for (sum_off, xor_off) separated by 4..252 bytes
            scan_limit = min(n, 0x40000)
            for i2 in range(start_off, scan_limit, 4):
                if i2 == skip_word:
                    continue
                v = u32(rom, i2)
                if (x ^ v) != 0:
                    continue
                for delta in range(4, 256, 4):
                    j = i2 - delta
                    if j < start_off or j == skip_word:
                        continue
                    vj = u32(rom, j)
                    if ((s - vj - v) & _M32) == v:
                        return {
                            "mode": "style1",
                            "status": "OK",
                            "start": start_off,
                            "end": n,
                            "skip_word": skip_word,
                            "sumt": i2,
                            "xort": j,
                            "sum": v,
                            "xor": vj,
                        }
    return None


def verify_all_checksums(rom: bytes, meta: Optional[dict] = None) -> dict:
    """
    Verify all applicable Nissan SH705x checksums:
      - `ck_std`: full-ROM `[0 .. len)` 32-bit `(sumt, xort)`
      - `ck_style1`: LOADER80 1 MiB `[0x8204 .. len)` skipping `0x20000` 32-bit `(sumt, xort)`
      - `ck_alt2`: FID-relative split 32-bit
      - `cal16` & `main16`: LOADER80 16-bit split block checksums
    """
    if meta is None:
        meta = parse_nissan_metadata(rom)

    from nissan_sh705x_workbench import verify_checksums as _wb_verify

    res = dict(_wb_verify(rom, meta))
    res["ck_style1"] = _nissan_32bit_style1_config(rom, meta)
    return res


def update_nissan_checksums(
    rom_buf: bytearray,
    checksum_plan: Optional[dict] = None,
) -> dict:
    """
    Recompute and write all active Nissan checksums (`main16`, `cal16`, `ck_alt2`,
    `ck_std`, `ck_style1`) in the proper dependency order (16-bit split sums first,
    since 32-bit sums span `[0x08204 .. len)`).
    """
    if checksum_plan is None:
        checksum_plan = verify_all_checksums(bytes(rom_buf))

    updated: List[str] = []

    # Dependency-safe order:
    #   1. main16@split (skipped by ck_style1 at 0x20000 and outside cal16)
    #   2. ck_alt2 (if present)
    #   3. ck_style1 (spans [0x8204..len) skipping 0x20000; writes sumt/xort inside [0x8204..0x20000))
    #   4. cal16@0x08200 (spans [0x8202..split) AFTER ck_style1, and resides BEFORE ck_style1 start 0x8204!)
    #   5. ck_std (full-ROM [0..len) when present)
    if checksum_plan.get("main16") is not None:
        m16 = checksum_plan["main16"]
        addr = int(m16["addr"])
        m_sum = sum(struct.unpack_from(f">{(len(rom_buf) - (addr + 2)) // 2}H", rom_buf, addr + 2)) & 0xFFFF
        struct.pack_into(">H", rom_buf, addr, m_sum)
        updated.append("main16")

    if checksum_plan.get("ck_alt2") is not None:
        ca = checksum_plan["ck_alt2"]
        st = int(ca["start"])
        en = int(ca["end"])
        sumt = int(ca["sumt"])
        xort = int(ca["xort"])
        end_inc = en if en % 4 == 0 else (en - 3)
        s_c, x_c = 0, 0
        for off in range(st, end_inc + 1, 4):
            if off in (sumt, xort):
                continue
            w = struct.unpack_from(">I", rom_buf, off)[0]
            s_c = (s_c + w) & _M32
            x_c ^= w
        struct.pack_into(">I", rom_buf, sumt, s_c)
        struct.pack_into(">I", rom_buf, xort, x_c)
        updated.append("ck_alt2")

    if checksum_plan.get("ck_style1") is not None:
        c1 = checksum_plan["ck_style1"]
        sumt = int(c1["sumt"])
        xort = int(c1["xort"])
        st = int(c1["start"])
        en = int(c1["end"])
        skip_w = int(c1["skip_word"])
        s, x = 0, 0
        for off in range(st, en, 4):
            if off in (skip_w, sumt, xort):
                continue
            w = struct.unpack_from(">I", rom_buf, off)[0]
            s = (s + w) & _M32
            x ^= w
        struct.pack_into(">I", rom_buf, sumt, s)
        struct.pack_into(">I", rom_buf, xort, x)
        updated.append("ck_style1")

    if checksum_plan.get("cal16") is not None:
        c16 = checksum_plan["cal16"]
        addr = int(c16["addr"])
        end = int(c16["end"])
        c_sum = sum(struct.unpack_from(f">{(end - (addr + 2)) // 2}H", rom_buf, addr + 2)) & 0xFFFF
        struct.pack_into(">H", rom_buf, addr, c_sum)
        updated.append("cal16")

    if checksum_plan.get("ck_std") is not None:
        cs = checksum_plan["ck_std"]
        sumt = int(cs["sumt"])
        xort = int(cs["xort"])
        s, x = 0, 0
        for off in range(0, len(rom_buf), 4):
            if off in (sumt, xort):
                continue
            w = struct.unpack_from(">I", rom_buf, off)[0]
            s = (s + w) & _M32
            x ^= w
        struct.pack_into(">I", rom_buf, sumt, s)
        struct.pack_into(">I", rom_buf, xort, x)
        updated.append("ck_std")

    return {"updated": updated, "verified": verify_all_checksums(bytes(rom_buf))}


# ---------------------------------------------------------------------------
# SH-2 Literal / GBR / RAM Discovery Helpers
# ---------------------------------------------------------------------------


def collect_movl_pool_sites(rom: bytes, code_start: int = 0x20000) -> Dict[int, List[Dict[str, int]]]:
    """
    Scan every `mov.l @(disp8, pc), rN` (`0xDNxx`) instruction in `[code_start .. len-2]`
    and group verified pool literal entries by target 32-bit value.
    """
    by_target: Dict[int, List[Dict[str, int]]] = {}
    end = len(rom) - 2
    for insn_pc in range(code_start, end, 2):
        op = u16(rom, insn_pc)
        if (op & 0xF000) == 0xD000:
            disp = op & 0xFF
            lit_ea = (insn_pc & ~3) + 4 + disp * 4
            if lit_ea + 4 <= len(rom):
                val = u32(rom, lit_ea)
                by_target.setdefault(val, []).append(
                    {
                        "insn_pc": insn_pc,
                        "reg": (op >> 8) & 0xF,
                        "lit_ea": lit_ea,
                    }
                )
    return by_target


def scan_ram_references(rom: bytes) -> Dict[str, Any]:
    """
    Collect every verified SH-2 RAM reference across the ROM:
      - 32-bit `mov.l` PC-relative literal pool entries (`0xFFFF0000..0xFFFFDFFF`)
      - 16-bit sign-extended `mov.w` PC-relative literal entries (`0x8000..0xDFFF`)
      - `ldc rN, gbr` base addresses loaded via `mov.l` (`+0x100` GBR displacement span)
    """
    movl_addrs: set[int] = set()
    movw_addrs: set[int] = set()
    gbr_bases: set[int] = set()
    end = len(rom) - 2
    for off in range(0, end, 2):
        op = u16(rom, off)
        top = (op >> 12) & 0xF
        if top == 0xD:
            ea = (off & ~3) + 4 + (op & 0xFF) * 4
            if ea + 4 <= len(rom):
                val = u32(rom, ea)
                if 0xFFFF0000 <= val < 0xFFFFE000:
                    movl_addrs.add(val)
                if off + 2 <= end:
                    rn = (op >> 8) & 0xF
                    if u16(rom, off + 2) == (0x401E | (rn << 8)) and 0xFFFF0000 <= val < 0xFFFFE000:
                        gbr_bases.add(val)
        elif top == 0x9:
            ea = off + 4 + (op & 0xFF) * 2
            if ea + 2 <= len(rom):
                w = u16(rom, ea)
                if 0x8000 <= w < 0xE000:
                    movw_addrs.add(0xFFFF0000 | w)
    sp_init = u32(rom, 4) if len(rom) >= 8 else 0xFFFF7FFC
    return {
        "movl_addrs": sorted(movl_addrs),
        "movw_addrs": sorted(movw_addrs),
        "all_addrs": sorted(movl_addrs | movw_addrs),
        "gbr_bases": sorted(gbr_bases),
        "sp_init": sp_init,
    }


def is_ram_window_free(
    ram_refs: Dict[str, Any],
    base: int,
    size: int,
    *,
    guard_margin: int = 0x40,
    stack_margin: int = 0x400,
) -> Tuple[bool, List[str]]:
    """Verify `[base, base + size)` is untouched by literals, GBR windows, and SP."""
    reasons: List[str] = []
    hi = base + size
    sp_init = ram_refs["sp_init"]
    if base < 0xFFFF0000 or hi > 0xFFFFE000:
        reasons.append(f"window 0x{base:08X}..0x{hi:08X} outside SH7058 on-chip RAM bounds")
    if 0xFFFF0000 <= sp_init <= 0xFFFFFFFF and hi > (sp_init - stack_margin):
        reasons.append(
            f"window top 0x{hi:08X} encroaches within 0x{stack_margin:X}B of SP 0x{sp_init:08X}"
        )
    hit_lits = [a for a in ram_refs["all_addrs"] if (base - guard_margin) <= a < hi]
    if hit_lits:
        reasons.append(
            "collides with OEM RAM literals: " + ", ".join(f"0x{a:08X}" for a in hit_lits[:6])
        )
    hit_gbr = [g for g in ram_refs["gbr_bases"] if not (g + 0x120 <= base or g >= hi)]
    if hit_gbr:
        reasons.append(
            "collides with OEM GBR+0x100 windows: " + ", ".join(f"0x{g:08X}" for g in hit_gbr[:4])
        )
    return (len(reasons) == 0), reasons


def find_free_ram_windows(ram_refs: Dict[str, Any], min_size: int = 0x800) -> List[Dict[str, Any]]:
    """Enumerate 256-byte-aligned zero-reference RAM spans >= `min_size` below `SP - 0x400`."""
    sp_init = ram_refs["sp_init"]
    max_top = min(0xFFFF8000, sp_init - 0x400) if 0xFFFF4000 <= sp_init <= 0xFFFF8000 else 0xFFFF7C00
    used_pages: set[int] = set()
    for a in ram_refs["all_addrs"]:
        if 0xFFFF4000 <= a < 0xFFFF8000:
            used_pages.add(a & 0xFFFFFF00)
            used_pages.add((a + 0x3F) & 0xFFFFFF00)
    for g in ram_refs["gbr_bases"]:
        for p in range(g & 0xFFFFFF00, ((g + 0x110) & 0xFFFFFF00) + 1, 0x100):
            if 0xFFFF4000 <= p < 0xFFFF8000:
                used_pages.add(p)

    spans: List[Dict[str, Any]] = []
    cur_start: Optional[int] = None
    for page in range(0xFFFF4000, max_top, 0x100):
        if page not in used_pages:
            if cur_start is None:
                cur_start = page
        else:
            if cur_start is not None:
                sz = page - cur_start
                if sz >= min_size:
                    spans.append(
                        {"start": cur_start, "start_hex": f"0x{cur_start:08X}", "end_exclusive": page, "bytes": sz}
                    )
                cur_start = None
    if cur_start is not None:
        sz = (max_top & ~0xFF) - cur_start
        if sz >= min_size:
            spans.append(
                {
                    "start": cur_start,
                    "start_hex": f"0x{cur_start:08X}",
                    "end_exclusive": max_top & ~0xFF,
                    "bytes": sz,
                }
            )
    return spans


# ---------------------------------------------------------------------------
# Part 1: UpRev Patch Extractor (from EM43A.OsirisROM vs Stock)
# ---------------------------------------------------------------------------


def _sha256_hex(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def extract_uprev_patch_bundle(
    tuned_rom: bytes,
    stock_rom: Optional[bytes] = None,
    *,
    out_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Locate and extract the MK-Ultra / UpRev resident patch (`0x0BE3F0..0x0BE710` on EM43A),
    its appended `0x0C0000` calibration banks, hook redirects, and retargeted RAM-table items.
    """
    banner_idx = tuned_rom.find(UPREV_BANNER_PREFIX)
    if banner_idx == -1:
        raise ValueError("UpRev patch banner ('MK-Ultra ROM Patch') not found in ROM image")

    banner_end = tuned_rom.find(b"\x00", banner_idx, banner_idx + 0x60)
    if banner_end == -1:
        banner_end = banner_idx + 0x34
    banner_text = tuned_rom[banner_idx:banner_end].decode("ascii", errors="replace").strip()

    # Code starts right after banner (2-byte aligned, skipping 0x00/0xFF padding)
    code_start = (banner_end + 1 + 1) & ~1
    while code_start + 2 <= len(tuned_rom) and u16(tuned_rom, code_start) in (0x0000, 0xFFFF):
        code_start += 2

    # Locate UPRV....OSRS signature record inside +0x600 bytes after banner
    uprv_off = tuned_rom.find(b"UPRV", code_start, min(len(tuned_rom), code_start + 0x800))
    osrs_off = tuned_rom.find(b"OSRS", uprv_off, uprv_off + 0x30) if uprv_off != -1 else -1
    patch_end = min(len(tuned_rom), (osrs_off + 0x24 if osrs_off != -1 else code_start + 0x320))
    while patch_end > code_start and tuned_rom[patch_end - 1] == 0xFF:
        patch_end -= 1
    patch_end = (patch_end + 1) & ~1

    patch_blob = tuned_rom[banner_idx:patch_end]
    code_blob = tuned_rom[code_start:patch_end]

    # Detect SCI1 handler (`88 11` cmp/eq #17, r0 after `60 53` mov r5, r0) and map switcher (`0x0BE5DC`)
    nrc_handler_off = None
    m_nrc = tuned_rom.find(bytes.fromhex("60538811"), code_start, patch_end)
    if m_nrc != -1:
        nrc_handler_off = m_nrc

    # Calibration banks in upper tail (`0x0C0000..`, aligned 0x800 pages)
    bank_base = 0x0C0000
    banks: List[Dict[str, Any]] = []
    if len(tuned_rom) >= bank_base + 0x800 and any(b != 0xFF for b in tuned_rom[bank_base : bank_base + 0x800]):
        pos = bank_base
        while pos + 0x800 <= len(tuned_rom) and any(b != 0xFF for b in tuned_rom[pos : pos + 0x800]):
            banks.append(
                {
                    "bank_index": len(banks),
                    "flash_addr": pos,
                    "flash_addr_hex": f"0x{pos:06X}",
                    "size_bytes": 0x800,
                    "sha256": _sha256_hex(tuned_rom[pos : pos + 0x800]),
                }
            )
            pos += 0x800

    # Derive exact hook diffs and RAM-retargeted tables when paired with stock ROM
    hook_redirects: List[Dict[str, Any]] = []
    ram_retargets: List[Dict[str, Any]] = []
    low_region_diffs: List[Dict[str, Any]] = []
    other_diffs: List[Dict[str, Any]] = []

    if stock_rom is not None and len(stock_rom) == len(tuned_rom):
        stock_movl = collect_movl_pool_sites(stock_rom, 0x20000)
        retarget_groups: Dict[Tuple[int, int], List[int]] = {}
        # Scan all aligned 32-bit diffs in code region before banner
        for off in range(0x20000, banner_idx, 4):
            ws = u32(stock_rom, off)
            wt = u32(tuned_rom, off)
            if ws == wt:
                continue
            if banner_idx <= wt < patch_end:
                hook_redirects.append(
                    {
                        "slot_addr": off,
                        "slot_addr_hex": f"0x{off:06X}",
                        "orig_target": ws,
                        "orig_target_hex": f"0x{ws:06X}",
                        "patch_target": wt,
                        "patch_target_hex": f"0x{wt:06X}",
                    }
                )
            elif 0xFFFF6000 <= wt < 0xFFFF6840 and 0x004000 <= ws < 0x020000:
                retarget_groups.setdefault((wt, ws), []).append(off)

        sorted_items = sorted(retarget_groups.items(), key=lambda kv: (kv[0][0], kv[0][1]))
        # Infer span using distance to next distinct RAM target in bank0
        ram_offsets = sorted({k[0] for k, _ in sorted_items})
        bank0 = tuned_rom[bank_base : bank_base + 0x800] if len(tuned_rom) >= bank_base + 0x800 else b""
        for ram_addr, stock_addr in [k for k, _ in sorted_items]:
            sites = retarget_groups[(ram_addr, stock_addr)]
            boff = ram_addr - 0xFFFF6040
            next_ram = next((a for a in ram_offsets if a > ram_addr), 0xFFFF6840)
            max_span = next_ram - ram_addr
            # Compute prefix match between stock[stock_addr] and tuned bank0[boff]
            eq_len = 0
            while eq_len < max_span and boff + eq_len < len(bank0) and stock_addr + eq_len < len(stock_rom):
                if bank0[boff + eq_len] == stock_rom[stock_addr + eq_len]:
                    eq_len += 1
                else:
                    break
            # Trim trailing 0xFFs when span includes unused padding before next slot
            eff_len = max(1, min(max_span, eq_len))
            while eff_len > 2 and (boff + eff_len <= len(bank0) and bank0[boff + eff_len - 1] == 0xFF) and (
                eff_len not in (2, 4, 8, 16, 32, 64, 128, 256, 512)
                or (eff_len >= 4 and bank0[boff + eff_len - 4 : boff + eff_len] == b"\xff\xff\xff\xff")
            ):
                eff_len -= 1
            # Round scalar lengths up cleanly to power/even boundary if needed
            payload_sample = stock_rom[stock_addr : stock_addr + eff_len]
            verified_movl_count = len(stock_movl.get(stock_addr, []))
            ram_retargets.append(
                {
                    "stock_addr": stock_addr,
                    "stock_addr_hex": f"0x{stock_addr:05X}",
                    "ram_addr": ram_addr,
                    "ram_addr_hex": f"0x{ram_addr:08X}",
                    "bank_offset": boff,
                    "slot_span_max": max_span,
                    "effective_bytes": eff_len,
                    "stock_payload_sha256": _sha256_hex(payload_sample),
                    "literal_sites": [f"0x{s:06X}" for s in sites],
                    "literal_site_count": len(sites),
                    "verified_movl_site_count": verified_movl_count,
                }
            )

        # Track non-FF region in [0x6500..0x8000) vs stock
        for off in range(0x6500, 0x8000, 0x100):
            if stock_rom[off : off + 0x100] != tuned_rom[off : off + 0x100]:
                low_region_diffs.append({"offset_hex": f"0x{off:05X}", "bytes": 256})

    manifest: Dict[str, Any] = {
        "schema": "uprev-patch-extract-v1",
        "rom_size": len(tuned_rom),
        "rom_sha256": _sha256_hex(tuned_rom),
        "banner_addr": banner_idx,
        "banner_addr_hex": f"0x{banner_idx:06X}",
        "banner_text": banner_text,
        "code_start": code_start,
        "code_start_hex": f"0x{code_start:06X}",
        "patch_end": patch_end,
        "patch_end_hex": f"0x{patch_end:06X}",
        "patch_total_bytes": len(patch_blob),
        "patch_sha256": _sha256_hex(patch_blob),
        "code_sha256": _sha256_hex(code_blob),
        "components": {
            "init_ram_loader_hex": f"0x{code_start:06X}",
            "sci1_live_rw_handler_hex": f"0x{nrc_handler_off:06X}" if nrc_handler_off is not None else None,
            "signature_uprv_hex": f"0x{uprv_off:06X}" if uprv_off != -1 else None,
            "signature_osrs_hex": f"0x{osrs_off:06X}" if osrs_off != -1 else None,
        },
        "hook_redirects": hook_redirects,
        "ram_retargets": ram_retargets,
        "calibration_banks": banks,
        "low_region_diffs": low_region_diffs,
        "other_diffs": other_diffs,
    }

    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "uprev_patch_block.bin").write_bytes(patch_blob)
        if banks:
            bank_span_start = banks[0]["flash_addr"]
            bank_span_end = banks[-1]["flash_addr"] + banks[-1]["size_bytes"]
            (out_dir / "uprev_cal_banks.bin").write_bytes(tuned_rom[bank_span_start:bank_span_end])
        (out_dir / "uprev_extract_manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )
        manifest["artifacts_written"] = {
            "out_dir": str(out_dir),
            "patch_block": str(out_dir / "uprev_patch_block.bin"),
            "cal_banks": str(out_dir / "uprev_cal_banks.bin") if banks else None,
            "manifest": str(out_dir / "uprev_extract_manifest.json"),
        }

    return manifest


# ---------------------------------------------------------------------------
# Part 2: Target MR18 Probe (Hooks, KWP/SCI1 ABI, Erased Tail, Safe RAM, Tables)
# ---------------------------------------------------------------------------


def _find_init_wrapper_hooks(rom: bytes) -> List[Dict[str, Any]]:
    """
    Locate OEM scheduler wrapper `4F22 D2xx 420B 0009 D2yy 422B 4F26` where the
    first callee matches the OEM status-bit-setter pattern (`600C 006C CB?? 6203 ...`).
    """
    hits: List[Dict[str, Any]] = []
    for p in range(0x10000, len(rom) - 14, 2):
        w0, w1, w2, w3, w4, w5, w6 = struct.unpack_from(">7H", rom, p)
        if (
            w0 == 0x4F22
            and (w1 & 0xFF00) == 0xD200
            and w2 == 0x420B
            and w3 == 0x0009
            and (w4 & 0xFF00) == 0xD200
            and w5 == 0x422B
            and w6 == 0x4F26
        ):
            ea1 = ((p + 2) & ~3) + 4 + (w1 & 0xFF) * 4
            ea2 = ((p + 8) & ~3) + 4 + (w4 & 0xFF) * 4
            if ea1 + 4 > len(rom) or ea2 + 4 > len(rom):
                continue
            fn1 = u32(rom, ea1)
            fn2 = u32(rom, ea2)
            if not (0x4000 <= fn1 < len(rom) - 24):
                continue
            body = [u16(rom, fn1 + 2 * i) for i in range(12)]
            # Bit-setter signature: extu.b r0,r0 (600C); mov.b @(r0,r6),r0 (006C); or #imm,r0 (CBxx); mov r0,r2 (6203)
            has_bit_set = any(
                body[k] == 0x600C
                and body[k + 1] == 0x006C
                and (body[k + 2] & 0xFF00) == 0xCB00
                and body[k + 3] == 0x6203
                for k in range(len(body) - 3)
            )
            if has_bit_set:
                hits.append(
                    {
                        "wrapper_addr": p,
                        "wrapper_addr_hex": f"0x{p:06X}",
                        "init_slot_ea": ea1,
                        "init_slot_ea_hex": f"0x{ea1:06X}",
                        "orig_init_fn": fn1,
                        "orig_init_fn_hex": f"0x{fn1:06X}",
                        "tail_jmp_fn": fn2,
                        "tail_jmp_fn_hex": f"0x{fn2:06X}",
                    }
                )
    return hits


def _find_nrc_and_sci1_hooks(rom: bytes) -> Dict[str, Any]:
    """
    Locate OEM KWP2000 NRC fallthrough slot (`0x02FF50` in EM43A, `0x02C56C` in EL19A/EL13A)
    and verify KWP TX (`0xFFFF8105` / `0xFFFF8212`), SCI1 TX (`0xFFFF810A` / `0xFFFF820E` / `0xFFFFF008`),
    and KWP RX (`0xFFFF8000`) RAM ABI alignment.
    """
    pat = bytes.fromhex("88278B04")
    pos = 0
    nrc_slot: Optional[dict] = None
    while True:
        idx = rom.find(pat, pos)
        if idx == -1:
            break
        pos = idx + 2
        if idx < 0x10000 or idx + 44 > len(rom):
            continue
        # Match:
        #   D2?? 420B 0009 A0?? 0009  (NRC=0x27 branch)
        #   D2?? A0?? E511            (fallthrough sets r2 = orig_nrc_fn, r5 = 0x11)
        #   D2?? 420B 0009            (NRC=0x11 alternate)
        #   A0?? 0009 D2?? E510 420B  (fallthrough NRC=0x10 sharing orig_nrc_fn)
        w = struct.unpack_from(">18H", rom, idx)
        # w[0]=8827, w[1]=8B04, w[2]=D2xx, w[3]=420B, w[4]=0009,
        # w[7]=D2yy (nrc slot!), w[8]=A007, w[9]=E511,
        # w[15]=D2zz (shares nrc slot for E510)
        if (
            (w[2] & 0xFF00) == 0xD200
            and w[3] == 0x420B
            and (w[7] & 0xFF00) == 0xD200
            and (w[8] & 0xF000) == 0xA000
            and w[9] == 0xE511
            and (w[15] & 0xFF00) == 0xD200
            and w[16] == 0xE510
            and w[17] == 0x420B
        ):
            insn1 = idx + 14
            ea1 = (insn1 & ~3) + 4 + (w[7] & 0xFF) * 4
            insn2 = idx + 30
            ea2 = (insn2 & ~3) + 4 + (w[15] & 0xFF) * 4
            if ea1 == ea2 and ea1 + 4 <= len(rom):
                orig_nrc = u32(rom, ea1)
                if 0x10000 <= orig_nrc < len(rom) - 0x60:
                    # Verify orig_nrc uses 0xFFFF8105 (via mov.w), 0xFFFF8212, and calls SCI1_TX via mov.l
                    nrc_movw: List[int] = []
                    sci_tx_cand: Optional[int] = None
                    for k in range(orig_nrc, min(len(rom) - 2, orig_nrc + 0x50), 2):
                        op = u16(rom, k)
                        if (op & 0xF000) == 0x9000:
                            pea = k + 4 + (op & 0xFF) * 2
                            if pea + 2 <= len(rom):
                                nrc_movw.append(0xFFFF0000 | u16(rom, pea))
                        elif (op & 0xF000) == 0xD000 and sci_tx_cand is None:
                            pea = (k & ~3) + 4 + (op & 0xFF) * 4
                            if pea + 4 <= len(rom):
                                tv = u32(rom, pea)
                                if 0x10000 <= tv < len(rom) - 0x80:
                                    sci_tx_cand = tv
                    # Also verify SCI1_TX contains 0xFFFF810A, 0xFFFF820E, and SCI1 base 0xFFFFF008
                    sci_movw: List[int] = []
                    if sci_tx_cand is not None:
                        for k in range(sci_tx_cand, min(len(rom) - 2, sci_tx_cand + 0x80), 2):
                            op = u16(rom, k)
                            if (op & 0xF000) == 0x9000:
                                pea = k + 4 + (op & 0xFF) * 2
                                if pea + 2 <= len(rom):
                                    sci_movw.append(0xFFFF0000 | u16(rom, pea))
                    kwp_rx_ref = rom.find(b"\xff\xff\x80\x00", 0x10000) != -1 or rom.find(b"\xff\xff\x80\x00") != -1
                    abi_ok = (
                        0xFFFF8105 in nrc_movw
                        and 0xFFFF8212 in nrc_movw
                        and sci_tx_cand is not None
                        and 0xFFFF810A in sci_movw
                        and 0xFFFF820E in sci_movw
                        and 0xFFFFF008 in sci_movw
                        and kwp_rx_ref
                    )
                    nrc_slot = {
                        "dispatch_addr": idx,
                        "dispatch_addr_hex": f"0x{idx:06X}",
                        "nrc_slot_ea": ea1,
                        "nrc_slot_ea_hex": f"0x{ea1:06X}",
                        "orig_nrc_fn": orig_nrc,
                        "orig_nrc_fn_hex": f"0x{orig_nrc:06X}",
                        "sci1_tx_fn": sci_tx_cand,
                        "sci1_tx_fn_hex": f"0x{sci_tx_cand:06X}" if sci_tx_cand is not None else None,
                        "kwp_abi_verified": abi_ok,
                    }
                    if abi_ok:
                        break
    return nrc_slot or {}


def _find_can_sid_hooks(rom: bytes, can_sid: int = UPREV_DEFAULT_CAN_SID) -> Dict[str, Any]:
    """
    Locate Nissan SH7058 HCAN0 ISO-TP diagnostic SID dispatcher (`can_sid_dispatch`),
    NRC setter (`can_nrc_set`), response builder (`can_tx_send`), and the 716-byte
    CAN service descriptor + LUT block (`12B header + 24*24B descriptors + 64B lut0 + 64B lut1`),
    along with all 6 mov.l literal pool sites referencing that table block.

    Supports all observed 1 MiB SH7058 MR18 variants (`VERSA f501` / `EL13A`, `8W83B`, `EM43A`).
    """
    sig = bytes.fromhex("604C026C22288B01000B0654000B00092F962FA62FB62FC62FD64F22")
    pos = 0x20000
    found: Optional[Dict[str, Any]] = None
    movl_sites = collect_movl_pool_sites(rom, 0x20000)

    while True:
        idx = rom.find(sig, pos)
        if idx == -1:
            break
        pos = idx + 2
        if idx < 0x40002 or idx + len(sig) + 0x80 > len(rom):
            continue
        nrc_set_fn = idx - 2
        w_pre = u16(rom, nrc_set_fn)
        if (w_pre & 0xFF00) not in (0xD600, 0x9600):
            continue
        disp_fn = idx + 16
        # Verify nrc_buf target via mov.l (D6xx) or sign-extended mov.w (96xx)
        if (w_pre & 0xFF00) == 0xD600:
            nea = (nrc_set_fn & ~3) + 4 + (w_pre & 0xFF) * 4
            nrc_buf = u32(rom, nea) if nea + 4 <= len(rom) else 0
        else:
            nea = nrc_set_fn + 4 + (w_pre & 0xFF) * 2
            nrc_buf = (0xFFFF0000 | u16(rom, nea)) if nea + 2 <= len(rom) else 0

        # Extract struct_base (D9xx), lut_80_BF (D2xx), lut_00_3F (D5xx) from disp_fn..disp_fn+0x78
        struct_base: Optional[int] = None
        lut0_addr: Optional[int] = None
        lut1_addr: Optional[int] = None
        for pc in range(disp_fn, min(len(rom) - 2, disp_fn + 0x78), 2):
            op = u16(rom, pc)
            if (op & 0xF000) != 0xD000:
                continue
            pea = (pc & ~3) + 4 + (op & 0xFF) * 4
            if pea + 4 > len(rom):
                continue
            val = u32(rom, pea)
            reg = (op >> 8) & 0xF
            if reg == 9 and struct_base is None and 0x4000 <= val < len(rom) - 0x2CC:
                struct_base = val
            elif reg == 2 and lut1_addr is None and 0x4000 <= val < len(rom) - 0x40:
                lut1_addr = val
            elif reg == 5 and lut0_addr is None and 0x4000 <= val < len(rom) - 0x80:
                lut0_addr = val

        if struct_base is None or lut0_addr is None or lut1_addr is None:
            continue
        if lut0_addr != struct_base + 0x24C or lut1_addr != struct_base + 0x28C:
            continue

        # Find can_tx_send (`2FC6 2FD6 2FE6 4F22 4F13 .. 7FF4 6E4C`)
        tx_sig = bytes.fromhex("2FC62FD62FE64F224F13")
        tx_send_fn: Optional[int] = None
        tpos = disp_fn
        while True:
            ti = rom.find(tx_sig, tpos, min(len(rom), disp_fn + 0x1000))
            if ti == -1:
                break
            tpos = ti + 2
            if ti + 18 <= len(rom) and rom[ti + 14 : ti + 18] == bytes.fromhex("7FF46E4C"):
                tx_send_fn = ti
                break
        if tx_send_fn is None:
            continue

        # Locate exact mov.l literal pool sites referencing the 716-byte CAN table block
        s_plus8 = struct_base + 8
        s_plus12 = struct_base + 12
        refs_base = sorted({s["lit_ea"] for s in movl_sites.get(struct_base, [])})
        refs_plus8 = sorted({s["lit_ea"] for s in movl_sites.get(s_plus8, [])})
        refs_plus12 = sorted({s["lit_ea"] for s in movl_sites.get(s_plus12, [])})
        refs_lut0 = sorted({s["lit_ea"] for s in movl_sites.get(lut0_addr, [])})
        refs_lut1 = sorted({s["lit_ea"] for s in movl_sites.get(lut1_addr, [])})

        ch_var = (u32(rom, struct_base) - 4) & _M32
        slot_free = False
        sid_cur_entry: Optional[int] = None
        if 0x00 <= can_sid <= 0x3F:
            sid_cur_entry = rom[lut0_addr + can_sid]
            slot_free = sid_cur_entry == 0xFF
        elif 0x80 <= can_sid <= 0xBF:
            sid_cur_entry = rom[lut1_addr + (can_sid - 0x80)]
            slot_free = sid_cur_entry == 0xFF

        refs_ok = (
            len(refs_base) == 2
            and len(refs_plus8) == 1
            and len(refs_plus12) == 1
            and len(refs_lut0) == 1
            and len(refs_lut1) == 1
        )
        abi_ok = (
            refs_ok
            and (0xFFFF0000 <= nrc_buf <= 0xFFFFFFFF)
            and (0xFFFF0000 <= ch_var <= 0xFFFFFFFF)
        )
        found = {
            "can_nrc_set_fn": nrc_set_fn,
            "can_nrc_set_fn_hex": f"0x{nrc_set_fn:06X}",
            "can_sid_dispatch_fn": disp_fn,
            "can_sid_dispatch_fn_hex": f"0x{disp_fn:06X}",
            "can_tx_send_fn": tx_send_fn,
            "can_tx_send_fn_hex": f"0x{tx_send_fn:06X}",
            "struct_base": struct_base,
            "struct_base_hex": f"0x{struct_base:06X}",
            "lut0_addr": lut0_addr,
            "lut0_addr_hex": f"0x{lut0_addr:06X}",
            "lut1_addr": lut1_addr,
            "lut1_addr_hex": f"0x{lut1_addr:06X}",
            "table_block_bytes": 0x2CC,
            "descriptor_count": 24,
            "ch_var_addr": ch_var,
            "ch_var_addr_hex": f"0x{ch_var:08X}",
            "nrc_buf_addr": nrc_buf,
            "nrc_buf_addr_hex": f"0x{nrc_buf:08X}",
            "can_sid": can_sid,
            "can_sid_hex": f"0x{can_sid:02X}",
            "can_sid_slot_free": slot_free,
            "can_sid_existing_index": sid_cur_entry,
            "pool_sites": {
                "struct_base": refs_base,
                "struct_plus8": refs_plus8,
                "struct_plus12": refs_plus12,
                "lut0": refs_lut0,
                "lut1": refs_lut1,
            },
            "can_abi_verified": abi_ok,
        }
        if abi_ok:
            break
    return found or {}


def match_em43a_live_tables(
    target_rom: bytes,
    *,
    donor_stock: Optional[bytes] = None,
    donor_tuned: Optional[bytes] = None,
    movl_sites: Optional[Dict[int, List[Dict[str, int]]]] = None,
    cal_lo: int = 0x08200,
    cal_hi: int = 0x20000,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Match UpRev's EM43A live-tuned calibration slots onto a target MR18 ROM using
    exact referenced-payload hashes plus adjacency & shift disambiguation.

    Returns `(matched_items, unmatched_items)`.
    """
    if movl_sites is None:
        movl_sites = collect_movl_pool_sites(target_rom, cal_hi)

    if donor_stock is not None and donor_tuned is not None:
        ext = extract_uprev_patch_bundle(donor_tuned, donor_stock)
        specs: List[Dict[str, Any]] = []
        seen_ram: set[int] = set()
        retargets = ext.get("ram_retargets", [])
        addrs_in_ext = {r["stock_addr"] for r in retargets}
        for idx, r in enumerate(retargets):
            ram_a = r["ram_addr"]
            # Find if adjacent table follows at stock_addr + effective_bytes
            adj_next = r["stock_addr"] + r["effective_bytes"]
            specs.append(
                {
                    "label": f"em43a_slot_{idx:02d}_{r['stock_addr_hex']}",
                    "em43a_stock_addr": r["stock_addr"],
                    "bank_offset": r["bank_offset"],
                    "byte_length": r["effective_bytes"],
                    "sha256": r["stock_payload_sha256"],
                    "context_16b_hex": donor_stock[r["stock_addr"] : r["stock_addr"] + 16].hex(),
                    "shared_with_prev": ram_a in seen_ram,
                    "adjacent_next_em43a": adj_next if adj_next in addrs_in_ext else None,
                    "expected_payload": donor_stock[r["stock_addr"] : r["stock_addr"] + r["effective_bytes"]],
                }
            )
            seen_ram.add(ram_a)
    else:
        specs = [dict(s) for s in EM43A_BUILTIN_SLOT_SPECS]

    # Index target ROM calibration-window mov.l targets
    cal_targets = {a: sites for a, sites in movl_sites.items() if cal_lo <= a < cal_hi}

    # First pass: match unique & unambiguous tables, tracking address deltas (target - em43a)
    raw_candidates: List[Tuple[Dict[str, Any], List[int]]] = []
    for sp in specs:
        want_len = int(sp["byte_length"])
        want_sha = sp["sha256"]
        want_bytes = sp.get("expected_payload")
        cands = []
        for taddr in sorted(cal_targets):
            if taddr + want_len > cal_hi:
                continue
            chunk = target_rom[taddr : taddr + want_len]
            if want_bytes is not None:
                if chunk == want_bytes:
                    cands.append(taddr)
            elif _sha256_hex(chunk) == want_sha:
                cands.append(taddr)
        raw_candidates.append((sp, cands))

    # Build lookup of unique matched EM43A -> Target mappings for adjacency & delta disambiguation
    em_to_target: Dict[int, int] = {}
    deltas: List[int] = []
    for sp, cands in raw_candidates:
        if len(cands) == 1:
            em_to_target[sp["em43a_stock_addr"]] = cands[0]
            deltas.append(cands[0] - sp["em43a_stock_addr"])
    median_delta = sorted(deltas)[len(deltas) // 2] if deltas else 0

    matched: List[Dict[str, Any]] = []
    unmatched: List[Dict[str, Any]] = []
    for sp, cands in raw_candidates:
        if not cands:
            unmatched.append(
                {
                    "label": sp["label"],
                    "em43a_stock_addr_hex": f"0x{sp['em43a_stock_addr']:05X}",
                    "byte_length": sp["byte_length"],
                    "reason": "no_exact_payload_match_in_cal_window",
                }
            )
            continue

        chosen: Optional[int] = None
        strategy = "exact_unique"
        if len(cands) == 1:
            chosen = cands[0]
        else:
            # 1) Adjacency check (e.g., 0x0D856 immediately precedes 0x0D8D6)
            adj_em = sp.get("adjacent_next_em43a")
            if adj_em is not None and adj_em in em_to_target:
                adj_tgt = em_to_target[adj_em]
                adj_hit = [c for c in cands if c + sp["byte_length"] == adj_tgt]
                if len(adj_hit) == 1:
                    chosen = adj_hit[0]
                    strategy = "payload_plus_adjacency"
            # 2) Surrounding context match (critical for small 2B/4B tables), then offset proximity
            if chosen is None:
                ctx_hex = sp.get("context_16b_hex")
                ctx_bytes = bytes.fromhex(ctx_hex) if ctx_hex else b""
                if ctx_bytes:
                    def _ctx_lcp(addr: int) -> int:
                        t_slice = target_rom[addr : addr + len(ctx_bytes)]
                        n_eq = 0
                        for a_b, b_b in zip(t_slice, ctx_bytes):
                            if a_b != b_b:
                                break
                            n_eq += 1
                        return n_eq

                    scored = [(c, _ctx_lcp(c)) for c in cands]
                    best_lcp = max(l for _, l in scored)
                    if best_lcp > sp["byte_length"]:
                        top = [c for c, l in scored if l == best_lcp]
                        chosen = min(top, key=lambda c: abs((c - sp["em43a_stock_addr"]) - median_delta))
                        strategy = "payload_plus_context"
            # 3) Offset proximity fallback
            if chosen is None:
                chosen = min(cands, key=lambda c: abs((c - sp["em43a_stock_addr"]) - median_delta))
                strategy = "payload_plus_offset_proximity"

        sites = cal_targets[chosen]
        matched.append(
            {
                "label": sp["label"],
                "em43a_stock_addr": sp["em43a_stock_addr"],
                "em43a_stock_addr_hex": f"0x{sp['em43a_stock_addr']:05X}",
                "target_addr": chosen,
                "target_addr_hex": f"0x{chosen:05X}",
                "byte_length": sp["byte_length"],
                "bank_offset": sp["bank_offset"],
                "shared_with_prev": bool(sp.get("shared_with_prev")),
                "match_strategy": strategy,
                "candidate_count": len(cands),
                "movl_site_count": len(sites),
                "movl_sites": sites,
            }
        )

    # Disambiguate twin maps if `shared_with_prev` picked the same address twice when 2 candidates existed
    by_label = {m["label"]: m for m in matched}
    for sp, cands in raw_candidates:
        if sp.get("shared_with_prev") and len(cands) >= 2:
            m = by_label.get(sp["label"])
            prev_addrs = {x["target_addr"] for x in matched if x["label"] != sp["label"]}
            if m and m["target_addr"] in prev_addrs:
                alt = [c for c in cands if c not in prev_addrs]
                if alt:
                    best = min(alt, key=lambda c: abs((c - sp["em43a_stock_addr"]) - median_delta))
                    m["target_addr"] = best
                    m["target_addr_hex"] = f"0x{best:05X}"
                    m["movl_site_count"] = len(cal_targets[best])
                    m["movl_sites"] = cal_targets[best]
                    m["match_strategy"] = "payload_plus_twin_distinct"

    return matched, unmatched


def resolve_explicit_table_specs(
    target_rom: bytes,
    table_specs: Sequence[str],
    movl_sites: Optional[Dict[int, List[Dict[str, int]]]] = None,
) -> List[Dict[str, Any]]:
    """
    Parse `--table 0xADDR[+0xALIAS...][:LEN]` arguments; when `:LEN` is omitted, query
    `sh7058_cross_rom_scanner` table geometry (`dim1 * dim2 * elem_width`).
    Plus-separated addresses share one canonical RAM slot (`shared_with_prev=True`)
    after verifying identical ROM payloads.
    """
    if movl_sites is None:
        movl_sites = collect_movl_pool_sites(target_rom, 0x20000)

    scanner_sizes: Dict[int, Tuple[int, str]] = {}
    need_scan = any(":" not in str(s) for s in table_specs)
    if need_scan:
        helpers = discover_helpers(target_rom)
        calls = extract_calls(target_rom, helpers)
        for c in calls:
            t = c.get("table")
            if t is None:
                continue
            w = 1 if c.get("elem_type") in ("uint8", "int8") else (2 if c.get("elem_type") in ("uint16", "int16") else 0)
            sz = int(c.get("dim1", 0)) * int(c.get("dim2", 0)) * w
            if sz > 0:
                scanner_sizes[t] = (sz, f"{c.get('kind')}_{c.get('dim1')}x{c.get('dim2')}_{c.get('elem_type')}")

    resolved: List[Dict[str, Any]] = []
    for raw_spec in table_specs:
        s = str(raw_spec).strip()
        if ":" in s:
            addr_group_s, len_s = s.split(":", 1)
            length_override: Optional[int] = int(len_s, 0)
            desc = "explicit_length"
        else:
            addr_group_s = s
            length_override = None
            desc = ""

        addr_parts = [p.strip() for p in addr_group_s.split("+") if p.strip()]
        if not addr_parts:
            raise ValueError(f"Invalid --table spec {raw_spec!r}")
        addrs = [int(p, 16) if p.lower().startswith("0x") else int(p) for p in addr_parts]

        if length_override is not None:
            length = length_override
        else:
            primary_addr = addrs[0]
            if primary_addr not in scanner_sizes:
                raise ValueError(
                    f"Cannot auto-determine byte length for table 0x{primary_addr:05X}; pass explicit 0x{primary_addr:05X}:BYTES"
                )
            length, desc = scanner_sizes[primary_addr]

        primary_payload = None
        for part_idx, addr in enumerate(addrs):
            if addr < 0 or addr + length > len(target_rom):
                raise ValueError(f"Table 0x{addr:05X} (+{length}B) out of ROM bounds")
            sites = movl_sites.get(addr, [])
            if not sites:
                raise ValueError(f"No verified code mov.l references found pointing to 0x{addr:05X}")
            cur_payload = target_rom[addr : addr + length]
            if part_idx == 0:
                primary_payload = cur_payload
            elif cur_payload != primary_payload:
                raise ValueError(
                    f"Shared --table alias 0x{addr:05X} payload ({length}B) differs from primary 0x{addrs[0]:05X}"
                )
            resolved.append(
                {
                    "label": f"custom_0x{addr:05X}_{desc}",
                    "target_addr": addr,
                    "target_addr_hex": f"0x{addr:05X}",
                    "byte_length": length,
                    "shared_with_prev": part_idx > 0,
                    "match_strategy": desc if part_idx == 0 else "explicit_shared_alias",
                    "movl_site_count": len(sites),
                    "movl_sites": sites,
                }
            )
    return resolved


def resolve_el19a_stage2_tables(
    target_rom: bytes,
    movl_sites: Optional[Dict[int, List[Dict[str, int]]]] = None,
) -> List[Dict[str, Any]]:
    """
    Resolve the curated 19-descriptor (22-surface, 2,144 B) EL19A Stage-2 live-tuning pool,
    verifying mov.l sites and byte-identical shared pairs against `target_rom`.
    """
    meta = parse_nissan_metadata(target_rom)
    if meta.get("fid") != "8CMCKRN5":
        raise ValueError(
            f"Profile 'el19a-stage2' requires FID '8CMCKRN5' (EL19A), found {meta.get('fid')!r}"
        )
    if movl_sites is None:
        movl_sites = collect_movl_pool_sites(target_rom, 0x20000)

    resolved: List[Dict[str, Any]] = []
    prev_entry: Optional[Dict[str, Any]] = None
    for sp in EL19A_STAGE2_SLOT_SPECS:
        addr = int(sp["target_addr"])
        length = int(sp["byte_length"])
        if addr < 0 or addr + length > len(target_rom):
            raise ValueError(f"EL19A Stage-2 table {sp['label']} @ 0x{addr:05X} (+{length}B) out of ROM bounds")
        sites = movl_sites.get(addr, [])
        if not sites:
            raise ValueError(f"EL19A Stage-2 table {sp['label']} @ 0x{addr:05X} has no verified mov.l sites")
        shared = bool(sp.get("shared_with_prev"))
        if shared:
            if prev_entry is None:
                raise ValueError(f"Shared table {sp['label']} has no preceding primary table")
            p_addr = int(prev_entry["target_addr"])
            p_len = int(prev_entry["byte_length"])
            if p_len != length or target_rom[p_addr : p_addr + p_len] != target_rom[addr : addr + length]:
                raise ValueError(
                    f"Shared EL19A Stage-2 pair {sp['label']} (0x{addr:05X}) differs from {prev_entry['label']} (0x{p_addr:05X})"
                )
        entry = {
            "label": sp["label"],
            "target_addr": addr,
            "target_addr_hex": f"0x{addr:05X}",
            "byte_length": length,
            "shared_with_prev": shared,
            "match_strategy": "el19a_stage2_profile",
            "movl_site_count": len(sites),
            "movl_sites": sites,
        }
        resolved.append(entry)
        prev_entry = entry
    return resolved


def probe_mr18_port_target(
    target_rom: bytes,
    *,
    preferred_ram_base: int = 0xFFFF6800,
    donor_stock: Optional[bytes] = None,
    donor_tuned: Optional[bytes] = None,
    table_specs: Optional[Sequence[str]] = None,
    transport: str = "sci1",
    can_sid: int = UPREV_DEFAULT_CAN_SID,
    page_size: Optional[int] = None,
    profile: str = "em43a",
) -> Dict[str, Any]:
    """
    Audit a target Nissan ROM for clean UpRev live-tuning portability (`init_hook`,
    erased flash tail, collision-free RAM buffer, checksums, plus `sci1` KWP SID 0xA1
    and/or `can` ISO-TP SID 0xA2 dispatch hooks).
    """
    if transport not in UPREV_VALID_TRANSPORTS:
        raise ValueError(f"Unsupported transport {transport!r}; expected one of {UPREV_VALID_TRANSPORTS}")
    if profile not in UPREV_VALID_PROFILES:
        raise ValueError(f"Unsupported profile {profile!r}; expected one of {UPREV_VALID_PROFILES}")
    if page_size is None:
        eff_page_size = (
            UPREV_MAX_CONTIGUOUS_PAGE_BYTES if profile == "el19a-stage2" else UPREV_MAP_PAGE_BYTES
        )
    else:
        eff_page_size = validate_map_page_size(page_size)
    alloc_size = UPREV_HDR_SIZE + eff_page_size

    need_sci1 = transport in ("sci1", "both")
    need_can = transport in ("can", "both")

    meta = parse_nissan_metadata(target_rom)
    cks = verify_all_checksums(target_rom, meta)
    ram_refs = scan_ram_references(target_rom)
    free_ram_spans = find_free_ram_windows(ram_refs, min_size=alloc_size)

    blockers: List[str] = []
    warnings: List[str] = []

    if len(target_rom) != 0x100000:
        blockers.append(
            f"Unsupported image size {len(target_rom):,} bytes (expected 1 MiB / 0x100000 SH7058 image)"
        )
    if meta.get("loader") != "LOADER80":
        blockers.append(
            f"Unsupported bootloader {meta.get('loader')!r} (direct live port targets LOADER80 SH7058 images)"
        )
    cpu = meta.get("fid_cpu") or ""
    if not cpu.startswith("SH7058"):
        blockers.append(
            f"Incompatible MCU {cpu!r} (direct live port targets SH7058; e.g. SH705520N uses different flash/RAM map)"
        )

    # Free erased flash tail before OEM footer at len - 0x80
    footer_start = len(target_rom) - 0x80
    pos = footer_start
    while pos > 0 and target_rom[pos - 1] == 0xFF:
        pos -= 1
    free_tail_start = (pos + 15) & ~15
    free_tail_bytes = max(0, footer_start - free_tail_start)
    if free_tail_bytes < 0x1000:
        blockers.append(
            f"Insufficient erased flash tail before footer (only {free_tail_bytes} bytes free at 0x{free_tail_start:06X})"
        )

    # RAM allocation: 0x40 header + eff_page_size mirrored flash page.
    ram_ok, ram_reasons = is_ram_window_free(ram_refs, preferred_ram_base, alloc_size)
    chosen_ram_base = preferred_ram_base
    if not ram_ok:
        if free_ram_spans:
            fallback = free_ram_spans[0]["start"]
            warnings.append(
                f"Requested RAM 0x{preferred_ram_base:08X} unavailable ({'; '.join(ram_reasons)}); "
                f"use 0x{fallback:08X} instead"
            )
            chosen_ram_base = fallback
        else:
            blockers.append(
                f"No collision-free 0x{alloc_size:X}-byte (0x{eff_page_size:X}B page + header) RAM window "
                f"below SP=0x{ram_refs['sp_init']:08X}"
            )

    # Hooks
    init_wrappers = _find_init_wrapper_hooks(target_rom)
    if not init_wrappers:
        blockers.append("OEM scheduler bit-setter init wrapper (`4F22 D2xx 420B 0009 D2yy 422B 4F26`) not found")

    nrc_info = _find_nrc_and_sci1_hooks(target_rom)
    if need_sci1 and (not nrc_info or not nrc_info.get("kwp_abi_verified")):
        blockers.append("Verified KWP NRC=0x11 fallthrough & SCI1_TX (`0xFFFF8000`/`0xFFFF8105`/`0xFFFFF008`) ABI not found")

    can_info = _find_can_sid_hooks(target_rom, can_sid=can_sid)
    if need_can:
        if not can_info or not can_info.get("can_abi_verified"):
            blockers.append("Verified HCAN0 ISO-TP CAN SID dispatcher & 6-site service descriptor table ABI not found")
        elif not ((0x00 <= can_sid <= 0x3F) or (0x80 <= can_sid <= 0xBF)):
            blockers.append(f"CAN SID 0x{can_sid:02X} outside SH7058 CAN LUT ranges 0x00..0x3F / 0x80..0xBF")
        elif not can_info.get("can_sid_slot_free"):
            blockers.append(
                f"CAN SID 0x{can_sid:02X} already occupied in OEM CAN LUT (index={can_info.get('can_sid_existing_index')})"
            )

    # Table matching
    matched_tables: List[Dict[str, Any]] = []
    unmatched_tables: List[Dict[str, Any]] = []
    if table_specs:
        try:
            matched_tables = resolve_explicit_table_specs(target_rom, table_specs)
        except ValueError as exc:
            blockers.append(str(exc))
    elif profile == "el19a-stage2":
        try:
            matched_tables = resolve_el19a_stage2_tables(target_rom)
        except ValueError as exc:
            blockers.append(str(exc))
    else:
        matched_tables, unmatched_tables = match_em43a_live_tables(
            target_rom, donor_stock=donor_stock, donor_tuned=donor_tuned
        )
        if not matched_tables:
            warnings.append("No automatic EM43A table matches found; supply explicit --table 0xADDR[:LEN]")

    compatible = len(blockers) == 0
    return {
        "schema": "uprev-live-sci-probe-v1",
        "transport": transport,
        "profile": profile,
        "compatible": compatible,
        "blockers": blockers,
        "warnings": warnings,
        "target": {
            "size_bytes": len(target_rom),
            "sha256": _sha256_hex(target_rom),
            "loader": meta.get("loader"),
            "fid": meta.get("fid"),
            "fid_addr_hex": f"0x{meta['fid_addr']:05X}" if meta.get("fid_addr") is not None else None,
            "cpu": cpu,
            "sp_init_hex": f"0x{ram_refs['sp_init']:08X}",
        },
        "checksums": cks,
        "flash_tail": {
            "free_start": free_tail_start,
            "free_start_hex": f"0x{free_tail_start:06X}",
            "free_end": footer_start,
            "free_end_hex": f"0x{footer_start:06X}",
            "free_bytes": free_tail_bytes,
        },
        "ram_allocation": {
            "preferred_ram_base_hex": f"0x{preferred_ram_base:08X}",
            "selected_ram_base": chosen_ram_base,
            "selected_ram_base_hex": f"0x{chosen_ram_base:08X}",
            "allocated_bytes": alloc_size,
            "header_bytes": UPREV_HDR_SIZE,
            "max_table_bytes": eff_page_size,
            "zero_ref_verified": ram_ok or bool(free_ram_spans),
            "free_2k_windows": free_ram_spans,
        },
        "hooks": {
            "init_wrapper": init_wrappers[0] if init_wrappers else None,
            "init_wrapper_count": len(init_wrappers),
            "kwp_nrc_sci1": nrc_info,
            "can_sid_dispatch": can_info,
        },
        "matched_tables": matched_tables,
        "unmatched_tables": unmatched_tables,
    }


# ---------------------------------------------------------------------------
# Part 3: Minimal Self-Verifying SH-2 Assembler & Live-SCI1 Patch Builder
# ---------------------------------------------------------------------------


class _Sh2Asm:
    """Tiny deterministic big-endian SH-2 assembler with automatic PC-pool & branch checking."""

    def __init__(self, base_addr: int) -> None:
        assert base_addr % 4 == 0
        self.base = base_addr
        self.words: List[int] = []
        self.labels: Dict[str, int] = {}
        self.fixups: List[Tuple[int, str, str]] = []  # (word_idx, kind, label)
        self.pool32: List[Tuple[str, int]] = []
        self.pool16: List[Tuple[str, int]] = []
        self.literal_checks: List[Tuple[int, str, int]] = []

    @property
    def pc(self) -> int:
        return self.base + len(self.words) * 2

    def label(self, name: str) -> None:
        if name in self.labels:
            raise ValueError(f"Duplicate label {name!r}")
        self.labels[name] = self.pc

    def emit(self, w: int) -> None:
        self.words.append(w & 0xFFFF)

    def bra_l(self, target: str) -> None:
        idx = len(self.words)
        self.emit(0xA000)
        self.fixups.append((idx, "bra", target))

    def bt_l(self, target: str) -> None:
        idx = len(self.words)
        self.emit(0x8900)
        self.fixups.append((idx, "bt", target))

    def bf_l(self, target: str) -> None:
        idx = len(self.words)
        self.emit(0x8B00)
        self.fixups.append((idx, "bf", target))

    def movl_pc(self, label: str, rn: int) -> None:
        idx = len(self.words)
        self.emit(0xD000 | ((rn & 0xF) << 8))
        self.fixups.append((idx, "movl", label))

    def movw_pc(self, label: str, rn: int) -> None:
        idx = len(self.words)
        self.emit(0x9000 | ((rn & 0xF) << 8))
        self.fixups.append((idx, "movw", label))

    def align4(self, pad_word: int = 0x0009) -> None:
        if len(self.words) % 2 != 0:
            self.emit(pad_word)

    def add_pool32(self, name: str, value: int) -> None:
        self.align4()
        self.label(name)
        self.emit((value >> 16) & 0xFFFF)
        self.emit(value & 0xFFFF)

    def add_pool16(self, name: str, value: int) -> None:
        self.label(name)
        self.emit(value & 0xFFFF)

    def finalize(self) -> bytes:
        for idx, kind, tgt in self.fixups:
            if tgt not in self.labels:
                raise ValueError(f"Unresolved SH-2 label {tgt!r}")
            pc = self.base + idx * 2
            t_addr = self.labels[tgt]
            if kind in ("bt", "bf"):
                disp = (t_addr - (pc + 4)) // 2
                if not (-128 <= disp <= 127):
                    raise ValueError(f"Branch {kind} to {tgt} out of range ({disp})")
                self.words[idx] = (self.words[idx] & 0xFF00) | (disp & 0xFF)
            elif kind == "bra":
                disp = (t_addr - (pc + 4)) // 2
                if not (-2048 <= disp <= 2047):
                    raise ValueError(f"Branch bra to {tgt} out of range ({disp})")
                self.words[idx] = 0xA000 | (disp & 0xFFF)
            elif kind == "movl":
                if t_addr % 4 != 0:
                    raise ValueError(f"mov.l target {tgt} at 0x{t_addr:06X} not 4-byte aligned")
                disp = (t_addr - ((pc & ~3) + 4)) // 4
                if not (0 <= disp <= 255):
                    raise ValueError(f"mov.l pool {tgt} out of range ({disp})")
                self.words[idx] = (self.words[idx] & 0xFF00) | disp
            elif kind == "movw":
                if t_addr % 2 != 0:
                    raise ValueError(f"mov.w target {tgt} at 0x{t_addr:06X} not 2-byte aligned")
                disp = (t_addr - (pc + 4)) // 2
                if not (0 <= disp <= 255):
                    raise ValueError(f"mov.w pool {tgt} out of range ({disp})")
                self.words[idx] = (self.words[idx] & 0xFF00) | disp

        out = bytearray()
        for w in self.words:
            out.extend(struct.pack(">H", w))
        return bytes(out)


def build_relocated_live_sci_patch(
    *,
    patch_base: int,
    page_addr: int,
    page_size: int,
    ram_base: int,
    orig_init_addr: int,
    orig_nrc_addr: Optional[int] = None,
    sci1_tx_addr: Optional[int] = None,
    sid: int = UPREV_DEFAULT_SID,
    ram_guard_magic: int = UPREV_RAM_GUARD_MAGIC,
    table_descriptors: Optional[Sequence[Tuple[int, int, int]]] = None,
    transport: str = "sci1",
    can_sid: int = UPREV_DEFAULT_CAN_SID,
    can_hooks: Optional[Dict[str, Any]] = None,
    orig_can_table_bytes: Optional[bytes] = None,
    map_page_crcs: Optional[Sequence[int]] = None,
    map_page_count: int = UPREV_DEFAULT_MAP_PAGES,
) -> Dict[str, Any]:
    """
    Assemble relocated SH-2 resident code block:
      1. Banner string (`MK-Ultra ROM Patch` + port metadata)
      2. Shared SH-2 subroutines: IEEE CRC-32 (`crc32_page`) and 0x800-byte copy
         (`copy_page_raw`), plus the expected per-page CRC-32 table.
      3. `init_ram_copy_hook`: on cold boot clears the RAM header, copies flash map
         page 1 (`page_addr`, 0x800 bytes) to `ram_base+0x40`, verifies CRC-32, then
         publishes active_map=1, CRC and guard magic (written last). Warm restart
         (`[ram_base+4] == magic`) preserves the live mirror. Tail-jumps (`jmp @r2`)
         to `orig_init_addr`.
      4. When `transport in ('sci1', 'both')`: legacy `sci1_live_rw_handler`
         (KWP SID `0xA1` subcommands 0x01/0x02/0x03; not used for EL19A CAN builds).
      5. `signature_block` (4 x 32B = 128B): `UPRV...OSRS` + `MR18` port metadata + table descriptors.
      6. When `transport in ('can', 'both')`:
         - `can_live_rw_handler` (ISO-TP `ATCAF1` SID `0xA2` on `0x7E0`/`0x7E8`):
           * sub `0x01`/`0x11`/`0x21`: Read 1B/2B/4B at `ram_base+0x40 + offset_24`
           * sub `0x02`/`0x12`/`0x22`: Write 1B/2B/4B at mirror offset (guard/bounds/alignment)
           * sub `0x03`: Guard/Layout query (`idx=0`: guard + `ram_data_base`; `idx=1`: table_count + page_size)
           * sub `0x04`: Map toggle/select `[0x04, sel]`, sel=0 toggles 1..5, sel=1..5 selects;
             CRC-verifies target flash page, interrupt-masked mirror copy, returns active map
           * sub `0x05`: Extended status `[0x05]` -> guard, active map, page count, CRC state, mode
           * sub `0x06`: Page CRC query `[0x06, idx]` -> idx + CRC-32 of flash page idx (1..N)
           * sub `0x07`: Table descriptor query `[0x07, tbl_idx]` -> page offset + length
         - Relocated & extended CAN service table (`12B header + 25*24B descriptors + 64B lut0 + 64B lut1`),
           installing `can_live_rw_handler` at descriptor index `24` (`0x18`) with `session_mask=0x7F80`.
    """
    if transport not in UPREV_VALID_TRANSPORTS:
        raise ValueError(f"Unsupported transport {transport!r}")
    want_sci1 = transport in ("sci1", "both")
    want_can = transport in ("can", "both")

    if patch_base % 4 != 0 or page_addr % 4 != 0 or ram_base % 4 != 0 or page_size % 4 != 0:
        raise ValueError("patch_base, page_addr, page_size, and ram_base must be 4-byte aligned")
    page_size = validate_map_page_size(page_size)
    if not (1 <= int(map_page_count) <= UPREV_DEFAULT_MAP_PAGES):
        raise ValueError(f"map_page_count {map_page_count} outside 1..{UPREV_DEFAULT_MAP_PAGES}")
    crc_list = list(map_page_crcs) if map_page_crcs is not None else [0] * int(map_page_count)
    if len(crc_list) != int(map_page_count):
        raise ValueError("map_page_crcs length must equal map_page_count")
    if want_sci1 and (orig_nrc_addr is None or sci1_tx_addr is None):
        raise ValueError("orig_nrc_addr and sci1_tx_addr are required for SCI1 transport")
    if want_can:
        if not can_hooks or not can_hooks.get("can_abi_verified"):
            raise ValueError("Verified can_hooks dict is required for CAN transport")
        if orig_can_table_bytes is None or len(orig_can_table_bytes) != 0x2CC:
            raise ValueError("orig_can_table_bytes (716 bytes) is required for CAN transport")
        if not ((0x00 <= can_sid <= 0x3F) or (0x80 <= can_sid <= 0xBF)):
            raise ValueError(f"can_sid 0x{can_sid:02X} outside 0x00..0x3F / 0x80..0xBF")
    if table_descriptors is not None and len(table_descriptors) > UPREV_MAX_DESCRIPTORS:
        raise ValueError(
            f"At most {UPREV_MAX_DESCRIPTORS} live table descriptors fit in the signature descriptor block"
        )

    tag = {"sci1": "SCI1", "can": "CAN-OBD2", "both": "SCI1+CAN"}[transport]
    banner = f"MK-Ultra ROM Patch v 1.03 (MR18 {tag} Port)\x00".encode("ascii")
    while len(banner) % 4 != 0:
        banner += b"\x00"

    asm_base = patch_base + len(banner)
    a = _Sh2Asm(asm_base)

    # ---- Shared subroutines: IEEE CRC-32 (zlib) and 0x800-byte page copy ----
    # crc32_page(r4=src) -> r0 = CRC-32 of 0x800 bytes. Clobbers r0,r1,r3,r4,r6,r7; preserves r2,r5,r8-r14.
    a.align4()
    a.label("crc32_page")
    a.movw_pc("L_CRC_DWORDS", 1)     # r1 = 512 longwords
    a.movl_pc("L_CRC_TABLE_PTR", 7)  # r7 = CRC-32 table address
    a.emit(0xE6FF)                   # mov #-1, r6 (crc = 0xFFFFFFFF)
    a.label("crc_dword_loop")
    a.emit(0x6342)                   # mov.l @r4, r3
    a.emit(0x7404)                   # add #4, r4
    for _byte_i in range(4):
        a.emit(0x6033)               # mov r3, r0
        a.emit(0x4029)               # shlr16 r0
        a.emit(0x4019)               # shlr8 r0   (top byte -> low 8 bits)
        a.emit(0x206A)               # xor r6, r0
        a.emit(0x600C)               # extu.b r0, r0
        a.emit(0x4008)               # shll2 r0   (*4)
        a.emit(0x307C)               # add r7, r0
        a.emit(0x6002)               # mov.l @r0, r0
        a.emit(0x4619)               # shlr8 r6
        a.emit(0x260A)               # xor r0, r6
        if _byte_i != 3:
            a.emit(0x4318)           # shll8 r3 (next byte to top)
    a.emit(0x4110)                   # dt r1
    a.bf_l("crc_dword_loop")
    a.emit(0x6063)                   # mov r6, r0
    a.emit(0x6007)                   # not r0, r0 (final XOR with 0xFFFFFFFF)
    a.emit(0x000B)                   # rts
    a.emit(0x0009)                   # nop
    a.add_pool16("L_CRC_DWORDS", page_size // 4)
    a.align4()
    a.label("L_CRC_TABLE_PTR")
    _crc_table_addr = a.pc + 4
    a.emit((_crc_table_addr >> 16) & 0xFFFF)
    a.emit(_crc_table_addr & 0xFFFF)
    a.label("L_CRC32_TABLE")
    for _idx in range(256):
        _c = _idx
        for _bit in range(8):
            _c = ((_c >> 1) ^ 0xEDB88320) if (_c & 1) else (_c >> 1)
        _c &= 0xFFFFFFFF
        a.emit((_c >> 16) & 0xFFFF)
        a.emit(_c & 0xFFFF)

    # copy_page_raw(r4=src, r5=dst): copies page_size bytes. Clobbers r1,r2,r4,r5; preserves r0,r3,r6,r7,r8-r14.
    a.align4()
    a.label("copy_page_raw")
    a.movw_pc("L_COPY_DWORDS", 1)    # r1 = page_size // 4 longwords
    a.label("copy_dword_loop")
    a.emit(0x6242)                   # mov.l @r4, r2
    a.emit(0x2522)                   # mov.l r2, @r5
    a.emit(0x7404)                   # add #4, r4
    a.emit(0x7504)                   # add #4, r5
    a.emit(0x4110)                   # dt r1
    a.bf_l("copy_dword_loop")
    a.emit(0x000B)                   # rts
    a.emit(0x0009)                   # nop
    a.add_pool16("L_COPY_DWORDS", page_size // 4)

    # Expected CRC-32 table for flash map pages 1..N (big-endian longwords).
    a.align4()
    a.label("L_MAP_PAGE_CRCS")
    for _crc in crc_list:
        a.emit((int(_crc) >> 16) & 0xFFFF)
        a.emit(int(_crc) & 0xFFFF)
    map_page_crcs_addr = a.labels["L_MAP_PAGE_CRCS"]
    crc_helper_addr = a.labels["crc32_page"]
    copy_helper_addr = a.labels["copy_page_raw"]

    # ---- Routine 1: init_ram_copy_hook ----
    # Warm restart (guard already set): skip copy, preserving live RAM edits.
    # Cold boot: clear header, copy flash page 1 -> ram_base+0x40, verify CRC-32,
    # and only then publish active_map=1 + CRC + guard magic (written last).
    a.align4()
    a.label("init_ram_copy_hook")
    a.emit(0x2F46)  # mov.l r4, @-r15
    a.emit(0x2F56)  # mov.l r5, @-r15
    a.emit(0x2F66)  # mov.l r6, @-r15
    a.emit(0x2F76)  # mov.l r7, @-r15
    a.emit(0x4F22)  # sts.l pr, @-r15
    a.movl_pc("L_RAM_BASE", 5)     # r5 = ram_base
    a.emit(0x5451)  # mov.l @(4, r5), r4
    a.movl_pc("L_MAGIC", 6)        # r6 = 0xAA5555AA
    a.emit(0x3640)  # cmp/eq r4, r6
    a.bt_l("init_skip_copy")
    a.emit(0xE000)  # mov #0, r0
    a.emit(0x2502)  # mov.l r0, @r5          (active_map = 0)
    a.emit(0x1501)  # mov.l r0, @(4, r5)     (guard = 0)
    a.emit(0x1502)  # mov.l r0, @(8, r5)     (crc = 0)
    a.emit(0x1503)  # mov.l r0, @(12, r5)    (state = 0)
    a.movl_pc("L_MAP_PAGE_BASE", 4)  # r4 = page 1 flash address
    a.emit(0x7540)  # add #64, r5            -> ram_base + 0x40
    a.movl_pc("L_COPY_FN", 2)
    a.emit(0x420B)  # jsr @r2 (copy_page_raw)
    a.emit(0x0009)  # nop
    a.movl_pc("L_MAP_PAGE_BASE", 4)
    a.movl_pc("L_CRC_FN", 2)
    a.emit(0x420B)  # jsr @r2 (crc32_page) -> r0 = CRC
    a.emit(0x0009)
    a.movl_pc("L_PAGE1_CRC", 1)
    a.emit(0x3010)  # cmp/eq r1, r0
    a.bf_l("init_skip_copy")
    a.movl_pc("L_RAM_BASE", 5)
    a.emit(0x1502)  # mov.l r0, @(8, r5)     (store CRC-32)
    a.emit(0xE001)  # mov #1, r0
    a.emit(0x2502)  # mov.l r0, @r5          (active_map = 1)
    a.emit(0xE001)  # mov #1, r0
    a.emit(0x1503)  # mov.l r0, @(12, r5)    (state = 1)
    a.movl_pc("L_MAGIC", 6)
    a.emit(0x1561)  # mov.l r6, @(4, r5)     (guard magic written last)
    a.label("init_skip_copy")
    a.movl_pc("L_ORIG_INIT", 2)    # r2 = orig_init_addr
    a.emit(0x4F26)  # lds.l @r15+, pr
    a.emit(0x67F6)  # mov.l @r15+, r7
    a.emit(0x66F6)  # mov.l @r15+, r6
    a.emit(0x65F6)  # mov.l @r15+, r5
    a.emit(0x422B)  # jmp @r2
    a.emit(0x64F6)  # mov.l @r15+, r4 (delay slot)
    a.emit(0x0009)  # nop

    a.add_pool32("L_RAM_BASE", ram_base)
    a.add_pool32("L_MAGIC", ram_guard_magic)
    a.add_pool32("L_MAP_PAGE_BASE", page_addr)
    a.add_pool32("L_COPY_FN", copy_helper_addr)
    a.add_pool32("L_CRC_FN", crc_helper_addr)
    a.add_pool32("L_PAGE1_CRC", int(crc_list[0]))
    a.add_pool32("L_ORIG_INIT", orig_init_addr)

    # ---- Routine 2 (optional): sci1_live_rw_handler ----
    if want_sci1:
        assert orig_nrc_addr is not None and sci1_tx_addr is not None
        a.align4()
        a.label("sci1_live_rw_handler")
        a.emit(0x6053)  # mov r5, r0
        a.emit(0x8811)  # cmp/eq #0x11, r0
        a.bf_l("nrc_fallback_keep_r5")
        a.movl_pc("L_KWP_RX", 2)       # r2 = 0xFFFF8000
        a.emit(0x8423)  # mov.b @(3, r2), r0
        a.movl_pc("L_SIG_SID", 1)      # r1 = sign-extended SID (0xFFFFFFA1)
        a.emit(0x3010)  # cmp/eq r1, r0
        a.bf_l("nrc_fallback_11")
        a.movl_pc("L_SIG_BLOCK", 0)    # r0 = sig_block
        a.emit(0xE114)  # mov #20, r1
        a.emit(0x001C)  # mov.b @(r0, r1), r0  (enable byte 0xFF != 0)
        a.emit(0x2008)  # tst r0, r0
        a.bt_l("nrc_fallback_12")
        a.emit(0x8425)  # mov.b @(5, r2), r0   (subcommand)
        a.emit(0x8801)  # cmp/eq #1, r0
        a.bf_l("chk_sub2")
        a.bra_l("sub1_read32")
        a.emit(0x0009)
        a.label("chk_sub2")
        a.emit(0x8802)  # cmp/eq #2, r0
        a.bf_l("chk_sub3")
        a.bra_l("sub2_write_mem")
        a.emit(0x0009)
        a.label("chk_sub3")
        a.emit(0x8803)  # cmp/eq #3, r0
        a.bf_l("nrc_fallback_12")
        a.bra_l("sub3_sig_read")
        a.emit(0x0009)
        a.label("nrc_fallback_12")
        a.emit(0xE512)  # mov #0x12, r5
        a.bra_l("nrc_fallback_keep_r5")
        a.emit(0x0009)
        a.label("nrc_fallback_11")
        a.emit(0xE511)  # mov #0x11, r5
        a.label("nrc_fallback_keep_r5")
        a.movl_pc("L_ORIG_NRC", 2)     # r2 = orig_nrc_addr
        a.emit(0x422B)  # jmp @r2
        a.emit(0x0009)  # nop

        # Subcommand 0x01: Read 32 bytes from address @ 0xFFFF8006..9 -> TX[slot]
        a.label("sub1_read32")
        a.emit(0x2FE6)  # mov.l r14, @-r15
        a.emit(0x4F22)  # sts.l pr, @-r15
        a.emit(0x4F13)  # stc.l gbr, @-r15
        a.movl_pc("L_GBR_8105", 0)     # r0 = 0xFFFF8105
        a.emit(0x401E)  # ldc r0, gbr
        a.emit(0xC400)  # mov.b @(0, gbr), r0  (slot)
        a.emit(0xE3E1)  # mov #0xE1, r3
        a.emit(0x0212)  # stc gbr, r2
        a.emit(0x640C)  # extu.b r0, r4
        a.emit(0x7205)  # add #5, r2           -> 0xFFFF810A
        a.emit(0x6043)  # mov r4, r0
        a.emit(0x0234)  # mov.b r3, @(r0, r2)  -> TX[slot] = 0xE1
        a.emit(0x7201)  # add #1, r2           -> 0xFFFF810B
        a.movl_pc("L_KWP_ADDR", 1)     # r1 = 0xFFFF8006
        a.emit(0x6511)  # mov.w @r1, r5
        a.emit(0x4528)  # shll16 r5
        a.emit(0x8511)  # mov.w @(2, r1), r0
        a.emit(0x600D)  # extu.w r0, r0
        a.emit(0x350C)  # add r0, r5           -> r5 = u32_be(0xFFFF8006)
        a.emit(0x6043)  # mov r4, r0
        a.emit(0xEE20)  # mov #32, r14
        a.label("sub1_loop")
        a.emit(0x6150)  # mov.b @r5, r1
        a.emit(0x0214)  # mov.b r1, @(r0, r2)
        a.emit(0x7201)  # add #1, r2
        a.emit(0x7501)  # add #1, r5
        a.emit(0x7EFF)  # add #-1, r14
        a.emit(0x2EE8)  # tst r14, r14
        a.bf_l("sub1_loop")
        a.movl_pc("L_SCI1_TX", 2)      # r2 = sci1_tx_addr
        a.emit(0x420B)  # jsr @r2
        a.emit(0xE522)  # mov #34, r5 (delay slot)
        a.emit(0x4F17)  # ldc.l @r15+, gbr
        a.emit(0x4F26)  # lds.l @r15+, pr
        a.emit(0x000B)  # rts
        a.emit(0x6EF6)  # mov.l @r15+, r14

        # Subcommand 0x03: Read 32-byte signature / layout descriptor (idx & 3)
        a.label("sub3_sig_read")
        a.emit(0x2FE6)
        a.emit(0x4F22)
        a.emit(0x4F13)
        a.movl_pc("L_GBR_8105", 0)
        a.emit(0x401E)
        a.emit(0xC400)
        a.emit(0xE3E1)
        a.emit(0x0212)
        a.emit(0x640C)
        a.emit(0x7205)
        a.emit(0x6043)
        a.emit(0x0234)
        a.emit(0x7201)
        a.movl_pc("L_SIG_BLOCK", 5)    # r5 = sig_block
        a.movl_pc("L_KWP_ADDR", 1)     # r1 = 0xFFFF8006
        a.emit(0x6010)  # mov.b @r1, r0
        a.emit(0x600C)  # extu.b r0, r0
        sig_idx_mask = 3 if len(table_descriptors or []) <= UPREV_LEGACY_DESCRIPTORS else 7
        a.emit(0xC900 | sig_idx_mask)  # and #mask, r0
        a.emit(0x4008)  # shll2 r0
        a.emit(0x4008)  # shll2 r0
        a.emit(0x4000)  # shll r0   (* 32)
        a.emit(0x350C)  # add r0, r5
        a.emit(0x6043)  # mov r4, r0
        a.emit(0xEE20)  # mov #32, r14
        a.label("sub3_loop")
        a.emit(0x6150)  # mov.b @r5, r1
        a.emit(0x0214)  # mov.b r1, @(r0, r2)
        a.emit(0x7201)
        a.emit(0x7501)
        a.emit(0x7EFF)
        a.emit(0x2EE8)
        a.bf_l("sub3_loop")
        a.movl_pc("L_SCI1_TX", 2)
        a.emit(0x420B)
        a.emit(0xE522)  # mov #34, r5
        a.emit(0x4F17)
        a.emit(0x4F26)
        a.emit(0x000B)
        a.emit(0x6EF6)

        # Subcommand 0x02: Live Write (len = (byte[0xFFFF8000] & 0x3F) - 6) bytes from 0xFFFF800A -> @addr
        a.label("sub2_write_mem")
        a.emit(0x2FE6)
        a.emit(0x4F22)
        a.emit(0x4F13)
        a.movl_pc("L_GBR_8105", 0)
        a.emit(0x401E)
        a.emit(0xC400)
        a.emit(0xE3E1)
        a.emit(0x0212)
        a.emit(0x640C)
        a.emit(0x7205)
        a.emit(0x6043)
        a.emit(0x0234)
        a.emit(0x7201)
        a.movl_pc("L_KWP_ADDR", 1)     # r1 = 0xFFFF8006
        a.emit(0x6511)  # mov.w @r1, r5
        a.emit(0x4528)  # shll16 r5
        a.emit(0x8511)  # mov.w @(2, r1), r0
        a.emit(0x600D)  # extu.w r0, r0
        a.emit(0x350C)  # add r0, r5           -> r5 = dest addr
        a.movl_pc("L_KWP_RX", 2)       # r2 = 0xFFFF8000
        a.emit(0x6020)  # mov.b @r2, r0
        a.emit(0xC93F)  # and #0x3F, r0
        a.emit(0x70FA)  # add #-6, r0
        a.emit(0x4015)  # cmp/pl r0
        a.bf_l("sub2_send_ack")
        a.emit(0x6E03)  # mov r0, r14
        a.emit(0x720A)  # add #10, r2          -> 0xFFFF800A
        a.label("sub2_loop")
        a.emit(0x6120)  # mov.b @r2, r1
        a.emit(0x2510)  # mov.b r1, @r5
        a.emit(0x7201)
        a.emit(0x7501)
        a.emit(0x7EFF)
        a.emit(0x2EE8)
        a.bf_l("sub2_loop")
        a.label("sub2_send_ack")
        a.movl_pc("L_SCI1_TX", 2)
        a.emit(0x420B)
        a.emit(0xE502)  # mov #2, r5
        a.emit(0x4F17)
        a.emit(0x4F26)
        a.emit(0x000B)
        a.emit(0x6EF6)
        a.emit(0x0009)

        a.add_pool32("L_ORIG_NRC", orig_nrc_addr)
        a.add_pool32("L_KWP_RX", 0xFFFF8000)
        a.add_pool32("L_KWP_ADDR", 0xFFFF8006)
        a.add_pool32("L_GBR_8105", 0xFFFF8105)
        a.add_pool32("L_SCI1_TX", sci1_tx_addr)

    # ---- Signature / Descriptor block (4 x 32 bytes = 128 bytes) ----
    a.align4()
    a.label("L_SIG_BLOCK")
    sig_sid_val = (0xFFFFFF00 | (sid & 0xFF)) if (sid & 0x80) else (sid & 0xFF)
    rec0 = (
        b"UPRV"
        + struct.pack(">I", 2)
        + b"\xff\xff\xff\x01\x04\xff\xff\xff\xff\xff\xff\xff"
        + b"\xff\xff\xff\xff"
        + struct.pack(">I", sig_sid_val)
        + b"OSRS"
    )
    assert len(rec0) == 32
    tbl_list = list(table_descriptors or [])
    rec1 = b"MR18" + struct.pack(
        ">7I",
        ram_base,
        page_addr,
        page_size,
        orig_init_addr,
        orig_nrc_addr if orig_nrc_addr is not None else 0,
        sci1_tx_addr if sci1_tx_addr is not None else 0,
        len(tbl_list),
    )
    desc_cap = UPREV_LEGACY_DESCRIPTORS if len(tbl_list) <= UPREV_LEGACY_DESCRIPTORS else UPREV_MAX_DESCRIPTORS
    rec23 = bytearray(b"\xff" * (desc_cap * 4))
    for idx, (orig_a, r_a, sz) in enumerate(tbl_list[:desc_cap]):
        struct.pack_into(">HH", rec23, idx * 4, r_a - ram_base, sz)

    sig_bytes = rec0 + rec1 + bytes(rec23)
    for k in range(0, len(sig_bytes), 2):
        a.emit(struct.unpack_from(">H", sig_bytes, k)[0])

    sig_block_addr = a.labels["L_SIG_BLOCK"]
    a.labels["L_SIG_SID"] = sig_block_addr + 24

    # ---- Routine 3 (optional): can_live_rw_handler + relocated CAN SID table ----
    if want_can:
        assert can_hooks is not None and orig_can_table_bytes is not None
        a.align4()
        a.label("can_live_rw_handler")
        # Entry: r4 = payload ptr after SID (0xFFFF3BA5), r5 = req payload len (u16)
        a.emit(0x4F22)  # sts.l pr, @-r15
        a.emit(0x2FE6)  # mov.l r14, @-r15
        a.emit(0x2FD6)  # mov.l r13, @-r15
        a.emit(0x2FC6)  # mov.l r12, @-r15
        a.emit(0x2FB6)  # mov.l r11, @-r15
        a.emit(0x2FA6)  # mov.l r10, @-r15
        a.emit(0x6E43)  # mov r4, r14         (r14 = resp/req buffer)
        a.emit(0x6D5D)  # extu.w r5, r13      (r13 = req payload len)
        a.emit(0x2DD8)  # tst r13, r13
        a.bt_l("can_tramp_13")
        a.emit(0x60E0)  # mov.b @r14, r0
        a.emit(0x6C0C)  # extu.b r0, r12      (r12 = B1 = (width<<4)|subcmd)
        a.emit(0xC90F)  # and #0x0F, r0       (r0 = subcmd nibble)
        # Dispatch (wide bra after local bf keeps every conditional branch in range)
        a.emit(0x8801)  # cmp/eq #1, r0
        a.bf_l("can_disp2")
        a.bra_l("can_rw_width")
        a.emit(0x0009)
        a.label("can_disp2")
        a.emit(0x8802)  # cmp/eq #2, r0
        a.bf_l("can_disp3")
        a.bra_l("can_rw_width")
        a.emit(0x0009)
        a.label("can_disp3")
        a.emit(0x8803)  # cmp/eq #3, r0
        a.bf_l("can_disp4")
        a.bra_l("can_sub3_status")
        a.emit(0x0009)
        a.label("can_disp4")
        a.emit(0x8804)  # cmp/eq #4, r0
        a.bf_l("can_disp5")
        a.bra_l("can_sub4_map")
        a.emit(0x0009)
        a.label("can_disp5")
        a.emit(0x8805)  # cmp/eq #5, r0
        a.bf_l("can_disp6")
        a.bra_l("can_sub5_extstatus")
        a.emit(0x0009)
        a.label("can_disp6")
        a.emit(0x8806)  # cmp/eq #6, r0
        a.bf_l("can_disp7")
        a.bra_l("can_sub6_pagecrc")
        a.emit(0x0009)
        a.label("can_disp7")
        a.emit(0x8807)  # cmp/eq #7, r0
        a.bf_l("can_disp_err")
        a.bra_l("can_sub7_tabledesc")
        a.emit(0x0009)
        a.label("can_disp_err")
        a.bra_l("can_err_12")
        a.emit(0x0009)

        a.label("can_tramp_13")
        a.bra_l("can_err_13")
        a.emit(0x0009)
        a.label("can_tramp_22")
        a.bra_l("can_err_22")
        a.emit(0x0009)
        a.label("can_tramp_31")
        a.bra_l("can_err_31")
        a.emit(0x0009)

        a.label("can_rw_width")
        a.emit(0x60C3)  # mov r12, r0
        a.emit(0x4009)  # shlr2 r0
        a.emit(0x4009)  # shlr2 r0
        a.emit(0xC90F)  # and #0x0F, r0       (r0 = width 0..2)
        a.emit(0xE102)  # mov #2, r1
        a.emit(0x3016)  # cmp/hi r1, r0       (width > 2?)
        a.bt_l("can_err_12_local")
        a.emit(0x6303)  # mov r0, r3          (r3 = width)
        a.emit(0xE201)  # mov #1, r2          (r2 = access_bytes)
        a.emit(0x2008)  # tst r0, r0
        a.bt_l("can_got_len")
        a.emit(0x4200)  # shll r2             (r2 = 2)
        a.emit(0x8801)  # cmp/eq #1, r0
        a.bt_l("can_got_len")
        a.emit(0x4200)  # shll r2             (r2 = 4)

        a.label("can_got_len")
        a.emit(0x60C3)  # mov r12, r0
        a.emit(0xC90F)  # and #0x0F, r0
        a.emit(0x8802)  # cmp/eq #2, r0
        a.bt_l("can_chk_wr_len")
        a.emit(0xE104)  # mov #4, r1          (Read expects B1 + 3B offset = 4)
        a.emit(0x3D10)  # cmp/eq r1, r13
        a.bf_l("can_tramp_13")
        a.bra_l("can_chk_guard")
        a.emit(0x0009)

        a.label("can_err_12_local")
        a.bra_l("can_err_12")
        a.emit(0x0009)

        a.label("can_chk_wr_len")
        a.emit(0xE104)  # mov #4, r1
        a.emit(0x312C)  # add r2, r1          (Write expects 4 + access_bytes)
        a.emit(0x3D10)  # cmp/eq r1, r13
        a.bf_l("can_tramp_13")

        a.label("can_chk_guard")
        a.movl_pc("L_CAN_RAM_BASE", 1)
        a.emit(0x5011)  # mov.l @(4, r1), r0
        a.movl_pc("L_CAN_MAGIC", 6)
        a.emit(0x3060)  # cmp/eq r6, r0
        a.bf_l("can_tramp_22")

        # Extract 24-bit big-endian offset from r14[1..3] -> r5
        a.emit(0x84E1)  # mov.b @(1, r14), r0
        a.emit(0x650C)  # extu.b r0, r5
        a.emit(0x4518)  # shll8 r5
        a.emit(0x4518)  # shll8 r5
        a.emit(0x84E2)  # mov.b @(2, r14), r0
        a.emit(0x660C)  # extu.b r0, r6
        a.emit(0x4618)  # shll8 r6
        a.emit(0x256B)  # or r6, r5
        a.emit(0x84E3)  # mov.b @(3, r14), r0
        a.emit(0x660C)  # extu.b r0, r6
        a.emit(0x256B)  # or r6, r5

        # Alignment check based on width in r3 (1->even, 2->4B aligned)
        a.emit(0x6033)  # mov r3, r0
        a.emit(0x2008)  # tst r0, r0
        a.bt_l("can_chk_bounds")
        a.emit(0x8801)  # cmp/eq #1, r0
        a.bf_l("can_chk_align4")
        a.emit(0x6053)  # mov r5, r0
        a.emit(0xC801)  # tst #1, r0
        a.bf_l("can_tramp_13")
        a.bra_l("can_chk_bounds")
        a.emit(0x0009)
        a.label("can_chk_align4")
        a.emit(0x6053)  # mov r5, r0
        a.emit(0xC803)  # tst #3, r0
        a.bf_l("can_tramp_13")

        # Bounds check: offset + access_bytes <= page_size
        a.label("can_chk_bounds")
        a.emit(0x6653)  # mov r5, r6
        a.emit(0x362C)  # add r2, r6
        a.movl_pc("L_CAN_PAGE_SIZE", 7)
        a.emit(0x3676)  # cmp/hi r7, r6
        a.bt_l("can_tramp_31")

        # r5 = ram_data_base + offset
        a.movl_pc("L_CAN_RAM_DATA", 6)
        a.emit(0x356C)  # add r6, r5

        # If subcmd == 2 (Write), commit 1B / 2B / 4B from r14[4..] -> @r5
        a.emit(0x60C3)  # mov r12, r0
        a.emit(0xC90F)  # and #0x0F, r0
        a.emit(0x8802)  # cmp/eq #2, r0
        a.bf_l("can_readback")
        a.emit(0x6033)  # mov r3, r0
        a.emit(0x2008)  # tst r0, r0
        a.bf_l("can_wr_w12")
        a.emit(0x84E4)  # mov.b @(4, r14), r0
        a.emit(0x2500)  # mov.b r0, @r5
        a.bra_l("can_readback")
        a.emit(0x0009)
        a.label("can_wr_w12")
        a.emit(0x8801)  # cmp/eq #1, r0
        a.bf_l("can_wr_w4")
        a.emit(0x84E4)  # mov.b @(4, r14), r0
        a.emit(0x600C)  # extu.b r0, r0
        a.emit(0x4018)  # shll8 r0
        a.emit(0x6603)  # mov r0, r6
        a.emit(0x84E5)  # mov.b @(5, r14), r0
        a.emit(0x600C)  # extu.b r0, r0
        a.emit(0x206B)  # or r6, r0
        a.emit(0x2501)  # mov.w r0, @r5
        a.bra_l("can_readback")
        a.emit(0x0009)
        a.label("can_wr_w4")
        a.emit(0x84E4)  # mov.b @(4, r14), r0
        a.emit(0x600C)  # extu.b r0, r0
        a.emit(0x4018)  # shll8 r0
        a.emit(0x6603)  # mov r0, r6
        a.emit(0x84E5)  # mov.b @(5, r14), r0
        a.emit(0x600C)  # extu.b r0, r0
        a.emit(0x260B)  # or r0, r6
        a.emit(0x4618)  # shll8 r6
        a.emit(0x84E6)  # mov.b @(6, r14), r0
        a.emit(0x600C)  # extu.b r0, r0
        a.emit(0x260B)  # or r0, r6
        a.emit(0x4618)  # shll8 r6
        a.emit(0x84E7)  # mov.b @(7, r14), r0
        a.emit(0x600C)  # extu.b r0, r0
        a.emit(0x206B)  # or r6, r0
        a.emit(0x2502)  # mov.l r0, @r5

        # Read back committed RAM value into r14[2..5] (padded 0x00 on right) & send 6-byte payload
        a.label("can_readback")
        a.emit(0xE000)  # mov #0, r0
        a.emit(0x80E2)  # mov.b r0, @(2, r14)
        a.emit(0x80E3)  # mov.b r0, @(3, r14)
        a.emit(0x80E4)  # mov.b r0, @(4, r14)
        a.emit(0x80E5)  # mov.b r0, @(5, r14)
        a.emit(0x6033)  # mov r3, r0
        a.emit(0x2008)  # tst r0, r0
        a.bf_l("can_rd_w12")
        a.emit(0x6050)  # mov.b @r5, r0
        a.emit(0x80E2)  # mov.b r0, @(2, r14)
        a.bra_l("can_send_ok")
        a.emit(0x0009)
        a.label("can_rd_w12")
        a.emit(0x8801)  # cmp/eq #1, r0
        a.bf_l("can_rd_w4")
        a.emit(0x6051)  # mov.w @r5, r0
        a.emit(0x80E3)  # mov.b r0, @(3, r14)
        a.emit(0x4019)  # shlr8 r0
        a.emit(0x80E2)  # mov.b r0, @(2, r14)
        a.bra_l("can_send_ok")
        a.emit(0x0009)
        a.label("can_rd_w4")
        a.emit(0x6052)  # mov.l @r5, r0
        a.emit(0x80E5)  # mov.b r0, @(5, r14)
        a.emit(0x4019)  # shlr8 r0
        a.emit(0x80E4)  # mov.b r0, @(4, r14)
        a.emit(0x4019)  # shlr8 r0
        a.emit(0x80E3)  # mov.b r0, @(3, r14)
        a.emit(0x4019)  # shlr8 r0
        a.emit(0x80E2)  # mov.b r0, @(2, r14)

        a.label("can_send_ok")
        a.emit(0x60C3)  # mov r12, r0
        a.emit(0x2E00)  # mov.b r0, @r14    (B1 echo)
        a.emit(0xE000)  # mov #0, r0
        a.emit(0x80E1)  # mov.b r0, @(1, r14) (ERR=0)
        a.movl_pc("L_CAN_CH_VAR", 6)
        a.emit(0x6460)  # mov.b @r6, r4
        a.movl_pc("L_CAN_TX_SEND", 2)
        a.emit(0x420B)  # jsr @r2
        a.emit(0xE506)  # mov #6, r5 (delay slot -> 7B ISO-TP SF: E2 B1 00 D0..D3)
        a.bra_l("can_done")
        a.emit(0x0009)

        # Subcommand 0x03: Status / Layout query (idx=0: guard + ram_data_base; idx=1: tbl_cnt + page_size)
        a.label("can_sub3_status")
        a.emit(0x60D3)  # mov r13, r0
        a.emit(0x8801)  # cmp/eq #1, r0
        a.bt_l("can_s3_idx0")
        a.emit(0x8802)  # cmp/eq #2, r0
        a.bf_l("can_s3_tramp_13")
        a.emit(0x84E1)  # mov.b @(1, r14), r0
        a.emit(0x600C)  # extu.b r0, r0
        a.emit(0x2008)  # tst r0, r0
        a.bt_l("can_s3_idx0")
        a.emit(0x8801)  # cmp/eq #1, r0
        a.bf_l("can_s3_tramp_31")
        # idx=1: [B1, table_count, page_size_hi, page_size_lo, 1, 3]
        a.emit(0x60C3)  # mov r12, r0
        a.emit(0x2E00)  # mov.b r0, @r14
        a.movl_pc("L_CAN_TBL_CNT", 0)
        a.emit(0x80E1)  # mov.b r0, @(1, r14)
        a.movl_pc("L_CAN_PAGE_SIZE", 0)
        a.emit(0x80E3)  # mov.b r0, @(3, r14)
        a.emit(0x4019)  # shlr8 r0
        a.emit(0x80E2)  # mov.b r0, @(2, r14)
        a.emit(0xE001)  # mov #1, r0
        a.emit(0x80E4)  # mov.b r0, @(4, r14)
        a.emit(0xE003)  # mov #3, r0
        a.emit(0x80E5)  # mov.b r0, @(5, r14)
        a.movl_pc("L_CAN_CH_VAR", 6)
        a.emit(0x6460)  # mov.b @r6, r4
        a.movl_pc("L_CAN_TX_SEND", 2)
        a.emit(0x420B)  # jsr @r2
        a.emit(0xE506)  # mov #6, r5
        a.bra_l("can_done")
        a.emit(0x0009)

        a.label("can_s3_idx0")
        a.emit(0x60C3)  # mov r12, r0
        a.emit(0x2E00)  # mov.b r0, @r14
        a.movl_pc("L_CAN_RAM_BASE", 1)
        a.emit(0x5011)  # mov.l @(4, r1), r0
        a.movl_pc("L_CAN_MAGIC", 6)
        a.emit(0x3060)  # cmp/eq r6, r0
        a.emit(0x0029)  # movt r0
        a.emit(0x80E1)  # mov.b r0, @(1, r14)
        a.movl_pc("L_CAN_RAM_DATA", 0)
        a.emit(0x80E5)  # mov.b r0, @(5, r14)
        a.emit(0x4019)  # shlr8 r0
        a.emit(0x80E4)  # mov.b r0, @(4, r14)
        a.emit(0x4019)  # shlr8 r0
        a.emit(0x80E3)  # mov.b r0, @(3, r14)
        a.emit(0x4019)  # shlr8 r0
        a.emit(0x80E2)  # mov.b r0, @(2, r14)
        a.movl_pc("L_CAN_CH_VAR", 6)
        a.emit(0x6460)  # mov.b @r6, r4
        a.movl_pc("L_CAN_TX_SEND", 2)
        a.emit(0x420B)  # jsr @r2
        a.emit(0xE506)  # mov #6, r5
        a.bra_l("can_done")
        a.emit(0x0009)

        a.label("can_s3_tramp_13")
        a.bra_l("can_err_13")
        a.emit(0x0009)
        a.label("can_s3_tramp_31")
        a.bra_l("can_err_31")
        a.emit(0x0009)

        # Subcommand 0x04: Map toggle/select. Request [0x04, sel] (len=2)
        #   sel=0 -> toggle active map (1..N wrapping); sel=1..N -> direct select.
        #   Guard required; target flash page CRC-32 must match build-time table;
        #   copy to RAM mirror with interrupts masked; header active map updated.
        #   Positive response: [0x04, 0x00, active_map, prev_map, page_count, 0x01]
        a.label("can_sub4_map")
        a.emit(0x60D3)  # mov r13, r0
        a.emit(0x8802)  # cmp/eq #2, r0
        a.bt_l("can_s4_len_ok")
        a.bra_l("can_err_13")
        a.emit(0x0009)
        a.label("can_s4_len_ok")
        a.movl_pc("L_CAN_RAM_BASE", 1)
        a.emit(0x5011)  # mov.l @(4, r1), r0
        a.movl_pc("L_CAN_MAGIC", 6)
        a.emit(0x3060)  # cmp/eq r6, r0
        a.bt_l("can_s4_guard_ok")
        a.bra_l("can_err_22")
        a.emit(0x0009)
        a.label("can_s4_guard_ok")
        a.emit(0x84E1)  # mov.b @(1, r14), r0 (selector)
        a.emit(0x600C)  # extu.b r0, r0
        a.emit(0x2008)  # tst r0, r0
        a.bf_l("can_s4_direct")
        # Toggle: prev = u32[ram_base] -> r11
        a.emit(0x6012)  # mov.l @r1, r0
        a.emit(0x600C)  # extu.b r0, r0
        a.emit(0x6B03)  # mov r0, r11
        a.emit(0x2008)  # tst r0, r0
        a.bf_l("can_s4_prev_nonzero")
        a.bra_l("can_s4_toggle_to1")
        a.emit(0x0009)
        a.label("can_s4_prev_nonzero")
        a.movl_pc("L_CAN_MAP_CNT", 1)
        a.emit(0x3012)  # cmp/hs r1, r0 (prev >= count?)
        a.bf_l("can_s4_toggle_inc")
        a.bra_l("can_s4_toggle_to1")
        a.emit(0x0009)
        a.label("can_s4_toggle_inc")
        a.emit(0x7001)  # add #1, r0
        a.emit(0x6A03)  # mov r0, r10 (target)
        a.bra_l("can_s4_have_target")
        a.emit(0x0009)
        a.label("can_s4_toggle_to1")
        a.emit(0xEA01)  # mov #1, r10
        a.bra_l("can_s4_have_target")
        a.emit(0x0009)
        # Direct select: validate 1..N
        a.label("can_s4_direct")
        a.movl_pc("L_CAN_MAP_CNT", 1)
        a.emit(0x3016)  # cmp/hi r1, r0 (selector > count?)
        a.bf_l("can_s4_direct_ok")
        a.bra_l("can_err_31")
        a.emit(0x0009)
        a.label("can_s4_direct_ok")
        a.emit(0x6A03)  # mov r0, r10 (target)
        a.movl_pc("L_CAN_RAM_BASE", 1)
        a.emit(0x6012)  # mov.l @r1, r0 (prev)
        a.emit(0x600C)  # extu.b r0, r0
        a.emit(0x6B03)  # mov r0, r11
        a.label("can_s4_have_target")
        # src = page_base + (target - 1) * page_size -> r4 (interrupt-safe, no MACL)
        a.movl_pc("L_CAN_PAGE_BASE", 0)
        a.emit(0x61A3)  # mov r10, r1
        a.emit(0x71FF)  # add #-1, r1
        a.emit(0x2118)  # tst r1, r1
        a.bt_l("can_s4_src1_done")
        a.movl_pc("L_CAN_PAGE_SIZE", 2)
        a.label("can_s4_src1_loop")
        a.emit(0x302C)  # add r2, r0
        a.emit(0x4110)  # dt r1
        a.bf_l("can_s4_src1_loop")
        a.label("can_s4_src1_done")
        a.emit(0x6403)  # mov r0, r4
        a.movl_pc("L_CAN_CRC_FN", 2)
        a.emit(0x420B)  # jsr @r2 (crc32_page) -> r0 = CRC
        a.emit(0x0009)
        # expected = crc_table[target-1]
        a.emit(0x62A3)  # mov r10, r2
        a.emit(0x72FF)  # add #-1, r2
        a.emit(0x4208)  # shll2 r2
        a.movl_pc("L_CAN_MAP_CRCS", 1)
        a.emit(0x312C)  # add r2, r1
        a.emit(0x6112)  # mov.l @r1, r1
        a.emit(0x3010)  # cmp/eq r1, r0
        a.bt_l("can_s4_crc_ok")
        a.bra_l("can_err_22")
        a.emit(0x0009)
        a.label("can_s4_crc_ok")
        a.emit(0x6303)  # mov r0, r3 (save verified CRC-32 across SR mask/copy)
        # Recompute src r4, dst r5 = ram_data_base (preserves r3)
        a.movl_pc("L_CAN_PAGE_BASE", 0)
        a.emit(0x61A3)  # mov r10, r1
        a.emit(0x71FF)  # add #-1, r1
        a.emit(0x2118)  # tst r1, r1
        a.bt_l("can_s4_src2_done")
        a.movl_pc("L_CAN_PAGE_SIZE", 2)
        a.label("can_s4_src2_loop")
        a.emit(0x302C)  # add r2, r0
        a.emit(0x4110)  # dt r1
        a.bf_l("can_s4_src2_loop")
        a.label("can_s4_src2_done")
        a.emit(0x6403)  # mov r0, r4 (src)
        a.movl_pc("L_CAN_RAM_DATA", 5)
        # Mask interrupts around mirror copy + header publish
        a.emit(0x0002)  # stc sr, r0
        a.emit(0x2F06)  # mov.l r0, @-r15 (save SR)
        a.movl_pc("L_CAN_SR_MASK", 1)
        a.emit(0x2019)  # and r1, r0
        a.emit(0xCBF0)  # or #0xF0, r0 (IMASK=0xF)
        a.emit(0x400E)  # ldc r0, sr
        a.movl_pc("L_CAN_COPY_FN", 2)
        a.emit(0x420B)  # jsr @r2 (copy_page_raw; preserves r3=crc)
        a.emit(0x0009)
        a.movl_pc("L_CAN_RAM_BASE", 1)
        a.emit(0x6033)  # mov r3, r0 (verified CRC-32)
        a.emit(0x1102)  # mov.l r0, @(8, r1)   (crc)
        a.emit(0x60A3)  # mov r10, r0
        a.emit(0x2102)  # mov.l r0, @r1         (active_map)
        a.emit(0xE001)  # mov #1, r0
        a.emit(0x1103)  # mov.l r0, @(12, r1)   (state=1)
        a.emit(0x60F6)  # mov.l @r15+, r0 (restore SR)
        a.emit(0x400E)  # ldc r0, sr
        # Positive response [0x04, 0, active, prev, page_count, 1]
        a.emit(0x60C3)  # mov r12, r0
        a.emit(0x2E00)  # mov.b r0, @r14
        a.emit(0xE000)  # mov #0, r0
        a.emit(0x80E1)  # ERR=0
        a.emit(0x60A3)  # mov r10, r0
        a.emit(0x80E2)  # active_map
        a.emit(0x60B3)  # mov r11, r0
        a.emit(0x80E3)  # prev_map
        a.movl_pc("L_CAN_MAP_CNT", 0)
        a.emit(0x80E4)  # page_count
        a.emit(0xE001)  # mov #1, r0
        a.emit(0x80E5)  # crc_verified=1
        a.movl_pc("L_CAN_CH_VAR", 6)
        a.emit(0x6460)  # mov.b @r6, r4
        a.movl_pc("L_CAN_TX_SEND", 2)
        a.emit(0x420B)  # jsr @r2
        a.emit(0xE506)  # mov #6, r5
        a.bra_l("can_done")
        a.emit(0x0009)

        # Subcommand 0x05: Extended status. Request [0x05] (len=1)
        # Response: [0x05, guard_ok, active_map, page_count, crc_state, 0x01]
        a.label("can_sub5_extstatus")
        a.emit(0x60D3)  # mov r13, r0
        a.emit(0x8801)  # cmp/eq #1, r0
        a.bt_l("can_s5_len_ok")
        a.bra_l("can_err_13")
        a.emit(0x0009)
        a.label("can_s5_len_ok")
        a.emit(0x60C3)  # mov r12, r0
        a.emit(0x2E00)  # mov.b r0, @r14 (B1 echo)
        a.emit(0xE000)  # mov #0, r0
        a.emit(0x80E1)  # guard=0
        a.emit(0x80E2)  # active=0
        a.emit(0x80E3)  # page_count=0
        a.emit(0x80E4)  # crc_state=0
        a.emit(0x80E5)  # mode=0
        a.movl_pc("L_CAN_RAM_BASE", 1)
        a.emit(0x5011)  # mov.l @(4, r1), r0
        a.movl_pc("L_CAN_MAGIC", 6)
        a.emit(0x3060)  # cmp/eq r6, r0
        a.bf_l("can_s5_send")
        a.emit(0xE001)  # mov #1, r0
        a.emit(0x80E1)  # guard_ok=1
        a.emit(0x6012)  # mov.l @r1, r0 (active_map u32)
        a.emit(0x80E2)  # active_map
        a.movl_pc("L_CAN_MAP_CNT", 0)
        a.emit(0x80E3)  # page_count
        a.emit(0x5013)  # mov.l @(12, r1), r0 (state)
        a.emit(0x80E4)  # crc_state
        a.emit(0xE001)  # mov #1, r0
        a.emit(0x80E5)  # mode/version=1
        a.label("can_s5_send")
        a.movl_pc("L_CAN_CH_VAR", 6)
        a.emit(0x6460)  # mov.b @r6, r4
        a.movl_pc("L_CAN_TX_SEND", 2)
        a.emit(0x420B)  # jsr @r2
        a.emit(0xE506)  # mov #6, r5
        a.bra_l("can_done")
        a.emit(0x0009)

        # Subcommand 0x06: Page CRC query. Request [0x06, idx] (len=2)
        # Response: [0x06, idx, crc32_hi, crc32_b2, crc32_b1, crc32_lo]
        a.label("can_sub6_pagecrc")
        a.emit(0x60D3)  # mov r13, r0
        a.emit(0x8802)  # cmp/eq #2, r0
        a.bt_l("can_s6_len_ok")
        a.bra_l("can_err_13")
        a.emit(0x0009)
        a.label("can_s6_len_ok")
        a.emit(0x84E1)  # mov.b @(1, r14), r0
        a.emit(0x6B0C)  # extu.b r0, r11 (idx)
        a.emit(0x2008)  # tst r0, r0
        a.bf_l("can_s6_idx_nonzero")
        a.bra_l("can_err_31")
        a.emit(0x0009)
        a.label("can_s6_idx_nonzero")
        a.movl_pc("L_CAN_MAP_CNT", 1)
        a.emit(0x3016)  # cmp/hi r1, r0 (idx > count?)
        a.bf_l("can_s6_idx_ok")
        a.bra_l("can_err_31")
        a.emit(0x0009)
        a.label("can_s6_idx_ok")
        a.emit(0x60B3)  # mov r11, r0
        a.emit(0x70FF)  # add #-1, r0
        a.emit(0x4008)  # shll2 r0
        a.movl_pc("L_CAN_MAP_CRCS", 1)
        a.emit(0x301C)  # add r1, r0
        a.emit(0x6002)  # mov.l @r0, r0 (CRC)
        a.emit(0x62C3)  # mov r12, r2
        a.emit(0x2E20)  # mov.b r2, @r14 (B1 echo)
        a.emit(0x80E5)  # mov.b r0, @(5, r14)
        a.emit(0x4019)  # shlr8 r0
        a.emit(0x80E4)  # mov.b r0, @(4, r14)
        a.emit(0x4019)  # shlr8 r0
        a.emit(0x80E3)  # mov.b r0, @(3, r14)
        a.emit(0x4019)  # shlr8 r0
        a.emit(0x80E2)  # mov.b r0, @(2, r14)
        a.emit(0x60B3)  # mov r11, r0 (idx)
        a.emit(0x80E1)  # mov.b r0, @(1, r14) (idx)
        a.movl_pc("L_CAN_CH_VAR", 6)
        a.emit(0x6460)  # mov.b @r6, r4
        a.movl_pc("L_CAN_TX_SEND", 2)
        a.emit(0x420B)  # jsr @r2
        a.emit(0xE506)  # mov #6, r5
        a.bra_l("can_done")
        a.emit(0x0009)

        # Subcommand 0x07: Table descriptor query. Request [0x07, tbl_idx] (len=2)
        # Response: [0x07, tbl_idx, off_hi, off_lo, len_hi, len_lo]
        # off = descriptor RAM offset relative to ram_data_base (direct read/write offset)
        a.label("can_sub7_tabledesc")
        a.emit(0x60D3)  # mov r13, r0
        a.emit(0x8802)  # cmp/eq #2, r0
        a.bt_l("can_s7_len_ok")
        a.bra_l("can_err_13")
        a.emit(0x0009)
        a.label("can_s7_len_ok")
        a.emit(0x84E1)  # mov.b @(1, r14), r0
        a.emit(0x6B0C)  # extu.b r0, r11 (idx)
        a.movl_pc("L_CAN_TBL_CNT", 1)
        a.emit(0x3012)  # cmp/hs r1, r0 (idx >= count?)
        a.bf_l("can_s7_idx_ok")
        a.bra_l("can_err_31")
        a.emit(0x0009)
        a.label("can_s7_idx_ok")
        a.emit(0x60B3)  # mov r11, r0
        a.emit(0x4008)  # shll2 r0
        a.movl_pc("L_CAN_SIG_BLOCK", 1)
        a.emit(0x301C)  # add r1, r0 (sig + idx*4)
        a.emit(0x7040)  # add #64, r0 (rec23 descriptors)
        a.emit(0x6201)  # mov.w @r0, r2 (offset incl. 0x40 header)
        a.emit(0x8501)  # mov.w @(2, r0), r0 (length)
        a.emit(0x6103)  # mov r0, r1 (length)
        a.emit(0x6023)  # mov r2, r0 (offset)
        a.emit(0x600D)  # extu.w r0, r0
        a.emit(0x70C0)  # add #-64, r0 (relative to ram_data_base)
        a.emit(0x62C3)  # mov r12, r2
        a.emit(0x2E20)  # mov.b r2, @r14 (B1 echo)
        a.emit(0x80E3)  # mov.b r0, @(3, r14) (off_lo)
        a.emit(0x4019)  # shlr8 r0
        a.emit(0x80E2)  # mov.b r0, @(2, r14) (off_hi)
        a.emit(0x6013)  # mov r1, r0 (length)
        a.emit(0x80E5)  # mov.b r0, @(5, r14) (len_lo)
        a.emit(0x4019)  # shlr8 r0
        a.emit(0x80E4)  # mov.b r0, @(4, r14) (len_hi)
        a.emit(0x60B3)  # mov r11, r0 (idx)
        a.emit(0x80E1)  # mov.b r0, @(1, r14) (idx)
        a.movl_pc("L_CAN_CH_VAR", 6)
        a.emit(0x6460)  # mov.b @r6, r4
        a.movl_pc("L_CAN_TX_SEND", 2)
        a.emit(0x420B)  # jsr @r2
        a.emit(0xE506)  # mov #6, r5
        a.bra_l("can_done")
        a.emit(0x0009)

        # Negative response exits
        a.label("can_err_12")
        a.bra_l("can_send_nrc")
        a.emit(0xE512)  # mov #0x12, r5
        a.label("can_err_13")
        a.bra_l("can_send_nrc")
        a.emit(0xE513)  # mov #0x13, r5
        a.label("can_err_22")
        a.bra_l("can_send_nrc")
        a.emit(0xE522)  # mov #0x22, r5
        a.label("can_err_31")
        a.emit(0xE531)  # mov #0x31, r5

        a.label("can_send_nrc")
        a.movl_pc("L_CAN_CH_VAR", 6)
        a.emit(0x6460)  # mov.b @r6, r4
        a.movl_pc("L_CAN_NRC_SET", 2)
        a.emit(0x420B)  # jsr @r2
        a.emit(0x0009)
        a.movl_pc("L_CAN_CH_VAR", 6)
        a.emit(0x6460)  # mov.b @r6, r4
        a.movl_pc("L_CAN_TX_SEND", 2)
        a.emit(0x420B)  # jsr @r2
        a.emit(0xE500)  # mov #0, r5

        a.label("can_done")
        a.emit(0x6AF6)  # mov.l @r15+, r10
        a.emit(0x6BF6)  # mov.l @r15+, r11
        a.emit(0x6CF6)  # mov.l @r15+, r12
        a.emit(0x6DF6)  # mov.l @r15+, r13
        a.emit(0x6EF6)  # mov.l @r15+, r14
        a.emit(0x4F26)  # lds.l @r15+, pr
        a.emit(0x000B)  # rts
        a.emit(0x0009)

        a.add_pool32("L_CAN_RAM_BASE", ram_base)
        a.add_pool32("L_CAN_RAM_DATA", ram_base + UPREV_HDR_SIZE)
        a.add_pool32("L_CAN_MAGIC", ram_guard_magic)
        a.add_pool32("L_CAN_CH_VAR", int(can_hooks["ch_var_addr"]))
        a.add_pool32("L_CAN_NRC_SET", int(can_hooks["can_nrc_set_fn"]))
        a.add_pool32("L_CAN_TX_SEND", int(can_hooks["can_tx_send_fn"]))
        a.add_pool32("L_CAN_PAGE_BASE", page_addr)
        a.add_pool32("L_CAN_MAP_CRCS", map_page_crcs_addr)
        a.add_pool32("L_CAN_CRC_FN", crc_helper_addr)
        a.add_pool32("L_CAN_COPY_FN", copy_helper_addr)
        a.add_pool32("L_CAN_SR_MASK", 0xFFFFFF0F)
        a.add_pool32("L_CAN_SIG_BLOCK", sig_block_addr)
        a.add_pool32("L_CAN_PAGE_SIZE", page_size)
        a.add_pool32("L_CAN_TBL_CNT", len(tbl_list) & 0xFF)
        a.add_pool32("L_CAN_MAP_CNT", int(map_page_count))

        # Relocated + extended CAN service descriptor table + LUTs
        a.align4()
        a.label("L_CAN_TBL_BASE")
        can_handler_addr = a.labels["can_live_rw_handler"]
        # 12B header + 24*24B existing descriptors = 0x24C (588 bytes)
        hdr_and_descs = orig_can_table_bytes[:0x24C]
        resp_sid = (can_sid + 0x40) & 0xFF
        new_desc = struct.pack(
            ">6I",
            resp_sid << 24,
            0x7F800000,
            0,
            can_handler_addr,
            0,
            0,
        )
        lut0_new = bytearray(orig_can_table_bytes[0x24C:0x28C])
        lut1_new = bytearray(orig_can_table_bytes[0x28C:0x2CC])
        if 0x00 <= can_sid <= 0x3F:
            lut0_new[can_sid] = 24
        else:
            lut1_new[can_sid - 0x80] = 24
        full_can_tbl = hdr_and_descs + new_desc + bytes(lut0_new) + bytes(lut1_new)
        assert len(full_can_tbl) == 0x2CC + 24
        for k in range(0, len(full_can_tbl), 2):
            a.emit(struct.unpack_from(">H", full_can_tbl, k)[0])

    code_and_sig = a.finalize()
    full_blob = banner + code_and_sig
    can_tbl_base = a.labels.get("L_CAN_TBL_BASE")
    return {
        "patch_base": patch_base,
        "patch_end": patch_base + len(full_blob),
        "total_bytes": len(full_blob),
        "transport": transport,
        "init_hook_addr": a.labels["init_ram_copy_hook"],
        "nrc_hook_addr": a.labels.get("sci1_live_rw_handler"),
        "can_handler_addr": a.labels.get("can_live_rw_handler"),
        "can_table_reloc": (
            {
                "struct_base": can_tbl_base,
                "struct_plus8": can_tbl_base + 8,
                "struct_plus12": can_tbl_base + 12,
                "lut0": can_tbl_base + 0x264,
                "lut1": can_tbl_base + 0x2A4,
                "new_descriptor_index": 24,
                "can_sid": can_sid,
                "resp_sid": (can_sid + 0x40) & 0xFF,
            }
            if can_tbl_base is not None
            else None
        ),
        "sig_block_addr": sig_block_addr,
        "sig_sid_literal_addr": a.labels["L_SIG_SID"],
        "crc_table_addr": a.labels["L_CRC32_TABLE"],
        "map_page_crcs_addr": a.labels["L_MAP_PAGE_CRCS"],
        "crc_helper_addr": a.labels["crc32_page"],
        "copy_helper_addr": a.labels["copy_page_raw"],
        "map_page_count": int(map_page_count),
        "map_page_crcs": [int(c) for c in crc_list],
        "patch_bytes": full_blob,
    }


# ---------------------------------------------------------------------------
# Part 4: End-to-End Target Patcher (`port_live_sci_to_rom`)
# ---------------------------------------------------------------------------


def _validate_out_rom_path(
    out_rom_path: Path,
    *,
    source_rom_path: Optional[Path] = None,
    allow_protected_write: bool = False,
) -> None:
    """Refuse unsafe output targets: protected dirs, source ROM, canonical EL19A target."""
    if allow_protected_write:
        return
    resolved = out_rom_path.resolve()
    parts_upper = {part.upper() for part in resolved.parts}
    for prot in ("CALIBRATIONS", "FINDINGS", "EVIDENCE", "CONTROL"):
        if prot in parts_upper:
            raise ValueError(f"Refusing to write patched ROM into protected directory {prot}/: {out_rom_path}")
    canonical_target = (ROOT_DIR / "VERSA f501.bin").resolve()
    if resolved == canonical_target:
        raise ValueError(f"Refusing to overwrite canonical source ROM: {out_rom_path}")
    if source_rom_path is not None and resolved == source_rom_path.resolve():
        raise ValueError(f"Refusing to overwrite source ROM in place: {out_rom_path}")
    if out_rom_path.exists() and out_rom_path.is_dir():
        raise ValueError(f"Output ROM path is a directory: {out_rom_path}")


def parse_map_page_spec(spec: str) -> Tuple[int, Path]:
    """Parse a CLI `--map-page IDX=PATH` override into ``(idx, path)``."""
    if "=" not in spec:
        raise ValueError(f"Invalid --map-page spec {spec!r}; expected IDX=PATH (e.g. 2=map2.bin)")
    idx_s, path_s = spec.split("=", 1)
    idx_s = idx_s.strip()
    path_s = path_s.strip()
    if not idx_s or not path_s:
        raise ValueError(f"Invalid --map-page spec {spec!r}; expected IDX=PATH (e.g. 2=map2.bin)")
    try:
        idx = int(idx_s, 0)
    except ValueError:
        raise ValueError(f"Invalid --map-page index {idx_s!r} in {spec!r}; expected 1-based integer") from None
    return idx, Path(path_s)


def parse_map_page_specs(specs: Sequence[str]) -> Dict[int, Path]:
    """Parse repeated `--map-page` specs, rejecting duplicate slot indices."""
    out: Dict[int, Path] = {}
    for spec in specs:
        idx, path = parse_map_page_spec(spec)
        if idx in out:
            raise ValueError(f"Duplicate --map-page index {idx}")
        out[idx] = path
    return out


def _load_map_page_variants(
    map_page_variants: Optional[Mapping[int, Union[bytes, bytearray, memoryview, str, Path]]],
    map_page_count: int,
    page_size: int = UPREV_MAP_PAGE_BYTES,
) -> Dict[int, Dict[str, Any]]:
    """Validate/load raw `page_size`-byte flash page payloads keyed by 1-based slot index."""
    out: Dict[int, Dict[str, Any]] = {}
    if not map_page_variants:
        return out
    for raw_idx, raw_val in map_page_variants.items():
        try:
            idx = int(raw_idx)
        except (TypeError, ValueError):
            raise ValueError(f"Map page variant index {raw_idx!r} is not an integer") from None
        if not (1 <= idx <= int(map_page_count)):
            raise ValueError(f"Map page variant index {idx} outside 1..{int(map_page_count)}")
        if idx in out:
            raise ValueError(f"Duplicate map page variant index {idx}")
        src_path: Optional[Path] = None
        if isinstance(raw_val, (str, Path)):
            src_path = Path(raw_val)
            if not src_path.is_file():
                raise ValueError(f"Map page variant {idx} file not found: {src_path}")
            data = src_path.read_bytes()
        elif isinstance(raw_val, (bytes, bytearray, memoryview)):
            data = bytes(raw_val)
        else:
            raise ValueError(
                f"Map page variant {idx} must be raw bytes or a file path, got {type(raw_val).__name__}"
            )
        if len(data) != page_size:
            raise ValueError(
                f"Map page variant {idx} must be exactly {page_size} bytes "
                f"(0x{page_size:X}), got {len(data)}"
            )
        out[idx] = {"data": data, "source_path": src_path}
    return out


def parse_map_table_spec(spec: str) -> Tuple[int, str, Path]:
    """Parse a CLI `--map-table IDX=SELECTOR=PATH` override into ``(idx, selector, path)``."""
    parts = spec.split("=", 2)
    if len(parts) != 3 or not all(p.strip() for p in parts):
        raise ValueError(
            f"Invalid --map-table spec {spec!r}; expected IDX=SELECTOR=PATH "
            "(e.g. 2=throttle_map_16x16_u16_a=map.bin, 2=0x0CD56=map.bin, or 2=@0x1E0=map.bin)"
        )
    idx_s, selector, path_s = (p.strip() for p in parts)
    try:
        idx = int(idx_s, 0)
    except ValueError:
        raise ValueError(f"Invalid --map-table index {idx_s!r} in {spec!r}; expected 1-based integer") from None
    return idx, selector, Path(path_s)


def parse_map_table_specs(specs: Sequence[str]) -> List[Tuple[int, str, Path]]:
    """Parse repeated `--map-table` specs into ``(idx, selector, path)`` triples."""
    return [parse_map_table_spec(spec) for spec in specs]


def _load_map_table_overrides(
    map_table_overrides: Optional[Sequence[Tuple[int, Any, Union[bytes, bytearray, memoryview, str, Path]]]],
    map_page_count: int,
    table_manifest: Sequence[Dict[str, Any]],
) -> Dict[int, List[Dict[str, Any]]]:
    """Resolve table-level override triples to canonical page offsets and raw payloads."""
    out: Dict[int, List[Dict[str, Any]]] = {}
    if not map_table_overrides:
        return out
    by_label: Dict[str, Dict[str, Any]] = {}
    by_addr: Dict[int, Dict[str, Any]] = {}
    by_offset: Dict[int, Dict[str, Any]] = {}
    for tm in table_manifest:
        base_tm = tm
        if tm.get("shared_slot"):
            base_tm = next(
                x for x in table_manifest if not x.get("shared_slot") and x["ram_addr"] == tm["ram_addr"]
            )
        off = int(base_tm["ram_offset_in_page"])
        by_label[str(tm["label"]).lower()] = base_tm
        by_addr[int(str(tm["orig_flash_addr"]), 16)] = base_tm
        by_offset[off] = base_tm

    seen_slots: set[Tuple[int, int]] = set()
    for entry in map_table_overrides:
        if not isinstance(entry, (tuple, list)) or len(entry) != 3:
            raise ValueError(
                "map_table_overrides entries must be (page_index, selector, data_or_path) triples"
            )
        raw_idx, raw_selector, raw_val = entry
        try:
            idx = int(raw_idx)
        except (TypeError, ValueError):
            raise ValueError(f"Map table override page index {raw_idx!r} is not an integer") from None
        if not (1 <= idx <= int(map_page_count)):
            raise ValueError(f"Map table override page index {idx} outside 1..{int(map_page_count)}")

        if isinstance(raw_selector, int):
            sel_str = f"0x{raw_selector:05X}"
            base_tm = by_addr.get(int(raw_selector))
        else:
            sel_str = str(raw_selector).strip()
            if sel_str.startswith("@"):
                try:
                    off = int(sel_str[1:], 0)
                except ValueError:
                    raise ValueError(f"Invalid map table offset selector {sel_str!r}") from None
                base_tm = by_offset.get(off)
            elif sel_str.lower().startswith("0x"):
                try:
                    addr = int(sel_str, 16)
                except ValueError:
                    raise ValueError(f"Invalid map table address selector {sel_str!r}") from None
                base_tm = by_addr.get(addr)
            else:
                base_tm = by_label.get(sel_str.lower())
        if base_tm is None:
            known = ", ".join(sorted({str(tm["label"]) for tm in table_manifest}))
            raise ValueError(
                f"Map table override selector {raw_selector!r} did not match any live table "
                f"(use label, 0xADDR, or @0xOFFSET; known tables: {known})"
            )
        off = int(base_tm["ram_offset_in_page"])
        key = (idx, off)
        if key in seen_slots:
            raise ValueError(
                f"Duplicate map table override for page {idx} table {base_tm['label']} (offset 0x{off:03X})"
            )
        seen_slots.add(key)

        src_path: Optional[Path] = None
        if isinstance(raw_val, (str, Path)):
            src_path = Path(raw_val)
            if not src_path.is_file():
                raise ValueError(f"Map table override page {idx} table {base_tm['label']} file not found: {src_path}")
            data = src_path.read_bytes()
        elif isinstance(raw_val, (bytes, bytearray, memoryview)):
            data = bytes(raw_val)
        else:
            raise ValueError(
                f"Map table override page {idx} table {base_tm['label']} must be raw bytes or a file path, "
                f"got {type(raw_val).__name__}"
            )
        expected_len = int(base_tm["byte_length"])
        if len(data) != expected_len:
            raise ValueError(
                f"Map table override page {idx} table {base_tm['label']} must be exactly {expected_len} bytes, "
                f"got {len(data)}"
            )
        out.setdefault(idx, []).append(
            {
                "label": base_tm["label"],
                "selector": sel_str,
                "ram_offset_in_page": off,
                "byte_length": expected_len,
                "data": data,
                "source_path": src_path,
            }
        )
    return out


def port_live_sci_to_rom(
    target_rom: bytes,
    *,
    ram_base: Optional[int] = None,
    sid: int = UPREV_DEFAULT_SID,
    donor_stock: Optional[bytes] = None,
    donor_tuned: Optional[bytes] = None,
    table_specs: Optional[Sequence[str]] = None,
    out_rom_path: Optional[Path] = None,
    allow_protected_write: bool = False,
    source_rom_path: Optional[Path] = None,
    transport: str = "sci1",
    can_sid: int = UPREV_DEFAULT_CAN_SID,
    map_page_count: int = UPREV_DEFAULT_MAP_PAGES,
    map_page_variants: Optional[Mapping[int, Union[bytes, bytearray, memoryview, str, Path]]] = None,
    map_table_overrides: Optional[
        Sequence[Tuple[int, Any, Union[bytes, bytearray, memoryview, str, Path]]]
    ] = None,
    page_size: Optional[int] = None,
    profile: str = "em43a",
) -> Tuple[bytes, Dict[str, Any]]:
    """
    Port UpRev's live calibration RAM shadow & diagnostic read/write protocol
    (`sci1` KWP2000 SID 0xA1, `can` ISO-TP SID 0xA2, or `both`) plus the MK-Ultra
    multi-page map switcher onto a compatible MR18 SH7058 ROM buffer, verify all
    SH-2 relocations and checksums, and optionally write the resulting `.bin`.

    The flash map pages default to 0x800 bytes (`0x8C0` when ``profile='el19a-stage2'``),
    five pages by default (`UPREV_DEFAULT_MAP_PAGES`), and up to 32 unique descriptors.
    Every slot defaults to the matched-table payload built from ``target_rom``;
    ``map_page_variants`` supplies complete raw `page_size`-byte page images and
    ``map_table_overrides`` supplies table-sized overrides applied on top of that
    slot's page. Each page's CRC-32 is recomputed before emitting the CRC table.
    """
    if out_rom_path is not None:
        _validate_out_rom_path(
            out_rom_path,
            source_rom_path=source_rom_path,
            allow_protected_write=allow_protected_write,
        )

    if transport not in UPREV_VALID_TRANSPORTS:
        raise ValueError(f"Unsupported transport {transport!r}; expected one of {UPREV_VALID_TRANSPORTS}")
    if profile not in UPREV_VALID_PROFILES:
        raise ValueError(f"Unsupported profile {profile!r}; expected one of {UPREV_VALID_PROFILES}")
    if page_size is None:
        max_page_bytes = (
            UPREV_MAX_CONTIGUOUS_PAGE_BYTES if profile == "el19a-stage2" else UPREV_MAP_PAGE_BYTES
        )
    else:
        max_page_bytes = validate_map_page_size(page_size)
    alloc_size = UPREV_HDR_SIZE + max_page_bytes

    want_sci1 = transport in ("sci1", "both")
    want_can = transport in ("can", "both")

    req_ram = (0xFFFF4100 if profile == "el19a-stage2" else 0xFFFF6800) if ram_base is None else int(ram_base)
    probe = probe_mr18_port_target(
        target_rom,
        preferred_ram_base=req_ram,
        donor_stock=donor_stock,
        donor_tuned=donor_tuned,
        table_specs=table_specs,
        transport=transport,
        can_sid=can_sid,
        page_size=max_page_bytes,
        profile=profile,
    )
    if not probe["compatible"]:
        raise ValueError(f"Target ROM is incompatible with live-{transport} port: " + "; ".join(probe["blockers"]))

    matched = probe["matched_tables"]
    if not matched:
        raise ValueError("No calibration tables selected or matched to port into live RAM")

    # Select final RAM base and capacity (`0x40` header + `max_page_bytes`)
    if ram_base is not None:
        ram_refs = scan_ram_references(target_rom)
        ok_req, reasons_req = is_ram_window_free(ram_refs, req_ram, alloc_size)
        if not ok_req:
            raise ValueError(f"Requested RAM base 0x{req_ram:08X} is unsafe: {'; '.join(reasons_req)}")
        sel_ram = req_ram
    else:
        sel_ram = probe["ram_allocation"]["selected_ram_base"]

    ram_data_base = sel_ram + UPREV_HDR_SIZE

    # Pack matched tables cleanly (4-byte aligned, sharing identical payload entries when marked shared)
    page_buf = bytearray([0xFF] * max_page_bytes)
    cursor = 0
    twin_ram_map: Dict[int, int] = {}
    table_manifest: List[Dict[str, Any]] = []
    descs_for_sig: List[Tuple[int, int, int]] = []
    retarget_ops: List[Dict[str, Any]] = []

    for idx, entry in enumerate(matched):
        taddr = int(entry["target_addr"])
        tlen = int(entry["byte_length"])
        if entry.get("shared_with_prev") and idx > 0:
            prev = matched[idx - 1]
            p_addr = int(prev["target_addr"])
            p_len = int(prev["byte_length"])
            if p_len == tlen and target_rom[p_addr : p_addr + tlen] == target_rom[taddr : taddr + tlen]:
                ram_a = twin_ram_map[p_addr]
                twin_ram_map[taddr] = ram_a
                for site in entry["movl_sites"]:
                    retarget_ops.append(
                        {
                            "lit_ea": site["lit_ea"],
                            "insn_pc": site["insn_pc"],
                            "reg": site["reg"],
                            "orig_addr": taddr,
                            "ram_addr": ram_a,
                            "label": entry["label"],
                        }
                    )
                canon_off = next(
                    x["ram_offset_in_page"]
                    for x in reversed(table_manifest)
                    if not x["shared_slot"] and x["ram_addr"] == f"0x{ram_a:08X}"
                )
                table_manifest.append(
                    {
                        "label": entry["label"],
                        "orig_flash_addr": f"0x{taddr:05X}",
                        "ram_offset_in_page": canon_off,
                        "flash_copy_addr": table_manifest[-1]["flash_copy_addr"],
                        "ram_addr": f"0x{ram_a:08X}",
                        "byte_length": tlen,
                        "shared_slot": True,
                        "movl_site_count": len(entry["movl_sites"]),
                        "movl_sites_hex": [f"0x{s['lit_ea']:06X}" for s in entry["movl_sites"]],
                    }
                )
                continue

        cursor = (cursor + 3) & ~3
        if cursor + tlen > max_page_bytes:
            raise ValueError(
                f"Selected tables exceed free RAM window capacity ({cursor + tlen}B > {max_page_bytes}B at 0x{sel_ram:08X})"
            )
        page_buf[cursor : cursor + tlen] = target_rom[taddr : taddr + tlen]
        ram_a = ram_data_base + cursor
        twin_ram_map[taddr] = ram_a
        descs_for_sig.append((taddr, ram_a, tlen))
        for site in entry["movl_sites"]:
            retarget_ops.append(
                {
                    "lit_ea": site["lit_ea"],
                    "insn_pc": site["insn_pc"],
                    "reg": site["reg"],
                    "orig_addr": taddr,
                    "ram_addr": ram_a,
                    "label": entry["label"],
                }
            )
        table_manifest.append(
            {
                "label": entry["label"],
                "orig_flash_addr": f"0x{taddr:05X}",
                "ram_offset_in_page": cursor,
                "flash_copy_addr": None,
                "ram_addr": f"0x{ram_a:08X}",
                "byte_length": tlen,
                "shared_slot": False,
                "movl_site_count": len(entry["movl_sites"]),
                "movl_sites_hex": [f"0x{s['lit_ea']:06X}" for s in entry["movl_sites"]],
            }
        )
        cursor += tlen

    page_bytes = bytes(page_buf)  # always max_page_bytes bytes, padding 0xFF (slot default / base page)
    if not (1 <= int(map_page_count) <= UPREV_DEFAULT_MAP_PAGES):
        raise ValueError(f"map_page_count {map_page_count} outside 1..{UPREV_DEFAULT_MAP_PAGES}")
    map_page_count = int(map_page_count)
    variant_pages = _load_map_page_variants(map_page_variants, map_page_count, page_size=max_page_bytes)
    table_overrides = _load_map_table_overrides(map_table_overrides, map_page_count, table_manifest)
    map_pages: List[bytes] = []
    for i in range(1, map_page_count + 1):
        pbuf = bytearray(variant_pages[i]["data"] if i in variant_pages else page_bytes)
        for ov in table_overrides.get(i, []):
            off = int(ov["ram_offset_in_page"])
            ln = int(ov["byte_length"])
            pbuf[off : off + ln] = ov["data"]
        map_pages.append(bytes(pbuf))
    map_page_crcs: List[int] = [zlib.crc32(p) & 0xFFFFFFFF for p in map_pages]

    patch_base = int(probe["flash_tail"]["free_start"])
    if patch_base % 16 != 0:
        patch_base = (patch_base + 15) & ~15

    init_hook_info = probe["hooks"]["init_wrapper"]
    nrc_hook_info = probe["hooks"].get("kwp_nrc_sci1") or {}
    can_hook_info = probe["hooks"].get("can_sid_dispatch") or {}
    orig_can_tbl_bytes = None
    if want_can:
        sb = int(can_hook_info["struct_base"])
        orig_can_tbl_bytes = target_rom[sb : sb + 0x2CC]

    # First pass assemble to know exact length
    tmp_patch = build_relocated_live_sci_patch(
        patch_base=patch_base,
        page_addr=patch_base + 0x1000,
        page_size=max_page_bytes,
        ram_base=sel_ram,
        orig_init_addr=init_hook_info["orig_init_fn"],
        orig_nrc_addr=nrc_hook_info.get("orig_nrc_fn"),
        sci1_tx_addr=nrc_hook_info.get("sci1_tx_fn"),
        sid=sid,
        table_descriptors=descs_for_sig,
        transport=transport,
        can_sid=can_sid,
        can_hooks=can_hook_info if want_can else None,
        orig_can_table_bytes=orig_can_tbl_bytes,
        map_page_crcs=map_page_crcs,
        map_page_count=map_page_count,
    )
    page_addr = (patch_base + tmp_patch["total_bytes"] + 0x1F) & ~0x1F
    patch_info = build_relocated_live_sci_patch(
        patch_base=patch_base,
        page_addr=page_addr,
        page_size=max_page_bytes,
        ram_base=sel_ram,
        orig_init_addr=init_hook_info["orig_init_fn"],
        orig_nrc_addr=nrc_hook_info.get("orig_nrc_fn"),
        sci1_tx_addr=nrc_hook_info.get("sci1_tx_fn"),
        sid=sid,
        table_descriptors=descs_for_sig,
        transport=transport,
        can_sid=can_sid,
        can_hooks=can_hook_info if want_can else None,
        orig_can_table_bytes=orig_can_tbl_bytes,
        map_page_crcs=map_page_crcs,
        map_page_count=map_page_count,
    )
    assert patch_info["total_bytes"] == tmp_patch["total_bytes"]
    total_pages_bytes = sum(len(p) for p in map_pages)
    total_end = page_addr + total_pages_bytes
    footer_start = int(probe["flash_tail"]["free_end"])
    if total_end > footer_start:
        raise ValueError(f"Patch + map pages end 0x{total_end:06X} overruns footer 0x{footer_start:06X}")

    map_pages_manifest: List[Dict[str, Any]] = []
    for page_idx, (pg, crc) in enumerate(zip(map_pages, map_page_crcs), start=1):
        pg_addr = page_addr + (page_idx - 1) * max_page_bytes
        variant = variant_pages.get(page_idx)
        changed_tables: List[str] = []
        for tm in table_manifest:
            if tm.get("shared_slot"):
                continue
            off = int(tm["ram_offset_in_page"])
            ln = int(tm["byte_length"])
            if pg[off : off + ln] != page_bytes[off : off + ln]:
                changed_tables.append(tm["label"])
        if variant is None:
            source = "matched_target_tables"
        elif variant["source_path"] is not None:
            source = str(variant["source_path"])
        else:
            source = "inline_bytes"
        page_table_ovs = table_overrides.get(page_idx, [])
        table_ovs_manifest = [
            {
                "table": ov["label"],
                "selector": ov["selector"],
                "ram_offset_in_page_hex": f"0x{int(ov['ram_offset_in_page']):03X}",
                "byte_length": int(ov["byte_length"]),
                "source": str(ov["source_path"]) if ov["source_path"] is not None else "inline_bytes",
            }
            for ov in page_table_ovs
        ]
        map_pages_manifest.append(
            {
                "page_index": page_idx,
                "flash_addr_hex": f"0x{pg_addr:06X}",
                "flash_end_hex": f"0x{pg_addr + len(pg):06X}",
                "bytes": len(pg),
                "crc32_hex": f"0x{crc:08X}",
                "sha256": _sha256_hex(pg),
                "variant": variant is not None or bool(page_table_ovs),
                "raw_page_variant": variant is not None,
                "has_table_overrides": bool(page_table_ovs),
                "source": source,
                "table_overrides": table_ovs_manifest,
                "bytes_different_from_base_page": sum(1 for a, b in zip(pg, page_bytes) if a != b),
                "changed_tables": changed_tables,
                "identical_to_page1": pg == map_pages[0],
                "identical_to_base_page": pg == page_bytes,
            }
        )

    for tm in table_manifest:
        if tm["shared_slot"]:
            prev_tm = next(x for x in table_manifest if not x["shared_slot"] and x["ram_addr"] == tm["ram_addr"])
            tm["flash_copy_addr"] = prev_tm["flash_copy_addr"]
            tm["flash_copy_addrs_hex"] = prev_tm["flash_copy_addrs_hex"]
        else:
            tm["flash_copy_addr"] = f"0x{page_addr + tm['ram_offset_in_page']:06X}"
            tm["flash_copy_addrs_hex"] = [
                f"0x{page_addr + (i * max_page_bytes) + tm['ram_offset_in_page']:06X}"
                for i in range(len(map_pages))
            ]

    if any(b != 0xFF for b in target_rom[patch_base:total_end]):
        raise ValueError(f"Target tail 0x{patch_base:06X}..0x{total_end:06X} is not completely erased (0xFF)")

    ck_plan = verify_all_checksums(target_rom)
    out = bytearray(target_rom)
    out[patch_base : patch_base + len(patch_info["patch_bytes"])] = patch_info["patch_bytes"]
    for page_idx, pg in enumerate(map_pages):
        pg_addr = page_addr + page_idx * max_page_bytes
        out[pg_addr : pg_addr + len(pg)] = pg

    # Hook OEM init wrapper literal
    init_slot_ea = int(init_hook_info["init_slot_ea"])
    struct.pack_into(">I", out, init_slot_ea, patch_info["init_hook_addr"])

    hooks_patched: Dict[str, Any] = {
        "init_slot_ea_hex": f"0x{init_slot_ea:06X}",
        "orig_init_fn_hex": init_hook_info["orig_init_fn_hex"],
        "new_init_fn_hex": f"0x{patch_info['init_hook_addr']:06X}",
    }

    if want_sci1:
        nrc_slot_ea = int(nrc_hook_info["nrc_slot_ea"])
        struct.pack_into(">I", out, nrc_slot_ea, patch_info["nrc_hook_addr"])
        hooks_patched.update(
            {
                "nrc_slot_ea_hex": f"0x{nrc_slot_ea:06X}",
                "orig_nrc_fn_hex": nrc_hook_info["orig_nrc_fn_hex"],
                "new_nrc_fn_hex": f"0x{patch_info['nrc_hook_addr']:06X}",
                "sci1_tx_fn_hex": nrc_hook_info["sci1_tx_fn_hex"],
            }
        )

    if want_can:
        reloc = patch_info["can_table_reloc"]
        assert reloc is not None
        psites = can_hook_info["pool_sites"]
        sb_orig = int(can_hook_info["struct_base"])
        replacements = [
            (psites["struct_base"], sb_orig, reloc["struct_base"]),
            (psites["struct_plus8"], sb_orig + 8, reloc["struct_plus8"]),
            (psites["struct_plus12"], sb_orig + 12, reloc["struct_plus12"]),
            (psites["lut0"], int(can_hook_info["lut0_addr"]), reloc["lut0"]),
            (psites["lut1"], int(can_hook_info["lut1_addr"]), reloc["lut1"]),
        ]
        can_sites_patched: List[str] = []
        for site_list, exp_old, new_val in replacements:
            for ea in site_list:
                cur = struct.unpack_from(">I", out, ea)[0]
                if cur != exp_old:
                    raise ValueError(f"CAN pool mismatch at 0x{ea:06X}: expected 0x{exp_old:06X}, found 0x{cur:08X}")
                struct.pack_into(">I", out, ea, new_val)
                can_sites_patched.append(f"0x{ea:06X}")
        hooks_patched["can_sid_dispatch"] = {
            "can_sid_hex": f"0x{can_sid:02X}",
            "resp_sid_hex": f"0x{reloc['resp_sid']:02X}",
            "descriptor_index": reloc["new_descriptor_index"],
            "can_handler_hex": f"0x{patch_info['can_handler_addr']:06X}",
            "orig_struct_base_hex": f"0x{sb_orig:06X}",
            "reloc_struct_base_hex": f"0x{reloc['struct_base']:06X}",
            "reloc_lut0_hex": f"0x{reloc['lut0']:06X}",
            "reloc_lut1_hex": f"0x{reloc['lut1']:06X}",
            "patched_pool_sites": sorted(can_sites_patched),
        }

    # Retarget unique verified mov.l literal pool entries (dedup by lit_ea)
    seen_lit_eas: set[int] = set()
    patched_lit_count = 0
    for op in retarget_ops:
        ea = int(op["lit_ea"])
        ram_a = int(op["ram_addr"])
        if ea in seen_lit_eas:
            continue
        seen_lit_eas.add(ea)
        cur = struct.unpack_from(">I", out, ea)[0]
        if cur != op["orig_addr"]:
            raise ValueError(
                f"Literal pool mismatch at 0x{ea:06X}: expected 0x{op['orig_addr']:06X}, found 0x{cur:08X}"
            )
        struct.pack_into(">I", out, ea, ram_a)
        patched_lit_count += 1

    # Recompute and verify all active Nissan checksums
    ck_res = update_nissan_checksums(out, ck_plan)
    verified = ck_res["verified"]
    for key in ("ck_std", "ck_style1", "ck_alt2", "cal16", "main16"):
        if verified.get(key) is not None and verified[key]["status"] != "OK":
            raise RuntimeError(f"Post-patch checksum verification failed for {key}: {verified[key]}")

    patched_bytes = bytes(out)
    if out_rom_path is not None:
        out_rom_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_out = out_rom_path.with_name(f"{out_rom_path.name}.tmp-{os.getpid()}")
        try:
            with open(tmp_out, "wb") as fh:
                fh.write(patched_bytes)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp_out, out_rom_path)
        except Exception:
            try:
                tmp_out.unlink()
            except OSError:
                pass
            raise

    first_tbl = table_manifest[0]
    first_ram = int(first_tbl["ram_addr"], 16)
    first_ram_be = struct.pack(">I", first_ram).hex().upper()
    port_manifest: Dict[str, Any] = {
        "schema": "uprev-live-sci-port-manifest-v1",
        "transport": transport,
        "profile": profile,
        "source_rom_sha256": probe["target"]["sha256"],
        "patched_rom_sha256": _sha256_hex(patched_bytes),
        "target_meta": probe["target"],
        "out_rom_path": str(out_rom_path) if out_rom_path is not None else None,
        "patch_layout": {
            "patch_base_hex": f"0x{patch_base:06X}",
            "patch_bytes": patch_info["total_bytes"],
            "init_hook_hex": f"0x{patch_info['init_hook_addr']:06X}",
            "nrc_hook_hex": f"0x{patch_info['nrc_hook_addr']:06X}" if patch_info["nrc_hook_addr"] else None,
            "can_handler_hex": f"0x{patch_info['can_handler_addr']:06X}" if patch_info["can_handler_addr"] else None,
            "sig_block_hex": f"0x{patch_info['sig_block_addr']:06X}",
            "cal_page_flash_hex": f"0x{page_addr:06X}",
            "cal_page_bytes": len(page_bytes),
            "cal_pages_total_bytes": total_pages_bytes,
            "crc32_table_hex": f"0x{int(patch_info.get('crc_table_addr', 0)):06X}",
            "map_page_crcs_table_hex": f"0x{int(patch_info.get('map_page_crcs_addr', 0)):06X}",
            "crc_helper_hex": f"0x{int(patch_info.get('crc_helper_addr', 0)):06X}",
            "copy_helper_hex": f"0x{int(patch_info.get('copy_helper_addr', 0)):06X}",
        },
        "hooks_patched": hooks_patched,
        "ram_layout": {
            "ram_base_hex": f"0x{sel_ram:08X}",
            "guard_magic_addr_hex": f"0x{sel_ram + 4:08X}",
            "guard_magic_hex": f"0x{UPREV_RAM_GUARD_MAGIC:08X}",
            "active_map_addr_hex": f"0x{sel_ram:08X}",
            "crc32_addr_hex": f"0x{sel_ram + 8:08X}",
            "state_addr_hex": f"0x{sel_ram + 12:08X}",
            "table_data_base_hex": f"0x{ram_data_base:08X}",
            "ram_end_exclusive_hex": f"0x{ram_data_base + max_page_bytes:08X}",
            "table_count": len(table_manifest),
            "table_descriptor_count": len(descs_for_sig),
            "mirror_payload_bytes_used": cursor,
            "mirror_payload_bytes_free": max_page_bytes - cursor,
            "patched_movl_literals": patched_lit_count,
        },
        "map_switcher": {
            "page_count": int(map_page_count),
            "page_size_bytes": max_page_bytes,
            "base_page_crc32_hex": f"0x{zlib.crc32(page_bytes) & 0xFFFFFFFF:08X}",
            "variant_pages": sorted(variant_pages),
            "table_override_pages": sorted(table_overrides),
            "all_pages_identical": len(set(map_pages)) == 1,
            "flash_page_rule": f"page_addr + (map_index - 1) * 0x{max_page_bytes:X}",
            "crc_algorithm": "CRC-32/ISO-HDLC (zlib.crc32, poly 0xEDB88320 reflected, init/final xor 0xFFFFFFFF)",
            "pages": map_pages_manifest,
            "ram_mirror": {
                "ram_base_hex": f"0x{sel_ram:08X}",
                "data_base_hex": f"0x{ram_data_base:08X}",
                "data_end_exclusive_hex": f"0x{ram_data_base + max_page_bytes:08X}",
                "header_layout": {
                    "+0x00": f"u32 active_map (0=boot/fault, 1..{int(map_page_count)}=active)",
                    "+0x04": "u32 guard magic 0xAA5555AA (written last after CRC verify)",
                    "+0x08": "u32 active page CRC-32",
                    "+0x0C": "u32 state (1=CRC-verified/ready)",
                },
            },
            "init_policy": "cold boot copies page 1, verifies CRC-32, then publishes active_map=1/state=1/guard; warm restart with guard set preserves live RAM edits",
            "switch_policy": "CAN map toggle/select requires guard, verifies target page CRC-32 before touching RAM, copies with SR IMASK=0xF, updates header; wrong CRC returns NRC 0x22 leaving mirror unchanged; live edits are volatile and replaced by selected flash page",
        },
        "live_tables": table_manifest,
        "checksums_updated": ck_res["updated"],
        "checksums_verified": {
            k: v for k, v in verified.items() if v is not None
        },
    }
    if want_sci1:
        port_manifest["kwp_sci1_protocol"] = {
            "sid_hex": f"0x{sid:02X}",
            "rx_buffer_layout": {
                "0xFFFF8000": "kwp_fmt_len (low 6 bits = total payload len)",
                "0xFFFF8003": f"SID (0x{sid:02X})",
                "0xFFFF8005": "subcmd (0x01=read32, 0x02=writeN, 0x03=sig32)",
                "0xFFFF8006..0xFFFF8009": "big-endian 32-bit target address (or sig idx 0..3 for subcmd 0x03)",
                "0xFFFF800A+": "write payload bytes for subcmd 0x02 (count = (byte[0xFFFF8000] & 0x3F) - 6)",
            },
            "example_frames_for_first_table": {
                "target": f"{first_tbl['label']} @ {first_tbl['ram_addr']}",
                "sig_query_sub03_idx0_hex": f"{sid:02X} 00 03 00 00 00 00",
                "layout_query_sub03_idx1_hex": f"{sid:02X} 00 03 00 00 00 01",
                "live_read_32b_sub01_hex": f"{sid:02X} 00 01 {first_ram_be}",
                "live_write_4b_sub02_hex": f"{sid:02X} 00 02 {first_ram_be} <4 payload bytes (fmt|10)>",
                "expected_positive_response_byte": "0xE1",
            },
        }
    if want_can:
        resp_hex = f"{(can_sid + 0x40) & 0xFF:02X}"
        port_manifest["can_obd2_protocol"] = {
            "framing": "ISO 15765-4 CAN 11-bit 500kbps (ATSP6, ATSH7E0, ATCRA7E8, ATCAF1)",
            "tx_can_id": "0x7E0",
            "rx_can_id": "0x7E8",
            "sid_hex": f"0x{can_sid:02X}",
            "positive_response_sid_hex": f"0x{resp_hex}",
            "sub_width_byte_b1": "(width<<4)|subcmd where width: 0=1B, 1=2B, 2=4B; subcmd: 1=read, 2=write, 3=status/layout, 4=map toggle/select, 5=extended status, 6=page CRC query, 7=table descriptor query",
            "addressing": f"24-bit unsigned offset relative to ram_data_base (0x{ram_data_base:08X}); bounds 0..0x{max_page_bytes - 1:X}",
            "map_control": {
                "request_toggle": f"{can_sid:02X} 04 00",
                "request_select": f"{can_sid:02X} 04 <01..{int(map_page_count):02X}>",
                "response": f"{resp_hex} 04 00 <active_map> <prev_map> <page_count> 01",
                "invalid_index_nrc": "0x31",
                "crc_or_guard_failure_nrc": "0x22",
            },
            "extended_status": {
                "request": f"{can_sid:02X} 05",
                "response": f"{resp_hex} 05 <guard_ok> <active_map> <page_count> <crc_state> 01",
            },
            "page_crc_query": {
                "request": f"{can_sid:02X} 06 <01..{int(map_page_count):02X}>",
                "response": f"{resp_hex} 06 <idx> <crc32_4B_BE>",
            },
            "table_descriptor_query": {
                "request": f"{can_sid:02X} 07 <table_idx_0_based>",
                "response": f"{resp_hex} 07 <idx> <offset_hi> <offset_lo> <len_hi> <len_lo>",
                "offset_base": "ram_data_base (same offset space as read/write ops)",
            },
            "example_atcaf1_commands": {
                "status_guard_and_base": f"{can_sid:02X}03 -> {resp_hex}0301{ram_data_base:08X}",
                "status_layout": f"{can_sid:02X}0301 -> {resp_hex}03{len(descs_for_sig):02X}{max_page_bytes:04X}0103",
                "read_2b_offset_0": f"{can_sid:02X}11000000 -> {resp_hex}1100<2B_BE>0000",
                "read_4b_offset_0": f"{can_sid:02X}21000000 -> {resp_hex}2100<4B_BE>",
                "write_1b_offset_0": f"{can_sid:02X}02000000<1B> -> {resp_hex}0200<1B>000000",
                "write_2b_offset_0": f"{can_sid:02X}12000000<2B_BE> -> {resp_hex}1200<2B_BE>0000",
                "map_toggle": f"{can_sid:02X}0400 -> {resp_hex}0400<active_map><prev_map>{int(map_page_count):02X}01",
                "map_select_3": f"{can_sid:02X}0403 -> {resp_hex}040003<prev_map>{int(map_page_count):02X}01",
                "extended_status": f"{can_sid:02X}05 -> {resp_hex}0501<active_map>{int(map_page_count):02X}0101",
                "page_crc_3": f"{can_sid:02X}0603 -> {resp_hex}0603<crc32_4B_BE>",
                "table_desc_0": f"{can_sid:02X}0700 -> {resp_hex}0700<off_hi><off_lo><len_hi><len_lo>",
            },
            "nrc_codes": {
                "0x12": "Unsupported subcmd or width > 2",
                "0x13": "Invalid payload length or unaligned 16/32-bit offset",
                "0x22": "Guard magic mismatch at ram_base+4, or map switch CRC-32/guard precondition failure",
                "0x31": "Offset + access_width exceeds live page size, map index/page index/table index out of range",
            },
        }
    return patched_bytes, port_manifest


# ---------------------------------------------------------------------------
# Standalone CLI
# ---------------------------------------------------------------------------


def _main() -> None:
    import argparse

    ap = argparse.ArgumentParser(description="Extract UpRev patch & port real-time SCI1/CAN live tuning onto MR18 ROMs")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_ex = sub.add_parser("extract", help="Extract MK-Ultra / UpRev patch and table map from tuned ROM")
    p_ex.add_argument("tuned_rom", help="Tuned .OsirisROM / .zip!member / .bin")
    p_ex.add_argument("--stock", help="Optional stock donor ROM for diffing hook & RAM relocations")
    p_ex.add_argument("--out-dir", help="Optional output directory for extracted patch binaries + JSON manifest")
    p_ex.add_argument("--json", action="store_true")
    p_ex.add_argument("--json-out")

    p_pt = sub.add_parser("port", help="Probe or port UpRev live SCI1/CAN read/write + 5-page map switcher onto a target MR18 ROM")
    p_pt.add_argument("target_rom", help="Target .bin/.zip/.dat/.s19/.hex MR18 ROM")
    p_pt.add_argument("--out-rom", help="Output path for patched SH7058 ROM .bin")
    p_pt.add_argument(
        "--ram-base",
        help="Override free RAM buffer base hex (e.g. 0xFFFF6800 synthetic default, 0xFFFF4100 for EL19A)",
    )
    p_pt.add_argument("--transport", choices=list(UPREV_VALID_TRANSPORTS), default="sci1",
                      help="Live tuning I/O transport: sci1 (KWP 0xA1), can (OBD2 ISO-TP 0xA2), or both")
    p_pt.add_argument("--profile", choices=list(UPREV_VALID_PROFILES), default="em43a",
                      help="Calibration slot profile: em43a (default 0x800) or el19a-stage2 (19-slot / 0x8C0)")
    p_pt.add_argument("--page-size", help="Override mirror flash page size in bytes/hex (e.g. 0x800 or 0x8C0)")
    p_pt.add_argument("--map-count", type=int, default=UPREV_DEFAULT_MAP_PAGES,
                      help=f"Number of flash map pages (1..{UPREV_DEFAULT_MAP_PAGES}, default {UPREV_DEFAULT_MAP_PAGES})")
    p_pt.add_argument("--sid", default="0xA1", help="KWP2000 SCI1 SID byte (default 0xA1)")
    p_pt.add_argument("--can-sid", default="0xA2", help="OBD2 CAN ISO-TP SID byte (default 0xA2)")
    p_pt.add_argument("--table", action="append", default=[], help="Explicit 0xADDR[+0xALIAS...][:LEN] table(s) to shadow in RAM")
    p_pt.add_argument(
        "--map-page",
        action="append",
        default=[],
        metavar="IDX=PATH",
        help="Raw page_size-byte flash page image for map slot IDX (1..N); repeatable (e.g. --map-page 2=map2.bin)",
    )
    p_pt.add_argument(
        "--map-table",
        action="append",
        default=[],
        metavar="IDX=SELECTOR=PATH",
        help=(
            "Table-sized raw payload override for map slot IDX; SELECTOR is a live table label, "
            "0x flash address, or @0x page offset; repeatable (e.g. --map-table 2=@0x1E0=throttle.bin)"
        ),
    )
    p_pt.add_argument("--donor-tuned", help="Optional tuned UpRev donor ROM for slot extraction")
    p_pt.add_argument("--donor-stock", help="Optional stock donor ROM paired with --donor-tuned")
    p_pt.add_argument("--probe-only", action="store_true", help="Only run compatibility & mapping probe")
    p_pt.add_argument("--json", action="store_true")
    p_pt.add_argument("--json-out")

    args = ap.parse_args()
    if args.cmd == "extract":
        tuned = load_any_rom(Path(args.tuned_rom))
        stock = load_any_rom(Path(args.stock)) if args.stock else None
        out_dir = Path(args.out_dir) if args.out_dir else None
        res = extract_uprev_patch_bundle(tuned, stock, out_dir=out_dir)
        if args.json_out:
            Path(args.json_out).write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
        if args.json:
            print(json.dumps(res, indent=2))
            return
        print(
            f"UpRev Patch: '{res['banner_text']}' @ {res['banner_addr_hex']}..{res['patch_end_hex']} "
            f"({res['patch_total_bytes']} B) | init={res['components']['init_ram_loader_hex']} | "
            f"sci1_rw={res['components']['sci1_live_rw_handler_hex']} | banks={len(res['calibration_banks'])}"
        )
        if res["ram_retargets"]:
            print(f"RAM-retargeted items: {len(res['ram_retargets'])}")
        return

    target = load_any_rom(Path(args.target_rom))
    d_tuned = load_any_rom(Path(args.donor_tuned)) if args.donor_tuned else None
    d_stock = load_any_rom(Path(args.donor_stock)) if args.donor_stock else None
    ram_b = int(args.ram_base, 16) if args.ram_base else None
    page_sz = int(args.page_size, 0) if args.page_size else None
    sid_v = int(args.sid, 0)
    can_sid_v = int(args.can_sid, 0)
    map_page_variants = parse_map_page_specs(args.map_page) if args.map_page else None
    map_table_overrides = parse_map_table_specs(args.map_table) if args.map_table else None

    if args.probe_only:
        def_ram = 0xFFFF4100 if args.profile == "el19a-stage2" else 0xFFFF6800
        res = probe_mr18_port_target(
            target,
            preferred_ram_base=def_ram if ram_b is None else ram_b,
            donor_stock=d_stock,
            donor_tuned=d_tuned,
            table_specs=args.table or None,
            transport=args.transport,
            can_sid=can_sid_v,
            page_size=page_sz,
            profile=args.profile,
        )
        if args.json_out:
            Path(args.json_out).write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
        if args.json:
            print(json.dumps(res, indent=2))
            return
        print(
            f"Target: FID={res['target']['fid']} ({res['target']['cpu']}, {res['target']['loader']}) | "
            f"transport={res['transport']} | compatible={res['compatible']}"
        )
        if res["blockers"]:
            print("Blockers:", "; ".join(res["blockers"]))
        else:
            print(
                f"Tail={res['flash_tail']['free_start_hex']} ({res['flash_tail']['free_bytes']} B free) | "
                f"RAM={res['ram_allocation']['selected_ram_base_hex']} | "
                f"Matched tables={len(res['matched_tables'])}"
            )
        return

    _, manifest = port_live_sci_to_rom(
        target,
        ram_base=ram_b,
        sid=sid_v,
        donor_stock=d_stock,
        donor_tuned=d_tuned,
        table_specs=args.table or None,
        out_rom_path=Path(args.out_rom) if args.out_rom else None,
        source_rom_path=Path(args.target_rom),
        transport=args.transport,
        can_sid=can_sid_v,
        map_page_count=args.map_count,
        map_page_variants=map_page_variants,
        map_table_overrides=map_table_overrides,
        page_size=page_sz,
        profile=args.profile,
    )
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    if args.json:
        print(json.dumps(manifest, indent=2))
        return
    pl = manifest["patch_layout"]
    rl = manifest["ram_layout"]
    sids = []
    if "kwp_sci1_protocol" in manifest:
        sids.append(f"SCI1={manifest['kwp_sci1_protocol']['sid_hex']}")
    if "can_obd2_protocol" in manifest:
        sids.append(f"CAN={manifest['can_obd2_protocol']['sid_hex']}")
    print(
        f"Ported UpRev Live RW ({', '.join(sids)}) to "
        f"{manifest['target_meta']['fid']} ({manifest['target_meta']['cpu']}):"
    )
    ms = manifest.get("map_switcher", {})
    print(
        f"  Patch={pl['patch_base_hex']} ({pl['patch_bytes']} B) | "
        f"Maps={pl['cal_page_flash_hex']} ({ms.get('page_count', 0)} x {pl['cal_page_bytes']} B)"
    )
    if ms.get("variant_pages"):
        print(f"  Page variants: {', '.join(str(i) for i in ms['variant_pages'])}")
    if ms.get("table_override_pages"):
        print(f"  Table override pages: {', '.join(str(i) for i in ms['table_override_pages'])}")
    print(
        f"  RAM={rl['ram_base_hex']}..{rl['ram_end_exclusive_hex']} | "
        f"Tables={rl['table_count']} ({rl['patched_movl_literals']} mov.l sites) | "
        f"Checksums={manifest['checksums_updated']}"
    )
    if manifest["out_rom_path"]:
        print(f"  Wrote: {manifest['out_rom_path']}")


if __name__ == "__main__":
    _main()
