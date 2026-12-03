#!/usr/bin/env python3
"""Diagnose caller-entry CFG reachability and join linear static-flow evidence.

Linear evidence remains non-path-sensitive corroboration, never target proof.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import re
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import build_static_indices
from export_reader_trace_batch import (
    EXPECTED_ROM_SHA256,
    build_function_entry_index,
    build_per_call_records,
    normalize_address,
    write_tsv,
)
from lib.romtool.processors.sh705x import build_bounded_cfg
from reader_trace_listing_source import (
    DEFAULT_MEMBER,
    EXPECTED_ARCHIVE_SHA256,
    EXPECTED_MEMBER_SHA256,
    extract_verified_member,
)
from reader_trace_static_flow_adapter import (
    proven_helper_effects_for_rom,
    proven_indirect_call_targets_for_rom,
    proven_indirect_jump_targets_for_rom,
)

ROM_DEFAULT = Path("VERSA f501.bin")
ARCHIVE_DEFAULT = Path("EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip")
CATALOGUE_DEFAULT = Path("CALIBRATIONS/discovered_tables_catalog.csv")
EXPORT_DEFAULT = Path("EVIDENCE/V6_FIRST_CLASS_DONOR_2026-11-27/el19a_current_377_per_call_export.json.gz")
PRIOR_BATCH_DEFAULT = Path("EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_V2")
OUT_DEFAULT = Path("EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V1")
_RAM_RE = re.compile(r"FFFF[0-9A-Fa-f]{4}")

# Exact-image embedded entries that share IDA's enclosing symbol with an earlier
# returning routine. Keys are canonical reader call PCs; values are (entry label,
# entry PC). These overrides are supplied only after run() pins the exact EL19A ROM.
CALLER_ENTRY_OVERRIDES = {
    **{pc: ("loc_472DC", 0x472DC) for pc in (
        0x4734C, 0x47386, 0x473C0, 0x47430, 0x4756A, 0x475CA, 0x4761E,
    )},
    **{pc: ("loc_695FC", 0x695FC) for pc in (0x69622, 0x6968E)},
    0x68D58: ("loc_68CD0", 0x68CD0),
}

# Bounded limits are raised only for callers proven to have exhausted their prior cap.
TARGET_ENTRY_MAX_BLOCKS = {
    0x5FA70: 4096,
    0xBF814: 1024,
}



def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def pc_int(value: Any) -> int:
    if isinstance(value, bool):
        raise ValueError("boolean is not a program counter")
    if isinstance(value, int):
        return value
    raw = str(value).strip()
    return int(raw[2:] if raw.lower().startswith("0x") else raw, 16)


def pc_text(value: Any) -> str:
    return "0x%05X" % pc_int(value)


def ram_text(value: Any) -> str:
    number = int(value)
    if 0xFFFF0000 <= number <= 0xFFFFFFFF:
        return "FFFF%04X" % (number & 0xFFFF)
    return "0x%05X" % number


def read_sites(ram_readers: Mapping[int, Sequence[Any]], ea: int) -> List[Dict[str, str]]:
    sites = []
    for item in ram_readers.get(int(ea), []):
        try:
            read_pc, function = item[0], item[1]
        except (IndexError, TypeError):
            continue
        sites.append({"read_pc": pc_text(read_pc), "function": str(function or "unknown")})
    return sites


def serialize_linear_calls(
    cat_calls: Mapping[int, Sequence[Mapping[str, Any]]],
    ram_readers: Mapping[int, Sequence[Any]],
) -> List[Dict[str, Any]]:
    """Serialize all catalogue reader calls and their query/destination observations."""
    rows: List[Dict[str, Any]] = []
    for target_ea, calls in sorted(cat_calls.items()):
        for call in calls:
            queries = []
            for expression in call.get("q_inputs") or []:
                value = str(expression)
                query = {"expression": value, "ram_sources": []}
                for token in _RAM_RE.findall(value):
                    source_ea = int(token, 16)
                    query["ram_sources"].append({
                        "ram_ea": token.upper(),
                        "reader_sites": read_sites(ram_readers, source_ea),
                    })
                queries.append(query)

            destinations = []
            for destination in call.get("dests") or []:
                if len(destination) < 5:
                    continue
                ea, width, write_pc, instruction, tainted = destination[:5]
                destinations.append({
                    "ram_ea": ram_text(ea),
                    "width": str(width).lower(),
                    "write_pc": pc_text(write_pc),
                    "instruction": str(instruction),
                    "tainted": bool(tainted),
                    "downstream_reader_sites": read_sites(ram_readers, int(ea)),
                })

            rows.append({
                "target_ea": normalize_address(int(target_ea)),
                "call_pc": pc_text(call.get("reader_pc")),
                "caller_function": str(call.get("func") or call.get("function") or "unknown"),
                "helper": str(call.get("helper") or "unknown"),
                "query_inputs": queries,
                "destinations": destinations,
                "evidence_class": "linear_static_flow_corroboration",
                "analysis": "build_static_indices.full_rom_analysis",
                "path_sensitive": False,
                "is_target_proof": False,
            })
    rows.sort(key=lambda row: (
        row["target_ea"], row["call_pc"], row["caller_function"], row["helper"]
    ))
    return rows


def join_linear_calls(
    records: List[Dict[str, Any]],
    linear_rows: Sequence[Mapping[str, Any]],
) -> Dict[str, int]:
    """Join on exact table EA plus call PC, preserving one-to-many matches."""
    by_key: Dict[Tuple[str, str], List[Mapping[str, Any]]] = defaultdict(list)
    for row in linear_rows:
        key = (normalize_address(row["target_ea"]), pc_text(row["call_pc"]))
        by_key[key].append(row)

    matched_records = matched_rows = query_records = query_rows = 0
    dest_records = dest_rows = tainted_dest_rows = 0
    for record in records:
        try:
            key = (
                normalize_address(record.get("target_ea")),
                pc_text(record.get("call_pc")),
            )
        except (TypeError, ValueError):
            key = None
        matches = [dict(row) for row in by_key.get(key, [])] if key else []
        record["linear_static_flow_matches"] = matches
        record["linear_static_flow_match_count"] = len(matches)
        record["linear_static_flow_status"] = (
            "EXACT_TABLE_EA_AND_CALL_PC_MATCH" if matches else "NO_EXACT_LINEAR_TRACE_MATCH"
        )
        if matches:
            matched_records += 1
            matched_rows += len(matches)

        query_count = sum(len(row.get("query_inputs") or []) for row in matches)
        destinations = [
            item
            for row in matches
            for item in (row.get("destinations") or [])
        ]
        query_rows += query_count
        dest_rows += len(destinations)
        tainted_dest_rows += sum(1 for item in destinations if item.get("tainted"))
        query_records += int(query_count > 0)
        dest_records += int(bool(destinations))

    return {
        "linear_source_call_rows": len(linear_rows),
        "records_with_exact_linear_match": matched_records,
        "exact_linear_match_rows": matched_rows,
        "records_with_query_inputs": query_records,
        "query_input_rows": query_rows,
        "records_with_destinations": dest_records,
        "destination_rows": dest_rows,
        "tainted_destination_rows": tainted_dest_rows,
    }


def _instruction_pc(row: Mapping[str, Any]) -> Optional[int]:
    """Read a decoded instruction PC or the CFG call-site state's call_pc."""
    value = row.get("pc")
    if value is None:
        value = row.get("call_pc")
    try:
        return pc_int(value)
    except (TypeError, ValueError):
        return None


