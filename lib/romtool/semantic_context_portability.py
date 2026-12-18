"""Generic per-ROM semantic-context adapter.

Separates portable query/reader evidence from ROM-specific overlays. The pure
SH705x binary context (function boundaries, callsites, RAM reads/writes, GBR
bases, direct-reader observations, query signatures) is generic. Hash-pinned
EL19A INDEX tables, the V3 axis/query register, the EL19A helper-axis
multiplier crosswalk, and exact EL19A call PCs are ROM-specific overlays and
are never inferred for another ROM.
"""

from __future__ import annotations

from typing import Any, Mapping, Optional

from lib.romtool.query_site import SCHEMA_VERSION as QUERY_SITE_SCHEMA_VERSION
from lib.romtool.query_site import normalize_query_sites


ADAPTER_SCHEMA_VERSION = "semantic_context_adapter/v1"

GENERIC_CONTEXT_FEATURES = {
    "binary_function_context": "Function starts, literal-pool filtering, GBR bases, RAM read/write maps",
    "callsite_context": "Call PC, helper kind, call form, CFG branch path and argument state",
    "direct_reader_observation": "CPU-read table/axis operands with width, count, encoding and source hash",
    "query_signature": "Address-independent query RAM sets and index expressions",
    "cross_rom_correspondence": "Payload/affine/shape-only classes with explicit non-promotion flags",
}

ROM_SPECIFIC_CONTEXT_FEATURES = {
    "el19a_index_semantic_tables": "Hash-validated EL19A OBD/Consult/DTC/MMIO/GBR INDEX joins",
    "el19a_axis_query_register_v3": "Pinned EL19A per-map/dimension/callsite axis-query rows",
    "el19a_helper_axis_crosswalk_v3": "Pinned EL19A helper multiplier and query-domain formulas",
    "exact_callsite_pins": "Exact EL19A call PCs and map addresses; do not transfer to another ROM",
}


def build_portable_query_context(
    catalogue: Mapping[str, Any],
    *,
    target_rom_sha256: Optional[str] = None,
    processor_profile: Optional[str] = None,
    overlay_context: Optional[Mapping[int, Mapping[str, Any]]] = None,
) -> dict[str, Any]:
    """Build a portable `query_site/v1` map and explicit portability classification."""
    observations = list(catalogue.get("observations") or []) + list(
        catalogue.get("direct_reader_observations") or []
    )
    context_by_address = normalize_query_sites(observations, overlay_context=overlay_context)
    address_count = len(context_by_address)
    site_count = sum(len(ctx.get("query_sites") or ()) for ctx in context_by_address.values())
    unknown_count = sum(1 for ctx in context_by_address.values() if ctx.get("unknown_semantics"))
    return {
        "schema_version": ADAPTER_SCHEMA_VERSION,
        "query_site_schema_version": QUERY_SITE_SCHEMA_VERSION,
        "target_rom_sha256": str(target_rom_sha256 or "").lower() or None,
        "processor_profile": processor_profile,
        "status": "available" if observations or overlay_context else "empty",
        "generic_context_features": dict(sorted(GENERIC_CONTEXT_FEATURES.items())),
        "rom_specific_context_features": dict(sorted(ROM_SPECIFIC_CONTEXT_FEATURES.items())),
        "overlay_policy": {
            "rom_specific_overlays_require_explicit_pinned_input": True,
            "el19a_hash_gate_not_applied_to_generic_observations": True,
            "unknown_semantics_preserved": True,
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
        },
        "summary": {
            "observation_count": len(observations),
            "address_count": address_count,
            "query_site_count": site_count,
            "unknown_semantics_address_count": unknown_count,
        },
        "context_by_address": context_by_address,
        "is_target_proof": False,
        "semantic_equivalence_asserted": False,
    }


__all__ = [
    "ADAPTER_SCHEMA_VERSION",
    "GENERIC_CONTEXT_FEATURES",
    "ROM_SPECIFIC_CONTEXT_FEATURES",
    "build_portable_query_context",
]
