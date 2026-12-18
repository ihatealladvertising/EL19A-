"""Unified Axis Isolation Record and explainable binding/adjudication resolver.

The resolver consumes the evidence vocabulary emitted by
pattern_axis_discovery.associate_vectors_to_tables(). Scores are provisional
rule-based evidence weights, not calibrated probabilities.
This module does not assign physical units, calibration conversions, or semantic names.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

SCHEMA_VERSION = "axis_isolation_record/v1"


def _clamp01(val: float) -> float:
    return round(max(0.0, min(1.0, float(val))), 4)


def _score_vector_existence(vec: Mapping[str, Any]) -> float:
    raw_bytes = vec.get("raw_bytes_hex")
    payload_sha = vec.get("payload_sha256")
    count = int(vec.get("count") or 0)
    if raw_bytes and payload_sha and count > 0:
        return 0.99
    if count > 0 and vec.get("address") is not None:
        return 0.85
    return 0.50


def _score_breakpoint_likelihood(vec: Mapping[str, Any]) -> float:
    tier = str(vec.get("plausibility_tier") or "").lower()
    is_std = bool(vec.get("is_standard_length"))
    mono = str(vec.get("monotonicity") or vec.get("orientation") or "").lower()
    count = int(vec.get("count") or 0)
    base = {"high": 0.82, "strong": 0.82, "medium": 0.62,
            "moderate": 0.62, "low": 0.38, "weak": 0.38}.get(tier, 0.35)
    if "strict" in mono or "increasing" in mono or "decreasing" in mono:
        base += 0.08
    elif "constant" in mono or "flat" in mono:
        base -= 0.25
    if is_std and count >= 4:
        base += 0.06
    return _clamp01(base)


def _score_binding_edge(edge: Mapping[str, Any]) -> Tuple[float, List[str]]:
    """Score the producer's actual association-edge schema."""
    score = 0.0
    reasons: List[str] = []
    address_link = str(edge.get("address_or_extent_link") or "")
    type_compat = str(edge.get("type_compatibility") or "")
    count_compat = str(edge.get("count_dimension_compatibility") or "")

    if address_link == "exact_linked_axis_address_and_extent":
        score += 0.45
        reasons.append("exact_linked_axis_address_and_extent")
    elif address_link == "duplicate_payload_relocation":
        score += 0.25
        reasons.append("duplicate_payload_relocation")
    elif address_link == "exact_linked_axis_address_extent_mismatch":
        reasons.append("exact_address_extent_mismatch")

    if type_compat == "exact_storage_type_match":
        score += 0.15
        reasons.append("exact_storage_type_match")
    elif type_compat in ("compatible_with_table_payload_width",
                         "same_width_signedness_alternative"):
        score += 0.08
        reasons.append(type_compat)
    elif type_compat in ("type_width_conflict", "differs_from_table_payload_width"):
        reasons.append("type_width_conflict")

    if count_compat in ("exact_axis_count_match", "matches_table_dim1", "matches_table_dim2"):
        score += 0.15
        reasons.append(count_compat)
    elif count_compat == "count_conflict":
        reasons.append("count_conflict")

    # The producer's boolean is true for either an exact declared axis link
    # OR an independently observed shared callsite. Only the latter earns an
    # additional context weight; otherwise the exact link would be counted twice.
    if edge.get("shared_call_pcs"):
        score += 0.30
        reasons.append("shared_callsite_context_link")
    if int(edge.get("vector_reuse_count") or 0) > 1:
        score += 0.05
        reasons.append("shared_axis_reuse")

    contradictions = list(edge.get("contradictions") or [])
    if contradictions:
        reasons.extend("contradiction:" + str(item) for item in contradictions)
        score = min(score, 0.25)
    if edge.get("proximity_weak_only"):
        score = min(score, 0.25)
        reasons.append("proximity_weak_only")
    return _clamp01(score), reasons


