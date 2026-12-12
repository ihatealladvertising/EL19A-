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
    coverage_out: Optional[list] = None,
) -> list:
    """Enumerate helper calls and optionally return a per-routine path ledger.

    The call list remains the compatibility return value. When coverage_out is
    supplied, it is cleared and populated with one deterministic summary per
    discovered routine. Unsupported exits and budget exhaustion are separate:
    a bounded return is not confused with a computed-jump stop.
    """
    if coverage_out is not None:
        coverage_out.clear()
    if not helpers:
        return []
    if max_instructions_per_path <= 0 or max_states <= 0:
        raise ValueError("CFG budgets must be positive")

    code_end = len(rom) - 2
    helper_set = set(helpers)
    start_seeds: Dict[int, set] = {}
    for pc in range(max(0, scan_start), code_end, 2):
        word = u16(rom, pc)
        helper_target = None
        if (word >> 12) in (0xD, 0x9):
            helper_target = resolve_pc_relative_pool(rom, pc, word)
        elif is_bsr(word):
            direct_target = pc + 4 + s12(word & 0x0FFF) * 2
            if direct_target in helper_set:
                helper_target = direct_target
        if helper_target in helper_set:
            function_start = _function_start(rom, pc, scan_start, max_function_lookback)
            start_seeds.setdefault(function_start, set()).add(pc)

    if not start_seeds:
        return []

    events: Dict[Tuple[int, int, Optional[int], Optional[int], Optional[int]], dict] = {}
    coverage_rows = []
    truncation_reasons = {"instruction_budget_exhausted", "state_budget_exhausted"}
    unsupported_reasons = {
        "computed_jump_unsupported",
        "unresolved_indirect_callee_assumed_return",
        "untraced_indirect_callee_assumed_return",
        "untraced_direct_callee_assumed_return",
        "outside_scan_region",
        "outside_decoded_rom",
        "trap_instruction",
    }

    for function_start in sorted(start_seeds):
        initial = tuple([None] * 17)
        queue = deque([(function_start, initial, tuple(), 0)])
        visited = set()
        function_state_count = 0
        termination_counts: Dict[str, int] = {}
        termination_samples: Dict[str, list] = {}
        merged_state_count = 0
        branch_fork_count = 0

        def record_exit(reason: str, pc: int, branch_path: Tuple[str, ...],
                        details: Optional[dict] = None) -> None:
            termination_counts[reason] = termination_counts.get(reason, 0) + 1
            samples = termination_samples.setdefault(reason, [])
            if len(samples) < 8:
                path_text = "|".join(branch_path)
                row = {
                    "pc": pc,
                    "pc_hex": f"0x{pc:05X}",
                    "branch_path": list(branch_path[-16:]),
                    "branch_path_length": len(branch_path),
                    "branch_path_truncated": len(branch_path) > 16,
                    "branch_path_sha256": hashlib.sha256(path_text.encode("ascii")).hexdigest(),
                }
                if details:
                    row.update(details)
                samples.append(row)

        while queue:
            if function_state_count >= max_states:
                pending_pc = queue[0][0]
                record_exit(
                    "state_budget_exhausted",
                    pending_pc,
                    queue[0][2],
                    {"pending_state_count": len(queue), "max_states": max_states},
                )
                break

            pc, state, branch_path, depth = queue.popleft()
            if depth >= max_instructions_per_path:
                record_exit(
                    "instruction_budget_exhausted", pc, branch_path,
                    {"path_instruction_count": depth,
                     "max_instructions_per_path": max_instructions_per_path},
                )
                continue
            if pc < scan_start:
                record_exit("outside_scan_region", pc, branch_path,
                            {"scan_start": scan_start})
                continue
            if pc < 0 or pc + 4 > code_end:
                record_exit("outside_decoded_rom", pc, branch_path,
                            {"decoded_rom_size": len(rom)})
                continue

            key = (pc, state)
            if key in visited:
                merged_state_count += 1
                continue
            visited.add(key)
            function_state_count += 1
            word = u16(rom, pc)
            top = word >> 12

            if word in (0x000B, 0x002B):  # RTS/RTE
                record_exit("normal_return", pc, branch_path,
                            {"return_instruction": word})
                continue

            branch_hi = word & 0xFF00
            if branch_hi in (0x8900, 0x8B00):  # BT/BF
                target_pc = _branch_target(pc, word)
                branch_fork_count += 1
                queue.append((target_pc, state, branch_path + (f"{pc:05X}:T",), depth + 2))
                queue.append((pc + 2, state, branch_path + (f"{pc:05X}:F",), depth + 1))
                continue
            if branch_hi in (0x8D00, 0x8F00):  # BT/S, BF/S
                target_pc = _branch_target(pc, word)
                slot = u16(rom, pc + 2)
                after_slot = _apply_register_instruction(rom, pc + 2, slot, state)
                branch_fork_count += 1
                queue.append((target_pc, after_slot, branch_path + (f"{pc:05X}:T",), depth + 2))
                queue.append((pc + 4, after_slot, branch_path + (f"{pc:05X}:F",), depth + 2))
                continue
            if top == 0xA:  # BRA
                slot = u16(rom, pc + 2)
                after_slot = _apply_register_instruction(rom, pc + 2, slot, state)
                queue.append((_branch_target(pc, word), after_slot, branch_path, depth + 2))
                continue
            if top == 0xB:  # BSR
                target = pc + 4 + s12(word & 0x0FFF) * 2
                slot = u16(rom, pc + 2)
                after_slot = _apply_register_instruction(rom, pc + 2, slot, state)
                if target in helper_set:
                    helper = helpers[target]
                    ev = _call_event(rom, pc, target, helper, None, slot, state,
                                     policy, function_start, branch_path, "bsr")
                    key_event = (pc, target, ev["raw_r4"], ev["raw_r5"], ev["raw_r6"])
                    events.setdefault(key_event, ev)
                else:
                    record_exit(
                        "untraced_direct_callee_assumed_return", pc, branch_path,
                        {"callee_target": target, "callee_target_hex": f"0x{target:05X}"},
                    )
                regs = list(after_slot)
                for r in range(8):
                    regs[r] = None
                queue.append((pc + 4, tuple(regs), branch_path, depth + 2))
                continue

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
                elif target is None:
                    record_exit(
                        "unresolved_indirect_callee_assumed_return", pc, branch_path,
                        {"target_register": target_reg},
                    )
                else:
                    record_exit(
                        "untraced_indirect_callee_assumed_return", pc, branch_path,
                        {"target_register": target_reg, "callee_target": target,
                         "callee_target_hex": f"0x{target:05X}"},
                    )
                after_slot = _apply_register_instruction(rom, pc + 2, slot, state)
                regs = list(after_slot)
                for r in range(8):
                    regs[r] = None
                queue.append((pc + 4, tuple(regs), branch_path, depth + 2))
                continue

            if is_indirect_jmp(word, (word >> 8) & 0x0F):
                target_reg = (word >> 8) & 0x0F
                target = state[target_reg]
                details = {"target_register": target_reg}
                if target is not None:
                    details.update({"computed_target": target,
                                    "computed_target_hex": f"0x{target:05X}"})
                record_exit("computed_jump_unsupported", pc, branch_path, details)
                continue

            if (word & 0xFF00) == 0xC300:  # TRAPA
                record_exit("trap_instruction", pc, branch_path,
                            {"trap_vector": word & 0xFF})
                continue

            next_state = _apply_register_instruction(rom, pc, word, state)
            queue.append((pc + 2, next_state, branch_path, depth + 1))

        is_truncated = any(reason in termination_counts for reason in truncation_reasons)
        has_unsupported_exit = any(reason in termination_counts for reason in unsupported_reasons)
        if is_truncated and has_unsupported_exit:
            coverage_status = "PARTIAL_TRUNCATED_AND_UNSUPPORTED"
        elif is_truncated:
            coverage_status = "TRUNCATED"
        elif has_unsupported_exit:
            coverage_status = "PARTIAL_UNSUPPORTED"
        else:
            coverage_status = "BOUNDED_COMPLETE"

        summary = {
            "function_start": function_start,
            "function_start_hex": f"0x{function_start:05X}",
            "seed_pcs": sorted(start_seeds[function_start]),
            "seed_pc_hexes": [f"0x{pc:05X}" for pc in sorted(start_seeds[function_start])],
            "states_explored": function_state_count,
            "max_states": max_states,
            "max_instructions_per_path": max_instructions_per_path,
            "branch_fork_count": branch_fork_count,
            "visited_state_merge_count": merged_state_count,
            "termination_counts": dict(sorted(termination_counts.items())),
            "termination_samples": {key: termination_samples[key]
                                    for key in sorted(termination_samples)},
            "normal_return_count": termination_counts.get("normal_return", 0),
            "unsupported_exit_count": sum(termination_counts.get(reason, 0)
                                          for reason in unsupported_reasons),
            "truncated_exit_count": sum(termination_counts.get(reason, 0)
                                        for reason in truncation_reasons),
            "coverage_status": coverage_status,
        }
        coverage_rows.append(summary)
        for event in events.values():
            if event["cfg_function_start"] == function_start:
                event["cfg_truncation_status"] = "TRUNCATED" if is_truncated else "BOUNDED_COMPLETE"
                event["cfg_coverage_status"] = coverage_status
                event["cfg_states_explored"] = function_state_count

    if coverage_out is not None:
        coverage_out.extend(coverage_rows)

    return sorted(events.values(), key=lambda row: (
        row["call_pc"], row["helper"],
        row["raw_r4"] if row["raw_r4"] is not None else -1,
        row["raw_r5"] if row["raw_r5"] is not None else -1,
        row["raw_r6"] if row["raw_r6"] is not None else -1,
        row["cfg_function_start"], row["call_event_id"],
    ))
