"""Persistent cross-ROM axis cluster registry (axis_cluster_registry/v1).

Upgrades pairwise cross-ROM vector correspondence into a family-level
cluster registry keyed by stable `cluster_id`s, counting distinct decoded
ROMs and preserving conflicts without promoting semantic proof.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, Iterable, List, Mapping, Sequence


SCHEMA_VERSION = "axis_cluster_registry/v1"


def build_axis_cluster_registry(
    vectors_by_rom: Mapping[str, Sequence[Mapping[str, Any]]],
) -> dict[str, Any]:
    """Cluster vectors across multiple ROMs by exact payload or shape family."""
    exact_groups: Dict[str, List[tuple[str, Mapping[str, Any]]]] = defaultdict(list)

    for rom_sha, vectors in sorted(vectors_by_rom.items()):
        for vec in vectors:
            sha = str(vec.get("payload_sha256") or "").lower()
            if sha:
                exact_groups[sha].append((rom_sha, vec))

    clusters: List[dict[str, Any]] = []
    for sha, members in sorted(exact_groups.items()):
        distinct_roms = sorted({rom_sha for rom_sha, _ in members})
        counts = sorted({int(v.get("count") or 0) for _, v in members})
        types = sorted({str(v.get("element_type") or "") for _, v in members})
        orients = sorted({str(v.get("monotonicity") or v.get("orientation") or "") for _, v in members})

        conflicts: List[str] = []
        if len(counts) > 1:
            conflicts.append("mixed_point_counts")
        if len(types) > 1:
            conflicts.append("mixed_element_types")
        if len(orients) > 1:
            conflicts.append("mixed_orientations")

        clusters.append({
            "cluster_id": f"cluster:exact:{sha[:12]}",
            "cluster_basis": "exact_payload_sha256",
            "payload_sha256": sha,
            "distinct_rom_count": len(distinct_roms),
            "rom_sha256s": distinct_roms,
            "member_count": len(members),
            "consensus_count": counts[0] if len(counts) == 1 else None,
            "consensus_element_type": types[0] if len(types) == 1 else None,
            "conflicts": conflicts,
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
        })

    return {
        "schema_version": SCHEMA_VERSION,
        "rom_count": len(vectors_by_rom),
        "cluster_count": len(clusters),
        "clusters": clusters,
    }