def build_axis_isolation_records(
    pattern_vectors: Sequence[Mapping[str, Any]],
    *,
    associations: Optional[Mapping[str, Any]] = None,
    helper_axes: Sequence[Mapping[str, Any]] = (),
    observations: Sequence[Mapping[str, Any]] = (),
    cross_rom_matches: Optional[Mapping[str, Sequence[Mapping[str, Any]]]] = None,
    context_by_address: Optional[Mapping[int, Mapping[str, Any]]] = None,
    min_select_score: float = 0.55,
) -> List[dict[str, Any]]:
    """Build records while preserving shared-axis reuse and per-dimension conflicts."""
    associations = associations or {}
    edges = list(associations.get("edges") or [])
    ambiguities = list(associations.get("dimension_ambiguities") or [])
    ambiguity_by_vector: Dict[str, List[Mapping[str, Any]]] = defaultdict(list)
    for ambiguity in ambiguities:
        for vid in ambiguity.get("competing_vector_ids") or []:
            ambiguity_by_vector[str(vid)].append(ambiguity)

    helper_by_addr: Dict[int, List[Mapping[str, Any]]] = defaultdict(list)
    for helper in helper_axes or ():
        addr = helper.get("address")
        if addr is not None:
            helper_by_addr[int(addr)].append(helper)

    obs_by_base: Dict[int, List[Mapping[str, Any]]] = defaultdict(list)
    for obs in observations or ():
        base = obs.get("base")
        if base is not None:
            obs_by_base[int(base)].append(obs)

    edges_by_vec: Dict[str, List[Mapping[str, Any]]] = defaultdict(list)
    for edge in edges:
        vid = str(edge.get("vector_id") or "")
        if vid:
            edges_by_vec[vid].append(edge)

    records: List[dict[str, Any]] = []
    for vec in pattern_vectors:
        vid = str(vec.get("vector_id") or "")
        addr = vec.get("address")
        addr_int = int(addr) if addr is not None else None
        helper_hits = helper_by_addr.get(addr_int, []) if addr_int is not None else []
        vec_edges = edges_by_vec.get(vid, [])

        providers = ["pattern"]
        if helper_hits:
            providers.append("helper")
        reader_edges = [e for e in vec_edges if e.get("shared_call_pcs")]
        if reader_edges:
            providers.append("reader_or_consumer_link")

        scored_edges: List[dict[str, Any]] = []
        for edge in vec_edges:
            score, reasons = _score_binding_edge(edge)
            # Preserve the complete producer edge; add adjudication fields rather
            # than translating it into a lossy, incompatible mini-schema.
            scored = dict(edge)
            scored.update({"binding_score": score, "binding_score_reasons": reasons})
            scored_edges.append(scored)
        scored_edges.sort(key=lambda row: (
            -float(row["binding_score"]),
            str(row.get("table_candidate_id") or ""),
            str(row.get("dimension_role") or ""),
        ))

        tied_dimensions = ambiguity_by_vector.get(vid, [])
        ambiguous_keys = {
            (str(row.get("table_candidate_id") or ""), str(row.get("dimension_role") or ""))
            for row in tied_dimensions
        }
        selected_bindings = [
            edge for edge in scored_edges
            if float(edge["binding_score"]) >= min_select_score
            and (str(edge.get("table_candidate_id") or ""),
                 str(edge.get("dimension_role") or "")) not in ambiguous_keys
        ]
        ambiguous_edges = [
            edge for edge in scored_edges
            if (str(edge.get("table_candidate_id") or ""),
                str(edge.get("dimension_role") or "")) in ambiguous_keys
        ]
        top_score = max((float(edge["binding_score"]) for edge in scored_edges), default=0.0)

        if ambiguous_edges:
            adj_status = "ambiguous"
        elif selected_bindings:
            adj_status = "selected"
        else:
            adj_status = "abstained"

        table_observations = []
        for edge in vec_edges:
            base = edge.get("table_base")
            if base is None:
                continue
            for obs in obs_by_base.get(int(base), []):
                table_observations.append({
                    "table_candidate_id": edge.get("table_candidate_id"),
                    "table_base": base,
                    "call_pc": obs.get("call_pc"),
                    "function_ea": obs.get("function_ea"),
                    "edge_id": edge.get("edge_id"),
                })
        ctx = (context_by_address or {}).get(addr_int, {}) if addr_int is not None else {}
        xrom = list((cross_rom_matches or {}).get(vid) or [])

        sem_score = 0.15
        if ctx.get("ram_signals") or ctx.get("functions"):
            sem_score += 0.35
        if xrom:
            sem_score += 0.25
        if selected_bindings:
            sem_score += 0.10

        unresolved: List[str] = []
        if not reader_edges and not helper_hits:
            unresolved.append("no_reader_evidence")
        if not xrom:
            unresolved.append("no_cross_rom_correspondence")
        if not ctx:
            unresolved.append("no_semantic_context")
        if ambiguous_edges:
            unresolved.append("competing_vectors_for_table_dimension")
        if not selected_bindings:
            unresolved.append("insufficient_binding_evidence")

        records.append({
            "schema_version": SCHEMA_VERSION,
            "source_identity": {
                "input_path": vec.get("input_path"),
                "target_rom_sha256": vec.get("target_rom_sha256"),
                "container_sha256": vec.get("container_sha256"),
                "address_space": vec.get("address_space"),
                "alias_map_provenance": vec.get("alias_map_provenance"),
            },
            "raw_vector": {
                "address": addr, "address_hex": vec.get("address_hex"),
                "end_exclusive": vec.get("end_exclusive"),
                "byte_length": vec.get("byte_length"),
                "element_type": vec.get("element_type"),
                "element_width_bytes": vec.get("element_width_bytes"),
                "signedness": vec.get("signedness"), "byte_order": vec.get("byte_order"),
                "count": vec.get("count"), "raw_bytes_hex": vec.get("raw_bytes_hex"),
                "raw_values": vec.get("raw_values"),
                "payload_sha256": vec.get("payload_sha256"),
                "orientation": vec.get("monotonicity") or vec.get("orientation"),
            },
            "discovery_provenance": {
                "vector_id": vid, "providers": providers,
                "plausibility_tier": vec.get("plausibility_tier"),
                "retention_reason": vec.get("retention_reason"),
            },
            "table_associations": scored_edges,
            "reader_evidence": {
                "helper_hits": len(helper_hits),
                "reader_or_consumer_linked_edge_count": len(reader_edges),
                "table_consumer_observations": table_observations,
                "note": "Independent shared callsite links are contextual observations, not by themselves proof of a direct ROM reader. Exact declared axis links are retained as structural evidence and are not double-counted as reader context.",
            },
            "cross_rom_identity": {
                "cluster_id": xrom[0].get("cluster_id") if xrom else None,
                "correspondence_matches": xrom,
            },
            "context": dict(ctx),
            "confidence": {
                "vector_existence": _score_vector_existence(vec),
                "breakpoint_likelihood": _score_breakpoint_likelihood(vec),
                "table_binding": _clamp01(top_score),
                "semantic_meaning": _clamp01(sem_score),
                "score_calibration": "heuristic_not_probability",
            },
            "adjudication": {
                "status": adj_status,
                "selected_bindings": selected_bindings,
                "competing_candidates": ambiguous_edges,
                "shared_axis_tables": sorted({
                    str(edge.get("table_candidate_id"))
                    for edge in selected_bindings
                    if edge.get("table_candidate_id") is not None
                }),
                "ambiguous_dimensions": tied_dimensions,
            },
            "unresolved_reasons": unresolved,
        })
    return records
