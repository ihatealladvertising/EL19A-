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
    "branch_target",
    "build_bounded_cfg",
    "classify_control_flow",
    "classify_delay_slot",
    "decode_instruction",
    "extract_helper_calls",
    "instruction_support",
    "is_delayed_control_flow",
    "is_unconditional_branch",
    "pool_reference_status",
    "resolve_pc_relative_pool",
    "s12",
    "s16",
    "s8",
    "track_register_window",
    "u16",
    "u32",
]

# Merge confidence is derived from the retained-alternative resolution status.
# It never upgrades an unresolved loop or disagreeing path to a proven value.
MERGE_CONFIDENCE = {"agreed": "high", "conflicting": "low", "unresolved": "unknown"}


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
        word == 0x0009
        or fields.top in (0x6, 0x7, 0x9, 0xA, 0xB, 0xD, 0xE)
        or (word & 0xF0FF) in (0x000B, 0x0023, 0x002B, 0x4008, 0x400B, 0x4018, 0x4028, 0x402B)
        # SH-2 predecrement system-register stores: STS.L MACH/MACL/PR and
        # STC.L SR/GBR/VBR. Rn changes by -4; stored values are not modelled.
        or (word & 0xF0FF) in (0x4002, 0x4012, 0x4022, 0x4003, 0x4013, 0x4023)
        # SHLR2/8/16 Rn: fixed logical right shifts, discarded bits do not affect T.
        or (word & 0xF0FF) in (0x4009, 0x4019, 0x4029)
        # SHLL/SHLR Rn update GPR and T; T remains path-unknown.
        or (word & 0xF0FF) in (0x4000, 0x4001)
        # CMP/PZ and CMP/PL set T without changing GPRs.
        or (word & 0xF0FF) in (0x4011, 0x4015)
        # MOVT Rn copies an untracked T bit into Rn.
        or (word & 0xF0FF) == 0x0029
        # MUL.L Rm,Rn writes MACL only.
        or (word & 0xF00F) == 0x0007
        # ADD/SUB Rm,Rn change Rn; arithmetic operands are propagated only when known.
        or (fields.top == 0x3 and (word & 0xF) in (0x8, 0xC))
        # CMP/EQ #imm,R0 sets T only.
        or (word & 0xFF00) == 0x8800
        # STC GBR,Rn and STS MACL,Rn read untracked system registers.
        or (word & 0xF0FF) in (0x0012, 0x001A)
        # SHAR Rn and DT Rn have explicit GPR effects; T remains untracked.
        or (word & 0xF0FF) in (0x4021, 0x4010)
        # ROTCR depends on untracked T; LDC Rm,SR writes untracked status state.
        or (word & 0xF0FF) in (0x4024, 0x400E)
        # OR, XTRCT, MULU.W and CMP/EQ register-register forms.
        or (word & 0xF00F) in (0x200B, 0x200D, 0x200E, 0x3000)
        # STC SR,Rn reads the untracked status register.
        or (word & 0xF0FF) == 0x0002
        # AND/XOR Rm,Rn are exact GPR logic operations.
        or (word & 0xF00F) in (0x2009, 0x200A)
        # ADDC/SUBC depend on the untracked T carry/borrow bit.
        or (fields.top == 0x3 and (word & 0xF) in (0xA, 0xE))
        # LDC Rm,GBR/VBR writes control registers without changing GPR state.
        or (word & 0xF0FF) in (0x401E, 0x402E)
        or (word & 0xF00F) in (0x6003, 0x600C, 0x600D, 0x600E, 0x600F)
        or fields.top in (0x1, 0x5)
        or (fields.top == 0x2 and (word & 0xF) in (0x0, 0x1, 0x2, 0x4, 0x5, 0x6))
        or (fields.top == 0x0 and (word & 0xF) in (0x4, 0x5, 0x6, 0xC, 0xD, 0xE))
        # GBR-indexed byte operations: memory EA/value and T flag remain unknown.
        or (word & 0xFF00) in (0xC800, 0xC900, 0xCA00, 0xCB00, 0xCC00, 0xCD00, 0xCE00, 0xCF00)
        # Register TST and CMP/HS,GE,HI,GT set T but do not change GPRs.
        or (word & 0xF00F) == 0x2008
        or (fields.top == 0x3 and (word & 0xF) in (0x2, 0x3, 0x6, 0x7))
        # LDC.L/LDS.L @Rm+ loads system registers and postincrements Rm.
        or (word & 0xF0FF) in (0x4017, 0x4027, 0x4006, 0x4016, 0x4026)
        or (word & 0xFF00) in (
            0x8000, 0x8100, 0x8400, 0x8500,
            0xC000, 0xC100, 0xC200, 0xC400, 0xC500, 0xC600,
            0x8900, 0x8B00, 0x8D00, 0x8F00,
        )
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


def is_unconditional_branch(word: int) -> bool:
    return ((word >> 12) & 0xF) == 0xA


def is_delayed_control_flow(word: int) -> bool:
    return (
        ((word >> 12) & 0xF) in (0xA, 0xB)
        or (word & 0xFF00) in (0x8D00, 0x8F00)
        or (word & 0xF0FF) in (0x0003, 0x0023, 0x400B, 0x402B)
        or word in (0x000B, 0x002B)
    )


def branch_target(pc: int, word: int) -> Optional[int]:
    """Compute PC-relative target for conditional (bt/bf/bt.s/bf.s) or unconditional (bra/bsr) branches."""
    if is_conditional_branch(word):
        return pc + 4 + s8(word & 0xFF) * 2
    if ((word >> 12) & 0xF) in (0xA, 0xB):
        return pc + 4 + s12(word & 0xFFF) * 2
    return None


def classify_control_flow(word: int) -> str:
    """Classify CPU-neutral SH-2 control-flow role of one instruction word."""
    if word == 0x000B:
        return "rts"
    if word == 0x002B:
        return "rte"
    top = (word >> 12) & 0xF
    if top == 0xB:
        return "bsr"
    if top == 0xA:
        return "bra"
    if (word & 0xF0FF) == 0x400B:
        return "indirect_jsr"
    if (word & 0xF0FF) == 0x402B:
        return "indirect_jmp"
    hi = word & 0xFF00
    if hi in (0x8900, 0x8B00):
        return "conditional_branch"
    if hi in (0x8D00, 0x8F00):
        return "conditional_branch_delayed"
    return "linear"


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
    prologue_patterns: tuple = (0x000B,)


def track_register_window(
    rom: bytes,
    call_pc: int,
    scan_start: int,
    delay_insn: Optional[int],
    target_reg: Optional[int],
    policy: HelperCallPolicy,
    window_bytes: Optional[int] = None,
) -> Dict[int, Optional[int]]:
    """Track a bounded forward register window and its call delay slot.

    This is a static-window candidate model, not full control-flow or data-flow
    proof. The main window and the delay slot intentionally retain their
    historical sign-handling difference for ``mov.w`` loads.
    """
    effective_window = window_bytes if window_bytes is not None else policy.register_window_bytes
    win_start = max(scan_start, call_pc - effective_window)
    # Only apply function boundary detection for the standard register window,
    # not for explicit extended-window searches (e.g., 0x400 fallback).
    if window_bytes is None:
        for p in range(call_pc - 2, win_start - 2, -2):
            if u16(rom, p) in policy.prologue_patterns:
                win_start = p + 4
                break
    st: Dict[int, Optional[int]] = {i: None for i in range(17)}
    st[17] = 1 << 15  # stack-derived bitmask; r15 is the stack pointer
    for p in range(win_start, call_pc, 2):
        w = u16(rom, p)
        n = (w >> 8) & 0xF
        m = (w >> 4) & 0xF
        top = (w >> 12) & 0xF
        if top == 0xD:
            ea = (p & ~3) + 4 + (w & 0xFF) * 4
            if ea + 4 <= len(rom):
                st[n] = u32(rom, ea)
                st[17] &= ~(1 << n)
        elif top == 0x9:
            ea = p + 4 + (w & 0xFF) * 2
            if ea + 2 <= len(rom):
                v = u16(rom, ea)
                st[n] = v - 65536 if v >= 32768 else v
                st[17] &= ~(1 << n)
        elif top == 0xE:
            st[n] = s8(w & 0xFF) & 0xFFFFFFFF
            st[17] &= ~(1 << n)
        elif (w & 0xF00F) == 0x6003:
            st[n] = st[m]
            if (st[17] >> m) & 1:
                st[17] |= (1 << n)
            else:
                st[17] &= ~(1 << n)
        elif (w & 0xF00F) == 0x600C:
            st[n] = (st[m] & 0xFF) if st[m] is not None else None
            if (st[17] >> m) & 1:
                st[17] |= (1 << n)
            else:
                st[17] &= ~(1 << n)
        elif (w & 0xF00F) == 0x600D:
            st[n] = (st[m] & 0xFFFF) if st[m] is not None else None
            if (st[17] >> m) & 1:
                st[17] |= (1 << n)
            else:
                st[17] &= ~(1 << n)
        elif (w & 0xF00F) == 0x600E:
            st[n] = s8(st[m] & 0xFF) & 0xFFFFFFFF if st[m] is not None else None
            if (st[17] >> m) & 1:
                st[17] |= (1 << n)
            else:
                st[17] &= ~(1 << n)
        elif (w & 0xF00F) == 0x600F:
            v = st[m] & 0xFFFF if st[m] is not None else None
            st[n] = ((v - 65536) if v >= 32768 else v) & 0xFFFFFFFF if v is not None else None
            if (st[17] >> m) & 1:
                st[17] |= (1 << n)
            else:
                st[17] &= ~(1 << n)
        elif top == 0x7:
            if st[n] is not None:
                st[n] = (st[n] + s8(w & 0xFF)) & 0xFFFFFFFF
        elif top == 0x3 and (w & 0xF) in (0x8, 0xC):
            # ADD/SUB Rm,Rn
            dest_value, source_value = st.get(n), st.get(m)
            if dest_value is not None and source_value is not None:
                if (w & 0xF) == 0xC:
                    st[n] = (dest_value + source_value) & 0xFFFFFFFF
                else:
                    st[n] = (dest_value - source_value) & 0xFFFFFFFF
            else:
                st[n] = None
            if (st[17] >> m) & 1:
                st[17] |= (1 << n)
            else:
                st[17] &= ~(1 << n)
        elif top == 0xB or (w & 0xF0FF) == 0x400B:
            for r in range(8):
                if r != target_reg:
                    st[r] = None
                    st[17] &= ~(1 << r)
        elif (w & 0xF0FF) == 0x401E:
            # LDC Rn,GBR: GBR = Rn (when known)
            if st.get(n) is not None:
                st[16] = st[n]
        elif (w & 0xF0FF) == 0x0012:
            # STC GBR,Rn: Rn = GBR (when known)
            if st.get(16) is not None:
                st[n] = st[16]
            st[17] &= ~(1 << n)
        elif (w & 0xF0FF) in (0x4008, 0x4018, 0x4028):
            if st.get(n) is not None:
                bits = {0x4008: 2, 0x4018: 8, 0x4028: 16}[(w & 0xF0FF)]
                st[n] = (st[n] << bits) & 0xFFFFFFFF
        elif (w & 0xF0FF) == 0x0023:
            st[n] = None
            st[17] &= ~(1 << n)

    if delay_insn is not None:
        w = delay_insn
        n = (w >> 8) & 0xF
        m = (w >> 4) & 0xF
        top = (w >> 12) & 0xF
        if top == 0xD:
            ea = ((call_pc + 2) & ~3) + 4 + (w & 0xFF) * 4
            if ea + 4 <= len(rom):
                st[n] = u32(rom, ea)
                st[17] &= ~(1 << n)
        elif top == 0x9:
            ea = (call_pc + 2) + 4 + (w & 0xFF) * 2
            if ea + 2 <= len(rom):
                v = u16(rom, ea)
                st[n] = v - 65536 if v >= 32768 else v
                st[17] &= ~(1 << n)
        elif top == 0xE:
            st[n] = s8(w & 0xFF) & 0xFFFFFFFF
            st[17] &= ~(1 << n)
        elif (w & 0xF00F) == 0x6003:
            st[n] = st[m]
            if (st[17] >> m) & 1:
                st[17] |= (1 << n)
            else:
                st[17] &= ~(1 << n)
        elif (w & 0xF00F) == 0x600C:
            st[n] = (st[m] & 0xFF) if st[m] is not None else None
            if (st[17] >> m) & 1:
                st[17] |= (1 << n)
            else:
                st[17] &= ~(1 << n)
        elif (w & 0xF00F) == 0x600D:
            st[n] = (st[m] & 0xFFFF) if st[m] is not None else None
            if (st[17] >> m) & 1:
                st[17] |= (1 << n)
            else:
                st[17] &= ~(1 << n)
        elif (w & 0xF00F) == 0x600E:
            st[n] = s8(st[m] & 0xFF) & 0xFFFFFFFF if st[m] is not None else None
            if (st[17] >> m) & 1:
                st[17] |= (1 << n)
            else:
                st[17] &= ~(1 << n)
        elif (w & 0xF00F) == 0x600F:
            v = st[m] & 0xFFFF if st[m] is not None else None
            st[n] = ((v - 65536) if v >= 32768 else v) & 0xFFFFFFFF if v is not None else None
            if (st[17] >> m) & 1:
                st[17] |= (1 << n)
            else:
                st[17] &= ~(1 << n)
        elif top == 0x7 and st[n] is not None:
            st[n] = (st[n] + s8(w & 0xFF)) & 0xFFFFFFFF
        elif top == 0x3 and (w & 0xF) in (0x8, 0xC):
            dest_value, source_value = st.get(n), st.get(m)
            if dest_value is not None and source_value is not None:
                if (w & 0xF) == 0xC:
                    st[n] = (dest_value + source_value) & 0xFFFFFFFF
                else:
                    st[n] = (dest_value - source_value) & 0xFFFFFFFF
            else:
                st[n] = None
            if (st[17] >> m) & 1:
                st[17] |= (1 << n)
            else:
                st[17] &= ~(1 << n)
        elif (w & 0xF0FF) == 0x401E and st.get(n) is not None:
            st[16] = st[n]
        elif (w & 0xF0FF) == 0x0012 and st.get(16) is not None:
            st[n] = st[16]
        elif (w & 0xF0FF) in (0x4008, 0x4018, 0x4028) and st.get(n) is not None:
            bits = {0x4008: 2, 0x4018: 8, 0x4028: 16}[(w & 0xF0FF)]
            st[n] = (st[n] << bits) & 0xFFFFFFFF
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
                rom, call_pc, scan_start, delay, treg, policy
            )
            h = helpers[target]
            r4, r5, r6 = st.get(4), st.get(5), st.get(6)
            # r4_derivation is intentionally NOT stored on the call dict (would
            # break the pristine golden-output contract). Stack-derivation is
            # recomputed in build_scan_export for unresolved calls.
            # Nearest-dominating-definition fallback (WO90081 rule 2): when the
            # bounded 56-byte window misses r4, search the enclosing function
            # (up to 0x400 bytes, stopping at RTS/branches) for the nearest
            # definition. Never cross a function boundary (RTS).
            if r4 is None:
                st2 = track_register_window(
                    rom, call_pc, scan_start, delay, treg, policy, window_bytes=0x400
                )
                r4b = st2.get(4)
                if r4b is not None:
                    r4 = r4b
                    r5 = r5 if r5 is not None else st2.get(5)
                    r6 = r6 if r6 is not None else st2.get(6)
                    st = st2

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
    # Caller-inheritance post-pass (WO90081 rule 3): for helper calls whose r4
    # is still unresolved, if their enclosing function does not itself define r4
    # before the call (i.e. it is a wrapper), inherit r4 from bsr callers.
    try:
        for call in calls:
            if call.get("raw_r4") is not None:
                continue
            call_pc = call["call_pc"]
            # enclosing function entry
            entry = call.get("scan_start", 0)
            for p in range(call_pc - 2, max(0, call_pc - 0x400), -2):
                if u16(rom, p) == 0x000B:
                    entry = p + 4
                    break
            # find bsr callers of entry
            caller_r4s = []
            for pc in range(0, len(rom) - 2, 2):
                w = u16(rom, pc)
                if is_bsr(w) and bsr_target(pc, w) == entry:
                    delay = u16(rom, pc + 2)
                    stc = track_register_window(rom, pc, max(0, pc - 0x400), delay, None, policy, window_bytes=0x400)
                    rv = stc.get(4)
                    if rv is not None:
                        caller_r4s.append(rv)
            if caller_r4s and len(set(caller_r4s)) == 1:
                rv = caller_r4s[0]
                call["raw_r4"] = rv
                # recompute table
                if (policy.calibration_low <= rv < policy.calibration_high and not
                        (min_h - policy.calibration_band_padding <= rv <= max_h + policy.calibration_band_padding)):
                    call["table"] = rv
    except Exception:
        pass
    return calls


