"""Pure-binary axis payload extraction, reader lineage, and XML gap auditor.

Combines SH705x lookup-helper extraction (`lib.romtool.processors.sh705x` +
`lib.romtool.profiles.nissan_sh705x`), implicit fixed grids
(`tools.sh705x_discovery_v2`), pure-binary function/query/dest/scalar context
(`tools.sh705x_semantic_context`), and constant-fill detection
(`lib.romtool.calibration_lineage.ConstantBytePayloadClassifier`) without
duplicating SH-2 decoding logic.

Evidence boundary:
- Structural, axis-payload, and reader-context matches remain comparative
  structural observations (`semantic_equivalence_asserted = False`,
  `is_target_proof = False`).
- Donor/external names are never promoted onto target binary objects.
"""

from __future__ import annotations

import hashlib
import json
import struct
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_TOOLS_DIR = _REPO_ROOT / "tools"
for _p in (str(_REPO_ROOT), str(_TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from lib.romtool.calibration_lineage import ConstantBytePayloadClassifier  # noqa: E402
from lib.romtool.processors.sh705x import (  # noqa: E402
    build_bounded_cfg,
    extract_helper_calls,
    u16,
    u32,
)
from lib.romtool.profiles.nissan_sh705x import (  # noqa: E402
    EL19A_IDENTITY,
    discover_helpers,
    infer_layout,
    make_helper_call_policy,
)
from reader_trace_static_flow_adapter import (  # noqa: E402
    _build_cfg_state_alternatives,
    _cfg_resolved_inputs,
    _cfg_state_consensus,
    proven_helper_effects_for_rom,
    proven_indirect_call_targets_for_rom,
    proven_indirect_jump_targets_for_rom,
)
from sh705x_discovery_v2 import (  # noqa: E402
    discover_cal_scalars,
    extract_calls_enhanced,
    extract_implicit_grids,
)
from nissan_sh705x_address_aliases import apply_address_aliases  # noqa: E402
from sh705x_semantic_context import (  # noqa: E402
    classify_cal_scalar_candidates,
    extract_binary_function_contexts,
    load_index_semantic_tables,
    trace_lookup_call_contexts,
)

SCHEMA_PROFILE = "sh705x-axis-reader-profile-v1"
SCHEMA_COMPARE = "sh705x-cross-rom-axis-reader-compare-v1"
SCHEMA_XML_AUDIT = "sh705x-xml-binary-audit-v1"
DEFAULT_EL19A_SHA256 = str(EL19A_IDENTITY["decoded_sha256"]).lower()
DEFAULT_MIN_CAL_ADDR = 0x08200

_ELEM_STRUCT: Dict[str, Tuple[int, str]] = {
    "uint8": (1, ">B"),
    "int8": (1, ">b"),
    "uint16": (2, ">H"),
    "int16": (2, ">h"),
    "uint32": (4, ">I"),
    "int32": (4, ">i"),
}


def _hex(addr: Optional[int], width: int = 5) -> Optional[str]:
    if addr is None:
        return None
    return f"0x{int(addr):0{width}X}"


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_json(obj: Any) -> str:
    canonical = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _normalize_storage_type(raw_type: str) -> str:
    t = str(raw_type or "").strip().lower()
    aliases = {
        "ubyte": "uint8",
        "byte": "uint8",
        "sbyte": "int8",
        "uword": "uint16",
        "word": "uint16",
        "sword": "int16",
        "ulong": "uint32",
        "slong": "int32",
    }
    return aliases.get(t, t)


def classify_monotonicity(values: Sequence[int]) -> str:
    """Classify monotonic ordering of decoded integer breakpoints."""
    if not values:
        return "empty"
    if len(values) == 1:
        return "single_point"
    diffs = [values[i + 1] - values[i] for i in range(len(values) - 1)]
    if all(d == 0 for d in diffs):
        return "constant"
    if all(d > 0 for d in diffs):
        return "strictly_increasing"
    if all(d >= 0 for d in diffs):
        return "non_decreasing"
    if all(d < 0 for d in diffs):
        return "strictly_decreasing"
    if all(d <= 0 for d in diffs):
        return "non_increasing"
    return "non_monotonic"


def _decode_numeric_vector(raw: bytes, elem_type: str) -> Optional[List[int]]:
    norm = _normalize_storage_type(elem_type)
    spec = _ELEM_STRUCT.get(norm)
    if spec is None:
        return None
    width, fmt = spec
    if len(raw) % width != 0:
        return None
    out: List[int] = []
    for off in range(0, len(raw), width):
        out.append(struct.unpack_from(fmt, raw, off)[0])
    return out


def decode_axis_vector(
    rom: bytes,
    addr: Optional[int],
    count: Optional[int],
    elem_type: str,
    *,
    uniform_classifier: Optional[ConstantBytePayloadClassifier] = None,
) -> Optional[dict]:
    """Decode an explicit ROM axis span with full SHA-256 and breakpoint values."""
    if addr is None or count is None or count <= 0:
        return None
    norm = _normalize_storage_type(elem_type)
    spec = _ELEM_STRUCT.get(norm)
    if spec is None:
        return None
    width, _ = spec
    byte_length = int(count) * width
    end = int(addr) + byte_length
    in_bounds = 0 <= int(addr) < end <= len(rom)
    if not in_bounds:
        return {
            "axis_source": "rom_vector",
            "address": int(addr),
            "address_hex": _hex(int(addr)),
            "end_exclusive": end,
            "end_exclusive_hex": _hex(end),
            "type": norm,
            "element_width_bytes": width,
            "count": int(count),
            "byte_length": byte_length,
            "in_bounds": False,
            "payload_sha256": None,
            "is_uniform_constant_byte": False,
            "constant_byte_value": "",
            "values": [],
            "min_value": None,
            "max_value": None,
            "distinct_values": 0,
            "monotonicity": "out_of_bounds",
        }
    raw = rom[int(addr) : end]
    sha = _sha256_bytes(raw)
    classifier = uniform_classifier or ConstantBytePayloadClassifier()
    is_uni, byte_val, _ = classifier.classify(byte_length, sha)
    vals = _decode_numeric_vector(raw, norm) or []
    return {
        "axis_source": "rom_vector",
        "address": int(addr),
        "address_hex": _hex(int(addr)),
        "end_exclusive": end,
        "end_exclusive_hex": _hex(end),
        "type": norm,
        "element_width_bytes": width,
        "count": int(count),
        "byte_length": byte_length,
        "in_bounds": True,
        "payload_sha256": sha,
        "is_uniform_constant_byte": bool(is_uni),
        "constant_byte_value": f"{byte_val:02x}" if byte_val is not None else "",
        "values": vals,
        "min_value": min(vals) if vals else None,
        "max_value": max(vals) if vals else None,
        "distinct_values": len(set(vals)),
        "monotonicity": classify_monotonicity(vals),
    }


def _collect_all_cal_pool_refs(
    rom: bytes,
    scan_start: int,
    cal_lo: int,
    cal_hi: int,
    *,
    func_contexts: Optional[Mapping[int, dict]] = None,
    min_cal_addr: int = DEFAULT_MIN_CAL_ADDR,
) -> Dict[int, dict]:
    """Collect every PC-relative mov.l/mov.w load into [max(cal_lo, min_cal_addr), cal_hi)."""
    lo = max(int(min_cal_addr), int(cal_lo))
    hi = int(cal_hi)
    func_starts = sorted(func_contexts.keys()) if func_contexts else []

    def _enclosing(pc: int) -> Optional[int]:
        if not func_starts:
            return None
        import bisect

        idx = bisect.bisect_right(func_starts, pc) - 1
        if idx < 0:
            return None
        fc = func_contexts[func_starts[idx]]  # type: ignore[index]
        if fc["func_ea"] <= pc < fc["end_pc"]:
            return fc["func_ea"]
        return None

    refs: Dict[int, dict] = {}
    end = len(rom) - 2
    for pc in range(scan_start, end, 2):
        w = u16(rom, pc)
        top = (w >> 12) & 0xF
        target: Optional[int] = None
        form = ""
        if top == 0xD:
            ea = (pc & ~3) + 4 + (w & 0xFF) * 4
            if ea + 4 <= len(rom):
                target = u32(rom, ea)
                form = "mov.l"
        elif top == 0x9:
            ea = pc + 4 + (w & 0xFF) * 2
            if ea + 2 <= len(rom):
                target = struct.unpack_from(">h", rom, ea)[0] & 0xFFFFFFFF
                form = "mov.w"
        if target is None or not (lo <= target < hi):
            continue
        rec = refs.setdefault(
            target,
            {
                "address": target,
                "address_hex": _hex(target),
                "ref_pcs": [],
                "load_forms": set(),
                "enclosing_funcs": set(),
            },
        )
        rec["ref_pcs"].append(pc)
        rec["load_forms"].add(form)
        fn = _enclosing(pc)
        if fn is not None:
            rec["enclosing_funcs"].add(fn)

    out: Dict[int, dict] = {}
    for target, rec in refs.items():
        funcs = sorted(rec["enclosing_funcs"])
        out[target] = {
            "address": target,
            "address_hex": rec["address_hex"],
            "ref_count": len(rec["ref_pcs"]),
            "ref_pcs": sorted(set(rec["ref_pcs"])),
            "ref_pcs_hex": [_hex(p) for p in sorted(set(rec["ref_pcs"]))],
            "load_forms": sorted(rec["load_forms"]),
            "enclosing_funcs": funcs,
            "enclosing_funcs_hex": [_hex(f) for f in funcs],
        }
    return out


def _is_stack_prologue_word_for_cfg(word: int) -> bool:
    if word in (0x4F22, 0x4F13, 0x4F12, 0x4F02):
        return True
    return (word & 0xFF0F) == 0x2F06 and ((word >> 4) & 0xF) >= 8


def _build_cfg_tracking_by_call(
    rom: bytes,
    decoded_sha: str,
    calls: Sequence[Mapping[str, Any]],
    func_contexts: Mapping[int, dict],
    *,
    max_blocks: int = 256,
    max_instructions: int = 256,
) -> Dict[int, dict]:
    """Run bounded v0.2 CFG state tracking per enclosing function for helper calls."""
    import bisect

    helper_effects = (
        proven_helper_effects_for_rom("SH7058", decoded_sha)
        or proven_helper_effects_for_rom("SH7055", decoded_sha)
    )
    indirect_targets = proven_indirect_call_targets_for_rom("SH7058", decoded_sha)
    indirect_jump_targets = proven_indirect_jump_targets_for_rom("SH7058", decoded_sha)
    func_starts = sorted(func_contexts.keys())
    cfg_cache: Dict[int, dict] = {}
    decoded_pcs_cache: Dict[int, set[int]] = {}

    def _enclosing(pc: int) -> Optional[int]:
        if not func_starts:
            return None
        idx = bisect.bisect_right(func_starts, pc) - 1
        if idx < 0:
            return None
        fc = func_contexts[func_starts[idx]]
        if fc["func_ea"] <= pc < fc["end_pc"]:
            return int(fc["func_ea"])
        return None

    def _get_cfg(entry_pc: int) -> dict:
        if entry_pc not in cfg_cache:
            cfg = build_bounded_cfg(
                rom,
                entry_pc,
                helper_effects_by_ea=dict(helper_effects),
                indirect_call_targets_by_pc=dict(indirect_targets),
                indirect_jump_targets_by_pc=dict(indirect_jump_targets),
                max_blocks=max_blocks,
                max_instructions_per_block=max_instructions,
                default_evidence_ref="ev:cfg-backend-decode",
                continue_after_unknown_callee=True,
            )
            cfg_cache[entry_pc] = cfg
            decoded_pcs_cache[entry_pc] = {
                int(insn["pc"])
                for blk in (cfg.get("blocks") or [])
                for insn in (blk.get("instructions") or [])
                if insn.get("pc") is not None
            }
        return cfg_cache[entry_pc]

    def _post_rts_candidates(primary_ea: int, call_pc: int) -> List[int]:
        decoded = decoded_pcs_cache.get(primary_ea, set())
        last_rts: Optional[int] = None
        cands: List[int] = []
        hi = min(call_pc, len(rom) - 2)
        for pc in range(primary_ea, hi, 2):
            w = u16(rom, pc)
            if (
                pc > primary_ea
                and pc not in decoded
                and last_rts is not None
                and pc >= last_rts + 4
                and _is_stack_prologue_word_for_cfg(w)
            ):
                cands.append(pc)
                last_rts = None
            if w == 0x000B:
                last_rts = pc
        return cands

    out: Dict[int, dict] = {}
    for call in calls:
        cpc = int(call["call_pc"])
        if cpc in out:
            continue
        fc_ea = _enclosing(cpc)
        if fc_ea is None:
            out[cpc] = {
                "status": "caller_function_unavailable",
                "entry_basis": None,
                "cfg_entry_pc": None,
                "cfg_entry_hex": None,
                "cfg_reached": False,
                "path_consensus": "cfg_unavailable",
                "path_alternative_count": 0,
                "proven_path_count": 0,
                "unresolved_callee_path_count": 0,
                "back_edge_path_count": 0,
                "merge_statuses": [],
                "gbr_preserved_on_all_paths": False,
                "gbr_preserved_on_proven_paths": False,
                "resolved_arguments": [],
                "pre_call_memory_addrs_hex": [],
                "pre_call_memory_expressions": [],
                "path_alternatives": [],
                "unknown_transition_count": 0,
                "unsupported_transition_count": 0,
                "boundaries": [],
                "path_sensitive": True,
                "is_target_proof": False,
            }
            continue

        cfg = _get_cfg(fc_ea)
        entry_basis = "primary_function_entry"
        effective_entry = fc_ea
        raw_rows = [
            s for s in (cfg.get("call_site_states") or [])
            if s.get("call_pc") is not None and int(s["call_pc"]) == cpc
        ]
        if not raw_rows and cpc > fc_ea:
            for cand_pc in reversed(_post_rts_candidates(fc_ea, cpc)):
                sub_cfg = _get_cfg(cand_pc)
                sub_rows = [
                    s for s in (sub_cfg.get("call_site_states") or [])
                    if s.get("call_pc") is not None and int(s["call_pc"]) == cpc
                ]
                if sub_rows:
                    cfg = sub_cfg
                    raw_rows = sub_rows
                    entry_basis = "post_rts_subroutine_entry"
                    effective_entry = cand_pc
                    break

        alternatives = _build_cfg_state_alternatives(raw_rows)
        for alt, raw in zip(alternatives, raw_rows):
            alt["gbr_preserved"] = bool(raw.get("gbr_preserved", False))

        path_consensus = _cfg_state_consensus(alternatives)
        resolved_args = _cfg_resolved_inputs(alternatives)
        proven_alts = [
            alt for alt in alternatives
            if alt.get("path_status") == "bounded_path_observation"
        ]
        unresolved_callee_count = sum(
            1 for alt in alternatives
            if alt.get("path_status") == "unresolved_callee_return_path"
        )
        back_edge_count = sum(
            1 for alt in alternatives
            if alt.get("is_back_edge") or alt.get("path_status") == "unresolved_back_edge"
        )
        merge_statuses = sorted({
            str(alt.get("merge_resolution_status"))
            for alt in alternatives
            if alt.get("merge_resolution_status")
        })
        mem_addrs = sorted({
            _hex(ev["effective_data_ea"], 8)
            for alt in alternatives
            for ev in (alt.get("pre_call_memory_events") or [])
            if ev.get("effective_data_ea") is not None
        })
        mem_exprs = sorted({
            str(ev["address_expression"])
            for alt in alternatives
            for ev in (alt.get("pre_call_memory_events") or [])
            if ev.get("address_expression")
        })
        if proven_alts:
            status = (
                "exact_call_site_state_reached"
                if entry_basis == "primary_function_entry"
                else "post_rts_subroutine_state_reached"
            )
        elif unresolved_callee_count:
            status = "unresolved_callee_return_path_only"
        elif alternatives:
            status = "unresolved_path_only"
        else:
            status = "cfg_did_not_reach_call_pc"

        out[cpc] = {
            "status": status,
            "entry_basis": entry_basis,
            "cfg_entry_pc": effective_entry,
            "cfg_entry_hex": _hex(effective_entry),
            "cfg_reached": bool(alternatives),
            "path_consensus": path_consensus,
            "path_alternative_count": len(alternatives),
            "proven_path_count": len(proven_alts),
            "unresolved_callee_path_count": unresolved_callee_count,
            "back_edge_path_count": back_edge_count,
            "merge_statuses": merge_statuses,
            "gbr_preserved_on_all_paths": bool(alternatives) and all(alt["gbr_preserved"] for alt in alternatives),
            "gbr_preserved_on_proven_paths": bool(proven_alts) and all(alt["gbr_preserved"] for alt in proven_alts),
            "resolved_arguments": resolved_args,
            "pre_call_memory_addrs_hex": [addr for addr in mem_addrs if addr is not None],
            "pre_call_memory_expressions": mem_exprs,
            "path_alternatives": alternatives,
            "unknown_transition_count": len(cfg.get("unknown_transitions") or []),
            "unsupported_transition_count": len(cfg.get("unsupported_transitions") or []),
            "boundaries": list(cfg.get("boundaries") or []),
            "path_sensitive": True,
            "is_target_proof": False,
        }
    return out


def profile_rom_tables_and_readers(
    rom: bytes,
    *,
    rom_label: str = "rom.bin",
    raw_container_sha256: Optional[str] = None,
    enhanced_window: int = 128,
    index_dir: Optional[Path] = Path("INDEX"),
    expected_el19a_sha256: str = DEFAULT_EL19A_SHA256,
    min_cal_addr: int = DEFAULT_MIN_CAL_ADDR,
    enable_cfg: bool = True,
    cfg_max_blocks: int = 256,
    cfg_max_instructions: int = 256,
    address_alias_map: Optional[Mapping[str, Any]] = None,
) -> dict:
    """Build a unified pure-binary table + axis payload + reader/scalar profile."""
    decoded_sha = _sha256_bytes(rom)
    classifier = ConstantBytePayloadClassifier()
    helpers = discover_helpers(rom)
    scan_start, cal_lo, cal_hi = infer_layout(rom, helpers)

    if helpers:
        policy = make_helper_call_policy(helpers, (scan_start, cal_lo, cal_hi))
        baseline_calls = extract_helper_calls(rom, helpers, scan_start, policy)
        if enhanced_window and enhanced_window > policy.register_window_bytes:
            calls = extract_calls_enhanced(rom, helpers, window_bytes=enhanced_window)
            call_mode = f"enhanced_{enhanced_window}B"
        else:
            calls = baseline_calls
            call_mode = f"baseline_{policy.register_window_bytes}B"
    else:
        calls = []
        call_mode = "no_helpers"

    alias_resolution = None
    if address_alias_map is not None:
        alias_resolution = apply_address_aliases(calls, address_alias_map, rom)

    implicit_grids = extract_implicit_grids(rom, helpers) if helpers else {}
    func_contexts, pool_pcs = extract_binary_function_contexts(
        rom, scan_start=scan_start, helpers=helpers
    )
    index_tables = load_index_semantic_tables(
        rom, index_dir=index_dir, expected_rom_sha256=expected_el19a_sha256
    )
    traced_calls = trace_lookup_call_contexts(
        rom, calls, func_contexts, pool_pcs=pool_pcs, index_tables=index_tables
    )
    scalar_bundle = classify_cal_scalar_candidates(
        rom,
        helpers,
        calls,
        func_contexts,
        pool_pcs=pool_pcs,
        min_cal_addr=min_cal_addr,
        index_tables=index_tables,
    )
    cal_pool_refs = _collect_all_cal_pool_refs(
        rom,
        scan_start,
        cal_lo,
        cal_hi,
        func_contexts=func_contexts,
        min_cal_addr=min_cal_addr,
    )
    cfg_by_call = (
        _build_cfg_tracking_by_call(
            rom,
            decoded_sha,
            calls,
            func_contexts,
            max_blocks=cfg_max_blocks,
            max_instructions=cfg_max_instructions,
        )
        if enable_cfg
        else {}
    )

    traced_by_pc: Dict[int, dict] = {int(row["call_pc"]): row for row in traced_calls}
    axis_registry: Dict[Tuple[Any, ...], dict] = {}
    table_groups: Dict[int, dict] = {}

    def _register_explicit_axis(vec: Optional[dict], table_hex: Optional[str]) -> Optional[str]:
        if vec is None:
            return None
        key = (
            vec["address"],
            vec["type"],
            vec["count"],
            vec["payload_sha256"],
        )
        if key not in axis_registry:
            ax_id = f"axis:{vec['address_hex']}:{vec['type']}:{vec['count']}"
            entry = dict(vec)
            entry["axis_id"] = ax_id
            entry["consumer_tables_hex"] = []
            axis_registry[key] = entry
        if table_hex and table_hex not in axis_registry[key]["consumer_tables_hex"]:
            axis_registry[key]["consumer_tables_hex"].append(table_hex)
            axis_registry[key]["consumer_tables_hex"].sort()
        return axis_registry[key]["axis_id"]

    for call in sorted(calls, key=lambda c: (int(c["call_pc"]), int(c["helper"]))):
        tbl_addr = call.get("table")
        if tbl_addr is None:
            continue
        tbl_addr = int(tbl_addr)
        tbl_hex = _hex(tbl_addr)
        elem_type = _normalize_storage_type(call.get("elem_type") or "")
        dim1 = int(call.get("dim1") or 1)
        dim2 = int(call.get("dim2") or 1)
        width = (_ELEM_STRUCT.get(elem_type) or (1, ">B"))[0]
        extent_bytes = max(0, dim1 * dim2 * width)
        in_bounds = 0 <= tbl_addr < tbl_addr + extent_bytes <= len(rom) and extent_bytes > 0
        raw_payload = rom[tbl_addr : tbl_addr + extent_bytes] if in_bounds else b""
        payload_sha = _sha256_bytes(raw_payload) if in_bounds else ""
        is_uni, uni_byte, _ = classifier.classify(extent_bytes, payload_sha) if in_bounds else (False, None, False)
        decoded_vals = (_decode_numeric_vector(raw_payload, elem_type) or []) if in_bounds else []

        ax1_vec = decode_axis_vector(
            rom,
            call.get("axis1"),
            dim1,
            str(call.get("axis1_type") or ""),
            uniform_classifier=classifier,
        )
        ax2_vec = decode_axis_vector(
            rom,
            call.get("axis2"),
            dim2,
            str(call.get("axis2_type") or ""),
            uniform_classifier=classifier,
        )
        if address_alias_map is not None:
            if ax1_vec is not None and call.get("address_aliases", {}).get("r5"):
                ax1_vec["address_alias"] = dict(call["address_aliases"]["r5"])
            if ax2_vec is not None and call.get("address_aliases", {}).get("r6"):
                ax2_vec["address_alias"] = dict(call["address_aliases"]["r6"])
        ax1_id = _register_explicit_axis(ax1_vec, tbl_hex)
        ax2_id = _register_explicit_axis(ax2_vec, tbl_hex)

        h_addr = int(call["helper"])
        imp = implicit_grids.get(h_addr)
        imp1 = imp.get("axis1_grid") if imp else None
        imp2 = imp.get("axis2_grid") if imp else None

        tr = traced_by_pc.get(int(call["call_pc"]), {})
        fc_ea = tr.get("func_ea")
        fc_obj = func_contexts.get(fc_ea) if fc_ea is not None else None
        fc_hex = tr.get("func_hex")
        fc_shape = fc_obj.get("code_shape_sha256") if fc_obj else None
        q_rams = [str(r["ram_hex"]) for r in tr.get("pre_call_ram_reads", []) if r.get("ram_hex")]
        d_rams = [str(r["ram_hex"]) for r in tr.get("post_call_ram_writes", []) if r.get("ram_hex")]
        q_sig = _sha256_json({
            "rams": q_rams,
            "xforms": [x.get("op") for x in tr.get("pre_call_transforms", [])],
        })
        d_sig = _sha256_json({
            "rams": d_rams,
            "xforms": [x.get("op") for x in tr.get("post_call_transforms", [])],
        })

        grp = table_groups.setdefault(
            tbl_addr,
            {
                "table": tbl_addr,
                "table_hex": tbl_hex,
                "table_kind": call.get("kind") or "",
                "element_type": elem_type,
                "element_width_bytes": width,
                "byte_order": "big_endian" if width > 1 else "byte",
                "dim1": dim1,
                "dim2": dim2,
                "extent_bytes": extent_bytes,
                "end_exclusive": tbl_addr + extent_bytes if in_bounds else None,
                "end_exclusive_hex": _hex(tbl_addr + extent_bytes) if in_bounds else None,
                "in_bounds": in_bounds,
                "payload_sha256": payload_sha,
                "raw_bytes_hex": raw_payload.hex() if in_bounds else "",
                "values": decoded_vals,
                "is_uniform_constant_byte": bool(is_uni),
                "constant_byte_value": f"{uni_byte:02x}" if uni_byte is not None else "",
                "table_values_summary": {
                    "min": min(decoded_vals) if decoded_vals else None,
                    "max": max(decoded_vals) if decoded_vals else None,
                    "distinct_values": len(set(decoded_vals)),
                },
                "axis1_storage_type": str(call.get("axis1_type") or ""),
                "axis2_storage_type": str(call.get("axis2_type") or ""),
                "axis1": ax1_vec,
                "axis2": ax2_vec,
                "axis1_id": ax1_id,
                "axis2_id": ax2_id,
                "implicit_axis1": imp1 if ax1_vec is None else None,
                "implicit_axis2": imp2 if ax2_vec is None else None,
                "geometry_variants": [],
                "axis1_variants": [],
                "axis2_variants": [],
                "call_pcs": [],
                "call_pcs_hex": [],
                "helper_addrs": [],
                "enclosing_funcs_hex": [],
                "enclosing_code_shape_sha256s": [],
                "query_ram_addrs_hex": [],
                "dest_ram_addrs_hex": [],
                "query_signatures": [],
                "dest_signatures": [],
                "reader_calls": [],
                "index_joins": {
                    "query_obd_pids": [],
                    "query_consult_cids": [],
                    "dest_obd_pids": [],
                    "dest_consult_cids": [],
                },
                "geometry_conflict": False,
                "axis1_conflict": False,
                "axis2_conflict": False,
                "cfg_reached_call_count": 0,
                "cfg_proven_call_count": 0,
                "cfg_conflicting_merge_call_count": 0,
                "cfg_linear_concordant_count": 0,
                "cfg_concordance_statuses": [],
                "cfg_path_consensuses": [],
                "semantic_equivalence_asserted": False,
                "is_target_proof": False,
            },
        )

        gvar = {
            "table_kind": call.get("kind") or "",
            "element_type": elem_type,
            "element_width_bytes": width,
            "dim1": dim1,
            "dim2": dim2,
            "extent_bytes": extent_bytes,
            "payload_sha256": payload_sha,
            "is_uniform_constant_byte": bool(is_uni),
        }
        if gvar not in grp["geometry_variants"]:
            grp["geometry_variants"].append(gvar)
        if ax1_vec is not None and ax1_vec not in grp["axis1_variants"]:
            grp["axis1_variants"].append(ax1_vec)
        if ax2_vec is not None and ax2_vec not in grp["axis2_variants"]:
            grp["axis2_variants"].append(ax2_vec)

        cpc = int(call["call_pc"])
        if address_alias_map is not None:
            alias_record = {
                "call_pc": cpc,
                "raw_registers": {
                    "r4": call.get("raw_r4"),
                    "r5": call.get("raw_r5"),
                    "r6": call.get("raw_r6"),
                },
                "address_aliases": dict(call.get("address_aliases") or {}),
            }
            grp.setdefault("address_aliases", [])
            if alias_record not in grp["address_aliases"]:
                grp["address_aliases"].append(alias_record)
        if cpc not in grp["call_pcs"]:
            grp["call_pcs"].append(cpc)
            grp["call_pcs_hex"].append(_hex(cpc))
        if h_addr not in grp["helper_addrs"]:
            grp["helper_addrs"].append(h_addr)
        if fc_hex and fc_hex not in grp["enclosing_funcs_hex"]:
            grp["enclosing_funcs_hex"].append(fc_hex)
        if fc_shape and fc_shape not in grp["enclosing_code_shape_sha256s"]:
            grp["enclosing_code_shape_sha256s"].append(fc_shape)
        for r in q_rams:
            if r not in grp["query_ram_addrs_hex"]:
                grp["query_ram_addrs_hex"].append(r)
        for r in d_rams:
            if r not in grp["dest_ram_addrs_hex"]:
                grp["dest_ram_addrs_hex"].append(r)
        if q_sig not in grp["query_signatures"]:
            grp["query_signatures"].append(q_sig)
        if d_sig not in grp["dest_signatures"]:
            grp["dest_signatures"].append(d_sig)

        ij = tr.get("index_joins") or {}
        for jkey in ("query_obd_pids", "query_consult_cids", "dest_obd_pids", "dest_consult_cids"):
            for item in ij.get(jkey, []):
                if item not in grp["index_joins"][jkey]:
                    grp["index_joins"][jkey].append(item)

        cfg_rec = cfg_by_call.get(cpc) if enable_cfg else None
        if cfg_rec is None:
            cfg_rec = {
                "status": "cfg_disabled" if not enable_cfg else "caller_function_unavailable",
                "entry_basis": None,
                "cfg_entry_pc": None,
                "cfg_entry_hex": None,
                "cfg_reached": False,
                "path_consensus": "cfg_unavailable",
                "path_alternative_count": 0,
                "proven_path_count": 0,
                "unresolved_callee_path_count": 0,
                "back_edge_path_count": 0,
                "merge_statuses": [],
                "gbr_preserved_on_all_paths": False,
                "gbr_preserved_on_proven_paths": False,
                "resolved_arguments": [],
                "pre_call_memory_addrs_hex": [],
                "pre_call_memory_expressions": [],
                "path_alternatives": [],
                "unknown_transition_count": 0,
                "unsupported_transition_count": 0,
                "boundaries": [],
                "path_sensitive": True,
                "is_target_proof": False,
            }
        lin_gbrs = list(tr.get("gbr_bases_hex") or [])
        if not cfg_rec["cfg_reached"]:
            concordance = "cfg_unavailable"
        elif cfg_rec["path_consensus"] == "conflicting":
            concordance = "cfg_branch_conflict"
        elif lin_gbrs and not cfg_rec["gbr_preserved_on_proven_paths"]:
            concordance = "linear_gbr_not_cfg_proven"
        elif cfg_rec["proven_path_count"] == 0:
            concordance = "cfg_unresolved_path_only"
        else:
            concordance = "concordant"
        cfg_rec_out = {**cfg_rec, "linear_vs_cfg_concordance": concordance}

        if cfg_rec_out["cfg_reached"]:
            grp["cfg_reached_call_count"] += 1
        if cfg_rec_out["proven_path_count"] > 0:
            grp["cfg_proven_call_count"] += 1
        if cfg_rec_out["path_consensus"] == "conflicting":
            grp["cfg_conflicting_merge_call_count"] += 1
        if concordance == "concordant":
            grp["cfg_linear_concordant_count"] += 1
        if concordance not in grp["cfg_concordance_statuses"]:
            grp["cfg_concordance_statuses"].append(concordance)
        if cfg_rec_out["path_consensus"] not in grp["cfg_path_consensuses"]:
            grp["cfg_path_consensuses"].append(cfg_rec_out["path_consensus"])

        grp["reader_calls"].append(
            {
                "call_pc": cpc,
                "call_pc_hex": _hex(cpc),
                "helper_hex": _hex(h_addr),
                "enclosing_func_ea": fc_ea,
                "enclosing_func_hex": fc_hex,
                "code_shape_sha256": fc_shape,
                "gbr_bases_hex": lin_gbrs,
                "pre_call_ram_hex": q_rams,
                "post_call_ram_hex": d_rams,
                "pre_call_ram_reads": list(tr.get("pre_call_ram_reads") or []),
                "post_call_ram_writes": list(tr.get("post_call_ram_writes") or []),
                "pre_call_transforms": list(tr.get("pre_call_transforms") or []),
                "post_call_transforms": list(tr.get("post_call_transforms") or []),
                "index_joins": dict(tr.get("index_joins") or {}),
                "query_signature": q_sig,
                "dest_signature": d_sig,
                "linear_corroboration": {
                    "path_sensitive": False,
                    "is_target_proof": False,
                    "gbr_bases_hex": lin_gbrs,
                    "pre_call_ram_hex": q_rams,
                    "post_call_ram_hex": d_rams,
                },
                "cfg_tracking": cfg_rec_out,
            }
        )

    tables_out: List[dict] = []
    for addr in sorted(table_groups):
        grp = table_groups[addr]
        grp["geometry_conflict"] = len(grp["geometry_variants"]) > 1
        grp["axis1_conflict"] = len(grp["axis1_variants"]) > 1
        grp["axis2_conflict"] = len(grp["axis2_variants"]) > 1
        grp["query_ram_addrs_hex"].sort()
        grp["dest_ram_addrs_hex"].sort()
        grp["enclosing_funcs_hex"].sort()
        grp["enclosing_code_shape_sha256s"].sort()
        grp["cfg_concordance_statuses"].sort()
        grp["cfg_path_consensuses"].sort()
        grp["query_signature_sha256"] = _sha256_json(sorted(grp["query_ram_addrs_hex"]))
        grp["dest_signature_sha256"] = _sha256_json(sorted(grp["dest_ram_addrs_hex"]))
        tables_out.append(grp)

    axes_out = sorted(axis_registry.values(), key=lambda a: (a["address"], a["type"], a["count"]))
    nonuniform_tables = sum(1 for t in tables_out if not t["is_uniform_constant_byte"])
    with_explicit_axis1 = sum(1 for t in tables_out if t["axis1"] is not None)
    with_implicit_axis1 = sum(1 for t in tables_out if t["implicit_axis1"] is not None)
    all_reader_calls = [rc for t in tables_out for rc in t["reader_calls"]]
    cfg_reached_calls = sum(1 for rc in all_reader_calls if rc["cfg_tracking"]["cfg_reached"])
    cfg_proven_calls = sum(1 for rc in all_reader_calls if rc["cfg_tracking"]["proven_path_count"] > 0)
    cfg_conflict_calls = sum(
        1 for rc in all_reader_calls if rc["cfg_tracking"]["path_consensus"] == "conflicting"
    )
    cfg_unavail_calls = sum(1 for rc in all_reader_calls if not rc["cfg_tracking"]["cfg_reached"])
    cfg_lin_gbr_unproven = sum(
        1
        for rc in all_reader_calls
        if rc["cfg_tracking"].get("linear_vs_cfg_concordance") == "linear_gbr_not_cfg_proven"
    )

    profile = {
        "schema": SCHEMA_PROFILE,
        "target": {
            "rom_label": rom_label,
            "decoded_sha256": decoded_sha,
            "raw_container_sha256": raw_container_sha256 or decoded_sha,
            "rom_size_bytes": len(rom),
            "scan_start": scan_start,
            "cal_lo": cal_lo,
            "cal_hi": cal_hi,
            "call_extraction_mode": call_mode,
            "cfg_enabled": enable_cfg,
        },
        "index_adapter": {
            "status": index_tables.get("status"),
            "reason": index_tables.get("reason"),
        },
        "summary": {
            "helper_count": len(helpers),
            "function_count": len(func_contexts),
            "lookup_call_count": len(traced_calls),
            "unique_table_count": len(tables_out),
            "nonuniform_table_count": nonuniform_tables,
            "uniform_table_count": len(tables_out) - nonuniform_tables,
            "tables_with_explicit_axis1": with_explicit_axis1,
            "tables_with_implicit_axis1": with_implicit_axis1,
            "unique_explicit_axis_count": len(axes_out),
            "retained_scalar_candidates": scalar_bundle["retained_count"],
            "raw_cal_pool_ref_count": len(cal_pool_refs),
            "cfg_enabled": enable_cfg,
            "cfg_reached_call_count": cfg_reached_calls,
            "cfg_proven_call_count": cfg_proven_calls,
            "cfg_conflicting_merge_call_count": cfg_conflict_calls,
            "cfg_unavailable_call_count": cfg_unavail_calls,
            "cfg_linear_gbr_not_proven_count": cfg_lin_gbr_unproven,
        },
        "tables": tables_out,
        "axes": axes_out,
        "scalars": scalar_bundle["scalars"],
        "cal_pool_refs": {f"0x{k:05X}": v for k, v in sorted(cal_pool_refs.items())},
        "semantic_equivalence_asserted": False,
        "is_target_proof": False,
    }
    if address_alias_map is not None:
        profile["target"]["address_alias_map"] = {
            "schema": address_alias_map.get("schema"),
            "alias_map_id": address_alias_map.get("alias_id"),
            "target_rom_sha256": address_alias_map.get("target_rom_sha256"),
            "alias_count": len(address_alias_map.get("aliases") or []),
        }
        profile["address_alias_resolution"] = dict(alias_resolution or {})
    return profile


def _geometry_sig(tbl: Mapping[str, Any]) -> Tuple[Any, ...]:
    return (
        tbl.get("table_kind"),
        tbl.get("element_type"),
        tbl.get("element_width_bytes"),
        tbl.get("dim1"),
        tbl.get("dim2"),
        tbl.get("extent_bytes"),
    )


def _axis_match_status(
    a_tbl: Mapping[str, Any],
    b_tbl: Mapping[str, Any],
    slot: str,
) -> str:
    """Compare explicit or implicit axis slot (`axis1` or `axis2`) across two table records."""
    va = a_tbl.get(slot)
    vb = b_tbl.get(slot)
    if va is not None and vb is not None:
        same_type = va.get("type") == vb.get("type") and va.get("count") == vb.get("count")
        same_payload = bool(va.get("payload_sha256")) and va.get("payload_sha256") == vb.get("payload_sha256")
        if same_type and same_payload:
            return "exact_axis_payload_same_addr" if va.get("address") == vb.get("address") else "exact_axis_payload_relocated"
        if same_type:
            return "axis_breakpoints_changed_same_shape"
        return "axis_shape_or_type_changed"
    ia = a_tbl.get("implicit_" + slot)
    ib = b_tbl.get("implicit_" + slot)
    if ia is not None and ib is not None:
        ka = (ia.get("query_domain"), ia.get("axis_start"), ia.get("axis_step"), ia.get("axis_count"))
        kb = (ib.get("query_domain"), ib.get("axis_start"), ib.get("axis_step"), ib.get("axis_count"))
        return "implicit_grid_identical" if ka == kb else "implicit_grid_changed"
    if va is None and vb is None and ia is None and ib is None:
        return "absent_both"
    return "axis_presence_mismatch"


def _axis_is_equivalent(status: str) -> bool:
    return status in (
        "exact_axis_payload_same_addr",
        "exact_axis_payload_relocated",
        "implicit_grid_identical",
        "absent_both",
    )


def compare_rom_profiles(
    profiles: Sequence[Mapping[str, Any]],
    *,
    include_uniform: bool = False,
) -> dict:
    """Compare 2+ pure-binary ROM profiles jointly across tables, axis payloads, and readers."""
    if len(profiles) < 2:
        raise ValueError("compare_rom_profiles requires at least 2 ROM profiles")

    pairwise_reports: List[dict] = []
    for i in range(len(profiles)):
        for j in range(i + 1, len(profiles)):
            pa = profiles[i]
            pb = profiles[j]
            la = pa["target"]["rom_label"]
            lb = pb["target"]["rom_label"]
            tables_a = [t for t in pa["tables"] if include_uniform or not t["is_uniform_constant_byte"]]
            tables_b = [t for t in pb["tables"] if include_uniform or not t["is_uniform_constant_byte"]]

            uniform_filtered_a = len(pa["tables"]) - len(tables_a)
            uniform_filtered_b = len(pb["tables"]) - len(tables_b)

            by_payload_a: Dict[Tuple[str, int], List[dict]] = defaultdict(list)
            by_payload_b: Dict[Tuple[str, int], List[dict]] = defaultdict(list)
            by_addr_geom_a: Dict[Tuple[int, Tuple[Any, ...]], dict] = {}
            by_addr_geom_b: Dict[Tuple[int, Tuple[Any, ...]], dict] = {}
            by_addr_a: Dict[int, dict] = {int(t["table"]): t for t in tables_a}
            by_addr_b: Dict[int, dict] = {int(t["table"]): t for t in tables_b}

            for t in tables_a:
                if t.get("payload_sha256"):
                    by_payload_a[(t["payload_sha256"], int(t["extent_bytes"]))].append(t)
                by_addr_geom_a[(int(t["table"]), _geometry_sig(t))] = t
            for t in tables_b:
                if t.get("payload_sha256"):
                    by_payload_b[(t["payload_sha256"], int(t["extent_bytes"]))].append(t)
                by_addr_geom_b[(int(t["table"]), _geometry_sig(t))] = t

            pair_rows: List[dict] = []
            seen_edges: set[Tuple[int, int]] = set()
            strata_counts: Counter = Counter()

            def _emit_pair(ta: dict, tb: dict, stratum: str) -> None:
                key = (int(ta["table"]), int(tb["table"]))
                if key in seen_edges:
                    return
                seen_edges.add(key)
                ax1_status = _axis_match_status(ta, tb, "axis1")
                ax2_status = _axis_match_status(ta, tb, "axis2")
                shapes_a = set(ta.get("enclosing_code_shape_sha256s") or [])
                shapes_b = set(tb.get("enclosing_code_shape_sha256s") or [])
                shared_shapes = sorted(shapes_a & shapes_b)
                q_a = set(ta.get("query_ram_addrs_hex") or [])
                q_b = set(tb.get("query_ram_addrs_hex") or [])
                d_a = set(ta.get("dest_ram_addrs_hex") or [])
                d_b = set(tb.get("dest_ram_addrs_hex") or [])
                strata_counts[stratum] += 1
                pair_rows.append(
                    {
                        "stratum": stratum,
                        "table_a": ta["table"],
                        "table_a_hex": ta["table_hex"],
                        "table_b": tb["table"],
                        "table_b_hex": tb["table_hex"],
                        "same_address": ta["table"] == tb["table"],
                        "geometry_compatible": _geometry_sig(ta) == _geometry_sig(tb),
                        "table_kind_a": ta["table_kind"],
                        "table_kind_b": tb["table_kind"],
                        "element_type_a": ta.get("element_type"),
                        "element_type_b": tb.get("element_type"),
                        "dim1_a": ta.get("dim1"),
                        "dim1_b": tb.get("dim1"),
                        "dim2_a": ta.get("dim2"),
                        "dim2_b": tb.get("dim2"),
                        "extent_bytes_a": ta["extent_bytes"],
                        "extent_bytes_b": tb["extent_bytes"],
                        "payload_sha256_a": ta["payload_sha256"],
                        "payload_sha256_b": tb["payload_sha256"],
                        "raw_bytes_hex_a": ta.get("raw_bytes_hex", ""),
                        "raw_bytes_hex_b": tb.get("raw_bytes_hex", ""),
                        "values_a": list(ta.get("values") or []),
                        "values_b": list(tb.get("values") or []),
                        "axis1_status": ax1_status,
                        "axis2_status": ax2_status,
                        "axis1_a_hex": ta["axis1"]["address_hex"] if ta.get("axis1") else None,
                        "axis1_b_hex": tb["axis1"]["address_hex"] if tb.get("axis1") else None,
                        "axis1_sha256_a": ta["axis1"]["payload_sha256"] if ta.get("axis1") else None,
                        "axis1_sha256_b": tb["axis1"]["payload_sha256"] if tb.get("axis1") else None,
                        "axis1_type_a": ta["axis1"].get("type") if ta.get("axis1") else None,
                        "axis1_type_b": tb["axis1"].get("type") if tb.get("axis1") else None,
                        "axis1_count_a": ta["axis1"].get("count") if ta.get("axis1") else None,
                        "axis1_count_b": tb["axis1"].get("count") if tb.get("axis1") else None,
                        "axis1_monotonicity_a": ta["axis1"].get("monotonicity") if ta.get("axis1") else None,
                        "axis1_monotonicity_b": tb["axis1"].get("monotonicity") if tb.get("axis1") else None,
                        "axis1_values_a": list(ta["axis1"].get("values") or []) if ta.get("axis1") else [],
                        "axis1_values_b": list(tb["axis1"].get("values") or []) if tb.get("axis1") else [],
                        "axis2_a_hex": ta["axis2"]["address_hex"] if ta.get("axis2") else None,
                        "axis2_b_hex": tb["axis2"]["address_hex"] if tb.get("axis2") else None,
                        "axis2_sha256_a": ta["axis2"]["payload_sha256"] if ta.get("axis2") else None,
                        "axis2_sha256_b": tb["axis2"]["payload_sha256"] if tb.get("axis2") else None,
                        "axis2_type_a": ta["axis2"].get("type") if ta.get("axis2") else None,
                        "axis2_type_b": tb["axis2"].get("type") if tb.get("axis2") else None,
                        "axis2_count_a": ta["axis2"].get("count") if ta.get("axis2") else None,
                        "axis2_count_b": tb["axis2"].get("count") if tb.get("axis2") else None,
                        "axis2_monotonicity_a": ta["axis2"].get("monotonicity") if ta.get("axis2") else None,
                        "axis2_monotonicity_b": tb["axis2"].get("monotonicity") if tb.get("axis2") else None,
                        "axis2_values_a": list(ta["axis2"].get("values") or []) if ta.get("axis2") else [],
                        "axis2_values_b": list(tb["axis2"].get("values") or []) if tb.get("axis2") else [],
                        "call_pcs_a_hex": list(ta.get("call_pcs_hex") or []),
                        "call_pcs_b_hex": list(tb.get("call_pcs_hex") or []),
                        "enclosing_funcs_a_hex": list(ta.get("enclosing_funcs_hex") or []),
                        "enclosing_funcs_b_hex": list(tb.get("enclosing_funcs_hex") or []),
                        "reader_calls_a": list(ta.get("reader_calls") or []),
                        "reader_calls_b": list(tb.get("reader_calls") or []),
                        "shared_enclosing_code_shapes": shared_shapes,
                        "code_shape_match": bool(shared_shapes),
                        "shared_query_ram_addrs_hex": sorted(q_a & q_b),
                        "shared_dest_ram_addrs_hex": sorted(d_a & d_b),
                        "exact_query_ram_set_match": bool(q_a) and q_a == q_b,
                        "exact_dest_ram_set_match": bool(d_a) and d_a == d_b,
                        "cfg_proven_call_count_a": ta.get("cfg_proven_call_count", 0),
                        "cfg_proven_call_count_b": tb.get("cfg_proven_call_count", 0),
                        "cfg_path_consensuses_a": list(ta.get("cfg_path_consensuses") or []),
                        "cfg_path_consensuses_b": list(tb.get("cfg_path_consensuses") or []),
                        "cfg_concordance_statuses_a": list(ta.get("cfg_concordance_statuses") or []),
                        "cfg_concordance_statuses_b": list(tb.get("cfg_concordance_statuses") or []),
                        "semantic_equivalence_asserted": False,
                        "is_target_proof": False,
                    }
                )

            # 1. Exact payload matches
            for (sha, ext), lst_a in sorted(by_payload_a.items()):
                lst_b = by_payload_b.get((sha, ext))
                if not lst_b:
                    continue
                for ta in lst_a:
                    for tb in lst_b:
                        same_geom = _geometry_sig(ta) == _geometry_sig(tb)
                        ax1_eq = _axis_is_equivalent(_axis_match_status(ta, tb, "axis1"))
                        ax2_eq = _axis_is_equivalent(_axis_match_status(ta, tb, "axis2"))
                        if not same_geom:
                            stratum = "exact_table_geometry_conflict"
                        elif ta["table"] == tb["table"]:
                            stratum = (
                                "exact_table_and_axes_identical"
                                if (ax1_eq and ax2_eq)
                                else "exact_table_identical_axes_changed"
                            )
                        else:
                            stratum = (
                                "exact_table_relocated_axes_identical"
                                if (ax1_eq and ax2_eq)
                                else "exact_table_relocated_axes_changed"
                            )
                        _emit_pair(ta, tb, stratum)

            # 2. Same-address & geometry with changed payload (tuned candidate)
            for (addr, gsig), ta in sorted(by_addr_geom_a.items()):
                tb = by_addr_geom_b.get((addr, gsig))
                if tb is None or ta["payload_sha256"] == tb["payload_sha256"]:
                    continue
                ax1_eq = _axis_is_equivalent(_axis_match_status(ta, tb, "axis1"))
                ax2_eq = _axis_is_equivalent(_axis_match_status(ta, tb, "axis2"))
                if ax1_eq and ax2_eq and (ta.get("axis1") is not None or tb.get("axis1") is not None):
                    stratum = "tuned_table_identical_axes_same_addr"
                elif ax1_eq and ax2_eq:
                    stratum = "tuned_table_same_implicit_or_unaxed_same_addr"
                else:
                    stratum = "tuned_table_changed_axes_same_addr"
                _emit_pair(ta, tb, stratum)

            # 3. Same-address with changed geometry
            for addr in sorted(set(by_addr_a) & set(by_addr_b)):
                ta = by_addr_a[addr]
                tb = by_addr_b[addr]
                if _geometry_sig(ta) != _geometry_sig(tb) and (int(ta["table"]), int(tb["table"])) not in seen_edges:
                    _emit_pair(ta, tb, "same_address_geometry_changed")

            # 4. Independent axis vector matches
            axes_by_sha_a: Dict[Tuple[str, int, str], List[dict]] = defaultdict(list)
            axes_by_sha_b: Dict[Tuple[str, int, str], List[dict]] = defaultdict(list)
            for ax in pa["axes"]:
                if ax.get("payload_sha256") and (include_uniform or not ax["is_uniform_constant_byte"]):
                    axes_by_sha_a[(ax["payload_sha256"], int(ax["count"]), ax["type"])].append(ax)
            for ax in pb["axes"]:
                if ax.get("payload_sha256") and (include_uniform or not ax["is_uniform_constant_byte"]):
                    axes_by_sha_b[(ax["payload_sha256"], int(ax["count"]), ax["type"])].append(ax)

            axis_matches: List[dict] = []
            for key in sorted(set(axes_by_sha_a) & set(axes_by_sha_b)):
                for axa in axes_by_sha_a[key]:
                    for axb in axes_by_sha_b[key]:
                        axis_matches.append(
                            {
                                "address_a_hex": axa["address_hex"],
                                "address_b_hex": axb["address_hex"],
                                "same_address": axa["address"] == axb["address"],
                                "type": axa["type"],
                                "count": axa["count"],
                                "payload_sha256": axa["payload_sha256"],
                                "monotonicity": axa["monotonicity"],
                                "min_value": axa["min_value"],
                                "max_value": axa["max_value"],
                                "values": list(axa.get("values") or []),
                                "consumer_tables_a_hex": axa["consumer_tables_hex"],
                                "consumer_tables_b_hex": axb["consumer_tables_hex"],
                            }
                        )

            # 5. Direct scalar matches by exact address & usage_class
            sc_a = {int(s["address"]): s for s in pa.get("scalars", [])}
            sc_b = {int(s["address"]): s for s in pb.get("scalars", [])}
            scalar_same_addr_same_usage = 0
            scalar_same_addr_same_bytes = 0
            for s_addr in sorted(set(sc_a) & set(sc_b)):
                sa, sb = sc_a[s_addr], sc_b[s_addr]
                if sa.get("usage_class") == sb.get("usage_class"):
                    scalar_same_addr_same_usage += 1
                if sa.get("u16_preview") == sb.get("u16_preview"):
                    scalar_same_addr_same_bytes += 1

            pairwise_reports.append(
                {
                    "rom_a": la,
                    "rom_b": lb,
                    "sha256_a": pa["target"]["decoded_sha256"],
                    "sha256_b": pb["target"]["decoded_sha256"],
                    "summary": {
                        "nonuniform_tables_a": len(tables_a),
                        "nonuniform_tables_b": len(tables_b),
                        "uniform_filtered_a": uniform_filtered_a,
                        "uniform_filtered_b": uniform_filtered_b,
                        "total_table_pairs": len(pair_rows),
                        "strata_counts": dict(sorted(strata_counts.items())),
                        "pairs_with_code_shape_match": sum(1 for r in pair_rows if r["code_shape_match"]),
                        "pairs_with_exact_query_ram_match": sum(1 for r in pair_rows if r["exact_query_ram_set_match"]),
                        "pairs_with_exact_dest_ram_match": sum(1 for r in pair_rows if r["exact_dest_ram_set_match"]),
                        "shared_nonuniform_axis_vectors": len(axis_matches),
                        "shared_nonuniform_axis_relocated": sum(1 for m in axis_matches if not m["same_address"]),
                        "shared_scalar_addresses": len(set(sc_a) & set(sc_b)),
                        "scalar_same_addr_same_usage": scalar_same_addr_same_usage,
                        "scalar_same_addr_same_u16": scalar_same_addr_same_bytes,
                    },
                    "table_pairs": pair_rows,
                    "axis_matches": axis_matches,
                    "semantic_equivalence_asserted": False,
                    "is_target_proof": False,
                }
            )

    return {
        "schema": SCHEMA_COMPARE,
        "profiles": [
            {
                "rom_label": p["target"]["rom_label"],
                "decoded_sha256": p["target"]["decoded_sha256"],
                "summary": p["summary"],
            }
            for p in profiles
        ],
        "pairwise_comparisons": pairwise_reports,
        "semantic_equivalence_asserted": False,
        "is_target_proof": False,
    }


def _parse_hex_addr(raw: Optional[str]) -> Optional[int]:
    if not raw:
        return None
    s = str(raw).strip()
    if s.startswith("$"):
        s = "0x" + s[1:]
    try:
        return int(s, 16)
    except ValueError:
        return None


def audit_xml_against_rom_profile(
    xml_input: bytes | str | Path,
    rom: bytes,
    *,
    profile: Optional[dict] = None,
    rom_label: str = "target.bin",
    index_dir: Optional[Path] = Path("INDEX"),
) -> dict:
    """Audit every RomRaider XML table/scalar against pure-binary ROM reader/lookup evidence."""
    if isinstance(xml_input, Path):
        xml_bytes = xml_input.read_bytes()
        xml_label = str(xml_input)
    elif isinstance(xml_input, str):
        p = Path(xml_input)
        if "\n" not in xml_input and p.exists():
            xml_bytes = p.read_bytes()
            xml_label = str(p)
        else:
            xml_bytes = xml_input.encode("utf-8")
            xml_label = "<inline-xml>"
    else:
        xml_bytes = bytes(xml_input)
        xml_label = "<bytes-xml>"

    root = ET.fromstring(xml_bytes)
    rom_el = root.find(".//rom") or root

    if profile is None:
        profile = profile_rom_tables_and_readers(rom, rom_label=rom_label, index_dir=index_dir)

    classifier = ConstantBytePayloadClassifier()
    table_by_addr: Dict[int, dict] = {int(t["table"]): t for t in profile["tables"]}
    scalar_by_addr: Dict[int, dict] = {int(s["address"]): s for s in profile["scalars"]}
    pool_refs_by_addr: Dict[int, dict] = {
        int(k, 16): v for k, v in (profile.get("cal_pool_refs") or {}).items()
    }

    # Build enclosing ranges from helper tables and literal-pool references
    table_spans: List[Tuple[int, int, dict]] = []
    for t in profile["tables"]:
        s = int(t["table"])
        e = int(t["end_exclusive"]) if t.get("end_exclusive") is not None else s + max(1, int(t["extent_bytes"] or 1))
        table_spans.append((s, e, t))

    xml_entries: List[dict] = []
    declared_addrs: set[int] = set()
    status_counts: Counter = Counter()
    type_counts: Counter = Counter()

    for tbl in rom_el.findall("./table"):
        sa_raw = tbl.attrib.get("storageaddress")
        addr = _parse_hex_addr(sa_raw)
        if addr is None:
            continue
        declared_addrs.add(addr)
        ttype = str(tbl.attrib.get("type") or "")
        stype = _normalize_storage_type(tbl.attrib.get("storagetype") or "")
        sizex = int(tbl.attrib.get("sizex") or 1)
        sizey = int(tbl.attrib.get("sizey") or 1)
        type_counts[ttype or "unknown"] += 1

        width = (_ELEM_STRUCT.get(stype) or (1, ">B"))[0]
        expected_bytes = max(1, sizex * sizey * width)
        in_bounds = 0 <= addr < addr + expected_bytes <= len(rom)
        raw_bytes = rom[addr : addr + expected_bytes] if in_bounds else b""
        payload_sha = _sha256_bytes(raw_bytes) if in_bounds else ""
        is_uni, byte_val, _ = classifier.classify(expected_bytes, payload_sha) if in_bounds else (False, None, False)

        child_axes = []
        for ch in tbl.findall("./table"):
            asa = ch.attrib.get("storageaddress")
            ax_addr = _parse_hex_addr(asa)
            child_axes.append(
                {
                    "type": ch.attrib.get("type", ""),
                    "address": ax_addr,
                    "address_hex": _hex(ax_addr) if ax_addr is not None else None,
                    "storagetype": _normalize_storage_type(ch.attrib.get("storagetype") or ""),
                    "sizex": int(ch.attrib.get("sizex") or 1),
                    "sizey": int(ch.attrib.get("sizey") or 1),
                }
            )

        t_hit = table_by_addr.get(addr)
        s_hit = scalar_by_addr.get(addr)
        p_hit = pool_refs_by_addr.get(addr)

        if t_hit is not None:
            bin_status = "helper_lookup_confirmed"
            evidence = {
                "table_kind": t_hit["table_kind"],
                "element_type": t_hit["element_type"],
                "dim1": t_hit["dim1"],
                "dim2": t_hit["dim2"],
                "call_pcs_hex": t_hit["call_pcs_hex"],
                "enclosing_funcs_hex": t_hit["enclosing_funcs_hex"],
                "axis1_hex": t_hit["axis1"]["address_hex"] if t_hit.get("axis1") else None,
                "axis2_hex": t_hit["axis2"]["address_hex"] if t_hit.get("axis2") else None,
                "query_ram_addrs_hex": t_hit["query_ram_addrs_hex"],
                "dest_ram_addrs_hex": t_hit["dest_ram_addrs_hex"],
                "index_joins": t_hit["index_joins"],
            }
        elif s_hit is not None:
            bin_status = "direct_literal_pool_reader_confirmed"
            evidence = {
                "usage_class": s_hit["usage_class"],
                "inferred_storage": s_hit["inferred_storage"],
                "deref_widths": s_hit["deref_widths"],
                "load_forms": s_hit["load_forms"],
                "ref_pcs_hex": s_hit["ref_pcs_hex"],
                "enclosing_funcs_hex": s_hit["enclosing_funcs_hex"],
                "bitmask_ops": s_hit["bitmask_ops"],
                "compare_ops": s_hit["compare_ops"],
                "arith_ops": s_hit["arith_ops"],
                "nearby_ram_reads_hex": s_hit["nearby_ram_reads_hex"],
                "nearby_ram_writes_hex": s_hit["nearby_ram_writes_hex"],
                "index_joins": s_hit["index_joins"],
            }
        elif p_hit is not None:
            bin_status = "direct_pool_ref_unclassified"
            evidence = {
                "ref_pcs_hex": p_hit["ref_pcs_hex"],
                "load_forms": p_hit["load_forms"],
                "enclosing_funcs_hex": p_hit["enclosing_funcs_hex"],
            }
        else:
            enclosing_tbl = [
                {
                    "table_hex": th["table_hex"],
                    "offset_from_base": addr - s,
                    "table_kind": th["table_kind"],
                }
                for s, e, th in table_spans
                if s < addr < e
            ]
            # Also check struct base pointers within -0x20 bytes in cal_pool_refs
            nearby_base_refs = [
                {
                    "base_hex": pr["address_hex"],
                    "delta_bytes": addr - ba,
                    "enclosing_funcs_hex": pr["enclosing_funcs_hex"],
                }
                for ba, pr in sorted(pool_refs_by_addr.items())
                if 0 < (addr - ba) <= 0x20
            ]
            if enclosing_tbl:
                bin_status = "inside_helper_table_span"
                evidence = {"enclosing_tables": enclosing_tbl}
            elif nearby_base_refs:
                bin_status = "near_literal_pool_base_pointer"
                evidence = {"nearby_base_pointers": nearby_base_refs}
            else:
                bin_status = "no_binary_reader_found"
                evidence = {}

        status_counts[bin_status] += 1
        xml_entries.append(
            {
                "name": tbl.attrib.get("name", ""),
                "type": ttype,
                "address": addr,
                "address_hex": _hex(addr),
                "storagetype": stype,
                "sizex": sizex,
                "sizey": sizey,
                "expected_bytes": expected_bytes,
                "in_bounds": in_bounds,
                "payload_sha256": payload_sha,
                "is_uniform_constant_byte": bool(is_uni),
                "constant_byte_value": f"{byte_val:02x}" if byte_val is not None else "",
                "child_axes": child_axes,
                "binary_status": bin_status,
                "binary_evidence": evidence,
            }
        )

    absent_nonuniform_tables = [
        {
            "address_hex": t["table_hex"],
            "table_kind": t["table_kind"],
            "element_type": t["element_type"],
            "dim1": t["dim1"],
            "dim2": t["dim2"],
            "extent_bytes": t["extent_bytes"],
            "axis1_hex": t["axis1"]["address_hex"] if t.get("axis1") else None,
        }
        for t in profile["tables"]
        if int(t["table"]) not in declared_addrs and not t["is_uniform_constant_byte"]
    ]
    absent_scalars_count = sum(
        1 for s in profile["scalars"] if int(s["address"]) not in declared_addrs
    )

    return {
        "schema": SCHEMA_XML_AUDIT,
        "xml_source": xml_label,
        "target": profile["target"],
        "index_adapter": profile["index_adapter"],
        "summary": {
            "xml_object_count": len(xml_entries),
            "xml_type_counts": dict(sorted(type_counts.items())),
            "binary_status_counts": dict(sorted(status_counts.items())),
            "binary_nonuniform_tables_not_in_xml": len(absent_nonuniform_tables),
            "binary_scalars_not_in_xml": absent_scalars_count,
        },
        "xml_objects": xml_entries,
        "binary_nonuniform_tables_not_in_xml": absent_nonuniform_tables,
        "semantic_equivalence_asserted": False,
        "is_target_proof": False,
    }
