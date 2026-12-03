#!/usr/bin/env python3
"""WO70134 (V34): produce a bounded CFG diagnostic for the proven indirect jump.

Resolves only the pinned ``mov.l @(0x778A0,PC),R3`` -> ``jmp @R3`` at 0x7762C
in sub_77608, using the exact-ROM pinned jump target 0x792FC. The diagnostic
reports whether the target and the five reader records are reachable, without
relaxing register-state, delay-slot or function-boundary validation.

Output is additive evidence only; it never writes the ROM, A2L, XML or catalogue.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))

from lib.romtool.processors.sh705x import (  # noqa: E402
    build_bounded_cfg,
    classify_control_flow,
    decode_instruction,
    pool_reference_status,
)
from reader_trace_static_flow_adapter import (  # noqa: E402
    _EL19A_PROCESSOR_FAMILY,
    _EL19A_ROM_SHA256,
    proven_indirect_jump_targets_for_rom,
)

SCHEMA = "reader-trace-v34-indirect-jump-resolution-v1"
ROM_DEFAULT = Path("VERSA f501.bin")
OUT_DEFAULT = Path(
    "EVIDENCE/READER_TRACE_V0_1/WO70134_V34_sub77608_indirect_jump_resolution.json"
)
ENTRY_DEFAULT = 0x77608
JUMP_PC_DEFAULT = 0x7762C
TARGET_PC_DEFAULT = 0x792FC
LISTING_SHA256 = "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549"
READER_RECORDS = (0x77CC8, 0x77CE2, 0x78238, 0x77F70, 0x7804C)


def _u16(rom: bytes, pc: int) -> int:
    return struct.unpack(">H", rom[pc:pc + 2])[0]


def _u32(rom: bytes, pc: int) -> int:
    return struct.unpack(">I", rom[pc:pc + 4])[0]


def build_report(rom: bytes, entry_pc: int, jump_pc: int) -> dict:
    rom_sha256 = hashlib.sha256(rom).hexdigest()
    if rom_sha256 != _EL19A_ROM_SHA256:
        raise ValueError(
            f"ROM SHA-256 {rom_sha256} does not match pinned EL19A ROM "
            f"{_EL19A_ROM_SHA256}"
        )
    mov_l_pc = jump_pc - 2
    delay_pc = jump_pc + 2
    mov_l_word = _u16(rom, mov_l_pc)
    jump_word = _u16(rom, jump_pc)
    delay_word = _u16(rom, delay_pc)
    pool = pool_reference_status(rom, mov_l_pc, mov_l_word)
    if pool["status"] != "resolved":
        raise ValueError(f"pc-relative literal at 0x{mov_l_pc:05X} is unresolved")
    literal_pool_ea = ((mov_l_pc + 4) & ~3) + (mov_l_word & 0xFF) * 4
    literal_value = _u32(rom, literal_pool_ea)
    if literal_value != TARGET_PC_DEFAULT:
        raise ValueError(
            f"literal pool at 0x{literal_pool_ea:05X} is "
            f"0x{literal_value:08X}, not 0x{TARGET_PC_DEFAULT:05X}"
        )
    if int(pool["value"]) != TARGET_PC_DEFAULT:
        raise ValueError(
            f"pool_reference_status resolved 0x{int(pool['value']):05X}, "
            f"not 0x{TARGET_PC_DEFAULT:05X}"
        )
    if classify_control_flow(jump_word) != "indirect_jmp":
        raise ValueError(f"0x{jump_pc:05X} is not an indirect jmp")
    jump_fields = decode_instruction(jump_word)

    target_map = proven_indirect_jump_targets_for_rom(
        _EL19A_PROCESSOR_FAMILY, rom_sha256
    )
    if jump_pc not in target_map:
        raise ValueError("pinned jump target map does not contain the jump PC")

    cfg = build_bounded_cfg(
        rom,
        entry_pc,
        indirect_jump_targets_by_pc=target_map,
        max_blocks=64,
        max_instructions_per_block=64,
        default_evidence_ref="ev:lst-stage16",
    )
    decoded_pcs = {
        int(insn["pc"])
        for block in cfg["blocks"]
        for insn in block.get("instructions") or []
    }
    jump_edges = [
        edge for edge in cfg["edges"] if edge.get("relation") == "indirect_jump"
    ]
    resolved_edges = [
        edge for edge in jump_edges if edge.get("to_block") == f"blk-{TARGET_PC_DEFAULT:05X}"
    ]
    unresolved = [
        row for row in cfg["unknown_transitions"]
        if row.get("reason") == f"indirect-jump-unresolved-0x{jump_pc:05X}"
    ]
    conflicts = [
        row for row in cfg["unknown_transitions"]
        if row.get("reason", "").startswith(
            f"indirect-jump-target-conflict-0x{jump_pc:05X}"
        )
    ]
    target_block = next(
        (b for b in cfg["blocks"] if b["block_id"] == f"blk-{TARGET_PC_DEFAULT:05X}"),
        None,
    )
    continuation_cfg = build_bounded_cfg(
        rom,
        entry_pc,
        indirect_jump_targets_by_pc=target_map,
        max_blocks=512,
        max_instructions_per_block=256,
        default_evidence_ref="ev:lst-stage16",
        continue_after_unknown_callee=True,
    )
    continuation_pcs = {
        int(insn["pc"])
        for block in continuation_cfg["blocks"]
        for insn in block.get("instructions") or []
    }
    reader_rows = []
    for record_pc in READER_RECORDS:
        reader_rows.append({
            "record_ea": f"0x{record_pc:05X}",
            "decoded_in_cfg": record_pc in decoded_pcs,
            "decoded_with_unknown_callee_continuation": (
                record_pc in continuation_pcs
            ),
            "reachability": (
                "reachable_after_indirect_jump"
                if record_pc in continuation_pcs and resolved_edges
                else (
                    "reachable_only_with_unknown_callee_continuation"
                    if record_pc in decoded_pcs
                    else "not_reached_by_bounded_cfg"
                )
            ),
        })
    return {
        "schema": SCHEMA,
        "work_order": "WO70134",
        "processor_family": _EL19A_PROCESSOR_FAMILY,
        "target_rom": "EL19A F501",
        "rom_sha256": rom_sha256,
        "source_listing_sha256": LISTING_SHA256,
        "evidence_status": "pinned_exact_rom_and_pinned_listing",
        "pinned_sequence": [
            {
                "pc": f"0x{mov_l_pc:05X}",
                "word_hex": f"0x{mov_l_word:04X}",
                "role": "mov.l_literal_load",
                "literal_pool_ea": f"0x{literal_pool_ea:05X}",
                "literal_value_hex": f"0x{literal_value:08X}",
            },
            {
                "pc": f"0x{jump_pc:05X}",
                "word_hex": f"0x{jump_word:04X}",
                "role": classify_control_flow(jump_word),
                "branch_register": f"R{jump_fields.n}",
            },
            {
                "pc": f"0x{delay_pc:05X}",
                "word_hex": f"0x{delay_word:04X}",
                "role": "delay_slot",
                "delay_slot_is_nop": delay_word == 0x0009,
            },
            {
                "pc": f"0x{TARGET_PC_DEFAULT:05X}",
                "word_hex": f"0x{_u16(rom, TARGET_PC_DEFAULT):04X}",
                "role": "proven_jump_target_inside_sub_77608",
            },
        ],
        "cfg": {
            "entry_pc": f"0x{entry_pc:05X}",
            "max_blocks": 64,
            "max_instructions_per_block": 64,
            "block_count": len(cfg["blocks"]),
            "edge_count": len(cfg["edges"]),
            "decoded_instruction_count": len(decoded_pcs),
            "boundary_count": len(cfg["boundaries"]),
            "unknown_transition_count": len(cfg["unknown_transitions"]),
            "indirect_jump_unresolved_count": len(unresolved),
            "indirect_jump_target_conflict_count": len(conflicts),
            "delay_slot_edge_present": any(
                edge.get("kind") == "delay_slot"
                and edge.get("to_block") == f"slot-{delay_pc:05X}"
                for edge in cfg["edges"]
            ),
            "remaining_unknown_transitions": [
                {
                    "at_pc": f"0x{int(row['at_pc']):05X}" if row.get("at_pc") is not None else None,
                    "reason": row.get("reason"),
                }
                for row in cfg["unknown_transitions"]
            ],
        },
        "indirect_jump_resolution": {
            "jump_pc": f"0x{jump_pc:05X}",
            "register_target_known_at_jump": target_map[jump_pc].get("target_ea")
            is not None,
            "proven_target_ea": f"0x{int(target_map[jump_pc]['target_ea']):05X}",
            "target_basis": target_map[jump_pc].get("target_basis"),
            "caller_function": target_map[jump_pc].get("caller_function"),
            "transfer_register": f"R{int(target_map[jump_pc].get('transfer_register', jump_fields.n))}",
            "literal_pool_ea": (
                f"0x{int(target_map[jump_pc]['literal_pool_ea']):05X}"
                if target_map[jump_pc].get("literal_pool_ea") is not None else None
            ),
            "literal_value": (
                f"0x{int(target_map[jump_pc]['literal_value']):05X}"
                if target_map[jump_pc].get("literal_value") is not None else None
            ),
            "function_region": (
                [
                    f"0x{int(target_map[jump_pc]['function_region'][0]):05X}",
                    f"0x{int(target_map[jump_pc]['function_region'][1]):05X}",
                ]
                if target_map[jump_pc].get("function_region") else None
            ),
            "evidence_class": target_map[jump_pc].get("evidence_class"),
            "evidence_source": target_map[jump_pc].get("evidence_source"),
            "evidence_refs": list(target_map[jump_pc].get("evidence_refs") or ()),
            "target_block_present": target_block is not None,
            "target_block_exit_kind": (
                target_block.get("exit_kind") if target_block else None
            ),
            "resolved_edge_count": len(resolved_edges),
            "unresolved_transition_count": len(unresolved),
            "conflict_boundary_count": len(conflicts),
        },
        "continuation_probe": {
            "description": (
                "Larger-budget CFG with continue_after_unknown_callee=True; "
                "unproven callees are explored only as explicitly unresolved "
                "paths with all GPR/GBR state invalidated."
            ),
            "max_blocks": 512,
            "max_instructions_per_block": 256,
            "block_count": len(continuation_cfg["blocks"]),
            "reader_records_reached": sum(
                1 for pc in READER_RECORDS if pc in continuation_pcs
            ),
        },
        "reader_records": reader_rows,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROM_DEFAULT)
    parser.add_argument("--entry-pc", type=lambda v: int(v, 0), default=ENTRY_DEFAULT)
    parser.add_argument("--jump-pc", type=lambda v: int(v, 0), default=JUMP_PC_DEFAULT)
    parser.add_argument("--output", type=Path, default=OUT_DEFAULT)
    args = parser.parse_args(argv)
    rom = args.rom.read_bytes()
    report = build_report(rom, args.entry_pc, args.jump_pc)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        f"V34: jump 0x{args.jump_pc:05X} -> "
        f"{report['indirect_jump_resolution']['proven_target_ea']}, "
        f"resolved_edges={report['indirect_jump_resolution']['resolved_edge_count']}, "
        f"reader_reachable_strict="
        f"{sum(1 for r in report['reader_records'] if r['decoded_in_cfg'])}/"
        f"{len(report['reader_records'])}, "
        f"reader_reachable_continuation="
        f"{report['continuation_probe']['reader_records_reached']}/"
        f"{len(report['reader_records'])}"
    )
    print(f"Wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