def _memory_access_step(
    pc: int,
    word: int,
    state: Dict[int, Optional[int]],
    origins: Dict[int, str],
) -> Optional[Tuple[Dict[int, Optional[int]], Dict[int, str], dict]]:
    """Model supported SH-2 data-memory addressing without reading unmapped memory.

    Effective addresses are SH-2 data-space candidates only. This routine does
    not classify addresses as RAM/ROM or file offsets; those mappings require
    evidence outside the processor decoder.
    """
    top = (word >> 12) & 0xF
    n, m, low = (word >> 8) & 0xF, (word >> 4) & 0xF, word & 0xF
    desc = None
    if top == 0x6 and low in (0, 1, 2, 4, 5, 6):
        width = {0: 1, 1: 2, 2: 4, 4: 1, 5: 2, 6: 4}[low]
        desc = ("read", width, "postincrement" if low in (4, 5, 6) else "register_indirect",
                m, None, None, n, 0, 1)
    elif top == 0x2 and low in (0, 1, 2, 4, 5, 6):
        width = {0: 1, 1: 2, 2: 4, 4: 1, 5: 2, 6: 4}[low]
        desc = ("write", width, "predecrement" if low in (4, 5, 6) else "register_indirect",
                n, None, m, None, 0, 1)
    elif top == 0x0 and low in (4, 5, 6, 0xC, 0xD, 0xE):
        width = {4: 1, 5: 2, 6: 4, 0xC: 1, 0xD: 2, 0xE: 4}[low]
        store = low in (4, 5, 6)
        desc = ("write" if store else "read", width, "indexed",
                n if store else m, 0, m if store else None, None if store else n, 0, 1)
    elif top == 0x1:
        desc = ("write", 4, "displaced", n, None, m, None, word & 0xF, 4)
    elif top == 0x5:
        desc = ("read", 4, "displaced", m, None, None, n, word & 0xF, 4)
    elif top == 0x8 and (word & 0xFF00) in (0x8000, 0x8100, 0x8400, 0x8500):
        hi = (word >> 8) & 0xFF
        width = 1 if hi in (0x80, 0x84) else 2
        store = hi in (0x80, 0x81)
        desc = ("write" if store else "read", width, "displaced",
                m, None, 0 if store else None, None if store else 0,
                word & 0xF, width)
    elif top == 0xC and (word & 0xFF00) in (0xC000, 0xC100, 0xC200, 0xC400, 0xC500, 0xC600):
        hi = (word >> 8) & 0xFF
        width = {0xC0: 1, 0xC1: 2, 0xC2: 4, 0xC4: 1, 0xC5: 2, 0xC6: 4}[hi]
        store = hi in (0xC0, 0xC1, 0xC2)
        desc = ("write" if store else "read", width, "gbr_relative",
                None, None, 0 if store else None, None if store else 0,
                word & 0xFF, width)
    if desc is None:
        return None

    access, width, mode, base_reg, index_reg, src_reg, dst_reg, disp_units, disp_scale = desc
    next_state, next_origins = dict(state), dict(origins)
    displacement = disp_units * disp_scale
    base_value = state.get(base_reg) if base_reg is not None else None
    index_value = state.get(index_reg) if index_reg is not None else None
    base_update_status = "not_applicable"

    if mode == "predecrement" and base_reg is not None:
        if base_value is None:
            base_update_status = "unresolved_unknown_base"
        else:
            base_value = (base_value - width) & 0xFFFFFFFF
            next_state[base_reg] = base_value
            next_origins[base_reg] = f"predecrement@0x{pc:05X}({origins.get(base_reg, 'unknown')})"
            base_update_status = "updated_before_access"
    elif mode == "postincrement" and base_reg is not None:
        if base_reg == dst_reg:
            base_update_status = "same_register_alias_unresolved"
        elif base_value is None:
            base_update_status = "unresolved_unknown_base"
        else:
            next_state[base_reg] = (base_value + width) & 0xFFFFFFFF
            next_origins[base_reg] = f"postincrement@0x{pc:05X}({origins.get(base_reg, 'unknown')})"
            base_update_status = "updated_after_access"

    terms = ["GBR" if base_reg is None else f"R{base_reg}"]
    if index_reg is not None:
        terms.append(f"+R{index_reg}" if index_value is None else f"+0x{index_value:08X}")
    if displacement:
        terms.append(f"+0x{displacement:X}")
    address_expression = "".join(terms)
    effective = None
    if base_value is not None and (index_reg is None or index_value is not None):
        effective = (base_value + (index_value or 0) + displacement) & 0xFFFFFFFF

    src_value = state.get(src_reg) if src_reg is not None else None
    src_origin = origins.get(src_reg, "unknown") if src_reg is not None else None
    if mode == "predecrement" and base_reg == src_reg:
        src_value, src_origin = None, "unresolved_same_register_predecrement_store"
    if access == "read" and dst_reg is not None:
        next_state[dst_reg] = None
        next_origins[dst_reg] = f"unmapped_data_read@0x{pc:05X}"

    mnemonic = {1: "mov.b", 2: "mov.w", 4: "mov.l"}[width]
    is_narrow_load = access == "read" and width in (1, 2)
    event = {
        "event_id": f"mem-{pc:05X}-{access}", "pc": pc, "word_hex": f"0x{word:04X}",
        "mnemonic": mnemonic, "access": access, "width_bytes": width,
        "signedness": "signed" if is_narrow_load else "not_applicable",
        "load_extension": "sign_extend_8_to_32" if is_narrow_load and width == 1 else (
            "sign_extend_16_to_32" if is_narrow_load else "none"
        ),
        "addressing_mode": mode,
        "base_register": f"R{base_reg}" if base_reg is not None else "GBR",
        "index_register": f"R{index_reg}" if index_reg is not None else None,
        "source_register": f"R{src_reg}" if src_reg is not None else None,
        "destination_register": f"R{dst_reg}" if dst_reg is not None else None,
        "displacement": displacement, "displacement_scale": disp_scale,
        "base_value": base_value, "index_value": index_value,
        "effective_data_ea": effective, "address_expression": address_expression,
        "address_resolution": "computed" if effective is not None else "symbolic",
        "address_space": "SH2_DATA_EA_CANDIDATE",
        "memory_classification": "unclassified_data_memory",
        "ram_ea": None, "rom_ea": None, "file_offset": None,
        "source_value": src_value, "source_value_origin": src_origin,
        "stored_value_mask": ((1 << (width * 8)) - 1) if access == "write" else None,
        "base_update_status": base_update_status,
    }
    return next_state, next_origins, event


