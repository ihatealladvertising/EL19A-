"""Neutral SH-2/SH705x processor semantics used by the cross-ROM scanner.

The module deliberately contains no ECU identity, ROM hash, Nissan helper band,
calibration window or expected calibration constant. Those are profile data in
``lib.romtool.profiles.nissan_sh705x``. Only instruction decode fields, PC
relative pool resolution, delay-slot handling and helper-call interpretation
live here.
"""

from __future__ import annotations

import struct
from dataclasses import asdict, dataclass
from typing import Dict, Mapping, Optional

__all__ = [
    "HelperCallPolicy",
    "HelperSpec",
    "InstructionFields",
    "classify_delay_slot",
    "decode_instruction",
    "extract_helper_calls",
    "instruction_support",
    "resolve_pc_relative_pool",
    "s12",
    "s16",
    "s8",
    "track_register_window",
    "u16",
    "u32",
]


def u16(rom: bytes, pc: int) -> int:
    """Fetch one big-endian 16-bit SH-2 instruction word."""
    return struct.unpack(">H", rom[pc : pc + 2])[0]


def s16(rom: bytes, pc: int) -> int:
    """Fetch one signed big-endian 16-bit word."""
    return struct.unpack(">h", rom[pc : pc + 2])[0]


def u32(rom: bytes, pc: int) -> int:
    """Fetch one big-endian 32-bit SH-2 literal-pool word."""
    return struct.unpack(">I", rom[pc : pc + 4])[0]


def s8(v: int) -> int:
    """Sign-extend an 8-bit immediate or displacement."""
    return v - 256 if v >= 128 else v


def s12(v: int) -> int:
    """Sign-extend a 12-bit ``bsr`` displacement."""
    return v - 4096 if v >= 2048 else v


@dataclass(frozen=True)
class InstructionFields:
    """Decode fields shared by the supported SH-2 instruction idioms."""

    word: int
    top: int
    n: int
    m: int
    imm8: int
    imm12: int


def decode_instruction(word: int) -> InstructionFields:
    """Decode only the fields consumed by the scanner's bounded interpreter."""
    return InstructionFields(
        word=word & 0xFFFF,
        top=(word >> 12) & 0xF,
        n=(word >> 8) & 0xF,
        m=(word >> 4) & 0xF,
        imm8=word & 0xFF,
        imm12=word & 0xFFF,
    )


def instruction_support(word: int) -> dict:
    """Return an explicit supported/unsupported diagnostic for one opcode."""
    fields = decode_instruction(word)
    supported = (
        fields.top in (0x6, 0x7, 0x9, 0xD, 0xE)
        or fields.top == 0xB
        or (word & 0xF0FF) in (0x000B, 0x0023, 0x002B, 0x4008, 0x400B, 0x4018, 0x4028, 0x402B)
        or (word & 0xF00F) in (0x6003, 0x600C, 0x600D, 0x600E, 0x600F)
        or (word & 0xFF00) in (0x8400, 0x8500)
    )
    if supported:
        return {
            "status": "supported",
            "word_hex": f"0x{fields.word:04X}",
            "fields": asdict(fields),
        }
    return {
        "status": "unsupported",
        "word_hex": f"0x{fields.word:04X}",
        "fields": asdict(fields),
        "reason": "instruction_family_not_modelled_by_sh705x_backend",
    }


def resolve_pc_relative_pool(rom: bytes, pc: int, insn: int) -> Optional[int]:
    """Resolve ``mov.l @(d,PC),rN`` (0xDNxx) or ``mov.w`` (0x9Nxx).

    The two forms keep their historical alignment and sign rules: ``mov.l`` uses
    a four-byte-aligned PC base and an unsigned 32-bit pool word, while
    ``mov.w`` uses the raw PC and sign-extends a 16-bit pool word before masking
    it to 32 bits.
    """
    top = (insn >> 12) & 0xF
    if top == 0xD:
        ea = (pc & ~3) + 4 + (insn & 0xFF) * 4
        if ea + 4 <= len(rom):
            return u32(rom, ea)
    elif top == 0x9:
        ea = pc + 4 + (insn & 0xFF) * 2
        if ea + 2 <= len(rom):
            return s16(rom, ea) & 0xFFFFFFFF
    return None


