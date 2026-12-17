#!/usr/bin/env python3
"""Bounded SH705x CFG evidence for the EM43A byte-return producer sub_4CA70."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
import sys
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from lib.romtool.processors.sh705x import build_bounded_cfg


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _number(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value, 16) if value.lower().startswith("0x") else int(value)
        except ValueError:
            return None
    return None


def build_producer_cfg_report(
    rom: bytes,
    *,
    entry_pc: int = 0x4CA70,
    max_blocks: int = 128,
    max_instructions_per_block: int = 64,
) -> dict:
    target_sha = _sha256(rom)
    if not (0 <= entry_pc < len(rom) - 1):
        raise ValueError("producer entry point is outside the decoded ROM")
    cfg = build_bounded_cfg(
        rom,
        entry_pc,
        max_blocks=max_blocks,
        max_instructions_per_block=max_instructions_per_block,
        default_evidence_ref="ev:em43a-sub-4ca70-producer-cfg",
        continue_after_unknown_callee=False,
    )

    blocks = cfg.get("blocks") or []
    instructions = []
    for block in blocks:
        for insn in block.get("instructions") or []:
            pc = _number(insn.get("pc"))
            word = _number(insn.get("word_hex"))
            instructions.append({
                "block_id": block.get("block_id"),
                "pc": pc,
                "pc_hex": f"0x{pc:05X}" if pc is not None else None,
                "word_hex": insn.get("word_hex"),
                "decode_status": insn.get("decode_status"),
                "fields": insn.get("fields"),
                "delay_slot_of_pc": insn.get("delay_slot_of_pc"),
                "return_instruction_candidate": word in (0x000B, 0x002B) if word is not None else False,
            })
    instructions.sort(key=lambda row: (_number(row.get("pc")) or -1, str(row.get("block_id") or "")))

    return_candidates = [
        row for row in instructions if row.get("return_instruction_candidate")
    ]
    memory_events = list(cfg.get("memory_access_events") or [])
    call_sites = list(cfg.get("call_site_states") or [])
    pool_events = list(cfg.get("pool_events") or [])
    transforms = list(cfg.get("transforms") or [])
    boundaries = list(cfg.get("boundaries") or [])

    wrapper_continued_cfg = build_bounded_cfg(
        rom,
        entry_pc,
        max_blocks=max_blocks,
        max_instructions_per_block=max_instructions_per_block,
        default_evidence_ref="ev:em43a-sub-4ca70-wrapper-continue-after-indirect-call",
        continue_after_unknown_callee=True,
    )
    continued_blocks = wrapper_continued_cfg.get("blocks") or []
    continued_instructions = []
    for block in continued_blocks:
        for insn in block.get("instructions") or []:
            pc = _number(insn.get("pc"))
            word = _number(insn.get("word_hex"))
            continued_instructions.append({
                "block_id": block.get("block_id"),
                "pc": pc,
                "pc_hex": f"0x{pc:05X}" if pc is not None else None,
                "word_hex": insn.get("word_hex"),
                "decode_status": insn.get("decode_status"),
                "delay_slot_of_pc": insn.get("delay_slot_of_pc"),
                "return_instruction_candidate": word in (0x000B, 0x002B) if word is not None else False,
            })
    continued_instructions.sort(key=lambda row: (_number(row.get("pc")) or -1, str(row.get("block_id") or "")))

    resolved_callee_cfgs = []
    for call_index, call in enumerate(call_sites):
        target = _number(call.get("helper_ea"))
        if target is None or call.get("helper_resolution_status") != "resolved_indirect_target":
            continue
        raw_regs = call.get("helper_entry_registers") or {}
        initial_registers = {}
        for register_name, register_value in raw_regs.items():
            if not isinstance(register_name, str) or not register_name.startswith("R"):
                continue
            if not register_name[1:].isdigit() or register_value is None:
                continue
            initial_registers[int(register_name[1:])] = _number(register_value)
        callee_cfg = build_bounded_cfg(
            rom,
            target,
            initial_registers=initial_registers,
            max_blocks=max_blocks,
            max_instructions_per_block=max_instructions_per_block,
            default_evidence_ref=f"ev:em43a-sub-4ca70-callee-{call_index}",
            continue_after_unknown_callee=False,
        )
        callee_blocks = callee_cfg.get("blocks") or []
        callee_instructions = []
        for block in callee_blocks:
            for insn in block.get("instructions") or []:
                pc = _number(insn.get("pc"))
                word = _number(insn.get("word_hex"))
                callee_instructions.append({
                    "block_id": block.get("block_id"),
                    "pc": pc,
                    "pc_hex": f"0x{pc:05X}" if pc is not None else None,
                    "word_hex": insn.get("word_hex"),
                    "decode_status": insn.get("decode_status"),
                    "fields": insn.get("fields"),
                    "delay_slot_of_pc": insn.get("delay_slot_of_pc"),
                    "return_instruction_candidate": word in (0x000B, 0x002B) if word is not None else False,
                })
        callee_instructions.sort(key=lambda row: (_number(row.get("pc")) or -1, str(row.get("block_id") or "")))
        resolved_callee_cfgs.append({
            "call_index": call_index,
            "call_pc": call.get("call_pc"),
            "call_pc_hex": f"0x{_number(call.get('call_pc')):05X}" if _number(call.get("call_pc")) is not None else None,
            "callee_entry_pc": target,
            "callee_entry_pc_hex": f"0x{target:05X}",
            "callee_registers_at_entry": raw_regs,
            "known_initial_registers_used": {
                f"R{reg}": value for reg, value in sorted(initial_registers.items())
            },
            "cfg_block_count": len(callee_blocks),
            "cfg_edge_count": len(callee_cfg.get("edges") or []),
            "instruction_count": len(callee_instructions),
            "return_instruction_candidates": [
                row for row in callee_instructions if row.get("return_instruction_candidate")
            ],
            "blocks": callee_blocks,
            "edges": callee_cfg.get("edges") or [],
            "instructions": callee_instructions,
            "memory_access_events": callee_cfg.get("memory_access_events") or [],
            "call_site_states": callee_cfg.get("call_site_states") or [],
            "pool_events": callee_cfg.get("pool_events") or [],
            "transforms": callee_cfg.get("transforms") or [],
            "boundaries": callee_cfg.get("boundaries") or [],
            "unknown_transitions": callee_cfg.get("unknown_transitions") or [],
            "unsupported_transitions": callee_cfg.get("unsupported_transitions") or [],
            "interpretation_limits": {
                "only_reported_known_call_entry_registers_seeded": True,
                "other_registers_unknown": True,
                "callee_return_value_proven": False,
                "semantic_role": "UNRESOLVED",
            },
        })

    downstream_helper_cfgs = []
    wrapper_call_sites = wrapper_continued_cfg.get("call_site_states") or []
    seen_downstream_targets = set()
    for call_index, call in enumerate(wrapper_call_sites):
        target = _number(call.get("helper_ea"))
        if target not in (0x4CA98, 0x4CB18) or target in seen_downstream_targets:
            continue
        seen_downstream_targets.add(target)
        if target == 0x4CA98:
            # This call is reached only when the wrapper's TST R0,R0 branch
            # at 0x4CA7C falls through. Given the bounded sub_2610C output
            # candidate {0,1}, this path-conditioned edge implies R0=1.
            initial_registers = {0: 1}
            initial_basis = (
                "path-conditioned: sub_2610C candidate return domain {0,1}; "
                "TST R0,R0 at 0x4CA7A followed by BT at 0x4CA7C; "
                "fallthrough to sub_4CA98 requires nonzero R0"
            )
        else:
            initial_registers = {}
            initial_basis = (
                "unknown: sub_4CB18 follows sub_4CA98 whose register effects "
                "are not yet summarized"
            )
        helper_cfg = build_bounded_cfg(
            rom,
            target,
            initial_registers=initial_registers,
            max_blocks=max_blocks,
            max_instructions_per_block=max_instructions_per_block,
            default_evidence_ref=f"ev:em43a-sub-4ca70-downstream-{call_index}",
            continue_after_unknown_callee=False,
        )
        helper_blocks = helper_cfg.get("blocks") or []
        helper_instructions = []
        for block in helper_blocks:
            for insn in block.get("instructions") or []:
                pc = _number(insn.get("pc"))
                word = _number(insn.get("word_hex"))
                helper_instructions.append({
                    "block_id": block.get("block_id"),
                    "pc": pc,
                    "pc_hex": f"0x{pc:05X}" if pc is not None else None,
                    "word_hex": insn.get("word_hex"),
                    "delay_slot_of_pc": insn.get("delay_slot_of_pc"),
                    "return_instruction_candidate": word in (0x000B, 0x002B) if word is not None else False,
                })
        helper_instructions.sort(key=lambda row: (_number(row.get("pc")) or -1, str(row.get("block_id") or "")))
        downstream_helper_cfgs.append({
            "call_index": call_index,
            "call_pc": call.get("call_pc"),
            "call_pc_hex": f"0x{_number(call.get('call_pc')):05X}" if _number(call.get("call_pc")) is not None else None,
            "callee_entry_pc": target,
            "callee_entry_pc_hex": f"0x{target:05X}",
            "initial_registers_used": {f"R{reg}": value for reg, value in initial_registers.items()},
            "initial_register_basis": initial_basis,
            "cfg_block_count": len(helper_blocks),
            "cfg_edge_count": len(helper_cfg.get("edges") or []),
            "instruction_count": len(helper_instructions),
            "return_instruction_candidates": [
                row for row in helper_instructions if row.get("return_instruction_candidate")
            ],
            "blocks": helper_blocks,
            "edges": helper_cfg.get("edges") or [],
            "instructions": helper_instructions,
            "memory_access_events": helper_cfg.get("memory_access_events") or [],
            "call_site_states": helper_cfg.get("call_site_states") or [],
            "pool_events": helper_cfg.get("pool_events") or [],
            "transforms": helper_cfg.get("transforms") or [],
            "boundaries": helper_cfg.get("boundaries") or [],
            "unknown_transitions": helper_cfg.get("unknown_transitions") or [],
            "unsupported_transitions": helper_cfg.get("unsupported_transitions") or [],
            "interpretation_limits": {
                "all_unlisted_registers_unknown": True,
                "caller_branch_and_argument_path_assumed_only_as_described": True,
                "callee_return_value_proven": False,
                "semantic_role": "UNRESOLVED",
            },
        })

    return {
        "schema": "sh705x-em43a-byte-producer-cfg-probe-v1",
        "target_rom_sha256": target_sha,
        "producer": {
            "reported_symbol": "sub_4CA70",
            "entry_pc": entry_pc,
            "entry_pc_hex": f"0x{entry_pc:05X}",
            "symbol_source": {
                "path": "EVIDENCE/osiris/EM43A_SUB4B3E8_DOWNSTREAM_R14_2026-12-11.md",
                "section": "§1 caller chunk 0x4AF84–0x4B090",
                "reported_call_site": "0x4B006 vicinity; L121656–L121667",
                "reported_argument": "extu.b r13,r4",
                "reported_return_use": "r0 byte stored to U8[FFFF1BF4] using r6=FFFF1BF0 plus 4",
                "source_is_prior_static_listing_analysis": True,
                "independently_replayed_here": False,
            },
        },
        "input_contract": {
            "decoded_rom_hash_checked": True,
            "known_positive_anchor_input": False,
            "uprev_crosswalk_input": False,
            "donor_input": False,
            "caller_argument_seeded": False,
            "return_value_inferred_from_unmodelled_callees": False,
            "candidate_added": False,
            "xml_emitted": False,
            "rom_modified": False,
        },
        "configuration": {
            "entry_pc": f"0x{entry_pc:05X}",
            "max_blocks": max_blocks,
            "max_instructions_per_block": max_instructions_per_block,
            "continue_after_unknown_callee": False,
            "initial_register_state": "all general-purpose registers unknown",
            "helper_effects_injected": False,
            "branch_predicates_injected": False,
        },
        "summary": {
            "cfg_block_count": len(blocks),
            "cfg_edge_count": len(cfg.get("edges") or []),
            "instruction_count": len(instructions),
            "return_instruction_candidate_count": len(return_candidates),
            "resolved_callee_cfg_count": len(resolved_callee_cfgs),
            "wrapper_continued_block_count": len(continued_blocks),
            "wrapper_continued_instruction_count": len(continued_instructions),
            "wrapper_continued_return_candidate_count": sum(1 for row in continued_instructions if row.get("return_instruction_candidate")),
            "downstream_helper_cfg_count": len(downstream_helper_cfgs),
            "memory_access_event_count": len(memory_events),
            "call_site_state_count": len(call_sites),
            "pool_event_count": len(pool_events),
            "transform_count": len(transforms),
            "boundary_count": len(boundaries),
            "unknown_transition_count": len(cfg.get("unknown_transitions") or []),
            "unsupported_transition_count": len(cfg.get("unsupported_transitions") or []),
            "candidate_count_added": 0,
            "xml_declarations_added": 0,
        },
        "blocks": blocks,
        "edges": cfg.get("edges") or [],
        "instructions": instructions,
        "return_instruction_candidates": return_candidates,
        "downstream_helper_cfgs": downstream_helper_cfgs,
        "wrapper_continuation_after_unknown_call": {
            "continue_after_unknown_callee": True,
            "blocks": continued_blocks,
            "edges": wrapper_continued_cfg.get("edges") or [],
            "instructions": continued_instructions,
            "call_site_states": wrapper_continued_cfg.get("call_site_states") or [],
            "boundaries": wrapper_continued_cfg.get("boundaries") or [],
            "unknown_transitions": wrapper_continued_cfg.get("unknown_transitions") or [],
            "interpretation_limit": "Continuation decodes later wrapper instructions but does not prove the unknown callee register effects or the wrapper return value.",
        },
        "resolved_callee_cfgs": resolved_callee_cfgs,
        "memory_access_events": memory_events,
        "call_site_states": call_sites,
        "pool_events": pool_events,
        "transforms": transforms,
        "boundaries": boundaries,
        "unknown_transitions": cfg.get("unknown_transitions") or [],
        "unsupported_transitions": cfg.get("unsupported_transitions") or [],
        "interpretation_limits": {
            "caller_register_r4_value_known": False,
            "producer_return_r0_value_proven": False,
            "producer_return_domain_proven": False,
            "runtime_value_at_FFFF1BF4_proven": False,
            "semantic_role": "UNRESOLVED",
            "object_extent_at_0C0768_proven": False,
        },
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rom", required=True, type=Path)
    ap.add_argument("--expected-sha256", required=True)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--entry-pc", default="0x4CA70")
    ap.add_argument("--max-blocks", type=int, default=128)
    ap.add_argument("--max-instructions-per-block", type=int, default=64)
    args = ap.parse_args()

    rom = args.rom.read_bytes()
    observed = _sha256(rom)
    if observed.lower() != args.expected_sha256.lower():
        raise SystemExit(f"ROM SHA-256 mismatch: expected {args.expected_sha256.lower()}, got {observed}")
    entry_pc = int(args.entry_pc, 0)
    report = build_producer_cfg_report(
        rom,
        entry_pc=entry_pc,
        max_blocks=args.max_blocks,
        max_instructions_per_block=args.max_instructions_per_block,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        "Producer CFG probe:",
        report["producer"]["reported_symbol"],
        report["producer"]["entry_pc_hex"],
        f"blocks={report['summary']['cfg_block_count']}",
        f"returns={report['summary']['return_instruction_candidate_count']}",
        f"calls={report['summary']['call_site_state_count']}",
        "candidate-added=0",
    )


if __name__ == "__main__":
    main()
