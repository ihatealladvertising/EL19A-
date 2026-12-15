"""Nissan SH705x profile data and Nissan-specific helper recognition.

Processor semantics live in :mod:`lib.romtool.processors.sh705x`; this module
holds the ECU-side bands, layout heuristics, caller-boundary heuristic and
EL19A identity/checksum data. No processor module imports this file.
"""

from __future__ import annotations

from typing import Dict, Mapping, Optional, Tuple

from ..processors.sh705x import (
    HelperCallPolicy,
    HelperSpec,
    resolve_pc_relative_pool,
    u16,
    u32,
)

__all__ = [
    "CALL_SITE_BAND_MARGIN",
    "CAL_WINDOW_EXCLUSION_MARGIN",
    "EARLY_CAL_HI",
    "EARLY_CODE_OFFSET",
    "EL19A_CHECKSUM_OFFSETS",
    "EL19A_IDENTITY",
    "FALLBACK_CAL_HI",
    "FALLBACK_CAL_LO",
    "FALLBACK_CODE_START",
    "HELPER_SEARCH_HI",
    "HELPER_SEARCH_LO",
    "MID_CAL_THRESHOLD",
    "NISSAN_HELPER_BANDS",
    "PRE_CAL_THRESHOLD",
    "REGISTER_WINDOW_BYTES",
    "SUB_HELPER_FLOOR",
    "TARGET_FOLLOW_LIMIT",
    "build_call_context",
    "classify_search_sub",
    "discover_helpers",
    "infer_layout",
    "make_helper_call_policy",
    "profile_summary",
]

# Nissan helper discovery bands and layout eras.
HELPER_SEARCH_LO = 0x04000
HELPER_SEARCH_HI = 0x80000
SUB_HELPER_FLOOR = 0x02000
PRE_CAL_THRESHOLD = 0x10000
MID_CAL_THRESHOLD = 0x20000
FALLBACK_CODE_START = 0x20000
FALLBACK_CAL_LO = 0x04000
FALLBACK_CAL_HI = 0x20000
EARLY_CODE_OFFSET = 0x200
EARLY_CAL_HI = 0x14000

NISSAN_HELPER_BANDS = {
    "pre_cal": {"start": 0x05000, "end_exclusive": 0x08000},
    "post_cal": {"start": 0x15000, "end_exclusive": 0x28000},
}

# Generic-call interpretation parameters supplied by this profile.
CALL_SITE_BAND_MARGIN = 0x100
CAL_WINDOW_EXCLUSION_MARGIN = 0x200
REGISTER_WINDOW_BYTES = 56
TARGET_FOLLOW_LIMIT = 20
CALLER_PROLOGUE_WORD = 0x4F22
CALLER_SEARCH_LIMIT_BYTES = 0x800

# EL19A identity data mirrored from named tools/dossier sources. It is profile
# data only; no processor or generic scanner code consumes it as a condition.
EL19A_IDENTITY = {
    "profile_id": "el19a",
    "artifact_id": "VERSA f501.bin",
    "decoded_sha256": "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a",
    "fid": "8CMCKRN5",
    "processor_profile": "SH7058",
    "availability": "UNAVAILABLE",
    "reason": "raw target ROM is not fetchable from remote main at build",
    "inherited_from": [
        "EL19A_CALIBRATION_ADDRESS_REGISTER_v1.json",
        "CONTROL/WO70031.md",
        "FINDINGS/records/FND-000028.md",
    ],
}

EL19A_CHECKSUM_OFFSETS = {
    "ck_std_search_window_bytes": 0x40000,
    "ck_std_search_word_cap": 0x10000,
    "ck_alt2_sumt_delta": -8,
    "ck_alt2_xort_delta": -4,
    "ck_alt2_start_delta": 0x94,
    "ck_alt2_end_delta": 0x98,
    "ck_alt2_fid_min": 0x8000,
    "cal16_address": 0x8200,
    "main16_split_512k": 0x10000,
    "main16_split_1m": 0x20000,
    "main16_min_rom_bytes": 0x80000,
}


