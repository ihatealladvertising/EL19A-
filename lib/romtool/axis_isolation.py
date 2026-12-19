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
BINDING_DECISIONS_SCHEMA = "sh705x-table-binding-decisions-v1"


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

    Real evidence channels are kept separate:
    - address/extent matching;
    - type and point-count structural compatibility;
    - independent reader/consumer shared-callsite evidence.

    `reader_or_consumer_context_linked` alone never grants a reader bonus.
    Shared call PCs grant a reader bonus only when they are independent of the
    declared-address link and the address/extent channel was not already
    counted, so the same evidence is never weighted twice.
    """
    score = 0.0
    reasons: List[str] = []

    addr_link = str(edge.get("address_or_extent_link") or "").lower()
    exact_address = bool(
        edge.get("exact_address_match")
        or "exact_linked_axis_address" in addr_link
        or addr_link in ("exact_address", "same_address", "exact")
    )
    extent_overlap = bool(
        not exact_address and ("overlap" in addr_link or "extent" in addr_link)
    )
    if exact_address:
        score += 0.45
        reasons.append("exact_address_match")
    elif extent_overlap:
        score += 0.25
        reasons.append("extent_overlap_match")
    has_address_extent_evidence = bool(exact_address or extent_overlap)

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

    # Independent reader/consumer corroboration. Never awarded merely because
    # reader_or_consumer_context_linked is true.
    shared_pcs = edge.get("shared_call_pcs") or []
    pc_class = str(edge.get("shared_call_pcs_evidence_class") or "").lower()
    genuine_shared = False
    if shared_pcs:
        if pc_class == "independent_shared_callsite":
            genuine_shared = True
        elif pc_class == "":
            if edge.get("reader_consumer_evidence_independent") is True:
                genuine_shared = True
            elif (
                edge.get("reader_consumer_evidence_independent") is None
                and not edge.get("reader_or_consumer_context_linked")
            ):
                genuine_shared = True

    if edge.get("reader_confirmed") or edge.get("helper_confirmed"):
        score += 0.30
        reasons.append("reader_confirmed")
    elif genuine_shared and not has_address_extent_evidence:
        score += 0.30
        reasons.append("independent_shared_callsite")
    elif genuine_shared and has_address_extent_evidence:
        reasons.append("independent_shared_callsite_not_added_address_already_counted")
    elif edge.get("reader_or_consumer_context_linked"):
        reasons.append("context_linked_without_independent_callsite")

    independence = edge.get("evidence_independence")
    if isinstance(independence, Mapping):
        prov_count = independence.get("provider_count")
        if isinstance(prov_count, int) and prov_count > 1:
            reasons.append("duplicate_provider_evidence_not_double_counted")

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


def _classify_binding_edge(
    score: float, edge: Mapping[str, Any], min_select_score: float
) -> Tuple[str, List[str]]:
    """Assign a candidate-level disposition and machine-readable reason codes."""
    contradictions = [str(c) for c in (edge.get("contradictions") or [])]
    type_compat = str(edge.get("type_compatibility") or "").lower()
    count_compat = str(edge.get("count_dimension_compatibility") or "").lower()
    if contradictions or type_compat == "type_width_conflict" or count_compat == "count_conflict":
        codes = ["contradictory_or_unsupported_geometry"]
        codes.extend(sorted(set(contradictions)))
        if type_compat == "type_width_conflict":
            codes.append("type_width_conflict")
        if count_compat == "count_conflict":
            codes.append("point_count_dimension_conflict")
        return "rejected", codes
    if edge.get("proximity_weak_only"):
        return "abstained", ["proximity_not_sufficient"]
    if score < min_select_score:
        return "abstained", ["insufficient_binding_evidence"]
    addr_link = str(edge.get("address_or_extent_link") or "").lower()
    exact_address = bool(
        edge.get("exact_address_match")
        or "exact_linked_axis_address" in addr_link
        or addr_link in ("exact_address", "same_address", "exact")
    )
    extent_overlap = bool(not exact_address and ("overlap" in addr_link or "extent" in addr_link))
    exact_payload = bool(edge.get("exact_payload_match") or addr_link in ("exact_payload", "payload_hash"))
    no_addr_extent_link = not (
        exact_address or extent_overlap or exact_payload
        or edge.get("reader_confirmed") or edge.get("helper_confirmed")
    )
    missing_geom = (
        type_compat == "no_table_axis_type_declared"
        or count_compat == "no_table_dimension_declared"
    )
    unconfirmed_role = not bool(edge.get("role_order_confirmed", True))
    provisional_geom = bool(edge.get("geometry_provisional"))
    same_decl_only = edge.get("shared_call_pcs_evidence_class") == "same_declaration_callsite_only"
    if missing_geom or unconfirmed_role or provisional_geom or same_decl_only or no_addr_extent_link:
        codes = ["provisional_structural_evidence"]
        if missing_geom:
            codes.append("missing_geometry_context")
        if unconfirmed_role:
            codes.append("dimension_role_order_unconfirmed")
        if provisional_geom:
            codes.append("geometry_provisional")
        if same_decl_only:
            codes.append("callsite_same_as_declaration_not_independent")
        if no_addr_extent_link:
            codes.append("no_address_or_extent_linkage")
        return "provisional", codes
    return "accepted", ["sufficient_noncontradictory_evidence"]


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
            disposition, reason_codes = _classify_binding_edge(escore, edge, min_select_score)
            scored_edges.append({
                "table_id": edge.get("table_candidate_id") or edge.get("table_id"),
                "table_base_hex": edge.get("table_base_hex"),
                "dimension": edge.get("dimension_role") or edge.get("dimension") or edge.get("role"),
                "dimension_label": edge.get("dimension_label") or ("X" if (edge.get("dimension_role") or edge.get("dimension") or edge.get("role")) == "axis1" else "Y"),
                "vector_id": vid,
                "address_hex": vec.get("address_hex"),
                "score": escore,
                "reasons": ereasons,
                "proximity_weak_only": bool(edge.get("proximity_weak_only")),
                "disposition": disposition,
                "reason_codes": reason_codes,
                "contradictions": list(edge.get("contradictions") or []),
                "evidence_class": edge.get("edge_strength"),
                "table_provider": edge.get("table_provider"),
                "table_providers": list(edge.get("table_providers") or []),
                "table_generation_methods": list(edge.get("table_generation_methods") or []),
                "evidence_independence": dict(edge.get("evidence_independence") or {}),
                "role_order_confirmed": bool(edge.get("role_order_confirmed", True)),
                "geometry_provisional": bool(edge.get("geometry_provisional", False)),
                "address_or_extent_link": edge.get("address_or_extent_link"),
                "type_compatibility": edge.get("type_compatibility"),
                "count_dimension_compatibility": edge.get("count_dimension_compatibility"),
                "shared_call_pcs": list(edge.get("shared_call_pcs") or []),
                "shared_call_pcs_evidence_class": edge.get("shared_call_pcs_evidence_class"),
                "exact_address_match": bool(edge.get("exact_address_match")) or "exact_linked_axis_address" in str(edge.get("address_or_extent_link") or "").lower(),
                "type_compatible": edge.get("type_compatible"),
                "count_compatible": edge.get("count_compatible"),
            })
        scored_edges.sort(key=lambda x: x["score"], reverse=True)

        viable_edges = [e for e in scored_edges if e.get("disposition") != "rejected"]
        top_score = viable_edges[0]["score"] if viable_edges else 0.0
        competing = [
            e for e in viable_edges[1:]
            if (top_score - e["score"]) <= ambiguity_margin
        ]

        if not scored_edges or not viable_edges or top_score < min_select_score:
            adj_status = "abstained"
            selected_bindings: List[dict[str, Any]] = []
            if scored_edges and not viable_edges:
                adj_disposition = "rejected"
            elif viable_edges:
                adj_disposition = viable_edges[0].get("disposition") or "abstained"
            else:
                adj_disposition = "abstained"
        elif competing:
            adj_status = "ambiguous"
            adj_disposition = "ambiguous"
            selected_bindings = []
        else:
            adj_status = "selected"
            adj_disposition = str(viable_edges[0].get("disposition") or "accepted")
            selected_bindings = [viable_edges[0]]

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
        if viable_edges:
            for code in viable_edges[0].get("reason_codes") or []:
                if code not in unresolved:
                    unresolved.append(str(code))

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
                "disposition": adj_disposition,
                "reason_codes": list(viable_edges[0].get("reason_codes") or []) if viable_edges else ["insufficient_binding_evidence"],
                "selected_bindings": selected_bindings,
                "competing_candidates": competing,
                "shared_axis_tables": [
                    e["table_id"] for e in viable_edges if e["score"] >= min_select_score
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
                cand_entry = {
                    "vector_id": vid,
                    "address_hex": addr_hex,
                    "score": float(edge.get("score") or 0.0),
                    "reasons": list(edge.get("reasons") or []),
                    "reason_codes": list(edge.get("reason_codes") or []),
                    "disposition": edge.get("disposition"),
                    "proximity_weak_only": bool(edge.get("proximity_weak_only")),
                    "contradictions": list(edge.get("contradictions") or []),
                    "role_order_confirmed": edge.get("role_order_confirmed", True),
                    "geometry_provisional": bool(edge.get("geometry_provisional")),
                    "table_providers": list(edge.get("table_providers") or []),
                    "evidence_independence": dict(edge.get("evidence_independence") or {}),
                }
                by_td[f"{tid}:{dim}"].append(cand_entry)

    resolutions: Dict[str, dict[str, Any]] = {}
    for key, cands in sorted(by_td.items()):
        # Deduplicate identical vector entries (e.g. duplicate provider evidence).
        deduped: Dict[Tuple[Any, ...], dict[str, Any]] = {}
        for cand in cands:
            # Alternate storage interpretations at the same address are one
            # physical axis location, not separate competing vectors.
            vid_key = str(cand.get("address_hex") or cand.get("vector_id") or "")
            if vid_key not in deduped or cand["score"] > deduped[vid_key]["score"]:
                deduped[vid_key] = cand
        cands = list(deduped.values())
        cands.sort(key=lambda c: c["score"], reverse=True)
        viable = [c for c in cands if c.get("disposition") != "rejected"]
        top = viable[0]["score"] if viable else 0.0
        competing = [c for c in viable[1:] if (top - c["score"]) <= ambiguity_margin]
        if not viable or top < min_select_score or viable[0]["proximity_weak_only"]:
            status = "abstained"
            disposition = "rejected" if cands and not viable else "abstained"
            selected = None
        elif competing:
            status = "ambiguous"
            disposition = "ambiguous"
            selected = None
        else:
            status = "selected"
            disposition = str(viable[0].get("disposition") or "accepted")
            selected = viable[0]
        resolutions[key] = {
            "status": status,
            "disposition": disposition,
            "selected": selected,
            "competing": competing,
            "candidates": cands,
        }
    return resolutions


def adjudicate_table_dimensions(
    records: Sequence[Mapping[str, Any]],
    *,
    ambiguity_margin: float = 0.10,
    min_select_score: float = 0.55,
) -> dict[str, Any]:
    """Run explicit, durable table-dimension adjudication over isolation records.

    Produces machine-readable binding decisions with table/vector identity,
    proposed X/Y role, evidence and provenance, evidence independence,
    competing associations, contradictions, disposition and reason codes.
    """
    resolutions = resolve_table_dimensions(
        records,
        ambiguity_margin=ambiguity_margin,
        min_select_score=min_select_score,
    )
    decisions_by_id: Dict[str, dict[str, Any]] = {}
    for rec in records:
        vec = rec.get("raw_vector") or {}
        prov = rec.get("discovery_provenance") or {}
        vid = str(prov.get("vector_id") or "")
        for edge in rec.get("table_associations") or ():
            tid = str(edge.get("table_id") or "")
            role = str(edge.get("dimension") or "")
            if not tid or not role:
                continue
            key = f"{tid}:{role}"
            resolution = resolutions.get(key) or {}
            disposition = str(edge.get("disposition") or "abstained")
            reason_codes = list(edge.get("reason_codes") or [])
            if resolution.get("status") == "ambiguous" and disposition != "rejected":
                top_score = float((resolution.get("candidates") or [{}])[0].get("score") or 0.0)
                if (top_score - float(edge.get("score") or 0.0)) <= ambiguity_margin:
                    disposition = "ambiguous"
                    if "competing_association_tied" not in reason_codes:
                        reason_codes.append("competing_association_tied")
            decision_id = f"binding:{tid}:{role}:{vec.get('address_hex')}:{vec.get('element_type')}:{vec.get('count')}"
            decision = {
                "decision_id": decision_id,
                "table_candidate": {
                    "candidate_id": tid,
                    "base_hex": edge.get("table_base_hex"),
                    "providers": list(edge.get("table_providers") or ([edge.get("table_provider")] if edge.get("table_provider") else [])),
                    "generation_methods": list(edge.get("table_generation_methods") or []),
                    "provider_provenance": [
                        {
                            "provider": prov_name,
                            "generation_methods": list(edge.get("table_generation_methods") or []),
                        }
                        for prov_name in (edge.get("table_providers") or ([edge.get("table_provider")] if edge.get("table_provider") else []))
                    ],
                },
                "vector_candidate": {
                    "vector_id": vid,
                    "address": vec.get("address"),
                    "address_hex": vec.get("address_hex"),
                    "element_type": vec.get("element_type"),
                    "count": vec.get("count"),
                    "payload_sha256": vec.get("payload_sha256"),
                },
                "proposed_dimension_role": role,
                "proposed_dimension_label": "X" if role == "axis1" else "Y",
                "evidence": list(edge.get("reasons") or []),
                "evidence_provenance": {
                    "table_providers": list(edge.get("table_providers") or []),
                    "table_generation_methods": list(edge.get("table_generation_methods") or []),
                    "address_or_extent_link": edge.get("address_or_extent_link"),
                    "type_compatibility": edge.get("type_compatibility"),
                    "count_dimension_compatibility": edge.get("count_dimension_compatibility"),
                    "shared_call_pcs": list(edge.get("shared_call_pcs") or []),
                    "shared_call_pcs_evidence_class": edge.get("shared_call_pcs_evidence_class"),
                    "role_order_confirmed": edge.get("role_order_confirmed", True),
                    "geometry_provisional": bool(edge.get("geometry_provisional")),
                },
                "evidence_independence": dict(edge.get("evidence_independence") or {}),
                "competing_associations": [],
                "contradictions": list(edge.get("contradictions") or []),
                "disposition": disposition,
                "reason_codes": reason_codes,
                "score": edge.get("score"),
                "record_adjudication_status": (rec.get("adjudication") or {}).get("status"),
                "is_target_proof": False,
                "semantic_equivalence_asserted": False,
            }
            if decision_id not in decisions_by_id or float(decision.get("score") or 0.0) > float(decisions_by_id[decision_id].get("score") or 0.0):
                decisions_by_id[decision_id] = decision

    decisions = sorted(
        decisions_by_id.values(),
        key=lambda d: (
            str(d["table_candidate"].get("base_hex") or ""),
            str(d.get("proposed_dimension_role")),
            str(d["vector_candidate"].get("address_hex") or ""),
            str(d["vector_candidate"].get("element_type") or ""),
        ),
    )
    from bisect import bisect_left

    non_rejected_by_table_role: Dict[Tuple[str, str], List[dict[str, Any]]] = defaultdict(list)
    non_rejected_by_table_role_addr: Dict[Tuple[str, str, str], List[dict[str, Any]]] = defaultdict(list)
    non_rejected_by_vector: Dict[str, List[dict[str, Any]]] = defaultdict(list)
    scores_by_vector_role: Dict[Tuple[str, str], List[float]] = defaultdict(list)
    for d in decisions:
        if d.get("disposition") == "rejected":
            continue
        tid = str(d["table_candidate"].get("candidate_id"))
        role = str(d.get("proposed_dimension_role"))
        vid = str(d["vector_candidate"].get("vector_id"))
        addr = str(d["vector_candidate"].get("address_hex") or "")
        non_rejected_by_table_role[(tid, role)].append(d)
        if addr:
            non_rejected_by_table_role_addr[(tid, role, addr)].append(d)
        non_rejected_by_vector[vid].append(d)
        scores_by_vector_role[(vid, role)].append(float(d.get("score") or 0.0))

    for key in scores_by_vector_role:
        scores_by_vector_role[key].sort()

    for d in decisions:
        tid = str(d["table_candidate"].get("candidate_id"))
        role = str(d.get("proposed_dimension_role"))
        vid = str(d["vector_candidate"].get("vector_id"))
        competing: List[dict[str, Any]] = []
        alternatives: List[dict[str, Any]] = []
        my_addr = str(d["vector_candidate"].get("address_hex") or "")
        my_id = d["decision_id"]

        if my_addr:
            for other in non_rejected_by_table_role_addr.get((tid, role, my_addr), ()):
                if other["decision_id"] == my_id:
                    continue
                alternatives.append({
                    "decision_id": other["decision_id"],
                    "address_hex": other["vector_candidate"].get("address_hex"),
                    "score": other.get("score"),
                    "disposition": other.get("disposition"),
                    "kind": "alternate_interpretation_same_location",
                })
                if len(alternatives) >= 3:
                    break

        for other in non_rejected_by_table_role.get((tid, role), ()):
            if other["decision_id"] == my_id:
                continue
            other_addr = str(other["vector_candidate"].get("address_hex") or "")
            if other_addr and my_addr and other_addr == my_addr:
                continue
            competing.append({
                "decision_id": other["decision_id"],
                "address_hex": other["vector_candidate"].get("address_hex"),
                "score": other.get("score"),
                "disposition": other.get("disposition"),
                "kind": "competing_vector_for_same_table_dimension",
            })
            if len(competing) >= 5:
                break

        if len(competing) < 5:
            for other in non_rejected_by_vector.get(vid, ()):
                if other["decision_id"] == my_id:
                    continue
                competing.append({
                    "decision_id": other["decision_id"],
                    "kind": "competing_table_or_role_for_same_vector",
                    "table_candidate_id": other["table_candidate"].get("candidate_id"),
                    "table_base_hex": other["table_candidate"].get("base_hex"),
                    "proposed_dimension_role": other.get("proposed_dimension_role"),
                    "score": other.get("score"),
                    "disposition": other.get("disposition"),
                })
                if len(competing) >= 5:
                    break

        d["competing_associations"] = competing[:5]
        d["alternative_interpretations"] = alternatives[:3]
        if d.get("disposition") != "rejected":
            vec_role_scores = scores_by_vector_role.get((vid, role))
            if vec_role_scores and len(vec_role_scores) >= 2:
                my_score = float(d.get("score") or 0.0)
                pos = bisect_left(vec_role_scores, my_score)
                has_tie = (
                    (pos > 0 and abs(my_score - vec_role_scores[pos - 1]) <= ambiguity_margin)
                    or (pos + 1 < len(vec_role_scores) and abs(vec_role_scores[pos + 1] - my_score) <= ambiguity_margin)
                )
                if has_tie:
                    d["disposition"] = "ambiguous"
                    if "competing_association_tied" not in d["reason_codes"]:
                        d["reason_codes"].append("competing_association_tied")

    disposition_counts: Dict[str, int] = {k: 0 for k in ("accepted", "provisional", "ambiguous", "rejected", "abstained")}
    for d in decisions:
        disposition_counts[d.get("disposition", "abstained")] = disposition_counts.get(d.get("disposition", "abstained"), 0) + 1
    resolution_counts: Dict[str, int] = {k: 0 for k in ("selected", "ambiguous", "abstained")}
    for r in resolutions.values():
        resolution_counts[r.get("status", "abstained")] = resolution_counts.get(r.get("status", "abstained"), 0) + 1
    return {
        "schema": BINDING_DECISIONS_SCHEMA,
        "output_schema_version": "1.0.0",
        "summary": {
            "total_decisions": len(decisions),
            "table_candidates_with_decisions": len({d["table_candidate"].get("candidate_id") for d in decisions}),
            "vector_candidates_with_decisions": len({d["vector_candidate"].get("vector_id") for d in decisions}),
            "decisions_by_disposition": disposition_counts,
            "dimension_resolution_count": len(resolutions),
            "dimension_resolutions_by_status": resolution_counts,
            "table_provider_counts": dict(sorted({
                str(p): sum(1 for d in decisions if p in (d["table_candidate"].get("providers") or []))
                for p in {p for d in decisions for p in (d["table_candidate"].get("providers") or [])}
            }.items())),
        },
        "dimension_resolutions": resolutions,
        "decisions": decisions,
        "evidence_policy": {
            "address_extent_and_consumer_not_double_counted": True,
            "duplicate_provider_evidence_not_double_counted": True,
            "proximity_sufficient_by_itself": False,
            "single_axis_winner_forced": False,
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
        },
    }


def load_table_binding_decisions(path: Any) -> dict[str, Any]:
    """Durable loader for downstream consumers of table binding decisions."""
    import json
    from pathlib import Path

    p = Path(path)
    if not p.is_file():
        return {
            "schema": BINDING_DECISIONS_SCHEMA,
            "present": False,
            "path": str(p),
            "summary": {"total_decisions": 0, "decisions_by_disposition": {}},
            "decisions": [],
        }
    doc = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(doc, dict) or doc.get("schema") != BINDING_DECISIONS_SCHEMA:
        raise ValueError(f"Unsupported table binding decisions schema in {p}")
    doc = dict(doc)
    doc["present"] = True
    doc["path"] = str(p)
    return doc


def selected_table_bindings_by_vector(decisions_doc: Mapping[str, Any]) -> Dict[str, List[dict[str, Any]]]:
    """Index accepted/provisional decisions by vector id for downstream use."""
    out: Dict[str, List[dict[str, Any]]] = defaultdict(list)
    for d in (decisions_doc or {}).get("decisions") or ():
        if isinstance(d, Mapping) and d.get("disposition") in ("accepted", "provisional"):
            vid = str((d.get("vector_candidate") or {}).get("vector_id") or "")
            if vid:
                out[vid].append(dict(d))
    return dict(out)


def _norm_hex_key(value: Any) -> str:
    if value is None or isinstance(value, bool):
        return ""
    if isinstance(value, int):
        return f"0X{value:05X}"
    s = str(value).strip()
    if not s:
        return ""
    try:
        return f"0X{int(s, 16 if s.lower().startswith('0x') else 10):05X}"
    except ValueError:
        return s.upper()


def index_table_binding_decisions(decisions_doc: Optional[Mapping[str, Any]]) -> dict[str, Any]:
    """Index sh705x-table-binding-decisions-v1 by candidate_id, base_hex and role."""
    if not isinstance(decisions_doc, Mapping):
        return {
            "present": False,
            "by_cid_role": {},
            "by_base_role": {},
            "resolutions_by_cid_role": {},
            "resolutions_by_base_role": {},
            "table_bases": {},
            "summary": {},
        }
    by_cid_role: Dict[Tuple[str, str], List[dict[str, Any]]] = defaultdict(list)
    by_base_role: Dict[Tuple[str, str], List[dict[str, Any]]] = defaultdict(list)
    cid_to_base: Dict[str, str] = {}
    table_bases: Dict[str, List[dict[str, Any]]] = defaultdict(list)

    for raw in decisions_doc.get("decisions") or ():
        if not isinstance(raw, Mapping):
            continue
        tc = raw.get("table_candidate") or {}
        cid = str(tc.get("candidate_id") or "")
        base_key = _norm_hex_key(tc.get("base_hex"))
        role = str(raw.get("proposed_dimension_role") or "")
        if not role:
            continue
        dec = dict(raw)
        if cid:
            by_cid_role[(cid, role)].append(dec)
            if base_key:
                cid_to_base[cid] = base_key
        if base_key:
            by_base_role[(base_key, role)].append(dec)
            table_bases[base_key].append(dec)

    res_by_cid_role: Dict[Tuple[str, str], dict[str, Any]] = {}
    res_by_base_role: Dict[Tuple[str, str], List[dict[str, Any]]] = defaultdict(list)
    raw_res = decisions_doc.get("dimension_resolutions") or {}
    if isinstance(raw_res, Mapping):
        for td_key, res in raw_res.items():
            if not isinstance(res, Mapping) or ":" not in str(td_key):
                continue
            tid, role = str(td_key).rsplit(":", 1)
            r_dict = dict(res)
            res_by_cid_role[(tid, role)] = r_dict
            base_key = cid_to_base.get(tid)
            if not base_key and "0x" in tid.lower():
                for part in tid.split(":"):
                    if part.lower().startswith("0x"):
                        base_key = _norm_hex_key(part)
                        break
            if base_key:
                res_by_base_role[(base_key, role)].append(r_dict)

    return {
        "present": True,
        "schema": decisions_doc.get("schema"),
        "by_cid_role": dict(by_cid_role),
        "by_base_role": dict(by_base_role),
        "resolutions_by_cid_role": res_by_cid_role,
        "resolutions_by_base_role": dict(res_by_base_role),
        "table_bases": dict(table_bases),
        "summary": dict(decisions_doc.get("summary") or {}),
    }


def resolve_binding_for_candidate_dim(
    indexed: Optional[Mapping[str, Any]],
    *,
    candidate_id: Optional[str] = None,
    base_hex: Optional[str] = None,
    role: str = "axis1",
    ambiguity_margin: float = 0.10,
) -> dict[str, Any]:
    """Resolve durable binding decision state for one (table candidate, dimension role).

    Preserves alternatives and abstentions and never fabricates a winner when
    the binding decision is ambiguous, rejected or abstained.
    """
    if not indexed or not indexed.get("present"):
        return {
            "evaluated": False,
            "status": "not_evaluated",
            "disposition": "not_evaluated",
            "selected_decision": None,
            "decision_ids": [],
            "competing": [],
            "alternatives": [],
            "reason_codes": [],
            "contradictions": [],
        }

    cid = str(candidate_id or "")
    base_key = _norm_hex_key(base_hex)
    seen_ids: set[str] = set()
    matching: List[dict[str, Any]] = []
    for source_list in (
        (indexed.get("by_cid_role") or {}).get((cid, role), ()) if cid else (),
        (indexed.get("by_base_role") or {}).get((base_key, role), ()) if base_key else (),
    ):
        for dec in source_list:
            did = str(dec.get("decision_id") or "")
            if did and did in seen_ids:
                continue
            if did:
                seen_ids.add(did)
            matching.append(dec)

    dim_res = (indexed.get("resolutions_by_cid_role") or {}).get((cid, role)) if cid else None
    if dim_res is None and base_key:
        res_list = (indexed.get("resolutions_by_base_role") or {}).get((base_key, role), ())
        if len(res_list) == 1:
            dim_res = res_list[0]
        elif len(res_list) > 1:
            # Prefer ambiguous if any conflict, else selected if unique
            amb = [r for r in res_list if r.get("status") == "ambiguous"]
            sel = [r for r in res_list if r.get("status") == "selected"]
            dim_res = amb[0] if amb else (sel[0] if sel else res_list[0])

    if not matching and dim_res is None:
        return {
            "evaluated": False,
            "status": "not_evaluated",
            "disposition": "not_evaluated",
            "selected_decision": None,
            "decision_ids": [],
            "competing": [],
            "alternatives": [],
            "reason_codes": [],
            "contradictions": [],
        }

    viable = sorted(
        [d for d in matching if d.get("disposition") in ("accepted", "provisional")],
        key=lambda d: (float(d.get("score") or 0.0), d.get("disposition") == "accepted", str(d.get("decision_id") or "")),
        reverse=True,
    )
    ambiguous_decs = [d for d in matching if d.get("disposition") == "ambiguous"]
    reason_codes: List[str] = []
    contradictions: List[str] = []
    for d in matching:
        for rc in d.get("reason_codes") or ():
            if rc not in reason_codes:
                reason_codes.append(rc)
        for ct in d.get("contradictions") or ():
            if ct not in contradictions:
                contradictions.append(ct)

    dim_status = str((dim_res or {}).get("status") or "")
    selected_decision: Optional[dict[str, Any]] = None
    status = "abstained"
    disposition = "abstained"

    if dim_status == "ambiguous" or (ambiguous_decs and not viable):
        status = "ambiguous"
        disposition = "ambiguous"
    elif dim_status == "selected":
        sel_meta = (dim_res or {}).get("selected") or {}
        sel_addr = _norm_hex_key(sel_meta.get("address_hex"))
        sel_vid = str(sel_meta.get("vector_id") or "")
        # Verify the underlying decision wasn't downgraded to ambiguous by vector-level competition
        matched_sel = [
            d for d in viable
            if (sel_vid and str((d.get("vector_candidate") or {}).get("vector_id") or "") == sel_vid)
            or (sel_addr and _norm_hex_key((d.get("vector_candidate") or {}).get("address_hex")) == sel_addr)
        ]
        if matched_sel:
            selected_decision = matched_sel[0]
            status = "selected"
            disposition = str(selected_decision.get("disposition") or "accepted")
        elif any(
            (sel_vid and str((d.get("vector_candidate") or {}).get("vector_id") or "") == sel_vid)
            or (sel_addr and _norm_hex_key((d.get("vector_candidate") or {}).get("address_hex")) == sel_addr)
            for d in ambiguous_decs
        ):
            status = "ambiguous"
            disposition = "ambiguous"
        else:
            status = "abstained"
            disposition = "abstained"
    elif not dim_res and viable:
        by_addr: Dict[str, dict[str, Any]] = {}
        for d in viable:
            ak = _norm_hex_key((d.get("vector_candidate") or {}).get("address_hex")) or str(d.get("decision_id"))
            if ak not in by_addr or float(d.get("score") or 0.0) > float(by_addr[ak].get("score") or 0.0):
                by_addr[ak] = d
        ranked = sorted(by_addr.values(), key=lambda d: float(d.get("score") or 0.0), reverse=True)
        if len(ranked) > 1 and (float(ranked[0].get("score") or 0.0) - float(ranked[1].get("score") or 0.0)) <= ambiguity_margin:
            status = "ambiguous"
            disposition = "ambiguous"
        else:
            selected_decision = ranked[0]
            status = "selected"
            disposition = str(selected_decision.get("disposition") or "accepted")
    elif matching and all(d.get("disposition") == "rejected" for d in matching):
        status = "rejected"
        disposition = "rejected"
    else:
        status = "abstained"
        disposition = "abstained"

    sel_id = str(selected_decision.get("decision_id") or "") if selected_decision else ""
    sel_addr_key = _norm_hex_key((selected_decision.get("vector_candidate") or {}).get("address_hex")) if selected_decision else ""
    competing_out: List[dict[str, Any]] = []
    alternatives_out: List[dict[str, Any]] = []
    for d in matching:
        did = str(d.get("decision_id") or "")
        if did == sel_id:
            continue
        vc = d.get("vector_candidate") or {}
        d_addr_key = _norm_hex_key(vc.get("address_hex"))
        summary_entry = {
            "decision_id": did,
            "address_hex": vc.get("address_hex"),
            "element_type": vc.get("element_type"),
            "count": vc.get("count"),
            "disposition": d.get("disposition"),
            "score": d.get("score"),
            "reason_codes": list(d.get("reason_codes") or []),
        }
        if sel_addr_key and d_addr_key == sel_addr_key:
            alternatives_out.append(summary_entry)
        else:
            competing_out.append(summary_entry)

    return {
        "evaluated": True,
        "status": status,
        "disposition": disposition,
        "selected_decision": selected_decision,
        "decision_ids": [str(d.get("decision_id") or "") for d in matching if d.get("decision_id")],
        "competing": competing_out[:10],
        "alternatives": alternatives_out[:5],
        "reason_codes": reason_codes,
        "contradictions": contradictions,
    }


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

    summary = {
        "present": True,
        "path": str(path),
        "total": total,
        "selected": selected,
        "ambiguous": ambiguous,
        "abstained": abstained,
        "ncfc_matched_count": ncfc_matched,
        "selected_bindings_by_table": dict(selected_by_table),
    }
    # Durable table-binding decisions emitted next to axis_isolation.jsonl are
    # consumed automatically; they remain non-promoting structural provenance.
    decisions_path = path.with_name("table_binding_decisions.json")
    if decisions_path.is_file():
        try:
            decisions_doc = load_table_binding_decisions(decisions_path)
            decisions_by_vector = selected_table_bindings_by_vector(decisions_doc)
            summary["table_binding_decisions"] = {
                "present": True,
                "path": str(decisions_path),
                "summary": dict(decisions_doc.get("summary") or {}),
                "accepted_or_provisional_vector_count": len(decisions_by_vector),
                "is_target_proof": False,
            }
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            summary["table_binding_decisions"] = {
                "present": False,
                "path": str(decisions_path),
                "reason": f"invalid_decisions_artifact: {type(exc).__name__}",
            }
    return summary