def _row_opcode_word(row: Any, rom: bytes) -> Optional[int]:
    """Read the 16-bit SH-2 opcode word for a parsed listing row."""
    if isinstance(row, Sequence) and not isinstance(row, (str, bytes)) and len(row) >= 2:
        raw = row[1]
        if isinstance(raw, (bytes, bytearray)) and len(raw) >= 2:
            return (raw[0] << 8) | raw[1]
    try:
        pc = int(row[0])
    except (IndexError, TypeError, ValueError):
        return None
    if 0 <= pc and pc + 2 <= len(rom):
        return (rom[pc] << 8) | rom[pc + 1]
    return None


def _is_stack_prologue_word(word: Optional[int]) -> bool:
    """Return True for SH-2 callee-save stack-push prologue instructions."""
    if word is None:
        return False
    if word in (0x4F22, 0x4F13, 0x4F12, 0x4F02):  # sts.l pr/macl/mach or stc.l gbr @-r15
        return True
    if (word & 0xFF0F) == 0x2F06 and ((word >> 4) & 0xF) >= 8:  # mov.l r8..r14, @-r15
        return True
    return False


def find_post_rts_subroutine_entries(
    fn_rows: Sequence[Any],
    rom: bytes,
    primary_entry_pc: int,
    primary_decoded_pcs: set[int],
) -> List[Tuple[int, str]]:
    """Find candidate post-RTS subroutine entries inside a multi-routine listing symbol.

    A candidate entry is emitted only after an ``rts`` + delay-slot boundary has
    been crossed inside the same ``sub_*`` block and only at instructions not
    already decoded by the primary CFG. Entries require either an explicit SH-2
    callee-save prologue word or the first instruction after a literal-pool/data gap.
    """
    candidates: List[Tuple[int, str]] = []
    seen_entries: set[int] = set()
    last_rts_ea: Optional[int] = None
    prev_end: Optional[int] = None

    for row in sorted(fn_rows, key=lambda item: int(item[0])):
        try:
            ea = int(row[0])
        except (IndexError, TypeError, ValueError):
            continue
        raw = row[1] if len(row) >= 2 and isinstance(row[1], (bytes, bytearray)) else b""
        word = _row_opcode_word(row, rom)
        insn_len = len(raw) if len(raw) >= 2 else 2

        if (
            ea > primary_entry_pc
            and ea not in primary_decoded_pcs
            and ea not in seen_entries
            and last_rts_ea is not None
            and ea >= last_rts_ea + 4
        ):
            has_gap = prev_end is not None and ea > prev_end
            if _is_stack_prologue_word(word):
                candidates.append((ea, "post_rts_stack_prologue"))
                seen_entries.add(ea)
                last_rts_ea = None
            elif has_gap:
                candidates.append((ea, "post_rts_pool_gap"))
                seen_entries.add(ea)
                last_rts_ea = None

        if word == 0x000B:  # rts
            last_rts_ea = ea
        prev_end = ea + insn_len

    return candidates