def pool_reference_status(rom: bytes, pc: int, insn: int) -> dict:
    """Explicit state for a PC-relative pool reference, including unsupported forms."""
    top = (insn >> 12) & 0xF
    value = resolve_pc_relative_pool(rom, pc, insn)
    if top in (0xD, 0x9):
        return {
            "status": "resolved" if value is not None else "unavailable",
            "word_hex": f"0x{insn & 0xFFFF:04X}",
            "value": value,
            "pool_kind": "mov.l" if top == 0xD else "mov.w",
        }
    return {
        "status": "unsupported",
        "word_hex": f"0x{insn & 0xFFFF:04X}",
        "value": None,
        "reason": "not_a_supported_pc_relative_pool_load",
    }


def bsr_target(pc: int, word: int) -> int:
    """Compute the direct ``bsr`` target from its signed 12-bit displacement."""
    return pc + 4 + s12(word & 0xFFF) * 2


def is_indirect_jsr(word: int, register: int) -> bool:
    return word == (0x400B | (register << 8))


def is_indirect_jmp(word: int, register: int) -> bool:
    return word == (0x402B | (register << 8))


def is_bsr(word: int) -> bool:
    return (word >> 12) == 0xB


def is_rts(word: int) -> bool:
    return word == 0x000B


def is_register_copy(word: int) -> bool:
    return (word & 0xF00F) == 0x6003


def is_conditional_branch(word: int) -> bool:
    return (word & 0xFF00) in (0x8900, 0x8B00, 0x8D00, 0x8F00)


def classify_delay_slot(rom: bytes, call_pc: int, call_form: str) -> dict:
    """Classify the instruction immediately following a helper call."""
    delay_pc = call_pc + 2
    if delay_pc < 0 or delay_pc + 2 > len(rom):
        return {
            "status": "unavailable",
            "pc": delay_pc,
            "pc_hex": f"0x{delay_pc:05X}",
            "word": None,
            "word_hex": None,
            "call_form": call_form,
            "reason": "delay_slot_out_of_bounds",
        }
    word = u16(rom, delay_pc)
    support = instruction_support(word)
    return {
        "status": "present",
        "pc": delay_pc,
        "pc_hex": f"0x{delay_pc:05X}",
        "word": word,
        "word_hex": f"0x{word:04X}",
        "call_form": call_form,
        "instruction_status": support["status"],
        "fields": support["fields"],
    }


@dataclass
class HelperSpec:
    """Processor-level description of a discovered lookup helper."""

    addr: int
    kind: str
    elem_type: str
    dim1: int
    dim2: int
    axis1_type: str
    axis2_type: str
    sub_search1: int = 0
    sub_search2: int = 0


@dataclass(frozen=True)
class HelperCallPolicy:
    """Profile-supplied parameters for generic helper-call interpretation."""

    helper_addresses: frozenset
    calibration_low: int
    calibration_high: int
    helper_band_low: int
    helper_band_high: int
    call_band_padding: int = 0x100
    calibration_band_padding: int = 0x200
    register_window_bytes: int = 56
    target_follow_limit: int = 20


