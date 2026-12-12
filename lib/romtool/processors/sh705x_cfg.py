"""Opt-in, bounded SH-2 helper-call CFG event enumeration.

This module is deliberately separate from the proven linear extractor. It uses a
small conservative abstract interpreter to retain branch-specific register states
at indirect helper calls. It emits structural candidate events only.
"""
from __future__ import annotations

from collections import deque
import hashlib
from typing import Any, Dict, Iterable, Mapping, Optional, Sequence, Tuple

from .sh705x import (
    HelperCallPolicy,
    HelperSpec,
    is_bsr,
    is_conditional_branch,
    is_indirect_jsr,
    is_indirect_jmp,
    resolve_pc_relative_pool,
    s8,
    s12,
    u16,
)


def _function_start(rom: bytes, seed_pc: int, scan_start: int, lookback: int) -> int:
    """Find a nearby SH-2 prologue before falling back to the previous return.

    Code and literal pools can be separated by a return plus data, so the first
    instruction after the nearest RTS is not necessarily the next routine. Prefer
    an STS.L PR,@-R15 prologue and include its contiguous register-save prelude.
    """
    lower = max(scan_start, seed_pc - lookback)
    for pc in range(seed_pc - 2, lower - 2, -2):
        word = u16(rom, pc)
        if word == 0x4F22:  # STS.L PR,@-R15
            start = pc
            probe = pc - 2
            while probe >= lower and (u16(rom, probe) & 0xF00F) == 0x2006:
                start = probe
                probe -= 2
            return start
        if word in (0x000B, 0x002B):  # RTS/RTE; include its delay slot
            return pc + 4
    return max(scan_start, seed_pc - min(0x100, lookback))


def _branch_target(pc: int, word: int) -> int:
    """Decode SH-2 BRA/BSR and BT/BF/BT-S/BF-S destinations."""
    if (word >> 12) in (0xA, 0xB):
        return pc + 4 + s12(word & 0x0FFF) * 2
    return pc + 4 + s8(word & 0xFF) * 2


def _apply_register_instruction(rom: bytes, pc: int, word: int,
                                state: Tuple[Optional[int], ...]) -> Tuple[Optional[int], ...]:
    """Apply the supported SH-2 register transfer; unknown loads invalidate dst."""
    regs = list(state)
    if len(regs) < 17:
        regs.extend([None] * (17 - len(regs)))
    n = (word >> 8) & 0x0F
    m = (word >> 4) & 0x0F
    top = word >> 12

    if top == 0xD or top == 0x9:  # PC-relative MOV.L / MOV.W
        regs[n] = resolve_pc_relative_pool(rom, pc, word)
    elif top == 0xE:  # MOV #imm,Rn
        regs[n] = s8(word & 0xFF) & 0xFFFFFFFF
    elif (word & 0xF00F) == 0x6003:  # MOV Rm,Rn
        regs[n] = regs[m]
    elif (word & 0xF00F) == 0x600C:  # EXTU.B
        regs[n] = None if regs[m] is None else regs[m] & 0xFF
    elif (word & 0xF00F) == 0x600D:  # EXTU.W
        regs[n] = None if regs[m] is None else regs[m] & 0xFFFF
    elif (word & 0xF00F) == 0x600E:  # EXTS.B
        v = None if regs[m] is None else regs[m] & 0xFF
        regs[n] = None if v is None else (v - 0x100 if v & 0x80 else v) & 0xFFFFFFFF
    elif (word & 0xF00F) == 0x600F:  # EXTS.W
        v = None if regs[m] is None else regs[m] & 0xFFFF
        regs[n] = None if v is None else (v - 0x10000 if v & 0x8000 else v) & 0xFFFFFFFF
    elif top == 0x7:  # ADD #imm,Rn
        if regs[n] is not None:
            regs[n] = (regs[n] + s8(word & 0xFF)) & 0xFFFFFFFF
    elif top == 0x3 and (word & 0xF) in (0x8, 0xC):  # SUB/ADD Rm,Rn
        if regs[n] is None or regs[m] is None:
            regs[n] = None
        elif (word & 0xF) == 0xC:
            regs[n] = (regs[n] + regs[m]) & 0xFFFFFFFF
        else:
            regs[n] = (regs[n] - regs[m]) & 0xFFFFFFFF
    elif (word & 0xF0FF) in (0x4008, 0x4018, 0x4028):  # SHLL2/8/16
        if regs[n] is not None:
            bits = {0x4008: 2, 0x4018: 8, 0x4028: 16}[word & 0xF0FF]
            regs[n] = (regs[n] << bits) & 0xFFFFFFFF
    elif (word & 0xF00F) in (0x6000, 0x6001, 0x6002):  # MOV.B/W/L @Rm,Rn
        regs[n] = None
    elif (word & 0xFF00) in (0x8400, 0x8500):  # MOV.B/W @(disp,Rm),R0
        regs[0] = None
    elif (word & 0xFF00) in (0xC400, 0xC500, 0xC600):  # GBR-relative load to R0
        regs[0] = None
    elif (word & 0xF0FF) in (0x400B, 0x402B):  # JSR/JMP @Rn handled by CFG caller
        pass
    elif top == 0xA or top == 0xB or (word & 0xFF00) in (0x8900, 0x8B00, 0x8D00, 0x8F00):
        pass  # control flow is handled by the worklist
    elif (word & 0xF0FF) == 0x0012:  # STC GBR,Rn
        regs[n] = regs[16]
    elif (word & 0xF0FF) == 0x401E:  # LDC Rn,GBR
        regs[16] = regs[n]
    return tuple(regs)