def _step_simple_state(
    rom: bytes,
    pc: int,
    word: int,
    state: Dict[int, Optional[int]],
    origins: Dict[int, str],
    transforms: list,
    pool_events: list,
) -> Tuple[Dict[int, Optional[int]], Dict[int, str]]:
    """Apply bounded SH-2 register effects for one supported linear/slot opcode."""
    nxt = dict(state)
    nxt_org = dict(origins)
    fields = decode_instruction(word)
    top, n, m, imm8 = fields.top, fields.n, fields.m, fields.imm8
    if top in (0xD, 0x9):
        pstat = pool_reference_status(rom, pc, word)
        pool_events.append({"pc": pc, **pstat})
        if pstat["status"] == "resolved":
            nxt[n] = pstat["value"]
            kind = "pool_u32" if top == 0xD else "pool_s16"
            nxt_org[n] = f"{kind}@0x{pc:05X}=0x{pstat['value']:08X}"
        else:
            nxt[n] = None
            nxt_org[n] = "unknown"
    elif top == 0xE:
        val = s8(imm8) & 0xFFFFFFFF
        nxt[n] = val
        nxt_org[n] = f"imm@0x{pc:05X}=0x{val:08X}"
    elif (word & 0xF00F) == 0x6003:
        nxt[n] = nxt.get(m)
        nxt_org[n] = nxt_org.get(m, "unknown")
    elif (word & 0xF00F) in (0x600C, 0x600D, 0x600E, 0x600F):
        op_code = word & 0xF
        src_val = nxt.get(m)
        if src_val is None:
            nxt[n] = None
        elif op_code == 0xC:
            nxt[n] = src_val & 0xFF
        elif op_code == 0xD:
            nxt[n] = src_val & 0xFFFF
        elif op_code == 0xE:
            nxt[n] = s8(src_val & 0xFF) & 0xFFFFFFFF
        else:
            v16 = src_val & 0xFFFF
            nxt[n] = ((v16 - 65536) if v16 >= 32768 else v16) & 0xFFFFFFFF
        nxt_org[n] = nxt_org.get(m, "unknown")
        transforms.append({"pc": pc, "kind": "clamp", "register": f"R{n}", "source": f"R{m}"})
    elif top == 0x7:
        if nxt.get(n) is not None:
            nxt[n] = (nxt[n] + s8(imm8)) & 0xFFFFFFFF
        transforms.append({"pc": pc, "kind": "scale", "register": f"R{n}", "delta": s8(imm8)})
    elif (word & 0xF0FF) in (0x4002, 0x4012, 0x4022, 0x4003, 0x4013, 0x4023):
        # STS.L/STC.L @-Rn decrements the base register before the store.
        if nxt.get(n) is not None:
            nxt[n] = (nxt[n] - 4) & 0xFFFFFFFF
        transforms.append({
            "pc": pc,
            "kind": "predecrement",
            "register": f"R{n}",
            "delta": -4,
            "memory_value_modelled": False,
        })
    elif (word & 0xF0FF) in (0x4000, 0x4001):
        shift_left = (word & 0xF0FF) == 0x4000
        if nxt.get(n) is not None:
            nxt[n] = ((nxt[n] << 1) if shift_left else (nxt[n] >> 1)) & 0xFFFFFFFF
        transforms.append({
            "pc": pc, "kind": "shift", "register": f"R{n}",
            "bits": 1 if shift_left else -1, "t_flag_modelled": False,
        })
    elif fields.top == 0x3 and (word & 0xF) in (0x8, 0xC):
        dest_value, source_value = nxt.get(n), nxt.get(m)
        operation = "ADD" if (word & 0xF) == 0xC else "SUB"
        if dest_value is None or source_value is None:
            nxt[n] = None
            nxt_org[n] = "unknown"
        else:
            nxt[n] = ((dest_value + source_value) if operation == "ADD" else (dest_value - source_value)) & 0xFFFFFFFF
            nxt_org[n] = f"{operation.lower()}@0x{pc:05X}(R{n},R{m})"
        transforms.append({
            "pc": pc, "kind": "arithmetic_operation", "operation": operation,
            "destination_register": f"R{n}", "source_register": f"R{m}",
        })
    elif (word & 0xF0FF) == 0x0029:
        nxt[n] = None
        nxt_org[n] = "unknown"
        transforms.append({
            "pc": pc, "kind": "condition_code_operation", "operation": "MOVT",
            "destination_register": f"R{n}", "t_flag_modelled": False,
        })
    elif (word & 0xF0FF) in (0x4011, 0x4015):
        transforms.append({
            "pc": pc, "kind": "condition_code_operation",
            "operation": "CMP/PZ" if (word & 0xF0FF) == 0x4011 else "CMP/PL",
            "source_registers": [f"R{n}"], "t_flag_modelled": False,
        })
    elif (word & 0xFF00) == 0x8800:
        transforms.append({
            "pc": pc, "kind": "condition_code_operation",
            "operation": "CMP/EQ #imm,R0", "source_registers": ["R0"],
            "immediate": word & 0xFF, "t_flag_modelled": False,
        })
    elif (word & 0xF00F) == 0x0007:
        transforms.append({
            "pc": pc, "kind": "system_register_write", "register": "MACL",
            "operation": "MUL.L", "source_registers": [f"R{n}", f"R{m}"],
            "source_values": [nxt.get(n), nxt.get(m)],
        })
    elif (word & 0xF0FF) in (0x0012, 0x001A):
        system_register = "GBR" if (word & 0xF0FF) == 0x0012 else "MACL"
        nxt[n] = None
        nxt_org[n] = "unknown"
        transforms.append({
            "pc": pc, "kind": "system_register_read",
            "system_register": system_register, "destination_register": f"R{n}",
            "value_modelled": False,
        })
    elif (word & 0xF0FF) == 0x0002:
        nxt[n] = None
        nxt_org[n] = "unknown"
        transforms.append({
            "pc": pc, "kind": "system_register_read",
            "system_register": "SR", "destination_register": f"R{n}",
            "value_modelled": False,
        })
    elif (word & 0xF00F) in (0x2009, 0x200A):
        dest_value, source_value = nxt.get(n), nxt.get(m)
        operation = "AND" if (word & 0xF) == 0x9 else "XOR"
        if dest_value is None or source_value is None:
            nxt[n] = None
            nxt_org[n] = "unknown"
        else:
            nxt[n] = ((dest_value & source_value) if operation == "AND" else (dest_value ^ source_value)) & 0xFFFFFFFF
            nxt_org[n] = f"{operation.lower()}@0x{pc:05X}(R{n},R{m})"
        transforms.append({
            "pc": pc, "kind": "logic_operation", "operation": operation,
            "destination_register": f"R{n}", "source_register": f"R{m}",
        })
    elif fields.top == 0x3 and (word & 0xF) in (0xA, 0xE):
        operation = "SUBC" if (word & 0xF) == 0xA else "ADDC"
        # The carry/borrow input is T, which is not tracked; invalidate Rn.
        nxt[n] = None
        nxt_org[n] = "unknown"
        transforms.append({
            "pc": pc, "kind": "arithmetic_operation", "operation": operation,
            "destination_register": f"R{n}", "source_register": f"R{m}",
            "t_flag_modelled": False,
        })
    elif (word & 0xF0FF) == 0x4024:
        # ROTCR Rn consumes T and writes T; without T state Rn is unknown.
        nxt[n] = None
        nxt_org[n] = "unknown"
        transforms.append({
            "pc": pc, "kind": "condition_code_operation", "operation": "ROTCR",
            "destination_register": f"R{n}", "t_flag_modelled": False,
        })
    elif (word & 0xF0FF) == 0x400E:
        transforms.append({
            "pc": pc, "kind": "system_register_write", "register": "SR",
            "operation": "LDC", "source_register": f"R{n}",
            "source_value": nxt.get(n), "t_flag_modelled": False,
        })
    elif (word & 0xF0FF) == 0x4021:
        if nxt.get(n) is not None:
            value = nxt[n] & 0xFFFFFFFF
            nxt[n] = ((value >> 1) | (value & (1 << 31))) & 0xFFFFFFFF
        transforms.append({
            "pc": pc, "kind": "shift", "register": f"R{n}",
            "bits": -1, "arithmetic": True, "t_flag_modelled": False,
        })
    elif (word & 0xF0FF) == 0x4010:
        if nxt.get(n) is not None:
            nxt[n] = (nxt[n] - 1) & 0xFFFFFFFF
        transforms.append({
            "pc": pc, "kind": "arithmetic_operation", "operation": "DT",
            "destination_register": f"R{n}", "t_flag_modelled": False,
        })
    elif (word & 0xF00F) == 0x200B:
        dest_value, source_value = nxt.get(n), nxt.get(m)
        if dest_value is None or source_value is None:
            nxt[n] = None
            nxt_org[n] = "unknown"
        else:
            nxt[n] = (dest_value | source_value) & 0xFFFFFFFF
            nxt_org[n] = f"or@0x{pc:05X}(R{n},R{m})"
        transforms.append({
            "pc": pc, "kind": "logic_operation", "operation": "OR",
            "destination_register": f"R{n}", "source_register": f"R{m}",
        })
    elif (word & 0xF00F) == 0x200D:
        dest_value, source_value = nxt.get(n), nxt.get(m)
        if dest_value is None or source_value is None:
            nxt[n] = None
            nxt_org[n] = "unknown"
        else:
            nxt[n] = (((source_value & 0xFFFF) << 16) | ((dest_value >> 16) & 0xFFFF)) & 0xFFFFFFFF
            nxt_org[n] = f"xtrct@0x{pc:05X}(R{n},R{m})"
        transforms.append({
            "pc": pc, "kind": "data_transfer_operation", "operation": "XTRCT",
            "destination_register": f"R{n}", "source_register": f"R{m}",
        })
    elif (word & 0xF00F) == 0x200E:
        transforms.append({
            "pc": pc, "kind": "system_register_write", "register": "MACL",
            "operation": "MULU.W", "source_registers": [f"R{n}", f"R{m}"],
            "source_values": [nxt.get(n), nxt.get(m)],
        })
    elif (word & 0xF00F) == 0x3000:
        transforms.append({
            "pc": pc, "kind": "condition_code_operation", "operation": "CMP/EQ",
            "source_registers": [f"R{n}", f"R{m}"], "t_flag_modelled": False,
        })
    elif (word & 0xF0FF) in (0x4008, 0x4018, 0x4028):
        shift_bits = {0x4008: 2, 0x4018: 8, 0x4028: 16}[word & 0xF0FF]
        if nxt.get(n) is not None:
            nxt[n] = (nxt[n] << shift_bits) & 0xFFFFFFFF
        transforms.append({"pc": pc, "kind": "shift", "register": f"R{n}", "bits": shift_bits})
    elif (word & 0xF0FF) in (0x4009, 0x4019, 0x4029):
        shift_bits = {0x4009: 2, 0x4019: 8, 0x4029: 16}[word & 0xF0FF]
        if nxt.get(n) is not None:
            nxt[n] = (nxt[n] & 0xFFFFFFFF) >> shift_bits
        transforms.append({"pc": pc, "kind": "shift", "register": f"R{n}", "bits": -shift_bits})
    elif (word & 0xF0FF) in (0x401E, 0x402E):
        control_register = "GBR" if (word & 0xF0FF) == 0x401E else "VBR"
        transforms.append({
            "pc": pc,
            "kind": "system_register_write",
            "register": control_register,
            "source": f"R{n}",
            "source_value": nxt.get(n),
        })
    elif (word & 0xFF00) == 0xC800:
        # TST #imm,R0 changes T only; T is intentionally not tracked.
        transforms.append({
            "pc": pc, "kind": "condition_code_operation",
            "operation": "TST #imm,R0", "source_registers": ["R0"],
            "immediate": word & 0xFF, "t_flag_modelled": False,
        })
    elif (word & 0xFF00) in (0xC900, 0xCA00, 0xCB00):
        # AND/OR #imm,R0 update R0 using a zero-extended 8-bit immediate.
        immediate = word & 0xFF
        if nxt.get(0) is not None:
            nxt[0] = ((nxt[0] & immediate) if (word & 0xFF00) == 0xC900 else ((nxt[0] ^ immediate) if (word & 0xFF00) == 0xCA00 else (nxt[0] | immediate))) & 0xFFFFFFFF
        transforms.append({
            "pc": pc, "kind": "logic_immediate_operation",
            "operation": "AND #imm,R0" if (word & 0xFF00) == 0xC900 else ("XOR #imm,R0" if (word & 0xFF00) == 0xCA00 else "OR #imm,R0"),
            "register": "R0", "immediate": immediate,
        })
    elif (word & 0xFF00) in (0xCC00, 0xCD00, 0xCE00, 0xCF00):
        # TST.B/AND.B/XOR.B/OR.B #imm,@(R0,GBR); GBR and RAM remain unresolved.
        op_names = {0xCC00: "TST.B", 0xCD00: "AND.B", 0xCE00: "XOR.B", 0xCF00: "OR.B"}
        transforms.append({
            "pc": pc, "kind": "gbr_indexed_memory_operation",
            "operation": op_names[word & 0xFF00],
            "address_resolved": False, "memory_value_modelled": False,
            "t_flag_modelled": False if (word & 0xFF00) != 0xCC00 else False,
            "immediate": word & 0xFF,
        })
    elif (word & 0xF00F) == 0x2008:
        transforms.append({
            "pc": pc, "kind": "condition_code_operation", "operation": "TST",
            "source_registers": [f"R{n}", f"R{m}"], "t_flag_modelled": False,
        })
    elif fields.top == 0x3 and (word & 0xF) in (0x2, 0x3, 0x6, 0x7):
        compare_names = {0x2: "CMP/HS", 0x3: "CMP/GE", 0x6: "CMP/HI", 0x7: "CMP/GT"}
        transforms.append({
            "pc": pc, "kind": "condition_code_operation", "operation": compare_names[word & 0xF],
            "source_registers": [f"R{n}", f"R{m}"], "t_flag_modelled": False,
        })
    elif (word & 0xF0FF) in (0x4017, 0x4027, 0x4006, 0x4016, 0x4026):
        system_register = {
            0x4017: "GBR", 0x4027: "VBR", 0x4006: "MACH",
            0x4016: "MACL", 0x4026: "PR",
        }[word & 0xF0FF]
        # This encoding carries the source/base register in the high nibble (fields.n).
        if nxt.get(n) is not None:
            nxt[n] = (nxt[n] + 4) & 0xFFFFFFFF
        transforms.append({
            "pc": pc, "kind": "postincrement_system_register_load",
            "base_register": f"R{n}", "delta": 4,
            "system_register": system_register, "memory_value_modelled": False,
        })
    elif (word & 0xFF00) in (0x8400, 0x8500):
        nxt[0] = None
        nxt_org[0] = f"indexed_read@0x{pc:05X}"
        transforms.append({"pc": pc, "kind": "index", "register": "R0", "base": f"R{m}", "disp": word & 0xF})
    elif (word & 0xF0FF) == 0x0023:
        nxt[n] = None
        nxt_org[n] = "unknown"
    return nxt, nxt_org