def track_register_window(
    rom: bytes,
    call_pc: int,
    scan_start: int,
    delay_insn: Optional[int],
    target_reg: Optional[int],
    window_bytes: int = 56,
) -> Dict[int, Optional[int]]:
    """Track a bounded forward register window and its call delay slot.

    This is a static-window candidate model, not full control-flow or data-flow
    proof. The main window and the delay slot intentionally retain their
    historical sign-handling difference for ``mov.w`` loads.
    """
    win_start = max(scan_start, call_pc - window_bytes)
    for p in range(call_pc - 2, win_start - 2, -2):
        if u16(rom, p) == 0x000B:
            win_start = p + 4
            break
    st: Dict[int, Optional[int]] = {i: None for i in range(16)}
    for p in range(win_start, call_pc, 2):
        w = u16(rom, p)
        n = (w >> 8) & 0xF
        m = (w >> 4) & 0xF
        top = (w >> 12) & 0xF
        if top == 0xD:
            ea = (p & ~3) + 4 + (w & 0xFF) * 4
            if ea + 4 <= len(rom):
                st[n] = u32(rom, ea)
        elif top == 0x9:
            ea = p + 4 + (w & 0xFF) * 2
            if ea + 2 <= len(rom):
                v = u16(rom, ea)
                st[n] = v - 65536 if v >= 32768 else v
        elif top == 0xE:
            st[n] = s8(w & 0xFF) & 0xFFFFFFFF
        elif (w & 0xF00F) == 0x6003:
            st[n] = st[m]
        elif (w & 0xF00F) == 0x600C:
            st[n] = (st[m] & 0xFF) if st[m] is not None else None
        elif (w & 0xF00F) == 0x600D:
            st[n] = (st[m] & 0xFFFF) if st[m] is not None else None
        elif (w & 0xF00F) == 0x600E:
            st[n] = s8(st[m] & 0xFF) & 0xFFFFFFFF if st[m] is not None else None
        elif (w & 0xF00F) == 0x600F:
            v = st[m] & 0xFFFF if st[m] is not None else None
            st[n] = ((v - 65536) if v >= 32768 else v) & 0xFFFFFFFF if v is not None else None
        elif top == 0x7:
            if st[n] is not None:
                st[n] = (st[n] + s8(w & 0xFF)) & 0xFFFFFFFF
        elif top == 0xB or (w & 0xF0FF) == 0x400B:
            for r in range(8):
                if r != target_reg:
                    st[r] = None
        elif (w & 0xF0FF) in (0x0023, 0x4008, 0x4018, 0x4028):
            st[n] = None

    if delay_insn is not None:
        w = delay_insn
        n = (w >> 8) & 0xF
        m = (w >> 4) & 0xF
        top = (w >> 12) & 0xF
        if top == 0xD:
            ea = ((call_pc + 2) & ~3) + 4 + (w & 0xFF) * 4
            if ea + 4 <= len(rom):
                st[n] = u32(rom, ea)
        elif top == 0x9:
            ea = (call_pc + 2) + 4 + (w & 0xFF) * 2
            if ea + 2 <= len(rom):
                v = u16(rom, ea)
                st[n] = v - 65536 if v >= 32768 else v
        elif top == 0xE:
            st[n] = s8(w & 0xFF) & 0xFFFFFFFF
        elif (w & 0xF00F) == 0x6003:
            st[n] = st[m]
        elif (w & 0xF00F) == 0x600C:
            st[n] = (st[m] & 0xFF) if st[m] is not None else None
        elif (w & 0xF00F) == 0x600D:
            st[n] = (st[m] & 0xFFFF) if st[m] is not None else None
        elif (w & 0xF00F) == 0x600E:
            st[n] = s8(st[m] & 0xFF) & 0xFFFFFFFF if st[m] is not None else None
        elif (w & 0xF00F) == 0x600F:
            v = st[m] & 0xFFFF if st[m] is not None else None
            st[n] = ((v - 65536) if v >= 32768 else v) & 0xFFFFFFFF if v is not None else None
        elif top == 0x7 and st[n] is not None:
            st[n] = (st[n] + s8(w & 0xFF)) & 0xFFFFFFFF
    return st