def _call_event(rom: bytes, pc: int, helper_addr: int, helper: HelperSpec,
                target_reg: Optional[int], delay_word: int,
                state: Tuple[Optional[int], ...], policy: HelperCallPolicy,
                function_start: int, branch_path: Tuple[str, ...],
                call_form: str) -> dict:
    """Build an event from the post-delay-slot, caller-side argument state."""
    post = _apply_register_instruction(rom, pc + 2, delay_word, state)
    r4, r5, r6 = post[4], post[5], post[6]

    def is_calibration_pointer(value: Optional[int]) -> bool:
        return (
            isinstance(value, int)
            and policy.calibration_low <= value < policy.calibration_high
            and not (policy.helper_band_low - policy.calibration_band_padding
                     <= value <= policy.helper_band_high + policy.calibration_band_padding)
        )

    table = r4 if is_calibration_pointer(r4) else None
    axis1 = r5 if helper.kind in ("2D_AXIS", "3D_AXIS") and is_calibration_pointer(r5) else None
    axis2 = r6 if helper.kind == "3D_AXIS" and is_calibration_pointer(r6) else None
    branch_text = "|".join(branch_path) or "root"
    path_digest = hashlib.sha256(branch_text.encode("ascii")).hexdigest()[:12]
    event_id = (
        f"cfg:{function_start:05X}:{pc:05X}:{helper_addr:05X}:"
        f"{r4 if r4 is not None else 'na'}:{r5 if r5 is not None else 'na'}:"
        f"{r6 if r6 is not None else 'na'}:{path_digest}"
    )
    return {
        "call_pc": pc,
        "call_form": call_form,
        "target_load_pc": None,
        "target_register": target_reg,
        "target_register_moves": [],
        "call_instruction": u16(rom, pc),
        "delay_slot": delay_word,
        "scan_start": function_start,
        "helper": helper_addr,
        "kind": helper.kind,
        "elem_type": helper.elem_type,
        "dim1": helper.dim1,
        "dim2": helper.dim2,
        "axis1_type": helper.axis1_type,
        "axis2_type": helper.axis2_type,
        "table": table,
        "axis1": axis1,
        "axis2": axis2,
        "raw_r4": r4,
        "raw_r5": r5,
        "raw_r6": r6,
        "call_event_id": event_id,
        "cfg_function_start": function_start,
        "cfg_branch_path": list(branch_path),
        "cfg_argument_state": {"r4": r4, "r5": r5, "r6": r6},
        "argument_evidence_method": "bounded_sh2_cfg_path_with_call_delay_slot",
        "argument_evidence_limits": [
            "routine start is a bounded nearest-return heuristic, not a proved function boundary",
            "unknown memory-derived register values remain unresolved in this abstract state",
            "conditional branches are forked; unresolved computed jumps terminate the affected path",
            "instruction and state budgets are bounded; truncation is marked on emitted events",
            "query source, signedness and downstream semantic role are not inferred by this export",
        ],
    }


