#!/usr/bin/env python3
"""Build a source-attributed SH705x calibration reader/context graph.

The tool correlates already-produced SH705x scanner, direct-reader, layout and
bounded target-trace evidence. It does not decode firmware, infer a global
calibration boundary, or assign physical meaning from donor metadata.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional

SCHEMA = "sh705x-context-evidence-graph-v1"
TOOL_VERSION = "0.1.2"
STATUSES = {"VERIFIED", "PARTIAL", "HYPOTHESIS", "UNRESOLVED"}


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest_json(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def file_hash(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    raw = p.read_bytes()
    return {"path": p.as_posix(), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def read_json(path: Optional[str | Path]) -> Optional[dict[str, Any]]:
    if not path:
        return None
    with Path(path).open("r", encoding="utf-8") as stream:
        return json.load(stream)


def read_tsv(path: Optional[str | Path]) -> list[dict[str, str]]:
    if not path:
        return []
    with Path(path).open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def parse_int(value: Any) -> Optional[int]:
    if value is None or value == "":
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    text = str(value).strip()
    try:
        return int(text, 0)
    except ValueError:
        try:
            return int(text, 16) if re.fullmatch(r"[0-9A-Fa-f]+", text) else None
        except ValueError:
            return None


def hex_address(value: Any) -> Optional[str]:
    number = parse_int(value)
    return f"0x{number:05X}" if number is not None else None


def _split_addresses(value: Any) -> list[int]:
    if value is None:
        return []
    if isinstance(value, list):
        return [n for item in value if (n := parse_int(item)) is not None]
    text = str(value).strip()
    if not text:
        return []
    return [n for part in re.split(r"[;,|]", text) if (n := parse_int(part)) is not None]


class Graph:
    def __init__(self) -> None:
        self.nodes: dict[str, dict[str, Any]] = {}
        self.edges: dict[str, dict[str, Any]] = {}

    @staticmethod
    def id(kind: str, identity: Any) -> str:
        return f"{kind}:{digest_json(identity)[:24]}"

    def add_node(self, kind: str, identity: Any, **attributes: Any) -> str:
        node_id = self.id(kind, identity)
        node = {"node_id": node_id, "node_type": kind, **attributes}
        prior = self.nodes.get(node_id)
        if prior is not None and canonical_json(prior) != canonical_json(node):
            raise ValueError(f"deterministic node ID collision with conflicting content: {node_id}")
        self.nodes[node_id] = node
        return node_id

    def add_edge(
        self,
        source: str,
        target: str,
        relation: str,
        *,
        status: str,
        basis: str,
        source_ids: Iterable[str] = (),
        **attributes: Any,
    ) -> str:
        if status not in STATUSES:
            raise ValueError(f"invalid evidence status: {status}")
        if not basis:
            raise ValueError("every contextual edge requires a match/evidence basis")
        identity = [source, target, relation, status, basis, attributes]
        edge_id = self.id("edge", identity)
        edge = {
            "edge_id": edge_id,
            "source": source,
            "target": target,
            "relationship": relation,
            "status": status,
            "basis": basis,
            "source_ids": sorted(set(source_ids)),
            **attributes,
        }
        prior = self.edges.get(edge_id)
        if prior is not None and canonical_json(prior) != canonical_json(edge):
            raise ValueError(f"deterministic edge ID collision with conflicting content: {edge_id}")
        self.edges[edge_id] = edge
        return edge_id


def _image_id(decoded_sha: str) -> str:
    return f"image:{decoded_sha[:24]}"


def _address_map(layout: Mapping[str, Any]) -> dict[str, Any]:
    maps = list(layout.get("address_maps") or [])
    global_maps = [m for m in maps if m.get("global_mapping") and str(m.get("status", "")).startswith("IDENTITY_PROVEN")]
    points: dict[int, dict[str, Any]] = {}
    for mapping in maps:
        for point in mapping.get("points") or []:
            src = parse_int(point.get("rom_ea_candidate"))
            dst = parse_int(point.get("decoded_rom_offset"))
            if src is not None and dst is not None:
                points[src] = {**point, "mapping_record": mapping}
    return {"records": maps, "global_maps": global_maps, "points": points}


def normalize_address(layout: Mapping[str, Any], address_space: str, address: Any) -> dict[str, Any]:
    number = parse_int(address)
    if number is None:
        return {"status": "UNRESOLVED_ADDRESS", "decoded_rom_offset": None, "mapping_basis": None, "mapping_id": None}
    maps = _address_map(layout)
    source_identity = layout.get("source_identity") or {}
    lookup_spaces = [address_space]
    # The original EL19A BIN catalogue uses `file_offset`; Stage 3 names the
    # same verified namespace `raw_input_file_offset`. Alias only for a raw
    # file whose container and decoded-image identities are exactly equal.
    if address_space == "file_offset" and source_identity.get("container_format") == "RAW_FILE":
        if (source_identity.get("container_sha256")
                and source_identity.get("container_sha256") == source_identity.get("selected_member_sha256")
                and source_identity.get("selected_member_sha256") == (layout.get("decoded_image") or {}).get("sha256")):
            lookup_spaces.append("raw_input_file_offset")
    # Archive-member offsets are a separate namespace. A zip container offset
    # is never accepted as a member offset.
    for record in maps["global_maps"]:
        if record.get("from_space") in lookup_spaces:
            start = parse_int(record.get("start"))
            end = parse_int(record.get("end_exclusive"))
            if start is not None and end is not None and start <= number < end:
                return {
                    "status": "GLOBAL_MAPPING_PROVEN",
                    "decoded_rom_offset": number - start + start,
                    "mapping_basis": record.get("basis"),
                    "mapping_id": digest_json(record)[:20],
                    "global_mapping": True,
                    "namespace_alias": (record.get("from_space") != address_space),
                }
    # ROM EA conversion is only a point assertion. Do not extend it to a range.
    if address_space in ("rom_ea", "rom_ea_candidate") and number in maps["points"]:
        point = maps["points"][number]
        return {
            "status": "POINT_MAPPING_PROVEN",
            "decoded_rom_offset": parse_int(point.get("decoded_rom_offset")),
            "mapping_basis": point.get("basis"),
            "mapping_id": digest_json(point)[:20],
            "global_mapping": False,
        }
    # Selected archive-member bytes may map globally to decoded bytes, but the
    # caller must explicitly identify itself as a member offset.
    return {"status": "NO_APPLICABLE_EXPLICIT_MAPPING", "decoded_rom_offset": None, "mapping_basis": None, "mapping_id": None, "global_mapping": False}


def _best_geometry(candidate: Mapping[str, Any]) -> tuple[Optional[dict[str, Any]], bool]:
    variants = list(candidate.get("geometry_variants") or [])
    if not variants:
        spans = list(candidate.get("spans") or [])
        variants = spans
    variants = [v for v in variants if isinstance(v, Mapping)]
    if len(variants) == 1:
        return dict(variants[0]), False
    if not variants:
        return None, False
    keys = {(v.get("byte_length", v.get("extent_bytes")), v.get("element_type"), v.get("dim1"), v.get("dim2"), v.get("payload_sha256", v.get("sha256"))) for v in variants}
    return (dict(variants[0]) if len(keys) == 1 else None), len(keys) > 1


def _make_object(
    graph: Graph,
    image_node: str,
    image_sha: str,
    layout: Mapping[str, Any],
    *,
    source_id: str,
    source_class: str,
    discovery_class: str,
    address: Any,
    address_space: str,
    candidate_id: str,
    geometry: Optional[Mapping[str, Any]] = None,
    geometry_variants: Optional[list[dict[str, Any]]] = None,
    element_width: Optional[int] = None,
    element_type: Optional[str] = None,
    dimensions: Optional[str] = None,
    payload_sha: Optional[str] = None,
    extent_bytes: Optional[int] = None,
    extent_status: str = "NOT_PROVEN",
    physical_semantics: str = "UNRESOLVED",
    target_read_observed: bool = False,
    is_target_proof: bool = False,
    extra: Optional[dict[str, Any]] = None,
) -> str:
    start = parse_int(address)
    geom = dict(geometry or {})
    if extent_bytes is None:
        extent_bytes = parse_int(geom.get("byte_length", geom.get("extent_bytes")))
    if element_width is None:
        element_width = parse_int(geom.get("element_width_bytes"))
    if element_type is None:
        element_type = geom.get("element_type") or geom.get("type")
    if payload_sha is None:
        payload_sha = geom.get("payload_sha256") or geom.get("sha256")
    if dimensions is None and (geom.get("dim1") is not None or geom.get("dim2") is not None):
        dimensions = f"{geom.get('dim1', 1)}x{geom.get('dim2', 1)}"
    end = start + extent_bytes if start is not None and extent_bytes is not None else None
    normalized = normalize_address(layout, address_space, start)
    identity = [image_sha, source_id, candidate_id, address_space, start, extent_bytes, payload_sha, element_type, dimensions]
    node_id = graph.add_node(
        "calibration_object_candidate",
        identity,
        image_node=image_node,
        decoded_rom_sha256=image_sha,
        source_id=source_id,
        source_class=source_class,
        discovery_class=discovery_class,
        candidate_id=candidate_id,
        address_space=address_space,
        address=start,
        address_hex=hex_address(start),
        end_exclusive=end,
        end_exclusive_hex=hex_address(end),
        extent_bytes=extent_bytes,
        extent_status=extent_status,
        element_width_bytes=element_width,
        element_type=element_type,
        dimensions=dimensions,
        payload_sha256=payload_sha,
        geometry_conflict=bool(geometry_variants and len(geometry_variants) > 1),
        geometry_variants=geometry_variants or ([geom] if geom else []),
        normalized_address=normalized,
        physical_semantics=physical_semantics,
        target_read_instruction_observed=target_read_observed,
        is_target_proof=is_target_proof,
        **(extra or {}),
    )
    graph.add_edge(image_node, node_id, "contains_candidate", status="VERIFIED", basis="decoded_image_sha256_and_candidate_source_identity", source_ids=[source_id])
    return node_id


def _add_helper_catalogue(
    graph: Graph,
    *,
    image: Mapping[str, Any],
    layout: Mapping[str, Any],
    catalogue: Mapping[str, Any],
    source_id: str,
    source_class: str,
    reader_rows: Optional[list[dict[str, Any]]] = None,
) -> tuple[list[str], dict[int, list[str]]]:
    image_sha = str(image["decoded_rom_sha256"])
    image_node = str(image["node_id"])
    object_ids: list[str] = []
    address_to_objects: dict[int, list[str]] = defaultdict(list)
    for candidate in catalogue.get("candidates") or []:
        base = parse_int(candidate.get("base", candidate.get("address")))
        if base is None:
            continue
        geometry, conflict = _best_geometry(candidate)
        variants = [dict(v) for v in (candidate.get("geometry_variants") or candidate.get("spans") or [])]
        if not variants and geometry:
            variants = [geometry]
        if conflict:
            extent_status = "CONFLICTING_GEOMETRY_VARIANTS"
        elif geometry and geometry.get("in_bounds", True):
            extent_status = "HELPER_GEOMETRY_AND_DECODED_IMAGE_SPAN"
        else:
            extent_status = "NOT_PROVEN"
        obj = _make_object(
            graph, image_node, image_sha, layout,
            source_id=source_id,
            source_class=source_class,
            discovery_class="HELPER_LOOKUP_CANDIDATE",
            address=base,
            address_space=str(candidate.get("address_space") or catalogue.get("manifest", {}).get("address_space") or "unknown"),
            candidate_id=str(candidate.get("candidate_id") or f"{source_id}:{base:05X}"),
            geometry=geometry,
            geometry_variants=variants,
            extent_bytes=None if conflict else parse_int((geometry or {}).get("byte_length", (geometry or {}).get("extent_bytes"))),
            extent_status=extent_status,
            physical_semantics="UNRESOLVED",
            is_target_proof=(source_class == "target_helper_scan"),
            extra={
                "helper_addresses": candidate.get("helper_addresses", []),
                "helper_kinds": candidate.get("helper_kinds", []),
                "call_pcs": candidate.get("call_pcs", []),
                "axis_links": candidate.get("axis_links", []),
                "candidate_resolution_statuses": candidate.get("resolution_statuses", []),
            },
        )
        object_ids.append(obj)
        address_to_objects[base].append(obj)
        # Axis references are independent ROM objects in the same image/space.
        # Candidate discovery stores these variants separately from table geometry.
        candidate_space = str(candidate.get("address_space") or catalogue.get("manifest", {}).get("address_space") or "unknown")
        for role in ("axis1", "axis2"):
            axis_variants = list(candidate.get(f"{role}_variants") or [])
            if not axis_variants:
                # Compatibility with older exports that embedded pointers in geometry.
                axis_variants = [v for v in variants if v.get(f"{role}_address") is not None]
                axis_variants = [
                    {"address": v.get(f"{role}_address"), "count": v.get(f"{role}_count"),
                     "type": v.get(f"{role}_type") or v.get("axis_type"),
                     "sha256": v.get(f"{role}_sha256")}
                    for v in axis_variants
                ]
            for axis_variant in axis_variants:
                ptr = parse_int(axis_variant.get("address"))
                if ptr is None:
                    continue
                axis_type = axis_variant.get("type") or axis_variant.get("element_type")
                count = parse_int(axis_variant.get("count", axis_variant.get("point_count")))
                axis_width = 2 if "16" in str(axis_type).lower() else 1 if axis_type else None
                axis_extent = count * axis_width if count is not None and axis_width else None
                axis_id = graph.add_node(
                    "axis_reference",
                    [image_sha, candidate_space, ptr, axis_type, count, axis_variant.get("sha256")],
                    image_node=image_node,
                    decoded_rom_sha256=image_sha,
                    address_space=candidate_space,
                    address=ptr,
                    address_hex=hex_address(ptr),
                    axis_type=axis_type,
                    point_count=count,
                    payload_sha256=axis_variant.get("sha256"),
                    extent_bytes=axis_extent,
                    normalized_address=normalize_address(layout, candidate_space, ptr),
                    extent_status="HELPER_ARGUMENT_AXIS_SPAN" if axis_extent else "AXIS_EXTENT_NOT_PROVEN",
                    is_target_proof=(source_class == "target_helper_scan"),
                    source_id=source_id,
                )
                graph.add_edge(obj, axis_id, "uses_axis", status="VERIFIED" if axis_extent else "PARTIAL", basis=f"same-image helper candidate {role} pointer variant", source_ids=[source_id], role=role, conflict=bool(candidate.get(f"{role}_conflict")))
    return object_ids, address_to_objects


def _add_helper_readers(
    graph: Graph,
    *,
    image_node: str,
    image_sha: str,
    layout: Mapping[str, Any],
    calls: list[dict[str, Any]],
    address_to_objects: Mapping[int, list[str]],
    source_id: str,
    source_class: str,
) -> tuple[list[str], dict[int, list[str]]]:
    reader_ids: list[str] = []
    readers_by_pc: dict[int, list[str]] = defaultdict(list)
    for ordinal, call in enumerate(calls):
        pc = parse_int(call.get("call_pc"))
        regs = call.get("raw_registers") or {}
        r4 = parse_int((regs.get("r4") or {}).get("value"))
        helper = parse_int(call.get("helper", call.get("helper_address")))
        target = r4 if r4 is not None else parse_int(call.get("table"))
        reader_key = call.get("call_event_id") or call.get("call_id") or f"{pc}:{helper}:{ordinal}"
        matches = address_to_objects.get(target, []) if target is not None else []
        matched_spaces = sorted({str(graph.nodes[obj].get("address_space")) for obj in matches})
        reader_space = matched_spaces[0] if len(matched_spaces) == 1 else None
        reader = graph.add_node(
            "helper_call_reader",
            [image_sha, source_id, str(reader_key)],
            image_node=image_node,
            decoded_rom_sha256=image_sha,
            source_id=source_id,
            call_event_id=call.get("call_event_id"),
            call_id=call.get("call_id"),
            call_pc=pc,
            call_pc_hex=hex_address(pc),
            helper_address=helper,
            helper_hex=hex_address(helper),
            helper_kind=call.get("kind", call.get("helper_kind")),
            call_form=call.get("call_form"),
            call_argument_registers=regs,
            address_space=reader_space,
            address_space_basis=("candidate namespace inherited from same-image exact helper R4 pointer match" if reader_space else "no unique object namespace resolved for this call"),
            cfg_argument_state=call.get("cfg_argument_state"),
            cfg_function_start=parse_int(call.get("cfg_function_start", call.get("caller_start_candidate"))),
            cfg_branch_path=call.get("cfg_branch_path", []),
            cfg_truncation_status=call.get("cfg_truncation_status", "NOT_REPORTED"),
            cfg_states_explored=call.get("cfg_states_explored"),
            argument_evidence_method=call.get("argument_evidence_method", "NOT_REPORTED"),
            argument_evidence_limits=call.get("argument_evidence_limits", []),
            query_argument_identity="UNRESOLVED_UNLESS_EXACT_CALLSITE_CONTEXT_LINKED",
            source_class=source_class,
        )
        reader_ids.append(reader)
        if pc is not None:
            readers_by_pc[pc].append(reader)
        if matches:
            for obj in matches:
                obj_node = graph.nodes[obj]
                exact_space = obj_node.get("address_space") == call.get("address_space", obj_node.get("address_space"))
                graph.add_edge(
                    reader, obj, "reads_candidate_object",
                    status="VERIFIED" if exact_space else "UNRESOLVED",
                    basis="same_decoded_image_exact_R4_table_pointer_equals_candidate_base",
                    source_ids=[source_id],
                    pointer_register="R4",
                    pointer_value=target,
                    address_space=obj_node.get("address_space"),
                    pointer_match=True,
                )
                # Link axes only for the profile classes whose helper ABI exposes
                # explicit axis pointers in R5/R6. Preserve implicit-axis or
                # implementation helper arguments without coercing their roles.
                helper_kind = str(call.get("kind", call.get("helper_kind", "")))
                if helper_kind in ("2D_AXIS", "3D_AXIS"):
                    for reg, role in (("r5", "axis1"), ("r6", "axis2")):
                        pointer = parse_int((regs.get(reg) or {}).get("value"))
                        if pointer is None:
                            continue
                        for axis_node_id, axis_node in graph.nodes.items():
                            if (axis_node.get("node_type") == "axis_reference"
                                    and axis_node.get("image_node") == image_node
                                    and axis_node.get("address_space") == obj_node.get("address_space")
                                    and parse_int(axis_node.get("address")) == pointer):
                                graph.add_edge(
                                    reader, axis_node_id, "passes_axis_argument",
                                    status="VERIFIED", basis=f"same-image helper ABI {reg.upper()} exact pointer equals candidate axis variant",
                                    source_ids=[source_id], register=reg.upper(), role=role, pointer_value=pointer,
                                )
        else:
            boundary = graph.add_node(
                "unresolved_reader_boundary",
                [image_sha, source_id, str(reader_key), "no_exact_candidate_base"],
                image_node=image_node,
                reader_node=reader,
                reason_code="NO_EXACT_OBJECT_BASE_MATCH",
                detail="The call event is retained, but no object candidate in the same image matched its R4/table pointer.",
                source_id=source_id,
            )
            graph.add_edge(reader, boundary, "has_unresolved_object_link", status="UNRESOLVED", basis="candidate base match absent", source_ids=[source_id])
        # CFG branch-path evidence is retained without pretending that the
        # individual predicate operands were resolved.
        branch_path = call.get("cfg_branch_path") or []
        if branch_path:
            branch = graph.add_node(
                "branch_path_context",
                [image_sha, source_id, str(reader_key), branch_path],
                image_node=image_node,
                reader_node=reader,
                path=branch_path,
                condition_values_resolved=False,
                status="PARTIAL",
                reason_code="CFG_BRANCH_SUCCESSORS_RETAINED_CONDITION_PREDICATES_NOT_BOUND",
                source_id=source_id,
            )
            graph.add_edge(reader, branch, "has_branch_path", status="PARTIAL", basis="path-local CFG event path", source_ids=[source_id])
        truncation = str(call.get("cfg_truncation_status") or "NOT_REPORTED")
        if truncation != "BOUNDED_COMPLETE":
            boundary = graph.add_node(
                "unresolved_reader_boundary",
                [image_sha, source_id, str(reader_key), "cfg_" + truncation.lower()],
                image_node=image_node,
                reader_node=reader,
                reason_code=("CFG_PATH_SEARCH_TRUNCATED" if truncation == "TRUNCATED" else "CFG_TRUNCATION_STATUS_NOT_REPORTED"),
                detail="The helper call event is retained, but its enclosing CFG search was truncated or no completion status was exported.",
                cfg_truncation_status=truncation,
                cfg_states_explored=call.get("cfg_states_explored"),
                source_id=source_id,
            )
            graph.add_edge(reader, boundary, "has_cfg_coverage_boundary", status="UNRESOLVED" if truncation == "TRUNCATED" else "PARTIAL", basis="explicit per-call CFG coverage status", source_ids=[source_id])
    return reader_ids, readers_by_pc


def _add_qashqai_direct(
    graph: Graph,
    *,
    image_node: str,
    image_sha: str,
    layout: Mapping[str, Any],
    direct_doc: Mapping[str, Any],
    source_id: str,
) -> tuple[list[str], dict[tuple[int, int], list[str]], dict[str, Any]]:
    candidates: dict[tuple[int, int], list[str]] = defaultdict(list)
    address_to_objects: dict[int, list[str]] = defaultdict(list)
    for candidate in direct_doc.get("candidates") or []:
        base = parse_int(candidate.get("object_base"))
        width = parse_int(candidate.get("element_width_bytes"))
        if base is None or width is None:
            continue
        key = (base, width)
        obj = _make_object(
            graph, image_node, image_sha, layout,
            source_id=source_id,
            source_class="qashqai_direct_reader_scan",
            discovery_class=str(candidate.get("discovery_class") or "DIRECT_ROM_READ_CANDIDATE"),
            address=base,
            address_space=str(candidate.get("address_space") or "rom_ea_candidate"),
            candidate_id=str(candidate.get("candidate_id") or f"direct:{base:05X}:{width}"),
            element_width=width,
            extent_bytes=None,
            extent_status=str(candidate.get("extent_status") or "NOT_PROVEN"),
            physical_semantics=str(candidate.get("physical_semantics") or "UNRESOLVED"),
            target_read_observed=bool(candidate.get("target_read_instruction_observed")),
            is_target_proof=False,
            extra={
                "minimum_observed_span_bytes": candidate.get("minimum_observed_span_bytes"),
                "observed_offsets": candidate.get("observed_offsets", []),
                "reader_sites": candidate.get("reader_sites", []),
                "candidate_window": candidate.get("candidate_window"),
                "candidate_window_is_universal": False,
                "discovery_denominator_class": "DIRECT_READER_CANDIDATE",
            },
        )
        candidates[key].append(obj)
        address_to_objects[base].append(obj)
    reader_ids: list[str] = []
    for obs in direct_doc.get("observations") or []:
        event = obs.get("source_memory_event") or obs.get("event") or {}
        pc = parse_int(obs.get("reader_pc", event.get("instruction_pc", event.get("pc"))))
        base = parse_int(obs.get("object_base", obs.get("candidate_base")))
        width = parse_int(obs.get("element_width_bytes", event.get("width_bytes")))
        direct_class = str(obs.get("discovery_class") or "DIRECT_ROM_READ_UNRESOLVED")
        candidate_objs = candidates.get((base, width), []) if base is not None and width is not None else []
        obs_id = str(obs.get("observation_id") or f"direct:{pc}:{base}:{width}")
        resolved = direct_class != "DIRECT_ROM_READ_UNRESOLVED" and bool(candidate_objs)
        reader = graph.add_node(
            "direct_reader_observation",
            [image_sha, source_id, obs_id],
            image_node=image_node,
            decoded_rom_sha256=image_sha,
            source_id=source_id,
            observation_id=obs_id,
            discovery_class=direct_class,
            reader_pc=pc,
            reader_pc_hex=hex_address(pc),
            function_entry_pc=parse_int(obs.get("function_entry_pc", event.get("function_entry_pc"))),
            path_state_id=event.get("path_state_id"),
            incoming_edge_id=event.get("incoming_edge_id"),
            incoming_edge_kind=event.get("incoming_edge_kind"),
            branch_condition_node=event.get("branch_condition_node"),
            delay_slot_of_pc=event.get("delay_slot_of_pc"),
            access=event.get("access"),
            addressing_mode=obs.get("addressing_mode", event.get("addressing_mode")),
            base_register=obs.get("base_register", event.get("base_register")),
            base_register_origin=obs.get("base_register_origin", event.get("base_register_origin_before_access")),
            index_register=obs.get("index_register", event.get("index_register")),
            index_value=obs.get("index_value", event.get("index_register_value_before_access")),
            index_register_origin=event.get("index_register_origin_before_access"),
            displacement=event.get("displacement"),
            effective_ea=parse_int(obs.get("effective_ea", event.get("effective_data_ea"))),
            effective_ea_hex=hex_address(obs.get("effective_ea", event.get("effective_data_ea"))),
            element_width_bytes=width,
            signedness=obs.get("element_signedness", event.get("signedness")),
            load_extension=obs.get("load_extension", event.get("load_extension")),
            resolution_status=obs.get("resolution_status", "RESOLVED" if resolved else "UNRESOLVED"),
            path_unresolved=bool(event.get("path_unresolved")),
            physical_semantics="UNRESOLVED",
            source_memory_event_id=event.get("memory_event_id", event.get("event_id")),
            address_space=(str(graph.nodes[candidate_objs[0]].get("address_space")) if candidate_objs else None),
        )
        reader_ids.append(reader)
        if resolved and candidate_objs:
            for candidate_obj in candidate_objs:
                graph.add_edge(reader, candidate_obj, "reads_candidate_object", status="VERIFIED", basis="same_image_direct_reader_object_base_and_width_from_cfg_memory_event", source_ids=[source_id], addressing_mode=obs.get("addressing_mode"), effective_ea=obs.get("effective_ea"), extent_not_proven=True, candidate_identity_preserved=True)
        else:
            boundary = graph.add_node(
                "unresolved_reader_boundary",
                [image_sha, source_id, obs_id, str(obs.get("resolution_status") or "unknown")],
                image_node=image_node,
                reader_node=reader,
                reason_code=str(obs.get("resolution_status") or "UNRESOLVED_DIRECT_READ"),
                detail="Direct memory-read event was retained, but its ROM base/object identity is not resolved by this bounded scan.",
                source_id=source_id,
            )
            graph.add_edge(reader, boundary, "has_unresolved_object_link", status="UNRESOLVED", basis="direct memory event lacks a resolved in-image ROM base", source_ids=[source_id])
        # A known dynamic indexed origin is only a source lead unless the
        # source read itself has been followed through a producer/copy chain.
        index_origin = str(event.get("index_register_origin_before_access") or "")
        if index_origin.startswith("unmapped_data_read@"):
            q_pc = parse_int(index_origin.rsplit("@", 1)[-1])
            query = graph.add_node(
                "runtime_query_source",
                [image_sha, source_id, obs_id, index_origin],
                image_node=image_node,
                reader_node=reader,
                query_expression=f"index register {obs.get('index_register', event.get('index_register'))} loaded from prior data read",
                source_ea=None,
                source_read_pc=q_pc,
                width_bytes=None,
                producer_status="UNRESOLVED",
                reason_code="INDEX_REGISTER_PRIOR_READ_EFFECTIVE_ADDRESS_NOT_LINKED",
                source_id=source_id,
                physical_domain="UNRESOLVED",
            )
            graph.add_edge(reader, query, "uses_runtime_index_source", status="UNRESOLVED", basis="register-origin points to an earlier unmapped data read", source_ids=[source_id])
        elif obs.get("index_register") or event.get("index_register"):
            query = graph.add_node(
                "index_or_selector_input",
                [image_sha, source_id, obs_id, index_origin, obs.get("index_value", event.get("index_register_value_before_access"))],
                image_node=image_node,
                reader_node=reader,
                index_register=obs.get("index_register", event.get("index_register")),
                index_value=obs.get("index_value", event.get("index_register_value_before_access")),
                index_origin=index_origin or "unknown",
                status="PARTIAL" if index_origin and index_origin != "unknown" else "UNRESOLVED",
                reason_code="INDEX_VALUE_ORIGIN_NOT_PROVEN_AS_PHYSICAL_QUERY",
                source_id=source_id,
            )
            graph.add_edge(reader, query, "uses_index_or_selector", status="PARTIAL" if index_origin and index_origin != "unknown" else "UNRESOLVED", basis="canonical SH-2 memory event index register state", source_ids=[source_id])
        if event.get("branch_condition_node") or event.get("incoming_edge_kind") not in (None, "entry"):
            gate = graph.add_node(
                "branch_or_path_context",
                [image_sha, source_id, obs_id, event.get("branch_condition_node"), event.get("incoming_edge_kind")],
                image_node=image_node,
                reader_node=reader,
                branch_condition_node=event.get("branch_condition_node"),
                incoming_edge_kind=event.get("incoming_edge_kind"),
                path_state_id=event.get("path_state_id"),
                predicate_value_resolved=False,
                status="PARTIAL",
                reason_code="CFG_EDGE_RETAINED_BRANCH_OPERANDS_NOT_BOUND",
                source_id=source_id,
            )
            graph.add_edge(reader, gate, "has_path_or_branch_context", status="PARTIAL", basis="canonical SH-2 CFG memory-event path", source_ids=[source_id])
    coverage = dict(direct_doc.get("coverage") or {})
    coverage["observation_total_including_unresolved"] = len(direct_doc.get("observations") or [])
    coverage["candidate_objects_linked"] = sum(len(values) for values in candidates.values())
    coverage["candidate_base_width_groups"] = len(candidates)
    return reader_ids, address_to_objects, coverage



def _add_catalogue_same_start_relations(
    graph: Graph,
    *,
    image_sha: str,
    source_id: str,
    catalogue: Mapping[str, Any],
) -> int:
    helper_nodes = {str(n.get("candidate_id")): n["node_id"] for n in graph.nodes.values()
                    if n.get("node_type") == "calibration_object_candidate"
                    and n.get("decoded_rom_sha256") == image_sha
                    and n.get("source_id") == "qashqai_helper_scan"}
    direct_nodes = {str(n.get("candidate_id")): n["node_id"] for n in graph.nodes.values()
                    if n.get("node_type") == "calibration_object_candidate"
                    and n.get("decoded_rom_sha256") == image_sha
                    and n.get("source_id") == "qashqai_direct_reader_scan"}
    count = 0
    for row in catalogue.get("unified_address_index") or []:
        helper_ids = [helper_nodes[x] for x in row.get("helper_candidate_ids", []) if x in helper_nodes]
        direct_ids = [direct_nodes[x] for x in row.get("direct_reader_candidate_ids", []) if x in direct_nodes]
        if not helper_ids or not direct_ids:
            continue
        if row.get("same_start_relation") != "SAME_DECODED_IMAGE_START_DISTINCT_OBJECTS":
            continue
        for left in helper_ids:
            for right in direct_ids:
                graph.add_edge(
                    left, right, "same_start_distinct_evidence_records",
                    status="PARTIAL", basis="Stage-2 unified address index exact decoded image address join; helper/direct identities kept separate",
                    source_ids=["qashqai_helper_scan", source_id],
                    address=row.get("address"), address_id=row.get("address_id"),
                    identity_asserted=False, merge_performed=False,
                )
                count += 1
    return count

def _add_layout_context(graph: Graph, image_node: str, image_sha: str, layout: Mapping[str, Any], object_nodes: list[str], source_id: str) -> None:
    regions: list[tuple[str, dict[str, Any]]] = []
    for idx, item in enumerate(layout.get("checksum_intervals") or []):
        regions.append((f"checksum:{idx}", {**item, "region_kind": "CHECKSUM_COVERAGE_NOT_OBJECT_BOUNDARY"}))
    for idx, item in enumerate((layout.get("byte_regions") or {}).get("erased_fill_runs") or []):
        regions.append((f"fill:{idx}", {**item, "region_kind": "ERASED_FILL_RUN"}))
    for idx, item in enumerate(layout.get("identifier_anchors") or []):
        regions.append((f"id:{idx}", {**item, "region_kind": "IDENTIFIER_ANCHOR"}))
    for idx, item in enumerate((layout.get("byte_regions") or {}).get("active_regions_complement_of_reported_fill") or []):
        regions.append((f"active:{idx}", {**item, "region_kind": "ACTIVE_COMPLEMENT_OF_REPORTED_FILL_NOT_CALIBRATION"}))
    for key, rec in regions:
        start, end = parse_int(rec.get("start")), parse_int(rec.get("end_exclusive"))
        if start is None or end is None:
            continue
        region = graph.add_node(
            "layout_region",
            [image_sha, key, start, end, rec.get("region_kind")],
            image_node=image_node,
            decoded_rom_sha256=image_sha,
            start=start,
            end_exclusive=end,
            length_bytes=end - start,
            region_kind=rec.get("region_kind"),
            basis=rec.get("basis"),
            status=rec.get("status", "OBSERVED"),
            interpretation="DO_NOT_TREAT_AS_GLOBAL_CALIBRATION_BOUNDARY",
            source_id=source_id,
        )
        for obj in object_nodes:
            node = graph.nodes[obj]
            obj_start = parse_int(node.get("normalized_address", {}).get("decoded_rom_offset"))
            if obj_start is None:
                obj_start = parse_int(node.get("address")) if node.get("address_space") in ("decoded_rom_offset", "file_offset") and node.get("normalized_address", {}).get("status") == "GLOBAL_MAPPING_PROVEN" else None
            if obj_start is None:
                continue
            obj_end = parse_int(node.get("end_exclusive"))
            overlap_start = max(obj_start, start)
            overlap_end = min(obj_end if obj_end is not None else obj_start + 1, end)
            if overlap_start < overlap_end:
                graph.add_edge(
                    obj, region, "overlaps_layout_region",
                    status="VERIFIED", basis="explicit Stage-3 per-image region interval",
                    source_ids=[source_id], overlap_start=overlap_start,
                    overlap_end_exclusive=overlap_end, overlap_bytes=overlap_end - overlap_start,
                )


def _add_direct_audit(
    graph: Graph,
    *, image_node: str,
    image_sha: str,
    layout: Mapping[str, Any],
    audit: Mapping[str, Any],
    source_id: str,
) -> tuple[list[str], dict[str, str]]:
    obj_ids: list[str] = []
    object_id_map: dict[str, str] = {}
    for item in audit.get("objects") or []:
        start = parse_int(item.get("address_value", item.get("address", item.get("start"))))
        extent = parse_int(item.get("byte_extent", item.get("bytes")))
        addr_space = str(item.get("address_space") or "rom_ea")
        storage = str(item.get("storage") or "unknown")
        obj = _make_object(
            graph, image_node, image_sha, layout,
            source_id=source_id,
            source_class="reused_closed_target_direct_reader_audit",
            discovery_class=str(item.get("discovery_class") or "AUDITED_DIRECT_INDEX_OR_PARAMETER"),
            address=start,
            address_space=addr_space,
            candidate_id=str(item.get("object_id") or f"audit:{start}"),
            element_type=storage,
            dimensions=str(item.get("dimensions") or ""),
            payload_sha=item.get("payload_sha256"),
            extent_bytes=extent,
            extent_status="LISTING_DERIVED_AUDIT_NOT_RAW_ROM_REDECODED" if not item.get("raw_rom_bytes_independently_redecoded") else "RAW_ROM_REDECODED_AUDIT",
            physical_semantics=str(item.get("software_disposition") or "UNRESOLVED"),
            is_target_proof=False,
            extra={
                "audit_object_id": item.get("object_id"),
                "audit_confidence": item.get("confidence"),
                "byte_source": item.get("byte_source"),
                "raw_rom_bytes_independently_redecoded": item.get("raw_rom_bytes_independently_redecoded", False),
                "software_disposition": item.get("software_disposition"),
                "unresolved_boundary": item.get("unresolved_boundary"),
            },
        )
        obj_ids.append(obj)
        if item.get("object_id"):
            object_id_map[str(item["object_id"])] = obj
    paths = audit.get("reader_paths") or []
    path_ids: list[str] = []
    for path in paths:
        p_id = str(path.get("path_id") or f"path:{len(path_ids)}")
        reader = graph.add_node(
            "audited_direct_reader_path",
            [image_sha, source_id, p_id],
            image_node=image_node,
            decoded_rom_sha256=image_sha,
            path_id=p_id,
            routine_or_block=path.get("routine_or_block"),
            reader_pc_or_block=path.get("reader_pc_or_block"),
            pointer_or_base=path.get("pointer_or_base"),
            instruction_and_offset=path.get("instruction_and_offset"),
            index_or_query=path.get("index_or_query"),
            branch_or_gate=path.get("branch_or_gate"),
            result_or_first_consumer=path.get("result_or_first_consumer"),
            evidence_boundary=path.get("evidence_boundary"),
            source_id=source_id,
            is_target_proof=False,
        )
        path_ids.append(reader)
        linked_ids = path.get("object_ids") or ([path.get("object_id")] if path.get("object_id") else [])
        for oid in linked_ids:
            if str(oid) in object_id_map:
                graph.add_edge(reader, object_id_map[str(oid)], "reads_audited_direct_object", status="VERIFIED", basis="closed target direct-index path register exact object_id", source_ids=[source_id], path_id=p_id)
        query = str(path.get("index_or_query") or "").strip()
        if query:
            query_node = graph.add_node(
                "runtime_query_or_index_context",
                [image_sha, source_id, p_id, query],
                image_node=image_node,
                reader_node=reader,
                query_expression=query,
                producer_status="PARTIAL",
                physical_domain="UNRESOLVED_UNLESS_EXPLICITLY_STATED_IN_TARGET_TRACE",
                reason_code="REUSED_BOUNDED_READER_TRACE_QUERY_CONTEXT",
                source_id=source_id,
            )
            graph.add_edge(reader, query_node, "uses_query_or_index_context", status="PARTIAL", basis="closed target direct-reader path text", source_ids=[source_id])
        gate_text = str(path.get("branch_or_gate") or "").strip()
        if gate_text:
            gate = graph.add_node(
                "selector_or_branch_gate",
                [image_sha, source_id, p_id, gate_text],
                image_node=image_node,
                reader_node=reader,
                gate_description=gate_text,
                branch_pc=None,
                predicate_value_resolved=False,
                status="PARTIAL",
                reason_code="REUSED_GATE_SUMMARY_WITHOUT_FULL_CONDITION_OPERANDS",
                source_id=source_id,
            )
            graph.add_edge(reader, gate, "selected_by_gate_context", status="PARTIAL", basis="closed target direct-reader path text", source_ids=[source_id])
        consumer_text = str(path.get("result_or_first_consumer") or "").strip()
        if consumer_text:
            sink = graph.add_node(
                "result_or_first_consumer",
                [image_sha, source_id, p_id, consumer_text],
                image_node=image_node,
                reader_node=reader,
                consumer_description=consumer_text,
                consumer_kind="FIRST_CONSUMER_OR_STAGING_AS_REPORTED",
                final_actuator_effect_proven=False,
                status="PARTIAL",
                reason_code="REUSED_BOUNDED_TRACE_STOPS_AT_REPORTED_FIRST_CONSUMER",
                source_id=source_id,
            )
            graph.add_edge(reader, sink, "result_flows_to_consumer", status="PARTIAL", basis="closed target direct-reader path text", source_ids=[source_id])
    return obj_ids, object_id_map



def _add_supplemental_direct_evidence(
    graph: Graph,
    *,
    image_node: str,
    image_sha: str,
    source_ids: Mapping[str, str],
) -> tuple[list[str], list[str]]:
    """Reuse two closed EL19A direct-reader audits omitted by the WO70090 register.

    The evidence is deliberately additive: WO90203 supplies the 0x10BAE vector
    and WO90280 supplies the 0x0F316 packed span/subranges. No active trace is
    repeated, and unresolved physical meaning remains explicit.
    """
    object_nodes: list[str] = []
    reader_nodes: list[str] = []

    # WO90203: literal pointer plus true direct indexed UWORD read.
    raw_10bae = bytes.fromhex("91 3E 5C 7C 3C 21 28 F5 22 3E 00 00 00 92 01 24")
    hash_10bae = hashlib.sha256(raw_10bae).hexdigest()
    s_90203 = "wo90203_direct_index_10bae"
    object_10bae = graph.add_node(
        "calibration_object_candidate",
        [image_sha, s_90203, "0x10BAE", 16, hash_10bae],
        image_node=image_node,
        decoded_rom_sha256=image_sha,
        source_id=s_90203,
        source_class="reused_closed_target_direct_reader_trace",
        discovery_class="DIRECT_INDEXED_PARAMETER_VECTOR",
        candidate_id="WO90203:0x10BAE:UWORD[8]",
        address_space="file_offset",
        address=0x10BAE,
        address_hex="0x10BAE",
        end_exclusive=0x10BBE,
        end_exclusive_hex="0x10BBE",
        extent_bytes=16,
        extent_status="RAW_TARGET_ROM_BYTES_AND_BOUNDED_DIRECT_READ_PROVEN",
        element_width_bytes=2,
        element_type="uint16_be",
        dimensions="8x1",
        payload_sha256=hash_10bae,
        raw_values=[0x913E,0x5C7C,0x3C21,0x28F5,0x223E,0x0000,0x0092,0x0124],
        physical_semantics="UNRESOLVED",
        target_read_instruction_observed=True,
        is_target_proof=True,
        source_report="EVIDENCE/EL19A_WO90203_TRACE_V1.md",
        source_git_blob_sha1="a6e7a0cacf140fcaa429ef8263e7a9a0dca4c069",
        target_rom_sha256=image_sha,
        listing_sha256="148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
    )
    object_nodes.append(object_10bae)
    reader_10bae = graph.add_node(
        "direct_reader_observation",
        [image_sha, s_90203, "0x5C93E"],
        image_node=image_node,
        decoded_rom_sha256=image_sha,
        source_id=s_90203,
        observation_id="WO90203:reader:0x5C93E",
        discovery_class="DIRECT_INDEXED_READ",
        reader_pc=0x5C93E,
        reader_pc_hex="0x5C93E",
        routine="sub_5C91A",
        pointer_load_pc=0x5C934,
        pointer_literal_pc=0x5CAA0,
        base_register="R4",
        base_value=0x10BAE,
        base_register_origin="literal_pointer_loaded_at_0x5C934_from_pool_0x5CAA0",
        index_register="R0",
        index_expression="2 * U8[FFFF84AE]",
        selector_index_range=[0,7],
        addressing_mode="indexed",
        effective_ea_expression="0x10BAE + 2*U8[FFFF84AE]",
        element_width_bytes=2,
        signedness="unsigned",
        load_extension="zero_extend_word",
        path_gate="ROM[0x87C8].bit7 == 0 selects this direct-read path; target byte 0x00",
        result_expression="min(0xFFFF, (U16[0x10BAE + 2*U8[FFFF84AE]] * U16[FFFF8510]) >> 15)",
        result_store="U16[FFFF287E]",
        source_report="EVIDENCE/EL19A_WO90203_TRACE_V1.md",
        source_git_blob_sha1="a6e7a0cacf140fcaa429ef8263e7a9a0dca4c069",
        target_rom_sha256=image_sha,
        physical_semantics="UNRESOLVED",
        is_target_proof=True,
    )
    reader_nodes.append(reader_10bae)
    graph.add_edge(reader_10bae, object_10bae, "reads_candidate_object", status="VERIFIED", basis="pinned target listing direct MOV.W indexed read at 0x5C93E plus literal pointer 0x10BAE and raw target payload", source_ids=[s_90203], pointer_register="R4", pointer_value=0x10BAE, address_space="file_offset")
    selector = graph.add_node(
        "runtime_query_source",
        [image_sha, s_90203, "FFFF84AE"],
        image_node=image_node,
        reader_node=reader_10bae,
        query_register_role="R0 index",
        query_expression="U8[FFFF84AE]",
        source_cell="FFFF84AE",
        producer_summary="sub_20DCE copies U8[FFFF84B0] to U8[FFFF84AE] at 0x20EC4; prior value is copied to FFFF84B2 at 0x20EB0",
        valid_index_range=[0,7],
        physical_domain="UNRESOLVED",
        status="PARTIAL",
        reason_code="TARGET_SELECTOR_COPY_AND_RANGE_PROVEN_LABEL_AND_PHYSICAL_DOMAIN_UNRESOLVED",
        source_report="EVIDENCE/EL19A_WO90203_TRACE_V1.md",
        source_git_blob_sha1="a6e7a0cacf140fcaa429ef8263e7a9a0dca4c069",
    )
    graph.add_edge(reader_10bae, selector, "uses_runtime_index_source", status="PARTIAL", basis="closed target direct-reader trace ties index arithmetic to exact RAM byte and one-hop snapshot copy", source_ids=[s_90203])
    gates = graph.add_node(
        "selector_or_branch_gate",
        [image_sha, s_90203, "sub_5C91A:ROM:0x87C8:bit7"],
        image_node=image_node,
        reader_node=reader_10bae,
        object_node=object_10bae,
        gate_description="ROM[0x87C8].bit7 is clear (target byte 0x00), selecting the 0x10BAE read path; alternate selector writers are separately gated by ROM[0x8CD3].bit7",
        branch_pc=0x5C92C,
        predicate_value_resolved=True,
        status="VERIFIED",
        reason_code="TARGET_ROM_GATE_BYTE_AND_BRANCH_PATH_RECORDED",
        source_report="EVIDENCE/EL19A_WO90203_TRACE_V1.md",
        source_git_blob_sha1="a6e7a0cacf140fcaa429ef8263e7a9a0dca4c069",
    )
    graph.add_edge(reader_10bae, gates, "selected_by_gate", status="VERIFIED", basis="closed target trace resolves ROM[0x87C8]=0x00 and target branch path", source_ids=[s_90203])
    result = graph.add_node(
        "result_or_first_consumer",
        [image_sha, s_90203, "0x5C96C", "FFFF287E"],
        image_node=image_node,
        reader_node=reader_10bae,
        object_node=object_10bae,
        consumer_description="Q15-style multiply and saturating shift stores U16[FFFF287E]; threshold/status logic compares the result with U16[FFFF85AC] and a ROM/query-derived bound, then updates FFFF3515.bit0 / FFFF34B6.bit7",
        consumer_kind="FIRST_MEANINGFUL_STATE_CONSUMER",
        result_store="FFFF287E",
        arithmetic="min(0xFFFF, (table_word * U16[FFFF8510]) >> 15)",
        final_actuator_effect_proven=False,
        status="PARTIAL",
        reason_code="ARITHMETIC_AND_STATUS_CONSUMERS_TRACED_TERMINAL_FLAG_MEANINGS_UNRESOLVED",
        source_report="EVIDENCE/EL19A_WO90203_TRACE_V1.md",
        source_git_blob_sha1="a6e7a0cacf140fcaa429ef8263e7a9a0dca4c069",
    )
    graph.add_edge(reader_10bae, result, "result_flows_to_consumer", status="PARTIAL", basis="closed target arithmetic and bounded threshold/status consumer trace", source_ids=[s_90203])

    # WO90280: packed parent span and two separately addressed four-byte vectors.
    s_90280 = "wo90280_direct_packed_subranges_f316"
    parent = graph.add_node(
        "calibration_object_candidate",
        [image_sha, s_90280, "0x0F316", 8, "packed-parent"],
        image_node=image_node,
        decoded_rom_sha256=image_sha,
        source_id=s_90280,
        source_class="reused_closed_target_reader_audit",
        discovery_class="PACKED_STATIC_DATA_PARENT",
        candidate_id="WO90280:dword_F310:0x0F316:8B",
        address_space="file_offset",
        address=0x0F316,
        address_hex="0x0F316",
        end_exclusive=0x0F31E,
        end_exclusive_hex="0x0F31E",
        extent_bytes=8,
        extent_status="TARGET_LISTING_PACKED_PARENT_SPAN_PROVEN",
        element_type="packed_static_data",
        dimensions="8-byte parent span",
        physical_semantics="UNRESOLVED",
        is_target_proof=True,
        source_report="EVIDENCE/EL19A_CORPUS_RESIDUAL_21_DISPOSITION_V1.md",
        source_git_blob_sha1="fa76559c624d651317e19f60ed6fe6ae4d4317a6",
        target_rom_sha256=image_sha,
    )
    object_nodes.append(parent)
    for ordinal, (base, label) in enumerate(((0x0F316,"low_subvector"),(0x0F31A,"high_subvector"))):
        child = graph.add_node(
            "calibration_object_candidate",
            [image_sha, s_90280, label, base, 4],
            image_node=image_node,
            decoded_rom_sha256=image_sha,
            source_id=s_90280,
            source_class="reused_closed_target_reader_audit",
            discovery_class="DIRECT_INDEXED_PACKED_SUBVECTOR",
            candidate_id=f"WO90280:{label}:{base:05X}:4B",
            address_space="file_offset",
            address=base,
            address_hex=hex_address(base),
            end_exclusive=base+4,
            end_exclusive_hex=hex_address(base+4),
            extent_bytes=4,
            extent_status="TARGET_DIRECT_READER_SUBRANGE_PROVEN",
            element_width_bytes=1,
            element_type="uint8",
            dimensions="4x1",
            physical_semantics="UNRESOLVED",
            target_read_instruction_observed=True,
            is_target_proof=True,
            packed_parent_address=0x0F316,
            source_report="EVIDENCE/EL19A_CORPUS_RESIDUAL_21_DISPOSITION_V1.md",
            source_git_blob_sha1="fa76559c624d651317e19f60ed6fe6ae4d4317a6",
        )
        object_nodes.append(child)
        graph.add_edge(parent, child, "contains_packed_subrange", status="VERIFIED", basis="WO90280 bounded target listing span and separate reader base pointers", source_ids=[s_90280], subrange_start=base, subrange_end_exclusive=base+4, identity_asserted=False)
        reader_pc = 0x45C02 if ordinal == 0 else 0x45C1A
        pointer_pc = 0x45BFC if ordinal == 0 else 0x45C14
        reader = graph.add_node(
            "direct_reader_observation",
            [image_sha, s_90280, reader_pc],
            image_node=image_node,
            decoded_rom_sha256=image_sha,
            source_id=s_90280,
            observation_id=f"WO90280:reader:{reader_pc:05X}",
            discovery_class="DIRECT_INDEXED_DELAY_SLOT_READ",
            reader_pc=reader_pc,
            reader_pc_hex=hex_address(reader_pc),
            pointer_load_pc=pointer_pc,
            routine="packed dword_F310 branch-selected lookup",
            base_register="R4",
            base_value=base,
            base_register_origin=f"branch-selected base pointer at 0x{pointer_pc:05X}",
            index_register="R7",
            index_expression="bounded index 0..3 (upstream physical query unresolved)",
            index_range=[0,3],
            element_width_bytes=1,
            addressing_mode="indexed_delay_slot_load",
            delay_slot_of_pc=pointer_pc+4,
            branch_alternative=label,
            physical_semantics="UNRESOLVED",
            is_target_proof=True,
            source_report="EVIDENCE/EL19A_CORPUS_RESIDUAL_21_DISPOSITION_V1.md",
            source_git_blob_sha1="fa76559c624d651317e19f60ed6fe6ae4d4317a6",
        )
        reader_nodes.append(reader)
        graph.add_edge(reader, child, "reads_candidate_object", status="VERIFIED", basis="WO90280 exact branch-selected R4 base plus byte read in SH-2 delay slot", source_ids=[s_90280], pointer_register="R4", pointer_value=base, address_space="file_offset")
        index_node = graph.add_node(
            "index_or_selector_input",
            [image_sha, s_90280, reader_pc, "R7"],
            image_node=image_node,
            reader_node=reader,
            index_register="R7",
            index_range=[0,3],
            index_origin="upstream source not resolved in this bounded trace slice",
            status="PARTIAL",
            reason_code="INDEX_RANGE_AND_CLAMP_PROVEN_UPSTREAM_QUERY_UNRESOLVED",
            source_id=s_90280,
        )
        graph.add_edge(reader, index_node, "uses_index_or_selector", status="PARTIAL", basis="WO90280 target branch/index trace", source_ids=[s_90280])
        branch = graph.add_node(
            "branch_or_path_context",
            [image_sha, s_90280, reader_pc, label],
            image_node=image_node,
            reader_node=reader,
            path_alternative=label,
            pointer_load_pc=pointer_pc,
            condition_values_resolved=False,
            status="PARTIAL",
            reason_code="BRANCH_ALTERNATIVE_OBJECT_SELECTION_CONDITION_OPERANDS_NOT_FULLY_LINKED",
            source_id=s_90280,
        )
        graph.add_edge(reader, branch, "has_branch_alternative", status="PARTIAL", basis="WO90280 exact alternative pointer-load and delay-slot read PCs", source_ids=[s_90280])
        boundary = graph.add_node(
            "unresolved_reader_boundary",
            [image_sha, s_90280, reader_pc, "downstream_consumer_not_in_residual_audit"],
            image_node=image_node,
            reader_node=reader,
            reason_code="DOWNSTREAM_CONSUMER_NOT_TRACED_IN_RESIDUAL_AUDIT",
            detail="WO90280 closed at reader/candidate disposition; do not extend into active subsystem consumer work from this tool integration.",
            source_id=s_90280,
        )
        graph.add_edge(reader, boundary, "has_unresolved_consumer_boundary", status="UNRESOLVED", basis="WO90280 explicit bounded stop boundary", source_ids=[s_90280])
    return object_nodes, reader_nodes

def _matrix_context_rows(
    callsite_rows: list[dict[str, str]],
    axis_rows: list[dict[str, str]],
    *,
    expected_target_sha256: Optional[str] = None,
    expected_listing_sha256: Optional[str] = None,
) -> dict[tuple[int, int], dict[str, Any]]:
    """Join exact callsite and axis rows only within the pinned target image/LST.

    Numeric-address coincidence, source-only bank declarations, and rows with
    absent/mismatched target identity are not sufficient to create a context
    join.  The callsite row must separately match the Stage-1 CFG table+PC and
    the helper reader's R5/R6 pointers in the caller.
    """
    def identity_ok(row: Mapping[str, Any]) -> bool:
        if expected_target_sha256 and str(row.get("target_rom_sha256") or "").lower() != expected_target_sha256.lower():
            return False
        if expected_listing_sha256 and str(row.get("listing_sha256") or "").lower() != expected_listing_sha256.lower():
            return False
        return True

    domain_index: dict[tuple[int, int, int], list[dict[str, str]]] = defaultdict(list)
    for row in axis_rows:
        if not identity_ok(row):
            continue
        map_addr = parse_int(row.get("map_address"))
        call_pcs = _split_addresses(row.get("call_pc"))
        axis_addr = parse_int(row.get("axis_rom_address"))
        if map_addr is None or axis_addr is None:
            continue
        for pc in call_pcs:
            domain_index[(map_addr, pc, axis_addr)].append(row)
    result: dict[tuple[int, int], dict[str, Any]] = {}
    for row in callsite_rows:
        if not identity_ok(row):
            continue
        map_addr = parse_int(row.get("consumer_map"))
        pcs = _split_addresses(row.get("call_pc"))
        if map_addr is None:
            continue
        for pc in pcs:
            axes = []
            for role_col in ("axis1_pointer_R5_Y", "axis2_pointer_R6_X"):
                axis_addr = parse_int(row.get(role_col))
                if axis_addr is not None:
                    for domain in domain_index.get((map_addr, pc, axis_addr), []):
                        axes.append({"role": role_col, **domain})
            result[(map_addr, pc)] = {"callsite": row, "axis_domains": axes}
    return result


def _norm_query(value: Any) -> str:
    return re.sub(r"\s+", "", str(value or "")).lower()


def _attach_callsite_context(graph: Graph, reader: str, obj: str, context: Mapping[str, Any], source_id: str, image_node: str, call_pc: int) -> dict[str, int]:
    """Attach exact, source-attributed callsite/query/branch/consumer context."""
    call = context.get("callsite") or {}
    domains = list(context.get("axis_domains") or [])
    row_sources = [x.strip() for x in str(call.get("evidence_source_ids") or "").split(";") if x.strip()]
    context_sources = list(dict.fromkeys([source_id, *row_sources]))
    query_exprs = []
    for col in ("query1_R7", "query2_stack"):
        val = str(call.get(col) or "").strip()
        if val:
            query_exprs.append((col, val))
    counts = {
        "query_source_count": 0,
        "query_link_count": 0,
        "branch_link_count": 0,
        "consumer_link_count": 0,
        "unresolved_consumer_boundary_count": 0,
    }
    expected_axis_role = {
        "query1_R7": "axis1_pointer_R5_Y",
        "query2_stack": "axis2_pointer_R6_X",
    }
    for role, expression in query_exprs:
        matches = [
            d for d in domains
            if str(d.get("role") or "") == expected_axis_role[role]
            and _norm_query(d.get("query_ram")) == _norm_query(expression)
        ]
        domain_texts = [str(d.get("query_producer_or_domain") or "").strip() for d in matches if d.get("query_producer_or_domain")]
        domain_statuses = [str(d.get("status") or "") for d in matches]
        is_supported = bool(matches) and any("AXIS_DOMAIN_SUPPORTED" in status for status in domain_statuses)
        status = "VERIFIED" if is_supported else "PARTIAL" if matches else "UNRESOLVED"
        reason = (
            "EXACT_QUERY_RAM_AND_CALLSITE_DOMAIN_ROW" if is_supported else
            "EXACT_CALLSITE_QUERY_RAM_DOMAIN_NOT_FULLY_SUPPORTED" if matches else
            "QUERY_REGISTER_NO_EXACT_MATCHING_AXIS_DOMAIN_ROW"
        )
        supporting_source_ids = list(context_sources)
        for d in matches:
            supporting_source_ids.extend(x.strip() for x in str(d.get("evidence_source_ids") or "").split(";") if x.strip())
        normalized_expression = _norm_query(expression)
        if "ffff85a4" in normalized_expression:
            supporting_source_ids.append("wo90260_fff85a4_query_trace")
        if "ffff84ba" in normalized_expression:
            supporting_source_ids.append("wo90248_fff84ba_query_trace")
        if "ffff857a" in normalized_expression:
            supporting_source_ids.append("wo90259_fff857a_query_trace")
        if "ffff8494" in normalized_expression:
            supporting_source_ids.append("wo90261_fff8494_query_trace")
        supporting_source_ids = list(dict.fromkeys(supporting_source_ids))
        query = graph.add_node(
            "runtime_query_source",
            [reader, call_pc, role, expression, domain_texts, domain_statuses],
            image_node=image_node,
            reader_node=reader,
            object_node=obj,
            query_register_role=role,
            query_expression=expression,
            query_producer_or_domain=domain_texts or ["not linked by exact query RAM expression"],
            query_domain_statuses=domain_statuses,
            matched_axis_domains=[{
                "axis_rom_address": d.get("axis_rom_address"),
                "dimension": d.get("dimension"),
                "role": d.get("role"),
                "status": d.get("status"),
                "source_register_row": d.get("source_register_row"),
                "source_map_class": d.get("source_map_class"),
            } for d in matches],
            physical_domain_status="SUPPORTED_BY_REUSED_TARGET_TRACE" if is_supported else "PARTIAL_OR_UNRESOLVED",
            reason_code=reason,
            is_physical_name_promoted=False,
            source_id=source_id,
            supporting_source_ids=supporting_source_ids,
            evidence_call_pc=call_pc,
        )
        graph.add_edge(
            reader, query, "uses_runtime_query_source", status=status,
            basis="exact target object + exact CFG call PC + effective R5/R6 axis pointer + exact query RAM expression joined to hash-pinned reused target callsite/domain rows; physical units not promoted",
            source_ids=supporting_source_ids, query_register_role=role,
        )
        counts["query_source_count"] += 1
        counts["query_link_count"] += 1

    gate_text = str(call.get("selector_or_gate") or "").strip()
    if gate_text:
        gate_sources = list(context_sources)
        for d in domains:
            gate_sources.extend(x.strip() for x in str(d.get("evidence_source_ids") or "").split(";") if x.strip())
        gate_sources = list(dict.fromkeys(gate_sources))
        gate = graph.add_node(
            "selector_or_branch_gate",
            [reader, call_pc, gate_text],
            image_node=image_node,
            reader_node=reader,
            object_node=obj,
            gate_description=gate_text,
            branch_pc=None,
            predicate_value_resolved=False,
            status="PARTIAL",
            reason_code="REUSED_CALLSITE_TRACE_BRANCH_SUMMARY; SEMANTIC_SELECTOR_MEANING_UNRESOLVED",
            source_id=source_id,
            supporting_source_ids=gate_sources,
        )
        graph.add_edge(reader, gate, "selected_or_gated_by", status="PARTIAL", basis="exact CFG reader table+call-PC match plus reused target branch/pointer-selection trace", source_ids=gate_sources)
        counts["branch_link_count"] += 1

    consumer_text = str(call.get("first_result_or_sink") or "").strip()
    if consumer_text:
        no_consumer = bool(re.search(r"(?:^|\b)NONE FOUND\b|no arithmetic consumer is established|no first consumer", consumer_text, re.I))
        if no_consumer:
            boundary = graph.add_node(
                "unresolved_reader_boundary",
                [reader, call_pc, "first_consumer_not_found_in_bounded_trace"],
                image_node=image_node,
                reader_node=reader,
                object_node=obj,
                reason_code="NO_FIRST_CONSUMER_FOUND_IN_REUSED_BOUNDED_TRACE",
                detail=consumer_text,
                status="UNRESOLVED",
                source_id=source_id,
                supporting_source_ids=context_sources,
            )
            graph.add_edge(reader, boundary, "has_unresolved_consumer_boundary", status="UNRESOLVED", basis="reused target trace explicitly reports no consumer in its bounded window", source_ids=context_sources)
            counts["unresolved_consumer_boundary_count"] += 1
        else:
            consumer_sources = list(context_sources)
            consumer = graph.add_node(
                "result_or_first_consumer",
                [reader, call_pc, consumer_text],
                image_node=image_node,
                reader_node=reader,
                object_node=obj,
                consumer_description=consumer_text,
                consumer_kind="REPORTED_FIRST_RESULT_OR_SINK",
                final_actuator_effect_proven=False,
                status="PARTIAL",
                reason_code="REUSED_CALLSITE_MATRIX_STOP_BOUNDARY; PHYSICAL/ACTUATOR CONSEQUENCE NOT CLAIMED",
                source_id=source_id,
                supporting_source_ids=consumer_sources,
            )
            graph.add_edge(reader, consumer, "result_flows_to_consumer", status="PARTIAL", basis="exact CFG reader table+call-PC match plus reused target result/first-consumer trace", source_ids=consumer_sources)
            counts["consumer_link_count"] += 1
    return counts


def _add_inventory_tables(
    graph: Graph,
    *, image: Mapping[str, Any],
    layout: Mapping[str, Any],
    tables: list[dict[str, Any]],
    source_id: str,
) -> tuple[list[str], dict[int, list[str]]]:
    image_sha = str(image["decoded_rom_sha256"])
    image_node = str(image["node_id"])
    object_ids: list[str] = []
    address_to_objects: dict[int, list[str]] = defaultdict(list)
    for table in tables:
        base = parse_int(table.get("address"))
        if base is None:
            continue
        width = 1 if str(table.get("element_type", "")).lower() in ("uint8", "ubyte", "sbyte", "int8") else 2 if str(table.get("element_type", "")).lower() in ("uint16", "sword", "uword", "int16", "s16") else None
        span = parse_int(table.get("extent_bytes"))
        if span is None:
            end_exclusive = parse_int(table.get("end_exclusive"))
            span = end_exclusive - base if end_exclusive is not None and end_exclusive >= base else None
        obj = _make_object(
            graph, image_node, image_sha, layout,
            source_id=source_id,
            source_class="mr20_helper_table_catalogue",
            discovery_class="HELPER_LOOKUP_CANDIDATE",
            address=base,
            address_space="rom_ea_candidate",
            candidate_id=f"rom-inventory:{base:05X}:{table.get('element_type')}:{table.get('dim1')}x{table.get('dim2')}",
            element_width=width,
            element_type=table.get("element_type"),
            dimensions=f"{table.get('dim1')}x{table.get('dim2')}",
            payload_sha=table.get("payload_sha256"),
            extent_bytes=span,
            extent_status="HELPER_SCAN_TABLE_SPAN" if span else "NOT_PROVEN",
            is_target_proof=True,
            extra={
                "helper_kind": table.get("helper_kind"),
                "call_pcs": table.get("call_pcs", []),
                "axis1_addresses": table.get("axis1_addresses", []),
                "axis2_addresses": table.get("axis2_addresses", []),
                "nontrivial": table.get("nontrivial"),
                "call_argument_capture": "NOT_INCLUDED_IN_ROM_INVENTORY_TABLE_SUMMARY",
            },
        )
        object_ids.append(obj)
        address_to_objects[base].append(obj)
        for role in ("axis1", "axis2"):
            ptrs = table.get(f"{role}_addresses") or []
            for ptr_raw in ptrs:
                ptr = parse_int(ptr_raw)
                if ptr is None:
                    continue
                axis_id = graph.add_node(
                    "axis_reference",
                    [image_sha, "rom_ea_candidate", ptr, role],
                    image_node=image_node,
                    decoded_rom_sha256=image_sha,
                    address_space="rom_ea_candidate",
                    address=ptr,
                    address_hex=hex_address(ptr),
                    role=role,
                    extent_status="COUNT_OR_WIDTH_NOT_IN_INVENTORY_ROW",
                    is_target_proof=True,
                    source_id=source_id,
                )
                graph.add_edge(obj, axis_id, "uses_axis", status="PARTIAL", basis="helper table inventory axis address reference", source_ids=[source_id], role=role)
    return object_ids, address_to_objects


def _add_inventory_reader_sites(graph: Graph, image_node: str, image_sha: str, tables: list[dict[str, Any]], address_to_objects: Mapping[int, list[str]], source_id: str) -> list[str]:
    readers: list[str] = []
    for table in tables:
        base = parse_int(table.get("address"))
        if base is None:
            continue
        for pc in _split_addresses(table.get("call_pcs")):
            reader = graph.add_node(
                "helper_reader_site_summary",
                [image_sha, source_id, base, pc, table.get("helper_kind")],
                image_node=image_node,
                decoded_rom_sha256=image_sha,
                source_id=source_id,
                call_pc=pc,
                call_pc_hex=hex_address(pc),
                helper_kind=table.get("helper_kind"),
                argument_capture_status="NOT_AVAILABLE_IN_TABLE_SUMMARY",
                query_source_status="UNRESOLVED",
                branch_path_status="NOT_AVAILABLE",
                consumer_status="NOT_AVAILABLE",
            )
            readers.append(reader)
            for obj in address_to_objects.get(base, []):
                graph.add_edge(reader, obj, "references_helper_table_candidate", status="VERIFIED", basis="inventory table row exact base and call_pc", source_ids=[source_id])
    return readers


def _exact_crossrom_edges(graph: Graph) -> list[dict[str, Any]]:
    buckets: dict[tuple[Any, ...], list[str]] = defaultdict(list)
    for node_id, node in graph.nodes.items():
        if node.get("node_type") != "calibration_object_candidate":
            continue
        sha = node.get("payload_sha256")
        extent = node.get("extent_bytes")
        shape = node.get("dimensions")
        elem = node.get("element_type")
        if sha and extent is not None and shape and elem:
            buckets[(sha, extent, shape, elem)].append(node_id)
    matches = []
    for key, ids in buckets.items():
        image_ids = {graph.nodes[n].get("decoded_rom_sha256") for n in ids}
        if len(image_ids) < 2:
            continue
        for i, left in enumerate(sorted(ids)):
            for right in sorted(ids)[i + 1:]:
                lnode, rnode = graph.nodes[left], graph.nodes[right]
                if lnode.get("decoded_rom_sha256") == rnode.get("decoded_rom_sha256"):
                    continue
                edge_id = graph.add_edge(
                    left, right, "cross_rom_exact_payload_geometry_match",
                    status="VERIFIED", basis="exact payload SHA-256 + extent + geometry + storage type across distinct decoded images",
                    source_ids=[str(lnode.get("source_id")), str(rnode.get("source_id"))],
                    semantic_equivalence_asserted=False,
                    physical_semantics_transferred=False,
                )
                matches.append({"edge_id": edge_id, "left": left, "right": right, "payload_sha256": key[0], "extent_bytes": key[1], "dimensions": key[2], "element_type": key[3]})
    return matches


def _same_start_relations(graph: Graph) -> int:
    by_image_space_address: dict[tuple[str, str, int], list[str]] = defaultdict(list)
    for node_id, node in graph.nodes.items():
        if node.get("node_type") != "calibration_object_candidate":
            continue
        addr = parse_int(node.get("address"))
        if addr is not None:
            by_image_space_address[(str(node.get("decoded_rom_sha256")), str(node.get("address_space")), addr)].append(node_id)
    total = 0
    for key, ids in by_image_space_address.items():
        if len(ids) < 2:
            continue
        for i, left in enumerate(sorted(ids)):
            for right in sorted(ids)[i + 1:]:
                graph.add_edge(
                    left, right, "same_start_distinct_evidence_records",
                    status="PARTIAL", basis="same-image same-address-space same-start only; object identity not asserted",
                    source_ids=sorted({str(graph.nodes[left].get("source_id")), str(graph.nodes[right].get("source_id"))}),
                    identity_asserted=False,
                )
                total += 1
    return total



def _overlap_relations(graph: Graph) -> int:
    by_image_space: dict[tuple[str, str], list[tuple[int, int, str]]] = defaultdict(list)
    for node_id, node in graph.nodes.items():
        if node.get("node_type") != "calibration_object_candidate":
            continue
        start = parse_int(node.get("address"))
        end = parse_int(node.get("end_exclusive"))
        image = str(node.get("decoded_rom_sha256") or "")
        space = str(node.get("address_space") or "")
        if start is not None and end is not None and end > start and image and space:
            by_image_space[(image, space)].append((start, end, node_id))
    count = 0
    for (image, space), rows in by_image_space.items():
        rows.sort()
        active: list[tuple[int, int, str]] = []
        for start, end, node_id in rows:
            active = [r for r in active if r[1] > start]
            for other_start, other_end, other_id in active:
                overlap_start, overlap_end = max(start, other_start), min(end, other_end)
                if overlap_start >= overlap_end:
                    continue
                graph.add_edge(
                    node_id, other_id, "overlaps_candidate_span",
                    status="VERIFIED", basis="same decoded image + same address namespace + independently bounded extents",
                    source_ids=sorted({str(graph.nodes[node_id].get("source_id")), str(graph.nodes[other_id].get("source_id"))}),
                    overlap_start=overlap_start, overlap_end_exclusive=overlap_end,
                    overlap_bytes=overlap_end-overlap_start, identity_asserted=False,
                )
                count += 1
            active.append((start, end, node_id))
    return count

def validate_graph(graph: Graph) -> dict[str, Any]:
    errors = []
    for edge in graph.edges.values():
        if edge["source"] not in graph.nodes or edge["target"] not in graph.nodes:
            errors.append(f"dangling edge {edge['edge_id']}")
        if edge["status"] not in STATUSES:
            errors.append(f"invalid edge status {edge['edge_id']}")
        if edge["status"] == "UNRESOLVED" and not edge.get("basis"):
            errors.append(f"unresolved edge lacks reason/basis {edge['edge_id']}")
        if edge["relationship"] == "reads_candidate_object":
            left, right = graph.nodes[edge["source"]], graph.nodes[edge["target"]]
            if left.get("decoded_rom_sha256") != right.get("decoded_rom_sha256"):
                errors.append(f"cross-image reader-object link {edge['edge_id']}")
            if left.get("address_space") and right.get("address_space") and left.get("address_space") != right.get("address_space"):
                errors.append(f"cross-address-space reader-object link {edge['edge_id']}")
        if edge["relationship"] == "cross_rom_exact_payload_geometry_match":
            left, right = graph.nodes[edge["source"]], graph.nodes[edge["target"]]
            identity_fields = ("payload_sha256", "extent_bytes", "dimensions", "element_type")
            if left.get("decoded_rom_sha256") == right.get("decoded_rom_sha256"):
                errors.append(f"cross-ROM edge does not cross images {edge['edge_id']}")
            if any(left.get(field) in (None, "") or left.get(field) != right.get(field) for field in identity_fields):
                errors.append(f"cross-ROM edge lacks exact payload/extent/geometry/storage identity {edge['edge_id']}")
            if edge.get("semantic_equivalence_asserted") is not False or edge.get("physical_semantics_transferred") is not False:
                errors.append(f"cross-ROM edge makes semantic transfer claim {edge['edge_id']}")
        if edge["relationship"] == "same_start_distinct_evidence_records":
            left, right = graph.nodes[edge["source"]], graph.nodes[edge["target"]]
            if left.get("decoded_rom_sha256") != right.get("decoded_rom_sha256"):
                errors.append(f"same-start relation crosses images {edge['edge_id']}")
            same_address = parse_int(left.get("address")) is not None and parse_int(left.get("address")) == parse_int(right.get("address"))
            source_catalogue_join = str(edge.get("basis", "")).startswith("Stage-2 unified address index exact decoded image address join")
            if not same_address or (not source_catalogue_join and left.get("address_space") != right.get("address_space")):
                errors.append(f"same-start relation lacks its declared exact address proof {edge['edge_id']}")
            if edge.get("identity_asserted") is not False:
                errors.append(f"same-start relation asserts identity {edge['edge_id']}")
        if edge["relationship"] == "overlaps_candidate_span":
            left, right = graph.nodes[edge["source"]], graph.nodes[edge["target"]]
            ls, le = parse_int(left.get("address")), parse_int(left.get("end_exclusive"))
            rs, re_ = parse_int(right.get("address")), parse_int(right.get("end_exclusive"))
            if left.get("decoded_rom_sha256") != right.get("decoded_rom_sha256") or left.get("address_space") != right.get("address_space"):
                errors.append(f"overlap relation crosses image or address space {edge['edge_id']}")
            if None in (ls, le, rs, re_) or max(ls, rs) >= min(le, re_):
                errors.append(f"overlap relation lacks bounded overlapping spans {edge['edge_id']}")
            if edge.get("identity_asserted") is not False:
                errors.append(f"overlap relation asserts identity {edge['edge_id']}")
        if edge["relationship"] == "donor_symbol_address_candidate":
            if edge.get("is_target_proof") is not False or edge.get("semantic_or_scale_transfer") is not False:
                errors.append(f"donor symbol relation transfers target semantics {edge['edge_id']}")
    for node in graph.nodes.values():
        if node["node_type"].startswith("donor_") and node.get("is_target_proof"):
            errors.append(f"donor node promoted to target proof {node['node_id']}")
    if errors:
        raise ValueError("context graph validation failed: " + "; ".join(errors[:20]))
    return {"valid": True, "node_count": len(graph.nodes), "edge_count": len(graph.edges), "errors": 0}


def _write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8", newline="\n")


def _write_jsonl(path: Path, rows: Iterable[Mapping[str, Any]]) -> None:
    path.write_text("".join(canonical_json(row) + "\n" for row in rows), encoding="utf-8", newline="\n")


def _write_tsv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, delimiter="\t", extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: "" if row.get(k) is None else row.get(k) for k in fieldnames})


def _add_inherited_xml_metadata_leads(
    graph: Graph,
    leads_path: Optional[str],
    source_by_id: dict[str, Any],
) -> dict[str, Any]:
    """Preserve inherited Nissan XML metadata as donor-only leads.

    The Stage-2 corpus provides extracted metadata for an inherited A2L base
    member, not the raw XML bytes or an image-paired RomRaider definition. This
    provider deliberately creates source-local metadata nodes only: it does not
    create calibration-object joins, COMPU_METHOD bodies, or target symbols.
    """
    if not leads_path or not Path(leads_path).exists():
        return {
            "status": "NOT_PROVIDED",
            "lead_record_count": 0,
            "distinct_base_member_count": 0,
            "inherited_table_metadata_count": 0,
            "inherited_axis_metadata_count": 0,
            "base_scaling_tag_count_metadata_only": 0,
            "storageaddress_table_count": 0,
            "target_address_joins": 0,
            "is_target_proof": False,
        }

    leads = read_json(leads_path) or []
    if not isinstance(leads, list):
        raise ValueError("inherited XML metadata lead input must be a JSON list")
    lead_file = file_hash(leads_path)
    aggregate_source_id = f"donor_xml_metadata_lead_index:{lead_file['sha256'][:16]}"
    source_by_id[aggregate_source_id] = {
        **lead_file,
        "class": "donor_xml_metadata_lead_index",
        "evidence_class": "DONOR_XML_METADATA_LEAD_ONLY",
        "is_target_proof": False,
        "target_address_join_eligible": False,
    }
    aggregate_node = graph.add_node(
        "donor_xml_metadata_lead_index",
        [lead_file["sha256"]],
        source_id=aggregate_source_id,
        source_path=lead_file["path"],
        source_sha256=lead_file["sha256"],
        byte_length=lead_file["bytes"],
        lead_record_count=len(leads),
        evidence_class="DONOR_XML_METADATA_LEAD_ONLY",
        is_target_proof=False,
        target_address_join_eligible=False,
    )

    base_sources: dict[str, str] = {}
    base_tables_added: set[tuple[str, int]] = set()
    child_member_nodes: list[str] = []
    axis_count = 0
    scaling_tag_count = 0
    storageaddress_count = 0
    for lead_idx, lead in enumerate(leads):
        if not isinstance(lead, Mapping):
            continue
        evidence_class = str(lead.get("evidence_class") or "DONOR_XML_METADATA_LEAD_ONLY")
        if evidence_class != "DONOR_XML_METADATA_LEAD_ONLY":
            # Do not silently widen this narrow importer to general XML inputs.
            continue
        member_sha = str(lead.get("member_sha256") or "")
        child_identity = [lead.get("archive"), lead.get("member"), member_sha]
        child_source_id = f"donor_xml_child_metadata_lead:{digest_json(child_identity)[:16]}"
        child_node = graph.add_node(
            "donor_xml_child_metadata_lead",
            child_identity,
            source_id=child_source_id,
            archive_path=lead.get("archive"),
            child_member=lead.get("member"),
            child_member_sha256=member_sha or None,
            rom_code=lead.get("rom_code"),
            child_root_attributes=lead.get("root_attributes") or {},
            declared_base_reference=lead.get("base_reference"),
            base_reference_candidates=lead.get("base_reference_candidates") or [],
            child_table_count=parse_int(lead.get("table_count")) or 0,
            archive_bytes_available=False,
            member_bytes_available=False,
            pairing_status="UNPAIRED_TO_STAGE4_IMAGES",
            evidence_class=evidence_class,
            is_target_proof=False,
            target_address_join_eligible=False,
        )
        child_member_nodes.append(child_node)
        graph.add_edge(
            aggregate_node, child_node, "indexes_donor_xml_child_metadata_lead",
            status="VERIFIED",
            basis="source-attributed Stage-2 donor XML metadata lead record",
            source_ids=[aggregate_source_id],
            semantic_transfer=False,
        )

        for base_meta in lead.get("base_reference_metadata") or []:
            base_sha = str(base_meta.get("sha256") or "")
            if not base_sha:
                continue
            base_node = base_sources.get(base_sha)
            if base_node is None:
                base_source_id = f"donor_xml_inherited_base_metadata:{base_sha[:16]}"
                source_by_id[base_source_id] = {
                    "path": f"{lead.get('archive')}::{base_meta.get('member')}",
                    "class": "inherited_base_xml_metadata_only",
                    "sha256": base_sha,
                    "byte_length": base_meta.get("byte_length"),
                    "member_bytes_available": False,
                    "archive_bytes_available": False,
                    "evidence_class": "INHERITED_BASE_XML_METADATA_LEAD_ONLY",
                    "is_target_proof": False,
                    "target_address_join_eligible": False,
                }
                base_node = graph.add_node(
                    "donor_xml_inherited_base_metadata_source",
                    [base_sha],
                    source_id=base_source_id,
                    base_member=base_meta.get("member"),
                    base_member_sha256=base_sha,
                    base_member_byte_length=parse_int(base_meta.get("byte_length")),
                    root_tag=base_meta.get("root_tag"),
                    root_attributes=base_meta.get("root_attributes") or {},
                    element_tag_counts=base_meta.get("element_tag_counts") or {},
                    table_metadata_count=parse_int(base_meta.get("table_count")) or 0,
                    scaling_tag_count=parse_int((base_meta.get("element_tag_counts") or {}).get("scaling")) or 0,
                    tables_with_storageaddress=parse_int(base_meta.get("storageaddress_table_count")) or 0,
                    raw_base_member_bytes_available=False,
                    compu_method_bodies_available=False,
                    address_namespace="NOT_ESTABLISHED",
                    pairing_status="UNPAIRED_TO_STAGE4_IMAGES",
                    evidence_class="INHERITED_BASE_XML_METADATA_LEAD_ONLY",
                    is_target_proof=False,
                    target_address_join_eligible=False,
                )
                base_sources[base_sha] = base_node
                graph.add_edge(
                    aggregate_node, base_node, "indexes_inherited_base_xml_metadata",
                    status="PARTIAL",
                    basis="hash-pinned base-member identity with extracted metadata summary; raw archive member bytes not ingested",
                    source_ids=[aggregate_source_id],
                    no_address_join=True,
                )
                scaling_tag_count += parse_int((base_meta.get("element_tag_counts") or {}).get("scaling")) or 0
                storageaddress_count += parse_int(base_meta.get("storageaddress_table_count")) or 0

                for table_idx, table in enumerate(base_meta.get("tables") or []):
                    if not isinstance(table, Mapping):
                        continue
                    table_identity = (base_sha, table_idx)
                    if table_identity in base_tables_added:
                        continue
                    base_tables_added.add(table_identity)
                    storageaddress = parse_int(table.get("address"))
                    has_storage = bool(table.get("has_storageaddress")) and storageaddress is not None
                    table_node = graph.add_node(
                        "donor_xml_inherited_table_metadata_lead",
                        [base_sha, table_idx],
                        source_id=f"donor_xml_inherited_base_metadata:{base_sha[:16]}",
                        base_member_sha256=base_sha,
                        table_index=table_idx,
                        name=table.get("name"),
                        category=table.get("category"),
                        table_type=table.get("type"),
                        storage_type=table.get("storage_type"),
                        size_x=parse_int(table.get("size_x")),
                        size_y=parse_int(table.get("size_y")),
                        storageaddress=storageaddress if has_storage else None,
                        storageaddress_present=has_storage,
                        scaling_reference=table.get("scaling") or None,
                        scaling_body_available=False,
                        unit=table.get("unit") or None,
                        axis_children=table.get("axis_children") or [],
                        raw_attributes=table.get("raw_attributes") or {},
                        evidence_class="INHERITED_BASE_XML_METADATA_LEAD_ONLY",
                        pairing_status="UNPAIRED_TO_STAGE4_IMAGES",
                        is_target_proof=False,
                        target_address_join_eligible=False,
                        semantic_or_scale_transfer=False,
                    )
                    graph.add_edge(
                        base_node, table_node, "declares_inherited_xml_table_metadata",
                        status="VERIFIED",
                        basis="table record extracted from hash-identified inherited base XML metadata index; not parsed from raw member bytes in this run",
                        source_ids=[aggregate_source_id],
                        target_join_performed=False,
                    )
                    for axis_idx, axis in enumerate(table.get("axis_children") or []):
                        axis_node = graph.add_node(
                            "donor_xml_inherited_axis_metadata_lead",
                            [base_sha, table_idx, axis_idx, axis],
                            source_id=f"donor_xml_inherited_base_metadata:{base_sha[:16]}",
                            base_member_sha256=base_sha,
                            table_index=table_idx,
                            axis_index=axis_idx,
                            name=axis.get("name"),
                            axis_type=axis.get("type"),
                            address=parse_int(axis.get("address")),
                            address_present=parse_int(axis.get("address")) is not None,
                            address_namespace="DONOR_A2L_METADATA_UNPAIRED",
                            evidence_class="INHERITED_BASE_XML_METADATA_LEAD_ONLY",
                            pairing_status="UNPAIRED_TO_STAGE4_IMAGES",
                            is_target_proof=False,
                            target_address_join_eligible=False,
                        )
                        graph.add_edge(
                            table_node, axis_node, "has_inherited_xml_axis_metadata",
                            status="VERIFIED",
                            basis="nested axis descriptor retained in inherited base XML metadata lead",
                            source_ids=[aggregate_source_id],
                        )
                        axis_count += 1

            graph.add_edge(
                child_node, base_node, "references_inherited_base_xml_metadata",
                status="VERIFIED",
                basis="child root base reference names the A2L member; exact base member SHA-256 accompanies extracted metadata",
                source_ids=[aggregate_source_id],
                target_join_performed=False,
            )

    # This importer intentionally makes no relationship to any Stage-4 ROM image.
    summary = {
        "status": "DONOR_XML_METADATA_LEAD_ONLY",
        "lead_index_path": lead_file["path"],
        "lead_index_sha256": lead_file["sha256"],
        "lead_record_count": len(child_member_nodes),
        "distinct_base_member_count": len(base_sources),
        "inherited_table_metadata_count": len(base_tables_added),
        "inherited_axis_metadata_count": axis_count,
        "base_scaling_tag_count_metadata_only": scaling_tag_count,
        "storageaddress_table_count": storageaddress_count,
        "target_address_joins": 0,
        "target_symbol_joins": 0,
        "raw_xml_member_bytes_ingested": False,
        "compu_method_bodies_ingested": False,
        "is_target_proof": False,
    }
    return summary


def build_from_inputs(args: argparse.Namespace) -> tuple[Graph, dict[str, Any]]:
    layout_doc = read_json(args.layout_evidence) or {}
    cfg_catalogue = read_json(args.el19a_cfg_catalogue) or {}
    cfg_scan = read_json(args.el19a_cfg_scan) or {}
    baseline_catalogue = read_json(args.el19a_baseline_catalogue) or {}
    q_catalogue = read_json(args.qashqai_catalogue) or {}
    q_direct = read_json(args.qashqai_direct) or {}
    inventory = read_json(args.rom_inventory) or {}
    audit = read_json(args.el19a_audit_json) or {}
    callsite_rows = read_tsv(args.lookup_callsite_matrix)
    axis_domain_rows = read_tsv(args.axis_domain_matrix)
    call_contexts = _matrix_context_rows(
        callsite_rows, axis_domain_rows,
        expected_target_sha256="bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a",
        expected_listing_sha256="148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
    )

    input_paths = [
        args.layout_evidence, args.el19a_cfg_catalogue, args.el19a_cfg_scan,
        args.el19a_baseline_catalogue, args.qashqai_catalogue, args.qashqai_direct,
        args.rom_inventory, args.el19a_audit_json, args.lookup_callsite_matrix,
        args.axis_domain_matrix, args.el19a_direct_objects, args.el19a_direct_paths,
        args.el19a_wo90203_report, args.el19a_wo90280_report,
        *(args.a2l or []), *(args.xml or []), args.xml_metadata_leads,
    ]
    inputs = [file_hash(p) for p in input_paths if p and Path(p).exists()]
    source_by_id = {
        "stage1_el19a_cfg": {"path": str(args.el19a_cfg_catalogue), "class": "target_helper_cfg", "artifact_id": args.stage1_artifact_id, "artifact_run_id": args.stage1_artifact_run_id, "artifact_sha256": args.stage1_artifact_sha256},
        "stage2_mr20_crosswalk": {"path": str(args.qashqai_catalogue), "class": "target_direct_reader_and_helper_scan", "artifact_id": args.stage2_artifact_id, "artifact_run_id": args.stage2_artifact_run_id, "artifact_sha256": args.stage2_artifact_sha256},
        "stage3_per_rom_layout": {"path": str(args.layout_evidence), "class": "per_image_layout_and_address_map", "artifact_id": args.stage3_artifact_id, "artifact_run_id": args.stage3_artifact_run_id, "artifact_sha256": args.stage3_artifact_sha256},
        "stage4_derived_callsite_matrix": {"path": str(args.lookup_callsite_matrix), "class": "derived_exact_target_callsite_context", "sha256": next((x["sha256"] for x in inputs if x["path"] == str(args.lookup_callsite_matrix)), None), "derived_from": ["wo70079_map_consumer_trace", "wo70079_map_reader_query_register", "wo90232_existing_exact_callsite_row"]},
        "stage4_derived_axis_domain_matrix": {"path": str(args.axis_domain_matrix), "class": "derived_exact_target_axis_query_context", "sha256": next((x["sha256"] for x in inputs if x["path"] == str(args.axis_domain_matrix)), None), "derived_from": ["wo70079_map_reader_query_register", "wo70079_map_consumer_trace", "wo90232_existing_exact_axis_domain_row"]},
        "wo90232_callsite_context": {
            "evidence_class": "REUSED_TARGET_TRACE_SUMMARY",
            "documents": [
                {"path": "CONTROL/WO90232.md", "git_blob_sha1": "d61b8a650eb589f8952306bc52f1d2688c3a0502", "status_at_read": "IN_PROGRESS", "role": "active target caller/query/axis context; no edit or closure"},
                {"path": "CALIBRATIONS/EL19A_SH7058_tunable_v22_reader_source.json", "git_blob_sha1": "ecfc9b7087fa32e960e316689b440b63a6b3a075", "role": "published reader-source cross-check"},
                {"path": "CONTROL/WO90248.md", "git_blob_sha1": "cb4f5e82e5f13dea0c17be014377c0b1251646003", "role": "closed FFFF84BA source/filter/mirror trace"},
                {"path": "CONTROL/WO90260.md", "git_blob_sha1": "a6ce874b023d1e2217f970c6e27fb32fbebf7535", "role": "closed FFFF85CC/FFFF85A4 source/mirror reconciliation"},
            ],
            "target_rom_sha256": "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a",
            "listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
            "raw_instruction_redecode_in_stage4": False,
        },
    }
    if args.el19a_direct_objects and Path(args.el19a_direct_objects).exists():
        source_by_id["wo70090_direct_index_audit"] = {"path": str(args.el19a_direct_objects), "class": "reused_closed_target_direct_reader_audit", "sha256": next((x["sha256"] for x in inputs if x["path"] == str(args.el19a_direct_objects)), None)}
    if args.el19a_direct_paths and Path(args.el19a_direct_paths).exists():
        source_by_id["wo70090_direct_path_audit"] = {"path": str(args.el19a_direct_paths), "class": "reused_closed_target_direct_reader_audit", "sha256": next((x["sha256"] for x in inputs if x["path"] == str(args.el19a_direct_paths)), None)}
    source_by_id["wo90203_direct_index_10bae"] = {
        "path": "EVIDENCE/EL19A_WO90203_TRACE_V1.md",
        "class": "reused_closed_target_direct_reader_trace",
        "git_blob_sha1": "a6e7a0cacf140fcaa429ef8263e7a9a0dca4c069",
        "target_rom_sha256": "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a",
        "listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
    }
    source_by_id["wo90280_direct_packed_subranges_f316"] = {
        "path": "EVIDENCE/EL19A_CORPUS_RESIDUAL_21_DISPOSITION_V1.md",
        "class": "reused_closed_target_direct_reader_audit",
        "git_blob_sha1": "fa76559c624d651317e19f60ed6fe6ae4d4317a6",
        "target_rom_sha256": "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a",
        "listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
    }
    source_by_id["wo90248_fff84ba_query_trace"] = {
        "path": "CONTROL/WO90248.md",
        "class": "reused_closed_target_query_source_trace",
        "git_blob_sha1": "cb4f5e82e5f13dea0c17be014377c0b1251646003",
        "target_rom_sha256": "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a",
        "listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "status": "CLOSED_REUSED_WITHIN_EXACT_TARGET_IDENTITY",
    }
    source_by_id["wo90260_fff85a4_query_trace"] = {
        "path": "CONTROL/WO90260.md",
        "class": "reused_closed_target_query_source_trace",
        "git_blob_sha1": "a6ce874b023d1e2217f970c6e27fb32fbebf7535",
        "target_rom_sha256": "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a",
        "listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "status": "CLOSED_REUSED_WITHIN_EXACT_TARGET_IDENTITY",
    }
    source_by_id["wo70079_map_consumer_trace"] = {
        "path": "EVIDENCE/EL19A_TARGETED_MAP_CONSUMERS/map_consumer_trace_v1.tsv",
        "class": "reused_closed_target_map_consumer_trace",
        "git_blob_sha1": "41e5a68e2391f990c5ac6ca6323b9c227121d58c",
        "target_rom_sha256": "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a",
        "listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "status": "CLOSED_REUSED_EXACT_OBJECT_AND_CALLSITE_ROWS",
        "row_ids": ["MCT-01", "MCT-02", "MCT-03", "MCT-04", "MCT-05", "MCT-06"],
    }
    source_by_id["wo70079_map_reader_query_register"] = {
        "path": "EVIDENCE/EL19A_AXIS_COMPLETION/map_reader_query_register_v1.tsv",
        "class": "reused_closed_target_map_axis_query_register",
        "git_blob_sha1": "1830cf391e0757a5686b7fe1185c7827dccfed57",
        "target_rom_sha256": "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a",
        "listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "status": "CLOSED_REUSED_180_ROW_REGISTER; PHYSICAL_DOMAINS_REMAIN_ROW_SPECIFIC",
    }
    source_by_id["wo90259_fff857a_query_trace"] = {
        "path": "EVIDENCE/EL19A_WO90259_FFFF857A_SOURCE_SCALE_V1.md",
        "class": "reused_closed_target_query_source_trace",
        "git_blob_sha1": "6c1db98355b2f0594a4719c0b2171dc6c53ed1c1",
        "target_rom_sha256": "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a",
        "listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "status": "CLOSED_REUSED_DERIVED_STATE_QUERY; PHYSICAL_DOMAIN_UNRESOLVED",
    }
    source_by_id["wo90261_fff8494_query_trace"] = {
        "path": "EVIDENCE/EL19A_WO90261_FFFF8496_FFFF8494_SOURCE_AUDIT_V1.md",
        "class": "reused_closed_target_query_source_trace",
        "git_blob_sha1": "e3c5fb923c6e8d17465a8a27bd168e701b5ba13b",
        "target_rom_sha256": "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a",
        "listing_sha256": "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
        "status": "CLOSED_REUSED_ROLLING_QUERY_SOURCE; PHYSICAL_UNITS_UNRESOLVED",
    }
    source_by_id["wo65212_v6_a2l_external_pairing"] = {
        "path": "CONTROL/WO65212.md",
        "class": "external_donor_a2l_pairing_reference",
        "git_blob_sha1": "cd0bada45e1279343afe4fbd8e0f4bd6d1ce3d70",
        "a2l_path": "EVIDENCE/64811000p2_m.a2l",
        "a2l_sha256": "6c1248fb0acf5e80a77ff470cf8e14cda97260b291a556f330967748a7b30a88",
        "paired_hex_path": "EVIDENCE/side project/64810223F121200000.hex",
        "paired_hex_sha256": "8cf39f78efc67f6ae162386454c121fcc6be4771fd624150ca7c2b4102679c0a",
        "pairing_status": "USER_CONFIRMED_EXTERNAL_V6_PAIR_ONLY",
        "stage4_target_pairing": "NONE",
        "raw_a2l_parsed_in_stage4": any(Path(path).name == "64811000p2_m.a2l" for path in (args.a2l or [])),
        "target_address_join_eligible": False,
        "is_target_proof": False,
    }
    graph = Graph()
    per_image: dict[str, dict[str, Any]] = {}
    image_nodes: dict[str, str] = {}
    object_nodes_by_image: dict[str, list[str]] = defaultdict(list)
    helper_readers_by_image: dict[str, list[str]] = defaultdict(list)
    object_address_index: dict[tuple[str, int], list[str]] = defaultdict(list)

    # Add one exact image and Stage-3 address-space record set per supported image.
    for image_label, image_layout in sorted(layout_doc.items()):
        src_identity = image_layout.get("source_identity") or {}
        decoded = image_layout.get("decoded_image") or {}
        image_sha = str(decoded.get("sha256") or src_identity.get("decoded_rom_sha256") or "")
        if not image_sha:
            continue
        proc = image_layout.get("processor_and_metadata") or {}
        image = {
            "label": image_label,
            "decoded_rom_sha256": image_sha,
            "decoded_size_bytes": parse_int(decoded.get("size_bytes")) or parse_int(src_identity.get("decoded_rom_size_bytes")),
            "cpu": proc.get("processor"),
            "fid": proc.get("fid"),
            "loader": proc.get("loader"),
        }
        image_node = graph.add_node(
            "decoded_rom_image",
            [image_sha],
            image_label=image_label,
            decoded_rom_sha256=image_sha,
            decoded_size_bytes=image["decoded_size_bytes"],
            cpu=image["cpu"],
            fid=image["fid"],
            loader=image["loader"],
            container_format=src_identity.get("container_format"),
            container_sha256=src_identity.get("container_sha256"),
            selected_member=src_identity.get("selected_member"),
            selected_member_sha256=src_identity.get("selected_member_sha256"),
            selected_member_bytes_equal_decoded=src_identity.get("selected_member_bytes_equal_decoded"),
            processor_identity_basis="embedded_processor_and_metadata",
        )
        image_nodes[image_label] = image_node
        image["node_id"] = image_node
        source_id = "stage3_per_rom_layout"
        for map_idx, map_record in enumerate(image_layout.get("address_maps") or []):
            map_id = graph.add_node(
                "address_space_mapping",
                [image_sha, map_idx, map_record],
                image_node=image_node,
                decoded_rom_sha256=image_sha,
                from_space=map_record.get("from_space"),
                to_space=map_record.get("to_space"),
                status=map_record.get("status"),
                global_mapping=bool(map_record.get("global_mapping")),
                basis=map_record.get("basis"),
                point_count=len(map_record.get("points") or []),
                source_id=source_id,
            )
            graph.add_edge(image_node, map_id, "has_address_space_mapping", status="VERIFIED" if map_record.get("status", "").startswith("IDENTITY_PROVEN") else "PARTIAL", basis=str(map_record.get("basis") or "stage3 address map record"), source_ids=[source_id])
        per_image[image_label] = {
            "image": image,
            "image_node": image_node,
            "layout": image_layout,
            "helper_candidate_count": 0,
            "helper_reader_count": 0,
            "direct_reader_candidate_count": 0,
            "direct_reader_observation_count": 0,
            "direct_reader_resolved_observation_count": 0,
            "direct_reader_unresolved_observation_count": 0,
            "direct_reader_unresolved_index_count": 0,
            "direct_reader_unsupported_transition_count": 0,
            "direct_reader_unknown_transition_count": 0,
            "direct_reader_boundary_count": 0,
            "direct_reader_non_rom_memory_event_count": 0,
            "direct_reader_outside_candidate_window_pointer_event_count": 0,
            "direct_reader_nonread_access_event_count": 0,
            "direct_reader_routine_candidate_count": 0,
            "direct_reader_routine_scanned_count": 0,
            "direct_reader_routine_omitted_by_budget": 0,
            "direct_reader_routine_failure_count": 0,
            "direct_reader_cfg_block_count": 0,
            "direct_reader_memory_access_event_count": 0,
            "direct_reader_merge_count": 0,
            "cfg_call_truncation_counts": {},
            "cfg_function_count": None,
            "cfg_function_status_counts": {},
            "cfg_termination_counts": {},
            "cfg_resolved_call_count": None,
            "cfg_unresolved_call_count": None,
            "callsite_context_source_row_count": None,
            "callsite_context_matched_reader_count": None,
            "callsite_context_unmatched_helper_reader_count": None,
            "callsite_context_status": "NOT_PROVIDED",
            "query_source_count": 0,
            "query_link_count": 0,
            "branch_link_count": 0,
            "consumer_link_count": 0,
            "audited_direct_object_count": 0,
            "audited_direct_path_count": 0,
            "cross_rom_match_count": 0,
            "direct_scan_status": str((image_layout.get("direct_reader_reference_evidence") or {}).get("status") or "NOT_REQUESTED"),
        }

    # EL19A: retain baseline 293/377 catalogue and the later 376/1074 CFG scan as separate populations.
    el = per_image.get("EL19A")
    if el:
        sha, image_node, layout = el["image"]["decoded_rom_sha256"], el["image_node"], el["layout"]
        baseline_obj_ids, baseline_index = _add_helper_catalogue(
            graph, image=el["image"], layout=layout, catalogue=baseline_catalogue,
            source_id="el19a_helper_baseline_v22_parent", source_class="target_helper_baseline",
        )
        cfg_obj_ids, cfg_index = _add_helper_catalogue(
            graph, image=el["image"], layout=layout, catalogue=cfg_catalogue,
            source_id="el19a_helper_cfg_scan", source_class="target_helper_scan",
        )
        el["helper_candidate_count"] = len(cfg_obj_ids)
        el["helper_baseline_candidate_count"] = len(baseline_obj_ids)
        calls = list(cfg_scan.get("calls") or [])
        reader_ids, readers_by_pc = _add_helper_readers(
            graph, image_node=image_node, image_sha=sha, layout=layout,
            calls=calls, address_to_objects=cfg_index,
            source_id="el19a_helper_cfg_scan", source_class="sh2_cfg_path_sensitive",
        )
        el["helper_reader_count"] = len(reader_ids)
        el["helper_baseline_reader_count"] = len(baseline_catalogue.get("observations") or [])
        truncation = Counter(str(row.get("cfg_truncation_status") or "NOT_REPORTED") for row in calls)
        el["cfg_call_truncation_counts"] = dict(sorted(truncation.items()))
        cfg_coverage = cfg_scan.get("cfg_coverage") or {}
        el["cfg_function_count"] = parse_int(cfg_coverage.get("function_count"))
        el["cfg_function_status_counts"] = dict(cfg_coverage.get("function_counts_by_status") or {})
        el["cfg_termination_counts"] = dict(cfg_coverage.get("termination_counts") or {})
        scan_summary = cfg_scan.get("summary") or {}
        el["cfg_resolved_call_count"] = parse_int(scan_summary.get("resolved_call_count"))
        el["cfg_unresolved_call_count"] = parse_int(scan_summary.get("unresolved_call_count"))
        el["callsite_context_source_row_count"] = len(callsite_rows)
        el["callsite_context_status"] = "REUSED_TARGET_TRACE_MATRIX"
        matched_context_reader_ids: set[str] = set()
        for obj in cfg_obj_ids + baseline_obj_ids:
            object_nodes_by_image["EL19A"].append(obj)
            a = parse_int(graph.nodes[obj].get("address"))
            if a is not None:
                object_address_index[("EL19A", a)].append(obj)
        # Exact target query/axis/branch/first-consumer contexts only: require exact
        # map address AND exact helper-call PC; address-only rows do not attach.
        for base, object_list in cfg_index.items():
            for obj in object_list:
                for pc in graph.nodes[obj].get("call_pcs", []):
                    pc_i = parse_int(pc)
                    if pc_i is None:
                        continue
                    context = call_contexts.get((base, pc_i))
                    if not context:
                        continue
                    readers = readers_by_pc.get(pc_i, [])
                    for reader in readers:
                        if graph.nodes[reader].get("decoded_rom_sha256") != sha:
                            continue
                        matched = any(e.get("target") == obj and e.get("source") == reader and e.get("relationship") == "reads_candidate_object" for e in graph.edges.values())
                        if matched:
                            added = _attach_callsite_context(graph, reader, obj, context, "wo90232_callsite_context", image_node, pc_i)
                            el["query_source_count"] += added["query_source_count"]
                            el["query_link_count"] += added["query_link_count"]
                            el["branch_link_count"] += added["branch_link_count"]
                            el["consumer_link_count"] += added["consumer_link_count"]
                            matched_context_reader_ids.add(reader)
        el["callsite_context_matched_reader_count"] = len(matched_context_reader_ids)
        el["callsite_context_unmatched_helper_reader_count"] = max(0, len(reader_ids) - len(matched_context_reader_ids))
        # Closed WO70090 direct-index audit, object and path identities stay separate.
        audit_doc = audit
        if not audit_doc:
            audit_doc = {
                "objects": [], "reader_paths": []
            }
        audit_object_ids, audit_id_map = _add_direct_audit(
            graph, image_node=image_node, image_sha=sha, layout=layout,
            audit=audit_doc, source_id="wo70090_direct_index_audit",
        )
        el["audited_direct_object_count"] = len(audit_object_ids)
        el["audited_direct_path_count"] = len(audit_doc.get("reader_paths") or [])
        supplemental_objects, supplemental_readers = _add_supplemental_direct_evidence(
            graph, image_node=image_node, image_sha=sha,
            source_ids=source_by_id,
        )
        el["supplemental_direct_object_count"] = len(supplemental_objects)
        el["supplemental_direct_reader_count"] = len(supplemental_readers)
        el["direct_scan_status"] = "NOT_CENSUSED_REUSED_AUDITED_TRACES"
        object_nodes_by_image["EL19A"].extend(audit_object_ids + supplemental_objects)
        for oid in audit_object_ids + supplemental_objects:
            a = parse_int(graph.nodes[oid].get("address"))
            if a is not None:
                object_address_index[("EL19A", a)].append(oid)
        _add_layout_context(graph, image_node, sha, layout, object_nodes_by_image["EL19A"], "stage3_per_rom_layout")

    # Qashqai: Stage-2 helper and direct-reader scans, with their distinct methods/denominators.
    q = per_image.get("Qashqai_1TRKH1HN6")
    q_direct_coverage = {}
    if q:
        sha, image_node, layout = q["image"]["decoded_rom_sha256"], q["image_node"], q["layout"]
        q_obj_ids, q_index = _add_helper_catalogue(
            graph, image=q["image"], layout=layout, catalogue=q_catalogue,
            source_id="qashqai_helper_scan", source_class="target_helper_baseline",
        )
        q["helper_candidate_count"] = len(q_obj_ids)
        q_call_reader_ids, q_readers_by_pc = _add_helper_readers(
            graph, image_node=image_node, image_sha=sha, layout=layout,
            calls=list(q_catalogue.get("observations") or []), address_to_objects=q_index,
            source_id="qashqai_helper_scan", source_class="bounded_linear_register_window",
        )
        q["helper_reader_count"] = len(q_call_reader_ids)
        d_reader_ids, d_index, q_direct_coverage = _add_qashqai_direct(
            graph, image_node=image_node, image_sha=sha, layout=layout,
            direct_doc=q_direct, source_id="qashqai_direct_reader_scan",
        )
        # Count candidate objects, not unique (base,width) keys. Several distinct
        # candidate identities may intentionally share the same start/width.
        q["direct_reader_candidate_count"] = sum(len(values) for values in d_index.values())
        q["direct_reader_observation_count"] = len(d_reader_ids)
        q["direct_reader_resolved_observation_count"] = parse_int(q_direct_coverage.get("direct_rom_read_observation_count")) or 0
        q["direct_reader_unresolved_observation_count"] = parse_int(q_direct_coverage.get("unresolved_base_or_provenance_count")) or 0
        q["direct_reader_unresolved_index_count"] = parse_int(q_direct_coverage.get("unresolved_index_count")) or 0
        q["direct_reader_unsupported_transition_count"] = parse_int(q_direct_coverage.get("unsupported_transition_count")) or 0
        q["direct_reader_unknown_transition_count"] = parse_int(q_direct_coverage.get("unknown_transition_count")) or 0
        q["direct_reader_boundary_count"] = parse_int(q_direct_coverage.get("boundary_count")) or 0
        for out_key, source_key in (
            ("direct_reader_non_rom_memory_event_count", "non_rom_memory_event_count"),
            ("direct_reader_outside_candidate_window_pointer_event_count", "outside_candidate_window_pointer_event_count"),
            ("direct_reader_nonread_access_event_count", "nonread_access_event_count"),
            ("direct_reader_routine_candidate_count", "routine_candidate_count"),
            ("direct_reader_routine_scanned_count", "routine_scanned_count"),
            ("direct_reader_routine_omitted_by_budget", "routine_omitted_by_budget"),
            ("direct_reader_routine_failure_count", "routine_failure_count"),
            ("direct_reader_cfg_block_count", "cfg_block_count"),
            ("direct_reader_memory_access_event_count", "memory_access_event_count"),
            ("direct_reader_merge_count", "merge_count"),
        ):
            q[out_key] = parse_int(q_direct_coverage.get(source_key)) or 0
        object_nodes_by_image["Qashqai_1TRKH1HN6"].extend(q_obj_ids)
        object_nodes_by_image["Qashqai_1TRKH1HN6"].extend(oid for values in d_index.values() for oid in values)
        for obj in q_obj_ids + [oid for values in d_index.values() for oid in values]:
            a = parse_int(graph.nodes[obj].get("address"))
            if a is not None:
                object_address_index[("Qashqai_1TRKH1HN6", a)].append(obj)
        q["source_catalogue_same_start_relations"] = _add_catalogue_same_start_relations(
            graph, image_sha=sha, source_id="qashqai_unified_address_index", catalogue=q_catalogue
        )
        _add_layout_context(graph, image_node, sha, layout, object_nodes_by_image["Qashqai_1TRKH1HN6"], "stage3_per_rom_layout")

    # 14ME6B: exact-image helper table summaries from the Stage-2 inventory and Stage-3 layout.
    ref = per_image.get("14ME6B_20180703")
    ref_tables: list[dict[str, Any]] = []
    if ref:
        for image_row in inventory.get("images") or []:
            if image_row.get("label") == "14ME6B_20180703":
                ref_tables = list(image_row.get("tables") or [])
                break
        ref_obj_ids, ref_index = _add_inventory_tables(
            graph, image=ref["image"], layout=ref["layout"], tables=ref_tables,
            source_id="14me6b_helper_table_inventory",
        )
        ref_readers = _add_inventory_reader_sites(
            graph, ref["image_node"], ref["image"]["decoded_rom_sha256"], ref_tables,
            ref_index, "14me6b_helper_table_inventory",
        )
        ref["helper_candidate_count"] = len(ref_obj_ids)
        ref["helper_reader_count"] = len(ref_readers)
        ref["direct_reader_candidate_count"] = 0
        ref["direct_reader_observation_count"] = 0
        ref["direct_scan_status"] = "NOT_REQUESTED"
        object_nodes_by_image["14ME6B_20180703"].extend(ref_obj_ids)
        for obj in ref_obj_ids:
            a = parse_int(graph.nodes[obj].get("address"))
            if a is not None:
                object_address_index[("14ME6B_20180703", a)].append(obj)
        _add_layout_context(graph, ref["image_node"], ref["image"]["decoded_rom_sha256"], ref["layout"], object_nodes_by_image["14ME6B_20180703"], "stage3_per_rom_layout")

    # Same-start relations never merge candidate or reader identities.
    same_start_count = _same_start_relations(graph)
    overlap_count = _overlap_relations(graph)
    cross_rom = _exact_crossrom_edges(graph)

    # A2L support is optional and remains donor-only unless a source ROM is exactly paired.
    a2l_summary = {"source_count": 0, "symbol_count": 0, "attached_candidate_count": 0, "status": "NOT_PROVIDED"}
    if args.a2l:
        a2l_summary = _add_a2l_sources(graph, args.a2l, per_image, object_nodes_by_image, source_by_id, args.a2l_pairing_status, args.a2l_paired_rom_sha256)
    xml_summary = _add_xml_sources(graph, args.xml, source_by_id, args.xml_pairing_status, args.xml_paired_rom_sha256)
    xml_metadata_lead_summary = _add_inherited_xml_metadata_leads(graph, args.xml_metadata_leads, source_by_id)
    external_a2l_reference = {
        "status": ("REFERENCE_ONLY_PARSED_SOURCE_LOCAL" if any(Path(path).name == "64811000p2_m.a2l" for path in (args.a2l or [])) else "REFERENCE_ONLY_NOT_PARSED_IN_THIS_RUN"),
        "path": "EVIDENCE/64811000p2_m.a2l",
        "source_sha256": "6c1248fb0acf5e80a77ff470cf8e14cda97260b291a556f330967748a7b30a88",
        "source_size_bytes": 5513192,
        "paired_external_hex": "EVIDENCE/side project/64810223F121200000.hex",
        "paired_external_hex_sha256": "8cf39f78efc67f6ae162386454c121fcc6be4771fd624150ca7c2b4102679c0a",
        "pairing_basis": "WO65212 user-confirmed external V6 A2L/HEX pairing, with 4614/4614 declaration extents validated against that HEX",
        "target_stage4_image_pairing": "NONE",
        "target_address_join_eligible": False,
        "semantic_transfer_allowed": False,
        "source_wo_path": "CONTROL/WO65212.md",
        "source_wo_git_blob_sha1": "cd0bada45e1279343afe4fbd8e0f4bd6d1ce3d70",
        "source_id": "wo65212_v6_a2l_external_pairing",
        "raw_a2l_parsed_in_stage4": any(Path(path).name == "64811000p2_m.a2l" for path in (args.a2l or [])),
        "target_address_join_eligible": False,
        "is_target_proof": False,
    }
    # The V6 A2L/HEX pair is explicitly represented as an external reference
    # pair, not parsed or joined to any Stage-4 image. This is provenance, not
    # symbol-level corroboration for EL19A/Qashqai/14ME6B.
    external_a2l_node = graph.add_node(
        "external_a2l_reference",
        [external_a2l_reference["source_sha256"], external_a2l_reference["paired_external_hex_sha256"]],
        source_id="wo65212_v6_a2l_external_pairing",
        a2l_path=external_a2l_reference["path"],
        a2l_sha256=external_a2l_reference["source_sha256"],
        paired_hex_path=external_a2l_reference["paired_external_hex"],
        paired_hex_sha256=external_a2l_reference["paired_external_hex_sha256"],
        pairing_basis=external_a2l_reference["pairing_basis"],
        pairing_status="PAIRED_TO_EXTERNAL_V6_IMAGE_ONLY",
        stage4_target_pairing="NONE",
        raw_a2l_parsed=external_a2l_reference["raw_a2l_parsed_in_stage4"],
        symbol_nodes_emitted=external_a2l_reference["raw_a2l_parsed_in_stage4"],
        target_address_join_eligible=False,
        is_target_proof=False,
    )
    external_wo_node = graph.add_node(
        "source_document_reference",
        ["CONTROL/WO65212.md", external_a2l_reference["source_wo_git_blob_sha1"]],
        source_id="wo65212_v6_a2l_external_pairing",
        path="CONTROL/WO65212.md",
        git_blob_sha1=external_a2l_reference["source_wo_git_blob_sha1"],
        status="CLOSED_BOUNDED_COMPLETE",
        document_role="user-confirmed external A2L/HEX pairing and payload validation",
        is_target_proof=False,
    )
    graph.add_edge(
        external_wo_node, external_a2l_node, "documents_external_a2l_hex_pairing",
        status="VERIFIED",
        basis="WO65212 confirms the V6 A2L/HEX pairing and 4614/4614 donor declaration extents; no Stage-4 target image pairing",
        source_ids=["wo65212_v6_a2l_external_pairing"],
        target_address_join_eligible=False,
        semantic_transfer=False,
    )

    # Per-image layout/source denominators, including explicit NOT_REQUESTED.
    for image_label, info in per_image.items():
        layout = info["layout"]
        helper_ev = layout.get("helper_reference_evidence") or {}
        direct_ev = layout.get("direct_reader_reference_evidence") or {}
        info["layout_metrics"] = {
            "checksum_intervals": len(layout.get("checksum_intervals") or []),
            "fill_runs": len((layout.get("byte_regions") or {}).get("erased_fill_runs") or []),
            "identifier_anchors": len(layout.get("identifier_anchors") or []),
            "single_calibration_boundary_selected": bool((layout.get("boundary_resolution") or {}).get("single_calibration_boundary_selected")),
            "helper_table_reference_count": helper_ev.get("table_reference_count"),
            "helper_axis_reference_count": helper_ev.get("axis_reference_count"),
            "direct_reader_stage3_status": direct_ev.get("status"),
            "direct_reader_stage3_candidate_count": direct_ev.get("candidate_count"),
        }
        info["status"] = "BOUNDED_EVIDENCE_CORRELATED" if info["helper_candidate_count"] or info["audited_direct_object_count"] or info["direct_reader_candidate_count"] else "NO_OBJECT_INPUT"

    def direct_metric(info: Mapping[str, Any], key: str) -> Any:
        status = str(info.get("direct_scan_status") or "NOT_PROVIDED")
        if status == "AVAILABLE":
            return info.get(key, 0)
        if status == "NOT_REQUESTED":
            return "NOT_REQUESTED"
        if status == "NOT_CENSUSED_REUSED_AUDITED_TRACES":
            return "NOT_CENSUSED"
        return "NOT_PROVIDED"

    def direct_audit_metric(info: Mapping[str, Any], key: str) -> Any:
        if info.get("image", {}).get("label") == "EL19A":
            return info.get(key, 0)
        return "NOT_PROVIDED"

    validation = validate_graph(graph)
    manifest = {
        "schema": SCHEMA,
        "tool_version": TOOL_VERSION,
        "target_scope": "Three-image SH7058 contextual evidence pilot; not global architecture completeness.",
        "source_artifacts": source_by_id,
        "input_files": sorted(inputs, key=lambda x: x["path"]),
        "image_count": len(per_image),
        "images": [
            {
                "label": label,
                **info["image"],
                "helper_candidate_count": info["helper_candidate_count"],
                "helper_reader_count": info["helper_reader_count"],
                "helper_baseline_candidate_count": info.get("helper_baseline_candidate_count", "NOT_PROVIDED"),
                "helper_baseline_reader_count": info.get("helper_baseline_reader_count", "NOT_PROVIDED"),
                "direct_reader_candidate_count": direct_metric(info, "direct_reader_candidate_count"),
                "direct_reader_observation_count": direct_metric(info, "direct_reader_observation_count"),
                "direct_reader_resolved_observation_count": direct_metric(info, "direct_reader_resolved_observation_count"),
                "direct_reader_unresolved_observation_count": direct_metric(info, "direct_reader_unresolved_observation_count"),
                "direct_reader_unresolved_index_count": direct_metric(info, "direct_reader_unresolved_index_count"),
                "direct_reader_unsupported_transition_count": direct_metric(info, "direct_reader_unsupported_transition_count"),
                "direct_reader_unknown_transition_count": direct_metric(info, "direct_reader_unknown_transition_count"),
                "direct_reader_boundary_count": direct_metric(info, "direct_reader_boundary_count"),
                "direct_reader_non_rom_memory_event_count": direct_metric(info, "direct_reader_non_rom_memory_event_count"),
                "direct_reader_outside_candidate_window_pointer_event_count": direct_metric(info, "direct_reader_outside_candidate_window_pointer_event_count"),
                "direct_reader_nonread_access_event_count": direct_metric(info, "direct_reader_nonread_access_event_count"),
                "direct_reader_routine_candidate_count": direct_metric(info, "direct_reader_routine_candidate_count"),
                "direct_reader_routine_scanned_count": direct_metric(info, "direct_reader_routine_scanned_count"),
                "direct_reader_routine_omitted_by_budget": direct_metric(info, "direct_reader_routine_omitted_by_budget"),
                "direct_reader_routine_failure_count": direct_metric(info, "direct_reader_routine_failure_count"),
                "direct_reader_cfg_block_count": direct_metric(info, "direct_reader_cfg_block_count"),
                "direct_reader_memory_access_event_count": direct_metric(info, "direct_reader_memory_access_event_count"),
                "direct_reader_merge_count": direct_metric(info, "direct_reader_merge_count"),
                "cfg_call_truncation_counts": info.get("cfg_call_truncation_counts", {}) if info.get("cfg_function_count") is not None else None,
                "cfg_function_count": info.get("cfg_function_count"),
                "cfg_function_status_counts": info.get("cfg_function_status_counts", {}) if info.get("cfg_function_count") is not None else None,
                "cfg_termination_counts": info.get("cfg_termination_counts", {}) if info.get("cfg_function_count") is not None else None,
                "cfg_resolved_call_count": info.get("cfg_resolved_call_count"),
                "cfg_unresolved_call_count": info.get("cfg_unresolved_call_count"),
                "callsite_context_source_row_count": info.get("callsite_context_source_row_count"),
                "callsite_context_matched_reader_count": info.get("callsite_context_matched_reader_count"),
                "callsite_context_unmatched_helper_reader_count": info.get("callsite_context_unmatched_helper_reader_count"),
                "callsite_context_status": info.get("callsite_context_status"),
                "query_source_count": info.get("query_source_count", 0) if info.get("callsite_context_status") != "NOT_PROVIDED" else None,
                "query_link_count": info.get("query_link_count", 0) if info.get("callsite_context_status") != "NOT_PROVIDED" else None,
                "branch_link_count": info.get("branch_link_count", 0) if info.get("callsite_context_status") != "NOT_PROVIDED" else None,
                "consumer_link_count": info.get("consumer_link_count", 0) if info.get("callsite_context_status") != "NOT_PROVIDED" else None,
                "audited_direct_object_count": direct_audit_metric(info, "audited_direct_object_count"),
                "audited_direct_path_count": direct_audit_metric(info, "audited_direct_path_count"),
                "supplemental_direct_object_count": direct_audit_metric(info, "supplemental_direct_object_count"),
                "supplemental_direct_reader_count": direct_audit_metric(info, "supplemental_direct_reader_count"),
                "source_catalogue_same_start_relations": info.get("source_catalogue_same_start_relations", 0),
                "direct_scan_status": info["direct_scan_status"],
                "layout_metrics": info["layout_metrics"],
                "status": info["status"],
            }
            for label, info in sorted(per_image.items())
        ],
        "cross_rom_exact_payload_geometry_match_count": len(cross_rom),
        "same_start_unmerged_relation_count": same_start_count + sum(
            int(info.get("source_catalogue_same_start_relations", 0)) for info in per_image.values()
        ),
        "same_start_unmerged_relation_count_inferred": same_start_count,
        "same_start_unmerged_relation_count_source_catalogue": sum(
            int(info.get("source_catalogue_same_start_relations", 0)) for info in per_image.values()
        ),
        "overlapping_extent_relation_count": overlap_count,
        "a2l": a2l_summary,
        "romraider_xml": xml_summary,
        "inherited_xml_metadata_leads": xml_metadata_lead_summary,
        "external_a2l_reference": external_a2l_reference,
        "qashqai_direct_reader_coverage_detail": q_direct_coverage,
        "coverage": {
            "object_candidate_nodes": sum(1 for n in graph.nodes.values() if n["node_type"] == "calibration_object_candidate"),
            "helper_call_reader_nodes": sum(1 for n in graph.nodes.values() if n["node_type"] == "helper_call_reader"),
            "helper_reader_site_summary_nodes": sum(1 for n in graph.nodes.values() if n["node_type"] == "helper_reader_site_summary"),
            "direct_reader_observation_nodes": sum(1 for n in graph.nodes.values() if n["node_type"] == "direct_reader_observation"),
            "audited_direct_reader_path_nodes": sum(1 for n in graph.nodes.values() if n["node_type"] == "audited_direct_reader_path"),
            "query_source_nodes": sum(1 for n in graph.nodes.values() if n["node_type"] in ("runtime_query_source", "runtime_query_or_index_context", "index_or_selector_input")),
            "consumer_nodes": sum(1 for n in graph.nodes.values() if n["node_type"] == "result_or_first_consumer"),
            "unresolved_boundary_nodes": sum(1 for n in graph.nodes.values() if n["node_type"] == "unresolved_reader_boundary"),
        },
        "validation": validation,
        "identity_rules": {
            "numeric_address_alone_never_cross_rom_joins": True,
            "rom_ea_to_decoded_offset_only_on_stage3_point_records": True,
            "selected_archive_member_to_decoded_offset_only_when_member_hash_and_size_match": True,
            "checksum_coverage_not_calibration_boundary": True,
            "user_supplied_qashqai_0x19260_envelope_not_target_proof": True,
            "same_start_or_payload_never_merges_objects": True,
            "donor_a2l_or_xml_not_target_proof": True,
        },
    }
    return graph, {"manifest": manifest, "per_image": per_image, "cross_rom_matches": cross_rom, "qashqai_direct_coverage": q_direct_coverage}


def a2l_address_join_allowed(pairing_status: str, paired_sha: Optional[str], image_sha: str) -> bool:
    return pairing_status == "PAIRED_EXACT_IMAGE" and bool(paired_sha) and paired_sha == image_sha


def _add_a2l_sources(graph: Graph, a2l_paths: list[str], per_image: Mapping[str, Any], object_nodes_by_image: Mapping[str, list[str]], source_by_id: dict[str, Any], pairing_status: str, paired_sha: Optional[str]) -> dict[str, Any]:
    script_path = Path(__file__).resolve()
    repo_root = script_path.parent.parent if script_path.parent.name == "tools" else script_path.parent
    tools_dir = repo_root / "tools"
    if str(tools_dir) not in sys.path:
        sys.path.insert(0, str(tools_dir))
    try:
        from romraider_ref_index import parse_a2l_bytes_relational
    except Exception as exc:
        return {"source_count": 0, "symbol_count": 0, "attached_candidate_count": 0, "status": f"PARSER_UNAVAILABLE:{type(exc).__name__}"}
    symbol_count = attached = 0
    source_count = 0
    for path in a2l_paths:
        p = Path(path)
        raw = p.read_bytes()
        a2l_sha = hashlib.sha256(raw).hexdigest()
        source_id = f"a2l:{p.name}:{a2l_sha[:12]}"
        a2l = parse_a2l_bytes_relational(raw, source_path=p.as_posix())
        source_by_id[source_id] = {"path": p.as_posix(), "class": "donor_a2l", "sha256": a2l_sha, "pairing_status": pairing_status, "paired_rom_sha256": paired_sha}
        src_node = graph.add_node("a2l_source", [source_id, a2l_sha], source_id=source_id, source_path=p.as_posix(), source_sha256=a2l_sha, byte_order=a2l.get("byte_order"), processor_identity=a2l.get("processor_identity"), pairing_status=pairing_status, paired_rom_sha256=paired_sha, evidence_class="donor", is_target_proof=False)
        source_count += 1
        for kind, records in (("compu_method", a2l.get("compu_methods") or {}), ("compu_table", a2l.get("compu_tabs") or {}), ("record_layout", a2l.get("record_layouts") or {}), ("a2l_function", a2l.get("functions") or {}), ("a2l_group", a2l.get("groups") or {})):
            for key, rec in records.items():
                n = graph.add_node(f"donor_{kind}", [source_id, key], source_id=source_id, symbol_key=key, raw_record=rec, evidence_class="donor", is_target_proof=False)
                graph.add_edge(src_node, n, "declares_a2l_relation", status="VERIFIED", basis="relational A2L parser retained raw block/source hash", source_ids=[source_id])
        for symbol in a2l.get("symbols") or []:
            symbol_count += 1
            sid = str(symbol.get("symbol_id"))
            snode = graph.add_node("donor_a2l_symbol", [source_id, sid], source_id=source_id, raw_symbol=symbol, record_kind=symbol.get("record_kind"), char_type=symbol.get("char_type"), address=symbol.get("address"), address_space=symbol.get("address_space"), name=symbol.get("name"), description=symbol.get("desc"), compu_method=symbol.get("compu_method"), record_layout=symbol.get("record_layout"), unit=symbol.get("unit"), axes=symbol.get("axes", []), functions=symbol.get("functions", []), groups=symbol.get("groups", []), function_list=symbol.get("function_list", []), evidence_class="donor", is_target_proof=False, pairing_status=pairing_status)
            graph.add_edge(src_node, snode, "declares_symbol", status="VERIFIED", basis="source-attributed relational A2L declaration", source_ids=[source_id])
            for ref_kind, ref_values in (("a2l_function", symbol.get("functions", [])), ("a2l_group", symbol.get("groups", [])), ("a2l_function", symbol.get("function_list", []))):
                if isinstance(ref_values, str):
                    ref_values = [ref_values]
                for ref_name in ref_values or []:
                    target = graph.id(f"donor_{ref_kind}", [source_id, ref_name])
                    graph.add_edge(snode, target if target in graph.nodes else snode, "references_" + ref_kind, status="VERIFIED" if target in graph.nodes else "UNRESOLVED", basis="A2L relational FUNCTION/GROUP/FUNCTION_LIST reference", source_ids=[source_id], unresolved_reference=ref_name if target not in graph.nodes else None)
            for axis in symbol.get("axes", []) or []:
                axis_idx = parse_int(axis.get("axis_index"))
                axis_node = graph.add_node("donor_a2l_axis_descr", [source_id, sid, axis_idx, axis], source_id=source_id, symbol_node=snode, raw_axis_descr=axis, evidence_class="donor", is_target_proof=False)
                graph.add_edge(snode, axis_node, "has_axis_descr", status="VERIFIED", basis="nested A2L AXIS_DESCR block preserved by relational parser", source_ids=[source_id])
                axis_ref = axis.get("axis_pts_ref")
                if axis_ref:
                    targets = [x for x in a2l.get("symbols", []) if x.get("name") == axis_ref and x.get("record_kind") == "AXIS_PTS"]
                    for target_sym in targets:
                        target_node = graph.id("donor_a2l_symbol", [source_id, str(target_sym.get("symbol_id"))])
                        if target_node in graph.nodes:
                            graph.add_edge(axis_node, target_node, "references_axis_pts", status="VERIFIED", basis="exact A2L AXIS_PTS_REF to source-local symbol identity", source_ids=[source_id])
                    if not targets:
                        graph.add_edge(axis_node, axis_node, "unresolved_axis_pts_reference", status="UNRESOLVED", basis="AXIS_PTS_REF name not resolved within this A2L source", source_ids=[source_id], unresolved_reference=axis_ref)
            cm = symbol.get("compu_method")
            if cm:
                target = graph.id("donor_compu_method", [source_id, cm])
                relation = "references_compu_method"
                status = "VERIFIED" if target in graph.nodes else "UNRESOLVED"
                graph.add_edge(snode, target if target in graph.nodes else snode, relation, status=status, basis="A2L COMPU_METHOD_REF", source_ids=[source_id], unresolved_reference=cm if status == "UNRESOLVED" else None)
            rec = symbol.get("record_layout")
            if rec:
                target = graph.id("donor_record_layout", [source_id, rec])
                graph.add_edge(snode, target if target in graph.nodes else snode, "references_record_layout", status="VERIFIED" if target in graph.nodes else "UNRESOLVED", basis="A2L RECORD_LAYOUT reference", source_ids=[source_id], unresolved_reference=rec if target not in graph.nodes else None)
            symbol_addr = parse_int(symbol.get("address"))
            if symbol_addr is None:
                continue
            # An unpaired A2L has no address namespace correspondence to any
            # scanned image. Preserve the declaration and its references, but do
            # not attach it to target objects by coincident numeric address.
            if pairing_status != "PAIRED_EXACT_IMAGE":
                continue
            for image_label, info in per_image.items():
                image_sha = info["image"]["decoded_rom_sha256"]
                if not a2l_address_join_allowed(pairing_status, paired_sha, image_sha):
                    continue
                layout = info["layout"]
                normalized = normalize_address(layout, str(symbol.get("address_space") or "unknown"), symbol_addr)
                for obj in object_nodes_by_image.get(image_label, []):
                    obj_node = graph.nodes[obj]
                    obj_norm = obj_node.get("normalized_address") or {}
                    exact_addr = (
                        normalized.get("decoded_rom_offset") is not None
                        and obj_norm.get("decoded_rom_offset") == normalized.get("decoded_rom_offset")
                        and obj_node.get("extent_bytes") is not None
                    )
                    if exact_addr:
                        exact_pair = pairing_status == "PAIRED_EXACT_IMAGE" and paired_sha == image_sha
                        graph.add_edge(
                            snode, obj, "donor_symbol_address_candidate",
                            status="PARTIAL" if exact_pair else "HYPOTHESIS",
                            basis="same explicit normalized address point; donor source pairing status retained",
                            source_ids=[source_id],
                            is_target_proof=False,
                            donor_pairing_status=pairing_status,
                            semantic_or_scale_transfer=False,
                        )
                        attached += 1
        # Duplicate addresses are represented after all source-local symbol
        # nodes exist; no declaration is selected as the winner.
        for address, symbol_ids in sorted((a2l.get("duplicate_addresses") or {}).items()):
            duplicate = graph.add_node(
                "donor_a2l_duplicate_address",
                [source_id, address, sorted(symbol_ids)],
                source_id=source_id,
                address_hex=address,
                symbol_ids=sorted(symbol_ids),
                pairing_status=pairing_status,
                evidence_class="donor",
                is_target_proof=False,
                selection_policy="PRESERVE_ALL_SOURCE_LOCAL_DECLARATIONS",
            )
            graph.add_edge(src_node, duplicate, "contains_duplicate_address_group", status="PARTIAL", basis="relational A2L parser retained multiple declarations at one address", source_ids=[source_id])
            for sid in sorted(symbol_ids):
                target_node = graph.id("donor_a2l_symbol", [source_id, sid])
                if target_node in graph.nodes:
                    graph.add_edge(duplicate, target_node, "groups_duplicate_address_symbol", status="VERIFIED", basis="source-local exact A2L symbol identity", source_ids=[source_id])
    return {"source_count": source_count, "symbol_count": symbol_count, "duplicate_address_group_count": sum(1 for n in graph.nodes.values() if n.get("node_type") == "donor_a2l_duplicate_address"), "attached_candidate_count": attached, "status": pairing_status, "is_target_proof": False}


def _add_xml_sources(
    graph: Graph,
    xml_paths: list[str],
    source_by_id: dict[str, Any],
    pairing_status: str = "UNPAIRED",
    paired_rom_sha256: Optional[str] = None,
) -> dict[str, Any]:
    """Add source-attributed RomRaider XML declarations without semantic promotion."""
    if not xml_paths:
        return {"source_count": 0, "table_count": 0, "scaling_count": 0,
                "duplicate_address_group_count": 0, "status": "NOT_PROVIDED",
                "pairing_status": pairing_status, "is_target_proof": False}
    script_path = Path(__file__).resolve()
    repo_root = script_path.parent.parent if script_path.parent.name == "tools" else script_path.parent
    tools_dir = repo_root / "tools"
    if str(tools_dir) not in sys.path:
        sys.path.insert(0, str(tools_dir))
    try:
        from romraider_ref_index import parse_romraider_xml_bytes, resolve_xml_inheritance
    except Exception as exc:
        return {"source_count": 0, "table_count": 0, "scaling_count": 0,
                "duplicate_address_group_count": 0, "status": f"PARSER_UNAVAILABLE:{type(exc).__name__}",
                "pairing_status": pairing_status, "is_target_proof": False}

    docs = []
    for path in xml_paths:
        p = Path(path)
        raw = p.read_bytes()
        doc = parse_romraider_xml_bytes(raw, source_path=p.as_posix())
        doc["local_raw_sha256"] = hashlib.sha256(raw).hexdigest()
        docs.append(doc)
    inheritance_summary = resolve_xml_inheritance(docs)
    source_count = table_count = scaling_count = duplicate_count = 0
    for doc in docs:
        source_id = str(doc.get("doc_id") or f"xml:{Path(doc.get('source_path') or '').name}:{doc.get('source_sha256','')[:12]}")
        source_path = str(doc.get("source_path") or "")
        source_sha = str(doc.get("source_sha256") or doc.get("local_raw_sha256") or "")
        source_by_id[source_id] = {
            "path": source_path,
            "class": "donor_romraider_xml",
            "sha256": source_sha,
            "pairing_status": pairing_status,
            "paired_rom_sha256": paired_rom_sha256,
            "parse_status": doc.get("status"),
            "rom_base": doc.get("rom_base"),
            "xmlid": (doc.get("romid") or {}).get("xmlid"),
            "ecuid": (doc.get("romid") or {}).get("ecuid"),
        }
        src = graph.add_node(
            "donor_xml_source", [source_id, source_sha],
            source_id=source_id, source_path=source_path, source_sha256=source_sha,
            pairing_status=pairing_status, paired_rom_sha256=paired_rom_sha256,
            parse_status=doc.get("status"), parse_error=doc.get("error"),
            rom_base=doc.get("rom_base"), romid=doc.get("romid") or {},
            inherited_from=doc.get("inherited_from") or [],
            base_resolved=doc.get("base_resolved"),
            evidence_class="donor", is_target_proof=False,
        )
        source_count += 1
        for scaling_name, scaling in sorted((doc.get("scalings") or {}).items()):
            scaling_node = graph.add_node(
                "donor_xml_scaling", [source_id, scaling_name],
                source_id=source_id, name=scaling_name, raw_scaling=scaling,
                evidence_class="donor", is_target_proof=False,
            )
            graph.add_edge(src, scaling_node, "declares_xml_scaling", status="VERIFIED", basis="source-local RomRaider scaling declaration", source_ids=[source_id])
            scaling_count += 1
        tables_by_address: dict[str, list[str]] = defaultdict(list)
        for table in doc.get("tables") or []:
            index = parse_int(table.get("table_index"))
            address = parse_int(table.get("storageaddress"))
            table_node = graph.add_node(
                "donor_xml_table", [source_id, index, table.get("name"), table.get("storageaddress_raw")],
                source_id=source_id, source_sha256=source_sha,
                table_index=index, name=table.get("name"), category=table.get("category"),
                table_type=table.get("type"), storageaddress=address,
                storageaddress_raw=table.get("storageaddress_raw"),
                storagetype=table.get("storagetype"), endian=table.get("endian"),
                sizex=table.get("sizex"), sizey=table.get("sizey"),
                scaling=table.get("scaling"), scaling_units=table.get("scaling_units"),
                scaling_expression=table.get("scaling_expression"),
                child_axes=table.get("axes") or [], rom_base=doc.get("rom_base"),
                inherited_from=doc.get("inherited_from") or [],
                pairing_status=pairing_status,
                evidence_class="donor", is_target_proof=False,
            )
            graph.add_edge(src, table_node, "declares_xml_table", status="VERIFIED", basis="source-attributed RomRaider table declaration; no target transfer", source_ids=[source_id])
            table_count += 1
            if table.get("scaling"):
                scale_id = graph.id("donor_xml_scaling", [source_id, table.get("scaling")])
                graph.add_edge(table_node, scale_id if scale_id in graph.nodes else table_node,
                               "references_xml_scaling", status="VERIFIED" if scale_id in graph.nodes else "UNRESOLVED",
                               basis="source-local XML scaling name reference", source_ids=[source_id],
                               unresolved_reference=table.get("scaling") if scale_id not in graph.nodes else None)
            for axis_index, axis in enumerate(table.get("axes") or []):
                axis_node = graph.add_node(
                    "donor_xml_axis", [source_id, index, axis_index, axis],
                    source_id=source_id, table_node=table_node, axis_index=axis_index,
                    raw_axis=axis, evidence_class="donor", is_target_proof=False,
                )
                graph.add_edge(table_node, axis_node, "has_xml_axis", status="VERIFIED", basis="nested RomRaider axis child table retained source-locally", source_ids=[source_id])
            if address is not None:
                tables_by_address[hex_address(address)].append(table_node)
        for address_hex, nodes in sorted(tables_by_address.items()):
            if len(nodes) < 2:
                continue
            duplicate = graph.add_node(
                "donor_xml_duplicate_address", [source_id, address_hex, sorted(nodes)],
                source_id=source_id, address_hex=address_hex, table_nodes=sorted(nodes),
                pairing_status=pairing_status, evidence_class="donor", is_target_proof=False,
                selection_policy="PRESERVE_ALL_XML_DECLARATIONS_NO_WINNER_SELECTED",
            )
            graph.add_edge(src, duplicate, "contains_duplicate_xml_address_group", status="PARTIAL", basis="same source XML contains multiple table declarations at one stored address", source_ids=[source_id])
            for table_node in nodes:
                graph.add_edge(duplicate, table_node, "groups_duplicate_xml_table", status="VERIFIED", basis="source-local XML table identity", source_ids=[source_id])
            duplicate_count += 1
    return {
        "source_count": source_count,
        "table_count": table_count,
        "scaling_count": scaling_count,
        "duplicate_address_group_count": duplicate_count,
        "inheritance_summary": inheritance_summary,
        "status": pairing_status,
        "is_target_proof": False,
    }


def write_outputs(graph: Graph, build: Mapping[str, Any], out_dir: str | Path) -> dict[str, Any]:
    output = Path(out_dir)
    output.mkdir(parents=True, exist_ok=True)
    nodes = sorted(graph.nodes.values(), key=lambda row: row["node_id"])
    edges = sorted(graph.edges.values(), key=lambda row: row["edge_id"])
    _write_jsonl(output / "context_nodes.jsonl", nodes)
    _write_jsonl(output / "context_edges.jsonl", edges)
    _write_json(output / "context_manifest.json", build["manifest"])

    object_rows = []
    for n in nodes:
        if n["node_type"] == "calibration_object_candidate":
            object_rows.append({k: n.get(k) for k in (
                "node_id", "image_node", "decoded_rom_sha256", "source_id", "source_class",
                "discovery_class", "address_space", "address", "address_hex", "end_exclusive",
                "extent_bytes", "extent_status", "element_width_bytes", "element_type",
                "dimensions", "payload_sha256", "physical_semantics", "is_target_proof",
            )})
    _write_tsv(output / "context_objects.tsv", object_rows, list(object_rows[0]) if object_rows else ["node_id"])

    edge_rows = [{k: e.get(k) for k in ("edge_id", "source", "target", "relationship", "status", "basis", "source_ids", "pointer_value", "query_expression", "gate_description", "consumer_description", "semantic_equivalence_asserted", "is_target_proof")} for e in edges]
    _write_tsv(output / "context_links.tsv", edge_rows, ["edge_id", "source", "target", "relationship", "status", "basis", "source_ids", "pointer_value", "query_expression", "gate_description", "consumer_description", "semantic_equivalence_asserted", "is_target_proof"])

    def direct_audit_metric(info: Mapping[str, Any], key: str) -> Any:
        if info.get("image", {}).get("label") == "EL19A":
            return info.get(key, 0)
        return "NOT_PROVIDED"

    def direct_metric(info: Mapping[str, Any], key: str) -> Any:
        """Never serialize an unperformed direct-read scan as a measured zero."""
        status = str(info.get("direct_scan_status") or "NOT_PROVIDED")
        if status == "AVAILABLE":
            return info.get(key, 0)
        if status == "NOT_CENSUSED_REUSED_AUDITED_TRACES":
            return "NOT_CENSUSED"
        if status == "NOT_REQUESTED":
            return "NOT_REQUESTED"
        return "NOT_PROVIDED"

    def baseline_metric(info: Mapping[str, Any], key: str) -> Any:
        """The linear baseline exists only for images where it was actually run."""
        return info[key] if key in info else "NOT_PROVIDED"

    summaries = []
    for label, info in sorted(build["per_image"].items()):
        direct_status = str(info.get("direct_scan_status") or "NOT_PROVIDED")
        cfg_scanned = info.get("cfg_function_count") is not None
        summaries.append({
            "image_label": label,
            "decoded_rom_sha256": info["image"]["decoded_rom_sha256"],
            "cpu": info["image"].get("cpu"), "fid": info["image"].get("fid"),
            "helper_candidate_count": info["helper_candidate_count"],
            "helper_reader_count": info["helper_reader_count"],
            "helper_baseline_candidate_count": baseline_metric(info, "helper_baseline_candidate_count"),
            "helper_baseline_reader_count": baseline_metric(info, "helper_baseline_reader_count"),
            "direct_reader_candidate_count": direct_metric(info, "direct_reader_candidate_count"),
            "direct_reader_observation_count": direct_metric(info, "direct_reader_observation_count"),
            "direct_reader_resolved_observation_count": direct_metric(info, "direct_reader_resolved_observation_count"),
            "direct_reader_unresolved_observation_count": direct_metric(info, "direct_reader_unresolved_observation_count"),
            "direct_reader_unresolved_index_count": direct_metric(info, "direct_reader_unresolved_index_count"),
            "direct_reader_unsupported_transition_count": direct_metric(info, "direct_reader_unsupported_transition_count"),
            "direct_reader_unknown_transition_count": direct_metric(info, "direct_reader_unknown_transition_count"),
            "direct_reader_boundary_count": direct_metric(info, "direct_reader_boundary_count"),
            "direct_reader_non_rom_memory_event_count": direct_metric(info, "direct_reader_non_rom_memory_event_count"),
            "direct_reader_outside_candidate_window_pointer_event_count": direct_metric(info, "direct_reader_outside_candidate_window_pointer_event_count"),
            "direct_reader_nonread_access_event_count": direct_metric(info, "direct_reader_nonread_access_event_count"),
            "direct_reader_routine_candidate_count": direct_metric(info, "direct_reader_routine_candidate_count"),
            "direct_reader_routine_scanned_count": direct_metric(info, "direct_reader_routine_scanned_count"),
            "direct_reader_routine_omitted_by_budget": direct_metric(info, "direct_reader_routine_omitted_by_budget"),
            "direct_reader_routine_failure_count": direct_metric(info, "direct_reader_routine_failure_count"),
            "direct_reader_cfg_block_count": direct_metric(info, "direct_reader_cfg_block_count"),
            "direct_reader_memory_access_event_count": direct_metric(info, "direct_reader_memory_access_event_count"),
            "direct_reader_merge_count": direct_metric(info, "direct_reader_merge_count"),
            "cfg_call_truncation_counts": json.dumps(info.get("cfg_call_truncation_counts", {}), sort_keys=True) if cfg_scanned else "NOT_PROVIDED",
            "cfg_function_count": info.get("cfg_function_count"),
            "cfg_function_status_counts": json.dumps(info.get("cfg_function_status_counts", {}), sort_keys=True) if cfg_scanned else "NOT_PROVIDED",
            "cfg_termination_counts": json.dumps(info.get("cfg_termination_counts", {}), sort_keys=True) if cfg_scanned else "NOT_PROVIDED",
            "cfg_resolved_call_count": info.get("cfg_resolved_call_count"),
            "cfg_unresolved_call_count": info.get("cfg_unresolved_call_count"),
            "callsite_context_source_row_count": info.get("callsite_context_source_row_count"),
            "callsite_context_matched_reader_count": info.get("callsite_context_matched_reader_count"),
            "callsite_context_unmatched_helper_reader_count": info.get("callsite_context_unmatched_helper_reader_count"),
            "callsite_context_status": info.get("callsite_context_status"),
            "query_source_count": info.get("query_source_count", 0) if info.get("callsite_context_status") != "NOT_PROVIDED" else "NOT_PROVIDED",
            "audited_direct_object_count": direct_audit_metric(info, "audited_direct_object_count"),
            "audited_direct_path_count": direct_audit_metric(info, "audited_direct_path_count"),
            "supplemental_direct_object_count": direct_audit_metric(info, "supplemental_direct_object_count"),
            "supplemental_direct_reader_count": direct_audit_metric(info, "supplemental_direct_reader_count"),
            "source_catalogue_same_start_relations": info.get("source_catalogue_same_start_relations", 0),
            "query_link_count": info.get("query_link_count", 0) if info.get("callsite_context_status") != "NOT_PROVIDED" else "NOT_PROVIDED",
            "branch_link_count": info.get("branch_link_count", 0) if info.get("callsite_context_status") != "NOT_PROVIDED" else "NOT_PROVIDED",
            "consumer_link_count": info.get("consumer_link_count", 0) if info.get("callsite_context_status") != "NOT_PROVIDED" else "NOT_PROVIDED",
            "direct_scan_status": info["direct_scan_status"],
            "status": info["status"],
        })
    _write_tsv(output / "per_image_summary.tsv", summaries, list(summaries[0]) if summaries else ["image_label"])

    md = [
        "# SH705x Context Evidence Graph — Stage 4 bounded pilot",
        "",
        "**Schema:** `{}`  ".format(SCHEMA),
        "**Validation:** `{}` nodes / `{}` edges; valid.  ".format(len(nodes), len(edges)),
        "**Boundary:** contextual evidence only; no calibration XML/scaling/name promotion and no global calibration boundary selected.",
        "",
        "## Per-image coverage",
        "",
        "| Image | Helper objects | Helper readers | Direct candidates | Direct observations (resolved / unresolved) | Audited objects/paths | Supplemental direct objects/readers | Query sources/links | Gates | Consumers | Context matches / unmatched helper readers | CFG function coverage | Direct scan status |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|",
    ]
    for s in summaries:
        if s["direct_reader_observation_count"] in ("NOT_REQUESTED", "NOT_CENSUSED", None):
            observations = str(s["direct_reader_observation_count"] or "NOT_PROVIDED")
            direct_candidates = str(s["direct_reader_candidate_count"] or observations)
        else:
            observations = "{} ({} / {})".format(
                s["direct_reader_observation_count"],
                s.get("direct_reader_resolved_observation_count", 0),
                s.get("direct_reader_unresolved_observation_count", 0),
            )
            direct_candidates = str(s["direct_reader_candidate_count"])
        
        supplemental = "{}/{}".format(
            s.get("supplemental_direct_object_count", 0),
            s.get("supplemental_direct_reader_count", 0),
        )
        ctx_status = s.get("callsite_context_status") or "NOT_PROVIDED"
        query_links = ("NOT_PROVIDED" if ctx_status == "NOT_PROVIDED" else
                       "{}/{}".format(s.get("query_source_count", 0), s.get("query_link_count", 0)))
        if s.get("callsite_context_matched_reader_count") is None:
            context_coverage = "NOT_PROVIDED"
        else:
            context_coverage = "{}/{} ({})".format(
                s.get("callsite_context_matched_reader_count", 0),
                (s.get("callsite_context_matched_reader_count", 0) or 0) + (s.get("callsite_context_unmatched_helper_reader_count", 0) or 0),
                ctx_status,
            )
        cfg_coverage = "NOT_PROVIDED" if s.get("cfg_function_count") in (None, "NOT_PROVIDED") else "{} functions; {} calls resolved / {} unresolved".format(
            s.get("cfg_function_count"), s.get("cfg_resolved_call_count"), s.get("cfg_unresolved_call_count"))
        audit_display = ("NOT_PROVIDED" if s["audited_direct_object_count"] == "NOT_PROVIDED" else
                         "{}/{}".format(s["audited_direct_object_count"], s["audited_direct_path_count"]))
        if s["supplemental_direct_object_count"] == "NOT_PROVIDED":
            supplemental_display = "NOT_PROVIDED"
        else:
            supplemental_display = supplemental
        cells = [
            str(s["image_label"]), str(s["helper_candidate_count"]), str(s["helper_reader_count"]),
            direct_candidates, observations, audit_display,
            supplemental_display, query_links, str(s["branch_link_count"]), str(s["consumer_link_count"]),
            context_coverage, cfg_coverage, str(s["direct_scan_status"]),
        ]
        md.append("| " + " | ".join(cells) + " |")
    md.extend([
        "",
        "## Interpretation constraints",
        "",
        "- Helper and direct-reader observations remain distinct. Same-start observations are linked only as separate evidence records; they are never merged automatically.",
        "- Qashqai direct-read observations retain their bounded unknown-base/index/CFG denominators. Candidate count is the number of candidate records (not unique base/width groups); one pointer is not a proven object extent. Its supplied 0x08200–0x19260 search envelope is not a global calibration boundary.",
        "- Pairwise exact cross-ROM matches mean only identical raw payload SHA-256, extent, geometry and storage descriptor. Multiple matches can result from repeated payload signatures; this is not a count of unique semantic-equivalence classes.",
        "- EL19A direct-reader coverage is not a new population census: 12 audited WO70090 objects / 11 paths and four supplemental records (WO90203 0x10BAE; WO90280 packed 0x0F316 parent plus two subranges) are imported from closed evidence. WO90258 remains the broader target-reader census owner.",
        "- EL19A's supplied Stage-4 callsite context matrix contains {} rows and joins exactly {} of {} CFG helper readers. These are exact object+call-PC joins reused from the published WO70079 map-consumer/query registers plus the existing WO90232 exact callsite row; rows retain their individual selector/consumer limitations. The remaining {} helper reader observations have no exact row in this supplied context matrix; that is not evidence that no other query/consumer traces exist elsewhere. WO90232/WO90258 remain active owners of wider target work.".format(
            next((s.get("callsite_context_source_row_count", 0) for s in summaries if s.get("image_label") == "EL19A"), 0),
            next((s.get("callsite_context_matched_reader_count", 0) for s in summaries if s.get("image_label") == "EL19A"), 0),
            next((s.get("helper_reader_count", 0) for s in summaries if s.get("image_label") == "EL19A"), 0),
            next((s.get("callsite_context_unmatched_helper_reader_count", 0) for s in summaries if s.get("image_label") == "EL19A"), 0),
        ),
        "- EL19A CFG path coverage remains bounded: function start and call-event truncation/termination counts are retained in per-image_summary.tsv and context_manifest.json. A call event marked BOUNDED_COMPLETE means bounded traversal of that inferred routine; it is not proof of whole-program path completeness.",
        "- EL19A CFG coverage denominator: 217 inferred function candidates; 84 BOUNDED_COMPLETE, 99 PARTIAL_UNSUPPORTED, 32 PARTIAL_TRUNCATED_AND_UNSUPPORTED and 2 TRUNCATED. Of 1,074 call events, 619 are BOUNDED_COMPLETE, 326 TRUNCATED and 129 NOT_REPORTED. The 1,046 resolved / 28 unresolved summary is separate from these path-coverage statuses.",
        "- EL19A CFG termination observations: 7,524 normal returns; 47 unsupported computed jumps; 123 instruction-budget exhaustion; 21 state-budget exhaustion; 423 unresolved-indirect-callee assumed returns; 1,831 untraced-direct-callee assumed returns; and 9,620 untraced-indirect-callee assumed returns. These are scanner termination classifications, not a count of unique high-level execution paths.",
        "- The 4ME6B inherited A2L member is represented as donor XML metadata only: 331 table metadata records, source-local axes and a metadata-only scaling-tag count; no storage-address table declarations, no raw XML bytes or COMPU_METHOD bodies, and zero Stage-4 target joins. It is unpaired to all three pilot images.",
        "- The inherited XML metadata lead references child member `Nissan Definitions/Sentra/4ME6B.xml` (SHA-256 `c4a7ddd1b41e995a8b83d13b3cf3fa706da55287eee6c2cae4d31c5a3bdb3639`) and inherited base `Nissan Definitions/A2L.xml` (SHA-256 `da3c802a95139e4a66987fad19823afce7c3b03182268a968ed73b58e9141311`). Child and base raw archive bytes were not ingested in Stage 4; the source-local metadata index was used.",
        ("- The V6 64811000p2_m.a2l / 64810223F121200000.hex pair is recorded as an external donor reference only under WO65212. Its raw A2L was parsed source-locally in this run, but remains UNPAIRED to every Stage-4 image; no V6 symbol, AXIS_PTS, COMPU_METHOD or unit is joined to any target object." if build.get("manifest", {}).get("external_a2l_reference", {}).get("raw_a2l_parsed_in_stage4") else "- The V6 64811000p2_m.a2l / 64810223F121200000.hex pair is recorded as an external donor reference only under WO65212. It is not paired to any Stage-4 image, and the raw A2L was not parsed in this run; no V6 symbols or COMPU_METHODs are linked to target objects."),
        "- 14ME6B has helper/table references only in this pilot; direct-reader coverage is **NOT_REQUESTED**, not zero readers.",
        "- ROM-EA to decoded-offset relations are point mappings only where Stage 3 explicitly records a point. Archive-container offsets do not map to selected member offsets unless a global mapping record proves it.",
        "- Checksum intervals and complement-of-fill regions are layout evidence, not calibration boundaries.",
        "- A2L symbols remain donor-only/unpaired unless an exact source-ROM pairing is independently established. No names, units or COMPU_METHOD conversions are transferred to target objects.",
        "- Query, branch and consumer links are only added from exact callsite/path evidence; missing links remain unresolved rather than inferred from map shape.",
        "",
        "## Source and output manifest",
        "",
        "Graph nodes: {}. Graph edges: {}. Exact cross-ROM payload+extent+geometry+storage pairwise matches: {}. Same-start unmerged relations: {} total ({} inferred within this graph; {} imported from source catalogue). Overlapping bounded spans: {}.".format(
            len(nodes), len(edges),
            build["manifest"].get("cross_rom_exact_payload_geometry_match_count", 0),
            build["manifest"].get("same_start_unmerged_relation_count", 0),
            build["manifest"].get("same_start_unmerged_relation_count_inferred", 0),
            build["manifest"].get("same_start_unmerged_relation_count_source_catalogue", 0),
            build["manifest"].get("overlapping_extent_relation_count", 0),
        ),
        "",
        "Full raw records and source hashes are in `context_nodes.jsonl`, `context_edges.jsonl` and `context_manifest.json`.",
    ])
    (output / "context_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    output_manifest = {}
    for name in ("context_nodes.jsonl", "context_edges.jsonl", "context_manifest.json", "context_objects.tsv", "context_links.tsv", "per_image_summary.tsv", "context_report.md"):
        output_manifest[name] = file_hash(output / name) | {"records": (len(nodes) if name == "context_nodes.jsonl" else len(edges) if name == "context_edges.jsonl" else None)}
    final_manifest = dict(build["manifest"])
    final_manifest["outputs"] = output_manifest
    _write_json(output / "manifest.json", final_manifest)
    return final_manifest


def main(argv: Optional[list[str]] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--layout-evidence", required=True)
    p.add_argument("--el19a-cfg-catalogue", required=True)
    p.add_argument("--el19a-cfg-scan", required=True)
    p.add_argument("--el19a-baseline-catalogue", required=True)
    p.add_argument("--qashqai-catalogue", required=True)
    p.add_argument("--qashqai-direct", required=True)
    p.add_argument("--rom-inventory", required=True)
    p.add_argument("--el19a-audit-json", required=True)
    p.add_argument("--lookup-callsite-matrix", required=True)
    p.add_argument("--axis-domain-matrix", required=True)
    p.add_argument("--el19a-direct-objects", required=False)
    p.add_argument("--el19a-direct-paths", required=False)
    p.add_argument("--el19a-wo90203-report", required=False)
    p.add_argument("--el19a-wo90280-report", required=False)
    p.add_argument("--a2l", action="append", default=[])
    p.add_argument("--a2l-pairing-status", choices=("UNPAIRED", "PAIRED_EXACT_IMAGE"), default="UNPAIRED")
    p.add_argument("--a2l-paired-rom-sha256")
    p.add_argument("--xml", action="append", default=[])
    p.add_argument("--xml-metadata-leads", help="JSON list of inherited XML metadata leads; imports source-local donor nodes only")
    p.add_argument("--xml-pairing-status", choices=("UNPAIRED", "PAIRED_EXACT_IMAGE"), default="UNPAIRED")
    p.add_argument("--xml-paired-rom-sha256")
    p.add_argument("--stage1-artifact-id")
    p.add_argument("--stage1-artifact-run-id")
    p.add_argument("--stage1-artifact-sha256")
    p.add_argument("--stage2-artifact-id")
    p.add_argument("--stage2-artifact-run-id")
    p.add_argument("--stage2-artifact-sha256")
    p.add_argument("--stage3-artifact-id")
    p.add_argument("--stage3-artifact-run-id")
    p.add_argument("--stage3-artifact-sha256")
    p.add_argument("--out-dir", required=True)
    args = p.parse_args(argv)
    graph, build = build_from_inputs(args)
    # Optional A2L relation added after the target-only graph is assembled.
    validation = validate_graph(graph)
    build["manifest"]["validation"] = validation
    manifest = write_outputs(graph, build, args.out_dir)
    print(json.dumps({"schema": SCHEMA, "nodes": len(graph.nodes), "edges": len(graph.edges), "validation": validation, "outputs": manifest.get("outputs", {})}, sort_keys=True, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