def _address_hex(value: Optional[int]) -> Optional[str]:
    return None if value is None else f"0x{value:05X}"


def classify_search_sub(rom: bytes, sub_addr: int) -> Tuple[str, str]:
    """Classify a Nissan axis-search or interpolation sub-helper."""
    if not (SUB_HELPER_FLOOR <= sub_addr < len(rom) - 32):
        return ("unknown", "unknown")
    insns = [u16(rom, sub_addr + 2 * i) for i in range(28)]
    has_mov_b_idx = any((w & 0xF00F) == 0x000C or (w & 0xFF00) == 0x8400 for w in insns)
    has_mov_w_idx = any((w & 0xF00F) == 0x000D or (w & 0xFF00) == 0x8500 for w in insns)
    has_exts = any((w & 0xF00E) == 0x600E for w in insns)
    if any((w & 0xF0FF) == 0x4000 for w in insns[:8]):
        return ("uint16", "signed" if has_exts else "unsigned")
    if has_mov_b_idx and not has_mov_w_idx:
        return ("uint8", "signed" if has_exts else "unsigned")
    if has_mov_w_idx:
        return ("uint16", "signed" if has_exts else "unsigned")
    return ("unknown", "signed" if has_exts else "unsigned")


def discover_helpers(
    rom: bytes,
    search_lo: Optional[int] = None,
    search_hi: Optional[int] = None,
) -> Dict[int, HelperSpec]:
    """Discover the four supported Nissan/Hitachi lookup-helper stub idioms."""
    if search_lo is None:
        search_lo = HELPER_SEARCH_LO
    if search_hi is None:
        search_hi = HELPER_SEARCH_HI
    helpers: Dict[int, HelperSpec] = {}
    n = min(search_hi, len(rom) - 64)

    for pc in range(search_lo, n, 2):
        w0 = u16(rom, pc)
        w1 = u16(rom, pc + 2)
        w2 = u16(rom, pc + 4)
        w3 = u16(rom, pc + 6)
        w4 = u16(rom, pc + 8)
        w5 = u16(rom, pc + 10)

        # Pattern A: 2D implicit fixed-grid stub.
        if (w0 & 0xFF00) in (0x9000, 0xD000) and w1 in (0x655C, 0x655D) and w2 == 0x3502 and w3 == 0x8902 and (w4 & 0xFF00) in (0xD600, 0x9600) and w5 == 0x462B:
            max_val = u16(rom, pc + 4 + (w0 & 0xFF) * 2) if (w0 & 0xFF00) == 0x9000 else u32(rom, (pc & ~3) + 4 + (w0 & 0xFF) * 4)
            tail = resolve_pc_relative_pool(rom, pc + 8, w4) or 0
            w7 = u16(rom, pc + 14)
            w8 = u16(rom, pc + 16)
            w9 = u16(rom, pc + 18)
            is_u8_query = (w1 == 0x655C)
            ax_t = "implicit_u8" if is_u8_query else "implicit_u16"

            is_word_elem = False
            elem_t = "unknown"
            if (w8 & 0xFF00) == 0x8400:
                is_word_elem = False
                elem_t = "int8" if (SUB_HELPER_FLOOR <= tail < len(rom) - 36 and any((u16(rom, tail + 2 * i) & 0xF00F) == 0x600E for i in range(18))) else "uint8"
            elif (w8 & 0xFF00) == 0x8500:
                is_word_elem = True
                elem_t = "int16" if (SUB_HELPER_FLOOR <= tail < len(rom) - 36 and any((u16(rom, tail + 2 * i) & 0xF00F) == 0x600F for i in range(18))) else "uint16"
            elif (w7 & 0xFF00) == 0x7400 and w8 == 0x000B and w9 in (0x6040, 0x6041):
                is_word_elem = (w9 == 0x6041)
                if is_word_elem:
                    elem_t = "int16" if (SUB_HELPER_FLOOR <= tail < len(rom) - 36 and any((u16(rom, tail + 2 * i) & 0xF00F) == 0x600F for i in range(18))) else "uint16"
                else:
                    elem_t = "int8" if (SUB_HELPER_FLOOR <= tail < len(rom) - 36 and any((u16(rom, tail + 2 * i) & 0xF00F) == 0x600E for i in range(18))) else "uint8"

            pts = 0
            if (w7 & 0xFF00) == 0x7400 and w8 == 0x000B and w9 in (0x6040, 0x6041):
                clamp_bytes = w7 & 0xFF
                pts = (clamp_bytes // 2 + 1) if is_word_elem else (clamp_bytes + 1)
            if pts == 0:
                if is_u8_query:
                    step = 256 - max_val if 0 < max_val < 256 else 0
                    pts = (max_val // step + 1) if step and max_val % step == 0 else 0
                else:
                    step = 65536 - max_val if 0 < max_val < 65536 else 0
                    pts = (max_val // step + 1) if step and max_val % step == 0 else 0
            if pts == 0 and (w8 & 0xFF00) in (0x8400, 0x8500):
                pts = (w8 & 0xF) + 1

            helpers[pc] = HelperSpec(pc, "2D_IMPL", elem_t, pts, 1, ax_t, "", tail, 0)
            continue

        # Pattern B: 2D ROM-axis stub.
        if w0 == 0x4F22 and w1 == 0x2F46 and w2 == 0x6053 and w3 in (0x656C, 0x656D) and (w4 & 0xFF00) in (0xD700, 0x9700) and w5 == 0x470B:
            w6 = u16(rom, pc + 12)
            if (w6 & 0xFF00) == 0xE400:
                n_imm = w6 & 0xFF
                sub_s = resolve_pc_relative_pool(rom, pc + 8, w4) or 0
                body = [u16(rom, pc + 14 + 2 * i) for i in range(16)]
                has_mov_b_r6 = any((w & 0xFF00) == 0x8400 and (w & 0x00F0) == 0x0060 for w in body) or any((w & 0xF00F) == 0x600C for w in body)
                has_mov_w_r6 = any((w & 0xFF00) == 0x8500 and (w & 0x00F0) == 0x0060 for w in body)
                has_exts_b = any((w & 0xF00F) == 0x600E for w in body)
                has_exts_w = any((w & 0xF00F) == 0x600F for w in body)
                signed_hint = has_exts_b or has_exts_w
                for i, bw in enumerate(body):
                    if (bw & 0xFF00) in (0xD600, 0x9600):
                        interp_fn = resolve_pc_relative_pool(rom, pc + 14 + 2 * i, bw) or 0
                        if SUB_HELPER_FLOOR <= interp_fn < len(rom) - 36:
                            if any((u16(rom, interp_fn + 2 * k) & 0xF00E) == 0x600E for k in range(16)):
                                signed_hint = True
                ax_t = "uint8" if w3 == 0x656C else "uint16"
                pts = (n_imm // 2 + 1) if ax_t == "uint16" else (n_imm + 1)
                if has_mov_b_r6 and not has_mov_w_r6:
                    elem_t = "int8" if signed_hint else "uint8"
                else:
                    elem_t = "int16" if signed_hint else "uint16"
                helpers[pc] = HelperSpec(pc, "2D_AXIS", elem_t, pts, 1, ax_t, "", sub_s, 0)
                continue

        # Pattern C: 3D ROM-axis stub.
        if w0 == 0x4F22 and w1 == 0x2F46 and w2 in (0x677C, 0x677D) and w3 == 0x6053 and w4 == 0x6573 and (w5 & 0xFF00) in (0xD700, 0x9700):
            w6 = u16(rom, pc + 12)
            w7 = u16(rom, pc + 14)
            if w6 == 0x470B and (w7 & 0xFF00) == 0xE400:
                n1 = w7 & 0xFF
                sub1 = resolve_pc_relative_pool(rom, pc + 10, w5) or 0
                ax1_word_tbl = any((u16(rom, sub1 + 2 * k) & 0xF00F) == 0x000D for k in range(18) if SUB_HELPER_FLOOR <= sub1 < len(rom) - 36)
                ax1_t = "uint16" if ax1_word_tbl else "uint8"
                dim1 = (n1 // 2 + 1) if ax1_word_tbl else (n1 + 1)

                body = [u16(rom, pc + 16 + 2 * i) for i in range(28)]
                dim2, ax2_t, sub2 = dim1, ax1_t, sub1
                interp_tail = 0
                for i, bw in enumerate(body):
                    bpc = pc + 16 + 2 * i
                    if (bw & 0xFF00) in (0xD700, 0x9700):
                        cand = resolve_pc_relative_pool(rom, bpc, bw) or 0
                        if i + 1 < len(body) and body[i + 1] == 0x470B:
                            sub2 = cand
                        elif i + 1 < len(body) and body[i + 1] == 0x472B:
                            interp_tail = cand
                    if (bw & 0xFF00) == 0xE400 and i > 0 and body[i - 1] == 0x470B:
                        n2 = bw & 0xFF
                        ax2_word_tbl = any((u16(rom, sub2 + 2 * k) & 0xF00F) == 0x000D for k in range(18) if SUB_HELPER_FLOOR <= sub2 < len(rom) - 36)
                        ax2_t = "uint16" if ax2_word_tbl else "uint8"
                        dim2 = (n2 // 2 + 1) if ax2_word_tbl else (n2 + 1)
                    if bw == 0x472B and i + 1 < len(body) and (body[i + 1] & 0xFF00) == 0xE500:
                        dim2 = body[i + 1] & 0xFF
                        break

                elem_t = "uint8"
                if SUB_HELPER_FLOOR <= interp_tail < len(rom) - 64:
                    t_insns = [u16(rom, interp_tail + 2 * k) for k in range(24)]
                    if any((tw & 0xFF00) == 0x8500 for tw in t_insns):
                        elem_t = "int16" if any((tw & 0xF00F) == 0x600F for tw in t_insns) else "uint16"
                    else:
                        elem_t = "int8" if any((tw & 0xF00F) == 0x600E for tw in t_insns) else "uint8"
                helpers[pc] = HelperSpec(pc, "3D_AXIS", elem_t, dim1, dim2, ax1_t, ax2_t, sub1, sub2)
                continue

        # Pattern D: 3D implicit fixed-grid stub.
        if w0 == 0x4F22 and w1 == 0x2F86 and w2 == 0x2F46 and w3 in (0x636C, 0x636D) and (w4 & 0xFF00) in (0xD700, 0x9700) and w5 in (0x645C, 0x645D):
            w6 = u16(rom, pc + 12)
            w7 = u16(rom, pc + 14)
            if w6 == 0x470B and w7 == 0xE500:
                is_u8 = (w3 == 0x636C)
                elem_t = "uint8" if is_u8 else "uint16"
                ax_t = "implicit_u8" if is_u8 else "implicit_u16"
                dim = 16
                for k in range(8, 28):
                    bw = u16(rom, pc + 2 * k)
                    if bw == 0x472B and (u16(rom, pc + 2 * (k + 1)) & 0xFF00) == 0xE500:
                        dim = u16(rom, pc + 2 * (k + 1)) & 0xFF
                        break
                helpers[pc] = HelperSpec(pc, "3D_IMPL", elem_t, dim, dim, ax_t, ax_t, 0, 0)
                continue

    return helpers


def infer_layout(rom: bytes, helpers: Mapping[int, HelperSpec]) -> Tuple[int, int, int]:
    """Infer ``(code_start, cal_lo, cal_hi)`` from the discovered helper band."""
    if not helpers:
        return (FALLBACK_CODE_START, FALLBACK_CAL_LO, FALLBACK_CAL_HI)
    min_h = min(helpers)
    max_h = max(helpers)
    if min_h < PRE_CAL_THRESHOLD:
        return (max_h + EARLY_CODE_OFFSET, max_h + EARLY_CODE_OFFSET, EARLY_CAL_HI)
    if min_h < MID_CAL_THRESHOLD:
        return (min_h & ~0xFFF, FALLBACK_CAL_LO, min_h & ~0xFFF)
    return (FALLBACK_CODE_START, FALLBACK_CAL_LO, FALLBACK_CAL_HI)


def make_helper_call_policy(
    helpers: Mapping[int, HelperSpec],
    layout: Tuple[int, int, int],
) -> HelperCallPolicy:
    """Translate profile layout into neutral backend call-interpretation parameters."""
    if not helpers:
        raise ValueError("cannot build a helper-call policy without helpers")
    _, cal_lo, cal_hi = layout
    return HelperCallPolicy(
        helper_addresses=frozenset(helpers.keys()),
        calibration_low=cal_lo,
        calibration_high=cal_hi,
        helper_band_low=min(helpers),
        helper_band_high=max(helpers),
        call_band_padding=CALL_SITE_BAND_MARGIN,
        calibration_band_padding=CAL_WINDOW_EXCLUSION_MARGIN,
        register_window_bytes=REGISTER_WINDOW_BYTES,
        target_follow_limit=TARGET_FOLLOW_LIMIT,
        prologue_patterns=(0x000B, CALLER_PROLOGUE_WORD),
    )


def build_call_context(rom: bytes, call_pc: int, scan_start: int) -> dict:
    """Preserve the exact bounded instruction words used for the register-window audit."""
    window_start = max(scan_start, call_pc - REGISTER_WINDOW_BYTES)
    for p in range(call_pc - 2, window_start - 2, -2):
        if 0 <= p <= len(rom) - 2 and u16(rom, p) == 0x000B:
            window_start = p + 4
            break
    window_end = min(len(rom) - (len(rom) % 2), call_pc + 4)
    words = [
        {"pc": p, "pc_hex": _address_hex(p), "word": u16(rom, p), "word_hex": f"0x{u16(rom, p):04X}"}
        for p in range(window_start, window_end, 2)
        if 0 <= p <= len(rom) - 2
    ]
    caller_candidate = None
    caller_floor = max(scan_start, call_pc - CALLER_SEARCH_LIMIT_BYTES)
    for p in range(call_pc - 2, caller_floor - 2, -2):
        if 0 <= p <= len(rom) - 2 and u16(rom, p) == CALLER_PROLOGUE_WORD:
            caller_candidate = p
            break
    return {
        "window_start": window_start,
        "window_start_hex": _address_hex(window_start),
        "window_end_exclusive": window_end,
        "window_end_exclusive_hex": _address_hex(window_end),
        "instruction_words": words,
        "caller_start_candidate": caller_candidate,
        "caller_start_candidate_hex": _address_hex(caller_candidate),
        "caller_boundary_method": "nearest_0x4F22_within_0x800_bytes_heuristic" if caller_candidate is not None else "not_found",
    }


def profile_summary() -> dict:
    """Return the complete profile data set for reports and deterministic tests."""
    return {
        "nissan_helper_bands": NISSAN_HELPER_BANDS,
        "helper_search": {"low": HELPER_SEARCH_LO, "high_exclusive": HELPER_SEARCH_HI},
        "layout_thresholds": {
            "pre_cal": PRE_CAL_THRESHOLD,
            "mid_cal": MID_CAL_THRESHOLD,
            "fallback": {
                "code_start": FALLBACK_CODE_START,
                "cal_lo": FALLBACK_CAL_LO,
                "cal_hi": FALLBACK_CAL_HI,
            },
        },
        "call_interpretation": {
            "call_band_padding": CALL_SITE_BAND_MARGIN,
            "calibration_band_padding": CAL_WINDOW_EXCLUSION_MARGIN,
            "register_window_bytes": REGISTER_WINDOW_BYTES,
            "target_follow_limit": TARGET_FOLLOW_LIMIT,
        },
        "el19a_identity": EL19A_IDENTITY,
        "el19a_checksum_offsets": EL19A_CHECKSUM_OFFSETS,
    }
