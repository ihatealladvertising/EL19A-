"""Persistent cross-ROM axis cluster registry (axis_cluster_registry/v1).

Builds a versioned, auditable family-level registry from address-independent
vector correspondence. Every cluster records explicit per-ROM membership and
preserves representation/conflict evidence without asserting target semantics,
table binding, or physical meaning.
"""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple


SCHEMA_VERSION = "axis_cluster_registry/v1"

# Correspondence classes from pattern_axis_discovery.CORRESPONDENCE_CLASSES,
# mapped to the non-promoting identity classes required by the evidence contract.
EXACT_PAYLOAD_IDENTITY = "exact_payload_identity"
COMPATIBLE_RAW_REPRESENTATION = "compatible_raw_representation"
AFFINE_NORMALIZED_CORRESPONDENCE = "affine_normalized_correspondence"
SHAPE_ONLY_CORRESPONDENCE = "shape_only_correspondence"
CONFLICTING_INTERPRETATION = "conflicting_interpretation"
UNAVAILABLE_OBSERVATION = "unavailable_observation"

_CLASS_TO_IDENTITY: Dict[str, str] = {
    "EXACT_RAW_TYPED": EXACT_PAYLOAD_IDENTITY,
    "EXACT_RAW_COMPATIBLE_ALTERNATE_DECL": COMPATIBLE_RAW_REPRESENTATION,
    "AFFINE_NORMALIZED_MATCH": AFFINE_NORMALIZED_CORRESPONDENCE,
    "NORMALIZED_SHAPE_OR_NONLINEAR_ONLY": SHAPE_ONLY_CORRESPONDENCE,
    "PARTIAL_SUBSEQUENCE_MATCH": SHAPE_ONLY_CORRESPONDENCE,
    "MORPHOLOGY_ONLY_CANDIDATE": SHAPE_ONLY_CORRESPONDENCE,
    "NO_MATCH_OR_UNAVAILABLE": UNAVAILABLE_OBSERVATION,
}

_IDENTITY_TO_CLUSTER_KIND = {
    EXACT_PAYLOAD_IDENTITY: "exact",
    COMPATIBLE_RAW_REPRESENTATION: "compatible",
    AFFINE_NORMALIZED_CORRESPONDENCE: "affine",
    SHAPE_ONLY_CORRESPONDENCE: "shape",
    CONFLICTING_INTERPRETATION: "conflict",
    UNAVAILABLE_OBSERVATION: "unavailable",
}


def _lower_sha(value: Any) -> Optional[str]:
    text = str(value or "").strip().lower()
    return text or None


