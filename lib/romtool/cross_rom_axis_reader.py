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
from sh705x_discovery_v2 import (  # noqa: E402
    discover_cal_scalars,
    extract_calls_enhanced,
    extract_implicit_grids,
)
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


def profile_rom_tables_and_readers(
    rom: bytes,
    *,
    rom_label: str = "rom.bin",
    raw_container_sha256: Optional[str] = None,
    enhanced_window: int = 128,
    index_dir: Optional[Path] = Path("INDEX"),
    expected_el19a_sha256: str = DEFAULT_EL19A_SHA256,
    min_cal_addr: int = DEFAULT_MIN_CAL_ADDR,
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

        grp["reader_calls"].append(
            {
                "call_pc": cpc,
                "call_pc_hex": _hex(cpc),
                "helper_hex": _hex(h_addr),
                "enclosing_func_hex": fc_hex,
                "code_shape_sha256": fc_shape,
                "gbr_bases_hex": tr.get("gbr_bases_hex", []),
                "pre_call_ram_hex": q_rams,
                "post_call_ram_hex": d_rams,
                "query_signature": q_sig,
                "dest_signature": d_sig,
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
        grp["query_signature_sha256"] = _sha256_json(sorted(grp["query_ram_addrs_hex"]))
        grp["dest_signature_sha256"] = _sha256_json(sorted(grp["dest_ram_addrs_hex"]))
        tables_out.append(grp)

    axes_out = sorted(axis_registry.values(), key=lambda a: (a["address"], a["type"], a["count"]))
    nonuniform_tables = sum(1 for t in tables_out if not t["is_uniform_constant_byte"])
    with_explicit_axis1 = sum(1 for t in tables_out if t["axis1"] is not None)
    with_implicit_axis1 = sum(1 for t in tables_out if t["implicit_axis1"] is not None)

    return {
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
        },
        "tables": tables_out,
        "axes": axes_out,
        "scalars": scalar_bundle["scalars"],
        "cal_pool_refs": {f"0x{k:05X}": v for k, v in sorted(cal_pool_refs.items())},
        "semantic_equivalence_asserted": False,
        "is_target_proof": False,
    }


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
                        "extent_bytes_a": ta["extent_bytes"],
                        "extent_bytes_b": tb["extent_bytes"],
                        "payload_sha256_a": ta["payload_sha256"],
                        "payload_sha256_b": tb["payload_sha256"],
                        "axis1_status": ax1_status,
                        "axis2_status": ax2_status,
                        "axis1_a_hex": ta["axis1"]["address_hex"] if ta.get("axis1") else None,
                        "axis1_b_hex": tb["axis1"]["address_hex"] if tb.get("axis1") else None,
                        "axis1_sha256_a": ta["axis1"]["payload_sha256"] if ta.get("axis1") else None,
                        "axis1_sha256_b": tb["axis1"]["payload_sha256"] if tb.get("axis1") else None,
                        "axis2_a_hex": ta["axis2"]["address_hex"] if ta.get("axis2") else None,
                        "axis2_b_hex": tb["axis2"]["address_hex"] if tb.get("axis2") else None,
                        "shared_enclosing_code_shapes": shared_shapes,
                        "code_shape_match": bool(shared_shapes),
                        "shared_query_ram_addrs_hex": sorted(q_a & q_b),
                        "shared_dest_ram_addrs_hex": sorted(d_a & d_b),
                        "exact_query_ram_set_match": bool(q_a) and q_a == q_b,
                        "exact_dest_ram_set_match": bool(d_a) and d_a == d_b,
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
