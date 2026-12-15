#!/usr/bin/env python3
"""Per-call static-flow and Reader Trace v0.2 CFG/state adapter.

Consumes raw per-call records emitted by build_static_indices.full_rom_analysis
and optional pinned ROM bytes decoded exclusively through the shared WO70069
SH705x processor backend (lib.romtool.processors.sh705x). Never introduces a
second decoder or promotes donor/physical calibration semantics.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

_REPO_ROOT = Path(__file__).resolve().parent.parent
_TOOLS_DIR = Path(__file__).resolve().parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
if str(_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_TOOLS_DIR))

from lib.romtool.processors.sh705x import (  # noqa: E402
    build_bounded_cfg,
    classify_delay_slot,
    decode_instruction,
    instruction_support,
    resolve_pc_relative_pool,
)
try:  # noqa: E402
    from tools.reader_trace_graph import (
        CFG_SCHEMA_VERSION,
        SCHEMA_VERSION,
        SCHEMA_VERSION_V0_2,
        migrate_trace_graph_v01_to_v02,
        validate_trace_graph,
        write_trace_graph,
    )
except ImportError:  # noqa: E402
    from reader_trace_graph import (
        CFG_SCHEMA_VERSION,
        SCHEMA_VERSION,
        SCHEMA_VERSION_V0_2,
        migrate_trace_graph_v01_to_v02,
        validate_trace_graph,
        write_trace_graph,
    )

SCHEMA = "sh705x-static-reader-calls-v0.1"
_QUERY_RE = re.compile(r"^r(?P<reg>\d+)\s*<-\s*(?P<ea>FFFF[0-9A-Fa-f]{4})$")
_HELPER_RE = re.compile(r"^sub_(?P<ea>[0-9A-Fa-f]{4,8})$")
_HEX_RE = re.compile(r"^(?:0x)?([0-9A-Fa-f]{1,8})$")
_WIDTHS = {"b", "w", "l"}
_EL19A_ROM_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"
_EL19A_PROCESSOR_FAMILY = "SH7058"


class StaticFlowAdapterError(ValueError):
    """Invalid or insufficient per-call static-flow evidence."""


def _parse_ea(value: Any, field: str) -> int:
    if isinstance(value, bool):
        raise StaticFlowAdapterError(f"{field} must be an address, not boolean")
    if isinstance(value, int) and value >= 0:
        return value
    if isinstance(value, str):
        match = _HEX_RE.fullmatch(value.strip())
        if match:
            return int(match.group(1), 16)
    raise StaticFlowAdapterError(f"{field} is not a valid hexadecimal address: {value!r}")


def _require_sha256(value: Any, field: str) -> str:
    if not isinstance(value, str) or re.fullmatch(r"[0-9a-fA-F]{64}", value) is None:
        raise StaticFlowAdapterError(f"{field} must be a 64-character SHA-256 digest")
    return value.lower()


def _helper_ea(symbol: Any) -> int | None:
    if not isinstance(symbol, str):
        return None
    match = _HELPER_RE.fullmatch(symbol.strip())
    return int(match.group("ea"), 16) if match else None


def _store_source_register(instruction: str) -> str | None:
    """Return the explicit register operand of a parsed MOV store, if recognized."""
    match = re.search(r"\bmov\.[bwl]\s+(r\d+)\s*,\s*@", instruction, re.IGNORECASE)
    return match.group(1).lower() if match else None


def _normalise_destination(raw: Any, where: str) -> Dict[str, Any]:
    if isinstance(raw, Mapping):
        get = lambda key: raw.get(key)
        ea = get("ram_ea")
        width = get("width")
        pc = get("write_pc")
        instruction = get("instruction")
        tainted = get("is_tainted")
    elif isinstance(raw, Sequence) and not isinstance(raw, (str, bytes, bytearray)) and len(raw) == 5:
        ea, width, pc, instruction, tainted = raw
    else:
        raise StaticFlowAdapterError(f"{where} must be a destination mapping or 5-field tuple")

    ea_value = _parse_ea(ea, f"{where}.ram_ea")
    pc_value = _parse_ea(pc, f"{where}.write_pc")
    if width not in _WIDTHS:
        raise StaticFlowAdapterError(f"{where}.width must be one of b/w/l")
    if not isinstance(instruction, str) or not instruction.strip():
        raise StaticFlowAdapterError(f"{where}.instruction must be non-empty text")
    if not isinstance(tainted, bool):
        raise StaticFlowAdapterError(f"{where}.is_tainted must be boolean")
    if not (0xFFFF0000 <= ea_value <= 0xFFFFD7FF):
        raise StaticFlowAdapterError(f"{where}.ram_ea is outside the tracked RAM range")
    return {
        "ram_ea": ea_value,
        "width": width,
        "write_pc": pc_value,
        "instruction": instruction.strip(),
        "is_tainted": tainted,
    }


def build_static_flow_call_document(
    cat_calls: Mapping[Any, Sequence[Mapping[str, Any]]],
    *,
    artifact_sha256: str,
    source_listing_sha256: str,
    source_listing_path: str,
) -> Dict[str, Any]:
    """Convert raw full_rom_analysis cat_calls into a deterministic JSON document.

    Input call rows are kept separate by (table EA, reader PC); no per-address
    aggregation of query inputs or destination stores is performed.
    """
    artifact_hash = _require_sha256(artifact_sha256, "artifact_sha256")
    listing_hash = _require_sha256(source_listing_sha256, "source_listing_sha256")
    if not isinstance(source_listing_path, str) or not source_listing_path.strip():
        raise StaticFlowAdapterError("source_listing_path must be non-empty")

    rows: List[Dict[str, Any]] = []
    seen = set()
    for raw_target, raw_calls in cat_calls.items():
        target_ea = _parse_ea(raw_target, "cat_calls target EA")
        if not isinstance(raw_calls, Sequence) or isinstance(raw_calls, (str, bytes, bytearray)):
            raise StaticFlowAdapterError(f"cat_calls[{raw_target!r}] must be a sequence")
        for i, call in enumerate(raw_calls):
            where = f"cat_calls[{raw_target!r}][{i}]"
            if not isinstance(call, Mapping):
                raise StaticFlowAdapterError(f"{where} must be a mapping")
            reader_pc = _parse_ea(call.get("reader_pc"), f"{where}.reader_pc")
            function = call.get("func")
            helper = call.get("helper")
            q_inputs = call.get("q_inputs", [])
            dests = call.get("dests", [])
            if not isinstance(function, str) or not function.strip():
                raise StaticFlowAdapterError(f"{where}.func must be non-empty text")
            if not isinstance(helper, str) or not helper.strip():
                raise StaticFlowAdapterError(f"{where}.helper must be non-empty text")
            if not isinstance(q_inputs, Sequence) or isinstance(q_inputs, (str, bytes, bytearray)):
                raise StaticFlowAdapterError(f"{where}.q_inputs must be a sequence")
            if not isinstance(dests, Sequence) or isinstance(dests, (str, bytes, bytearray)):
                raise StaticFlowAdapterError(f"{where}.dests must be a sequence")
            identity = (target_ea, reader_pc)
            if identity in seen:
                raise StaticFlowAdapterError(
                    f"duplicate per-call record for target 0x{target_ea:X} at PC 0x{reader_pc:X}"
                )
            seen.add(identity)
            rows.append({
                "target_ea": target_ea,
                "reader_pc": reader_pc,
                "function": function.strip(),
                "helper_symbol": helper.strip(),
                "helper_ea": _helper_ea(helper),
                "q_inputs": [
                    item.strip() if isinstance(item, str) else item
                    for item in q_inputs
                ],
                "dests": [
                    _normalise_destination(item, f"{where}.dests[{j}]")
                    for j, item in enumerate(dests)
                ],
            })

    if not rows:
        raise StaticFlowAdapterError("cat_calls contains no per-call records")
    rows.sort(key=lambda row: (row["target_ea"], row["reader_pc"], row["function"], row["helper_symbol"]))
    return {
        "schema": SCHEMA,
        "artifact_sha256": artifact_hash,
        "source_listing_sha256": listing_hash,
        "source_listing_path": source_listing_path.strip(),
        "calls": rows,
    }


def validate_static_flow_call_document(document: Mapping[str, Any]) -> None:
    if not isinstance(document, Mapping) or document.get("schema") != SCHEMA:
        raise StaticFlowAdapterError(f"static-flow document must use schema {SCHEMA}")
    _require_sha256(document.get("artifact_sha256"), "document.artifact_sha256")
    _require_sha256(document.get("source_listing_sha256"), "document.source_listing_sha256")
    if not isinstance(document.get("source_listing_path"), str) or not document["source_listing_path"].strip():
        raise StaticFlowAdapterError("document.source_listing_path must be non-empty")
    calls = document.get("calls")
    if not isinstance(calls, list) or not calls:
        raise StaticFlowAdapterError("document.calls must be a non-empty list")
    seen = set()
    for i, call in enumerate(calls):
        if not isinstance(call, Mapping):
            raise StaticFlowAdapterError(f"document.calls[{i}] must be a mapping")
        target = _parse_ea(call.get("target_ea"), f"document.calls[{i}].target_ea")
        pc = _parse_ea(call.get("reader_pc"), f"document.calls[{i}].reader_pc")
        if (target, pc) in seen:
            raise StaticFlowAdapterError(f"duplicate target/call pair at 0x{target:X}/0x{pc:X}")
        seen.add((target, pc))
        if not isinstance(call.get("function"), str) or not call["function"].strip():
            raise StaticFlowAdapterError(f"document.calls[{i}].function is required")
        if not isinstance(call.get("helper_symbol"), str) or not call["helper_symbol"].strip():
            raise StaticFlowAdapterError(f"document.calls[{i}].helper_symbol is required")
        expected_helper = _helper_ea(call["helper_symbol"])
        declared_helper = call.get("helper_ea")
        if declared_helper is not None and declared_helper != expected_helper:
            raise StaticFlowAdapterError(f"document.calls[{i}].helper_ea conflicts with helper_symbol")
        if not isinstance(call.get("q_inputs"), list) or not isinstance(call.get("dests"), list):
            raise StaticFlowAdapterError(f"document.calls[{i}] requires q_inputs and dests lists")
        for j, dest in enumerate(call["dests"]):
            _normalise_destination(dest, f"document.calls[{i}].dests[{j}]")

    call_validation = document.get("call_site_validation")
    if call_validation is not None:
        if not isinstance(call_validation, Mapping):
            raise StaticFlowAdapterError("document.call_site_validation must be a mapping")
        if not isinstance(call_validation.get("instruction_bytes"), str):
            raise StaticFlowAdapterError("call_site_validation.instruction_bytes must be hex text")
        try:
            instruction_bytes = bytes.fromhex(call_validation["instruction_bytes"])
        except ValueError as exc:
            raise StaticFlowAdapterError("call_site_validation.instruction_bytes is invalid hex") from exc
        assembly = str(call_validation.get("assembly", "")).strip().lower()
        if len(instruction_bytes) != 2 or not assembly.startswith("jsr @"):
            raise StaticFlowAdapterError("call_site_validation must identify one 16-bit indirect JSR")
        if call_validation.get("listing_rom_byte_concordant") is not True:
            raise StaticFlowAdapterError("call_site_validation lacks positive listing/ROM byte concordance")
        if call_validation.get("validator") != "build_static_indices.parse_listing":
            raise StaticFlowAdapterError("call_site_validation must name the existing parse_listing validator")
        _require_sha256(call_validation.get("source_listing_sha256"), "call_site_validation.source_listing_sha256")
        if str(call_validation["source_listing_sha256"]).lower() != str(document["source_listing_sha256"]).lower():
            raise StaticFlowAdapterError("call_site_validation listing hash conflicts with document")


def canonical_static_flow_json(document: Mapping[str, Any]) -> str:
    validate_static_flow_call_document(document)
    return json.dumps(document, sort_keys=True, indent=2, ensure_ascii=False) + "\n"


def static_flow_document_sha256(document: Mapping[str, Any]) -> str:
    return hashlib.sha256(canonical_static_flow_json(document).encode("utf-8")).hexdigest()


def write_static_flow_call_document(path: os.PathLike[str] | str, document: Mapping[str, Any]) -> str:
    """Atomically write a deterministic per-call evidence document and return its SHA-256."""
    destination = Path(path)
    payload = canonical_static_flow_json(document)
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{destination.name}.", suffix=".tmp", dir=str(destination.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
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


def _append_node(out: Dict[str, Any], node: Dict[str, Any]) -> None:
    existing = [item for item in out.setdefault("nodes", []) if item.get("node_id") == node["node_id"]]
    if existing:
        if existing[0] != node:
            raise StaticFlowAdapterError(f"conflicting node identity {node['node_id']!r}")
        return
    out["nodes"].append(node)


def _append_edge(out: Dict[str, Any], edge: Dict[str, Any]) -> None:
    existing = [item for item in out.setdefault("edges", []) if item.get("edge_id") == edge["edge_id"]]
    if existing:
        if existing[0] != edge:
            raise StaticFlowAdapterError(f"conflicting edge identity {edge['edge_id']!r}")
        return
    out["edges"].append(edge)


def _append_boundary(out: Dict[str, Any], boundary: Dict[str, Any]) -> None:
    existing = [item for item in out.setdefault("unresolved_boundaries", []) if item.get("boundary_id") == boundary["boundary_id"]]
    if existing:
        if existing[0] != boundary:
            raise StaticFlowAdapterError(f"conflicting boundary identity {boundary['boundary_id']!r}")
        return
    out["unresolved_boundaries"].append(boundary)


def _call_node_id(graph: Mapping[str, Any], call_pc: int, helper_ea: int) -> str:
    matches = [
        node["node_id"] for node in graph.get("nodes", [])
        if node.get("kind") == "code_site"
        and isinstance(node.get("address"), Mapping)
        and node["address"].get("space") == "rom_ea"
        and node["address"].get("value") == call_pc
    ]
    if len(matches) <= 1:
        return matches[0] if matches else f"static-flow-call-{call_pc:08X}"

    # The existing graph can contain both its original call node and a
    # separate byte-concordant indexer read-site node at the same PC. Prefer
    # the node already connected to the exact helper through a "calls" edge.
    helper_ids = {
        node.get("node_id") for node in graph.get("nodes", [])
        if node.get("kind") == "lookup_helper"
        and isinstance(node.get("address"), Mapping)
        and node["address"].get("value") == helper_ea
    }
    linked = [
        edge.get("from_node") for edge in graph.get("edges", [])
        if edge.get("relation") == "calls"
        and edge.get("to_node") in helper_ids
        and edge.get("from_node") in matches
    ]
    if len(set(linked)) == 1:
        return linked[0]

    canonical = f"code-{call_pc:05x}".lower()
    if canonical in matches:
        return canonical
    raise StaticFlowAdapterError(
        f"graph has multiple code-site nodes for call PC 0x{call_pc:X} and no unique helper-call edge"
    )


def merge_per_call_static_flow(
    graph: Mapping[str, Any],
    document: Mapping[str, Any],
    *,
    static_flow_evidence_ref: str,
) -> Dict[str, Any]:
    """Attach exactly one raw per-call cat_calls row to the graph's call_ref.

    Evidence basis remains derived/heuristic. The input graph and document are
    never mutated. The JSON evidence hash must match the serialized document.
    """
    validate_static_flow_call_document(document)
    if not isinstance(graph, Mapping):
        raise StaticFlowAdapterError("graph must be a mapping")
    target = graph.get("target_object")
    call_ref = graph.get("call_ref")
    if not isinstance(target, Mapping) or not isinstance(call_ref, Mapping):
        raise StaticFlowAdapterError("graph requires target_object and call_ref")
    target_ea = target.get("ea")
    call_pc = call_ref.get("call_pc")
    helper_ea = call_ref.get("helper_ea")
    if not isinstance(target_ea, int) or not isinstance(call_pc, int) or not isinstance(helper_ea, int):
        raise StaticFlowAdapterError("graph target EA, call PC and helper EA must be integers")
    if document["artifact_sha256"].lower() != str(graph.get("artifact", {}).get("decoded_sha256", "")).lower():
        raise StaticFlowAdapterError("static-flow artifact SHA-256 does not match graph ROM")
    coverage = graph.get("coverage", {})
    pinned_listing = coverage.get("source_listing_sha256") if isinstance(coverage, Mapping) else None
    listing_sha = document["source_listing_sha256"].lower()
    if pinned_listing and str(pinned_listing).lower() != listing_sha:
        raise StaticFlowAdapterError("static-flow listing SHA-256 conflicts with graph coverage")

    evidence_rows = [
        row for row in graph.get("evidence", [])
        if isinstance(row, Mapping) and row.get("evidence_id") == static_flow_evidence_ref
    ]
    if len(evidence_rows) != 1:
        raise StaticFlowAdapterError(f"expected one graph evidence row {static_flow_evidence_ref!r}")
    evidence = evidence_rows[0]
    if evidence.get("hash_algorithm") != "sha256":
        raise StaticFlowAdapterError("static-flow JSON evidence must use sha256")
    expected_doc_sha = static_flow_document_sha256(document)
    if str(evidence.get("source_hash", "")).lower() != expected_doc_sha:
        raise StaticFlowAdapterError("static-flow JSON evidence hash does not match the document")
    if not evidence.get("source_path"):
        raise StaticFlowAdapterError("static-flow JSON evidence requires source_path")

    matches = [
        row for row in document["calls"]
        if row.get("target_ea") == target_ea and row.get("reader_pc") == call_pc
    ]
    if len(matches) != 1:
        raise StaticFlowAdapterError(
            f"expected one per-call row for target 0x{target_ea:X} at PC 0x{call_pc:X}; found {len(matches)}"
        )
    selected = matches[0]
    if selected.get("helper_ea") != helper_ea:
        raise StaticFlowAdapterError(
            f"per-call helper {selected.get('helper_symbol')!r} does not match graph helper EA 0x{helper_ea:X}"
        )

    call_validation = document.get("call_site_validation")
    if call_validation is not None:
        validation_target = _parse_ea(call_validation.get("target_ea"), "call_site_validation.target_ea")
        validation_pc = _parse_ea(call_validation.get("reader_pc"), "call_site_validation.reader_pc")
        if validation_target != target_ea or validation_pc != call_pc:
            raise StaticFlowAdapterError("call_site_validation target/call PC does not match graph.call_ref")

    out = copy.deepcopy(dict(graph))
    source_listing_ref = "ev:static-flow-stage16-listing"
    listing_evidence = {
        "evidence_id": source_listing_ref,
        "source_path": document["source_listing_path"],
        "hash_algorithm": "sha256",
        "source_hash": listing_sha,
        "anchor": "Stage-16 listing identity used to produce this static per-call flow document",
        "evidence_class": "target_disassembly_listing",
        "extraction_method": "Listing member SHA-256 supplied by the pinned reader_trace_listing_source extraction; this adapter does not decode instructions",
        "status": "identity_pinned_not_instruction_redecoded",
    }
    existing_listing = [
        row for row in out.get("evidence", [])
        if isinstance(row, Mapping) and row.get("evidence_id") == source_listing_ref
    ]
    if existing_listing and existing_listing[0] != listing_evidence:
        raise StaticFlowAdapterError("conflicting Stage-16 listing evidence already exists")
    if not existing_listing:
        out["evidence"].append(listing_evidence)
    out["coverage"]["source_listing_sha256"] = listing_sha
    # This is an identity/provenance link only, not a new instruction decode.
    out["coverage"]["independent_redecode_performed"] = bool(
        out["coverage"].get("independent_redecode_performed", False)
    )

    resolved_boundary_ids = []
    if (
        call_validation is not None
        and target_ea == 0x10F8A
        and call_pc == 0x648D8
    ):
        prior_resolved = [
            row for row in out.get("resolved_boundaries", [])
            if row.get("boundary_id") == "listing-provenance-10f8a"
        ]
        for row in prior_resolved:
            if (
                str(row.get("source_listing_sha256", "")).lower() != listing_sha
                or row.get("static_flow_evidence_ref") != static_flow_evidence_ref
            ):
                raise StaticFlowAdapterError("conflicting prior resolution for listing-provenance-10f8a")
            resolved_boundary_ids.append("listing-provenance-10f8a")
        retained_boundaries = []
        for boundary in out.get("unresolved_boundaries", []):
            if boundary.get("boundary_id") == "listing-provenance-10f8a":
                node = next(
                    (item for item in out.get("nodes", []) if item.get("node_id") == boundary.get("at_node")),
                    None,
                )
                address = node.get("address") if isinstance(node, Mapping) else None
                value = address.get("value") if isinstance(address, Mapping) else None
                try:
                    node_pc = int(value, 0) if isinstance(value, str) else int(value)
                except (TypeError, ValueError):
                    node_pc = None
                if node_pc == call_pc:
                    resolved_boundary_ids.append(boundary["boundary_id"])
                    out.setdefault("resolved_boundaries", []).append({
                        "boundary_id": boundary["boundary_id"],
                        "at_node": boundary["at_node"],
                        "resolution": (
                            "Pinned Stage-16 archive/member identity, parsed the exact listing CODE row "
                            "with ROM-byte concordance, and verified the graph's exact indirect-JSR call PC."
                        ),
                        "source_listing_sha256": listing_sha,
                        "static_flow_evidence_ref": static_flow_evidence_ref,
                        "evidence_refs": [static_flow_evidence_ref, source_listing_ref],
                        "independent_redecode_performed": False,
                    })
                    continue
            retained_boundaries.append(boundary)
        out["unresolved_boundaries"] = retained_boundaries

    call_node = _call_node_id(out, call_pc, helper_ea)
    if not any(node.get("node_id") == call_node for node in out["nodes"]):
        _append_node(out, {
            "node_id": call_node,
            "kind": "code_site",
            "label": f"Static-flow call site 0x{call_pc:X}",
            "address": {"space": "rom_ea", "value": call_pc},
            "confidence": "medium",
            "evidence_refs": [static_flow_evidence_ref, source_listing_ref],
            "properties": {"function": selected["function"], "helper_symbol": selected["helper_symbol"]},
        })

    for index, query in enumerate(selected["q_inputs"]):
        if not isinstance(query, str):
            _append_boundary(out, {
                "boundary_id": f"static-flow-query-unparsed-{target_ea:08X}-{call_pc:08X}-{index}",
                "at_node": call_node,
                "reason": "Per-call tracker query origin is not text and was not interpreted.",
                "required_evidence": "A recognized raw rN<-FFFFxxxx query-origin token from the per-call static tracker.",
            })
            continue
        match = _QUERY_RE.fullmatch(query.strip())
        if not match:
            _append_boundary(out, {
                "boundary_id": f"static-flow-query-unparsed-{target_ea:08X}-{call_pc:08X}-{index}",
                "at_node": call_node,
                "reason": f"Per-call tracker query origin is not recognized: {query}",
                "required_evidence": "Inspect the original tracker token and preserve its exact register/RAM origin before interpretation.",
            })
            continue
        reg = int(match.group("reg"))
        ram = int(match.group("ea"), 16)
        ram_node = f"static-flow-query-ram-{ram:08X}"
        reg_node = f"static-flow-query-r{reg}-{call_pc:08X}"
        _append_node(out, {
            "node_id": ram_node,
            "kind": "ram_cell",
            "label": f"Per-call query source FFFF{ram & 0xFFFF:04X}",
            "address": {"space": "ram_ea", "value": f"0x{ram:08X}"},
            "confidence": "medium",
            "evidence_refs": [static_flow_evidence_ref, source_listing_ref],
            "properties": {"role": "query_origin_from_per_call_tracker"},
        })
        _append_node(out, {
            "node_id": reg_node,
            "kind": "register",
            "label": f"R{reg} per-call query origin at 0x{call_pc:X}",
            "address": None,
            "confidence": "medium",
            "evidence_refs": [static_flow_evidence_ref],
            "properties": {"register": f"R{reg}", "origin_ram": f"0x{ram:08X}", "transform_unresolved": True},
        })
        _append_edge(out, {
            "edge_id": f"static-flow-query-load-{target_ea:08X}-{call_pc:08X}-{reg}-{ram:08X}",
            "from_node": ram_node,
            "to_node": reg_node,
            "relation": f"RAM_origin_for_R{reg}_reported_by_per_call_tracker",
            "basis": "derived",
            "confidence": "medium",
            "evidence_refs": [static_flow_evidence_ref, source_listing_ref],
        })
        _append_edge(out, {
            "edge_id": f"static-flow-query-arg-{target_ea:08X}-{call_pc:08X}-{reg}-{ram:08X}",
            "from_node": reg_node,
            "to_node": call_node,
            "relation": f"R{reg}_query_origin_at_exact_lookup_call",
            "basis": "derived",
            "confidence": "medium",
            "evidence_refs": [static_flow_evidence_ref, source_listing_ref],
        })

    for index, destination in enumerate(selected["dests"]):
        ea = int(destination["ram_ea"])
        width = destination["width"]
        pc = int(destination["write_pc"])
        tainted = bool(destination["is_tainted"])
        source_register = _store_source_register(destination["instruction"]) if tainted else None
        store_node = f"static-flow-store-{pc:08X}-{ea:08X}"
        ram_node = f"static-flow-dest-ram-{ea:08X}"
        _append_node(out, {
            "node_id": store_node,
            "kind": "code_site",
            "label": f"Static-flow RAM store {width} to 0x{ea:08X} at 0x{pc:X}",
            "address": {"space": "rom_ea", "value": pc},
            "confidence": "medium" if tainted else "low",
            "evidence_refs": [static_flow_evidence_ref, source_listing_ref],
            "properties": {
                "function": selected["function"],
                "instruction": destination["instruction"],
                "width": width,
                "taint_class": "taint" if tainted else "near",
                "source_register": source_register.upper() if source_register else None,
            },
        })
        _append_node(out, {
            "node_id": ram_node,
            "kind": "ram_cell",
            "label": f"Static-flow destination RAM 0x{ea:08X}",
            "address": {"space": "ram_ea", "value": f"0x{ea:08X}"},
            "confidence": "medium" if tainted else "low",
            "evidence_refs": [static_flow_evidence_ref],
            "properties": {"role": "per_call_lookup_result_destination", "width": width},
        })
        if tainted:
            if source_register is None:
                _append_boundary(out, {
                    "boundary_id": f"static-flow-tainted-source-unparsed-{target_ea:08X}-{call_pc:08X}-{pc:08X}-{index}",
                    "at_node": store_node,
                    "reason": (
                        "The existing static tracker marks this store value as lookup-tainted, "
                        "but the instruction text does not expose a recognized MOV source register."
                    ),
                    "required_evidence": (
                        "A byte-concordant store instruction and exact source-register operand; "
                        "do not substitute R0 or another assumed return register."
                    ),
                })
            else:
                source_node = (
                    f"static-flow-store-source-{source_register}-"
                    f"{target_ea:08X}-{call_pc:08X}"
                )
                _append_node(out, {
                    "node_id": source_node,
                    "kind": "register",
                    "label": f"{source_register.upper()} tainted store source for exact lookup call 0x{call_pc:X}",
                    "address": None,
                    "confidence": "medium",
                    "evidence_refs": [static_flow_evidence_ref, source_listing_ref],
                    "properties": {
                        "register": source_register.upper(),
                        "target_ea": f"0x{target_ea:08X}",
                        "call_pc": f"0x{call_pc:X}",
                        "taint_proven_by_static_tracker": True,
                        "intermediate_copy_transform_path_reconstructed": False,
                    },
                })
                _append_edge(out, {
                    "edge_id": f"static-flow-result-taint-{source_register}-{target_ea:08X}-{call_pc:08X}",
                    "from_node": call_node,
                    "to_node": source_node,
                    "relation": (
                        f"lookup_result_taint_reaches_{source_register.upper()}_"
                        "store_source_per_static_tracker"
                    ),
                    "basis": "derived",
                    "confidence": "medium",
                    "evidence_refs": [static_flow_evidence_ref],
                })
                _append_edge(out, {
                    "edge_id": (
                        f"static-flow-tainted-store-{source_register}-"
                        f"{target_ea:08X}-{call_pc:08X}-{pc:08X}-{index}"
                    ),
                    "from_node": source_node,
                    "to_node": store_node,
                    "relation": "tainted_store_source_register_used_by_store_instruction",
                    "basis": "derived",
                    "confidence": "medium",
                    "evidence_refs": [static_flow_evidence_ref, source_listing_ref],
                })
        else:
            _append_edge(out, {
                "edge_id": f"static-flow-near-store-{target_ea:08X}-{call_pc:08X}-{pc:08X}-{index}",
                "from_node": call_node,
                "to_node": store_node,
                "relation": "near_call_RAM_write_candidate_without_result_taint",
                "basis": "heuristic",
                "confidence": "low",
                "evidence_refs": [static_flow_evidence_ref],
            })
            _append_boundary(out, {
                "boundary_id": f"static-flow-near-boundary-{target_ea:08X}-{call_pc:08X}-{pc:08X}-{index}",
                "at_node": store_node,
                "reason": "The existing tracker classified this write as near-call, not lookup-result-tainted; the adapter does not promote it to a result store.",
                "required_evidence": "A path-sensitive value-flow trace proving the lookup return reaches this RAM write.",
            })
        _append_edge(out, {
            "edge_id": f"static-flow-store-target-{target_ea:08X}-{call_pc:08X}-{pc:08X}-{index}",
            "from_node": store_node,
            "to_node": ram_node,
            "relation": "static_tracker_store_targets_RAM_cell",
            "basis": "derived",
            "confidence": "medium" if tainted else "low",
            "evidence_refs": [static_flow_evidence_ref, source_listing_ref],
        })

    extension_id = f"per-call-static-flow-{target_ea:08X}-{call_pc:08X}"
    extension = {
        "extension_id": extension_id,
        "adapter": "reader-trace-static-flow-adapter-v0.1",
        "target_ea": f"0x{target_ea:08X}",
        "call_pc": f"0x{call_pc:X}",
        "helper_ea": f"0x{helper_ea:X}",
        "helper_symbol": selected["helper_symbol"],
        "function": selected["function"],
        "evidence_ref": static_flow_evidence_ref,
        "source_listing_sha256": listing_sha,
        "instruction_decode_performed": False,
        "semantics_promoted": False,
    }
    if resolved_boundary_ids:
        extension["resolved_boundary_ids"] = resolved_boundary_ids
    extensions = out.setdefault("analysis_extensions", [])
    old = [item for item in extensions if item.get("extension_id") == extension_id]
    if old and old[0] != extension:
        raise StaticFlowAdapterError("conflicting per-call static-flow extension already exists")
    if not old:
        extensions.append(extension)

    for boundary in out.get("unresolved_boundaries", []):
        if boundary.get("boundary_id") == f"multiple-reader-sites-{target_ea:08X}":
            boundary["reason"] = (
                f"The per-address summary aggregates reader calls. Exact per-call static flow is attached "
                f"for 0x{call_pc:X}; the remaining call-site query/result paths are still unattributed."
            )
            boundary["required_evidence"] = (
                "A separate exact per-call static-flow document for each additional reader PC."
            )
    return out


# Exact-image helper-effect catalog (R-HELP-01..04).
# Strictly keyed by (processor_family, decoded_rom_sha256, helper_ea).
HELPER_EFFECTS_REGISTRY: Dict[Tuple[str, str, int], Dict[str, Any]] = {
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x22E10): {
        "effect_id": "HE-22E10",
        "helper_ea": 0x22E10,
        "helper_symbol": "sub_22E10",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R3", "R4", "R5", "R6", "R7"],
            "preserves": ["GBR", "R8", "R9", "R10", "R11", "R12", "R13", "R14"],
            "clobbered_registers": [0, 1, 2, 3, 4, 5, 6, 7],
            "preserved_registers": [8, 9, 10, 11, 12, 13, 14],
            "preserves_gbr": True,
            "return_register": 0,
        },
        "argument_registers": ["R4", "R5"],
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "source_evidence_refs": ["ev:wo70013", "ev:fnd-000026", "ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x22FAC): {
        "effect_id": "HE-22FAC",
        "helper_ea": 0x22FAC,
        "helper_symbol": "sub_22FAC",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R3", "R4", "R5", "R6", "R7"],
            "preserves": ["GBR", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "PR", "MACL", "MACH"],
            "clobbered_registers": list(range(8)),
            "preserved_registers": list(range(8, 16)),
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "sub_2340C UWORD axis scan + sub_23700 division + sub_231C8 interpolation tail",
        },
        "argument_registers": ["R4", "R5", "R6"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {"writes": [], "stack_effect": "balanced temporary saves/restores", "reads": "ROM axis and table words"},
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": ["sub_2340C", "sub_23700", "sub_231C8"],
        "source_evidence_refs": ["ev:wo70014", "ev:fnd-000014", "ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x22B44): {
        "effect_id": "HE-22B44",
        "helper_ea": 0x22B44,
        "helper_symbol": "sub_22B44",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R3", "R4", "R5", "R7"],
            "preserves": ["GBR", "R6", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 1, 2, 3, 4, 5, 7],
            "preserved_registers": [6, 8, 9, 10, 11, 12, 13, 14, 15],
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "two sub_233CC lookups followed by sub_231F8 interpolation; R6 is input-only and preserved",
        },
        "argument_registers": ["R4", "R5", "R6", "R7"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {"writes": [], "stack_effect": "balanced temporary saves/restores", "reads": "ROM axis and table bytes"},
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": ["sub_233CC", "sub_23700", "sub_231F8", "sub_231C8"],
        "source_evidence_refs": ["ev:wo70033", "ev:fnd-000028", "ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x22E28): {
        "effect_id": "HE-22E28",
        "helper_ea": 0x22E28,
        "helper_symbol": "sub_22E28",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R3", "R4", "R5", "R6"],
            "preserves": ["GBR", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "PR", "MACL", "MACH"],
            "clobbered_registers": list(range(7)),
            "preserved_registers": list(range(7, 16)),
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "R5>=0xF8 returns byte[R4+0x1F]; otherwise tail-jumps through loc_23510, derives interpolation fraction in R3 and calls the 1D sub_231C8 entry; union of both paths clobbers R0-R6",
        },
        "argument_registers": ["R4", "R5"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {
            "writes": [],
            "stack_effect": "balanced temporary R0 save/restore on one sub_231C8 interpolation branch",
            "reads": [
                "threshold word at 0x22E3C",
                "tail-jump pointer at 0x22E40 (0x23510)",
                "table byte at R4+0x1F on threshold path",
                "adjacent table words at R4/R4+2 on interpolation path",
            ],
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": ["loc_23510", "sub_231C8"],
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x23798): {
        "effect_id": "HE-23798",
        "helper_ea": 0x23798,
        "helper_symbol": "sub_23798",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1"],
            "preserves": ["R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 1],
            "preserved_registers": list(range(2, 16)),
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "zero divisor returns IVEVT1; otherwise 32 DIV1/ROTCL iterations compute the quotient and R2 is saved/restored",
        },
        "argument_registers": ["R0", "R1"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {"writes": [], "reads": [], "stack_effect": "balanced temporary save/restore of R2"},
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x23580): {
        "effect_id": "HE-23580",
        "helper_ea": 0x23580,
        "helper_symbol": "loc_23580",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2"],
            "preserves": ["R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 1, 2],
            "preserved_registers": list(range(3, 16)),
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "two interpolation branches use MACL as a temporary product register but restore its incoming value; R0/R1/R2 are the result and working registers",
        },
        "argument_registers": ["R0", "R1", "R2", "R3"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {"writes": [], "reads": [], "stack_effect": "one branch temporarily saves/restores R0"},
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x2360C): {
        "effect_id": "HE-2360C",
        "helper_ea": 0x2360C,
        "helper_symbol": "loc_2360C",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R3", "R4", "R5"],
            "preserves": ["R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 1, 2, 3, 4, 5],
            "preserved_registers": [6, 7, 8, 9, 10, 11, 12, 13, 14, 15],
            "preserves_gbr": True,
            "return_register": 5,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "word-table search returns through equal/threshold/interval paths; in the interval path sub_23798 computes the interpolation fraction and preserves R2",
        },
        "argument_registers": ["R0", "R4", "R5"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {
            "writes": [],
            "reads": ["word search at R0+R4; adjacent words at R0+R4 and R0+R4+2"],
            "stack_effect": "balanced temporary PR save/restore around sub_23798",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": ["sub_23798"],
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x2319C): {
        "effect_id": "HE-2319C",
        "helper_ea": 0x2319C,
        "helper_symbol": "sub_2319C",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R3", "R4", "R5", "R6", "R7"],
            "preserves": ["R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": list(range(8)),
            "preserved_registers": list(range(8, 16)),
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "caller-saved PR/R4, indirect word-table search at loc_2360C (including sub_23798 division path), loads adjacent result words at restored R4+0x3E, then tail-jumps to the 1D interpolation entry loc_23580",
        },
        "argument_registers": ["R4", "R5", "R6"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {
            "writes": [],
            "reads": ["runtime word query table selected by loc_2360C", "result words at original R4+0x3E and R4+0x40"],
            "stack_effect": "balanced temporary PR and R4 save/restore; nested loc_2360C/sub_23798 and loc_23580 stack use is balanced",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": ["loc_2360C", "sub_23798", "loc_23580"],
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x22C00): {
        "effect_id": "HE-22C00",
        "helper_ea": 0x22C00,
        "helper_symbol": "sub_22C00",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R3", "R4", "R5", "R7"],
            "preserves": ["R6", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 1, 2, 3, 4, 5, 7],
            "preserved_registers": [6, 8, 9, 10, 11, 12, 13, 14, 15],
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "two sub_233CC axis searches followed by the sub_231F8 2D interpolation tail; R6 is passed as the second query and remains untouched",
        },
        "argument_registers": ["R4", "R5", "R6", "R7"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {
            "writes": [],
            "stack_effect": "balanced temporary saves/restores of PR, R4, R5, R8 and intermediate R0",
            "reads": "ROM map bytes and explicit UBYTE axis arrays",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": ["sub_233CC", "sub_23700", "sub_231F8", "sub_231C8"],
        "source_evidence_refs": ["ev:wo64963", "ev:wo65060", "ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x22448): {
        "effect_id": "HE-22448",
        "helper_ea": 0x22448,
        "helper_symbol": "sub_22448",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0"],
            "preserves": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0],
            "preserved_registers": list(range(1, 16)),
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "three SHLL operations, SUBC/ROTCL carry construction and XTRCT produce R0; R1 is saved before use and restored in the RTS delay slot",
        },
        "argument_registers": ["R0"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {"writes": [], "reads": [], "stack_effect": "balanced temporary save/restore of R1"},
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x231C8): {
        "effect_id": "HE-231C8",
        "helper_ea": 0x231C8,
        "helper_symbol": "sub_231C8",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2"],
            "preserves": ["R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 1, 2],
            "preserved_registers": list(range(3, 16)),
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "linear interpolation branches use R0/R1/R2 and save/restore MACL; first branch pushes R0 and consumes that saved value into R2 with balanced stack depth",
        },
        "argument_registers": ["R0", "R2", "R3"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {"writes": [], "reads": [], "stack_effect": "balanced temporary R0-to-R2 stack handoff"},
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x2340C): {
        "effect_id": "HE-2340C",
        "helper_ea": 0x2340C,
        "helper_symbol": "sub_2340C",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R3", "R4", "R5"],
            "preserves": ["R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 1, 2, 3, 4, 5],
            "preserved_registers": [6, 7, 8, 9, 10, 11, 12, 13, 14, 15],
            "preserves_gbr": True,
            "return_register": 5,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "UWORD axis scan; interval path saves/restores PR around sub_23700 and returns quotient in R5 via RTS delay-slot move",
        },
        "argument_registers": ["R0", "R4", "R5"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {
            "writes": [],
            "reads": ["UWORD axis entries at R0+R4 and adjacent R0+R4+2"],
            "stack_effect": "balanced temporary PR save/restore on interval path",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": ["sub_23700"],
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x23494): {
        "effect_id": "HE-23494",
        "helper_ea": 0x23494,
        "helper_symbol": "sub_23494",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R3", "R4", "R5"],
            "preserves": ["R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 1, 2, 3, 4, 5],
            "preserved_registers": [6, 7, 8, 9, 10, 11, 12, 13, 14, 15],
            "preserves_gbr": True,
            "return_register": 5,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "byte-axis scan; interval path scales adjacent bytes and calls sub_23700, then returns the quotient in R5",
        },
        "argument_registers": ["R0", "R4", "R5"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {
            "writes": [],
            "reads": ["byte-axis entries at R0+R4 and adjacent R0+R4+1"],
            "stack_effect": "balanced temporary PR save/restore on interval path",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": ["sub_23700"],
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x232D0): {
        "effect_id": "HE-232D0",
        "helper_ea": 0x232D0,
        "helper_symbol": "loc_232D0",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R3", "R4", "R5", "R7"],
            "preserves": ["R6", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 1, 2, 3, 4, 5, 7],
            "preserved_registers": [6, 8, 9, 10, 11, 12, 13, 14, 15],
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "2D interpolation computes two/three 1D results through sub_231C8; saves/restores R8, PR and MACL while R0/R1/R2/R4/R5/R7 carry intermediates and result",
        },
        "argument_registers": ["R0", "R1", "R2", "R3", "R4", "R5"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {
            "writes": [],
            "reads": ["adjacent UWORD map values through computed R4/R5 addresses"],
            "stack_effect": "balanced temporary R8 save/restore",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": ["sub_231C8"],
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x22D68): {
        "effect_id": "HE-22D68",
        "helper_ea": 0x22D68,
        "helper_symbol": "sub_22D68",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R3", "R4", "R5", "R7"],
            "preserves": ["R6", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 1, 2, 3, 4, 5, 7],
            "preserved_registers": [6, 8, 9, 10, 11, 12, 13, 14, 15],
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "byte-axis sub_23494 + UWORD-axis sub_2340C + loc_232D0 2D interpolation; wrapper restores original R4 and PR before tail-jumping to loc_232D0",
        },
        "argument_registers": ["R0", "R4", "R5", "R6", "R7"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {
            "writes": [],
            "reads": [
                "byte-axis entries through sub_23494",
                "UWORD-axis entries through sub_2340C",
                "2D table UWORD values through loc_232D0",
            ],
            "stack_effect": "balanced temporary PR/R4/R5 wrapper saves and restores",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": ["sub_23494", "sub_2340C", "loc_232D0", "sub_231C8", "sub_23700"],
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x64522): {
        "effect_id": "HE-64522",
        "helper_ea": 0x64522,
        "helper_symbol": "sub_64522",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R2", "R3", "R4", "R5"],
            "preserves": ["R1", "R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15"],
            "clobbered_registers": [0, 2, 3, 4, 5],
            "preserved_registers": [1, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15],
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "R4 is byte-normalized and selects either IVECT1 or signed-word[R6+2]+1; R3 holds the 0x1F4 clamp bound; R5 is word-normalized; R2 receives the final boolean before the RTS delay slot copies it to R0",
        },
        "argument_registers": ["R4", "R5", "R6"],
        "memory_effects_status": "partial_known_conditional_write",
        "memory_effects": {
            "writes": [
                {
                    "address": "R6+0x4",
                    "width_bytes": 2,
                    "value": "R4<1 ? IVECT1 : signext16(UWORD[R6+0x2])+1",
                    "condition": "every return path; value selected by R4>=1 branch",
                    "evidence_ref": "ev:lst-stage16",
                },
                {
                    "address": "R6+0xA",
                    "width_bytes": 2,
                    "value": "min(UWORD-derived selected value, 0x1F4)",
                    "condition": "every return path",
                    "evidence_ref": "ev:lst-stage16",
                },
                {
                    "address": "R6+0x2",
                    "width_bytes": 2,
                    "value": "signext16(UWORD[R6+0xA])",
                    "condition": "every return path",
                    "evidence_ref": "ev:lst-stage16",
                },
            ],
            "reads": [
                "signed WORD[R6+0x2] on R4>=1 branch",
                "WORD[R6+0xA] for final comparison against UWORD-normalized R5",
            ],
            "stack_effect": "none",
            "address_basis": "all structure accesses are offsets from the R6 pointer argument; no absolute RAM address is inferred",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x23504): {
        "effect_id": "HE-23504",
        "helper_ea": 0x23504,
        "helper_symbol": "loc_23504",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R3", "R4", "R5", "R6"],
            "preserves": ["R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": list(range(7)),
            "preserved_registers": list(range(7, 16)),
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "six SHLR/ROTCR pairs unpack R5/R3 selector bits; word/byte branches load adjacent table values, R6 is set to sub_231C8 and the helper tail-jumps to it",
        },
        "argument_registers": ["R3", "R4", "R5"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {
            "writes": [],
            "reads": ["selected word pair or byte pair at R4 plus the R5-derived index"],
            "stack_effect": "balanced temporary R2 save/restore inside sub_231C8",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": ["sub_231C8"],
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x22DE0): {
        "effect_id": "HE-22DE0",
        "helper_ea": 0x22DE0,
        "helper_symbol": "sub_22DE0",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R3", "R4", "R5", "R6"],
            "preserves": ["R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": list(range(7)),
            "preserved_registers": list(range(7, 16)),
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "threshold branch returns byte[R4+3] in R0; interpolation branch sets R3 selector and tail-jumps through loc_23504 to sub_231C8",
        },
        "argument_registers": ["R4", "R5"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {
            "writes": [],
            "reads": ["threshold word at 0x22DF2", "byte at R4+3 on threshold path", "selected word/byte interpolation pair on tail path"],
            "stack_effect": "balanced temporary R2 save/restore inside sub_231C8 on the interpolation path",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": ["loc_23504", "sub_231C8"],
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x22494): {
        "effect_id": "HE-22494",
        "helper_ea": 0x22494,
        "helper_symbol": "sub_22494",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R4"],
            "preserves": ["R1", "R2", "R3", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 4],
            "preserved_registers": [1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15],
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "CMP/PZ on R4 selects the unchanged positive value or NEG R4; RTS delay slot copies R4 to the R0 return register",
        },
        "argument_registers": ["R4"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {"writes": [], "reads": [], "stack_effect": "none"},
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x224EC): {
        "effect_id": "HE-224EC",
        "helper_ea": 0x224EC,
        "helper_symbol": "sub_224EC",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R5", "R7"],
            "preserves": ["R3", "R4", "R6", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 1, 2, 5, 7],
            "preserved_registers": [3, 4, 6, 8, 9, 10, 11, 12, 13, 14, 15],
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "sentinel R4=-1 returns IVECT1; otherwise byte2 of the three-byte runtime entry is tested for bit6 OR bit5, with the BF/S delay slot setting the non-sentinel default to one",
        },
        "argument_registers": ["R4"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {
            "writes": [],
            "stack_effect": "no stack adjustment or memory writes",
            "reads": ["ROM pointer word at 0x225C8", "UBYTE[FFFFA074 + 3*signext16(R4) + 2]"],
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "source_evidence_refs": ["ev:wo65904", "ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x79320): {
        "effect_id": "HE-79320",
        "helper_ea": 0x79320,
        "helper_symbol": "sub_79320",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R4", "R5", "R6"],
            "preserves": ["R3", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 1, 2, 4, 5, 6],
            "preserved_registers": [3, 7, 8, 9, 10, 11, 12, 13, 14, 15],
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": (
                "sub_79320 saves R12, R13, PR and GBR; uses a 12-byte local frame; restores GBR, PR and R13 "
                "before RTS and restores R12 in the RTS delay slot at 0x793D4. R4 is clobbered by "
                "EXTU.B R0,R4 at 0x79394; R5 by EXTU.W R0,R5 at 0x79356; R6 is replaced by the "
                "FFFF3628 state pointer at 0x79330; R0/R1/R2 are working/return registers. R3 and R7-R11 "
                "are not modified by the wrapper or its proven sub_21AC0 calls."
            ),
        },
        "argument_registers": ["R4", "R5", "R6"],
        "path_dependence": {
            "status": "proven_total",
            "description": (
                "all reachable predicate paths converge on loc_793C8/loc_793CA and the same epilogue; "
                "only R0's 0/1 result varies. Both nested JSR calls set R0=0x0A in their delay slots, "
                "so the HE-21AC0 conditional write at R0 == 0 is not reachable."
            ),
        },
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {
            "writes": [],
            "stack_effect": (
                "balanced save/restore of R12, R13, PR and GBR, plus a 12-byte local frame "
                "released at 0x793CA; local stack slots are not persistent caller-memory writes"
            ),
            "reads": [
                "ROM pointer words at 0x793E8, 0x793DC and 0x793EC",
                "GBR-relative state bytes at FFFF351A, FFFF351B, FFFF3478 and FFFF349E",
                "UWORD query/state value at FFFF85B2 + 0x16",
                "additional state byte at FFFF3628 + 0x08",
            ],
        },
        "called_entry_points": ["sub_21AC0"],
        "nested_call_proof": {
            "helper_effect_id": "HE-21AC0",
            "call_sites": [
                {"call_pc": 0x79380, "delay_slot_pc": 0x79382, "delay_slot_word": "0xE00A", "r0_at_callee_entry": 0x0000000A},
                {"call_pc": 0x7939E, "delay_slot_pc": 0x793A0, "delay_slot_word": "0xE00A", "r0_at_callee_entry": 0x0000000A},
            ],
            "conditional_write_not_taken": {
                "address": "0xFFFF983C",
                "condition": "R0 == 0",
                "reason": "both JSR delay slots set R0 to 0x0A before sub_21AC0 entry",
            },
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "source_evidence_refs": ["ev:wo70137", "ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x2251A): {
        "effect_id": "HE-2251A",
        "helper_ea": 0x2251A,
        "helper_symbol": "sub_2251A",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R4", "R5", "R7"],
            "preserves": ["R3", "R6", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 1, 2, 4, 5, 7],
            "preserved_registers": [3, 6, 8, 9, 10, 11, 12, 13, 14, 15],
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": (
                "twelve sequential BSR sub_224EC probes at 0x2251C..0x22574 with literal R4 keys "
                "placed in the BSR delay slots; each probe result is tested by TST R0,R0 and BF to "
                "loc_22580 (MOV #1,R2), otherwise BRA loc_22582 carries MOV #0,R2 in its delay slot; "
                "LDS.L @R15+,PR at 0x22582 restores PR and MOV R2,R0 in the RTS delay slot at 0x22586 "
                "publishes the predicate. R4 is overwritten before every probe and never saved"
            ),
        },
        "argument_registers": [],
        "path_dependence": {
            "status": "proven_total",
            "description": (
                "only the R0 predicate value depends on runtime state; every reachable exit applies "
                "the same clobber set, so no conditional clobber remains unknown"
            ),
        },
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {
            "writes": [],
            "stack_effect": "balanced STS.L PR save at 0x2251A and LDS.L PR restore at 0x22582 plus sub_224EC temporary stack use",
            "reads": [
                "ROM pointer word at 0x225C8",
                "UBYTE[FFFFA074 + 3*signext16(R4) + 2] for probe keys -1, -1, 0x0D, 0x38, 0x39, 0x3A, 0x3B, 0x3C, 0x3D, -1, -1, -1",
            ],
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "source_evidence_refs": ["ev:wo70135", "ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x22DA8): {
        "effect_id": "HE-22DA8",
        "helper_ea": 0x22DA8,
        "helper_symbol": "sub_22DA8",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R3", "R5", "R6", "R7"],
            "preserves": ["R4", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 1, 2, 3, 5, 6, 7],
            "preserved_registers": [4, 8, 9, 10, 11, 12, 13, 14, 15],
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": (
                "0x22DA8 saves R4 and PR, runs two BSR-free JSR @R7 calls to sub_233CC with R4=0xF and "
                "LIFO index/fraction handoff, restores R4 at 0x22DCE and PR at 0x22DD0, then JMP @R7 to "
                "loc_2332C with MOV #0x10,R5 (row stride) in the jump delay slot; loc_2332C saves and "
                "restores R8-R11 and PR, clobbers R0/R1/R2/R3/R5/R6/R7, calls sub_231C8 (which preserves "
                "R3-R15 and MACL) and returns through RTS at 0x233BE with MOV.L @R15+,R8 in its delay slot"
            ),
        },
        "argument_registers": ["R4", "R5", "R6", "R7"],
        "exit_kind": "tail_jump_to_loc_2332C",
        "tail_target": 0x2332C,
        "path_dependence": {
            "status": "proven_total",
            "description": (
                "both BSR-free axis searches and the 0x80 sentinel branches of loc_2332C differ only in "
                "the returned R0 value; the clobber set is identical on every reachable exit"
            ),
        },
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {
            "writes": [],
            "stack_effect": "balanced R4/PR save-restore in sub_22DA8 and R8-R11/PR save-restore in loc_2332C; reads one caller stack argument (second query byte) at @(0x10,R15) without writing caller stack",
            "reads": [
                "UBYTE map cells at the caller-supplied map base plus two submaps pointed to by R5/R6",
                "UBYTE axis tables passed through R5 and R6",
                "ROM pointer words at 0x22DD8/0x22DDC/0x233C4 and UWORD constant 0x80 at 0x233C8",
            ],
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "source_evidence_refs": ["ev:wo70135", "ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x228F0): {
        "effect_id": "HE-228F0",
        "helper_ea": 0x228F0,
        "helper_symbol": "sub_228F0",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R6"],
            "preserves": ["R3", "R4", "R5", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 1, 2, 6],
            "preserved_registers": [3, 4, 5, 7, 8, 9, 10, 11, 12, 13, 14, 15],
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "sentinel R4=-1 path returns through R2; normal path computes 3*signext16(R4), reads byte1 and returns its bit7 predicate; only R0/R1/R2/R6 are modified",
        },
        "argument_registers": ["R4"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {
            "writes": [],
            "stack_effect": "no stack adjustment or memory writes",
            "reads": ["ROM pointer word at 0x228F6", "UBYTE[FFFFA074 + 3*signext16(R4) + 1]"],
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "source_evidence_refs": ["ev:wo65892", "ev:wo65904", "ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x223FC): {
        "effect_id": "HE-223FC",
        "helper_ea": 0x223FC,
        "helper_symbol": "sub_223FC",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0"],
            "preserves": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0],
            "preserved_registers": list(range(1, 16)),
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "one leading SHAR at 0x223FC followed by the six-SHAR sub_223FE body including the RTS delay slot; R0 only is modified",
        },
        "argument_registers": ["R0"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {"writes": [], "stack_effect": "no stack adjustment or memory writes"},
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "source_evidence_refs": ["ev:wo64829", "ev:wo65062", "ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x223FE): {
        "effect_id": "HE-223FE",
        "helper_ea": 0x223FE,
        "helper_symbol": "sub_223FE",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0"],
            "preserves": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0],
            "preserved_registers": list(range(1, 16)),
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "five explicit SHAR instructions plus the SHAR in the RTS delay slot; R0 only is modified",
        },
        "argument_registers": ["R0"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {"writes": [], "stack_effect": "no stack adjustment or memory writes"},
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "source_evidence_refs": ["ev:wo64829", "ev:wo65062", "ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x23700): {
        "effect_id": "HE-23700",
        "helper_ea": 0x23700,
        "helper_symbol": "sub_23700",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1"],
            "preserves": ["R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 1],
            "preserved_registers": list(range(2, 16)),
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "zero-divisor return or 32 DIV1/ROTCL steps; R2 is saved/restored and only R0/R1 remain modified",
        },
        "argument_registers": ["R0", "R1"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {
            "writes": [],
            "stack_effect": "balanced temporary save/restore of R2",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "source_evidence_refs": ["ev:wo65124", "ev:wo70085", "ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x22E44): {
        "effect_id": "HE-22E44",
        "helper_ea": 0x22E44,
        "helper_symbol": "sub_22E44",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R3", "R4", "R5", "R6"],
            "preserves": ["R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15"],
            "clobbered_registers": list(range(7)),
            "preserved_registers": list(range(7, 16)),
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "exact wrapper tests U16(R5) >= 0xC000 and returns MOV.W[R4+0x06] through the RTS delay slot on the threshold path; otherwise it seeds R3 with IVECT1 in the JMP delay slot and tail-jumps to loc_234E4, whose 14 SHLR/ROTCR pairs construct the interpolation fraction, selects an adjacent word or byte pair through R4/R5, and tail-jumps to sub_231C8; the composed lookup/interpolation path clobbers R0-R6 and returns in R0",
        },
        "argument_registers": ["R4", "R5"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {
            "writes": [],
            "reads": [
                "threshold literal 0xC000 at 0x22E5C",
                "U16[R4+0x06] on the U16(R5) >= 0xC000 return path",
                "selected adjacent UWORD or UBYTE values at the computed R4/R5 position on the loc_234E4 path",
                "interpolation operands passed to sub_231C8",
            ],
            "stack_effect": "no wrapper frame; sub_231C8 uses its existing balanced temporary R0-to-R2 stack handoff",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": ["loc_234E4", "sub_231C8"],
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x22E60): {
        "effect_id": "HE-22E60",
        "helper_ea": 0x22E60,
        "helper_symbol": "sub_22E60",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R3", "R4", "R5", "R6"],
            "preserves": ["GBR", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "PR", "MACL", "MACH"],
            "clobbered_registers": list(range(7)),
            "preserved_registers": list(range(7, 16)),
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "threshold-return or loc_234E8 implicit-axis interpolation path through sub_231C8",
        },
        "argument_registers": ["R4", "R5"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {"writes": [], "stack_effect": "balanced temporary save/restore in sub_231C8", "reads": "ROM table words"},
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": ["loc_234E8", "sub_231C8"],
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x22E7C): {
        "effect_id": "HE-22E7C",
        "helper_ea": 0x22E7C,
        "helper_symbol": "sub_22E7C",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R3", "R4", "R5", "R6"],
            "preserves": ["GBR", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "PR", "MACL", "MACH"],
            "clobbered_registers": list(range(7)),
            "preserved_registers": list(range(7, 16)),
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "threshold-return or loc_234EC implicit-axis interpolation path through sub_231C8",
        },
        "argument_registers": ["R4", "R5"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {"writes": [], "stack_effect": "balanced temporary save/restore in sub_231C8", "reads": "ROM table words"},
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": ["loc_234EC", "sub_231C8"],
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x22F28): {
        "effect_id": "HE-22F28",
        "helper_ea": 0x22F28,
        "helper_symbol": "sub_22F28",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R3", "R4", "R5", "R6", "R7"],
            "preserves": ["GBR", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "PR", "MACL", "MACH"],
            "clobbered_registers": list(range(8)),
            "preserved_registers": list(range(8, 16)),
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "16-entry UBYTE explicit-axis wrapper + sub_233CC + sub_23700 + sub_231C8",
        },
        "argument_registers": ["R4", "R5", "R6"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {"writes": [], "stack_effect": "balanced temporary saves/restores", "reads": "ROM table and axis bytes"},
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": ["sub_233CC", "sub_23700", "sub_231C8"],
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x22F54): {
        "effect_id": "HE-22F54",
        "helper_ea": 0x22F54,
        "helper_symbol": "sub_22F54",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R3", "R4", "R5", "R6", "R7"],
            "preserves": ["GBR", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "PR", "MACL", "MACH"],
            "clobbered_registers": list(range(8)),
            "preserved_registers": list(range(8, 16)),
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "8-entry UWORD explicit-axis wrapper + sub_2340C + sub_23700 + sub_231C8",
        },
        "argument_registers": ["R4", "R5", "R6"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {"writes": [], "stack_effect": "balanced temporary saves/restores", "reads": "ROM table and axis words"},
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": ["sub_2340C", "sub_23700", "sub_231C8"],
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x22F80): {
        "effect_id": "HE-22F80",
        "helper_ea": 0x22F80,
        "helper_symbol": "sub_22F80",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R3", "R4", "R5", "R6", "R7"],
            "preserves": ["GBR", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "PR", "MACL", "MACH"],
            "clobbered_registers": list(range(8)),
            "preserved_registers": list(range(8, 16)),
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "16-entry UWORD explicit-axis wrapper + sub_2340C + sub_23700 + sub_231C8",
        },
        "argument_registers": ["R4", "R5", "R6"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {"writes": [], "stack_effect": "balanced temporary saves/restores", "reads": "ROM table and axis words"},
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": ["sub_2340C", "sub_23700", "sub_231C8"],
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x22EFC): {
        "effect_id": "HE-22EFC",
        "helper_ea": 0x22EFC,
        "helper_symbol": "sub_22EFC",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R3", "R4", "R5", "R6", "R7"],
            "preserves": ["GBR", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 1, 2, 3, 4, 5, 6, 7],
            "preserved_registers": [8, 9, 10, 11, 12, 13, 14, 15],
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "wrapper + sub_233CC axis scan + sub_23700 division + sub_231C8 interpolation tail path",
        },
        "argument_registers": ["R4", "R5", "R6"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {
            "writes": [],
            "stack_effect": "balanced temporary saves/restores of PR, R4, R2 and R0",
            "reads": "ROM table and axis bytes",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": ["sub_233CC", "sub_23700", "sub_231C8"],
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x21BE4): {
        "effect_id": "HE-21BE4",
        "helper_ea": 0x21BE4,
        "helper_symbol": "sub_21BE4",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1"],
            "preserves": ["R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 1],
            "preserved_registers": list(range(2, 16)),
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "all return paths restore R2; the extended division path also restores R3; only R0/R1 remain modified",
        },
        "argument_registers": ["R0", "R1"],
        "memory_effects_status": "partial_known_conditional_write",
        "memory_effects": {
            "writes": [{
                "address": "0xFFFF983C",
                "width_bytes": 4,
                "value": "0x0000044E",
                "condition": "R0 == 0",
                "evidence_ref": "ev:wo65087",
            }],
            "stack_effect": "balanced temporary saves/restores of R2 and R3",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "source_evidence_refs": ["ev:wo65087", "ev:wo65310", "ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x21AC0): {
        "effect_id": "HE-21AC0",
        "helper_ea": 0x21AC0,
        "helper_symbol": "sub_21AC0",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1"],
            "preserves": ["R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 1],
            "preserved_registers": list(range(2, 16)),
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "all return paths save/restore R2 and R3; one division path also saves/restores R4; only R0/R1 remain modified",
        },
        "argument_registers": ["R0", "R1"],
        "memory_effects_status": "partial_known_conditional_write",
        "memory_effects": {
            "writes": [{
                "address": "0xFFFF983C",
                "width_bytes": 4,
                "value": "0x0000044E",
                "condition": "R0 == 0",
                "evidence_ref": "ev:wo64862",
            }],
            "stack_effect": "balanced temporary saves/restores of R2, R3 and R4",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "source_evidence_refs": ["ev:wo64862", "ev:wo65027", "ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x22DF8): {
        "effect_id": "HE-22DF8",
        "helper_ea": 0x22DF8,
        "helper_symbol": "sub_22DF8",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R3", "R4", "R5", "R6"],
            "preserves": ["GBR", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 1, 2, 3, 4, 5, 6],
            "preserved_registers": [7, 8, 9, 10, 11, 12, 13, 14, 15],
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "union of the threshold-return path and the loc_23508 -> sub_231C8 interpolation tail path",
        },
        "argument_registers": ["R4", "R5"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {
            "writes": [],
            "stack_effect": "balanced temporary save/restore in sub_231C8",
            "reads": "ROM table values",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": ["loc_23508", "sub_231C8"],
        "source_evidence_refs": ["ev:wo70033", "ev:fnd-000028", "ev:lst-stage16"],
    },

    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x2304C): {
        "effect_id": "HE-2304C",
        "helper_ea": 0x2304C,
        "helper_symbol": "sub_2304C",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R4", "R5"],
            "preserves": ["R1", "R2", "R3", "R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 4, 5],
            "preserved_registers": [1, 2, 3, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15],
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "signed R4+R5 saturating add; negative path updates R4/R5, positive path updates R5, with saturated result returned in R0",
        },
        "argument_registers": ["R4", "R5"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {
            "writes": [],
            "stack_effect": "none",
            "reads": "none",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": [],
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x644FE): {
        "effect_id": "HE-644FE",
        "helper_ea": 0x644FE,
        "helper_symbol": "sub_644FE",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R2", "R3"],
            "preserves": ["R1", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 2, 3],
            "preserved_registers": [1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15],
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "byte counter helper: R4 pointer preserved; R0/R2/R3 are the only GPR clobbers; R0 returns the threshold flag",
        },
        "argument_registers": ["R4"],
        "memory_effects_status": "partial_known_argument_relative_writes",
        "memory_effects": {
            "writes": [
                {"address": "R4+0x03", "width_bytes": 1, "value": "(U8[R4+0x01]+1) modulo 256", "write_pc": "0x64506"},
                {"address": "R4+0x04", "width_bytes": 1, "value": "1 when incremented U8[R4+0x01] is >= 10, else 0", "write_pc": "0x64512"},
                {"address": "R4+0x01", "width_bytes": 1, "value": "0 when incremented U8[R4+0x01] is >= 10, else the incremented byte", "write_pc": "0x6451A"}
            ],
            "reads": ["U8[R4+0x01]"],
            "stack_effect": "none",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": [],
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x690C6): {
        "effect_id": "HE-690C6",
        "helper_ea": 0x690C6,
        "helper_symbol": "sub_690C6",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R3", "R4", "R5", "R6", "R7"],
            "preserves": ["R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 1, 2, 3, 4, 5, 6, 7],
            "preserved_registers": [8, 9, 10, 11, 12, 13, 14, 15],
            "preserves_gbr": True,
            "return_register": None,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "all return paths restore R8-R14, PR and MACL; R15 frame is balanced; GBR and MACH are not modified; nested calls are exact-ROM profiled sub_22F80 and sub_21AC0",
        },
        "argument_registers": ["R4"],
        "memory_effects_status": "partial_known_persistent_writes",
        "memory_effects": {
            "writes": [
                {"address": "0xFFFF1614", "width_bytes": 2, "value": "return value from nested sub_22F80 lookup", "write_pcs": ["0x69170", "0x69246"]},
                {"address": "0xFFFF161A", "width_bytes": 2, "value": "return value from nested sub_22F80 lookup", "write_pcs": ["0x69186", "0x6925A"]},
                {"address": "0xFFFF983C", "width_bytes": 4, "value": "0x0000044E", "condition": "nested sub_21AC0 internal R0 == 0"}
            ],
            "reads": "ROM lookup tables, ECU state bytes/words, and caller-provided R4 input",
            "stack_effect": "balanced saves/restores of R8-R14, PR and MACL; 0x2C-byte local frame",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": ["sub_22F80", "sub_21AC0"],
        "source_evidence_refs": ["ev:lst-stage16"],
    },


    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x21CD4): {
        "effect_id": "HE-21CD4",
        "helper_ea": 0x21CD4,
        "helper_symbol": "sub_21CD4",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1"],
            "preserves": ["R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 1],
            "preserved_registers": list(range(2, 16)),
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "16-step unsigned restoring division path writes R1/R0; zero-input path returns 0x44E; no other GPR is modified",
        },
        "argument_registers": ["R0", "R1"],
        "memory_effects_status": "partial_known_conditional_write",
        "memory_effects": {
            "writes": [{
                "address": "0xFFFF983C",
                "width_bytes": 4,
                "value": "0x0000044E",
                "condition": "U16(R0) == 0",
                "write_pc": "0x21D0A",
            }],
            "reads": [],
            "stack_effect": "none",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": [],
        "source_evidence_refs": ["ev:lst-stage16"],
    },
    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x644B2): {
        "effect_id": "HE-644B2",
        "helper_ea": 0x644B2,
        "helper_symbol": "sub_644B2",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R2", "R5", "R6"],
            "preserves": ["R1", "R3", "R4", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 2, 5, 6],
            "preserved_registers": [1, 3, 4, 7, 8, 9, 10, 11, 12, 13, 14, 15],
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "R7 is a preserved structure pointer; R0/R2/R5/R6 are written; MACL is saved and restored; no calls and no PR mutation",
        },
        "argument_registers": ["R4", "R5", "R6", "R7"],
        "memory_effects_status": "partial_known_argument_relative_writes",
        "memory_effects": {
            "writes": [
                {"address": "R7+0x06", "width_bytes": 2, "value": "U16[R7+0x02]", "condition": "U8[R5] < 1"},
                {"address": "R7+0x08", "width_bytes": 2, "value": "if U8[R5] >= 1 then (U16[R7+0x06] * U8[R6]) >> 4 else U8[0x00008984] << 10", "condition": "every return path"},
                {"address": "R7+0x05", "width_bytes": 1, "value": "U8[R5]", "condition": "every return path"},
                {"address": "R7+0x02", "width_bytes": 2, "value": "U16[R7+0x06]", "condition": "every return path"}
            ],
            "reads": ["U8[R7+0x05]", "U16[R7+0x02]", "U16[R7+0x06]", "U8[0x00008984]", "U8[R6]"],
            "stack_effect": "one MACL save/restore; no local frame",
            "address_basis": "structure accesses are offsets from R7; 0x00008984 is a separate absolute ROM/global address read",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": [],
        "source_evidence_refs": ["ev:lst-stage16"],
    },


    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x2245C): {
        "effect_id": "HE-2245C",
        "helper_ea": 0x2245C,
        "helper_symbol": "sub_2245C",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1"],
            "preserves": ["R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15"],
            "clobbered_registers": [0, 1],
            "preserved_registers": list(range(2, 16)),
            "preserves_gbr": True,
            "return_register": None,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "exact Stage-16 body: saves R2/R3/R4, copies caller-selected bytes from R2 to R1 in 1-to-4-byte groups, advances the source pointer per byte and destination pointer per complete group, then restores R2 in the RTS delay slot and restores R3/R4 before return; R0/R1 are the only persistent GPR clobbers",
        },
        "argument_registers": ["R0", "R1", "R2"],
        "memory_effects_status": "partial_known_argument_relative_writes",
        "memory_effects": {
            "writes": [{
                "address": "R1 + byte_index",
                "width_bytes": 1,
                "value": "U8[R2 + byte_index]",
                "condition": "initial R0 != IVECT1 and 0 <= byte_index < initial R0",
                "write_pcs": ["0x2246C", "0x22474", "0x2247C", "0x22484"],
            }],
            "reads": [{
                "address": "R2 + byte_index",
                "width_bytes": 1,
                "condition": "initial R0 != IVECT1 and 0 <= byte_index < initial R0",
                "read_pcs": ["0x2246A", "0x22472", "0x2247A", "0x22482"],
            }],
            "stack_effect": "balanced 12-byte save/restore of R2, R3 and R4; R2 restore executes in the RTS delay slot",
            "address_basis": "R1 is the caller-supplied destination pointer and R2 is the caller-supplied source pointer; the callee does not establish a fixed destination address",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": [],
        "source_evidence_refs": ["ev:lst-stage16"],
    },


    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x224D8): {
        "effect_id": "HE-224D8",
        "helper_ea": 0x224D8,
        "helper_symbol": "sub_224D8",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R2", "R7"],
            "preserves": ["R1", "R3", "R4", "R5", "R6", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 2, 7],
            "preserved_registers": [1, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14, 15],
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "exact 10-instruction body: extu.b masks R7; R2 is selected from R4 and optionally subtracts R6; compare against R5 sets T; MOVT/XOR produce the byte return in R0",
        },
        "argument_registers": ["R4", "R5", "R6", "R7"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {
            "writes": [],
            "reads": [],
            "stack_effect": "none",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": [],
        "source_evidence_refs": ["ev:lst-stage16"],
    },


    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x22918): {
        "effect_id": "HE-22918",
        "helper_ea": 0x22918,
        "helper_symbol": "sub_22918",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R4", "R6"],
            "preserves": ["R3", "R5", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 1, 2, 4, 6],
            "preserved_registers": [3, 5, 7, 8, 9, 10, 11, 12, 13, 14, 15],
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "12 branch-terminated BSR calls to exact-ROM helper sub_228F0; R4 is overwritten with per-check selectors, R0/R1/R2/R6 are clobbered by the nested predicate, R2 holds the aggregate Boolean result, and the saved caller PR is restored before RTS",
        },
        "argument_registers": ["R4"],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {
            "writes": [],
            "reads": [
                "ROM pointer word at 0x228F6 through sub_228F0",
                "conditional UBYTE[0xFFFFA074 + 3*signext16(R4) + 1] reads through sub_228F0; early exit is possible after any failed predicate",
            ],
            "stack_effect": "one balanced PR save/restore; no local frame",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": ["sub_228F0"],
        "source_evidence_refs": ["ev:lst-stage16"],
    },


    (_EL19A_PROCESSOR_FAMILY, _EL19A_ROM_SHA256, 0x803EC): {
        "effect_id": "HE-803EC",
        "helper_ea": 0x803EC,
        "helper_symbol": "sub_803EC",
        "scope": "register_clobber",
        "status": "proven",
        "register_effects_proven": True,
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R2", "R5", "R6"],
            "preserves": ["R1", "R3", "R4", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 2, 5, 6],
            "preserved_registers": [1, 3, 4, 7, 8, 9, 10, 11, 12, 13, 14, 15],
            "preserves_gbr": True,
            "return_register": 0,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "effect_basis": "leaf status predicate: R5/R6 select status-register addresses and result flags, R2 receives the final threshold word, R0 returns U8(R6); no other register is modified",
        },
        "argument_registers": [],
        "memory_effects_status": "proven_no_persistent_writes",
        "memory_effects": {
            "writes": [],
            "reads": [
                "U8[0xFFFF99F0]",
                "U8[0xFFFF860B]",
                "U8[0xFFFF3614]",
                "U8[0xFFFF362F]",
                "U16[0xFFFF2150 + 0x09F0]",
            ],
            "stack_effect": "none",
        },
        "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "called_entry_points": [],
        "source_evidence_refs": ["ev:lst-stage16"],
    },

}


def resolve_helper_effect(
    processor_family: str,
    decoded_rom_sha256: str,
    helper_ea: int,
) -> Optional[Dict[str, Any]]:
    """Resolve an exact v0.2 helper-effect summary by (CPU, ROM SHA-256, helper_ea)."""
    if processor_family not in {"SH7055", "SH7058"}:
        raise StaticFlowAdapterError(f"unsupported processor family: {processor_family!r}")
    sha = _require_sha256(decoded_rom_sha256, "decoded_rom_sha256")
    ea = _parse_ea(helper_ea, "helper_ea")
    entry = HELPER_EFFECTS_REGISTRY.get((processor_family, sha, ea))
    if entry is None:
        return None
    out = copy.deepcopy(entry)
    out["profile_key"] = {
        "processor_family": processor_family,
        "decoded_rom_sha256": sha,
        "helper_ea": ea,
    }
    return out


def proven_helper_effects_for_rom(
    processor_family: str,
    decoded_rom_sha256: str,
) -> Dict[int, Dict[str, Any]]:
    """Return ONLY proven register-effect summaries for build_bounded_cfg()."""
    if processor_family not in {"SH7055", "SH7058"}:
        return {}
    if not isinstance(decoded_rom_sha256, str) or re.fullmatch(r"[0-9a-fA-F]{64}", decoded_rom_sha256) is None:
        return {}
    sha = decoded_rom_sha256.lower()
    result: Dict[int, Dict[str, Any]] = {}
    for (proc, reg_sha, ea), entry in HELPER_EFFECTS_REGISTRY.items():
        if proc == processor_family and reg_sha == sha and entry.get("register_effects_proven"):
            reg_eff = entry["register_effects"]
            result[ea] = {
                "register_effects_proven": True,
                "clobbered_registers": tuple(reg_eff["clobbered_registers"]),
                "preserves_gbr": bool(reg_eff["preserves_gbr"]),
                "return_register": reg_eff.get("return_register"),
                "effect_id": entry.get("effect_id"),
                "evidence_refs": (("ev:lst-stage16",) if "ev:lst-stage16" in entry.get("source_evidence_refs", ()) else ()),
                "memory_effects_status": entry.get("memory_effects_status"),
                "memory_effects": entry.get("memory_effects"),
            }
    return result


def proven_indirect_call_targets_for_rom(
    processor_family: str,
    decoded_rom_sha256: str,
) -> Dict[int, Dict[str, Any]]:
    """Return exact-ROM indirect call targets proven by pinned listing paths.

    The 0x7682E call in sub_76736 reloads R2 from stack slot var_54. Both
    control-flow alternatives populate that slot from the same pinned literal
    pool word for sub_22E7C before the JSR @R2. This resolves only the call
    target; callee register/memory effects still come from HELPER_EFFECTS_REGISTRY.
    """
    if processor_family != _EL19A_PROCESSOR_FAMILY:
        return {}
    if (
        not isinstance(decoded_rom_sha256, str)
        or re.fullmatch(r"[0-9a-fA-F]{64}", decoded_rom_sha256) is None
        or decoded_rom_sha256.lower() != _EL19A_ROM_SHA256
    ):
        return {}
    return {
        # The stack slots are assigned exact ROM function literals on the
        # branches reaching these calls. var_84 -> sub_21AC0 (0x620A0/0x620AC
        # or 0x6211C/0x62122); var_80 -> sub_21BE4 (0x620B4/0x620BC or
        # 0x62124/0x62126); var_74 -> sub_21AC0 (0x629E6/0x629EA or
        # 0x62A1E/0x62A30). The per-call map is intentionally explicit.
        0x6216C: {
            "target_ea": 0x21AC0,
            "caller_function": "sub_5FA70",
            "target_basis": "R6 loaded from stack var_84 at 0x62164; var_84 receives the exact sub_21AC0 literal at 0x620A0/0x620AC or 0x6211C/0x62122",
            "evidence_refs": ["ev:lst-stage16"],
            "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        },
        0x622AA: {
            "target_ea": 0x21BE4,
            "caller_function": "sub_5FA70",
            "target_basis": "R6 loaded from stack var_80 at 0x622A8; var_80 receives the exact sub_21BE4 literal at 0x620B4/0x620BC or 0x62124/0x62126",
            "evidence_refs": ["ev:lst-stage16"],
            "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        },
        0x62390: {
            "target_ea": 0x21BE4,
            "caller_function": "sub_5FA70",
            "target_basis": "R2 loaded from stack var_80 at 0x6238C; var_80 receives the exact sub_21BE4 literal at 0x620B4/0x620BC or 0x62124/0x62126",
            "evidence_refs": ["ev:lst-stage16"],
            "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        },
        0x6241E: {
            "target_ea": 0x21AC0,
            "caller_function": "sub_5FA70",
            "target_basis": "R6 loaded from stack var_84 at 0x6241A; var_84 receives the exact sub_21AC0 literal at 0x620A0/0x620AC or 0x6211C/0x62122",
            "evidence_refs": ["ev:lst-stage16"],
            "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        },
        0x625DC: {
            "target_ea": 0x21BE4,
            "caller_function": "sub_5FA70",
            "target_basis": "R6 loaded from stack var_80 at 0x625D8; var_80 receives the exact sub_21BE4 literal at 0x620B4/0x620BC or 0x62124/0x62126",
            "evidence_refs": ["ev:lst-stage16"],
            "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        },
        0x625FA: {
            "target_ea": 0x21BE4,
            "caller_function": "sub_5FA70",
            "target_basis": "R6 loaded from stack var_80 at 0x625F2; var_80 receives the exact sub_21BE4 literal at 0x620B4/0x620BC or 0x62124/0x62126",
            "evidence_refs": ["ev:lst-stage16"],
            "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        },
        0x62622: {
            "target_ea": 0x21BE4,
            "caller_function": "sub_5FA70",
            "target_basis": "R6 loaded from stack var_80 at 0x6261A; var_80 receives the exact sub_21BE4 literal at 0x620B4/0x620BC or 0x62124/0x62126",
            "evidence_refs": ["ev:lst-stage16"],
            "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        },
        0x62778: {
            "target_ea": 0x21BE4,
            "caller_function": "sub_5FA70",
            "target_basis": "R6 loaded from stack var_80 at 0x62772; var_80 receives the exact sub_21BE4 literal at 0x620B4/0x620BC or 0x62124/0x62126",
            "evidence_refs": ["ev:lst-stage16"],
            "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        },
        0x62798: {
            "target_ea": 0x21AC0,
            "caller_function": "sub_5FA70",
            "target_basis": "R5 loaded from stack var_84 at 0x6278E; var_84 receives the exact sub_21AC0 literal at 0x620A0/0x620AC or 0x6211C/0x62122",
            "evidence_refs": ["ev:lst-stage16"],
            "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        },
        0x627D0: {
            "target_ea": 0x21BE4,
            "caller_function": "sub_5FA70",
            "target_basis": "R5 loaded from stack var_80 at 0x627CA; var_80 receives the exact sub_21BE4 literal at 0x620B4/0x620BC or 0x62124/0x62126",
            "evidence_refs": ["ev:lst-stage16"],
            "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        },
        0x62822: {
            "target_ea": 0x21BE4,
            "caller_function": "sub_5FA70",
            "target_basis": "R6 loaded from stack var_80 at 0x6281E; var_80 receives the exact sub_21BE4 literal at 0x620B4/0x620BC or 0x62124/0x62126",
            "evidence_refs": ["ev:lst-stage16"],
            "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        },
        0x62A0E: {
            "target_ea": 0x21AC0,
            "caller_function": "sub_5FA70",
            "target_basis": "R6 loaded from stack var_74 at 0x62A02; var_74 receives the exact sub_21AC0 literal at 0x629E6/0x629EA or 0x62A1E/0x62A30",
            "evidence_refs": ["ev:lst-stage16"],
            "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        },
        0x62DA0: {
            "target_ea": 0x21AC0,
            "caller_function": "sub_5FA70",
            "target_basis": "R6 loaded from stack var_74 at 0x62D9C; var_74 receives the exact sub_21AC0 literal at 0x629E6/0x629EA or 0x62A1E/0x62A30",
            "evidence_refs": ["ev:lst-stage16"],
            "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        },
        0x62E54: {
            "target_ea": 0x21AC0,
            "caller_function": "sub_5FA70",
            "target_basis": "R6 loaded from stack var_74 at 0x62E50; var_74 receives the exact sub_21AC0 literal at 0x629E6/0x629EA or 0x62A1E/0x62A30",
            "evidence_refs": ["ev:lst-stage16"],
            "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        },
        0x62E6A: {
            "target_ea": 0x21AC0,
            "caller_function": "sub_5FA70",
            "target_basis": "R6 loaded from stack var_74 at 0x62E62; var_74 receives the exact sub_21AC0 literal at 0x629E6/0x629EA or 0x62A1E/0x62A30",
            "evidence_refs": ["ev:lst-stage16"],
            "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        },
        0x614C6: {

            "target_ea": 0x21AC0,
            "caller_function": "sub_5FA70",
            "target_basis": (
                "0x61380 loads the pinned literal sub_21AC0 into R13; sub_21AC0 at 0x6138E "
                "preserves R13; the intervening sub_644B2 call at 0x61410 is now proven to "
                "preserve R13; no caller instruction overwrites R13 before JSR @R13 at 0x614C6"
            ),
            "evidence_refs": ["ev:lst-stage16"],
            "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        },
        0x6151E: {
            "target_ea": 0x21AC0,
            "caller_function": "sub_5FA70",
            "target_basis": (
                "0x61380 loads the pinned literal sub_21AC0 into R13; all calls before "
                "0x6151E preserve R13; no caller instruction overwrites R13 before the second JSR @R13"
            ),
            "evidence_refs": ["ev:lst-stage16"],
            "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        },
        0x7682E: {
            "target_ea": 0x22E7C,
            "caller_function": "sub_76736",
            "target_basis": (
                "both branches store pinned literal 0x22E7C into var_54 at "
                "0x767B8/0x767C6; 0x7682C reloads var_54 into R2 before JSR @R2"
            ),
            "evidence_refs": ["ev:lst-stage16"],
            "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        },
    }


def proven_indirect_jump_targets_for_rom(
    processor_family: str,
    decoded_rom_sha256: str,
) -> Dict[int, Dict[str, Any]]:
    """Return exact-ROM indirect jump targets proven by pinned listing paths.

    The 0x7762C ``jmp @r3`` in sub_77608 is fed by ``mov.l
    @(0x778A0,PC),r3`` at 0x7762A. The literal-pool word at 0x778A0 is the
    pinned instruction 0x792FC inside the same function, and the delay slot at
    0x7762E is a NOP. This proves only the jump target; register state,
    delay-slot semantics and function boundaries are not relaxed.
    """
    if processor_family != _EL19A_PROCESSOR_FAMILY:
        return {}
    if (
        not isinstance(decoded_rom_sha256, str)
        or re.fullmatch(r"[0-9a-fA-F]{64}", decoded_rom_sha256) is None
        or decoded_rom_sha256.lower() != _EL19A_ROM_SHA256
    ):
        return {}
    return {
        0x7762C: {
            "target_ea": 0x792FC,
            "caller_function": "sub_77608",
            "target_basis": (
                "0x7762A mov.l @(0x778A0,PC),R3 loads the exact 0x792FC "
                "literal; 0x7762C jmp @R3 with delay-slot NOP at 0x7762E"
            ),
            "transfer_register": 3,
            "literal_pool_ea": 0x778A0,
            "literal_value": 0x792FC,
            "function_region": (0x77608, 0x79312),
            "evidence_class": "exact_rom",
            "evidence_source": (
                "EVIDENCE/READER_TRACE_V0_1/"
                "WO70130_V33_sub77608_jump_listing_windows.json"
            ),
            "evidence_refs": ["ev:lst-stage16"],
            "source_listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        },
    }


def select_exact_static_flow_call(
    document: Mapping[str, Any],
    *,
    target_ea: int,
    call_pc: int,
    helper_ea: int,
) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    """Select an exact (target_ea, call_pc, helper_ea) row or emit mismatch boundary."""
    validate_static_flow_call_document(document)
    matches = [
        row for row in document["calls"]
        if row.get("target_ea") == target_ea
        and row.get("reader_pc") == call_pc
        and row.get("helper_ea") == helper_ea
    ]
    if len(matches) == 1:
        return copy.deepcopy(matches[0]), None
    return None, {
        "boundary_id": f"exact-call-mismatch-0x{call_pc:05X}",
        "at_node": None,
        "reason": (
            f"Per-call static-flow rows did not provide a unique exact match for "
            f"(target_ea=0x{target_ea:05X}, call_pc=0x{call_pc:05X}, helper_ea=0x{helper_ea:05X}); found {len(matches)}."
        ),
        "required_evidence": "An exact per-call row matching target_ea, call_pc and helper_ea without multi-call fan-out.",
        "status": "unresolved",
    }


def _parse_int_address(raw_val: Any) -> Optional[int]:
    if isinstance(raw_val, bool) or raw_val is None:
        return None
    if isinstance(raw_val, int):
        return raw_val if raw_val >= 0 else None
    if isinstance(raw_val, str):
        tok = raw_val.strip()
        if re.fullmatch(r"(?:0x)?[0-9a-fA-F]+", tok):
            return int(tok, 16)
    return None


def build_address_records_from_graph(graph: Mapping[str, Any]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Construct integer-valued, domain-disjoint address_records[] (R-ENV-01/02/04)."""
    records: List[Dict[str, Any]] = []
    boundaries: List[Dict[str, Any]] = []
    target_ea = graph["target_object"]["ea"]
    call_pc = graph["call_ref"]["call_pc"]
    helper_ea = graph["call_ref"]["helper_ea"]

    records.append({
        "record_id": f"addr-target-{target_ea:08X}",
        "ea": target_ea,
        "file_offset": None,
        "ram_address": None,
        "address_domain": "rom_ea",
        "translation_provenance": "unresolved_global_ea_to_offset",
        "resolution_status": "unresolved",
    })
    records.append({
        "record_id": f"addr-call-{call_pc:08X}",
        "ea": call_pc,
        "file_offset": None,
        "ram_address": None,
        "address_domain": "rom_ea",
        "translation_provenance": "unresolved_global_ea_to_offset",
        "resolution_status": "unresolved",
    })
    records.append({
        "record_id": f"addr-helper-{helper_ea:08X}",
        "ea": helper_ea,
        "file_offset": None,
        "ram_address": None,
        "address_domain": "rom_ea",
        "translation_provenance": "unresolved_global_ea_to_offset",
        "resolution_status": "unresolved",
    })

    seen_ids = {r["record_id"] for r in records}
    for node in graph.get("nodes", []):
        nid = str(node.get("node_id", ""))
        kind = node.get("kind")
        addr = node.get("address")
        rec_id = f"addr-node-{nid}"
        if rec_id in seen_ids:
            continue
        if kind == "register" or addr is None:
            if kind == "register":
                seen_ids.add(rec_id)
                records.append({
                    "record_id": rec_id,
                    "ea": None,
                    "file_offset": None,
                    "ram_address": None,
                    "address_domain": "register",
                    "translation_provenance": "register_node_no_memory_address",
                    "resolution_status": "resolved",
                })
            continue
        if isinstance(addr, Mapping):
            space = addr.get("space")
            val = _parse_int_address(addr.get("value"))
            if space == "rom_ea" and val is not None:
                seen_ids.add(rec_id)
                records.append({
                    "record_id": rec_id,
                    "ea": val,
                    "file_offset": None,
                    "ram_address": None,
                    "address_domain": "rom_ea",
                    "translation_provenance": "unresolved_global_ea_to_offset",
                    "resolution_status": "unresolved",
                })
            elif space == "ram_ea" and val is not None:
                seen_ids.add(rec_id)
                records.append({
                    "record_id": rec_id,
                    "ea": val,
                    "file_offset": None,
                    "ram_address": val,
                    "address_domain": "ram_ea",
                    "translation_provenance": "sh705x_ram_ea_disjoint_from_rom_and_file",
                    "resolution_status": "resolved",
                })

    boundaries.append({
        "boundary_id": "address-domain-unknown",
        "at_node": None,
        "reason": "Global EA-to-file-offset translation remains unpinned (WO70065); ROM EA, RAM EA and file_offset stay disjoint.",
        "required_evidence": "Pinned relocation/section map proving exact ROM EA to file_offset correspondence.",
        "status": "unresolved",
    })
    return records, boundaries