def extract_helper_calls_cfg(
    rom: bytes,
    helpers: Mapping[int, HelperSpec],
    scan_start: int,
    policy: HelperCallPolicy,
    *,
    max_function_lookback: int = 0x1000,
    max_instructions_per_path: int = 2048,
    max_states: int = 50000,
) -> list:
    """Enumerate path-specific helper call events under a bounded CFG worklist.

    The worklist starts at local routine boundaries associated with PC-relative
    helper-pointer loads. Conditional branches are explored both ways, delayed
    branches execute their slot on each path, and ordinary calls return to the
    fall-through site with caller-saved registers invalidated. Distinct effective
    R4/R5/R6 tuples at the same call PC are retained.

    This remains a conservative static candidate analysis, not a full SH-2
    emulator. Unsupported control-transfer forms terminate the affected path.
    """
    if not helpers:
        return []
    # scan_start is the inferred code-region start; calibration_low/high bound
    # candidate table pointers, not the upper end of executable code.
    code_end = len(rom) - 2
    helper_set = set(helpers)
    starts = set()
    for pc in range(max(0, scan_start), code_end, 2):
        word = u16(rom, pc)
        if (word >> 12) in (0xD, 0x9):
            target = resolve_pc_relative_pool(rom, pc, word)
            if target in helper_set:
                starts.add(_function_start(rom, pc, scan_start, max_function_lookback))
        elif is_bsr(word) and (pc + 4 + s12(word & 0x0FFF) * 2) in helper_set:
            starts.add(_function_start(rom, pc, scan_start, max_function_lookback))
    if not starts:
        return []

    events: Dict[Tuple[int, int, Optional[int], Optional[int], Optional[int]], dict] = {}
    for function_start in sorted(starts):
        initial = tuple([None] * 17)
        queue = deque([(function_start, initial, tuple(), 0)])
        visited = set()
        function_state_count = 0
        function_truncated = False
        while queue and function_state_count < max_states:
            pc, state, branch_path, depth = queue.popleft()
            if depth >= max_instructions_per_path or pc < scan_start or pc + 4 > code_end:
                if depth >= max_instructions_per_path:
                    function_truncated = True
                continue
            key = (pc, state)
            if key in visited:
                continue
            visited.add(key)
            function_state_count += 1
            word = u16(rom, pc)
            top = word >> 12

            # Returns end the routine after their delay slot.
            if word in (0x000B, 0x002B):
                continue

            # Conditional branches: fork both outcomes; delayed variants execute
            # the slot before either successor.
            branch_hi = word & 0xFF00
            if branch_hi in (0x8900, 0x8B00):
                target_pc = _branch_target(pc, word)
                queue.append((target_pc, state, branch_path + (f"{pc:05X}:T",), depth + 2))
                queue.append((pc + 2, state, branch_path + (f"{pc:05X}:F",), depth + 1))
                continue
            if branch_hi in (0x8D00, 0x8F00):
                target_pc = _branch_target(pc, word)
                slot = u16(rom, pc + 2)
                after_slot = _apply_register_instruction(rom, pc + 2, slot, state)
                queue.append((target_pc, after_slot, branch_path + (f"{pc:05X}:T",), depth + 2))
                queue.append((pc + 4, after_slot, branch_path + (f"{pc:05X}:F",), depth + 2))
                continue
            if top == 0xA:  # BRA; delayed unconditional branch
                slot = u16(rom, pc + 2)
                after_slot = _apply_register_instruction(rom, pc + 2, slot, state)
                queue.append((_branch_target(pc, word), after_slot, branch_path, depth + 2))
                continue
            if top == 0xB:  # BSR; helper or ordinary subroutine call
                target = pc + 4 + s12(word & 0x0FFF) * 2
                slot = u16(rom, pc + 2)
                after_slot = _apply_register_instruction(rom, pc + 2, slot, state)
                if target in helper_set:
                    helper = helpers[target]
                    ev = _call_event(rom, pc, target, helper, None, slot, state,
                                     policy, function_start, branch_path, "bsr")
                    key_event = (pc, target, ev["raw_r4"], ev["raw_r5"], ev["raw_r6"])
                    events.setdefault(key_event, ev)
                # BSR returns to the fall-through after the delay slot.
                regs = list(after_slot)
                for r in range(8):
                    regs[r] = None
                queue.append((pc + 4, tuple(regs), branch_path, depth + 2))
                continue

            # Indirect JSR/JMP. The helper target is held in the target register.
            if is_indirect_jsr(word, (word >> 8) & 0x0F):
                target_reg = (word >> 8) & 0x0F
                target = state[target_reg]
                slot = u16(rom, pc + 2)
                if target in helper_set:
                    helper = helpers[target]
                    ev = _call_event(rom, pc, target, helper, target_reg, slot, state,
                                     policy, function_start, branch_path, "indirect_jsr")
                    key_event = (pc, target, ev["raw_r4"], ev["raw_r5"], ev["raw_r6"])
                    events.setdefault(key_event, ev)
                after_slot = _apply_register_instruction(rom, pc + 2, slot, state)
                regs = list(after_slot)
                for r in range(8):
                    regs[r] = None
                queue.append((pc + 4, tuple(regs), branch_path, depth + 2))
                continue
            if is_indirect_jmp(word, (word >> 8) & 0x0F):
                # Computed jumps leave the local bounded routine unless they are
                # an identified helper call (JSR), so do not guess a successor.
                continue

            # Non-control instruction: execute it and advance.
            next_state = _apply_register_instruction(rom, pc, word, state)
            queue.append((pc + 2, next_state, branch_path, depth + 1))
        if queue:
            function_truncated = True
        for event in events.values():
            if event["cfg_function_start"] == function_start:
                event["cfg_truncation_status"] = "TRUNCATED" if function_truncated else "BOUNDED_COMPLETE"
                event["cfg_states_explored"] = function_state_count

    return sorted(events.values(), key=lambda row: (
        row["call_pc"], row["helper"], row["raw_r4"] if row["raw_r4"] is not None else -1,
        row["raw_r5"] if row["raw_r5"] is not None else -1,
        row["raw_r6"] if row["raw_r6"] is not None else -1,
        row["cfg_function_start"], row["call_event_id"],
    ))
