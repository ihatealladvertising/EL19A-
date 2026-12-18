"""Portable QuerySite adapter for Nissan ROM reader/query context.

Normalizes generic RAM/register/symbol/direct-reader observations and optional
per-ROM overlays into `query_site/v1` records keyed by target address. Unknown
semantics stay unknown; no semantic name, unit, or physical conversion is
fabricated from address, index expression, donor match, or shape alone.
"""

from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional, Sequence


SCHEMA_VERSION = "query_site/v1"


def _as_text(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _as_confidence(value: Any) -> Optional[float]:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _append_unique(bucket: List[Any], value: Any) -> None:
    if value is not None and value not in bucket:
        bucket.append(value)


def _normalize_overlay(overlay: Mapping[str, Any]) -> dict[str, Any]:
    """Normalize native, EL19A-style, or generic per-ROM overlays without promotion."""
    result: dict[str, Any] = {}
    for key in (
        "function",
        "function_ea",
        "callsite",
        "call_pc",
        "query_source",
        "source_kind",
        "index_expr",
        "index_expression",
        "index_expr_provenance",
        "index_expression_provenance",
        "reader_kind",
        "reader_function",
        "consumer_function",
        "reader_consumer_relationship",
        "axis_role",
        "query_domain_transform",
        "query_domain_status",
        "query_domain_range",
        "query_domain_unit",
        "confidence",
        "evidence_source",
        "evidence_class",
    ):
        if key in overlay and overlay.get(key) is not None:
            result[key] = overlay.get(key)
    if "confidence" in result:
        result["confidence"] = _as_confidence(result["confidence"])
    result["is_target_proof"] = False
    result["semantic_equivalence_asserted"] = False
    return result


def normalize_query_sites(
    observations: Sequence[Mapping[str, Any]] = (),
    *,
    overlay_context: Optional[Mapping[int, Mapping[str, Any]]] = None,
) -> Dict[int, dict[str, Any]]:
    """Build a portable `context_by_address` map from observations and optional overlays."""
    by_addr: Dict[int, dict[str, Any]] = {}

    def _ensure(addr: int) -> dict[str, Any]:
        if addr not in by_addr:
            by_addr[addr] = {
                "schema_version": SCHEMA_VERSION,
                "address": addr,
                "functions": [],
                "callsites": [],
                "query_sources": [],
                "query_sites": [],
                "overlays": [],
                "unknown_semantics": True,
                "is_target_proof": False,
                "semantic_equivalence_asserted": False,
            }
        return by_addr[addr]

    for obs in observations or ():
        base = obs.get("base")
        if base is None:
            continue
        addr = int(base)
        entry = _ensure(addr)

        function = _as_text(obs.get("function") or obs.get("function_ea") or obs.get("callsite_function"))
        _append_unique(entry["functions"], function)
        callsite = _as_text(obs.get("callsite") or obs.get("call_pc") or obs.get("call_id") or obs.get("pc"))
        _append_unique(entry["callsites"], callsite)

        query_source = _as_text(
            obs.get("ram_signal")
            or obs.get("query_source")
            or obs.get("query_ram_addrs_hex")
            or obs.get("source_kind")
        )
        _append_unique(entry["query_sources"], query_source)

        index_expr = _as_text(obs.get("index_expr") or obs.get("index_expression"))
        index_provenance = _as_text(
            obs.get("index_expr_provenance")
            or obs.get("index_expression_provenance")
            or obs.get("argument_evidence_method")
        )
        reader = _as_text(obs.get("reader_function") or obs.get("reader_kind") or obs.get("helper_kind"))
        consumer = _as_text(obs.get("consumer_function") or obs.get("function") or function or obs.get("callsite"))
        relationship = _as_text(
            obs.get("reader_consumer_relationship")
            or (f"{reader}->{consumer}" if reader and consumer else None)
        )
        domain_transform = _as_text(
            obs.get("query_domain_transform")
            or obs.get("query_transform")
            or obs.get("reader_multiplier_evidence")
        )
        domain_range = _as_text(obs.get("query_domain_range") or obs.get("query_domain"))
        domain_status = _as_text(obs.get("query_domain_status") or "unknown")
        evidence_source = _as_text(
            obs.get("evidence_source")
            or obs.get("evidence_class")
            or obs.get("call_event_source")
            or obs.get("argument_evidence_method")
        )

        site = {
            # Backwards-compatible scalar fields consumed by axis_isolation.
            "source_kind": _as_text(obs.get("source_kind")) or ("ram_reg" if query_source else "unresolved"),
            "helper_kind": _as_text(obs.get("helper_kind")),
            "axis_role": _as_text(obs.get("axis_role")),
            "index_expr": index_expr,
            "width": obs.get("width") if obs.get("width") is not None else obs.get("element_width_bytes"),
            # Unknown confidence stays unknown instead of becoming a fabricated score.
            "confidence": _as_confidence(obs.get("confidence")),
            "evidence_ref": callsite,
            # Explicit portable context fields.
            "function": function,
            "callsite": callsite,
            "query_source": query_source,
            "index_expression": index_expr,
            "index_expression_provenance": index_provenance,
            "reader": reader,
            "consumer": consumer,
            "reader_consumer_relationship": relationship,
            "query_domain_transform": domain_transform,
            "query_domain_range": domain_range,
            "query_domain_status": domain_status,
            "evidence_source": evidence_source,
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
        }
        entry["query_sites"].append(site)
        if any(
            site[key] is not None
            for key in (
                "function",
                "callsite",
                "query_source",
                "index_expression",
                "index_expression_provenance",
                "reader_consumer_relationship",
                "axis_role",
                "query_domain_transform",
                "query_domain_range",
                "evidence_source",
            )
        ):
            entry["unknown_semantics"] = False

    for addr, ctx in (overlay_context or {}).items():
        entry = _ensure(int(addr))
        normalized = _normalize_overlay(ctx)
        entry["overlays"].append(normalized)
        for key, bucket in (
            ("function", entry["functions"]),
            ("function_ea", entry["functions"]),
            ("callsite", entry["callsites"]),
            ("call_pc", entry["callsites"]),
            ("query_source", entry["query_sources"]),
            ("source_kind", entry["query_sources"]),
        ):
            _append_unique(bucket, _as_text(normalized.get(key)))
        for key in (
            "index_expr",
            "index_expression",
            "index_expr_provenance",
            "index_expression_provenance",
            "reader_function",
            "consumer_function",
            "reader_consumer_relationship",
            "axis_role",
            "query_domain_transform",
            "query_domain_status",
            "query_domain_range",
            "evidence_source",
            "evidence_class",
        ):
            if normalized.get(key) is not None:
                entry["unknown_semantics"] = False
        site = {
            "source_kind": _as_text(normalized.get("source_kind")) or "overlay",
            "helper_kind": _as_text(normalized.get("reader_kind") or normalized.get("helper_kind")),
            "axis_role": _as_text(normalized.get("axis_role")),
            "index_expr": _as_text(normalized.get("index_expr") or normalized.get("index_expression")),
            "width": normalized.get("width"),
            "confidence": _as_confidence(normalized.get("confidence")),
            "evidence_ref": _as_text(normalized.get("callsite") or normalized.get("call_pc")),
            "function": _as_text(normalized.get("function") or normalized.get("function_ea")),
            "callsite": _as_text(normalized.get("callsite") or normalized.get("call_pc")),
            "query_source": _as_text(normalized.get("query_source")),
            "index_expression": _as_text(normalized.get("index_expr") or normalized.get("index_expression")),
            "index_expression_provenance": _as_text(
                normalized.get("index_expr_provenance") or normalized.get("index_expression_provenance")
            ),
            "reader": _as_text(normalized.get("reader_function") or normalized.get("reader_kind")),
            "consumer": _as_text(
                normalized.get("consumer_function") or normalized.get("function") or normalized.get("function_ea")
            ),
            "reader_consumer_relationship": _as_text(
                normalized.get("reader_consumer_relationship")
                or (
                    f"{_as_text(normalized.get('reader_function') or normalized.get('reader_kind'))}"
                    f"->{_as_text(normalized.get('consumer_function') or normalized.get('function') or normalized.get('function_ea'))}"
                    if (normalized.get("reader_function") or normalized.get("reader_kind"))
                    and (normalized.get("consumer_function") or normalized.get("function") or normalized.get("function_ea"))
                    else None
                )
            ),
            "query_domain_transform": _as_text(normalized.get("query_domain_transform")),
            "query_domain_range": _as_text(normalized.get("query_domain_range")),
            "query_domain_status": _as_text(normalized.get("query_domain_status") or "unknown"),
            "evidence_source": _as_text(normalized.get("evidence_source") or normalized.get("evidence_class")),
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
        }
        entry["query_sites"].append(site)

    return by_addr


__all__ = ["SCHEMA_VERSION", "normalize_query_sites"]