def build_bounded_cfg(
    rom: bytes,
    entry_pc: int,
    *,
    helper_effects_by_ea: Optional[Mapping[int, Mapping[str, object]]] = None,
    indirect_call_targets_by_pc: Optional[Mapping[int, Mapping[str, object]]] = None,
    indirect_jump_targets_by_pc: Optional[Mapping[int, Mapping[str, object]]] = None,
    initial_registers: Optional[Mapping[int, Optional[int]]] = None,
    max_blocks: int = 32,
    max_instructions_per_block: int = 64,
    default_evidence_ref: str = "ev:cfg-decode",
    continue_after_unknown_callee: bool = False,
) -> dict:
    """Build a bounded, CPU-neutral SH-2 CFG starting from ``entry_pc``.

    Uses only ``decode_instruction``, ``instruction_support``, ``classify_delay_slot``,
    ``resolve_pc_relative_pool`` / ``pool_reference_status``, and neutral branch/call
    helpers in this module. Never guesses unsupported opcodes, delay-slot OOB cases,
    unknown callee side-effects, or loop fixpoints. When the optional
    continue-after-unknown-callee policy is enabled, an unresolved return is
    explored only as an explicitly unresolved path with all GPR and GBR state
    invalidated. An indirect jump is traversed only when its register value is a
    proven literal-pool load or a pinned listing target is supplied; registers are
    carried through unchanged and any register/pinned disagreement stays
    unresolved as a boundary.
    """
    helper_map = dict(helper_effects_by_ea or {})
    indirect_target_map = {
        int(pc): dict(target)
        for pc, target in (indirect_call_targets_by_pc or {}).items()
    }
    indirect_jump_target_map = {
        int(pc): dict(target)
        for pc, target in (indirect_jump_targets_by_pc or {}).items()
    }
    init_regs: Dict[int, Optional[int]] = {i: None for i in range(16)}
    if initial_registers:
        for k, v in initial_registers.items():
            init_regs[int(k)] = v
    init_orig: Dict[int, str] = {
        i: (f"init=0x{init_regs[i]:08X}" if init_regs[i] is not None else "unknown")
        for i in range(16)
    }

    blocks_by_id: Dict[str, dict] = {}
    edges: list = []
    edge_seq = 0
    unknown_transitions: list = []
    unsupported_transitions: list = []
    pool_events: list = []
    transforms: list = []
    boundaries: list = []
    incoming_by_pc: Dict[int, list] = {}
    back_edge_targets: set[int] = set()
    state_seq = 0

    def _next_edge_id(prefix: str) -> str:
        nonlocal edge_seq
        edge_seq += 1
        return f"cfg-e{edge_seq:03d}-{prefix}"

    def _next_state_id() -> str:
        nonlocal state_seq
        state_seq += 1
        return f"state-{state_seq:03d}"

    # Deterministic DFS worklist carrying ancestor PCs for back-edge detection.
    queue = [(entry_pc, init_regs, init_orig, True, None, None, frozenset(), [], False)]
    visited_states: Dict[int, list] = {}

    while queue and len(blocks_by_id) < max_blocks:
        start_pc, regs_in, orig_in, gbr_valid, in_edge_id, pred_block_id, ancestors, memory_history, path_unresolved = queue.pop(0)
        if in_edge_id is not None:
            incoming_by_pc.setdefault(start_pc, []).append({
                "state_id": _next_state_id(),
                "incoming_edge_id": in_edge_id,
                "registers": dict(regs_in),
                "origins": dict(orig_in),
                "gbr_preserved": gbr_valid,
                "memory_events": [dict(event) for event in memory_history],
                "path_unresolved": path_unresolved,
            })
        if start_pc in visited_states:
            # Already decoded from this block entry; keep incoming alternative only.
            if pred_block_id and f"blk-{start_pc:05X}" in blocks_by_id:
                preds = blocks_by_id[f"blk-{start_pc:05X}"]["predecessors"]
                if pred_block_id not in preds:
                    preds.append(pred_block_id)
            continue
        visited_states[start_pc] = [dict(regs_in)]

        block_id = f"blk-{start_pc:05X}"
        insns: list = []
        regs = dict(regs_in)
        orig = dict(orig_in)
        pc = start_pc
        exit_kind = "unknown"
        outgoing_specs = []
        block_memory_events = []
        block_resolution_status = "resolved"
        self_predecessors: list = []

        for _ in range(max_instructions_per_block):
            if pc < 0 or pc + 2 > len(rom):
                unknown_transitions.append({
                    "at_pc": pc,
                    "word_hex": None,
                    "reason": "pc_out_of_bounds",
                    "required_evidence": f"Decoded ROM bytes covering 0x{max(0, pc):05X}",
                    "status": "unresolved",
                })
                exit_kind = "unknown"
                break

            word = u16(rom, pc)
            sup = instruction_support(word)
            role = classify_control_flow(word)
            insns.append({
                "pc": pc,
                "word_hex": sup["word_hex"],
                "decode_status": sup["status"],
                "fields": sup["fields"],
                "delay_slot_of_pc": None,
            })

            if sup["status"] != "supported":
                unsupported_transitions.append({
                    "at_pc": pc,
                    "word_hex": sup["word_hex"],
                    "reason": sup["reason"],
                    "required_evidence": f"SH705x processor-backend support for opcode {sup['word_hex']} at 0x{pc:05X}",
                    "status": "unresolved",
                })
                boundaries.append({
                    "boundary_id": f"unsupported-instruction-0x{pc:05X}",
                    "at_node": None,
                    "reason": sup["reason"],
                    "required_evidence": f"Modelled SH-2 opcode support for {sup['word_hex']} at 0x{pc:05X}",
                    "status": "unresolved",
                })
                exit_kind = "unsupported"
                pc += 2
                break

            if role == "linear":
                memory_step = _memory_access_step(pc, word, regs, orig)
                if memory_step is not None:
                    regs, orig, memory_event = memory_step
                    block_memory_events.append(memory_event)
                    if (word & 0xFF00) in (0x8400, 0x8500):
                        transforms.append({
                            "pc": pc, "kind": "index", "register": "R0",
                            "base": f"R{(word >> 4) & 0xF}", "disp": word & 0xF,
                        })
                else:
                    regs, orig = _step_simple_state(rom, pc, word, regs, orig, transforms, pool_events)
                pc += 2
                continue

            # Control-flow boundary instruction reached.
            pc += 2
            if role == "conditional_branch":
                tgt = branch_target(pc - 2, word)
                fall = pc
                cond_node = f"cond-{pc - 2:05x}"
                boundaries.append({
                    "boundary_id": f"conditional-condition-unknown-0x{pc - 2:05X}",
                    "at_node": None,
                    "reason": "Conditional branch predicate (T-bit) is not bound to pinned runtime/target evidence.",
                    "required_evidence": f"Pinned condition proof for conditional branch at 0x{pc - 2:05X}",
                    "status": "unresolved",
                })
                path_memory_events = memory_history + [dict(event) for event in block_memory_events]
                outgoing_specs.append(("conditional_true", tgt, regs, orig, gbr_valid, "heuristic", "low", cond_node, "conditional_branch_taken", path_memory_events))
                outgoing_specs.append(("conditional_false", fall, regs, orig, gbr_valid, "heuristic", "low", cond_node, "conditional_branch_fallthrough", path_memory_events))
                exit_kind = "conditional"
                break

            # Delayed control-flow instruction: classify delay slot strictly via classify_delay_slot().
            slot = classify_delay_slot(rom, pc - 2, role)
            if slot["status"] != "present":
                unknown_transitions.append({
                    "at_pc": slot["pc"],
                    "word_hex": None,
                    "reason": slot["reason"],
                    "required_evidence": f"In-bounds delay slot instruction at 0x{slot['pc']:05X}",
                    "status": "unresolved",
                })
                boundaries.append({
                    "boundary_id": slot["reason"].replace("_", "-"),
                    "at_node": None,
                    "reason": slot["reason"],
                    "required_evidence": f"In-bounds delay slot at 0x{slot['pc']:05X}",
                    "status": "unresolved",
                })
                exit_kind = "unknown"
                break

            if slot["instruction_status"] != "supported":
                unsupported_transitions.append({
                    "at_pc": slot["pc"],
                    "word_hex": slot["word_hex"],
                    "reason": "instruction_family_not_modelled_by_sh705x_backend",
                    "required_evidence": f"SH705x processor-backend support for delay-slot opcode {slot['word_hex']} at 0x{slot['pc']:05X}",
                    "status": "unresolved",
                })
                boundaries.append({
                    "boundary_id": f"unsupported-instruction-0x{slot['pc']:05X}",
                    "at_node": None,
                    "reason": "instruction_family_not_modelled_by_sh705x_backend",
                    "required_evidence": f"Modelled SH-2 opcode support for delay-slot {slot['word_hex']}",
                    "status": "unresolved",
                })
                exit_kind = "unsupported"
                break

            # Materialize distinct delay-slot single-instruction block and delay_slot edge.
            slot_pc = slot["pc"]
            slot_word = slot["word"]
            slot_block_id = f"slot-{slot_pc:05X}"
            slot_memory_step = _memory_access_step(slot_pc, slot_word, regs, orig)
            slot_memory_events = [dict(event) for event in block_memory_events]
            if slot_memory_step is not None:
                slot_regs, slot_orig, slot_memory_event = slot_memory_step
                slot_memory_events.append(slot_memory_event)
            else:
                slot_regs, slot_orig = _step_simple_state(rom, slot_pc, slot_word, regs, orig, transforms, pool_events)
            path_memory_events = memory_history + slot_memory_events
            blocks_by_id[slot_block_id] = {
                "block_id": slot_block_id,
                "start_pc": slot_pc,
                "end_pc_exclusive": slot_pc + 2,
                "instructions": [{
                    "pc": slot_pc,
                    "word_hex": slot["word_hex"],
                    "decode_status": slot["instruction_status"],
                    "fields": slot["fields"],
                    "delay_slot_of_pc": pc - 2,
                }],
                "predecessors": [block_id],
                "successors": [],
                "exit_kind": "return" if role in ("rts", "rte") else ("call" if role in ("bsr", "indirect_jsr") else ("conditional" if role == "conditional_branch_delayed" else "unconditional")),
                "evidence_refs": [default_evidence_ref],
                "resolution_status": "resolved",
            }
            slot_edge_id = _next_edge_id("slot")
            edges.append({
                "edge_id": slot_edge_id,
                "from_block": block_id,
                "to_block": slot_block_id,
                "kind": "delay_slot",
                "basis": "derived",
                "confidence": "high",
                "relation": f"delay_slot_of_0x{pc - 2:05X}",
                "evidence_refs": [default_evidence_ref],
            })

            branch_pc = pc - 2
            fall_pc = pc + 2
            if role == "conditional_branch_delayed":
                tgt = branch_target(branch_pc, word)
                cond_node = f"cond-{branch_pc:05x}"
                boundaries.append({
                    "boundary_id": f"conditional-condition-unknown-0x{branch_pc:05X}",
                    "at_node": None,
                    "reason": "Conditional branch predicate (T-bit) is not bound to pinned runtime/target evidence.",
                    "required_evidence": f"Pinned condition proof for delayed branch at 0x{branch_pc:05X}",
                    "status": "unresolved",
                })
                # Outgoing edges from slot_block_id (effects already applied on slot edge!)
                for ekind, next_pc, rel in (
                    ("conditional_true", tgt, "conditional_branch_taken"),
                    ("conditional_false", fall_pc, "conditional_branch_fallthrough"),
                ):
                    e_id = _next_edge_id(ekind)
                    next_blk_id = f"blk-{next_pc:05X}"
                    is_back = next_pc in ancestors or next_pc <= branch_pc
                    edge_rec = {
                        "edge_id": e_id,
                        "from_block": slot_block_id,
                        "to_block": next_blk_id,
                        "kind": ekind,
                        "basis": "heuristic",
                        "confidence": "low",
                        "relation": rel,
                        "branch_condition_node": cond_node,
                        "evidence_refs": [default_evidence_ref],
                    }
                    if is_back:
                        edge_rec["is_back_edge"] = True
                        back_edge_targets.add(next_pc)
                        boundaries.append({
                            "boundary_id": f"loop-state-not-stable-0x{branch_pc:05X}",
                            "at_node": None,
                            "reason": "Back-edge loop detected; CFG does not claim a loop fixpoint.",
                            "required_evidence": f"Explicit loop invariant/fixpoint analysis for back-edge to 0x{next_pc:05X}",
                            "status": "unresolved",
                        })
                    edges.append(edge_rec)
                    blocks_by_id[slot_block_id]["successors"].append(next_blk_id)
                    if is_back and (next_blk_id == block_id or next_blk_id in blocks_by_id):
                        if next_blk_id == block_id:
                            block_resolution_status = "unresolved"
                            self_predecessors.append(slot_block_id)
                        else:
                            blocks_by_id[next_blk_id]["resolution_status"] = "unresolved"
                            if slot_block_id not in blocks_by_id[next_blk_id]["predecessors"]:
                                blocks_by_id[next_blk_id]["predecessors"].append(slot_block_id)
                        incoming_by_pc.setdefault(next_pc, []).append({
                            "state_id": _next_state_id(),
                            "incoming_edge_id": e_id,
                            "registers": dict(slot_regs),
                            "origins": dict(slot_orig),
                            "gbr_preserved": gbr_valid,
                            "is_back_edge": True,
                            "path_unresolved": path_unresolved,
                            "memory_events": [dict(event) for event in path_memory_events],
                        })
                    else:
                        queue.append((next_pc, slot_regs, slot_orig, gbr_valid, e_id, slot_block_id, ancestors | {start_pc, slot_pc}, path_memory_events, path_unresolved))
                exit_kind = "conditional"
                break

            if role == "bra":
                tgt = branch_target(branch_pc, word)
                e_id = _next_edge_id("bra")
                next_blk_id = f"blk-{tgt:05X}"
                is_back = tgt in ancestors or tgt <= branch_pc
                edge_rec = {
                    "edge_id": e_id,
                    "from_block": slot_block_id,
                    "to_block": next_blk_id,
                    "kind": "unconditional",
                    "basis": "heuristic" if is_back else "derived",
                    "confidence": "low" if is_back else "high",
                    "relation": "back_edge" if is_back else "unconditional_branch",
                    "evidence_refs": [default_evidence_ref],
                }
                if is_back:
                    edge_rec["is_back_edge"] = True
                    back_edge_targets.add(tgt)
                    boundaries.append({
                        "boundary_id": f"loop-state-not-stable-0x{branch_pc:05X}",
                        "at_node": None,
                        "reason": "Back-edge loop detected; CFG does not claim a loop fixpoint.",
                        "required_evidence": f"Explicit loop invariant/fixpoint analysis for back-edge to 0x{tgt:05X}",
                        "status": "unresolved",
                    })
                edges.append(edge_rec)
                blocks_by_id[slot_block_id]["successors"].append(next_blk_id)
                if is_back and (next_blk_id == block_id or next_blk_id in blocks_by_id):
                    if next_blk_id == block_id:
                        block_resolution_status = "unresolved"
                        self_predecessors.append(slot_block_id)
                    else:
                        blocks_by_id[next_blk_id]["resolution_status"] = "unresolved"
                        if slot_block_id not in blocks_by_id[next_blk_id]["predecessors"]:
                            blocks_by_id[next_blk_id]["predecessors"].append(slot_block_id)
                    incoming_by_pc.setdefault(tgt, []).append({
                        "state_id": _next_state_id(),
                        "incoming_edge_id": e_id,
                        "registers": dict(slot_regs),
                        "origins": dict(slot_orig),
                        "gbr_preserved": gbr_valid,
                        "is_back_edge": True,
                        "path_unresolved": path_unresolved,
                        "memory_events": [dict(event) for event in path_memory_events],
                    })
                else:
                    queue.append((tgt, slot_regs, slot_orig, gbr_valid, e_id, slot_block_id, ancestors | {start_pc, slot_pc}, path_memory_events, path_unresolved))
                exit_kind = "unconditional"
                break

            if role in ("bsr", "indirect_jsr"):
                target_evidence_refs: list[str] = []
                target_resolution_basis = "register_or_direct_branch_state"
                target_resolution_caller = ""
                if role == "bsr":
                    callee_ea = bsr_target(branch_pc, word)
                else:
                    treg = decode_instruction(word).n
                    callee_ea = slot_regs.get(treg)
                    pinned_target = indirect_target_map.get(branch_pc)
                    if pinned_target is not None:
                        pinned_ea_raw = pinned_target.get("target_ea")
                        if pinned_ea_raw is None:
                            raise ValueError(
                                f"indirect call target at 0x{branch_pc:X} lacks target_ea"
                            )
                        pinned_ea = int(pinned_ea_raw)
                        pinned_refs = [
                            str(ref) for ref in pinned_target.get("evidence_refs", ())
                            if str(ref)
                        ]
                        target_resolution_caller = str(
                            pinned_target.get("caller_function") or ""
                        )
                        target_resolution_basis = str(
                            pinned_target.get("target_basis")
                            or "pinned_listing_control_flow"
                        )
                        if callee_ea is None:
                            callee_ea = pinned_ea
                            target_evidence_refs = pinned_refs
                        elif int(callee_ea) == pinned_ea:
                            target_evidence_refs = pinned_refs
                        else:
                            unknown_transitions.append({
                                "at_pc": branch_pc,
                                "word_hex": sup["word_hex"],
                                "reason": f"indirect-call-target-conflict-0x{branch_pc:05X}",
                                "required_evidence": (
                                    f"Reconcile register target 0x{int(callee_ea):05X} with "
                                    f"pinned listing target 0x{pinned_ea:05X}"
                                ),
                                "status": "unresolved",
                            })
                            boundaries.append({
                                "boundary_id": f"indirect-call-target-conflict-0x{branch_pc:05X}",
                                "at_node": None,
                                "reason": (
                                    f"Register-derived indirect target 0x{int(callee_ea):05X} "
                                    f"conflicts with pinned listing target 0x{pinned_ea:05X}."
                                ),
                                "required_evidence": "Reconcile the exact indirect call target",
                                "status": "unresolved",
                                "evidence_refs": pinned_refs,
                            })
                            callee_ea = None
                if callee_ea is None:
                    unknown_transitions.append({
                        "at_pc": branch_pc,
                        "word_hex": sup["word_hex"],
                        "reason": f"unknown-callee-effects-0x{branch_pc:05X}",
                        "required_evidence": f"Resolved target EA for indirect call at 0x{branch_pc:05X}",
                        "status": "unresolved",
                    })
                    boundaries.append({
                        "boundary_id": f"unknown-callee-effects-0x{branch_pc:05X}",
                        "at_node": None,
                        "reason": "Indirect callee EA unresolved; register, pointer, taint and GBR state invalidated.",
                        "required_evidence": f"Resolved target EA and proven register-effect summary for call at 0x{branch_pc:05X}",
                        "status": "unresolved",
                    })
                    if continue_after_unknown_callee:
                        post_regs = {reg: None for reg in range(16)}
                        post_orig = {
                            reg: f"clobbered_by_unresolved_indirect_call_0x{branch_pc:05X}"
                            for reg in range(16)
                        }
                        ret_edge_id = _next_edge_id("return_unresolved")
                        edges.append({
                            "edge_id": ret_edge_id,
                            "from_block": slot_block_id,
                            "to_block": f"blk-{fall_pc:05X}",
                            "kind": "unknown",
                            "basis": "unresolved",
                            "confidence": "unknown",
                            "relation": f"unknown_indirect_callee_effects_0x{branch_pc:05X}",
                            "evidence_refs": [],
                        })
                        queue.append((
                            fall_pc, post_regs, post_orig, False, ret_edge_id,
                            slot_block_id, ancestors | {start_pc, slot_pc},
                            path_memory_events, True,
                        ))
                        exit_kind = "call"
                    else:
                        exit_kind = "unknown"
                    break

                callee_node = f"helper-{callee_ea:05X}"
                call_edge_id = _next_edge_id("call")
                call_edge = {
                    "edge_id": call_edge_id,
                    "from_block": slot_block_id,
                    "to_block": callee_node,
                    "kind": "call",
                    "basis": (
                        "pinned_listing_control_flow"
                        if target_evidence_refs else "derived"
                    ),
                    "confidence": "high",
                    "relation": f"calls_sub_{callee_ea:05X}",
                    "call_pc": branch_pc,
                    "helper_ea": callee_ea,
                    "helper_symbol": f"sub_{callee_ea:05X}",
                    "evidence_refs": sorted(set(
                        [default_evidence_ref] + target_evidence_refs
                    )),
                }
                if target_evidence_refs:
                    call_edge["target_resolution_basis"] = target_resolution_basis
                    if target_resolution_caller:
                        call_edge["target_resolution_caller"] = target_resolution_caller
                edges.append(call_edge)
                blocks_by_id[slot_block_id]["successors"].append(callee_node)

                effect = helper_map.get(callee_ea)
                if effect and effect.get("register_effects_proven"):
                    post_regs = dict(slot_regs)
                    post_orig = dict(slot_orig)
                    for r_idx in effect.get("clobbered_registers", ()):
                        post_regs[r_idx] = None
                        post_orig[r_idx] = f"clobbered_by_0x{callee_ea:05X}"
                    if effect.get("return_register") is not None:
                        ret_r = int(effect["return_register"])
                        post_regs[ret_r] = None
                        post_orig[ret_r] = f"lookup_return_0x{callee_ea:05X}@0x{branch_pc:05X}"
                    next_gbr = bool(gbr_valid and effect.get("preserves_gbr", False))
                    memory_status = effect.get("memory_effects_status")
                    memory_effects = effect.get("memory_effects") or {}
                    memory_writes = list(memory_effects.get("writes", ()))
                    possible_memory_writes = []
                    for write in memory_writes:
                        condition = str(write.get("condition", ""))
                        if condition == "R0 == 0" and slot_regs.get(0) is not None and (slot_regs[0] & 0xFFFFFFFF) != 0:
                            continue
                        possible_memory_writes.append(write)
                    memory_status_for_call = memory_status
                    if memory_status == "partial_known_conditional_write" and memory_writes and not possible_memory_writes:
                        memory_status_for_call = "no_write_on_this_path"
                    ret_edge_id = _next_edge_id("return")
                    ret_blk_id = f"blk-{fall_pc:05X}"
                    edges.append({
                        "edge_id": ret_edge_id,
                        "from_block": callee_node,
                        "to_block": ret_blk_id,
                        "kind": "return",
                        "basis": "derived",
                        "confidence": "medium",
                        "relation": f"returns_from_sub_{callee_ea:05X}",
                        "helper_effect_id": effect.get("effect_id"),
                        "memory_effects_status": memory_status,
                        "memory_effects_status_for_call": memory_status_for_call,
                        "memory_effects": memory_effects,
                        "evidence_refs": sorted(set(
                            [default_evidence_ref]
                            + list(effect.get("evidence_refs", ()))
                            + target_evidence_refs
                        )),
                    })
                    if (
                        memory_status
                        and memory_status not in ("proven_no_writes", "proven_no_persistent_writes", "no_write_on_this_path")
                        and (not memory_writes or possible_memory_writes)
                    ):
                        boundaries.append({
                            "boundary_id": f"helper-memory-effects-unresolved-0x{branch_pc:05X}",
                            "at_node": None,
                            "reason": (
                                f"sub_{callee_ea:05X} register effects are proven, but memory effects "
                                f"remain {memory_status}: {effect.get('memory_effects')}"
                            ),
                            "required_evidence": "path-conditioned helper memory-effect integration",
                            "status": "unresolved",
                            "evidence_refs": list(effect.get("evidence_refs", ())),
                        })
                    queue.append((fall_pc, post_regs, post_orig, next_gbr, ret_edge_id, slot_block_id, ancestors | {start_pc, slot_pc}, path_memory_events, path_unresolved))
                else:
                    # R-HELP-03: unknown callee invalidates all registers/pointer/taint/GBR & terminates.
                    unknown_transitions.append({
                        "at_pc": branch_pc,
                        "word_hex": sup["word_hex"],
                        "reason": f"unknown-callee-effects-0x{branch_pc:05X}",
                        "required_evidence": f"Proven register-effect summary for sub_{callee_ea:05X}",
                        "status": "unresolved",
                    })
                    boundaries.append({
                        "boundary_id": f"unknown-callee-effects-0x{branch_pc:05X}",
                        "at_node": None,
                        "reason": f"Callee sub_{callee_ea:05X} lacks proven register-effect summary; register, pointer, taint, RAM and GBR state are unresolved.",
                        "required_evidence": f"Proven register-effect summary for sub_{callee_ea:05X}",
                        "status": "unresolved",
                    })
                    ret_edge_id = _next_edge_id("return_unresolved")
                    edges.append({
                        "edge_id": ret_edge_id,
                        "from_block": callee_node,
                        "to_block": f"blk-{fall_pc:05X}",
                        "kind": "unknown",
                        "basis": "unresolved",
                        "confidence": "unknown",
                        "relation": f"unknown_callee_effects_0x{callee_ea:05X}",
                        "evidence_refs": [],
                    })
                    if continue_after_unknown_callee:
                        post_regs = {reg: None for reg in range(16)}
                        post_orig = {
                            reg: f"clobbered_by_unknown_callee_0x{callee_ea:05X}"
                            for reg in range(16)
                        }
                        queue.append((
                            fall_pc, post_regs, post_orig, False, ret_edge_id,
                            slot_block_id, ancestors | {start_pc, slot_pc},
                            path_memory_events, True,
                        ))
                exit_kind = "call"
                break

            if role == "indirect_jmp":
                treg = decode_instruction(word).n
                register_target = slot_regs.get(treg)
                pinned_target = indirect_jump_target_map.get(branch_pc)
                pinned_ea: Optional[int] = None
                pinned_refs: list[str] = []
                pinned_caller = ""
                pinned_basis = ""
                if pinned_target is not None:
                    pinned_ea_raw = pinned_target.get("target_ea")
                    if pinned_ea_raw is None:
                        raise ValueError(
                            f"indirect jump target at 0x{branch_pc:X} lacks target_ea"
                        )
                    pinned_ea = int(pinned_ea_raw)
                    pinned_refs = [
                        str(ref) for ref in pinned_target.get("evidence_refs", ())
                        if str(ref)
                    ]
                    pinned_caller = str(
                        pinned_target.get("caller_function") or ""
                    )
                    pinned_basis = str(
                        pinned_target.get("target_basis")
                        or "pinned_listing_control_flow"
                    )
                jump_target: Optional[int] = (
                    int(register_target) if register_target is not None else None
                )
                if (
                    jump_target is not None
                    and pinned_ea is not None
                    and jump_target != pinned_ea
                ):
                    unknown_transitions.append({
                        "at_pc": branch_pc,
                        "word_hex": sup["word_hex"],
                        "reason": f"indirect-jump-target-conflict-0x{branch_pc:05X}",
                        "required_evidence": (
                            f"Reconcile register target 0x{jump_target:05X} with "
                            f"pinned listing target 0x{pinned_ea:05X}"
                        ),
                        "status": "unresolved",
                    })
                    boundaries.append({
                        "boundary_id": (
                            f"indirect-jump-target-conflict-0x{branch_pc:05X}"
                        ),
                        "at_node": None,
                        "reason": (
                            f"Register-derived indirect jump target "
                            f"0x{jump_target:05X} conflicts with pinned listing "
                            f"target 0x{pinned_ea:05X}."
                        ),
                        "required_evidence": (
                            "Reconcile the exact indirect jump target"
                        ),
                        "status": "unresolved",
                        "evidence_refs": pinned_refs,
                    })
                    jump_target = None
                elif jump_target is None and pinned_ea is not None:
                    jump_target = pinned_ea
                region = None
                if pinned_target is not None and pinned_target.get("function_region"):
                    try:
                        region = (
                            int(pinned_target["function_region"][0]),
                            int(pinned_target["function_region"][1]),
                        )
                    except (TypeError, ValueError, IndexError, KeyError):
                        region = None
                if (
                    jump_target is not None
                    and region is not None
                    and not (region[0] <= jump_target < region[1])
                ):
                    unknown_transitions.append({
                        "at_pc": branch_pc,
                        "word_hex": sup["word_hex"],
                        "reason": (
                            f"indirect-jump-target-out-of-region-0x{branch_pc:05X}"
                        ),
                        "required_evidence": (
                            f"Indirect jump target inside bounded function region "
                            f"[0x{region[0]:05X},0x{region[1]:05X})"
                        ),
                        "status": "unresolved",
                    })
                    boundaries.append({
                        "boundary_id": (
                            f"indirect-jump-target-out-of-region-0x{branch_pc:05X}"
                        ),
                        "at_node": None,
                        "reason": (
                            f"Target 0x{jump_target:05X} is outside the bounded "
                            f"function region [0x{region[0]:05X},0x{region[1]:05X})."
                        ),
                        "required_evidence": (
                            "Target inside the bounded function region"
                        ),
                        "status": "unresolved",
                        "evidence_refs": pinned_refs,
                    })
                    jump_target = None
                if (
                    jump_target is not None
                    and instruction_support(u16(rom, jump_target))["status"]
                    != "supported"
                ):
                    unknown_transitions.append({
                        "at_pc": branch_pc,
                        "word_hex": sup["word_hex"],
                        "reason": (
                            f"indirect-jump-target-unsupported-0x{branch_pc:05X}"
                        ),
                        "required_evidence": (
                            f"Modelled instruction at indirect jump target "
                            f"0x{jump_target:05X}"
                        ),
                        "status": "unresolved",
                    })
                    boundaries.append({
                        "boundary_id": (
                            f"indirect-jump-target-unsupported-0x{branch_pc:05X}"
                        ),
                        "at_node": None,
                        "reason": (
                            "Indirect jump target does not decode to a supported "
                            "SH705x instruction."
                        ),
                        "required_evidence": "Modelled target instruction",
                        "status": "unresolved",
                        "evidence_refs": pinned_refs,
                    })
                    jump_target = None
                if jump_target is not None and (
                    jump_target < 0
                    or jump_target % 2 != 0
                    or jump_target + 2 > len(rom)
                ):
                    unknown_transitions.append({
                        "at_pc": branch_pc,
                        "word_hex": sup["word_hex"],
                        "reason": (
                            f"indirect-jump-target-out-of-range-0x{branch_pc:05X}"
                        ),
                        "required_evidence": (
                            "In-bounds instruction-aligned indirect jump target "
                            f"at 0x{branch_pc:05X}"
                        ),
                        "status": "unresolved",
                    })
                    boundaries.append({
                        "boundary_id": (
                            f"indirect-jump-target-out-of-range-0x{branch_pc:05X}"
                        ),
                        "at_node": None,
                        "reason": (
                            "Proven indirect jump target is not an in-bounds "
                            "instruction address."
                        ),
                        "required_evidence": (
                            "In-bounds instruction-aligned indirect jump target"
                        ),
                        "status": "unresolved",
                        "evidence_refs": pinned_refs,
                    })
                    jump_target = None
                if jump_target is None:
                    unknown_transitions.append({
                        "at_pc": branch_pc,
                        "word_hex": sup["word_hex"],
                        "reason": f"indirect-jump-unresolved-0x{branch_pc:05X}",
                        "required_evidence": (
                            f"Pinned jump-target proof at 0x{branch_pc:05X}"
                        ),
                        "status": "unresolved",
                    })
                    exit_kind = "unknown"
                    break
                jump_basis = (
                    "pinned_listing_control_flow"
                    if pinned_ea is not None
                    else "derived"
                )
                j_id = _next_edge_id("indirect_jump")
                next_blk_id = f"blk-{jump_target:05X}"
                is_back = jump_target in ancestors or jump_target <= branch_pc
                edge_rec = {
                    "edge_id": j_id,
                    "from_block": slot_block_id,
                    "to_block": next_blk_id,
                    "kind": "unconditional",
                    "basis": jump_basis,
                    "confidence": "high",
                    "relation": "indirect_jump",
                    "evidence_refs": list(pinned_refs) or [default_evidence_ref],
                    "target_resolution_caller": pinned_caller,
                    "target_resolution_basis": pinned_basis or jump_basis,
                    "target_evidence_class": (
                        pinned_target.get("evidence_class")
                        if pinned_target is not None else None
                    ),
                    "target_evidence_source": (
                        pinned_target.get("evidence_source")
                        if pinned_target is not None else None
                    ),
                    "transfer_register": f"R{treg}",
                    "literal_pool_ea": (
                        pinned_target.get("literal_pool_ea")
                        if pinned_target is not None else None
                    ),
                    "literal_value": (
                        pinned_target.get("literal_value")
                        if pinned_target is not None else None
                    ),
                }
                if is_back:
                    edge_rec["is_back_edge"] = True
                    back_edge_targets.add(jump_target)
                    boundaries.append({
                        "boundary_id": (
                            f"loop-state-not-stable-0x{branch_pc:05X}"
                        ),
                        "at_node": None,
                        "reason": (
                            "Back-edge loop detected; CFG does not claim a loop "
                            "fixpoint."
                        ),
                        "required_evidence": (
                            "Explicit loop invariant/fixpoint analysis for "
                            f"back-edge to 0x{jump_target:05X}"
                        ),
                        "status": "unresolved",
                    })
                edges.append(edge_rec)
                blocks_by_id[slot_block_id]["successors"].append(next_blk_id)
                if is_back and (
                    next_blk_id == block_id or next_blk_id in blocks_by_id
                ):
                    if next_blk_id == block_id:
                        block_resolution_status = "unresolved"
                        self_predecessors.append(slot_block_id)
                    else:
                        blocks_by_id[next_blk_id]["resolution_status"] = "unresolved"
                        if slot_block_id not in blocks_by_id[next_blk_id]["predecessors"]:
                            blocks_by_id[next_blk_id]["predecessors"].append(
                                slot_block_id
                            )
                    incoming_by_pc.setdefault(jump_target, []).append({
                        "state_id": _next_state_id(),
                        "incoming_edge_id": j_id,
                        "registers": dict(slot_regs),
                        "origins": dict(slot_orig),
                        "gbr_preserved": gbr_valid,
                        "is_back_edge": True,
                        "path_unresolved": path_unresolved,
                        "memory_events": [
                            dict(event) for event in path_memory_events
                        ],
                    })
                else:
                    queue.append((
                        jump_target, slot_regs, slot_orig, gbr_valid, j_id,
                        slot_block_id,
                        ancestors | {start_pc, slot_pc},
                        path_memory_events, path_unresolved,
                    ))
                exit_kind = "unconditional"
                break

            # rts / rte terminates block cleanly
            exit_kind = "rts" if role == "rts" else "return"
            break

        block_succs = []
        for ekind, next_pc, out_regs, out_orig, out_gbr, basis, conf, cond_node, rel, out_memory_events in outgoing_specs:
            next_blk_id = f"blk-{next_pc:05X}"
            e_id = _next_edge_id(ekind)
            is_back = next_pc in ancestors or next_pc <= (pc - 2)
            edge_rec = {
                "edge_id": e_id,
                "from_block": block_id,
                "to_block": next_blk_id,
                "kind": ekind,
                "basis": basis,
                "confidence": conf,
                "relation": rel,
                "branch_condition_node": cond_node,
                "evidence_refs": [default_evidence_ref],
            }
            if is_back:
                edge_rec["is_back_edge"] = True
                back_edge_targets.add(next_pc)
                boundaries.append({
                    "boundary_id": f"loop-state-not-stable-0x{pc - 2:05X}",
                    "at_node": None,
                    "reason": "Back-edge loop detected; CFG does not claim a loop fixpoint.",
                    "required_evidence": f"Explicit loop invariant/fixpoint analysis for back-edge to 0x{next_pc:05X}",
                    "status": "unresolved",
                })
            edges.append(edge_rec)
            block_succs.append(next_blk_id)
            if is_back and (next_blk_id == block_id or next_blk_id in blocks_by_id):
                if next_blk_id == block_id:
                    block_resolution_status = "unresolved"
                    self_predecessors.append(block_id)
                else:
                    blocks_by_id[next_blk_id]["resolution_status"] = "unresolved"
                    if block_id not in blocks_by_id[next_blk_id]["predecessors"]:
                        blocks_by_id[next_blk_id]["predecessors"].append(block_id)
                incoming_by_pc.setdefault(next_pc, []).append({
                    "state_id": _next_state_id(),
                    "incoming_edge_id": e_id,
                    "registers": dict(out_regs),
                    "origins": dict(out_orig),
                    "gbr_preserved": out_gbr,
                    "is_back_edge": True,
                    "path_unresolved": path_unresolved,
                    "memory_events": [dict(event) for event in out_memory_events],
                })
            else:
                queue.append((next_pc, out_regs, out_orig, out_gbr, e_id, block_id, ancestors | {start_pc}, out_memory_events, path_unresolved))

        if f"slot-{pc:05X}" in blocks_by_id and not block_succs:
            block_succs.append(f"slot-{pc:05X}")

        preds_list = [pred_block_id] if pred_block_id else []
        for sp in self_predecessors:
            if sp not in preds_list:
                preds_list.append(sp)
        blocks_by_id[block_id] = {
            "block_id": block_id,
            "start_pc": start_pc,
            "end_pc_exclusive": pc,
            "instructions": insns,
            "predecessors": preds_list,
            "successors": block_succs,
            "exit_kind": exit_kind,
            "evidence_refs": [default_evidence_ref],
            "resolution_status": block_resolution_status,
        }

    # A block cap must not masquerade as a complete traversal. Preserve an
    # explicit unresolved boundary whenever successor states remain queued.
    unexplored_queue = [
        item for item in queue
        if (
            isinstance(item, (tuple, list))
            and item
            and isinstance(item[0], int)
            and item[0] not in visited_states
        )
    ]
    if unexplored_queue:
        pending_start_pcs = sorted({int(item[0]) for item in unexplored_queue})
        boundaries.append({
            "boundary_id": f"cfg-block-budget-exhausted-0x{entry_pc:05X}",
            "boundary_type": "cfg_block_budget_exhausted",
            "at_node": None,
            "reason": (
                "CFG block budget exhausted after decoding {} blocks; "
                "{} unexplored successor states remain."
            ).format(len(blocks_by_id), len(unexplored_queue)),
            "required_evidence": (
                "Re-run with a larger max_blocks budget until the CFG worklist is empty "
                "or every remaining boundary is explicitly classified."
            ),
            "status": "unresolved",
            "max_blocks": int(max_blocks),
            "pending_state_count": len(unexplored_queue),
            "pending_start_pcs": pending_start_pcs[:32],
        })

    for tgt_pc in back_edge_targets:
        blk = blocks_by_id.get(f"blk-{tgt_pc:05X}")
        if blk is not None:
            blk["resolution_status"] = "unresolved"

    # Build merge records preserving EVERY incoming state alternative (R-CFG-05).
    merges: list = []
    for at_pc in sorted(incoming_by_pc):
        alts = incoming_by_pc[at_pc]
        if len(alts) < 2:
            continue
        has_back = any(a.get("is_back_edge") for a in alts)
        signatures = {
            (tuple(sorted(a["registers"].items())), tuple(sorted(a["origins"].items())), a["gbr_preserved"], a.get("path_unresolved", False))
            for a in alts
        }
        if has_back:
            res_status = "unresolved"
        elif len(signatures) == 1:
            res_status = "agreed"
        else:
            res_status = "conflicting"
            boundaries.append({
                "boundary_id": f"branch-merge-conflict-0x{at_pc:05X}",
                "at_node": None,
                "reason": "Incoming branch paths disagree on register or origin state; all alternatives retained.",
                "required_evidence": f"Path predicate proof resolving incoming states at 0x{at_pc:05X}",
                "status": "unresolved",
            })
        blk = blocks_by_id.get(f"blk-{at_pc:05X}")
        if blk and res_status != "agreed":
            blk["resolution_status"] = res_status
        merges.append({
            "merge_id": f"merge-{at_pc:05X}",
            "at_pc": at_pc,
            "alternatives": [
                {
                    "state_id": a["state_id"],
                    "incoming_edge_id": a["incoming_edge_id"],
                    "register_state_ref": f"regstate:{a['state_id']}",
                    "ram_state_ref": f"ramstate:{a['state_id']}",
                    "basis": "derived",
                    "evidence_refs": [default_evidence_ref],
                }
                for a in alts
            ],
            "resolution_status": res_status,
            "confidence": MERGE_CONFIDENCE[res_status],
            "alternative_count": len(alts),
        })

    merge_by_at_pc = {merge["at_pc"]: merge for merge in merges}

    for pe in pool_events:
        if pe["status"] == "unavailable":
            boundaries.append({
                "boundary_id": "pool-reference-unavailable",
                "at_node": None,
                "reason": f"PC-relative pool reference at 0x{pe['pc']:05X} is out of ROM bounds.",
                "required_evidence": f"ROM bytes covering literal pool target for 0x{pe['pc']:05X}",
                "status": "unresolved",
            })

    dedup_boundaries = []
    seen_bids = set()
    for b in boundaries:
        if b["boundary_id"] not in seen_bids:
            seen_bids.add(b["boundary_id"])
            dedup_boundaries.append(b)

    # Recover exact call-entry state for every retained incoming path. The CFG
    # already records all alternatives in incoming_by_pc; replay only the
    # decoded instructions within each basic block using the canonical stepper.
    # This is intentionally not a second decoder or a whole-function fixpoint.
    block_entry_paths: Dict[int, list] = {
        entry_pc: [{
            "state_id": f"entry-{entry_pc:05X}",
            "incoming_edge_id": None,
            "registers": dict(init_regs),
            "origins": dict(init_orig),
            "gbr_preserved": True,
            "is_back_edge": False,
            "memory_events": [],
            "path_unresolved": False,
        }]
    }
    for at_pc, alternatives in incoming_by_pc.items():
        block_entry_paths.setdefault(at_pc, []).extend(alternatives)

    edges_by_id = {edge.get("edge_id"): edge for edge in edges}
    memory_access_events: list = []

    def _record_memory_access(
        memory_event: Mapping[str, object],
        *,
        block_start: int,
        block: Mapping[str, object],
        path: Mapping[str, object],
        regs_before: Mapping[int, Optional[int]],
        origins_before: Mapping[int, str],
        instruction_pc: int,
        delay_slot_of_pc: Optional[int] = None,
    ) -> None:
        incoming_id = path.get("incoming_edge_id")
        incoming_edge = edges_by_id.get(incoming_id)
        state_id = str(path.get("state_id", "state-unknown"))
        row = dict(memory_event)
        row.update({
            "memory_event_id": (
                f"memcfg:{entry_pc:05X}:{block_start:05X}:{instruction_pc:05X}:{state_id}"
            ),
            "function_entry_pc": entry_pc,
            "block_start_pc": block_start,
            "block_id": block.get("block_id"),
            "block_resolution_status": block.get("resolution_status", "resolved"),
            "path_state_id": state_id,
            "incoming_edge_id": incoming_id,
            "incoming_edge_kind": incoming_edge.get("kind") if incoming_edge else "entry",
            "incoming_edge_relation": incoming_edge.get("relation") if incoming_edge else "entry",
            "branch_condition_node": (
                incoming_edge.get("branch_condition_node") if incoming_edge else None
            ),
            "path_basis": incoming_edge.get("basis", "derived") if incoming_edge else "derived",
            "path_confidence": incoming_edge.get("confidence", "high") if incoming_edge else "high",
            "is_back_edge": bool(path.get("is_back_edge")),
            "path_unresolved": bool(path.get("path_unresolved", False)),
            "instruction_pc": instruction_pc,
            "delay_slot_of_pc": delay_slot_of_pc,
        })
        base_name = str(row.get("base_register") or "")
        index_name = str(row.get("index_register") or "")
        base_num = int(base_name[1:]) if base_name.startswith("R") and base_name[1:].isdigit() else None
        index_num = int(index_name[1:]) if index_name.startswith("R") and index_name[1:].isdigit() else None
        row["base_register_value_before_access"] = (
            regs_before.get(base_num) if base_num is not None else None
        )
        row["base_register_origin_before_access"] = (
            origins_before.get(base_num, "unknown") if base_num is not None else "GBR_unmodeled"
        )
        row["index_register_value_before_access"] = (
            regs_before.get(index_num) if index_num is not None else None
        )
        row["index_register_origin_before_access"] = (
            origins_before.get(index_num, "unknown") if index_num is not None else None
        )
        memory_access_events.append(row)

    call_site_states: list = []
    for block_start in sorted(block_entry_paths):
        block = blocks_by_id.get(f"blk-{block_start:05X}")
        if block is None:
            # The worklist may have hit its bound before this queued entry was
            # decoded. Its absence remains covered by the CFG boundary records.
            continue
        paths = sorted(
            block_entry_paths[block_start],
            key=lambda row: str(row.get("state_id", "")),
        )
        for path in paths:
            regs = dict(path.get("registers", {}))
            origins = dict(path.get("origins", {}))
            path_memory_events = [dict(event) for event in path.get("memory_events", [])]
            incoming_edge_id = path.get("incoming_edge_id")
            incoming_edge = edges_by_id.get(incoming_edge_id)
            is_back_edge = bool(path.get("is_back_edge"))
            path_unresolved = bool(path.get("path_unresolved", False))
            for insn in block.get("instructions", []):
                if insn.get("decode_status") != "supported":
                    break
                insn_pc = int(insn["pc"])
                word = int(str(insn["word_hex"]), 16)
                role = classify_control_flow(word)
                if role == "linear":
                    regs_before = dict(regs)
                    origins_before = dict(origins)
                    memory_step = _memory_access_step(insn_pc, word, regs, origins)
                    if memory_step is not None:
                        regs, origins, memory_event = memory_step
                        path_memory_events.append(memory_event)
                        _record_memory_access(
                            memory_event,
                            block_start=block_start,
                            block=block,
                            path=path,
                            regs_before=regs_before,
                            origins_before=origins_before,
                            instruction_pc=insn_pc,
                        )
                    else:
                        regs, origins = _step_simple_state(
                            rom, insn_pc, word, regs, origins, [], []
                        )
                    continue
                if role not in ("bsr", "indirect_jsr"):
                    # Capture a supported delayed-control-flow memory operand
                    # before ending this basic-block path.
                    slot = classify_delay_slot(rom, insn_pc, role)
                    if slot.get("status") == "present" and slot.get("instruction_status") == "supported":
                        slot_pc = int(slot["pc"])
                        slot_word = int(slot["word"])
                        regs_before = dict(regs)
                        origins_before = dict(origins)
                        slot_memory_step = _memory_access_step(
                            slot_pc, slot_word, regs, origins
                        )
                        if slot_memory_step is not None:
                            _, _, memory_event = slot_memory_step
                            _record_memory_access(
                                memory_event,
                                block_start=block_start,
                                block=block,
                                path=path,
                                regs_before=regs_before,
                                origins_before=origins_before,
                                instruction_pc=slot_pc,
                                delay_slot_of_pc=insn_pc,
                            )
                    break

                pre_slot_regs = dict(regs)
                pre_slot_origins = dict(origins)
                pre_call_memory_events = [dict(event) for event in path_memory_events]
                slot_memory_events: list = []
                slot = classify_delay_slot(rom, insn_pc, role)
                post_slot_regs = None
                post_slot_origins = None
                helper_ea = None
                helper_resolution_status = "unresolved_delay_slot"
                target_register = None
                target_before = None
                target_after = None

                if slot.get("status") == "present" and slot.get("instruction_status") == "supported":
                    slot_pc = int(slot["pc"])
                    slot_word = int(slot["word"])
                    slot_memory_step = _memory_access_step(
                        slot_pc, slot_word, pre_slot_regs, pre_slot_origins
                    )
                    if slot_memory_step is not None:
                        post_slot_regs, post_slot_origins, slot_memory_event = slot_memory_step
                        slot_memory_events.append(dict(slot_memory_event))
                        path_memory_events.append(slot_memory_event)
                        _record_memory_access(
                            slot_memory_event,
                            block_start=block_start,
                            block=block,
                            path=path,
                            regs_before=pre_slot_regs,
                            origins_before=pre_slot_origins,
                            instruction_pc=slot_pc,
                            delay_slot_of_pc=insn_pc,
                        )
                    else:
                        post_slot_regs, post_slot_origins = _step_simple_state(
                            rom, slot_pc, slot_word, pre_slot_regs, pre_slot_origins, [], []
                        )
                    if role == "bsr":
                        helper_ea = bsr_target(insn_pc, word)
                        helper_resolution_status = "resolved_direct_call"
                    else:
                        target_reg_num = decode_instruction(word).n
                        target_register = f"R{target_reg_num}"
                        target_before = pre_slot_regs.get(target_reg_num)
                        target_after = post_slot_regs.get(target_reg_num)
                        if target_before is None:
                            helper_resolution_status = "unresolved_indirect_target"
                        elif target_before != target_after:
                            # The target register changes in the delay slot.
                            # Do not guess which value the CPU latched.
                            helper_resolution_status = "target_register_changed_in_delay_slot"
                        else:
                            helper_ea = target_before
                            helper_resolution_status = "resolved_indirect_target"
                elif slot.get("status") == "present":
                    helper_resolution_status = "unsupported_delay_slot"

                edge_basis = incoming_edge.get("basis", "unresolved") if incoming_edge else "derived"
                edge_confidence = incoming_edge.get("confidence", "unknown") if incoming_edge else "high"
                state_id = str(path.get("state_id", "state-unknown"))
                path_variant_id = f"callpath-{insn_pc:05X}-{state_id}"
                merge = merge_by_at_pc.get(block_start)
                if post_slot_regs is not None:
                    delay_slot_written_registers = [
                        f"R{reg}" for reg in range(16)
                        if pre_slot_regs.get(reg) != post_slot_regs.get(reg)
                        or pre_slot_origins.get(reg, "unknown")
                        != post_slot_origins.get(reg, "unknown")
                    ]
                    helper_entry_register_map = {
                        f"R{reg}": post_slot_regs.get(reg) for reg in range(16)
                    }
                    helper_entry_origin_map = {
                        f"R{reg}": post_slot_origins.get(reg, "unknown") for reg in range(16)
                    }
                    callee_argument_registers = [
                        f"R{reg}" for reg in range(16)
                        if post_slot_regs.get(reg) is not None
                        or post_slot_origins.get(reg, "unknown") != "unknown"
                    ]
                    post_delay_slot_snapshot = {
                        "pc": insn_pc,
                        "snapshot_status": "immutable_post_delay_slot_observation",
                        "delay_slot_pc": slot.get("pc"),
                        "registers": dict(helper_entry_register_map),
                        "origins": dict(helper_entry_origin_map),
                        "memory_event_count": len(slot_memory_events),
                    }
                else:
                    delay_slot_written_registers = []
                    helper_entry_register_map = None
                    helper_entry_origin_map = None
                    callee_argument_registers = []
                    post_delay_slot_snapshot = None
                call_site_states.append({
                    "path_variant_id": path_variant_id,
                    "state_id": state_id,
                    "caller_entry_pc": entry_pc,
                    "block_id": block["block_id"],
                    "block_resolution_status": block.get("resolution_status", "resolved"),
                    "call_pc": insn_pc,
                    "call_kind": role,
                    "call_instruction_word_hex": f"0x{word:04X}",
                    "incoming_edge_id": incoming_edge_id,
                    "predecessor_block_id": incoming_edge.get("from_block") if incoming_edge else None,
                    "branch_condition_node": (
                        incoming_edge.get("branch_condition_node") if incoming_edge else None
                    ),
                    "merge_id": merge.get("merge_id") if merge else None,
                    "merge_at_pc": merge.get("at_pc") if merge else None,
                    "merge_resolution_status": merge.get("resolution_status") if merge else "not_a_merge",
                    "merge_confidence": merge.get("confidence") if merge else "not_applicable",
                    "path_basis": "unresolved" if path_unresolved else edge_basis,
                    "path_confidence": "unknown" if path_unresolved else edge_confidence,
                    "is_back_edge": is_back_edge,
                    "unresolved_callee_ancestry": path_unresolved,
                    "path_status": (
                        "unresolved_back_edge" if is_back_edge
                        else ("unresolved_callee_return_path" if path_unresolved else "bounded_path_observation")
                    ),
                    "delay_slot": {
                        "pc": slot.get("pc"),
                        "word_hex": slot.get("word_hex"),
                        "status": slot.get("status"),
                        "instruction_status": slot.get("instruction_status"),
                        "reason": slot.get("reason"),
                    },
                    "pre_delay_slot_registers": {
                        f"R{reg}": pre_slot_regs.get(reg) for reg in range(16)
                    },
                    "gbr_preserved": bool(path.get("gbr_preserved", False)),
                    "pre_delay_slot_origins": {
                        f"R{reg}": pre_slot_origins.get(reg, "unknown") for reg in range(16)
                    },
                    "pre_call_snapshot": {
                        "pc": insn_pc,
                        "snapshot_status": "immutable_pre_call_observation",
                        "registers": {f"R{reg}": pre_slot_regs.get(reg) for reg in range(16)},
                        "origins": {
                            f"R{reg}": pre_slot_origins.get(reg, "unknown") for reg in range(16)
                        },
                        "memory_event_count": len(pre_call_memory_events),
                    },
                    "post_delay_slot_snapshot": post_delay_slot_snapshot,
                    "helper_entry_registers": helper_entry_register_map,
                    "helper_entry_origins": helper_entry_origin_map,
                    "helper_entry_status": (
                        "modeled_after_delay_slot" if post_slot_regs is not None
                        else "unresolved_delay_slot"
                    ),
                    "callee_argument_registers": callee_argument_registers,
                    "delay_slot_written_registers": delay_slot_written_registers,
                    "target_register": target_register,
                    "target_register_pre_slot_value": target_before,
                    "target_register_post_slot_value": target_after,
                    "helper_ea": helper_ea,
                    "helper_resolution_status": helper_resolution_status,
                    "pre_call_memory_events": [
                        {**dict(event), "path_variant_id": path_variant_id}
                        for event in pre_call_memory_events
                    ],
                    "delay_slot_memory_events": [
                        {**dict(event), "path_variant_id": path_variant_id}
                        for event in slot_memory_events
                    ],
                    "memory_events": [
                        {**dict(event), "path_variant_id": path_variant_id}
                        for event in path_memory_events
                    ],
                    "evidence_refs": [default_evidence_ref],
                })
                # A basic block ends at its call terminator; there is no later
                # instruction to replay for this call path.
                break

    call_site_states.sort(
        key=lambda row: (row["call_pc"], row["path_variant_id"])
    )
    memory_access_events.sort(
        key=lambda row: (
            row["instruction_pc"],
            row["function_entry_pc"],
            row["block_start_pc"],
            row["path_state_id"],
            row["memory_event_id"],
        )
    )

    return {
        "blocks": sorted(blocks_by_id.values(), key=lambda b: b["start_pc"]),
        "edges": edges,
        "call_site_states": call_site_states,
        "memory_access_events": memory_access_events,
        "merges": merges,
        "unknown_transitions": unknown_transitions,
        "unsupported_transitions": unsupported_transitions,
        "pool_events": pool_events,
        "transforms": transforms,
        "boundaries": dedup_boundaries,
    }

