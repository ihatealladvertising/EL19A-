#!/usr/bin/env python3
"""Rebuild CFG evidence around an alias-mapped unresolved direct indexed read."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from lib.romtool.processors.sh705x import build_bounded_cfg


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


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def resolve_alias_address(alias_map: dict, target_sha: str, ram_ea: int) -> dict:
    """Translate one RAM EA only through a matching, explicit, image-pinned alias."""
    pinned = str(alias_map.get("target_rom_sha256") or "").lower()
    if pinned != target_sha.lower():
        raise ValueError("alias-map target hash does not match decoded ROM")
    matches = []
    for row in alias_map.get("aliases") or []:
        start = _number(row.get("source_start"))
        end = _number(row.get("source_end_exclusive"))
        backing = _number(row.get("backing_start"))
        delta = _number(row.get("rom_ea_to_file_offset_delta"))
        if None in (start, end, backing, delta):
            continue
        if start <= ram_ea < end:
            matches.append((row, start, backing, delta))
    if len(matches) != 1:
        raise ValueError(f"expected exactly one matching RAM alias, found {len(matches)}")
    row, start, backing, delta = matches[0]
    if row.get("backing_space") != "ROM_EA":
        raise ValueError("the selected alias backing space is not ROM_EA")
    backing_rom_ea = backing + (ram_ea - start)
    file_offset = backing_rom_ea + delta
    return {
        "alias_id": row.get("id"),
        "source_ram_ea": f"0x{ram_ea:08X}",
        "backing_rom_ea": f"0x{backing_rom_ea:06X}",
        "file_offset": file_offset,
        "translation_delta": delta,
        "translation_basis": "explicit_rom_ea_to_file_offset_delta",
        "alias_provenance": row.get("provenance") or {},
    }


def _block_containing(blocks: list[dict], pc: int) -> dict | None:
    for block in blocks:
        for insn in block.get("instructions") or []:
            if _number(insn.get("pc")) == pc:
                return block
    return None


def _predecessor_closure(block_id: str, edges: list[dict]) -> set[str]:
    reverse: dict[str, list[str]] = {}
    for edge in edges:
        src, dst = edge.get("from_block"), edge.get("to_block")
        if src and dst:
            reverse.setdefault(str(dst), []).append(str(src))
    seen = {block_id}
    queue = [block_id]
    while queue:
        current = queue.pop(0)
        for predecessor in reverse.get(current, []):
            if predecessor not in seen:
                seen.add(predecessor)
                queue.append(predecessor)
    return seen


def build_reader_cfg_report(
    rom: bytes,
    reader_evidence: dict,
    alias_map: dict,
    *,
    max_blocks: int = 96,
    max_instructions_per_block: int = 64,
) -> dict:
    target_sha = _sha256(rom)
    target = reader_evidence.get("target") or {}
    if str(target.get("decoded_rom_sha256") or "").lower() != target_sha:
        raise ValueError("reader evidence target hash does not match supplied ROM")
    if str(alias_map.get("target_rom_sha256") or "").lower() != target_sha:
        raise ValueError("alias map target hash does not match supplied ROM")

    obs = reader_evidence.get("scanner_observation") or {}
    source = obs.get("source_memory_event") or {}
    entry_pc = _number(obs.get("function_entry_pc"))
    reader_pc = _number(obs.get("reader_pc"))
    base_ram_ea = _number(obs.get("source_ram_base_value"))
    if None in (entry_pc, reader_pc, base_ram_ea):
        raise ValueError("reader evidence is missing the function, reader, or RAM base address")
    if source.get("addressing_mode") != "indexed" or source.get("index_register") != "R0":
        raise ValueError("the supplied evidence is not the expected unresolved R0-indexed read")
    if source.get("index_register_value_before_access") is not None:
        raise ValueError("the evidence no longer describes an unresolved index register")

    translation = resolve_alias_address(alias_map, target_sha, base_ram_ea)
    expected_offset = _number(obs.get("object_base_file_offset"))
    if expected_offset is None or translation["file_offset"] != expected_offset:
        raise ValueError("explicit alias translation does not reproduce the scanner backing offset")
    if translation["alias_id"] != obs.get("ram_alias_id"):
        raise ValueError("reader observation alias ID does not match the alias map")

    cfg = build_bounded_cfg(
        rom,
        entry_pc,
        max_blocks=max_blocks,
        max_instructions_per_block=max_instructions_per_block,
        default_evidence_ref=f"ev:reader-cfg:{reader_evidence.get('evidence_id')}",
        continue_after_unknown_callee=False,
    )
    blocks = cfg.get("blocks") or []
    edges = cfg.get("edges") or []
    focus_block = _block_containing(blocks, reader_pc)
    if focus_block is None:
        raise ValueError(f"CFG did not decode the pinned reader instruction 0x{reader_pc:05X}")
    focus_id = str(focus_block.get("block_id") or "")
    path_block_ids = _predecessor_closure(focus_id, edges)
    path_blocks = sorted(
        [row for row in blocks if str(row.get("block_id") or "") in path_block_ids],
        key=lambda row: (_number(row.get("start_pc")) or -1, str(row.get("block_id") or "")),
    )
    path_edges = [
        row for row in edges
        if str(row.get("from_block") or "") in path_block_ids
        and str(row.get("to_block") or "") in path_block_ids
    ]
    memory_events = [
        row for row in (cfg.get("memory_access_events") or [])
        if _number(row.get("function_entry_pc")) == entry_pc
    ]
    focus_events = [row for row in memory_events if _number(row.get("instruction_pc")) == reader_pc]
    if not focus_events:
        raise ValueError("CFG instruction decoded but did not reproduce a memory-access event at the pinned PC")

    primary = focus_events[0]
    cfg_base = _number(primary.get("base_register_value_before_access"))
    cfg_index = _number(primary.get("index_register_value_before_access"))
    event_match = (
        primary.get("access") == source.get("access")
        and primary.get("addressing_mode") == source.get("addressing_mode")
        and primary.get("base_register") == source.get("base_register")
        and primary.get("index_register") == source.get("index_register")
        and cfg_base == base_ram_ea
        and primary.get("width_bytes") == source.get("width_bytes")
    )
    path_instructions = []
    for block in path_blocks:
        for insn in block.get("instructions") or []:
            path_instructions.append({
                "block_id": block.get("block_id"),
                "pc": insn.get("pc"),
                "pc_hex": f"0x{int(insn['pc']):05X}" if isinstance(insn.get("pc"), int) else None,
                "word_hex": insn.get("word_hex"),
                "decode_status": insn.get("decode_status"),
                "fields": insn.get("fields"),
                "delay_slot_of_pc": insn.get("delay_slot_of_pc"),
            })
    path_instructions.sort(key=lambda row: (_number(row.get("pc")) or -1, row.get("block_id") or ""))

    return {
        "schema": "sh705x-unresolved-indexed-reader-cfg-probe-v1",
        "target_rom_sha256": target_sha,
        "reader_evidence_id": reader_evidence.get("evidence_id"),
        "source_artifact": reader_evidence.get("source_artifact") or {},
        "input_contract": {
            "seed_source": "independently emitted direct-reader observation",
            "expected_positive_anchor_input": False,
            "object_crosswalk_input": False,
            "donor_input": False,
            "candidate_added": False,
            "xml_emitted": False,
            "rom_modified": False,
        },
        "alias_translation": translation,
        "reader_instruction": {
            "function_entry_pc": entry_pc,
            "function_entry_hex": f"0x{entry_pc:05X}",
            "reader_pc": reader_pc,
            "reader_pc_hex": f"0x{reader_pc:05X}",
            "instruction_word_hex": source.get("word_hex"),
            "instruction_mnemonic": obs.get("instruction_mnemonic"),
            "address_expression": source.get("address_expression"),
            "base_register": source.get("base_register"),
            "base_ram_ea": f"0x{base_ram_ea:08X}",
            "index_register": source.get("index_register"),
            "index_register_value": source.get("index_register_value_before_access"),
            "index_register_origin": source.get("index_register_origin_before_access"),
            "effective_ea": source.get("effective_data_ea"),
            "effective_ea_resolved": source.get("effective_data_ea") is not None,
            "load_width_bytes": source.get("width_bytes"),
            "signedness": source.get("signedness"),
            "load_extension": source.get("load_extension"),
            "path_state_id_in_source_scan": source.get("path_state_id"),
            "source_scan_path_confidence": source.get("path_confidence"),
            "cfg_reproduction_match": event_match,
            "cfg_base_ram_ea": f"0x{cfg_base:08X}" if cfg_base is not None else None,
            "cfg_index_register_value": cfg_index,
            "cfg_effective_ea": primary.get("effective_data_ea"),
        },
        "cfg_configuration": {
            "entry_pc": f"0x{entry_pc:05X}",
            "max_blocks": max_blocks,
            "max_instructions_per_block": max_instructions_per_block,
            "continue_after_unknown_callee": False,
            "no_helper_effect_summaries_injected": True,
            "no_branch_predicates_injected": True,
        },
        "summary": {
            "cfg_block_count": len(blocks),
            "predecessor_closure_block_count": len(path_blocks),
            "predecessor_closure_edge_count": len(path_edges),
            "function_memory_access_event_count": len(memory_events),
            "focus_instruction_event_count": len(focus_events),
            "function_boundary_count": len(cfg.get("boundaries") or []),
            "unresolved_transition_count": len(cfg.get("unknown_transitions") or []),
            "unsupported_transition_count": len(cfg.get("unsupported_transitions") or []),
            "r0_resolved_at_reader": cfg_index is not None,
            "candidate_count_added": 0,
            "xml_declarations_added": 0,
        },
        "predecessor_closure_blocks": path_blocks,
        "predecessor_closure_edges": path_edges,
        "predecessor_closure_instructions": path_instructions,
        "function_memory_access_events": memory_events,
        "reader_memory_access_events": focus_events,
        "transforms": cfg.get("transforms") or [],
        "pool_events": cfg.get("pool_events") or [],
        "call_site_states": cfg.get("call_site_states") or [],
        "cfg_boundaries": cfg.get("boundaries") or [],
        "unknown_transitions": cfg.get("unknown_transitions") or [],
        "unsupported_transitions": cfg.get("unsupported_transitions") or [],
        "interpretation_limits": {
            "index_register_value_inferred": False,
            "object_extent_inferred": False,
            "candidate_or_xml_promoted": False,
            "physical_semantics": "UNRESOLVED",
        },
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rom", required=True, type=Path)
    ap.add_argument("--reader-evidence", required=True, type=Path)
    ap.add_argument("--alias-map", required=True, type=Path)
    ap.add_argument("--expected-sha256", required=True)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--max-blocks", type=int, default=96)
    ap.add_argument("--max-instructions-per-block", type=int, default=64)
    args = ap.parse_args()

    rom = args.rom.read_bytes()
    observed = _sha256(rom)
    if observed.lower() != args.expected_sha256.lower():
        raise SystemExit(f"ROM SHA-256 mismatch: expected {args.expected_sha256.lower()}, got {observed}")
    evidence = json.loads(args.reader_evidence.read_text(encoding="utf-8"))
    alias_map = json.loads(args.alias_map.read_text(encoding="utf-8"))
    report = build_reader_cfg_report(
        rom, evidence, alias_map,
        max_blocks=args.max_blocks,
        max_instructions_per_block=args.max_instructions_per_block,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        "Reader CFG probe:",
        report["reader_instruction"]["reader_pc_hex"],
        "matched=" + str(report["reader_instruction"]["cfg_reproduction_match"]),
        "R0-resolved=" + str(report["summary"]["r0_resolved_at_reader"]),
        "closure-blocks=" + str(report["summary"]["predecessor_closure_block_count"]),
        "candidates-added=0",
    )


if __name__ == "__main__":
    main()
