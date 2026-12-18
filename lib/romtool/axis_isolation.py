"""Unified Axis Isolation Record and explainable binding/adjudication resolver.

Implements the intermediate evidence contract separating:
1. Vector existence confidence
2. Breakpoint likelihood confidence
3. Table-dimension binding confidence
4. Semantic meaning confidence

And resolves X/Y dimensions, competing candidates, shared axes, and abstention
without collapsing distinct confidence dimensions into a single score.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple


SCHEMA_VERSION = "axis_isolation_record/v1"


def _clamp01(val: float) -> float:
    return round(max(0.0, min(1.0, float(val))), 4)


def _score_vector_existence(vec: Mapping[str, Any]) -> float:
    """Confidence that a typed vector physically exists at this ROM location."""
    raw_bytes = vec.get("raw_bytes_hex")
    payload_sha = vec.get("payload_sha256")
    count = int(vec.get("count") or 0)
    if raw_bytes and payload_sha and count > 0:
        return 0.99
    if count > 0 and vec.get("address") is not None:
        return 0.85
    return 0.50


def _score_breakpoint_likelihood(vec: Mapping[str, Any]) -> float:
    """Confidence that the vector is a calibration breakpoint/axis vector."""
    tier = str(vec.get("plausibility_tier") or "").lower()
    is_std = bool(vec.get("is_standard_length"))
    mono = str(vec.get("monotonicity") or vec.get("orientation") or "").lower()
    count = int(vec.get("count") or 0)

    base = 0.35
    if tier in ("high", "strong"):
        base = 0.82
    elif tier in ("medium", "moderate"):
        base = 0.62
    elif tier in ("low", "weak"):
        base = 0.38

    if "strict" in mono or "increasing" in mono or "decreasing" in mono:
        base += 0.08
    elif "constant" in mono or "flat" in mono:
        base -= 0.25

    if is_std and count >= 4:
        base += 0.06
    return _clamp01(base)


def _score_binding_edge(edge: Mapping[str, Any]) -> Tuple[float, List[str]]:
    """Score a single vector-to-table-dimension association edge.

    Supports both the real `pattern_axis_discovery.associate_vectors_to_tables`
    edge schema (`address_or_extent_link`, `type_compatibility`,
    `count_dimension_compatibility`, `reader_or_consumer_context_linked`,
    `contradictions`) and simplified synthetic test edges.
    """
    score = 0.0
    reasons: List[str] = []

    addr_link = str(edge.get("address_or_extent_link") or "").lower()
    if (
        edge.get("exact_address_match")
        or "exact_linked_axis_address" in addr_link
        or addr_link in ("exact_address", "same_address", "exact")
    ):
        score += 0.45
        reasons.append("exact_address_match")
    elif "overlap" in addr_link or "extent" in addr_link:
        score += 0.25
        reasons.append("extent_overlap_match")

    if edge.get("exact_payload_match") or addr_link in ("exact_payload", "payload_hash"):
        score += 0.25
        reasons.append("exact_payload_match")

    type_compat = str(edge.get("type_compatibility") or "").lower()
    if (
        edge.get("type_compatible")
        or "exact_storage_type_match" in type_compat
        or "compatible" in type_compat
        or type_compat in ("exact", "match")
    ):
        score += 0.15
        reasons.append("type_compatible")

    count_compat = str(edge.get("count_dimension_compatibility") or "").lower()
    if (
        edge.get("count_compatible")
        or "exact_axis_count_match" in count_compat
        or "matches_table_dim" in count_compat
        or "compatible" in count_compat
        or count_compat in ("exact", "match")
    ):
        score += 0.15
        reasons.append("count_compatible")

    if (
        edge.get("reader_confirmed")
        or edge.get("helper_confirmed")
        or edge.get("reader_or_consumer_context_linked")
    ):
        score += 0.30
        reasons.append("reader_confirmed")

    if edge.get("shared_axis_reuse") or edge.get("duplicate_payload_reuse"):
        score += 0.05
        reasons.append("shared_axis_reuse")

    strength = str(edge.get("edge_strength") or "").lower()
    if strength == "strong":
        score += 0.05
        reasons.append("edge_strength_strong")
    elif strength == "weak":
        score -= 0.05
        reasons.append("edge_strength_weak")

    if edge.get("contradictions"):
        score -= 0.20
        reasons.append("contradictions_present")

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
    ambiguity_margin: float = 0.10,
    min_select_score: float = 0.55,
) -> List[dict[str, Any]]:
    """Build Axis Isolation Records and adjudicate table-dimension bindings."""
    edges = list((associations or {}).get("edges") or [])
    edges_by_vec: Dict[str, List[Mapping[str, Any]]] = defaultdict(list)
    for edge in edges:
        vid = str(edge.get("vector_id") or "")
        if vid:
            edges_by_vec[vid].append(edge)

    helper_by_addr: Dict[int, List[Mapping[str, Any]]] = defaultdict(list)
    for h in helper_axes or ():
        addr = h.get("address")
        if addr is not None:
            helper_by_addr[int(addr)].append(h)

    obs_by_addr: Dict[int, List[Mapping[str, Any]]] = defaultdict(list)
    for obs in observations or ():
        base = obs.get("base")
        if base is not None:
            obs_by_addr[int(base)].append(obs)

    records: List[dict[str, Any]] = []
    for vec in pattern_vectors:
        vid = str(vec.get("vector_id") or "")
        addr = vec.get("address")
        addr_int = int(addr) if addr is not None else None

        # Provenance
        providers: List[str] = ["pattern"]
        if addr_int is not None and addr_int in helper_by_addr:
            providers.append("helper")
        if addr_int is not None and addr_int in obs_by_addr:
            providers.append("reader")

        # Table associations & binding adjudication
        vec_edges = edges_by_vec.get(vid, [])
        scored_edges: List[dict[str, Any]] = []
        for edge in vec_edges:
            escore, ereasons = _score_binding_edge(edge)
            scored_edges.append({
                "table_id": edge.get("table_candidate_id") or edge.get("table_id"),
                "dimension": edge.get("dimension_role") or edge.get("dimension") or edge.get("role"),
                "score": escore,
                "reasons": ereasons,
                "proximity_weak_only": bool(edge.get("proximity_weak_only")),
            })
        scored_edges.sort(key=lambda x: x["score"], reverse=True)

        top_score = scored_edges[0]["score"] if scored_edges else 0.0
        competing = [
            e for e in scored_edges[1:]
            if (top_score - e["score"]) <= ambiguity_margin
        ]

        if not scored_edges or top_score < min_select_score:
            adj_status = "abstained"
            selected_bindings: List[dict[str, Any]] = []
        elif competing:
            adj_status = "ambiguous"
            selected_bindings = []
        else:
            adj_status = "selected"
            selected_bindings = [scored_edges[0]]

        # Reader & context evidence
        reader_ev = obs_by_addr.get(addr_int, []) if addr_int is not None else []
        ctx = (context_by_address or {}).get(addr_int, {}) if addr_int is not None else {}
        xrom = list((cross_rom_matches or {}).get(vid) or [])

        # Semantic confidence (kept separate from existence/breakpoint/binding)
        sem_score = 0.15
        if ctx.get("ram_signals") or ctx.get("functions"):
            sem_score += 0.35
        if xrom:
            sem_score += 0.25
        if adj_status == "selected":
            sem_score += 0.10

        unresolved: List[str] = []
        if not reader_ev and "helper" not in providers:
            unresolved.append("no_reader_evidence")
        if not xrom:
            unresolved.append("no_cross_rom_correspondence")
        if not ctx:
            unresolved.append("no_semantic_context")
        if adj_status == "ambiguous":
            unresolved.append("tied_table_candidates")
        elif adj_status == "abstained":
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
                "address": addr,
                "address_hex": vec.get("address_hex"),
                "end_exclusive": vec.get("end_exclusive"),
                "byte_length": vec.get("byte_length"),
                "element_type": vec.get("element_type"),
                "element_width_bytes": vec.get("element_width_bytes"),
                "signedness": vec.get("signedness"),
                "byte_order": vec.get("byte_order"),
                "count": vec.get("count"),
                "raw_bytes_hex": vec.get("raw_bytes_hex"),
                "raw_values": vec.get("raw_values"),
                "payload_sha256": vec.get("payload_sha256"),
                "orientation": vec.get("monotonicity") or vec.get("orientation"),
            },
            "discovery_provenance": {
                "vector_id": vid,
                "providers": providers,
                "plausibility_tier": vec.get("plausibility_tier"),
                "retention_reason": vec.get("retention_reason"),
            },
            "table_associations": scored_edges,
            "reader_evidence": {
                "helper_hits": len(helper_by_addr.get(addr_int, [])) if addr_int is not None else 0,
                "direct_reader_hits": len(reader_ev),
                "consumers": [r.get("function") or r.get("callsite") for r in reader_ev[:10]],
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
            },
            "adjudication": {
                "status": adj_status,
                "selected_bindings": selected_bindings,
                "competing_candidates": competing,
                "shared_axis_tables": [
                    e["table_id"] for e in scored_edges if e["score"] >= min_select_score
                ],
            },
            "unresolved_reasons": unresolved,
        })

    return records


def resolve_table_dimensions(
    records: Sequence[Mapping[str, Any]],
    *,
    ambiguity_margin: float = 0.10,
    min_select_score: float = 0.55,
) -> Dict[str, dict[str, Any]]:
    """Resolve per-(table_id, dimension_role) axis candidates with ranked outcomes."""
    by_td: Dict[str, List[dict[str, Any]]] = defaultdict(list)
    for rec in records:
        vid = (rec.get("discovery_provenance") or {}).get("vector_id")
        addr_hex = (rec.get("raw_vector") or {}).get("address_hex")
        for edge in rec.get("table_associations") or ():
            tid = edge.get("table_id")
            dim = edge.get("dimension")
            if tid and dim:
                by_td[f"{tid}:{dim}"].append({
                    "vector_id": vid,
                    "address_hex": addr_hex,
                    "score": float(edge.get("score") or 0.0),
                    "reasons": list(edge.get("reasons") or []),
                    "proximity_weak_only": bool(edge.get("proximity_weak_only")),
                })

    resolutions: Dict[str, dict[str, Any]] = {}
    for key, cands in sorted(by_td.items()):
        cands.sort(key=lambda c: c["score"], reverse=True)
        top = cands[0]["score"]
        competing = [c for c in cands[1:] if (top - c["score"]) <= ambiguity_margin]
        if top < min_select_score or cands[0]["proximity_weak_only"]:
            status = "abstained"
            selected = None
        elif competing:
            status = "ambiguous"
            selected = None
        else:
            status = "selected"
            selected = cands[0]
        resolutions[key] = {
            "status": status,
            "selected": selected,
            "candidates": cands,
        }
    return resolutions


def load_axis_isolation_summary(
    jsonl_path: Any,
    *,
    static_axis_templates: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """Load an axis_isolation.jsonl file into a non-promoting structural summary."""
    import json
    from pathlib import Path
    from lib.romtool.ncfc_corpus import match_axis_isolation_to_ncfc

    path = Path(jsonl_path)
    if not path.is_file():
        return {
            "present": False,
            "path": str(path),
            "total": 0,
            "selected": 0,
            "ambiguous": 0,
            "abstained": 0,
            "ncfc_matched_count": 0,
        }

    records: List[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                records.append(json.loads(line))

    if static_axis_templates:
        records = match_axis_isolation_to_ncfc(records, static_axis_templates=static_axis_templates)

    total = len(records)
    selected = ambiguous = abstained = ncfc_matched = 0
    selected_by_table: Dict[str, List[dict[str, Any]]] = defaultdict(list)
    for rec in records:
        if (rec.get("cross_rom_identity") or {}).get("ncfc_matches"):
            ncfc_matched += 1
        adj = rec.get("adjudication") or {}
        status = adj.get("status")
        if status == "selected":
            selected += 1
            for b in adj.get("selected_bindings") or ():
                tid = str(b.get("table_id") or "")
                if tid:
                    selected_by_table[tid].append({
                        "dimension": b.get("dimension"),
                        "score": b.get("score"),
                        "address_hex": (rec.get("raw_vector") or {}).get("address_hex"),
                        "is_target_proof": False,
                    })
        elif status == "ambiguous":
            ambiguous += 1
        else:
            abstained += 1

    return {
        "present": True,
        "path": str(path),
        "total": total,
        "selected": selected,
        "ambiguous": ambiguous,
        "abstained": abstained,
        "ncfc_matched_count": ncfc_matched,
        "selected_bindings_by_table": dict(selected_by_table),
    }