def _cfg_entry_arguments(row: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """Return informative delay-slot-adjusted callee arguments for one CFG path."""
    entry_regs = row.get("helper_entry_registers") or {}
    entry_origins = row.get("helper_entry_origins") or {}
    pre_regs = row.get("pre_delay_slot_registers") or {}
    written = set(row.get("delay_slot_written_registers") or [])
    args: List[Dict[str, Any]] = []
    for reg in range(16):
        key = f"R{reg}"
        value = entry_regs.get(key)
        origin = entry_origins.get(key, "unknown")
        if value is None and origin == "unknown":
            continue
        args.append({
            "register": key,
            "value": value,
            "value_origin": origin,
            "pre_delay_slot_value": pre_regs.get(key),
            "written_in_delay_slot": key in written,
        })
    return args


def _cfg_argument_signature(args: Sequence[Mapping[str, Any]]) -> tuple:
    return tuple(
        (arg.get("register"), arg.get("value"), arg.get("value_origin"))
        for arg in args
    )


def _build_cfg_state_alternatives(rows: Sequence[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    """Convert backend call-site rows into call_state path alternatives.

    Every incoming path is retained as its own alternative. No alternative is
    merged, deduplicated or dropped here; duplicate values keep separate path
    identities so a caller can see which branch produced them.
    """
    alternatives: List[Dict[str, Any]] = []
    for row in rows:
        arguments = _cfg_entry_arguments(row)
        alternatives.append({
            "path_variant_id": row["path_variant_id"],
            "caller_entry_pc": row.get("caller_entry_pc"),
            "state_id": row.get("state_id"),
            "block_id": row.get("block_id"),
            "predecessor_block_id": row.get("predecessor_block_id"),
            "incoming_edge_id": row.get("incoming_edge_id"),
            "branch_condition_node": row.get("branch_condition_node"),
            "is_back_edge": bool(row.get("is_back_edge")),
            "path_status": row.get("path_status"),
            "path_basis": row.get("path_basis"),
            "path_confidence": row.get("path_confidence"),
            "merge_id": row.get("merge_id"),
            "merge_at_pc": row.get("merge_at_pc"),
            "merge_resolution_status": row.get("merge_resolution_status"),
            "merge_confidence": row.get("merge_confidence"),
            "helper_ea": row.get("helper_ea"),
            "helper_resolution_status": row.get("helper_resolution_status"),
            "helper_entry_status": row.get("helper_entry_status"),
            "pre_call_register_values": dict(row.get("pre_delay_slot_registers") or {}),
            "pre_call_origins": dict(row.get("pre_delay_slot_origins") or {}),
            "helper_entry_arguments": arguments,
            "delay_slot_written_registers": list(row.get("delay_slot_written_registers") or []),
            "delay_slot": dict(row.get("delay_slot") or {}),
            "memory_event_count": len(row.get("memory_events") or []),
            "pre_call_memory_events": copy.deepcopy(row.get("pre_call_memory_events") or []),
            "delay_slot_memory_events": copy.deepcopy(row.get("delay_slot_memory_events") or []),
            "memory_events": copy.deepcopy(row.get("memory_events") or []),
            "evidence_refs": list(row.get("evidence_refs") or []),
        })
    return alternatives


def _cfg_state_consensus(alternatives: Sequence[Mapping[str, Any]]) -> str:
    if not alternatives:
        return "cfg_unavailable"
    statuses = {str(alt.get("merge_resolution_status")) for alt in alternatives}
    if "conflicting" in statuses:
        return "conflicting"
    if "unresolved" in statuses or any(alt.get("is_back_edge") for alt in alternatives):
        return "unresolved"
    signatures = {
        _cfg_argument_signature(alt.get("helper_entry_arguments") or [])
        for alt in alternatives
    }
    if len(alternatives) == 1:
        return "single_path"
    if len(signatures) == 1:
        return "agreed"
    return "conflicting"


def _cfg_resolved_inputs(alternatives: Sequence[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    """Group proven CFG callee arguments while preserving every path identity."""
    grouped: Dict[tuple, Dict[str, Any]] = {}
    order: List[tuple] = []
    for alt in alternatives:
        for arg in alt.get("helper_entry_arguments") or []:
            key = (arg["register"], arg.get("value"), arg.get("value_origin"))
            if key not in grouped:
                order.append(key)
                grouped[key] = {
                    "register": arg["register"],
                    "value": arg.get("value"),
                    "value_origin": arg.get("value_origin"),
                    "basis": "derived",
                    "confidence": alt.get("path_confidence", "unknown"),
                    "path_variant_ids": [],
                    "branch_condition_nodes": [],
                    "merge_resolution_statuses": [],
                    "evidence_refs": [],
                }
            record = grouped[key]
            record["path_variant_ids"].append(alt["path_variant_id"])
            for ref in alt.get("evidence_refs") or []:
                if ref not in record["evidence_refs"]:
                    record["evidence_refs"].append(ref)
            cond = alt.get("branch_condition_node")
            if cond and cond not in record["branch_condition_nodes"]:
                record["branch_condition_nodes"].append(cond)
            merge_status = alt.get("merge_resolution_status")
            if merge_status and merge_status not in record["merge_resolution_statuses"]:
                record["merge_resolution_statuses"].append(merge_status)
    return [
        {
            **grouped[key],
            "path_variant_ids": sorted(grouped[key]["path_variant_ids"]),
            "branch_condition_nodes": sorted(grouped[key]["branch_condition_nodes"]),
            "merge_resolution_statuses": sorted(grouped[key]["merge_resolution_statuses"]),
        }
        for key in order
    ]


def build_v02_trace_graph(
    v01_graph: Mapping[str, Any],
    *,
    rom_bytes: Optional[bytes] = None,
    entry_pc: Optional[int] = None,
    static_flow_document: Optional[Mapping[str, Any]] = None,
    static_flow_evidence_ref: Optional[str] = None,
    allow_mismatch_boundary: bool = False,
    run_id: str = "reader-trace-v02",
    argv: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """Produce a validated additive sh705x-reader-trace-graph-v0.2 document.

    Never mutates v01_graph or golden fixtures. Delegates all SH-2 instruction
    decoding and bounded CFG generation to lib.romtool.processors.sh705x.
    """
    if not isinstance(v01_graph, Mapping):
        raise StaticFlowAdapterError("v01_graph must be a mapping")
    artifact = v01_graph["artifact"]
    target = v01_graph["target_object"]
    call_ref = v01_graph["call_ref"]
    proc_family = artifact["processor_family"]
    rom_sha = artifact["decoded_sha256"].lower()
    target_ea = int(target["ea"])
    call_pc = int(call_ref["call_pc"])
    helper_ea = int(call_ref["helper_ea"])

    extra_evidence: List[Dict[str, Any]] = []
    extra_boundaries: List[Dict[str, Any]] = []
    available_ev = {ev["evidence_id"] for ev in v01_graph.get("evidence", []) if isinstance(ev, Mapping)}

    cfg_doc: Optional[Dict[str, Any]] = None
    cfg_transforms: List[Dict[str, Any]] = []
    if rom_bytes is not None:
        actual_sha = hashlib.sha256(rom_bytes).hexdigest().lower()
        if actual_sha != rom_sha:
            raise StaticFlowAdapterError(
                f"rom_bytes SHA-256 {actual_sha} does not match graph artifact {rom_sha}"
            )
        cfg_ev_id = "ev:cfg-backend-decode"
        if cfg_ev_id not in available_ev:
            extra_evidence.append({
                "evidence_id": cfg_ev_id,
                "source_path": artifact["source_path"],
                "hash_algorithm": "sha256",
                "source_hash": rom_sha,
                "anchor": f"Bounded CFG decode from 0x{entry_pc if entry_pc is not None else call_pc:05X}",
                "evidence_class": "decoded_rom_image",
                "extraction_method": "lib.romtool.processors.sh705x.build_bounded_cfg",
                "status": "derived_from_pinned_rom_bytes",
            })
            available_ev.add(cfg_ev_id)
        proven_map = proven_helper_effects_for_rom(proc_family, rom_sha)
        pinned_indirect_targets = proven_indirect_call_targets_for_rom(proc_family, rom_sha)
        pinned_indirect_jump_targets = proven_indirect_jump_targets_for_rom(
            proc_family, rom_sha
        )
        has_stage16_target_evidence = any(
            "ev:lst-stage16" in target.get("evidence_refs", ())
            for target in (
                *pinned_indirect_targets.values(),
                *pinned_indirect_jump_targets.values(),
            )
        )
        if (
            has_stage16_target_evidence
            or any("ev:lst-stage16" in effect.get("evidence_refs", ()) for effect in proven_map.values())
        ):
            if "ev:lst-stage16" not in available_ev:
                extra_evidence.append({
                    "evidence_id": "ev:lst-stage16",
                    "source_path": (
                        "EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip"
                        "::EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst"
                    ),
                    "hash_algorithm": "sha256",
                    "source_hash": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
                    "anchor": "Pinned EL19A F501 SH7058 Stage-16 disassembly; helper function instruction windows",
                    "evidence_class": "static_disassembly_listing",
                    "extraction_method": "SHA-256-pinned listing member; tools/reader_trace_listing_source.py helper-window extraction",
                    "status": "pinned",
                })
                available_ev.add("ev:lst-stage16")
        raw_cfg = build_bounded_cfg(
            rom_bytes,
            entry_pc if entry_pc is not None else call_pc,
            helper_effects_by_ea=proven_map,
            indirect_call_targets_by_pc=pinned_indirect_targets,
            indirect_jump_targets_by_pc=pinned_indirect_jump_targets,
            default_evidence_ref=cfg_ev_id,
        )
        cfg_doc = {
            "schema": CFG_SCHEMA_VERSION,
            "entry_target_ea": target_ea,
            "entry_call_pc": call_pc,
            "helper_ea": helper_ea,
            "blocks": raw_cfg["blocks"],
            "edges": raw_cfg["edges"],
            "merges": raw_cfg["merges"],
            "unknown_transitions": raw_cfg["unknown_transitions"],
            "unsupported_transitions": raw_cfg["unsupported_transitions"],
            "call_site_states": raw_cfg.get("call_site_states", []),
        }
        extra_boundaries.extend(raw_cfg["boundaries"])
        graph_transform_kinds = {"shift", "scale", "clamp", "index"}
        for xf_index, xf in enumerate(raw_cfg.get("transforms", [])):
            if xf.get("kind") not in graph_transform_kinds:
                event_pc = xf.get("pc")
                pc_label = f"{event_pc:05X}" if isinstance(event_pc, int) else f"IDX{xf_index:04d}"
                extra_boundaries.append({
                    "boundary_id": (
                        f"processor-event-not-v02-{target_ea:05X}-{call_pc:05X}-"
                        f"{pc_label}-{xf.get('kind', 'unknown')}"
                    ),
                    "at_node": None,
                    "reason": (
                        f"Processor event {xf.get('kind', 'unknown')} is not a v0.2 "
                        "query-transform kind and is not promoted into call_state.transforms."
                    ),
                    "required_evidence": (
                        "A separately versioned graph-schema extension; retain the full "
                        "processor event in the pinned caller-entry diagnostic."
                    ),
                    "status": "unresolved",
                })
                continue
            params = {"status": "unresolved"}
            for pk in (
                "delta", "bits", "disp", "source", "base", "register",
                "operation", "source_value", "memory_value_modelled",
                "address_resolved", "t_flag_modelled", "immediate",
            ):
                if pk in xf:
                    params[f"observed_{pk}"] = xf[pk]
            cfg_transforms.append({
                "kind": xf["kind"],
                "parameters": params,
                "status": "unresolved",
                "basis": "derived",
                "evidence_refs": [cfg_ev_id],
            })

    # Helper-effect attachment (R-HELP-01..04)
    helper_effects: List[Dict[str, Any]] = []
    matched_effect = resolve_helper_effect(proc_family, rom_sha, helper_ea)
    matched_effect_id: Optional[str] = None
    arg_registers: List[str] = []
    arg_basis = "unresolved"
    arg_refs: List[str] = []

    if matched_effect is not None:
        if "ev:lst-stage16" in matched_effect["source_evidence_refs"] and "ev:lst-stage16" not in available_ev:
            extra_evidence.append({
                "evidence_id": "ev:lst-stage16",
                "source_path": (
                    "EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip"
                    "::EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst"
                ),
                "hash_algorithm": "sha256",
                "source_hash": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
                "anchor": "Pinned EL19A F501 SH7058 Stage-16 disassembly; helper function instruction windows",
                "evidence_class": "static_disassembly_listing",
                "extraction_method": "SHA-256-pinned listing member; tools/reader_trace_listing_source.py helper-window extraction",
                "status": "pinned",
            })
            available_ev.add("ev:lst-stage16")
        cited_refs = [ref for ref in matched_effect["source_evidence_refs"] if ref in available_ev]
        if matched_effect.get("register_effects_proven") and not cited_refs:
            extra_boundaries.append({
                "boundary_id": f"profile-mismatch-0x{helper_ea:05X}",
                "at_node": None,
                "reason": "Matched helper effect lacks cited report evidence records in graph.evidence.",
                "required_evidence": ", ".join(matched_effect["source_evidence_refs"]),
                "status": "unresolved",
            })
        else:
            if not cited_refs:
                cited_refs = [v01_graph["evidence"][0]["evidence_id"]]
            helper_effects.append({
                "effect_id": matched_effect["effect_id"],
                "helper_ea": matched_effect["helper_ea"],
                "helper_symbol": matched_effect["helper_symbol"],
                "scope": matched_effect["scope"],
                "status": matched_effect["status"],
                "profile_key": matched_effect["profile_key"],
                "register_effects": matched_effect["register_effects"],
                "evidence_refs": cited_refs,
            })
            matched_effect_id = matched_effect["effect_id"]
            arg_registers = list(matched_effect["argument_registers"])
            arg_basis = "reported_observation"
            arg_refs = cited_refs
            if matched_effect["register_effects"].get("status") != "proven":
                extra_boundaries.append({
                    "boundary_id": f"unknown-callee-effects-0x{call_pc:05X}",
                    "at_node": None,
                    "reason": (
                        f"Helper {matched_effect['helper_symbol']} has only a reported lookup contract; "
                        "register clobbers/preservation are unknown."
                    ),
                    "required_evidence": f"Proven register-effect summary for {matched_effect['helper_symbol']}",
                    "status": "unresolved",
                })
    else:
        extra_boundaries.append({
            "boundary_id": f"profile-mismatch-0x{helper_ea:05X}",
            "at_node": None,
            "reason": (
                f"No exact helper profile for ({proc_family}, {rom_sha}, 0x{helper_ea:05X}); "
                "cross-ROM/cross-CPU/name-only fallback is forbidden."
            ),
            "required_evidence": f"Exact-key helper contract and register-effect proof for 0x{helper_ea:05X}",
            "status": "unresolved",
        })
        extra_boundaries.append({
            "boundary_id": f"unknown-callee-effects-0x{call_pc:05X}",
            "at_node": None,
            "reason": f"Callee sub_{helper_ea:05X} has no proven register-effect summary; state invalidated.",
            "required_evidence": f"Proven register-effect summary for sub_{helper_ea:05X}",
            "status": "unresolved",
        })

    # Per-call state extraction (R-STATE-01..06)
    selected_row: Optional[Dict[str, Any]] = None
    reg_inputs: List[Dict[str, Any]] = []
    ram_inputs: List[Dict[str, Any]] = []
    result_dests: List[Dict[str, Any]] = []
    fallback_ref = v01_graph["evidence"][0]["evidence_id"]
    static_flow_status = "unavailable_no_static_flow_document"
    static_flow_row_ref: Optional[str] = None

    if static_flow_document is not None:
        if static_flow_evidence_ref is not None and static_flow_evidence_ref not in available_ev:
            raise StaticFlowAdapterError(f"missing static_flow_evidence_ref {static_flow_evidence_ref!r}")
        row_ref = static_flow_evidence_ref or fallback_ref
        static_flow_row_ref = row_ref
        selected_row, mismatch_bnd = select_exact_static_flow_call(
            static_flow_document,
            target_ea=target_ea,
            call_pc=call_pc,
            helper_ea=helper_ea,
        )
        if mismatch_bnd is not None:
            static_flow_status = "exact_call_mismatch"
            if not allow_mismatch_boundary:
                raise StaticFlowAdapterError(mismatch_bnd["reason"])
            extra_boundaries.append(mismatch_bnd)
        elif selected_row is not None:
            static_flow_status = "selected_exact_call"
            for query in selected_row.get("q_inputs", []):
                m_q = _QUERY_RE.fullmatch(str(query).strip())
                if not m_q:
                    continue
                reg = int(m_q.group("reg"))
                ram = int(m_q.group("ea"), 16)
                reg_inputs.append({
                    "register": f"R{reg}",
                    "value_origin": f"r{reg}<-FFFF{ram & 0xFFFF:04X}",
                    "address_ref": f"static-flow-query-ram-{ram:08X}",
                    "basis": "derived",
                    "evidence_refs": [row_ref],
                })
                ram_inputs.append({
                    "address_ref": f"0x{ram:08X}",
                    "ram_address": ram,
                    "address_domain": "ram_ea",
                    "width": "unknown",
                    "value_origin": f"U?[FFFF{ram & 0xFFFF:04X}]",
                    "basis": "derived",
                    "evidence_refs": [row_ref],
                })
            for dest in selected_row.get("dests", []):
                tainted = bool(dest["is_tainted"])
                write_pc = int(dest["write_pc"])
                src_reg = _store_source_register(dest["instruction"]) if tainted else None
                if tainted:
                    result_dests.append({
                        "ram_address": int(dest["ram_ea"]),
                        "width": dest["width"],
                        "write_pc": write_pc,
                        "source_register": src_reg.upper() if src_reg else "unknown",
                        "taint": True,
                        "basis": "derived",
                        "confidence": "medium",
                        "evidence_refs": [row_ref],
                    })
                    extra_boundaries.append({
                        "boundary_id": "intermediate-transform-unreconstructed",
                        "at_node": None,
                        "reason": "Taint-proven store source register is observed, while intermediate copy/transform chain remains un-reconstructed.",
                        "required_evidence": "Path-sensitive copy/transform proof between lookup return and store source register.",
                        "status": "unresolved",
                    })
                else:
                    result_dests.append({
                        "ram_address": int(dest["ram_ea"]),
                        "width": dest["width"],
                        "write_pc": write_pc,
                        "source_register": "unattributed_near_store",
                        "taint": False,
                        "basis": "heuristic",
                        "confidence": "low",
                        "evidence_refs": [row_ref],
                    })
                    extra_boundaries.append({
                        "boundary_id": f"near-store-not-result-0x{write_pc:05X}",
                        "at_node": None,
                        "reason": "Near-call write is heuristic/low only and must never be linked as lookup-result causality.",
                        "required_evidence": "Taint-proven dataflow path from lookup result to this RAM write.",
                        "status": "unresolved",
                    })

    if cfg_transforms or v01_graph.get("lookup_contract", {}).get("axis_model", {}).get("reported_last_coordinate") is not None:
        extra_boundaries.append({
            "boundary_id": "transform-parameters-unresolved",
            "at_node": None,
            "reason": "Axis/query transforms and 224-vs-240 endpoint wording remain unpinned; donor parameters are never transferred.",
            "required_evidence": "Target disassembly proof establishing exact transform constants and order.",
            "status": "unresolved",
        })

    consumer_refs = [
        node["node_id"]
        for node in v01_graph.get("nodes", [])
        if isinstance(node, Mapping) and node.get("kind") == "consumer"
    ]
    cfg_call_site_states: List[Dict[str, Any]] = []
    cfg_call_site_state_status = "unavailable_no_rom_bytes"
    if cfg_doc is not None:
        call_pc_rows = [
            row for row in raw_cfg.get("call_site_states", [])
            if int(row.get("call_pc", -1)) == call_pc
        ]
        if not call_pc_rows:
            cfg_call_site_state_status = "unresolved_call_pc_not_reached"
            extra_boundaries.append({
                "boundary_id": f"cfg-call-state-missing-0x{call_pc:05X}",
                "at_node": None,
                "reason": "The bounded CFG did not produce a call-site state snapshot for the exact call PC.",
                "required_evidence": f"Decoded caller path reaching call PC 0x{call_pc:05X} within configured CFG bounds",
                "status": "unresolved",
            })
        for row in call_pc_rows:
            processor_helper_ea = row.get("helper_ea")
            if processor_helper_ea is not None and int(processor_helper_ea) != helper_ea:
                extra_boundaries.append({
                    "boundary_id": f"cfg-call-helper-mismatch-0x{call_pc:05X}-0x{int(processor_helper_ea):05X}",
                    "at_node": None,
                    "reason": (
                        f"CFG path resolves call PC 0x{call_pc:05X} to 0x{int(processor_helper_ea):05X}, "
                        f"which conflicts with exact graph call_ref helper 0x{helper_ea:05X}; path not attached."
                    ),
                    "required_evidence": "Exact path-specific callee resolution reconciling the graph call_ref helper",
                    "status": "unresolved",
                })
                continue
            attached = dict(row)
            attached.update({
                "target_ea": target_ea,
                "reference_helper_ea": helper_ea,
                "processor_helper_ea": processor_helper_ea,
                "helper_identity_status": (
                    "processor_resolved_exact_match"
                    if processor_helper_ea is not None
                    else "reference_only_cfg_helper_unresolved"
                ),
            })
            cfg_call_site_states.append(attached)
        if cfg_call_site_states:
            cfg_call_site_state_status = (
                "processor_resolved_exact_match"
                if any(x["processor_helper_ea"] is not None for x in cfg_call_site_states)
                else "reference_only_cfg_helper_unresolved"
            )
        elif call_pc_rows:
            cfg_call_site_state_status = "unresolved_helper_identity_conflict"

    cfg_state_alternatives = _build_cfg_state_alternatives(cfg_call_site_states)
    cfg_state_consensus = _cfg_state_consensus(cfg_state_alternatives)
    cfg_resolved_inputs = _cfg_resolved_inputs(cfg_state_alternatives)

    # When no linear static-flow document exists, the CFG path alternatives are
    # the only exact state evidence and therefore become the primary projection.
    # When static flow is present its schema-pinned projection stays untouched
    # and the CFG alternatives remain separately addressable.
    static_flow_register_inputs = [dict(row) for row in reg_inputs]
    static_flow_ram_inputs = [dict(row) for row in ram_inputs]
    static_flow_result_destinations = [dict(row) for row in result_dests]
    if static_flow_document is None and not reg_inputs and cfg_resolved_inputs:
        for item in cfg_resolved_inputs:
            reg_inputs.append({
                "register": item["register"],
                "value_origin": item.get("value_origin"),
                "address_ref": f"cfg-path-state-{item['register']}",
                "basis": "derived",
                "confidence": item.get("confidence", "unknown"),
                "path_variant_ids": list(item.get("path_variant_ids") or []),
                "evidence_refs": list(item.get("evidence_refs") or []),
            })

    if not reg_inputs:
        extra_boundaries.append({
            "boundary_id": "register-origin-unknown",
            "at_node": None,
            "reason": "No exact per-call register query origin is proven at this call site.",
            "required_evidence": "Pinned register/RAM origin provenance from static flow or CFG path.",
            "status": "unresolved",
        })

    if cfg_state_consensus == "conflicting":
        extra_boundaries.append({
            "boundary_id": f"cfg-call-state-conflict-0x{call_pc:05X}",
            "at_node": None,
            "reason": (
                "Retained CFG call-site paths disagree on delay-slot-adjusted callee "
                "state; every alternative is preserved without selecting a winner."
            ),
            "required_evidence": (
                f"Pinned path-predicate or dominance proof resolving call state at 0x{call_pc:05X}"
            ),
            "status": "unresolved",
        })

    static_flow_corroboration = {
        "status": static_flow_status,
        "evidence_refs": [static_flow_row_ref] if static_flow_row_ref else [],
        "register_inputs": static_flow_register_inputs,
        "ram_inputs": static_flow_ram_inputs,
        "result_destinations": static_flow_result_destinations,
    }

    call_state = {
        "call_site_id": f"call-{target_ea:08X}-{call_pc:08X}-{helper_ea:08X}",
        "target_ea": target_ea,
        "call_pc": call_pc,
        "call_form": call_ref["call_form"],
        "helper_ea": helper_ea,
        "helper_symbol": f"sub_{helper_ea:05X}",
        "register_inputs": reg_inputs,
        "ram_inputs": ram_inputs,
        "argument_contract": {
            "helper_effect_id": matched_effect_id,
            "argument_registers": arg_registers,
            "basis": arg_basis,
            "evidence_refs": arg_refs,
        },
        "transforms": cfg_transforms,
        "result_destinations": result_dests,
        "consumer_refs": consumer_refs,
        "cfg_call_site_states": cfg_call_site_states,
        "cfg_call_site_state_status": cfg_call_site_state_status,
        "cfg_state_alternatives": cfg_state_alternatives,
        "cfg_state_consensus": cfg_state_consensus,
        "cfg_resolved_inputs": cfg_resolved_inputs,
        "state_sources": {
            "cfg_state_alternatives": (
                "primary_path_specific_cfg_observation" if cfg_state_alternatives
                else "unavailable"
            ),
            "linear_static_flow": (
                "corroborating_independent_linear_document"
                if static_flow_status == "selected_exact_call"
                else static_flow_status
            ),
            "cfg_available": cfg_doc is not None,
            "static_flow_available": static_flow_document is not None,
        },
        "static_flow_corroboration": static_flow_corroboration,
    }

    addr_records, addr_boundaries = build_address_records_from_graph(v01_graph)
    extra_boundaries.extend(addr_boundaries)

    existing_bids = {
        b.get("boundary_id")
        for b in v01_graph.get("unresolved_boundaries", [])
        if isinstance(b, Mapping)
    }
    dedup_extra_bounds: List[Dict[str, Any]] = []
    for b in extra_boundaries:
        bid = b.get("boundary_id")
        if bid and bid not in existing_bids:
            existing_bids.add(bid)
            dedup_extra_bounds.append(b)

    additive: Dict[str, Any] = {
        "call_state": call_state,
        "helper_effects": helper_effects,
        "address_records": addr_records,
    }
    if cfg_doc is not None:
        additive["cfg"] = cfg_doc
    if extra_evidence:
        additive["evidence"] = extra_evidence
    if dedup_extra_bounds:
        additive["unresolved_boundaries"] = dedup_extra_bounds

    return migrate_trace_graph_v01_to_v02(
        v01_graph,
        additive_members=additive,
        evidence_refs=[fallback_ref],
        run_id=run_id,
        tool_path=Path(__file__),
        argv=argv,
    )


def build_v02_cli_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build a deterministic additive Reader Trace v0.2 graph from v0.1 JSON, static-flow JSON, and optional raw ROM."
    )
    parser.add_argument("--base-graph", required=True, type=Path, help="Input v0.1 golden or enriched trace graph JSON")
    parser.add_argument("--out", required=True, type=Path, help="Output v0.2 trace graph JSON")
    parser.add_argument("--rom", type=Path, default=None, help="Optional raw decoded SH705x ROM binary matching artifact SHA-256")
    parser.add_argument(
        "--entry-pc",
        type=lambda value: _parse_ea(value, "--entry-pc"),
        default=None,
        help="Optional bounded CFG entry PC (hex or int); defaults to call_ref.call_pc",
    )
    parser.add_argument("--static-flow", type=Path, default=None, help="Optional per-call static-flow calls JSON")
    parser.add_argument("--static-flow-ref", type=str, default=None, help="Evidence ID inside base graph for static-flow JSON")
    parser.add_argument("--allow-mismatch-boundary", action="store_true", help="Emit mismatch boundary instead of failing")
    parser.add_argument("--run-id", default="reader-trace-v02", help="Deterministic run_id recorded in run_metadata")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_v02_cli_parser()
    raw_args = list(sys.argv[1:] if argv is None else argv)
    args = parser.parse_args(raw_args)

    base_graph = json.loads(args.base_graph.read_text(encoding="utf-8"))
    rom_bytes = args.rom.read_bytes() if args.rom is not None else None
    static_flow_doc = json.loads(args.static_flow.read_text(encoding="utf-8")) if args.static_flow is not None else None
    canonical_argv = ["tools/reader_trace_static_flow_adapter.py", *[str(tok) for tok in raw_args]]

    graph = build_v02_trace_graph(
        base_graph,
        rom_bytes=rom_bytes,
        entry_pc=args.entry_pc,
        static_flow_document=static_flow_doc,
        static_flow_evidence_ref=args.static_flow_ref,
        allow_mismatch_boundary=args.allow_mismatch_boundary,
        run_id=args.run_id,
        argv=canonical_argv,
    )
    warnings = validate_trace_graph(graph)
    digest = write_trace_graph(args.out, graph)
    print(json.dumps({
        "out": args.out.as_posix(),
        "sha256": digest,
        "deterministic_id": graph["run_metadata"]["deterministic_id"],
        "source_graph_sha256": graph["migration"]["source_graph_sha256"],
        "warnings": warnings,
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


