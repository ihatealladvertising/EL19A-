#!/usr/bin/env python3
"""Read-only validator/serializer for SH705x Reader Trace Graph v0.1 and v0.2.

This is an additive extension to sh705x-datamodel-v1.0.0. It does not decode
SH-2 instructions or replace the existing scanner/indexer. Stdlib only.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import platform
import re
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

SCHEMA_VERSION = "sh705x-reader-trace-graph-v0.1"
SCHEMA_VERSION_V0_2 = "sh705x-reader-trace-graph-v0.2"
SUPPORTED_SCHEMA_VERSIONS = {SCHEMA_VERSION, SCHEMA_VERSION_V0_2}
CFG_SCHEMA_VERSION = "sh705x-reader-cfg-v0.2"
DATA_MODEL_VERSION = "sh705x-datamodel-v1.0.0"
NODE_KINDS = {
    "rom_object", "rom_literal_pool", "code_site", "lookup_helper",
    "ram_cell", "register", "branch_condition", "consumer",
    "unresolved_boundary",
}
EDGE_BASES = {
    "direct_observation", "reported_observation", "derived",
    "heuristic", "unresolved",
}
CONFIDENCE = {"high", "medium", "low", "unknown"}
HASH_LENGTHS = {"sha256": 64, "git_blob_sha1": 40}
CFG_EXIT_KINDS = {
    "conditional", "unconditional", "call", "return", "rts", "unknown", "unsupported",
}
CFG_EDGE_KINDS = {
    "conditional_true", "conditional_false", "unconditional", "fallthrough",
    "delay_slot", "call", "return", "unknown", "unsupported",
}
MERGE_RESOLUTION_STATUSES = {"agreed", "conflicting", "unresolved"}
TRANSFORM_KINDS = {"shift", "scale", "clamp", "index"}
ADDRESS_DOMAINS = {"rom_ea", "ram_ea", "file_offset", "register", "unknown"}
FORBIDDEN_WALL_CLOCK_KEYS = {
    "timestamp", "created_at", "run_date", "generated_at", "wall_clock", "datetime", "utc_now",
}


class TraceValidationError(ValueError):
    """Reader trace graph contract violation."""


def _fail(message: str) -> None:
    raise TraceValidationError(message)


def _hex_digest(value: Any, length: int) -> bool:
    return (
        isinstance(value, str)
        and len(value) == length
        and re.fullmatch(r"[0-9a-fA-F]+", value) is not None
    )


def _is_nonneg_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _validate_memory_events(events: Any, label: str) -> None:
    if not isinstance(events, list):
        _fail(f"{label} must be a list")
    for i, event in enumerate(events):
        prefix = f"{label}[{i}]"
        if not isinstance(event, Mapping):
            _fail(f"{prefix} must be an object")
        if not isinstance(event.get("event_id"), str) or not event["event_id"].strip():
            _fail(f"{prefix}.event_id is required")
        if not _is_nonneg_int(event.get("pc")):
            _fail(f"{prefix}.pc must be a non-negative integer")
        if event.get("access") not in {"read", "write"}:
            _fail(f"{prefix}.access must be read or write")
        if event.get("width_bytes") not in {1, 2, 4}:
            _fail(f"{prefix}.width_bytes must be 1, 2 or 4")
        if event.get("addressing_mode") not in {
            "register_indirect", "postincrement", "predecrement",
            "indexed", "displaced", "gbr_relative",
        }:
            _fail(f"{prefix}.addressing_mode is invalid")
        if event.get("address_resolution") not in {"computed", "symbolic"}:
            _fail(f"{prefix}.address_resolution is invalid")
        effective = event.get("effective_data_ea")
        if effective is not None and not _is_nonneg_int(effective):
            _fail(f"{prefix}.effective_data_ea must be null or a non-negative integer")
        if event.get("address_resolution") == "computed" and effective is None:
            _fail(f"{prefix} computed address requires effective_data_ea")
        if event.get("address_resolution") == "symbolic" and effective is not None:
            _fail(f"{prefix} symbolic address cannot carry effective_data_ea")
        if event.get("address_space") != "SH2_DATA_EA_CANDIDATE":
            _fail(f"{prefix}.address_space must remain SH2_DATA_EA_CANDIDATE")
        if event.get("memory_classification") != "unclassified_data_memory":
            _fail(f"{prefix}.memory_classification must remain unclassified_data_memory")
        for domain in ("ram_ea", "rom_ea", "file_offset"):
            if event.get(domain) is not None:
                _fail(f"{prefix}.{domain} cannot be asserted without an independent address map")
        if event.get("signedness") not in {"signed", "not_applicable"}:
            _fail(f"{prefix}.signedness is invalid")
        if event.get("load_extension") not in {
            "sign_extend_8_to_32", "sign_extend_16_to_32", "none",
        }:
            _fail(f"{prefix}.load_extension is invalid")
        for key in ("displacement", "displacement_scale"):
            if not _is_nonneg_int(event.get(key)):
                _fail(f"{prefix}.{key} must be a non-negative integer")
        for key in ("base_value", "index_value", "source_value"):
            value = event.get(key)
            if value is not None and not _is_nonneg_int(value):
                _fail(f"{prefix}.{key} must be null or a non-negative integer")
        for key in ("base_register", "index_register", "source_register", "destination_register"):
            value = event.get(key)
            if value is not None and value != "GBR" and not re.fullmatch(r"R(?:[0-9]|1[0-5])", str(value)):
                _fail(f"{prefix}.{key} is not a valid SH-2 register")
        if event.get("source_value_origin") is not None and not isinstance(event.get("source_value_origin"), str):
            _fail(f"{prefix}.source_value_origin must be a string or null")
        if not isinstance(event.get("address_expression"), str) or not event["address_expression"].strip():
            _fail(f"{prefix}.address_expression is required")
        if "path_variant_id" in event and (
            not isinstance(event["path_variant_id"], str) or not event["path_variant_id"].strip()
        ):
            _fail(f"{prefix}.path_variant_id must be a non-empty string")


def _validate_cfg(cfg: Mapping[str, Any], document: Mapping[str, Any], evidence_ids: set[str]) -> None:
    if not isinstance(cfg, Mapping):
        _fail("cfg must be an object")
    if cfg.get("schema") != CFG_SCHEMA_VERSION:
        _fail(f"cfg.schema must be {CFG_SCHEMA_VERSION}")
    for key in ("entry_target_ea", "entry_call_pc", "helper_ea"):
        if not _is_nonneg_int(cfg.get(key)):
            _fail(f"cfg.{key} must be a non-negative integer")
    if cfg["entry_target_ea"] != document["target_object"]["ea"]:
        _fail("cfg.entry_target_ea must match target_object.ea")
    if cfg["entry_call_pc"] != document["call_ref"]["call_pc"]:
        _fail("cfg.entry_call_pc must match call_ref.call_pc")
    if cfg["helper_ea"] != document["call_ref"]["helper_ea"]:
        _fail("cfg.helper_ea must match call_ref.helper_ea")

    blocks = cfg.get("blocks")
    if not isinstance(blocks, list) or not blocks:
        _fail("cfg.blocks must be a non-empty list")
    block_ids = set()
    for i, blk in enumerate(blocks):
        if not isinstance(blk, Mapping):
            _fail(f"cfg.blocks[{i}] must be an object")
        bid = blk.get("block_id")
        if not isinstance(bid, str) or not bid.strip() or bid in block_ids:
            _fail(f"cfg.blocks[{i}] requires a unique block_id")
        block_ids.add(bid)
        start_pc = blk.get("start_pc")
        end_pc = blk.get("end_pc_exclusive")
        if not _is_nonneg_int(start_pc) or not _is_nonneg_int(end_pc) or end_pc <= start_pc:
            _fail(f"cfg.blocks[{i}] requires half-open start_pc < end_pc_exclusive")
        insns = blk.get("instructions")
        if not isinstance(insns, list) or not insns:
            _fail(f"cfg.blocks[{i}].instructions must be a non-empty list")
        for j, insn in enumerate(insns):
            if not isinstance(insn, Mapping):
                _fail(f"cfg.blocks[{i}].instructions[{j}] must be an object")
            if not _is_nonneg_int(insn.get("pc")):
                _fail(f"cfg.blocks[{i}].instructions[{j}].pc must be an integer")
            if not isinstance(insn.get("word_hex"), str) or not insn["word_hex"].strip():
                _fail(f"cfg.blocks[{i}].instructions[{j}].word_hex is required")
            if insn.get("decode_status") not in {"supported", "unsupported"}:
                _fail(f"cfg.blocks[{i}].instructions[{j}] has invalid decode_status")
            if not isinstance(insn.get("fields"), Mapping):
                _fail(f"cfg.blocks[{i}].instructions[{j}].fields must be an object")
        if not isinstance(blk.get("predecessors"), list) or not isinstance(blk.get("successors"), list):
            _fail(f"cfg.blocks[{i}] requires predecessors and successors lists")
        if blk.get("exit_kind") not in CFG_EXIT_KINDS:
            _fail(f"cfg.blocks[{i}] has invalid exit_kind")
        refs = blk.get("evidence_refs", [])
        if not isinstance(refs, list) or any(ref not in evidence_ids for ref in refs):
            _fail(f"cfg.blocks[{i}] contains unknown evidence_refs")

    edges = cfg.get("edges")
    if not isinstance(edges, list):
        _fail("cfg.edges must be a list")
    edge_ids = set()
    for i, edge in enumerate(edges):
        if not isinstance(edge, Mapping):
            _fail(f"cfg.edges[{i}] must be an object")
        eid = edge.get("edge_id")
        if not isinstance(eid, str) or not eid.strip() or eid in edge_ids:
            _fail(f"cfg.edges[{i}] requires a unique edge_id")
        edge_ids.add(eid)
        if not isinstance(edge.get("from_block"), str) or not isinstance(edge.get("to_block"), str):
            _fail(f"cfg.edges[{i}] requires string from_block and to_block")
        if edge.get("kind") not in CFG_EDGE_KINDS:
            _fail(f"cfg.edges[{i}] has invalid kind")
        if edge.get("basis") not in EDGE_BASES:
            _fail(f"cfg.edges[{i}] has invalid basis")
        if edge.get("confidence", "unknown") not in CONFIDENCE:
            _fail(f"cfg.edges[{i}] has invalid confidence")
        if not isinstance(edge.get("relation"), str) or not edge["relation"].strip():
            _fail(f"cfg.edges[{i}].relation is required")
        refs = edge.get("evidence_refs", [])
        if not isinstance(refs, list) or any(ref not in evidence_ids for ref in refs):
            _fail(f"cfg.edges[{i}] contains unknown evidence_refs")
        if edge["basis"] != "unresolved" and not refs:
            _fail(f"cfg.edges[{i}] asserted transition requires evidence_refs")

    merges = cfg.get("merges")
    if not isinstance(merges, list):
        _fail("cfg.merges must be a list")
    merge_ids = set()
    for i, merge in enumerate(merges):
        if not isinstance(merge, Mapping):
            _fail(f"cfg.merges[{i}] must be an object")
        mid = merge.get("merge_id")
        if not isinstance(mid, str) or not mid.strip() or mid in merge_ids:
            _fail(f"cfg.merges[{i}] requires a unique merge_id")
        merge_ids.add(mid)
        if not _is_nonneg_int(merge.get("at_pc")):
            _fail(f"cfg.merges[{i}].at_pc must be a non-negative integer")
        if merge.get("resolution_status") not in MERGE_RESOLUTION_STATUSES:
            _fail(f"cfg.merges[{i}] has invalid resolution_status")
        alts = merge.get("alternatives")
        if not isinstance(alts, list) or not alts:
            _fail(f"cfg.merges[{i}].alternatives must be a non-empty list")
        for j, alt in enumerate(alts):
            if not isinstance(alt, Mapping):
                _fail(f"cfg.merges[{i}].alternatives[{j}] must be an object")
            for k in ("state_id", "incoming_edge_id", "register_state_ref", "ram_state_ref"):
                if not isinstance(alt.get(k), str) or not alt[k].strip():
                    _fail(f"cfg.merges[{i}].alternatives[{j}].{k} is required")
            if alt.get("basis") not in EDGE_BASES:
                _fail(f"cfg.merges[{i}].alternatives[{j}] has invalid basis")
            refs = alt.get("evidence_refs", [])
            if not isinstance(refs, list) or any(ref not in evidence_ids for ref in refs):
                _fail(f"cfg.merges[{i}].alternatives[{j}] contains unknown evidence_refs")

    for field in ("unknown_transitions", "unsupported_transitions"):
        items = cfg.get(field)
        if not isinstance(items, list):
            _fail(f"cfg.{field} must be a list")
        for i, item in enumerate(items):
            if not isinstance(item, Mapping):
                _fail(f"cfg.{field}[{i}] must be an object")
            if not _is_nonneg_int(item.get("at_pc")):
                _fail(f"cfg.{field}[{i}].at_pc must be an integer")
            if not item.get("reason") or not item.get("required_evidence"):
                _fail(f"cfg.{field}[{i}] requires reason and required_evidence")
            if item.get("status") != "unresolved":
                _fail(f"cfg.{field}[{i}].status must be unresolved")

    call_sites = cfg.get("call_site_states", [])
    if not isinstance(call_sites, list):
        _fail("cfg.call_site_states must be a list")
    call_path_ids = set()
    for i, state in enumerate(call_sites):
        if not isinstance(state, Mapping):
            _fail(f"cfg.call_site_states[{i}] must be an object")
        path_id = state.get("path_variant_id")
        if not isinstance(path_id, str) or not path_id.strip() or path_id in call_path_ids:
            _fail(f"cfg.call_site_states[{i}] requires a unique path_variant_id")
        call_path_ids.add(path_id)
        for key in ("call_pc", "caller_entry_pc"):
            if not _is_nonneg_int(state.get(key)):
                _fail(f"cfg.call_site_states[{i}].{key} must be a non-negative integer")
        if state.get("call_kind") not in {"bsr", "indirect_jsr"}:
            _fail(f"cfg.call_site_states[{i}].call_kind is invalid")
        if not isinstance(state.get("block_id"), str) or not state["block_id"].strip():
            _fail(f"cfg.call_site_states[{i}].block_id is required")
        if state.get("helper_ea") is not None and not _is_nonneg_int(state.get("helper_ea")):
            _fail(f"cfg.call_site_states[{i}].helper_ea must be null or a non-negative integer")
        if not isinstance(state.get("helper_resolution_status"), str):
            _fail(f"cfg.call_site_states[{i}].helper_resolution_status is required")
        if state.get("path_basis") not in EDGE_BASES:
            _fail(f"cfg.call_site_states[{i}].path_basis is invalid")
        if state.get("path_confidence") not in CONFIDENCE:
            _fail(f"cfg.call_site_states[{i}].path_confidence is invalid")
        delay = state.get("delay_slot")
        if not isinstance(delay, Mapping) or delay.get("status") not in {"present", "unavailable"}:
            _fail(f"cfg.call_site_states[{i}].delay_slot is invalid")
        for map_key in ("pre_delay_slot_registers", "pre_delay_slot_origins"):
            reg_map = state.get(map_key)
            if not isinstance(reg_map, Mapping):
                _fail(f"cfg.call_site_states[{i}].{map_key} must be an object")
            if any(not re.fullmatch(r"R(?:[0-9]|1[0-5])", str(k)) for k in reg_map):
                _fail(f"cfg.call_site_states[{i}].{map_key} has an invalid register key")
        for map_key in ("helper_entry_registers", "helper_entry_origins"):
            reg_map = state.get(map_key)
            if reg_map is not None and not isinstance(reg_map, Mapping):
                _fail(f"cfg.call_site_states[{i}].{map_key} must be an object or null")
        refs = state.get("evidence_refs", [])
        if not isinstance(refs, list) or any(ref not in evidence_ids for ref in refs):
            _fail(f"cfg.call_site_states[{i}] contains unknown evidence_refs")
        _validate_memory_events(state.get("memory_events", []), f"cfg.call_site_states[{i}].memory_events")


def _validate_call_state(
    call_state: Mapping[str, Any],
    document: Mapping[str, Any],
    node_ids: set[str],
    evidence_ids: set[str],
) -> None:
    if not isinstance(call_state, Mapping):
        _fail("call_state must be an object")
    required = {
        "call_site_id", "target_ea", "call_pc", "call_form", "helper_ea",
        "helper_symbol", "register_inputs", "ram_inputs", "argument_contract",
        "transforms", "result_destinations", "consumer_refs",
    }
    missing = sorted(required - set(call_state))
    if missing:
        _fail("call_state missing required fields: " + ", ".join(missing))
    if not isinstance(call_state["call_site_id"], str) or not call_state["call_site_id"].strip():
        _fail("call_state.call_site_id must be non-empty")
    for k in ("target_ea", "call_pc", "helper_ea"):
        if not _is_nonneg_int(call_state.get(k)):
            _fail(f"call_state.{k} must be a non-negative integer")
    if call_state["target_ea"] != document["target_object"]["ea"]:
        _fail("call_state.target_ea must match target_object.ea")
    if call_state["call_pc"] != document["call_ref"]["call_pc"]:
        _fail("call_state.call_pc must match call_ref.call_pc")
    if call_state["helper_ea"] != document["call_ref"]["helper_ea"]:
        _fail("call_state.helper_ea must match call_ref.helper_ea")
    if not isinstance(call_state["call_form"], str) or not call_state["call_form"].strip():
        _fail("call_state.call_form is required")
    m_sym = re.fullmatch(r"sub_([0-9a-fA-F]+)", str(call_state.get("helper_symbol", "")).strip())
    if not m_sym or int(m_sym.group(1), 16) != call_state["helper_ea"]:
        _fail("call_state.helper_symbol must match sub_<hex> of call_state.helper_ea")

    for i, reg_in in enumerate(call_state["register_inputs"]):
        if not isinstance(reg_in, Mapping):
            _fail(f"call_state.register_inputs[{i}] must be an object")
        for k in ("register", "value_origin"):
            if not isinstance(reg_in.get(k), str) or not reg_in[k].strip():
                _fail(f"call_state.register_inputs[{i}].{k} is required")
        if reg_in.get("basis") not in EDGE_BASES:
            _fail(f"call_state.register_inputs[{i}] has invalid basis")
        refs = reg_in.get("evidence_refs", [])
        if not isinstance(refs, list) or any(ref not in evidence_ids for ref in refs):
            _fail(f"call_state.register_inputs[{i}] contains unknown evidence_refs")

    for i, ram_in in enumerate(call_state["ram_inputs"]):
        if not isinstance(ram_in, Mapping):
            _fail(f"call_state.ram_inputs[{i}] must be an object")
        if ram_in.get("basis") not in EDGE_BASES:
            _fail(f"call_state.ram_inputs[{i}] has invalid basis")
        refs = ram_in.get("evidence_refs", [])
        if not isinstance(refs, list) or any(ref not in evidence_ids for ref in refs):
            _fail(f"call_state.ram_inputs[{i}] contains unknown evidence_refs")

    arg_contract = call_state["argument_contract"]
    if not isinstance(arg_contract, Mapping):
        _fail("call_state.argument_contract must be an object")
    if not isinstance(arg_contract.get("argument_registers"), list):
        _fail("call_state.argument_contract.argument_registers must be a list")
    arg_refs = arg_contract.get("evidence_refs", [])
    if not isinstance(arg_refs, list) or any(ref not in evidence_ids for ref in arg_refs):
        _fail("call_state.argument_contract contains unknown evidence_refs")

    for i, xform in enumerate(call_state["transforms"]):
        if not isinstance(xform, Mapping):
            _fail(f"call_state.transforms[{i}] must be an object")
        if xform.get("kind") not in TRANSFORM_KINDS:
            _fail(f"call_state.transforms[{i}].kind must be one of {sorted(TRANSFORM_KINDS)}")
        if not isinstance(xform.get("parameters"), Mapping):
            _fail(f"call_state.transforms[{i}].parameters must be an object")
        if not isinstance(xform.get("status"), str) or not xform["status"].strip():
            _fail(f"call_state.transforms[{i}].status is required")
        if xform.get("basis") not in EDGE_BASES:
            _fail(f"call_state.transforms[{i}] has invalid basis")
        refs = xform.get("evidence_refs", [])
        if not isinstance(refs, list) or any(ref not in evidence_ids for ref in refs):
            _fail(f"call_state.transforms[{i}] contains unknown evidence_refs")

    for i, dest in enumerate(call_state["result_destinations"]):
        if not isinstance(dest, Mapping):
            _fail(f"call_state.result_destinations[{i}] must be an object")
        if not isinstance(dest.get("taint"), bool):
            _fail(f"call_state.result_destinations[{i}].taint must be boolean")
        if dest.get("basis") not in EDGE_BASES:
            _fail(f"call_state.result_destinations[{i}] has invalid basis")
        if not dest["taint"] and dest["basis"] in {"direct_observation", "derived"}:
            _fail(f"call_state.result_destinations[{i}] near/untainted store cannot claim causal derived/direct basis")
        refs = dest.get("evidence_refs", [])
        if not isinstance(refs, list) or any(ref not in evidence_ids for ref in refs):
            _fail(f"call_state.result_destinations[{i}] contains unknown evidence_refs")

    for ref in call_state["consumer_refs"]:
        if not isinstance(ref, str) or ref not in node_ids:
            _fail(f"call_state.consumer_refs contains unknown node {ref!r}")

    if "cfg_call_site_states" in call_state:
        variants = call_state["cfg_call_site_states"]
        if not isinstance(variants, list):
            _fail("call_state.cfg_call_site_states must be a list")
        variant_ids = set()
        for i, state in enumerate(variants):
            if not isinstance(state, Mapping):
                _fail(f"call_state.cfg_call_site_states[{i}] must be an object")
            path_id = state.get("path_variant_id")
            if not isinstance(path_id, str) or not path_id.strip() or path_id in variant_ids:
                _fail(f"call_state.cfg_call_site_states[{i}] requires a unique path_variant_id")
            variant_ids.add(path_id)
            if state.get("target_ea") != call_state["target_ea"]:
                _fail(f"call_state.cfg_call_site_states[{i}].target_ea must match call_state.target_ea")
            if state.get("call_pc") != call_state["call_pc"]:
                _fail(f"call_state.cfg_call_site_states[{i}].call_pc must match call_state.call_pc")
            if state.get("reference_helper_ea") != call_state["helper_ea"]:
                _fail(f"call_state.cfg_call_site_states[{i}].reference_helper_ea must match call_state.helper_ea")
            processor_helper = state.get("processor_helper_ea")
            if processor_helper is not None and processor_helper != call_state["helper_ea"]:
                _fail(f"call_state.cfg_call_site_states[{i}] has conflicting processor helper identity")
            if state.get("helper_identity_status") not in {
                "processor_resolved_exact_match", "reference_only_cfg_helper_unresolved"
            }:
                _fail(f"call_state.cfg_call_site_states[{i}].helper_identity_status is invalid")
            refs = state.get("evidence_refs", [])
            if not isinstance(refs, list) or any(ref not in evidence_ids for ref in refs):
                _fail(f"call_state.cfg_call_site_states[{i}] contains unknown evidence_refs")
            _validate_memory_events(
                state.get("memory_events", []),
                f"call_state.cfg_call_site_states[{i}].memory_events",
            )


def _validate_helper_effects(effects: Any, evidence_ids: set[str]) -> None:
    if not isinstance(effects, list):
        _fail("helper_effects must be a list")
    for i, eff in enumerate(effects):
        if not isinstance(eff, Mapping):
            _fail(f"helper_effects[{i}] must be an object")
        for k in ("effect_id", "helper_symbol", "scope", "status"):
            if not isinstance(eff.get(k), str) or not eff[k].strip():
                _fail(f"helper_effects[{i}].{k} is required")
        if not _is_nonneg_int(eff.get("helper_ea")):
            _fail(f"helper_effects[{i}].helper_ea must be a non-negative integer")
        reg_eff = eff.get("register_effects")
        if not isinstance(reg_eff, Mapping) or not isinstance(reg_eff.get("status"), str):
            _fail(f"helper_effects[{i}].register_effects requires status")
        refs = eff.get("evidence_refs", [])
        if not isinstance(refs, list) or any(ref not in evidence_ids for ref in refs):
            _fail(f"helper_effects[{i}] contains unknown evidence_refs")
        if reg_eff.get("status") == "proven" and not refs:
            _fail(f"helper_effects[{i}] proven register effects require evidence_refs")


def _validate_address_records(records: Any) -> None:
    if not isinstance(records, list):
        _fail("address_records must be a list")
    seen_ids = set()
    for i, rec in enumerate(records):
        if not isinstance(rec, Mapping):
            _fail(f"address_records[{i}] must be an object")
        rid = rec.get("record_id")
        if not isinstance(rid, str) or not rid.strip() or rid in seen_ids:
            _fail(f"address_records[{i}] requires unique record_id")
        seen_ids.add(rid)
        if rec.get("address_domain") not in ADDRESS_DOMAINS:
            _fail(f"address_records[{i}] has invalid address_domain")
        for key in ("translation_provenance", "resolution_status"):
            if not isinstance(rec.get(key), str) or not rec[key].strip():
                _fail(f"address_records[{i}].{key} is required")
        ea = rec.get("ea")
        fo = rec.get("file_offset")
        if ea is not None and not _is_nonneg_int(ea):
            _fail(f"address_records[{i}].ea must be integer or null")
        if fo is not None and not _is_nonneg_int(fo):
            _fail(f"address_records[{i}].file_offset must be integer or null")
        if rec["address_domain"] != "register" and ea is None and fo is None:
            _fail(f"address_records[{i}] non-register record requires ea or file_offset")


def _validate_migration(migration: Any, evidence_ids: set[str]) -> None:
    if not isinstance(migration, Mapping):
        _fail("migration must be an object")
    if migration.get("from_schema") != SCHEMA_VERSION:
        _fail(f"migration.from_schema must be {SCHEMA_VERSION}")
    if migration.get("to_schema") != SCHEMA_VERSION_V0_2:
        _fail(f"migration.to_schema must be {SCHEMA_VERSION_V0_2}")
    if not _hex_digest(migration.get("source_graph_sha256"), 64):
        _fail("migration.source_graph_sha256 must be SHA-256")
    if not _hex_digest(migration.get("derived_graph_sha256"), 64):
        _fail("migration.derived_graph_sha256 must be SHA-256")
    if migration.get("dropped_members") != []:
        _fail("migration.dropped_members must be []")
    if migration.get("golden_immutable") is not True:
        _fail("migration.golden_immutable must be true")
    if not isinstance(migration.get("additive_members"), list):
        _fail("migration.additive_members must be a list")
    refs = migration.get("evidence_refs", [])
    if not isinstance(refs, list) or any(ref not in evidence_ids for ref in refs):
        _fail("migration contains unknown evidence_refs")


def _validate_run_metadata(meta: Any) -> None:
    if not isinstance(meta, Mapping):
        _fail("run_metadata must be an object")
    for k in FORBIDDEN_WALL_CLOCK_KEYS:
        if k in meta:
            _fail(f"run_metadata must not include wall-clock field {k!r}")
    for key in ("run_id", "output_schema_version", "deterministic_id", "tool_source_sha256", "python_version", "argv"):
        if key not in meta:
            _fail(f"run_metadata.{key} is required")
    if not isinstance(meta["run_id"], str) or not meta["run_id"].strip():
        _fail("run_metadata.run_id must be non-empty")
    if meta["output_schema_version"] not in SUPPORTED_SCHEMA_VERSIONS:
        _fail("run_metadata.output_schema_version is unsupported")
    if not _hex_digest(meta["deterministic_id"], 64):
        _fail("run_metadata.deterministic_id must be SHA-256")
    if not _hex_digest(meta["tool_source_sha256"], 64):
        _fail("run_metadata.tool_source_sha256 must be SHA-256")
    if not isinstance(meta["python_version"], str) or not meta["python_version"].strip():
        _fail("run_metadata.python_version must be non-empty")
    if not isinstance(meta["argv"], list):
        _fail("run_metadata.argv must be a list")


def validate_trace_graph(document: Mapping[str, Any]) -> List[str]:
    """Validate graph structure/provenance; return non-fatal reconciliation warnings."""
    if not isinstance(document, Mapping):
        _fail("trace graph must be a JSON object")
    warnings: List[str] = []
    required = {
        "schema_version", "data_model_version", "trace_id", "artifact",
        "target_object", "call_ref", "nodes", "edges", "evidence",
        "lookup_contract", "unresolved_boundaries", "coverage",
        "semantic_disposition",
    }
    missing = sorted(required - set(document))
    if missing:
        _fail("missing top-level fields: " + ", ".join(missing))
    if document["schema_version"] not in SUPPORTED_SCHEMA_VERSIONS:
        _fail("unsupported schema_version")
    if document["data_model_version"] != DATA_MODEL_VERSION:
        _fail("unsupported data_model_version")
    if not isinstance(document["trace_id"], str) or not document["trace_id"].strip():
        _fail("trace_id must be non-empty")

    artifact = document["artifact"]
    if not isinstance(artifact, Mapping):
        _fail("artifact must be an object")
    if artifact.get("processor_family") not in {"SH7055", "SH7058"}:
        _fail("artifact.processor_family must be SH7055 or SH7058")
    if not _hex_digest(artifact.get("decoded_sha256"), 64):
        _fail("artifact.decoded_sha256 must be SHA-256")
    if not artifact.get("artifact_id") or not artifact.get("source_path"):
        _fail("artifact_id and source_path are required")
    if artifact.get("md5") is not None and not _hex_digest(artifact["md5"], 32):
        _fail("artifact.md5 must be 32 hexadecimal characters")

    call = document["call_ref"]
    if not isinstance(call, Mapping):
        _fail("call_ref must be an object")
    if not isinstance(call.get("call_id"), str) or not call["call_id"].strip():
        _fail("call_ref.call_id is required")
    for key in ("call_pc", "helper_ea"):
        if not isinstance(call.get(key), int) or call[key] < 0:
            _fail(f"call_ref.{key} must be a non-negative integer")
    if not isinstance(call.get("call_form"), str) or not call["call_form"].strip():
        _fail("call_ref.call_form is required")

    target = document["target_object"]
    if not isinstance(target, Mapping):
        _fail("target_object must be an object")
    if not isinstance(target.get("ea"), int) or target["ea"] < 0:
        _fail("target_object.ea must be a non-negative integer")
    extent = target.get("byte_extent")
    dims = target.get("dimensions")
    widths = {"uint8": 1, "int8": 1, "uint16": 2, "int16": 2, "uint32": 4, "int32": 4}
    storage = target.get("storage_type")
    if not isinstance(extent, int) or extent <= 0:
        _fail("target_object.byte_extent must be positive")
    if not isinstance(dims, list) or len(dims) not in (1, 2, 3):
        _fail("target_object.dimensions must be a one-to-three element list")
    if any(not isinstance(n, int) or n <= 0 for n in dims):
        _fail("target_object dimensions must be positive integers")
    if storage not in widths:
        _fail("target_object.storage_type is unsupported")
    expected_extent = widths[storage]
    for n in dims:
        expected_extent *= n
    if extent != expected_extent:
        _fail(f"target_object extent mismatch: expected {expected_extent}, got {extent}")
    payload_sha = target.get("payload_sha256")
    if not _hex_digest(payload_sha, 64):
        _fail("target_object.payload_sha256 must be SHA-256")
    payload_hex = target.get("payload_hex")
    if payload_hex is not None:
        if not isinstance(payload_hex, str):
            _fail("target_object.payload_hex must be a string")
        try:
            payload = bytes.fromhex(payload_hex)
        except ValueError as exc:
            _fail(f"target_object.payload_hex invalid: {exc}")
        if len(payload) != extent:
            _fail(f"payload length mismatch: expected {extent}, got {len(payload)}")
        if hashlib.sha256(payload).hexdigest() != payload_sha.lower():
            _fail("payload_hex does not match payload_sha256")

    evidence = document["evidence"]
    if not isinstance(evidence, list) or not evidence:
        _fail("evidence must be a non-empty list")
    evidence_ids = set()
    for i, ev in enumerate(evidence):
        if not isinstance(ev, Mapping):
            _fail(f"evidence[{i}] must be an object")
        ev_id = ev.get("evidence_id")
        if not isinstance(ev_id, str) or not ev_id.strip() or ev_id in evidence_ids:
            _fail(f"evidence[{i}] requires a unique evidence_id")
        evidence_ids.add(ev_id)
        algorithm = ev.get("hash_algorithm")
        digest_len = HASH_LENGTHS.get(algorithm)
        if digest_len is None or not _hex_digest(ev.get("source_hash"), digest_len):
            _fail(f"evidence[{i}] has invalid explicit hash algorithm/digest")
        for key in ("source_path", "anchor", "evidence_class", "status", "extraction_method"):
            if not ev.get(key):
                _fail(f"evidence[{i}].{key} is required")

    nodes = document["nodes"]
    if not isinstance(nodes, list) or not nodes:
        _fail("nodes must be a non-empty list")
    node_ids = set()
    for i, node in enumerate(nodes):
        if not isinstance(node, Mapping):
            _fail(f"nodes[{i}] must be an object")
        node_id = node.get("node_id")
        if not isinstance(node_id, str) or not node_id.strip() or node_id in node_ids:
            _fail(f"nodes[{i}] requires a unique node_id")
        node_ids.add(node_id)
        if node.get("kind") not in NODE_KINDS:
            _fail(f"nodes[{i}] has invalid kind")
        refs = node.get("evidence_refs", [])
        if not isinstance(refs, list) or any(ref not in evidence_ids for ref in refs):
            _fail(f"nodes[{i}] contains unknown evidence_refs")
        if node.get("confidence", "unknown") not in CONFIDENCE:
            _fail(f"nodes[{i}] has invalid confidence")

    edges = document["edges"]
    if not isinstance(edges, list) or not edges:
        _fail("edges must be a non-empty list")
    edge_ids = set()
    for i, edge in enumerate(edges):
        if not isinstance(edge, Mapping):
            _fail(f"edges[{i}] must be an object")
        edge_id = edge.get("edge_id")
        if not isinstance(edge_id, str) or not edge_id.strip() or edge_id in edge_ids:
            _fail(f"edges[{i}] requires a unique edge_id")
        edge_ids.add(edge_id)
        if edge.get("from_node") not in node_ids or edge.get("to_node") not in node_ids:
            _fail(f"edges[{i}] has an unknown endpoint")
        if not isinstance(edge.get("relation"), str) or not edge["relation"].strip():
            _fail(f"edges[{i}].relation is required")
        if edge.get("basis") not in EDGE_BASES:
            _fail(f"edges[{i}] has invalid basis")
        if edge.get("confidence", "unknown") not in CONFIDENCE:
            _fail(f"edges[{i}] has invalid confidence")
        refs = edge.get("evidence_refs", [])
        if not isinstance(refs, list) or any(ref not in evidence_ids for ref in refs):
            _fail(f"edges[{i}] contains unknown evidence_refs")
        if edge["basis"] != "unresolved" and not refs:
            _fail(f"edges[{i}] asserted relationship requires evidence_refs")

    boundaries = document["unresolved_boundaries"]
    if not isinstance(boundaries, list):
        _fail("unresolved_boundaries must be a list")
    boundary_ids = set()
    for i, boundary in enumerate(boundaries):
        if not isinstance(boundary, Mapping):
            _fail(f"unresolved_boundaries[{i}] must be an object")
        bid = boundary.get("boundary_id")
        if not isinstance(bid, str) or not bid.strip() or bid in boundary_ids:
            _fail(f"unresolved_boundaries[{i}] requires a unique boundary_id")
        boundary_ids.add(bid)
        if boundary.get("at_node") is not None and boundary["at_node"] not in node_ids:
            _fail(f"unresolved_boundaries[{i}] has an unknown at_node")
        if not boundary.get("reason") or not boundary.get("required_evidence"):
            _fail(f"unresolved_boundaries[{i}] requires reason and required_evidence")

    lookup = document["lookup_contract"]
    if not isinstance(lookup, Mapping):
        _fail("lookup_contract must be an object")
    if lookup.get("query_source_node") not in node_ids or lookup.get("helper_node") not in node_ids:
        _fail("lookup_contract references unknown query/helper nodes")
    for key in ("query_type", "axis_model", "interpolation", "upper_boundary"):
        if key not in lookup:
            _fail(f"lookup_contract.{key} is required")
    axis = lookup["axis_model"]
    if isinstance(axis, Mapping):
        start, step, count = axis.get("start"), axis.get("step"), axis.get("point_count")
        reported_last = axis.get("reported_last_coordinate")
        if all(isinstance(x, int) for x in (start, step, count)) and count > 0:
            derived = start + step * (count - 1)
            if reported_last is not None and reported_last != derived:
                warnings.append(
                    f"implicit-grid endpoint conflict: reported {reported_last}, derived {derived}; retain unresolved"
                )

    coverage = document["coverage"]
    if not isinstance(coverage, Mapping) or not coverage.get("start") or not coverage.get("stop"):
        _fail("coverage.start and coverage.stop are required")
    listing_hash = coverage.get("source_listing_sha256")
    if listing_hash is not None and not _hex_digest(listing_hash, 64):
        _fail("coverage.source_listing_sha256 must be SHA-256 or null")
    if not isinstance(coverage.get("independent_redecode_performed"), bool):
        _fail("coverage.independent_redecode_performed must be boolean")

    semantic = document["semantic_disposition"]
    if not isinstance(semantic, Mapping):
        _fail("semantic_disposition must be an object")
    for key in ("physical_identity", "promotion", "evidence_grade"):
        if not isinstance(semantic.get(key), str) or not semantic[key].strip():
            _fail(f"semantic_disposition.{key} is required")
    if semantic["physical_identity"] == "unresolved" and semantic["promotion"] not in {"not_supported", "deferred"}:
        warnings.append("physical identity unresolved but promotion is not withheld")

    # Additive v0.2 section validation (applied only when present; unknown fields ignored).
    if "cfg" in document and document["cfg"] is not None:
        _validate_cfg(document["cfg"], document, evidence_ids)
    if "call_state" in document and document["call_state"] is not None:
        _validate_call_state(document["call_state"], document, node_ids, evidence_ids)
    if "helper_effects" in document and document["helper_effects"] is not None:
        _validate_helper_effects(document["helper_effects"], evidence_ids)
    if "address_records" in document and document["address_records"] is not None:
        _validate_address_records(document["address_records"])
    if "migration" in document and document["migration"] is not None:
        _validate_migration(document["migration"], evidence_ids)
    if "run_metadata" in document and document["run_metadata"] is not None:
        _validate_run_metadata(document["run_metadata"])
    return warnings


def _canonical_dumps(document: Mapping[str, Any]) -> str:
    return json.dumps(document, sort_keys=True, indent=2, ensure_ascii=False) + "\n"


def compute_deterministic_id(run_id: str, document: Mapping[str, Any]) -> str:
    """Compute sha256(run_id + canonical_dump(output)) without recursive hash fields."""
    if not isinstance(run_id, str) or not run_id.strip():
        _fail("run_id must be non-empty")
    snapshot = copy.deepcopy(dict(document))
    if isinstance(snapshot.get("run_metadata"), Mapping):
        rm = dict(snapshot["run_metadata"])
        rm.pop("deterministic_id", None)
        snapshot["run_metadata"] = rm
    if isinstance(snapshot.get("migration"), Mapping):
        mg = dict(snapshot["migration"])
        mg.pop("derived_graph_sha256", None)
        snapshot["migration"] = mg
    payload = f"{run_id}{_canonical_dumps(snapshot)}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def build_run_metadata(
    document: Mapping[str, Any],
    *,
    run_id: str,
    tool_path: Optional[os.PathLike[str] | str] = None,
    argv: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """Construct date-free run_metadata envelope conforming to R-ENV-03."""
    source_path = Path(tool_path) if tool_path is not None else Path(__file__)
    tool_sha = hashlib.sha256(source_path.read_bytes()).hexdigest()
    meta: Dict[str, Any] = {
        "run_id": run_id,
        "output_schema_version": str(document.get("schema_version", SCHEMA_VERSION_V0_2)),
        "tool_source_sha256": tool_sha,
        "python_version": platform.python_version(),
        "argv": [str(a) for a in (argv if argv is not None else sys.argv)],
    }
    temp_doc = copy.deepcopy(dict(document))
    temp_doc["run_metadata"] = dict(meta)
    meta["deterministic_id"] = compute_deterministic_id(run_id, temp_doc)
    return meta


def migrate_trace_graph_v01_to_v02(
    v01_graph: Mapping[str, Any],
    *,
    additive_members: Optional[Mapping[str, Any]] = None,
    evidence_refs: Optional[Sequence[str]] = None,
    run_id: str = "reader-trace-v02-migration",
    tool_path: Optional[os.PathLike[str] | str] = None,
    argv: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """Create an immutable additive v0.2 graph from a golden or enriched v0.1 graph."""
    if not isinstance(v01_graph, Mapping):
        _fail("v01_graph must be an object")
    if v01_graph.get("schema_version") != SCHEMA_VERSION:
        _fail(f"migration source must use schema_version {SCHEMA_VERSION}")
    source_sha = trace_sha256(v01_graph)

    out = copy.deepcopy(dict(v01_graph))
    out["schema_version"] = SCHEMA_VERSION_V0_2
    added_names: List[str] = []
    for key, val in (additive_members or {}).items():
        if key in v01_graph and isinstance(v01_graph[key], list) and isinstance(val, list):
            # Preserve all v0.1 items intact while adding additive entries cleanly.
            existing = list(out[key])
            for item in val:
                if item not in existing:
                    existing.append(copy.deepcopy(item))
            out[key] = existing
        else:
            out[key] = copy.deepcopy(val)
        added_names.append(str(key))

    refs = list(evidence_refs) if evidence_refs is not None else [out["evidence"][0]["evidence_id"]]
    migration_rec: Dict[str, Any] = {
        "from_schema": SCHEMA_VERSION,
        "to_schema": SCHEMA_VERSION_V0_2,
        "source_graph_sha256": source_sha,
        "additive_members": sorted(set(added_names)),
        "dropped_members": [],
        "golden_immutable": True,
        "evidence_refs": refs,
    }
    out["migration"] = migration_rec
    out["run_metadata"] = build_run_metadata(out, run_id=run_id, tool_path=tool_path, argv=argv)
    # Deterministic derived SHA over pre-stamped payload, then stamped and re-validated.
    temp = copy.deepcopy(out)
    temp["migration"] = dict(migration_rec)
    migration_rec["derived_graph_sha256"] = hashlib.sha256(
        _canonical_dumps(temp).encode("utf-8")
    ).hexdigest()
    out["run_metadata"] = build_run_metadata(out, run_id=run_id, tool_path=tool_path, argv=argv)
    validate_trace_graph(out)
    return out


def canonical_json(document: Mapping[str, Any]) -> str:
    validate_trace_graph(document)
    return _canonical_dumps(document)


def trace_sha256(document: Mapping[str, Any]) -> str:
    return hashlib.sha256(canonical_json(document).encode("utf-8")).hexdigest()


def write_trace_graph(path: os.PathLike[str] | str, document: Mapping[str, Any]) -> str:
    """Validate and atomically write deterministic JSON; return file SHA-256."""
    destination = Path(path)
    text = canonical_json(document)
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{destination.name}.", suffix=".tmp", dir=str(destination.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, destination)
    except Exception:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise
    return digest