def _int_or_none(value: Any) -> Optional[int]:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _stable_digest(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _vector_width_bits(vec: Mapping[str, Any]) -> Optional[int]:
    width = _int_or_none(vec.get("element_width_bytes"))
    if width is None:
        text = str(vec.get("element_type") or vec.get("storage_type") or vec.get("type") or "").lower()
        for suffix, bits in (("32", 32), ("16", 16), ("8", 8)):
            if text.endswith(suffix):
                return bits
        return None
    return width * 8


def _member_summary(
    rom_sha: str,
    vec: Mapping[str, Any],
    *,
    rom_label: Optional[str] = None,
) -> dict[str, Any]:
    """Preserve per-ROM address, width, count, encoding, and source provenance."""
    return {
        "rom_sha256": rom_sha,
        "rom_label": rom_label,
        "vector_id": vec.get("vector_id") or vec.get("record_id") or vec.get("axis_id"),
        "address": vec.get("address"),
        "address_hex": vec.get("address_hex"),
        "address_space": vec.get("address_space") or "file_offset",
        "file_offset": vec.get("address") if (vec.get("address_space") or "file_offset") == "file_offset" else vec.get("file_offset"),
        "element_type": vec.get("element_type") or vec.get("storage_type") or vec.get("type"),
        "width_bits": _vector_width_bits(vec),
        "count": vec.get("count") if vec.get("count") is not None else len(vec.get("raw_values") or ()),
        "byte_order": vec.get("byte_order") or "big_endian",
        "signedness": vec.get("signedness"),
        "encoding": vec.get("encoding") or vec.get("element_type") or vec.get("storage_type") or vec.get("type"),
        "payload_sha256": _lower_sha(vec.get("payload_sha256")),
        "orientation": vec.get("monotonicity") or vec.get("orientation"),
        "input_path": vec.get("input_path"),
        "container_sha256": _lower_sha(vec.get("container_sha256")),
        "source_family": vec.get("source_family") or vec.get("provenance") or "pattern",
        "is_target_proof": False,
    }


def _conflicts_for_members(members: Sequence[Mapping[str, Any]]) -> List[str]:
    conflicts: List[str] = []
    for field, label in (
        ("count", "mixed_point_counts"),
        ("element_type", "mixed_element_types"),
        ("width_bits", "mixed_widths"),
        ("byte_order", "mixed_byte_orders"),
        ("orientation", "mixed_orientations"),
    ):
        if len({str(m.get(field)) for m in members if m.get(field) is not None}) > 1:
            if label not in conflicts:
                conflicts.append(label)
    if len({m.get("address_space") or "file_offset" for m in members}) > 1:
        conflicts.append("mixed_address_spaces")
    return sorted(conflicts)


def _consensus(members: Sequence[Mapping[str, Any]], field: str) -> Any:
    values = sorted({str(m.get(field)) for m in members if m.get(field) is not None})
    return values[0] if len(values) == 1 else None


def _new_cluster(
    *,
    identity_class: str,
    members: Sequence[Mapping[str, Any]],
    basis: str,
    cluster_key: str,
    correspondence_classes: Iterable[str] = (),
) -> dict[str, Any]:
    members = sorted(
        members,
        key=lambda m: (
            str(m.get("rom_sha256") or ""),
            str(m.get("vector_id") or ""),
            str(m.get("address") or ""),
        ),
    )
    conflicts = _conflicts_for_members(members)
    if identity_class == CONFLICTING_INTERPRETATION and not conflicts:
        conflicts.append("conflicting_correspondence_classes")

    cluster_key_digest = _stable_digest(cluster_key)
    kind = _IDENTITY_TO_CLUSTER_KIND.get(identity_class, "unresolved")
    return {
        "cluster_id": f"cluster:{kind}:{cluster_key_digest[:12]}",
        "cluster_basis": basis,
        "identity_class": identity_class,
        "cluster_key": cluster_key,
        "payload_sha256": _consensus(members, "payload_sha256"),
        "members": [dict(m) for m in members],
        "rom_membership": [
            {
                "rom_sha256": m.get("rom_sha256"),
                "rom_label": m.get("rom_label"),
                "vector_id": m.get("vector_id"),
                "address": m.get("address"),
                "address_hex": m.get("address_hex"),
            }
            for m in members
        ],
        "member_count": len(members),
        "distinct_rom_count": len({m.get("rom_sha256") for m in members if m.get("rom_sha256")}),
        "consensus_count": _consensus(members, "count"),
        "consensus_element_type": _consensus(members, "element_type"),
        "consensus_width_bits": _consensus(members, "width_bits"),
        "correspondence_classes": sorted(set(correspondence_classes)),
        "conflicts": conflicts,
        "is_target_proof": False,
        "semantic_equivalence_asserted": False,
        "table_binding_established": False,
    }


def _node_key(source: Mapping[str, Any], fallback_rom_sha: str = "") -> Tuple[str, str, str]:
    rom_sha = _lower_sha(source.get("image_sha256")) or _lower_sha(fallback_rom_sha) or ""
    vector_id = str(source.get("vector_id") or source.get("address_hex") or source.get("address") or "")
    return (rom_sha, vector_id, str(source.get("payload_sha256") or "").lower())


def build_unavailable_axis_cluster_registry(
    *,
    status: str = "not_requested",
    reason: str = "",
    target_rom_sha256: Optional[str] = None,
) -> dict[str, Any]:
    """Emit an explicit empty registry when comparison was absent or unavailable."""
    return {
        "schema_version": SCHEMA_VERSION,
        "status": status,
        "reason": reason,
        "target_rom_sha256": _lower_sha(target_rom_sha256),
        "rom_count": 0,
        "cluster_count": 0,
        "clusters": [],
        "unavailable_observations": [],
        "correspondence_summary": {},
        "is_target_proof": False,
        "semantic_equivalence_asserted": False,
        "table_binding_established": False,
    }


def build_axis_cluster_registry(
    vectors_by_rom: Mapping[str, Sequence[Mapping[str, Any]]],
    *,
    correspondence_results: Optional[Sequence[Mapping[str, Any]]] = None,
    status: Optional[str] = None,
    reason: str = "",
    target_rom_sha256: Optional[str] = None,
    rom_labels: Optional[Mapping[str, str]] = None,
) -> dict[str, Any]:
    """Cluster vectors across ROMs using explicit, non-promoting correspondence classes.

    ``vectors_by_rom`` supplies per-ROM observation metadata. ``correspondence_results``
    are address-independent pairwise results from
    ``classify_cross_rom_vector_correspondence``. Exact payload groups remain stable
    by payload SHA; other classes use a deterministic digest of ordered membership.
    """
    vectors_by_rom = dict(vectors_by_rom or {})
    rom_labels = dict(rom_labels or {})
    target_sha = _lower_sha(target_rom_sha256)
    if not vectors_by_rom:
        return build_unavailable_axis_cluster_registry(
            status=status or "empty",
            reason=reason or "no_vectors_emitted",
            target_rom_sha256=target_sha,
        )

    nodes: Dict[Tuple[str, str, str], Tuple[str, Mapping[str, Any]]] = {}
    for rom_sha, vectors in sorted(vectors_by_rom.items()):
        norm_rom_sha = _lower_sha(rom_sha) or str(rom_sha)
        for idx, vec in enumerate(vectors or ()):
            source = dict(vec)
            node = _node_key(
                {
                    **source,
                    "image_sha256": source.get("target_rom_sha256") or source.get("image_sha256") or norm_rom_sha,
                },
                norm_rom_sha,
            )
            if node in nodes:
                # Preserve repeated same-payload vectors as distinct memberships.
                disambiguator = f"{node[1]}#{idx}"
                node = (node[0], disambiguator, node[2])
                source["vector_id"] = disambiguator
            nodes[node] = (norm_rom_sha, source)

    clusters: Dict[str, dict[str, Any]] = {}
    unavailable: List[dict[str, Any]] = []
    class_counts: Dict[str, int] = defaultdict(int)

    def _upsert(
        *,
        identity_class: str,
        node_keys: Sequence[Tuple[str, str, str]],
        basis: str,
        cluster_key: str,
        correspondence_class: str,
    ) -> None:
        unique_keys = sorted(set(node_keys))
        members = [_member_summary(*nodes[k], rom_label=rom_labels.get(nodes[k][0])) for k in unique_keys if k in nodes]
        if not members:
            return
        if len(members) < 2:
            conflicts = _conflicts_for_members(members)
            if not conflicts and identity_class != UNAVAILABLE_OBSERVATION:
                return
        else:
            conflicts = _conflicts_for_members(members)
        source_identity = identity_class
        if identity_class == COMPATIBLE_RAW_REPRESENTATION:
            # Alternate declarations are the reason for this class, not a conflict.
            conflicts = []
        effective_class = identity_class
        if conflicts and identity_class not in (CONFLICTING_INTERPRETATION, UNAVAILABLE_OBSERVATION):
            # Conflicts are explicit annotations; the observed correspondence
            # class remains intact and is never promoted to stronger identity.
            basis = f"{basis};conflicting_interpretation_reported"

        # Exact payload clusters keep their long-standing stable identity even
        # when their members carry conflicting decoded interpretations.
        if source_identity == EXACT_PAYLOAD_IDENTITY:
            sha = _lower_sha(cluster_key)
            cluster_id = f"cluster:exact:{sha[:12] if sha else _stable_digest(cluster_key)[:12]}"
        else:
            cluster_id = ""
        existing = None
        if cluster_id and cluster_id in clusters:
            existing = clusters[cluster_id]
        else:
            for candidate in clusters.values():
                if candidate["identity_class"] == effective_class and candidate["cluster_key"] == cluster_key:
                    existing = candidate
                    break
        if existing is None:
            cluster = _new_cluster(
                identity_class=effective_class,
                members=members,
                basis=basis,
                cluster_key=cluster_key,
                correspondence_classes=[correspondence_class],
            )
            if cluster_id:
                cluster["cluster_id"] = cluster_id
            clusters[cluster["cluster_id"]] = cluster
        else:
            seen = {(m.get("rom_sha256"), m.get("vector_id"), m.get("address")) for m in existing["members"]}
            for member in members:
                key = (member.get("rom_sha256"), member.get("vector_id"), member.get("address"))
                if key not in seen:
                    existing["members"].append(member)
                    seen.add(key)
            existing["members"] = sorted(
                existing["members"],
                key=lambda m: (
                    str(m.get("rom_sha256") or ""),
                    str(m.get("vector_id") or ""),
                    str(m.get("address") or ""),
                ),
            )
            existing["member_count"] = len(existing["members"])
            existing["distinct_rom_count"] = len({m.get("rom_sha256") for m in existing["members"] if m.get("rom_sha256")})
            existing["conflicts"] = sorted(set(existing["conflicts"]) | set(_conflicts_for_members(existing["members"])))
            existing["correspondence_classes"] = sorted(set(existing["correspondence_classes"]) | {correspondence_class})
            existing["consensus_count"] = _consensus(existing["members"], "count")
            existing["consensus_element_type"] = _consensus(existing["members"], "element_type")
            existing["consensus_width_bits"] = _consensus(existing["members"], "width_bits")
            existing["payload_sha256"] = _consensus(existing["members"], "payload_sha256")

    # Always create exact-payload family records so a single-ROM run still emits
    # explicit membership evidence with non-promotion flags.
    exact_groups: Dict[str, List[Tuple[str, str, str]]] = defaultdict(list)
    for node in sorted(nodes):
        sha = _lower_sha(node[2])
        if sha:
            exact_groups[sha].append(node)
    for sha, node_keys in sorted(exact_groups.items()):
        _upsert(
            identity_class=EXACT_PAYLOAD_IDENTITY,
            node_keys=node_keys,
            basis="exact_payload_sha256",
            cluster_key=sha,
            correspondence_class="EXACT_RAW_TYPED",
        )
        class_counts[EXACT_PAYLOAD_IDENTITY] += 1

    pair_identities: Dict[Tuple[Tuple[str, str, str], ...], set[str]] = defaultdict(set)
    for result in correspondence_results or ():
        class_counts["comparison_count"] += 1
        for pair in result.get("pairs") or ():
            cls = str(pair.get("correspondence_class") or "NO_MATCH_OR_UNAVAILABLE")
            identity = _CLASS_TO_IDENTITY.get(cls, CONFLICTING_INTERPRETATION)
            class_counts[cls] += 1
            source_a = pair.get("source_a") or {}
            source_b = pair.get("source_b") or {}
            key_a = _node_key(source_a)
            key_b = _node_key(source_b)
            if key_a not in nodes or key_b not in nodes:
                # Pairwise output may carry translated source ids; recover by rom+address.
                def _recover(source: Mapping[str, Any]) -> Optional[Tuple[str, str, str]]:
                    rom = _lower_sha(source.get("image_sha256"))
                    address = str(source.get("address_hex") or source.get("address") or "")
                    for node in nodes:
                        if node[0] == rom and (node[1] == address or node[1].startswith(address)):
                            return node
                    return None

                key_a = _recover(source_a) or key_a
                key_b = _recover(source_b) or key_b
            if identity == UNAVAILABLE_OBSERVATION:
                unavailable.append({
                    "correspondence_class": cls,
                    "transform": pair.get("transform") or {},
                    "source_a": _member_summary(*nodes[key_a], rom_label=rom_labels.get(nodes[key_a][0])) if key_a in nodes else dict(source_a),
                    "source_b": _member_summary(*nodes[key_b], rom_label=rom_labels.get(nodes[key_b][0])) if key_b in nodes else dict(source_b),
                    "is_target_proof": False,
                    "semantic_equivalence_asserted": False,
                })
                continue

            if identity == EXACT_PAYLOAD_IDENTITY:
                sha = _lower_sha(source_a.get("payload_sha256")) or _lower_sha(source_b.get("payload_sha256")) or _stable_digest([key_a, key_b])
                cluster_key = sha
                basis = "exact_payload_sha256"
            elif identity == COMPATIBLE_RAW_REPRESENTATION:
                cluster_key = _stable_digest({
                    "values_sha256": _lower_sha(source_a.get("payload_sha256")) or _lower_sha(source_b.get("payload_sha256")),
                    "nodes": [list(key_a), list(key_b)],
                })
                basis = "compatible_raw_representation_alternate_declaration"
            elif identity == AFFINE_NORMALIZED_CORRESPONDENCE:
                cluster_key = _stable_digest({"nodes": [list(key_a), list(key_b)], "transform": pair.get("transform") or {}})
                basis = "affine_normalized_correspondence"
            else:
                cluster_key = _stable_digest({"nodes": [list(key_a), list(key_b)]})
                basis = "shape_only_correspondence"

            _upsert(
                identity_class=identity,
                node_keys=[key_a, key_b],
                basis=basis,
                cluster_key=cluster_key,
                correspondence_class=cls,
            )
            pair_identities[tuple(sorted({key_a, key_b}))].add(identity)

    # A single pair that is reported under incompatible identity classes is a
    # conflict record, not a stronger match and not target proof.
    for pair_key, identities in sorted(pair_identities.items()):
        if len(identities) < 2:
            continue
        _upsert(
            identity_class=CONFLICTING_INTERPRETATION,
            node_keys=list(pair_key),
            basis="conflicting_correspondence_classes",
            cluster_key=_stable_digest({"nodes": [list(k) for k in pair_key], "identities": sorted(identities)}),
            correspondence_class="CONFLICTING_INTERPRETATION",
        )

    ordered_clusters = sorted(
        clusters.values(),
        key=lambda c: (
            c["identity_class"],
            c["cluster_id"],
            str(c.get("cluster_key") or ""),
        ),
    )
    ordered_clusters.sort(
        key=lambda c: 0 if c["identity_class"] == EXACT_PAYLOAD_IDENTITY else 1,
    )
    return {
        "schema_version": SCHEMA_VERSION,
        "status": status or "available",
        "reason": reason,
        "target_rom_sha256": target_sha,
        "rom_count": len(vectors_by_rom),
        "cluster_count": len(ordered_clusters),
        "clusters": ordered_clusters,
        "unavailable_observations": unavailable,
        "correspondence_summary": dict(sorted(class_counts.items())),
        "is_target_proof": False,
        "semantic_equivalence_asserted": False,
        "table_binding_established": False,
    }


__all__ = [
    "AFFINE_NORMALIZED_CORRESPONDENCE",
    "COMPATIBLE_RAW_REPRESENTATION",
    "CONFLICTING_INTERPRETATION",
    "EXACT_PAYLOAD_IDENTITY",
    "SCHEMA_VERSION",
    "SHAPE_ONLY_CORRESPONDENCE",
    "UNAVAILABLE_OBSERVATION",
    "build_axis_cluster_registry",
    "build_unavailable_axis_cluster_registry",
]
