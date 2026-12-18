"""Portable QuerySite adapter for SH705x reader/query context.

Normalizes generic RAM/register/symbol/direct-reader observations and optional
ROM-specific overlays (such as EL19A semantic context) into `query_site/v1`
records keyed by target address for `build_axis_isolation_records()`.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, List, Mapping, Optional, Sequence


SCHEMA_VERSION = "query_site/v1"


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
                "ram_signals": [],
                "functions": [],
                "query_sites": [],
                "is_target_proof": False,
            }
        return by_addr[addr]

    for obs in observations or ():
        base = obs.get("base")
        if base is None:
            continue
        addr = int(base)
        entry = _ensure(addr)
        fn = obs.get("function") or obs.get("callsite")
        if fn and fn not in entry["functions"]:
            entry["functions"].append(fn)
        ram_sig = obs.get("ram_signal") or obs.get("query_source")
        if ram_sig and ram_sig not in entry["ram_signals"]:
            entry["ram_signals"].append(ram_sig)
        entry["query_sites"].append({
            "source_kind": obs.get("source_kind") or ("ram_reg" if ram_sig else "unresolved"),
            "helper_kind": obs.get("helper_kind"),
            "axis_role": obs.get("axis_role"),
            "index_expr": obs.get("index_expr"),
            "width": obs.get("width"),
            "confidence": float(obs.get("confidence") or 0.5),
            "evidence_ref": obs.get("callsite") or obs.get("pc"),
        })

    for addr, ctx in (overlay_context or {}).items():
        entry = _ensure(int(addr))
        for sig in ctx.get("ram_signals") or ():
            if sig not in entry["ram_signals"]:
                entry["ram_signals"].append(sig)
        for fn in ctx.get("functions") or ():
            if fn not in entry["functions"]:
                entry["functions"].append(fn)

    return by_addr