def _classify_call_states(
    cfg: Optional[Mapping[str, Any]],
    call_pc: int,
) -> Tuple[bool, List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    blocks = list((cfg or {}).get("blocks") or [])
    instructions = [
        instruction
        for block in blocks
        for instruction in (block.get("instructions") or [])
    ]
    call_decoded = any(_instruction_pc(instruction) == call_pc for instruction in instructions)
    call_states = [
        dict(state)
        for state in (cfg or {}).get("call_site_states", [])
        if _instruction_pc(state) == call_pc
    ]
    unresolved_callee_states = [
        state for state in call_states
        if state.get("unresolved_callee_ancestry")
        or state.get("path_status") == "unresolved_callee_return_path"
    ]
    proven_states = [
        state for state in call_states
        if not (
            state.get("unresolved_callee_ancestry")
            or state.get("path_status") in ("unresolved_callee_return_path", "unresolved_back_edge")
            or state.get("path_basis") == "unresolved"
            or state.get("path_confidence") == "unknown"
        )
    ]
    unresolved_other_states = [
        state for state in call_states
        if state not in proven_states and state not in unresolved_callee_states
    ]
    return call_decoded, call_states, proven_states, unresolved_callee_states, unresolved_other_states


def diagnose_cfg(
    rom: bytes,
    records: List[Dict[str, Any]],
    code_lines: Sequence[Any],
    *,
    helper_effects: Optional[Mapping[int, Mapping[str, Any]]] = None,
    indirect_call_targets: Optional[Mapping[int, Mapping[str, Any]]] = None,
    indirect_jump_targets: Optional[Mapping[int, Mapping[str, Any]]] = None,
    cfg_builder=None,
    max_blocks: int = 512,
    max_instructions: int = 256,
    continue_after_unknown_callee: bool = False,
    recover_post_rts_subroutines: bool = True,
    caller_entry_overrides: Optional[Mapping[int, Tuple[str, int]]] = None,
    max_blocks_by_entry: Optional[Mapping[int, int]] = None,
) -> Tuple[Dict[str, int], List[Dict[str, Any]]]:
    """Build one bounded CFG per caller and report exact call-PC reachability."""
    function_by_pc, entry_by_function = build_function_entry_index(code_lines)
    rows_by_function: Dict[str, List[Any]] = defaultdict(list)
    for row in code_lines:
        if not isinstance(row, Sequence) or isinstance(row, (str, bytes)) or len(row) < 5:
            continue
        fn = str(row[4] or "").strip()
        if fn and fn.casefold() not in {"unknown", "none"}:
            rows_by_function[fn].append(row)

    builder = cfg_builder or build_bounded_cfg
    cache: Dict[Tuple[str, int], Mapping[str, Any]] = {}
    post_rts_cache: Dict[Tuple[str, int], List[Tuple[int, str]]] = {}
    decoded_pcs_cache: Dict[Tuple[str, int], set[int]] = {}
    function_rows: Dict[str, Dict[str, Any]] = {}
    mapped = exact = decoded_without_state = not_decoded = 0
    reached = candidate_after_unknown_callee = other_unresolved_path = 0
    post_rts_exact = post_rts_reached = post_rts_cand = post_rts_other = 0
    state_rows = unresolved_callee_state_rows = 0
    explicit_entry_reached = explicit_entry_exact = 0
    explicit_entry_candidate = explicit_entry_other = 0

    def _get_cfg(fn_name: str, start_pc: int) -> Mapping[str, Any]:
        key = (fn_name, start_pc)
        if key not in cache:
            entry_max_blocks = int((max_blocks_by_entry or {}).get(start_pc, max_blocks))
            if entry_max_blocks < 1:
                raise ValueError("max_blocks_by_entry values must be positive")
            cache[key] = builder(
                rom,
                start_pc,
                helper_effects_by_ea=dict(helper_effects or {}),
                indirect_call_targets_by_pc=dict(indirect_call_targets or {}),
                indirect_jump_targets_by_pc=dict(indirect_jump_targets or {}),
                max_blocks=entry_max_blocks,
                max_instructions_per_block=max_instructions,
                default_evidence_ref="ev:cfg-backend-decode",
                continue_after_unknown_callee=continue_after_unknown_callee,
            )
            decoded_pcs_cache[key] = {
                pc
                for blk in (cache[key].get("blocks") or [])
                for insn in (blk.get("instructions") or [])
                for pc in (_instruction_pc(insn),)
                if pc is not None
            }
        return cache[key]

    for record in records:
        try:
            call_pc = pc_int(record.get("call_pc"))
        except (TypeError, ValueError):
            call_pc = -1
        listing_function = function_by_pc.get(call_pc)
        override = (caller_entry_overrides or {}).get(call_pc)
        explicit_entry = override is not None
        if explicit_entry:
            function, entry = str(override[0]), int(override[1])
            entry_basis = "explicit_embedded_entry"
        else:
            function = listing_function
            entry = entry_by_function.get(function) if function else None
            entry_basis = "primary_function_entry"
        record["caller_function"] = function
        record["caller_listing_function"] = listing_function or ""
        record["caller_entry_pc"] = pc_text(entry) if entry is not None else ""
        record["entry_basis"] = entry_basis
        record["caller_subroutine_entry_pc"] = record["caller_entry_pc"]

        cfg = None
        if function and entry is not None:
            mapped += 1
            cfg = _get_cfg(function, entry)

        call_decoded, call_states, proven_states, unresolved_callee_states, unresolved_other_states = (
            _classify_call_states(cfg, call_pc)
        )
        effective_cfg = cfg
        recovered_basis: Optional[str] = None
        recovered_entry_pc: Optional[int] = None

        if (
            recover_post_rts_subroutines
            and not explicit_entry
            and function
            and entry is not None
            and not call_states
            and call_pc > entry
        ):
            pkey = (function, entry)
            if pkey not in post_rts_cache:
                post_rts_cache[pkey] = find_post_rts_subroutine_entries(
                    rows_by_function.get(function, ()),
                    rom,
                    entry,
                    decoded_pcs_cache.get(pkey, set()),
                )
            for cand_pc, cand_basis in reversed(post_rts_cache[pkey]):
                if cand_pc > call_pc:
                    continue
                sub_cfg = _get_cfg(function, cand_pc)
                s_dec, s_states, s_prov, s_unres, s_other = _classify_call_states(sub_cfg, call_pc)
                if s_states:
                    call_decoded = s_dec
                    call_states = s_states
                    proven_states = s_prov
                    unresolved_callee_states = s_unres
                    unresolved_other_states = s_other
                    effective_cfg = sub_cfg
                    recovered_basis = cand_basis
                    recovered_entry_pc = cand_pc
                    record["entry_basis"] = "post_rts_subroutine_entry"
                    record["caller_subroutine_entry_pc"] = pc_text(cand_pc)
                    break

        state_rows += len(call_states)
        unresolved_callee_state_rows += len(unresolved_callee_states)
        if call_states:
            if recovered_basis is not None:
                post_rts_reached += 1
                if proven_states:
                    post_rts_exact += 1
                    status = "POST_RTS_SUBROUTINE_STATE_REACHED"
                elif unresolved_callee_states:
                    post_rts_cand += 1
                    status = "POST_RTS_SUBROUTINE_STATE_WITH_UNRESOLVED_CALLEE_RETURN"
                else:
                    post_rts_other += 1
                    status = "POST_RTS_SUBROUTINE_STATE_WITH_UNRESOLVED_PATH"
            elif explicit_entry:
                explicit_entry_reached += 1
                if proven_states:
                    explicit_entry_exact += 1
                    status = "EXPLICIT_EMBEDDED_ENTRY_STATE_REACHED"
                elif unresolved_callee_states:
                    explicit_entry_candidate += 1
                    status = "EXPLICIT_EMBEDDED_ENTRY_STATE_WITH_UNRESOLVED_CALLEE_RETURN"
                else:
                    explicit_entry_other += 1
                    status = "EXPLICIT_EMBEDDED_ENTRY_STATE_WITH_UNRESOLVED_PATH"
            else:
                reached += 1
                if proven_states:
                    exact += 1
                    status = "EXACT_CALL_SITE_STATE_REACHED"
                elif unresolved_callee_states:
                    candidate_after_unknown_callee += 1
                    status = "CALL_SITE_STATE_REACHED_WITH_UNRESOLVED_CALLEE_RETURN"
                else:
                    other_unresolved_path += 1
                    status = "CALL_SITE_STATE_REACHED_WITH_UNRESOLVED_PATH"
        elif call_decoded:
            decoded_without_state += 1
            status = "CALL_PC_DECODED_BUT_NO_CALL_STATE_EMITTED"
        elif cfg is None:
            not_decoded += 1
            status = "CALLER_FUNCTION_UNAVAILABLE"
        else:
            not_decoded += 1
            status = "CFG_DID_NOT_DECODE_CALL_PC"

        blocks = list((effective_cfg or {}).get("blocks") or [])
        instructions = [
            instruction
            for block in blocks
            for instruction in (block.get("instructions") or [])
        ]
        unknown = list((effective_cfg or {}).get("unknown_transitions") or [])
        unsupported = list((effective_cfg or {}).get("unsupported_transitions") or [])
        boundaries = list((effective_cfg or {}).get("boundaries") or [])
        diag = {
            "status": status,
            "entry_basis": record["entry_basis"],
            "post_rts_entry_kind": recovered_basis,
            "caller_subroutine_entry_pc": pc_text(recovered_entry_pc) if recovered_entry_pc is not None else record["caller_subroutine_entry_pc"],
            "effective_cfg_entry_pc": pc_text(recovered_entry_pc) if recovered_entry_pc is not None else record["caller_entry_pc"],
            "max_blocks": int((max_blocks_by_entry or {}).get(
                recovered_entry_pc if recovered_entry_pc is not None else (entry if entry is not None else -1),
                max_blocks,
            )),
            "at_block_cap": len(blocks) >= int((max_blocks_by_entry or {}).get(
                recovered_entry_pc if recovered_entry_pc is not None else (entry if entry is not None else -1),
                max_blocks,
            )),
            "call_pc_decoded": call_decoded,
            "matching_call_site_state_count": len(call_states),
            "matching_proven_call_site_state_count": len(proven_states),
            "matching_unresolved_callee_return_state_count": len(unresolved_callee_states),
            "matching_other_unresolved_path_state_count": len(unresolved_other_states),
            "block_count": len(blocks),
            "decoded_instruction_count": len(instructions),
            "unknown_transition_count": len(unknown),
            "unsupported_transition_count": len(unsupported),
            "boundary_count": len(boundaries),
            "merge_count": len((effective_cfg or {}).get("merges") or []),
            "first_unknown_transitions": unknown[:3],
            "all_unknown_transitions": unknown,
            "helper_memory_effect_boundaries": [
                boundary for boundary in boundaries
                if str(boundary.get("boundary_id", "")).startswith("helper-memory-effects-unresolved-")
            ],
            "first_unsupported_transitions": unsupported[:3],
        }
        record["caller_cfg_diagnostic"] = diag

        if function and function not in function_rows:
            p_blocks = list((cfg or {}).get("blocks") or [])
            p_insns = [insn for b in p_blocks for insn in (b.get("instructions") or [])]
            p_unknown = list((cfg or {}).get("unknown_transitions") or [])
            p_unsup = list((cfg or {}).get("unsupported_transitions") or [])
            p_bounds = list((cfg or {}).get("boundaries") or [])
            function_rows[function] = {
                "caller_function": function,
                "caller_entry_pc": record["caller_entry_pc"],
                "cfg_record_count": 0,
                "cfg_call_records_decoded": 0,
                "cfg_exact_call_states": 0,
                "cfg_candidate_call_states": 0,
                "cfg_other_unresolved_path_states": 0,
                "post_rts_subroutine_exact_states": 0,
                "post_rts_subroutine_candidate_states": 0,
                "explicit_embedded_entry_exact_states": 0,
                "explicit_embedded_entry_candidate_states": 0,
                "explicit_embedded_entry_other_unresolved_path_states": 0,
                "block_count": len(p_blocks),
                "decoded_instruction_count": len(p_insns),
                "unknown_transition_count": len(p_unknown),
                "unsupported_transition_count": len(p_unsup),
                "boundary_count": len(p_bounds),
                "merge_count": len((cfg or {}).get("merges") or []),
                "first_unknown_transitions": p_unknown[:3],
                "first_unsupported_transitions": p_unsup[:3],
            }
        if function:
            summary = function_rows[function]
            summary["cfg_record_count"] += 1
            summary["cfg_call_records_decoded"] += int(call_decoded)
            if recovered_basis is not None:
                summary["post_rts_subroutine_exact_states"] += len(proven_states)
                summary["post_rts_subroutine_candidate_states"] += len(unresolved_callee_states)
            elif explicit_entry:
                summary["explicit_embedded_entry_exact_states"] += len(proven_states)
                summary["explicit_embedded_entry_candidate_states"] += len(unresolved_callee_states)
                summary["explicit_embedded_entry_other_unresolved_path_states"] += len(unresolved_other_states)
            else:
                summary["cfg_exact_call_states"] += len(proven_states)
                summary["cfg_candidate_call_states"] += len(unresolved_callee_states)
                summary["cfg_other_unresolved_path_states"] += len(unresolved_other_states)

    counts = {
        "canonical_call_records": len(records),
        "records_with_caller_function": mapped,
        "unique_caller_functions": len({fn for fn, _ in cache}),
        "unique_cfg_entry_pcs": len(cache),
        "exact_call_site_states": exact,
        "call_site_states_reached_from_entry": reached,
        "candidate_call_site_states_after_unresolved_callee_return": candidate_after_unknown_callee,
        "call_site_states_with_other_unresolved_path": other_unresolved_path,
        "post_rts_subroutine_exact_call_site_states": post_rts_exact,
        "post_rts_subroutine_reached_from_entry": post_rts_reached,
        "post_rts_subroutine_candidate_after_unresolved_callee_return": post_rts_cand,
        "post_rts_subroutine_other_unresolved_path": post_rts_other,
        "explicit_embedded_entry_reached": explicit_entry_reached,
        "explicit_embedded_entry_exact_call_site_states": explicit_entry_exact,
        "explicit_embedded_entry_candidate_after_unresolved_callee_return": explicit_entry_candidate,
        "explicit_embedded_entry_other_unresolved_path": explicit_entry_other,
        "call_site_state_rows": state_rows,
        "candidate_call_site_state_rows_after_unresolved_callee_return": unresolved_callee_state_rows,
        "call_pcs_decoded_without_state": decoded_without_state,
        "call_pcs_not_decoded_from_entry": not_decoded,
        "total_cfg_blocks_by_function": sum(row["block_count"] for row in function_rows.values()),
        "total_cfg_instructions_by_function": sum(row["decoded_instruction_count"] for row in function_rows.values()),
        "functions_with_unsupported_transitions": sum(bool(row["unsupported_transition_count"]) for row in function_rows.values()),
        "functions_with_unknown_transitions": sum(bool(row["unknown_transition_count"]) for row in function_rows.values()),
    }
    return counts, [function_rows[name] for name in sorted(function_rows)]


def write_json(path: Path, document: Mapping[str, Any]) -> str:
    payload = json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(payload, encoding="utf-8", newline="\n")
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def run(args: argparse.Namespace) -> Dict[str, Any]:
    rom = args.rom.read_bytes()
    rom_sha = sha256_file(args.rom)
    if rom_sha.lower() != EXPECTED_ROM_SHA256:
        raise ValueError("EL19A ROM SHA-256 mismatch: %s" % rom_sha)

    listing_bytes, listing_source = extract_verified_member(
        args.listing_archive,
        member_name=DEFAULT_MEMBER,
        expected_archive_sha256=EXPECTED_ARCHIVE_SHA256,
        expected_member_sha256=EXPECTED_MEMBER_SHA256,
    )
    with tempfile.TemporaryDirectory(prefix="caller-entry-diagnostic-") as temp_dir:
        listing_path = Path(temp_dir) / "stage16.lst"
        listing_path.write_bytes(listing_bytes)
        code_lines = build_static_indices.parse_listing(str(listing_path), rom)

    with args.catalogue.open("r", encoding="utf-8", newline="") as stream:
        catalogue_rows = list(csv.DictReader(stream))
    _, ram_readers, ram_writers, cat_calls = build_static_indices.full_rom_analysis(
        list(code_lines), rom, catalogue_rows, set()
    )

    with gzip.open(args.production_export, "rt", encoding="utf-8") as stream:
        export_doc = json.load(stream)
    scans = export_doc.get("scans") or []
    if len(scans) != 1:
        raise ValueError("expected exactly one canonical production scan")

    records = build_per_call_records(scans[0], {}, {}, {})
    helper_effects = proven_helper_effects_for_rom("SH7058", rom_sha)
    helper_allowlist = getattr(args, "helper_effect_allowlist", None)
    if helper_allowlist is not None:
        # Staged analysis only: restrict the proven map to the named helper EAs so a
        # single helper can be evaluated without the other's summary applying.
        helper_effects = {
            ea: effect for ea, effect in helper_effects.items() if ea in set(helper_allowlist)
        }
    helper_exclude = getattr(args, "helper_effect_exclude", None)
    if helper_exclude:
        helper_effects = {
            ea: effect for ea, effect in helper_effects.items() if ea not in set(helper_exclude)
        }
    indirect_call_targets = proven_indirect_call_targets_for_rom("SH7058", rom_sha)
    indirect_jump_targets = proven_indirect_jump_targets_for_rom("SH7058", rom_sha)
    cfg_counts, function_rows = diagnose_cfg(
        rom,
        records,
        code_lines,
        helper_effects=helper_effects,
        indirect_call_targets=indirect_call_targets,
        indirect_jump_targets=indirect_jump_targets,
        max_blocks=args.max_blocks,
        max_instructions=args.max_instructions,
        continue_after_unknown_callee=True,
        caller_entry_overrides=CALLER_ENTRY_OVERRIDES,
        max_blocks_by_entry=TARGET_ENTRY_MAX_BLOCKS,
    )
    linear_rows = serialize_linear_calls(cat_calls, ram_readers)
    linear_counts = join_linear_calls(records, linear_rows)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    per_call_fields = [
        "record_id", "target_ea", "call_pc", "helper_ea", "helper_kind",
        "caller_function", "caller_listing_function", "caller_entry_pc", "entry_basis", "caller_subroutine_entry_pc",
        "cfg_status", "cfg_call_pc_decoded",
        "cfg_block_count", "cfg_instruction_count", "cfg_unknown_transition_count",
        "cfg_unsupported_transition_count", "cfg_boundary_count",
        "linear_static_flow_status", "linear_static_flow_match_count",
        "linear_static_flow_matches", "caller_cfg_diagnostic",
    ]
    per_call_rows = []
    for row in records:
        diag = row.get("caller_cfg_diagnostic") or {}
        per_call_rows.append({
            "record_id": row["record_id"],
            "target_ea": row.get("target_ea") or "",
            "call_pc": row["call_pc"],
            "helper_ea": row.get("helper_ea") or "",
            "helper_kind": row.get("helper_kind") or "",
            "caller_function": row.get("caller_function") or "",
            "caller_listing_function": row.get("caller_listing_function") or "",
            "caller_entry_pc": row.get("caller_entry_pc") or "",
            "entry_basis": row.get("entry_basis") or "primary_function_entry",
            "caller_subroutine_entry_pc": row.get("caller_subroutine_entry_pc") or "",
            "cfg_status": diag.get("status"),
            "cfg_call_pc_decoded": diag.get("call_pc_decoded"),
            "cfg_block_count": diag.get("block_count"),
            "cfg_instruction_count": diag.get("decoded_instruction_count"),
            "cfg_unknown_transition_count": diag.get("unknown_transition_count"),
            "cfg_unsupported_transition_count": diag.get("unsupported_transition_count"),
            "cfg_boundary_count": diag.get("boundary_count"),
            "linear_static_flow_status": row.get("linear_static_flow_status"),
            "linear_static_flow_match_count": row.get("linear_static_flow_match_count"),
            "linear_static_flow_matches": json.dumps(
                row.get("linear_static_flow_matches") or [],
                sort_keys=True,
                separators=(",", ":"),
            ),
            "caller_cfg_diagnostic": json.dumps(diag, sort_keys=True, separators=(",", ":")),
        })
    per_call_path = args.output_dir / "per_call_caller_entry_diagnostics.tsv"
    write_tsv(per_call_path, per_call_rows, per_call_fields)

    function_fields = [
        "caller_function", "caller_entry_pc", "cfg_record_count",
        "cfg_call_records_decoded", "cfg_exact_call_states",
        "cfg_candidate_call_states", "cfg_other_unresolved_path_states",
        "post_rts_subroutine_exact_states", "post_rts_subroutine_candidate_states",
        "explicit_embedded_entry_exact_states", "explicit_embedded_entry_candidate_states",
        "explicit_embedded_entry_other_unresolved_path_states",
        "block_count", "decoded_instruction_count", "unknown_transition_count",
        "unsupported_transition_count", "boundary_count", "merge_count",
        "first_unknown_transitions", "first_unsupported_transitions",
    ]
    function_out = []
    for row in function_rows:
        function_out.append({
            **row,
            "first_unknown_transitions": json.dumps(row["first_unknown_transitions"], sort_keys=True, separators=(",", ":")),
            "first_unsupported_transitions": json.dumps(row["first_unsupported_transitions"], sort_keys=True, separators=(",", ":")),
        })
    function_path = args.output_dir / "caller_function_cfg_diagnostics.tsv"
    write_tsv(function_path, function_out, function_fields)

    linear_fields = [
        "target_ea", "call_pc", "caller_function", "helper",
        "query_inputs", "destinations", "evidence_class", "path_sensitive", "is_target_proof",
    ]
    linear_out = [{
        "target_ea": row["target_ea"],
        "call_pc": row["call_pc"],
        "caller_function": row["caller_function"],
        "helper": row["helper"],
        "query_inputs": json.dumps(row["query_inputs"], sort_keys=True, separators=(",", ":")),
        "destinations": json.dumps(row["destinations"], sort_keys=True, separators=(",", ":")),
        "evidence_class": row["evidence_class"],
        "path_sensitive": "false",
        "is_target_proof": "false",
    } for row in linear_rows]
    linear_path = args.output_dir / "linear_static_flow_matches.tsv"
    write_tsv(linear_path, linear_out, linear_fields)

    prior_index_path = args.prior_batch / "index_joins.tsv"
    prior_index_rows = []
    if prior_index_path.is_file():
        with prior_index_path.open("r", encoding="utf-8", newline="") as stream:
            prior_index_rows = list(csv.DictReader(stream, delimiter="\t"))

    output_paths = [per_call_path, function_path, linear_path]
    summary = {
        "schema": "reader-trace-caller-entry-diagnostic-v1",
        "work_order": args.work_order,
        "status": "PASS",
        "input_pins": {
            "rom_sha256": rom_sha,
            "listing_archive_sha256": listing_source.get("archive_sha256"),
            "listing_member_sha256": listing_source.get("member_sha256"),
            "catalogue_sha256": sha256_file(args.catalogue),
            "production_export_sha256": sha256_file(args.production_export),
        },
        "helper_effects": {
            "staged_excluded": (
                [f"0x{ea:05X}" for ea in sorted(helper_exclude)]
                if helper_exclude else None
            ),
            "staged_allowlist": (
                [f"0x{ea:05X}" for ea in sorted(helper_allowlist)]
                if helper_allowlist is not None else None
            ),
            "proven_profile_count": len(helper_effects),
            "proven_profile_addresses": [f"0x{ea:05X}" for ea in sorted(helper_effects)],
            "sub_22d68_profile_loaded": 0x22D68 in helper_effects,
            "sub_22d68_effect_id": helper_effects.get(0x22D68, {}).get("effect_id"),
        },
        "counts": {
            **cfg_counts,
            **linear_counts,
            "prior_v2_index_join_rows": len(prior_index_rows),
            "ram_reader_addresses": len(ram_readers),
            "ram_writer_addresses": len(ram_writers),
            "catalogue_targets_with_linear_calls": len(cat_calls),
            "target_eas_in_canonical_export": len({row["target_ea"] for row in records if row.get("target_ea")}),
        },
        "boundary": [
            "CFG state is counted only when the shared processor backend reaches the exact canonical call PC from its inferred caller entry.",
            "Linear flow rows are joined only by exact target EA plus call PC; duplicate matches are preserved.",
            "Linear query/destination RAM references are single-pass corroboration, not path-sensitive proof or target calibration semantics.",
            "No donor names, units, axes, conversions or physical semantics are promoted.",
        ],
        "outputs": {},
    }
    for path in output_paths:
        summary["outputs"][path.name] = path.as_posix()
        summary["outputs"][path.name + "_sha256"] = sha256_file(path)

    summary_path = args.output_dir / "caller_entry_diagnostic_summary.json"
    summary["outputs"][summary_path.name] = summary_path.as_posix()
    write_json(summary_path, summary)
    summary["outputs"][summary_path.name + "_sha256"] = sha256_file(summary_path)
    summary["summary_sha256"] = write_json(summary_path, summary)
    return summary


def _parse_allowlist(raw: Optional[str]) -> Optional[tuple]:
    """Parse a comma-separated helper-EA allowlist into a tuple of integer EAs."""
    if raw is None:
        return None
    if isinstance(raw, (tuple, list)):
        entries = list(raw)
    else:
        entries = [item.strip() for item in str(raw).split(",") if item.strip()]
    if not entries:
        raise ValueError("helper-effect allowlist needs at least one helper EA")
    parsed = []
    for item in entries:
        if isinstance(item, int):
            parsed.append(item)
        elif item.lower().startswith("0x"):
            parsed.append(int(item, 16))
        else:
            parsed.append(int(item))
    return tuple(parsed)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROM_DEFAULT)
    parser.add_argument("--listing-archive", type=Path, default=ARCHIVE_DEFAULT)
    parser.add_argument("--catalogue", type=Path, default=CATALOGUE_DEFAULT)
    parser.add_argument("--production-export", type=Path, default=EXPORT_DEFAULT)
    parser.add_argument("--prior-batch", type=Path, default=PRIOR_BATCH_DEFAULT)
    parser.add_argument("--output-dir", type=Path, default=OUT_DEFAULT)
    parser.add_argument("--work-order", default="WO70130")
    parser.add_argument(
        "--helper-effect-exclude",
        nargs="*",
        type=str,
        default=None,
        help="helper EAs (decimal or 0x-prefixed) removed from the proven helper map",
    )
    parser.add_argument(
        "--helper-effect-allowlist",
        default=None,
        help=(
            "comma-separated helper EAs (0x2251A) restricting the proven helper map; "
            "omitted means every proven profile applies"
        ),
    )
    parser.add_argument("--max-blocks", type=int, default=512)
    parser.add_argument("--max-instructions", type=int, default=256)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    args.helper_effect_allowlist = _parse_allowlist(args.helper_effect_allowlist)
    args.helper_effect_exclude = _parse_allowlist(args.helper_effect_exclude)
    summary = run(args)
    print(json.dumps({
        "status": summary["status"],
        "counts": summary["counts"],
        "summary_sha256": summary["summary_sha256"],
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