def extract_helper_calls(
    rom: bytes,
    helpers: Mapping[int, HelperSpec],
    scan_start: int,
    policy: HelperCallPolicy,
) -> list:
    """Interpret helper calls with profile-supplied bands and windows.

    The emitted record shape and ordering are identical to the legacy scanner
    extractor. No Nissan or EL19A value is embedded in this function.
    """
    if not helpers:
        return []
    code_end = len(rom) - 2
    min_h, max_h = min(helpers), max(helpers)
    helper_set = set(helpers.keys())
    calls = []

    for pc in range(scan_start, code_end, 2):
        w = u16(rom, pc)
        target = None
        call_pc = None
        delay = None
        treg = None
        call_form = None
        top = w >> 12

        if top in (0xD, 0x9):  # mov.l or mov.w @(d,PC),rN
            val = resolve_pc_relative_pool(rom, pc, w)
            if val is not None and val in helper_set:
                rn = (w >> 8) & 0xF
                target_reg_moves = []
                for k in range(1, policy.target_follow_limit + 1):
                    cpc = pc + 2 * k
                    if cpc >= code_end:
                        break
                    cw = u16(rom, cpc)
                    if is_indirect_jsr(cw, rn):
                        target = val
                        call_pc = cpc
                        delay = u16(rom, cpc + 2)
                        treg = rn
                        call_form = "indirect_jsr"
                        break
                    if is_indirect_jmp(cw, rn):
                        target = val
                        call_pc = cpc
                        delay = u16(rom, cpc + 2)
                        treg = rn
                        call_form = "indirect_jmp"
                        break
                    if is_register_copy(cw):
                        dst = (cw >> 8) & 0xF
                        src = (cw >> 4) & 0xF
                        if src == rn and dst != rn:
                            target_reg_moves.append({
                                "pc": cpc, "word": cw,
                                "from_register": src, "to_register": dst,
                            })
                            rn = dst
                            continue
                        if dst == rn and src != rn:
                            break
                    if cw in (0x000B, 0x002B) or (cw >> 12) in (0xA, 0xB):
                        break
                    if is_conditional_branch(cw):
                        break
                    if (cw & 0xF0FF) in (0x400B, 0x402B):
                        break
                    if ((cw >> 12) in (0xD, 0x9, 0xE, 0x7, 0x6) and ((cw >> 8) & 0xF) == rn):
                        break
        elif is_bsr(w):  # bsr
            tgt = bsr_target(pc, w)
            if tgt in helper_set:
                target = tgt
                call_pc = pc
                delay = u16(rom, pc + 2)
                call_form = "bsr"

        if target is not None and call_pc is not None:
            if min_h <= call_pc <= max_h + policy.call_band_padding:
                continue
            st = track_register_window(
                rom, call_pc, scan_start, delay, treg, policy.register_window_bytes
            )
            h = helpers[target]
            r4, r5, r6 = st.get(4), st.get(5), st.get(6)

            def is_rom_cal(x: Optional[int]) -> bool:
                return (
                    x is not None
                    and policy.calibration_low <= x < policy.calibration_high
                    and not (
                        min_h - policy.calibration_band_padding
                        <= x
                        <= max_h + policy.calibration_band_padding
                    )
                )

            tbl = r4 if is_rom_cal(r4) else None
            ax1 = r5 if (h.kind in ("2D_AXIS", "3D_AXIS") and is_rom_cal(r5)) else None
            ax2 = r6 if (h.kind == "3D_AXIS" and is_rom_cal(r6)) else None
            calls.append({
                "call_pc": call_pc,
                "call_form": call_form,
                "target_load_pc": None if treg is None else pc,
                "target_register": treg,
                "target_register_moves": target_reg_moves if treg is not None else [],
                "call_instruction": u16(rom, call_pc),
                "delay_slot": delay,
                "scan_start": scan_start,
                "helper": target,
                "kind": h.kind,
                "elem_type": h.elem_type,
                "dim1": h.dim1,
                "dim2": h.dim2,
                "axis1_type": h.axis1_type,
                "axis2_type": h.axis2_type,
                "table": tbl,
                "axis1": ax1,
                "axis2": ax2,
                "raw_r4": r4,
                "raw_r5": r5,
                "raw_r6": r6,
            })
    return calls
