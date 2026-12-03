#!/usr/bin/env python3
"""One-pass EL19A reader-trace batch extractor and INDEX join builder.

This is a bounded static-flow batch. It reuses the existing Stage-16 listing
parser and full-ROM analysis exactly once per (ROM, listing, catalogue) identity,
caches the resulting analysis by ROM/function, and emits one record per exact
(target EA, call PC, helper EA) tuple from the canonical 377-call production
export. It does not decode SH-2 instructions, create a second exporter, or
promote donor/physical calibration semantics.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import os
import pathlib
import tempfile
import sys
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

_REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
_TOOLS_DIR = pathlib.Path(__file__).resolve().parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
if str(_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_TOOLS_DIR))

import build_static_indices
from lib.romtool.processors.sh705x import build_bounded_cfg as _build_bounded_cfg
from reader_trace_listing_source import (
    DEFAULT_ARCHIVE,
    DEFAULT_MEMBER,
    EXPECTED_ARCHIVE_SHA256,
    EXPECTED_MEMBER_SHA256,
    extract_verified_member,
)
from reader_trace_static_flow_adapter import (
    _build_cfg_state_alternatives,
    _cfg_resolved_inputs,
    _cfg_state_consensus,
    proven_helper_effects_for_rom,
)

EXPECTED_ROM_MD5 = "46991697c502052752a2cabcb84c9e27"
EXPECTED_ROM_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"
SCHEMA = "reader-trace-batch-v2"
PER_CALL_SCHEMA = "reader-trace-batch-per-call-v2"
CACHE_SCHEMA = "reader-trace-batch-analysis-cache-v1"

CALLER_CFG_MAX_BLOCKS = 128
CALLER_CFG_MAX_INSTRUCTIONS_PER_BLOCK = 64


def _sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _md5_file(path: pathlib.Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _git_blob_sha1(payload: bytes) -> str:
    header = b"blob " + str(len(payload)).encode("ascii") + b"\x00"
    return hashlib.sha1(header + payload).hexdigest()


def normalize_address(value: Any) -> str:
    """Return a stable five-hex-digit ROM EA string."""
    if isinstance(value, bool):
        raise ValueError("boolean is not an address")
    if isinstance(value, int):
        number = value
    else:
        text = str(value).strip()
        if text.lower().startswith("0x"):
            text = text[2:]
        number = int(text, 16)
    if number < 0 or number > 0xFFFFF:
        raise ValueError(f"address out of supported ROM EA range: {value!r}")
    return "0x%05X" % number


def read_tsv(path: pathlib.Path) -> List[Dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def write_tsv(path: pathlib.Path, rows: Sequence[Mapping[str, Any]], fieldnames: Sequence[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, delimiter="\t", lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({name: _clean(row.get(name, "")) for name in fieldnames})


def _clean(value: Any) -> str:
    return str(value if value is not None else "").replace("\t", " ").replace("\r", " ").replace("\n", " ").strip()


def _json_line(document: Mapping[str, Any]) -> str:
    return json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def cache_key(rom_sha256: str, listing_sha256: str, catalogue_sha256: str) -> str:
    payload = json.dumps(
        {
            "rom_sha256": rom_sha256.lower(),
            "listing_sha256": listing_sha256.lower(),
            "catalogue_sha256": catalogue_sha256.lower(),
            "analysis": "build_static_indices.full_rom_analysis",
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return _sha256_bytes(payload.encode("utf-8"))


def cache_analysis_per_rom_function(
    rom: bytes,
    code_lines: Sequence[Any],
    catalogue_rows: Sequence[Mapping[str, Any]],
    *,
    rom_sha256: str,
    listing_sha256: str,
    catalogue_sha256: str,
    cache_path: Optional[pathlib.Path] = None,
) -> Dict[str, Any]:
    """Run full_rom_analysis once and cache its result keyed by ROM/function identity."""
    key = cache_key(rom_sha256, listing_sha256, catalogue_sha256)
    if cache_path is not None and cache_path.is_file():
        try:
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            cached = None
        if isinstance(cached, Mapping) and cached.get("cache_key") == key:
            return dict(cached)

    gbr_events, ram_readers, ram_writers, cat_calls = build_static_indices.full_rom_analysis(
        list(code_lines), rom, list(catalogue_rows), set()
    )

    per_function: Dict[str, Dict[str, int]] = {}
    for event in gbr_events:
        function = str(event.get("function", "unknown"))
        per_function.setdefault(function, {"gbr_load_count": 0, "reader_count": 0, "writer_count": 0, "call_count": 0})
        per_function[function]["gbr_load_count"] += 1
    for ea, rows in ram_readers.items():
        for _pc, function in rows:
            per_function.setdefault(str(function), {"gbr_load_count": 0, "reader_count": 0, "writer_count": 0, "call_count": 0})
            per_function[str(function)]["reader_count"] += 1
    for ea, rows in ram_writers.items():
        for _pc, function in rows:
            per_function.setdefault(str(function), {"gbr_load_count": 0, "reader_count": 0, "writer_count": 0, "call_count": 0})
            per_function[str(function)]["writer_count"] += 1
    for target_ea, calls in cat_calls.items():
        for call in calls:
            function = str(call.get("function") or call.get("func") or "unknown")
            per_function.setdefault(function, {"gbr_load_count": 0, "reader_count": 0, "writer_count": 0, "call_count": 0})
            per_function[function]["call_count"] += 1

    cache = {
        "schema": CACHE_SCHEMA,
        "cache_key": key,
        "rom_sha256": rom_sha256.lower(),
        "listing_sha256": listing_sha256.lower(),
        "catalogue_sha256": catalogue_sha256.lower(),
        "analysis": {
            "function_count": len(per_function),
            "per_function": {name: per_function[name] for name in sorted(per_function)},
            "target_count": len(cat_calls),
            "call_count": sum(len(calls) for calls in cat_calls.values()),
            "gbr_event_count": len(gbr_events),
            "ram_reader_count": sum(len(rows) for rows in ram_readers.values()),
            "ram_writer_count": sum(len(rows) for rows in ram_writers.values()),
        },
    }
    if cache_path is not None:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(cache, sort_keys=True, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return cache


def _index_by_address(rows: Sequence[Mapping[str, Any]], key: str = "address") -> Dict[str, Mapping[str, Any]]:
    result: Dict[str, Mapping[str, Any]] = {}
    for row in rows:
        try:
            result[normalize_address(row[key])] = row
        except (KeyError, ValueError, TypeError):
            continue
    return result


def _recon_index(rows: Sequence[Mapping[str, Any]]) -> Dict[str, List[Mapping[str, Any]]]:
    result: Dict[str, List[Mapping[str, Any]]] = {}
    for row in rows:
        pc = row.get("call_pc") or row.get("export_call_pc_hex")
        if not pc:
            continue
        try:
            key = "0x%08X" % int(str(pc), 16)
        except ValueError:
            continue
        result.setdefault(key, []).append(row)
    return result


def _target_index(rows: Sequence[Mapping[str, Any]]) -> Dict[str, Mapping[str, Any]]:
    return _index_by_address(rows, "address")


def _catalog_index(rows: Sequence[Mapping[str, Any]]) -> Dict[str, Mapping[str, Any]]:
    return _index_by_address(rows, "address")


def build_per_call_records(
    export_scan: Mapping[str, Any],
    target_index: Mapping[str, Mapping[str, Any]],
    catalog_index: Mapping[str, Mapping[str, Any]],
    recon_index: Mapping[str, Sequence[Mapping[str, Any]]],
) -> List[Dict[str, Any]]:
    calls = export_scan.get("calls", [])
    if not isinstance(calls, list):
        raise ValueError("export scan calls must be a list")
    records: List[Dict[str, Any]] = []
    for i, call in enumerate(calls, 1):
        if not isinstance(call, Mapping):
            raise ValueError(f"export call {i} is not a mapping")
        table_int = call.get("table")
        table_addr = normalize_address(table_int) if table_int is not None else None
        raw_call_pc = call.get("call_pc")
        if isinstance(raw_call_pc, bool):
            raise ValueError("call_pc cannot be boolean")
        if isinstance(raw_call_pc, int):
            call_pc_int = raw_call_pc
        else:
            text = str(raw_call_pc).strip()
            call_pc_int = int(text, 16) if text.lower().startswith("0x") else int(text, 10) if text.isdigit() else int(text, 16)
        call_pc = "0x%08X" % call_pc_int
        helper_ea = call.get("helper")
        try:
            helper_addr = normalize_address(helper_ea) if helper_ea is not None else None
        except (TypeError, ValueError):
            helper_addr = None
        target_row = target_index.get(table_addr) if table_addr is not None else None
        catalog_row = catalog_index.get(table_addr) if table_addr is not None else None
        recon_rows = list(recon_index.get(call_pc, []))
        inventory_rows = [row for row in recon_rows if str(row.get("inventory_row_present", "")).upper() == "YES"]

        unresolved: List[str] = []
        if target_row is None:
            unresolved.append("target candidate missing for table address")
        if catalog_row is None:
            unresolved.append("catalog summary missing for table address")
        if not inventory_rows:
            unresolved.append("call PC absent from 84-PC inventory")
        if call.get("resolution_status") and str(call.get("resolution_status")).lower().startswith("unresolved"):
            unresolved.append("export resolution status is unresolved")
        if helper_addr is None and call.get("helper") is not None:
            unresolved.append("helper address is not a normalizable ROM EA")

        record = {
            "schema": PER_CALL_SCHEMA,
            "record_id": "RTB-%06d" % i,
            "target_ea": table_addr,
            "table_hex": table_addr,
            "call_pc": call_pc,
            "call_pc_hex": "0x%05X" % call_pc_int if call_pc_int <= 0xFFFFF else "0x%08X" % call_pc_int,
            "helper_ea": helper_addr,
            "helper_symbol": ("sub_%s" % helper_addr[2:].upper()) if helper_addr is not None else None,
            "helper_kind": call.get("helper_kind"),
            "call_form": call.get("call_form"),
            "call_instruction": call.get("call_instruction_hex") or call.get("call_instruction"),
            "target_load_pc": call.get("target_load_pc_hex") or call.get("target_load_pc"),
            "target_register": call.get("target_register"),
            "q_inputs": call.get("q_inputs", []),
            "dests": call.get("dests", []),
            "resolution_status": call.get("resolution_status"),
            "raw_registers": call.get("raw_registers"),
            "call_instruction_context_word_count": len(call.get("instruction_context", {}).get("instruction_words", [])) if isinstance(call.get("instruction_context"), Mapping) else 0,
            "target_candidate": _target_fields(target_row),
            "catalog_summary": _catalog_fields(catalog_row),
            "canonical_reconciliation": [_recon_fields(row) for row in recon_rows],
            "index_join_status": "MATCHED" if catalog_row is not None else "NO_CATALOG_ROW",
            "target_join_status": "MATCHED" if target_row is not None else "NO_TARGET_CANDIDATE",
            "inventory_join_status": "MATCHED" if inventory_rows else "INVENTORY_PC_ABSENT",
            "disposition": "bounded_static_flow_extracted",
            "path_state_status": "UNAVAILABLE_CFG_PATH_SPECIFIC_STATE",
            "unresolved_boundary": unresolved,
        }
        records.append(record)
    records.sort(key=lambda r: (r["target_ea"] or "", r["call_pc"], r["helper_ea"] or ""))
    for i, record in enumerate(records, 1):
        record["record_id"] = "RTB-%06d" % i
    return records


def _target_fields(row: Optional[Mapping[str, Any]]) -> Optional[Dict[str, Any]]:
    if row is None:
        return None
    return {
        "address": row.get("address"),
        "candidate_id": row.get("candidate_id"),
        "element_type": row.get("element_type"),
        "dim1": row.get("dim1"),
        "dim2": row.get("dim2"),
        "byte_length": row.get("byte_length"),
        "payload_sha256": row.get("payload_sha256"),
        "structural_status": row.get("structural_status"),
        "semantic_status": row.get("semantic_status"),
        "export_eligibility_status": row.get("export_eligibility_status"),
        "findings_record_ids": row.get("findings_record_ids"),
    }


def _catalog_fields(row: Optional[Mapping[str, Any]]) -> Optional[Dict[str, Any]]:
    if row is None:
        return None
    return {
        "address": row.get("address"),
        "dimensions": row.get("dimensions"),
        "storage": row.get("storage"),
        "evidence_tier": row.get("evidence_tier"),
        "helper_or_reader": row.get("catalog_helper_or_reader"),
        "traced_reader_sites": row.get("traced_reader_sites"),
        "traced_query_inputs": row.get("traced_query_inputs"),
        "traced_dest_ram": row.get("traced_dest_ram"),
        "dest_downstream_read_count": row.get("dest_downstream_read_count"),
    }


def _recon_fields(row: Mapping[str, Any]) -> Dict[str, Any]:
    return {
        "call_pc": row.get("call_pc"),
        "match_classification": row.get("match_classification"),
        "inventory_row_present": row.get("inventory_row_present"),
        "export_row_present": row.get("export_row_present"),
        "inventory_base": row.get("inventory_base"),
        "inventory_end_exclusive": row.get("inventory_end_exclusive"),
        "inventory_extent_bytes": row.get("inventory_extent_bytes"),
        "inventory_storage_type": row.get("inventory_storage_type"),
        "inventory_payload_sha256": row.get("inventory_payload_sha256"),
        "inventory_shared_call_pc": row.get("inventory_shared_call_pc"),
        "inventory_other_dynamic_table_bases_at_call": row.get("inventory_other_dynamic_table_bases_at_call"),
        "inventory_instruction": row.get("inventory_instruction"),
        "inventory_pointer_relation_class": row.get("inventory_pointer_relation_class"),
        "inventory_comparison_helper_ea": row.get("inventory_comparison_helper_ea"),
        "export_helper": row.get("export_helper"),
        "export_helper_kind": row.get("export_helper_kind"),
        "export_table": row.get("export_table"),
        "export_resolution_status": row.get("export_resolution_status"),
        "discrepancy_notes": row.get("discrepancy_notes"),
    }


def build_denominator_reconciliation(
    target_rows: Sequence[Mapping[str, Any]],
    export_scan: Mapping[str, Any],
    recon_rows: Sequence[Mapping[str, Any]],
    catalog_rows: Sequence[Mapping[str, Any]],
) -> List[Dict[str, Any]]:
    """Return exact call-PC association rows plus explicit unmatched identities."""
    catalog_index = _catalog_index(catalog_rows)
    target_index = _target_index(target_rows)
    out: List[Dict[str, Any]] = []
    for row in recon_rows:
        pc = row.get("call_pc")
        try:
            pc_norm = "0x%08X" % int(str(pc), 16)
        except (TypeError, ValueError):
            pc_norm = str(pc)
        table = row.get("export_table")
        try:
            table_norm = normalize_address(table) if table not in (None, "") else None
        except (TypeError, ValueError):
            table_norm = None
        target_row = target_index.get(table_norm) if table_norm is not None else None
        catalog_row = catalog_index.get(table_norm) if table_norm is not None else None
        out.append({
            "grain": "call_pc_association",
            "identity": pc_norm,
            "export_call_pc": pc_norm,
            "export_row_present": row.get("export_row_present"),
            "inventory_row_present": row.get("inventory_row_present"),
            "match_classification": row.get("match_classification"),
            "target_ea": table_norm or "",
            "target_candidate_present": "YES" if target_row is not None else "NO",
            "target_candidate_id": (target_row or {}).get("candidate_id", ""),
            "catalog_row_present": "YES" if catalog_row is not None else "NO",
            "catalog_evidence_tier": (catalog_row or {}).get("evidence_tier", ""),
            "inventory_base": row.get("inventory_base", ""),
            "export_table": row.get("export_table", ""),
            "export_helper": row.get("export_helper", ""),
            "multiplicity_note": row.get("inventory_shared_call_pc", "") or row.get("discrepancy_notes", ""),
        })

    # Explicit target candidates with no exported call.
    export_tables = {normalize_address(c.get("table")) for c in export_scan.get("calls", []) if c.get("table") is not None}
    for row in target_rows:
        addr = normalize_address(row["address"])
        if addr not in export_tables:
            out.append({
                "grain": "target_candidate",
                "identity": addr,
                "export_call_pc": "",
                "export_row_present": "NO",
                "inventory_row_present": "NO",
                "match_classification": "TARGET_CANDIDATE_WITHOUT_EXPORT_CALL",
                "target_ea": addr,
                "target_candidate_present": "YES",
                "target_candidate_id": row.get("candidate_id", ""),
                "catalog_row_present": "YES" if addr in catalog_index else "NO",
                "catalog_evidence_tier": (catalog_index.get(addr) or {}).get("evidence_tier", ""),
                "inventory_base": "",
                "export_table": "",
                "export_helper": "",
                "multiplicity_note": "target candidate has no exported helper call",
            })

    # Explicit inventory PCs absent from export are already in canonical rows.
    return out


def build_index_joins(records: Sequence[Mapping[str, Any]], target_index, catalog_index) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for record in records:
        addr = record.get("target_ea")
        target_row = target_index.get(addr) if addr else None
        catalog_row = catalog_index.get(addr) if addr else None
        rows.append({
            "record_id": record["record_id"],
            "target_ea": record.get("target_ea", ""),
            "call_pc": record.get("call_pc", ""),
            "helper_ea": record.get("helper_ea", ""),
            "helper_kind": record.get("helper_kind", ""),
            "resolution_status": record.get("resolution_status", ""),
            "target_candidate_present": "YES" if target_row is not None else "NO",
            "target_candidate_id": (target_row or {}).get("candidate_id", ""),
            "target_structural_status": (target_row or {}).get("structural_status", ""),
            "target_semantic_status": (target_row or {}).get("semantic_status", ""),
            "catalog_row_present": "YES" if catalog_row is not None else "NO",
            "catalog_evidence_tier": (catalog_row or {}).get("evidence_tier", ""),
            "catalog_helper_or_reader": (catalog_row or {}).get("catalog_helper_or_reader", (catalog_row or {}).get("helper_or_reader", "")),
            "catalog_traced_reader_sites": (catalog_row or {}).get("traced_reader_sites", ""),
            "catalog_traced_query_inputs": (catalog_row or {}).get("traced_query_inputs", ""),
            "catalog_traced_dest_ram": (catalog_row or {}).get("traced_dest_ram", ""),
            "index_join_status": "MATCHED" if catalog_row is not None else "NO_CATALOG_ROW",
            "multiplicity_preserved": "YES",
        })
    return rows


def build_unresolved_cases(records, target_rows, export_tables, target_index):
    rows = []
    export_table_set = set(export_tables)
    for row in target_rows:
        addr = normalize_address(row["address"])
        if addr not in export_table_set:
            rows.append({
                "case_id": "TARGET_WITHOUT_EXPORT_CALL",
                "target_ea": addr,
                "call_pc": "",
                "helper_ea": "",
                "reason": "target candidate has no exported helper call",
                "required_evidence": "per-call static-flow row for this target address",
            })
    for record in records:
        if record.get("target_join_status") != "MATCHED":
            rows.append({
                "case_id": "EXPORT_CALL_WITHOUT_TARGET_CANDIDATE",
                "target_ea": record.get("target_ea", ""),
                "call_pc": record.get("call_pc", ""),
                "helper_ea": record.get("helper_ea", ""),
                "reason": "exported call table address is absent from WO70031 target candidates",
                "required_evidence": "target candidate row or explicit non-target classification",
            })
        if record.get("inventory_join_status") != "MATCHED":
            rows.append({
                "case_id": "EXPORT_CALL_PC_ABSENT_FROM_84PC_INVENTORY",
                "target_ea": record.get("target_ea", ""),
                "call_pc": record.get("call_pc", ""),
                "helper_ea": record.get("helper_ea", ""),
                "reason": "call PC is absent from the 84-PC inventory",
                "required_evidence": "independent listing-window or call-site reconciliation",
            })
    # Inventory-only PCs are represented by canonical reconciliation rows; add them
    # if a caller supplies them through records? They are handled by reconciliation.
    return rows


def build_function_entry_index(code_lines: Sequence[Any]) -> Tuple[Dict[int, str], Dict[str, int]]:
    """Map each exact listing PC to its function and each function to its first code PC."""
    function_by_pc: Dict[int, str] = {}
    entry_by_function: Dict[str, int] = {}
    for row in code_lines:
        if not isinstance(row, Sequence) or isinstance(row, (str, bytes)) or len(row) < 5:
            continue
        try:
            pc = int(row[0])
        except (TypeError, ValueError):
            continue
        function = str(row[4] or "").strip()
        if not function or function.casefold() in {"unknown", "none"}:
            continue
        prior = function_by_pc.get(pc)
        if prior is not None and prior != function:
            raise ValueError("Listing PC 0x%05X has conflicting function owners" % pc)
        function_by_pc[pc] = function
        if function not in entry_by_function or pc < entry_by_function[function]:
            entry_by_function[function] = pc
    return function_by_pc, entry_by_function


def attach_caller_entry_cfg_states(
    rom_bytes: bytes,
    records: List[Dict[str, Any]],
    code_lines: Sequence[Any],
    helper_effects_by_ea: Optional[Mapping[int, Mapping[str, object]]] = None,
    *,
    cfg_builder=None,
    max_blocks: int = CALLER_CFG_MAX_BLOCKS,
    max_instructions_per_block: int = CALLER_CFG_MAX_INSTRUCTIONS_PER_BLOCK,
) -> Dict[str, int]:
    """Build each CFG from caller entry and attach only exact canonical call-PC states."""
    function_by_pc, entry_by_function = build_function_entry_index(code_lines)
    builder = cfg_builder or _build_bounded_cfg
    cfg_cache: Dict[Tuple[str, int], Mapping[str, Any]] = {}
    caller_records = exact_calls = alt_count = input_count = mem_records = mem_total = 0

    for record in records:
        try:
            call_pc = int(normalize_address(record.get("call_pc")), 16)
        except (TypeError, ValueError):
            call_pc = -1
        function = function_by_pc.get(call_pc)
        entry_pc = entry_by_function.get(function) if function else None
        record["caller_function"] = function
        record["caller_entry_pc"] = ("0x%05X" % entry_pc) if entry_pc is not None else None
        alternatives: List[Dict[str, Any]] = []
        status = "caller_function_unavailable"
        if function and entry_pc is not None:
            caller_records += 1
            key = (function, entry_pc)
            if key not in cfg_cache:
                cfg_cache[key] = builder(
                    rom_bytes, entry_pc,
                    helper_effects_by_ea=dict(helper_effects_by_ea or {}),
                    max_blocks=max_blocks,
                    max_instructions_per_block=max_instructions_per_block,
                    default_evidence_ref="ev:cfg-backend-decode",
                )
            exact_states = []
            for state in cfg_cache[key].get("call_site_states") or []:
                try:
                    state_pc = int(normalize_address(state.get("call_pc")), 16)
                except (TypeError, ValueError):
                    continue
                if state_pc == call_pc:
                    exact_states.append(state)
            alternatives = _build_cfg_state_alternatives(exact_states)
            status = "processor_resolved_exact_match" if alternatives else "call_site_not_reached_from_function_entry"
        record["cfg_state_alternatives"] = alternatives
        record["cfg_state_consensus"] = _cfg_state_consensus(alternatives)
        record["cfg_resolved_inputs"] = _cfg_resolved_inputs(alternatives)
        record["cfg_call_site_state_status"] = status
        record["cfg_alternatives_count"] = len(alternatives)
        record["path_state_status"] = "CFG_PATH_SPECIFIC_STATE_ATTACHED" if alternatives else "UNAVAILABLE_CFG_PATH_SPECIFIC_STATE"
        if alternatives:
            exact_calls += 1
            alt_count += len(alternatives)
            if record["cfg_resolved_inputs"]:
                input_count += 1
            n_events = sum(len(alt.get("memory_events") or []) for alt in alternatives)
            mem_total += n_events
            if n_events:
                mem_records += 1

    return {
        "caller_records": caller_records,
        "cfg_functions_built": len(cfg_cache),
        "exact_call_sites_resolved": exact_calls,
        "path_alternatives": alt_count,
        "records_with_cfg_resolved_inputs": input_count,
        "records_with_memory_events": mem_records,
        "memory_events_retained": mem_total,
        "call_records_without_exact_cfg_state": len(records) - exact_calls,
    }


def run_batch(
    *,
    rom_path: pathlib.Path,
    archive_path: pathlib.Path,
    catalogue_path: pathlib.Path,
    output_dir: pathlib.Path,
    export_path: pathlib.Path,
    recon_path: pathlib.Path,
    target_readiness_path: pathlib.Path,
    cache_path: Optional[pathlib.Path] = None,
    work_order_id: str = "WO70099",
) -> Dict[str, Any]:
    if not rom_path.is_file():
        raise FileNotFoundError(f"ROM file not found: {rom_path}")
    if not catalogue_path.is_file():
        raise FileNotFoundError(f"catalogue file not found: {catalogue_path}")
    if not export_path.is_file():
        raise FileNotFoundError(f"production export not found: {export_path}")
    if not recon_path.is_file():
        raise FileNotFoundError(f"canonical reconciliation not found: {recon_path}")
    if not target_readiness_path.is_file():
        raise FileNotFoundError(f"target readiness file not found: {target_readiness_path}")

    rom_md5 = _md5_file(rom_path)
    rom_sha256 = _sha256_file(rom_path)
    if rom_md5.lower() != EXPECTED_ROM_MD5:
        raise ValueError(f"ROM MD5 mismatch: {rom_md5}")
    if rom_sha256.lower() != EXPECTED_ROM_SHA256:
        raise ValueError(f"ROM SHA-256 mismatch: {rom_sha256}")

    catalogue_bytes = catalogue_path.read_bytes()
    catalogue_sha256 = _sha256_bytes(catalogue_bytes)

    listing_bytes, listing_source = extract_verified_member(
        archive_path,
        member_name=DEFAULT_MEMBER,
        expected_archive_sha256=EXPECTED_ARCHIVE_SHA256,
        expected_member_sha256=EXPECTED_MEMBER_SHA256,
    )
    listing_sha256 = listing_source["member_sha256"]

    with tempfile.TemporaryDirectory(prefix="reader-trace-batch-") as temp_dir:
        listing_path = pathlib.Path(temp_dir) / "stage16.lst"
        listing_path.write_bytes(listing_bytes)
        code_lines = build_static_indices.parse_listing(str(listing_path), rom_path.read_bytes() if False else open(rom_path, "rb").read())
        catalog_rows = list(csv.DictReader(catalogue_path.open("r", encoding="utf-8", newline="")))
        analysis_cache = cache_analysis_per_rom_function(
            open(rom_path, "rb").read(),
            code_lines,
            catalog_rows,
            rom_sha256=rom_sha256,
            listing_sha256=listing_sha256,
            catalogue_sha256=catalogue_sha256,
            cache_path=cache_path,
        )

    export_scan = json.loads(gzip.open(export_path, "rt", encoding="utf-8").read())["scans"][0]
    target_rows = [
        row for row in csv.DictReader(target_readiness_path.open("r", encoding="utf-8", newline=""), delimiter="\t")
        if row.get("record_class") == "TARGET_CANDIDATE"
    ]
    recon_rows = list(csv.DictReader(recon_path.open("r", encoding="utf-8", newline=""), delimiter="\t"))
    catalog_rows = list(csv.DictReader(catalogue_path.open("r", encoding="utf-8", newline="")))

    target_index = _target_index(target_rows)
    catalog_index = _catalog_index(catalog_rows)
    recon_index = _recon_index(recon_rows)

    records = build_per_call_records(export_scan, target_index, catalog_index, recon_index)
    joins = build_index_joins(records, target_index, catalog_index)
    denominator = build_denominator_reconciliation(target_rows, export_scan, recon_rows, catalog_rows)
    unresolved = build_unresolved_cases(records, target_rows, {normalize_address(c.get("table")) for c in export_scan.get("calls", []) if c.get("table") is not None}, target_index)

    # WO70128: build from the containing function entry, then filter to the exact call PC.
    proven_effects = proven_helper_effects_for_rom("SH7058", rom_sha256)
    caller_cfg_summary = attach_caller_entry_cfg_states(
        rom_path.read_bytes(), records, code_lines, helper_effects_by_ea=proven_effects
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = output_dir / "per_call_static_flow.jsonl"
    with jsonl_path.open("w", encoding="utf-8", newline="\n") as stream:
        for record in records:
            stream.write(_json_line(record) + "\n")

    per_call_tsv_path = output_dir / "per_call_static_flow.tsv"
    per_call_fields = [
        "record_id", "target_ea", "call_pc", "helper_ea", "helper_kind", "call_form",
        "call_instruction", "target_load_pc", "target_register", "resolution_status",
        "target_join_status", "catalog_join_status", "inventory_join_status",
        "index_join_status", "disposition", "path_state_status", "unresolved_boundary",
        "cfg_call_site_state_status", "cfg_state_consensus", "cfg_alternatives_count",
        "caller_function", "caller_entry_pc",
    ]
    write_tsv(per_call_tsv_path, records, per_call_fields)

    path_state_rows: List[Dict[str, Any]] = []
    for record in records:
        consensus = str(record.get("cfg_state_consensus") or "cfg_unavailable")
        for alternative in record.get("cfg_state_alternatives") or []:
            path_state_rows.append({
                "record_id": str(record.get("record_id") or ""),
                "call_pc": str(record.get("call_pc") or ""),
                "helper_ea": str(record.get("helper_ea") or ""),
                "caller_function": str(record.get("caller_function") or ""),
                "caller_entry_pc": str(record.get("caller_entry_pc") or ""),
                "path_variant_id": str(alternative.get("path_variant_id") or ""),
                "state_id": str(alternative.get("state_id") or ""),
                "block_id": str(alternative.get("block_id") or ""),
                "predecessor_block_id": str(alternative.get("predecessor_block_id") or ""),
                "incoming_edge_id": str(alternative.get("incoming_edge_id") or ""),
                "branch_condition_node": str(alternative.get("branch_condition_node") or ""),
                "is_back_edge": "true" if alternative.get("is_back_edge") else "false",
                "path_status": str(alternative.get("path_status") or ""),
                "path_basis": str(alternative.get("path_basis") or ""),
                "path_confidence": str(alternative.get("path_confidence") or ""),
                "merge_id": str(alternative.get("merge_id") or ""),
                "merge_at_pc": str(alternative.get("merge_at_pc") or ""),
                "merge_resolution_status": str(alternative.get("merge_resolution_status") or ""),
                "merge_confidence": str(alternative.get("merge_confidence") or ""),
                "helper_entry_arguments": json.dumps(alternative.get("helper_entry_arguments") or [], sort_keys=True, separators=(",", ":")),
                "delay_slot": json.dumps(alternative.get("delay_slot") or {}, sort_keys=True, separators=(",", ":")),
                "memory_event_count": str(len(alternative.get("memory_events") or [])),
                "pre_call_memory_events": json.dumps(alternative.get("pre_call_memory_events") or [], sort_keys=True, separators=(",", ":")),
                "delay_slot_memory_events": json.dumps(alternative.get("delay_slot_memory_events") or [], sort_keys=True, separators=(",", ":")),
                "memory_events": json.dumps(alternative.get("memory_events") or [], sort_keys=True, separators=(",", ":")),
                "evidence_refs": "|".join(str(x) for x in alternative.get("evidence_refs") or []),
                "consensus": consensus,
            })
    path_state_path = output_dir / "path_state_alternatives.tsv"
    path_state_fields = [
        "record_id", "call_pc", "helper_ea", "caller_function", "caller_entry_pc", "path_variant_id", "state_id", "block_id",
        "predecessor_block_id", "incoming_edge_id", "branch_condition_node", "is_back_edge",
        "path_status", "path_basis", "path_confidence", "merge_id", "merge_at_pc",
        "merge_resolution_status", "merge_confidence", "helper_entry_arguments", "delay_slot",
        "memory_event_count", "pre_call_memory_events", "delay_slot_memory_events", "memory_events",
        "evidence_refs", "consensus",
    ]
    write_tsv(path_state_path, path_state_rows, path_state_fields)

    joins_path = output_dir / "index_joins.tsv"
    join_fields = list(joins[0].keys()) if joins else []
    write_tsv(joins_path, joins, join_fields)

    denominator_path = output_dir / "denominator_reconciliation.tsv"
    denominator_fields = list(denominator[0].keys()) if denominator else []
    write_tsv(denominator_path, denominator, denominator_fields)

    unresolved_path = output_dir / "unresolved_cases.tsv"
    unresolved_fields = ["case_id", "target_ea", "call_pc", "helper_ea", "reason", "required_evidence"]
    write_tsv(unresolved_path, unresolved, unresolved_fields)

    manifest = {
        "schema": "reader-trace-batch-manifest-v2",
        "work_order": work_order_id,
        "status": "BOUNDED_STATIC_FLOW_BATCH",
        "path_state_capability": "CALLER_ENTRY_CFG_STATE_WITH_MEMORY_EVENTS",
        "caller_entry_cfg": caller_cfg_summary,
        "path_state_follow_on": None,
        "rom": {
            "path": rom_path.as_posix(),
            "md5": rom_md5,
            "sha256": rom_sha256,
            "bytes": rom_path.stat().st_size,
        },
        "listing": listing_source,
        "catalogue": {
            "path": catalogue_path.as_posix(),
            "sha256": catalogue_sha256,
            "rows": len(catalog_rows),
            "git_blob_sha1": _git_blob_sha1(catalogue_bytes),
        },
        "production_export": {
            "path": export_path.as_posix(),
            "sha256": _sha256_file(export_path),
            "calls": len(export_scan.get("calls", [])),
            "tables": len(export_scan.get("tables", [])),
            "helpers": len(export_scan.get("helpers", [])),
        },
        "canonical_reconciliation": {
            "path": recon_path.as_posix(),
            "sha256": _sha256_file(recon_path),
            "rows": len(recon_rows),
        },
        "target_readiness": {
            "path": target_readiness_path.as_posix(),
            "sha256": _sha256_file(target_readiness_path),
            "target_candidates": len(target_rows),
        },
        "analysis_cache": {
            "cache_key": analysis_cache["cache_key"],
            "function_count": analysis_cache["analysis"]["function_count"],
            "target_count": analysis_cache["analysis"]["target_count"],
            "call_count": analysis_cache["analysis"]["call_count"],
            "gbr_event_count": analysis_cache["analysis"]["gbr_event_count"],
            "ram_reader_count": analysis_cache["analysis"]["ram_reader_count"],
            "ram_writer_count": analysis_cache["analysis"]["ram_writer_count"],
            "cache_path": cache_path.as_posix() if cache_path is not None else None,
        },
        "counts": {
            "per_call_records": len(records),
            "per_call_targets": len({r["target_ea"] for r in records}),
            "index_join_rows": len(joins),
            "index_join_matched": sum(1 for r in joins if r["index_join_status"] == "MATCHED"),
            "denominator_reconciliation_rows": len(denominator),
            "unresolved_cases": len(unresolved),
            "inventory_only_pcs": sum(1 for r in recon_rows if r.get("export_row_present") == "NO"),
            "caller_records": caller_cfg_summary["caller_records"],
            "cfg_functions_built": caller_cfg_summary["cfg_functions_built"],
            "exact_call_sites_resolved": caller_cfg_summary["exact_call_sites_resolved"],
            "path_alternatives": caller_cfg_summary["path_alternatives"],
            "records_with_cfg_resolved_inputs": caller_cfg_summary["records_with_cfg_resolved_inputs"],
            "records_with_memory_events": caller_cfg_summary["records_with_memory_events"],
            "memory_events_retained": caller_cfg_summary["memory_events_retained"],
            "call_records_without_exact_cfg_state": caller_cfg_summary["call_records_without_exact_cfg_state"],
        },
        "coverage": {
            "target_candidates": len(target_rows),
            "export_calls": len(export_scan.get("calls", [])),
            "export_tables": len(export_scan.get("tables", [])),
            "catalog_rows": len(catalog_rows),
            "inventory_pcs": len({r.get("call_pc") for r in recon_rows if r.get("inventory_row_present") == "YES"}),
            "inventory_rows": len([r for r in recon_rows if r.get("inventory_row_present") == "YES"]),
        },
        "limitations": [
            "SH-2 instruction decoding is delegated to the shared lib.romtool.processors.sh705x backend; this batch does not implement a second decoder.",
            "Caller-entry CFG state is attached only when the exact canonical call PC is reached from the containing function entry; otherwise the state remains unavailable.",
            "Pre-call, delay-slot and total path memory-event payloads are retained; they do not by themselves prove query or consumer semantics.",
            "INDEX joins are exact address joins, not semantic or causal proof.",
            "Unresolved inventory PCs and unmatched catalog rows are preserved explicitly.",
            "No calibration definition, ROM, LST, A2L or workbook was modified.",
        ],
        "outputs": {
            "per_call_jsonl": jsonl_path.as_posix(),
            "per_call_tsv": per_call_tsv_path.as_posix(),
            "path_state_alternatives_tsv": path_state_path.as_posix(),
            "index_joins_tsv": joins_path.as_posix(),
            "denominator_reconciliation_tsv": denominator_path.as_posix(),
            "unresolved_cases_tsv": unresolved_path.as_posix(),
            "analysis_cache_json": cache_path.as_posix() if cache_path is not None else None,
        },
    }
    for path in (jsonl_path, per_call_tsv_path, joins_path, denominator_path, unresolved_path, path_state_path):
        manifest["outputs"][path.name + "_sha256"] = _sha256_file(path)
    manifest_path = output_dir / "reader_trace_batch_manifest.json"
    manifest["manifest_sha256"] = _write_json(manifest_path, manifest)

    if cache_path is not None:
        cache_path.write_text(json.dumps(analysis_cache, sort_keys=True, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    return {
        "manifest": manifest,
        "per_call_jsonl": jsonl_path,
        "per_call_tsv": per_call_tsv_path,
        "index_joins_tsv": joins_path,
        "denominator_reconciliation_tsv": denominator_path,
        "unresolved_cases_tsv": unresolved_path,
        "analysis_cache": analysis_cache,
    }


def _write_json(path: pathlib.Path, document: Mapping[str, Any]) -> str:
    payload = json.dumps(document, sort_keys=True, indent=2, ensure_ascii=False) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(payload, encoding="utf-8", newline="\n")
    return _sha256_bytes(payload.encode("utf-8"))


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=pathlib.Path, default=pathlib.Path("VERSA f501.bin"))
    parser.add_argument("--listing-archive", type=pathlib.Path, default=pathlib.Path("EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip"))
    parser.add_argument("--catalogue", type=pathlib.Path, default=pathlib.Path("CALIBRATIONS/discovered_tables_catalog.csv"))
    parser.add_argument("--target-readiness", type=pathlib.Path, default=pathlib.Path("EVIDENCE/WO70031_EL19A_STRUCTURAL_READINESS.tsv"))
    parser.add_argument("--production-export", type=pathlib.Path, default=pathlib.Path("EVIDENCE/V6_FIRST_CLASS_DONOR_2026-11-27/el19a_current_377_per_call_export.json.gz"))
    parser.add_argument("--canonical-reconciliation", type=pathlib.Path, default=pathlib.Path("EVIDENCE/CANONICAL_377_RECONCILIATION/canonical_377_vs_84pc_reconciliation.tsv"))
    parser.add_argument("--output-dir", type=pathlib.Path, default=pathlib.Path("EVIDENCE/READER_TRACE_BATCH"))
    parser.add_argument("--cache-path", type=pathlib.Path, default=pathlib.Path("EVIDENCE/READER_TRACE_BATCH/reader_trace_batch_analysis_cache.json"))
    parser.add_argument("--work-order", default="WO70099")
    args = parser.parse_args(argv)

    rom = args.rom.read_bytes()
    listing_bytes, listing_source = extract_verified_member(
        args.listing_archive,
        member_name=DEFAULT_MEMBER,
        expected_archive_sha256=EXPECTED_ARCHIVE_SHA256,
        expected_member_sha256=EXPECTED_MEMBER_SHA256,
    )
    with tempfile.TemporaryDirectory(prefix="reader-trace-batch-") as temp_dir:
        listing_path = pathlib.Path(temp_dir) / "stage16.lst"
        listing_path.write_bytes(listing_bytes)
        code_lines = build_static_indices.parse_listing(str(listing_path), rom)
        catalog_rows = list(csv.DictReader(args.catalogue.open("r", encoding="utf-8", newline="")))
        result = run_batch(
            rom_path=args.rom,
            archive_path=args.listing_archive,
            catalogue_path=args.catalogue,
            output_dir=args.output_dir,
            export_path=args.production_export,
            recon_path=args.canonical_reconciliation,
            target_readiness_path=args.target_readiness,
            cache_path=args.cache_path,
            work_order_id=args.work_order,
        )
    print(json.dumps({
        "status": "PASS",
        "per_call_records": result["manifest"]["counts"]["per_call_records"],
        "index_join_rows": result["manifest"]["counts"]["index_join_rows"],
        "denominator_rows": result["manifest"]["counts"]["denominator_reconciliation_rows"],
        "unresolved_cases": result["manifest"]["counts"]["unresolved_cases"],
        "manifest_path": result["manifest"]["manifest_path"] if "manifest_path" in result["manifest"] else str(args.output_dir / "reader_trace_batch_manifest.json"),
        "manifest_sha256": result["manifest"]["manifest_sha256"],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())