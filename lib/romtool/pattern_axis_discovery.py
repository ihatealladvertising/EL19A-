"""Independent pattern-first calibration axis discovery, table association,
and address-independent cross-ROM vector correspondence for SH705x ROMs.

Design boundaries (WO90344):
- Purely additive provider alongside existing helper-first, direct-reader,
  and alias-aware infrastructure; never replaces or downgrades them.
- Zero discovery seeding from helper calls, helper table roots, A2L/XML
  declarations, donor axis lists, or calibration evaluation anchors.
- Distinguishes raw vector discovery, structural axis plausibility,
  table-dimension binding (with X vs Y dimension role split), and physical
  domain claims. A pattern or shape match is never semantic target proof
  (`is_target_proof = False`, `semantic_equivalence_asserted = False`).
- Unmapped virtual/RAM/ROM-EA addresses are never coerced into `file_offset`.
"""
from __future__ import annotations

import hashlib
import math
import struct
from collections import Counter, defaultdict
from operator import mul
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

PATTERN_DISCOVERY_SCHEMA = "sh705x-pattern-axis-discovery-v1"
REGION_COVERAGE_SCHEMA = "sh705x-pattern-region-coverage-v1"
VECTOR_ASSOCIATION_SCHEMA = "sh705x-pattern-axis-table-association-v1"
TABLE_CANDIDATE_SCHEMA = "sh705x-target-local-table-candidates-v1"
CROSS_ROM_CORRESPONDENCE_SCHEMA = "sh705x-cross-rom-vector-correspondence-v1"
OUTPUT_SCHEMA_VERSION = "1.0.0"

STANDARD_CALIBRATION_COUNTS: Tuple[int, ...] = (8, 16, 32)

# SH705x Big-Endian storage interpretations. Width, struct fmt, signedness, byte_order, align.
_STORAGE_SPECS: Dict[str, Tuple[int, str, str, str, int]] = {
    "uint8": (1, ">B", "unsigned", "single_byte", 1),
    "int8": (1, ">b", "signed", "single_byte", 1),
    "uint16": (2, ">H", "unsigned", "big_endian", 2),
    "int16": (2, ">h", "signed", "big_endian", 2),
    "uint32": (4, ">I", "unsigned", "big_endian", 4),
    "int32": (4, ">i", "signed", "big_endian", 4),
}

_TYPE_ALIASES: Dict[str, str] = {
    "ubyte": "uint8",
    "byte": "uint8",
    "uint8": "uint8",
    "sbyte": "int8",
    "int8": "int8",
    "uword": "uint16",
    "word": "uint16",
    "uint16": "uint16",
    "sword": "int16",
    "int16": "int16",
    "ulong": "uint32",
    "uint32": "uint32",
    "slong": "int32",
    "int32": "int32",
}

CORRESPONDENCE_CLASSES: Tuple[str, ...] = (
    "EXACT_RAW_TYPED",
    "EXACT_RAW_COMPATIBLE_ALTERNATE_DECL",
    "AFFINE_NORMALIZED_MATCH",
    "NORMALIZED_SHAPE_OR_NONLINEAR_ONLY",
    "PARTIAL_SUBSEQUENCE_MATCH",
    "MORPHOLOGY_ONLY_CANDIDATE",
    "NO_MATCH_OR_UNAVAILABLE",
)


def normalize_storage_type(raw_type: Any) -> Optional[str]:
    text = str(raw_type or "").strip().lower()
    return _TYPE_ALIASES.get(text)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _hex(value: Optional[int], width: int = 5) -> Optional[str]:
    if value is None:
        return None
    return f"0x{int(value):0{width}X}"


def _int_or_none(value: Any) -> Optional[int]:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    text = str(value).strip()
    if not text:
        return None
    try:
        return int(text, 16 if text.lower().startswith("0x") else 10)
    except ValueError:
        return None


def _alias_provenance(
    address_alias_map: Optional[Mapping[str, Any]],
    alias_map_sha256: Optional[str] = None,
) -> dict[str, Any]:
    if not isinstance(address_alias_map, Mapping):
        return {
            "available": False,
            "alias_map_id": None,
            "alias_map_sha256": None,
            "target_rom_sha256": None,
            "alias_count": 0,
            "unmapped_domains_coerced": False,
        }
    return {
        "available": True,
        "alias_map_id": address_alias_map.get("alias_id") or address_alias_map.get("alias_map_id"),
        "alias_map_sha256": alias_map_sha256,
        "target_rom_sha256": address_alias_map.get("target_rom_sha256"),
        "alias_count": len(address_alias_map.get("aliases") or []),
        "unmapped_domains_coerced": False,
    }


def classify_rom_regions(
    rom: bytes,
    *,
    address_space: str = "file_offset",
    explicit_regions: Optional[Sequence[Tuple[int, int, str, str]]] = None,
    address_alias_map: Optional[Mapping[str, Any]] = None,
    alias_map_sha256: Optional[str] = None,
    min_fill_bytes: int = 128,
    fill_boundary_margin: int = 2,
    exclude_ivt: bool = True,
) -> dict[str, Any]:
    """Build explicit, gap-free structural region coverage for a ROM image.

    Regions are derived purely from image bytes, structural header size,
    and optional user-supplied layout overrides (`scanned`, `excluded`,
    `unknown`, `unsupported`). Never invents a generic calibration window or
    coerces unmapped virtual domains.
    """
    n = len(rom)
    if n == 0:
        return {
            "schema": REGION_COVERAGE_SCHEMA,
            "output_schema_version": OUTPUT_SCHEMA_VERSION,
            "rom_size_bytes": 0,
            "address_space": str(address_space),
            "scanned_bytes": 0,
            "excluded_bytes": 0,
            "unknown_bytes": 0,
            "unsupported_bytes": 0,
            "region_counts": {"scanned": 0, "excluded": 0, "unknown": 0, "unsupported": 0},
            "regions": [],
            "scanned_intervals": [],
            "external_or_unmapped_domains": [
                {
                    "domain": "ram_mirror_or_peripheral",
                    "classification": "unsupported",
                    "reason": "no_raw_bytes_in_decoded_image_without_explicit_alias_map",
                }
            ],
            "alias_map_provenance": _alias_provenance(address_alias_map, alias_map_sha256),
        }

    # Build partition boundaries across [0, n)
    overrides: List[Tuple[int, int, str, str]] = []
    if exclude_ivt and n >= 0x4000:
        overrides.append((0, min(0x400, n), "excluded", "interrupt_vector_table_region"))

    if min_fill_bytes > 0:
        i = 0
        while i < n:
            b = rom[i]
            j = i + 1
            while j < n and rom[j] == b:
                j += 1
            if j - i >= min_fill_bytes:
                # Retain small margin inside constant-fill boundaries so an
                # adjacent multi-byte vector with leading 0x00 / trailing 0x00
                # (or 0xFF) is never clipped at the boundary.
                margin = max(0, int(fill_boundary_margin))
                es = min(j, i + margin)
                ee = max(es, j - margin)
                if ee > es:
                    overrides.append((es, ee, "excluded", f"constant_byte_fill_0x{b:02X}"))
            i = j

    # Track non-ROM virtual/external domain constraints separately.
    external_domains: List[dict[str, Any]] = [
        {
            "domain": "sh705x_ram_or_mmio_space",
            "address_range": "0xFFFF0000..0xFFFFFFFF",
            "classification": "unsupported",
            "reason": "volatile_ram_and_mmio_not_present_in_static_rom_bytes",
        }
    ]
    if not isinstance(address_alias_map, Mapping):
        external_domains.append({
            "domain": "unmapped_rom_ea_or_ram_mirror",
            "classification": "unsupported",
            "reason": "explicit_validated_alias_map_not_supplied;no_domain_coercion",
        })

    allowed_classes = {"scanned", "excluded", "unknown", "unsupported"}
    explicit_list: List[Tuple[int, int, str, str]] = []
    if explicit_regions:
        for start, end, cls_name, reason in explicit_regions:
            cls_norm = str(cls_name or "").strip().lower()
            if cls_norm not in allowed_classes:
                raise ValueError(f"Invalid region classification {cls_name!r}")
            s = max(0, min(n, int(start)))
            e = max(s, min(n, int(end)))
            if e > s:
                explicit_list.append((s, e, cls_norm, str(reason or "explicit_region_override")))

    # Break [0, n) at all segment endpoints cleanly.
    points = {0, n}
    for s, e, _, _ in overrides:
        points.add(s)
        points.add(e)
    for s, e, _, _ in explicit_list:
        points.add(s)
        points.add(e)
    sorted_pts = sorted(points)

    raw_segments: List[dict[str, Any]] = []
    for idx in range(len(sorted_pts) - 1):
        s, e = sorted_pts[idx], sorted_pts[idx + 1]
        if e <= s:
            continue
        cls_name = "scanned"
        reason = "eligible_decoded_rom_bytes"
        # First structural rules, then explicit overrides take precedence
        for os_, oe_, ocls, orea in overrides:
            if os_ <= s and e <= oe_:
                cls_name, reason = ocls, orea
                break
        for xs, xe, xcls, xrea in explicit_list:
            if xs <= s and e <= xe:
                cls_name, reason = xcls, xrea
        raw_segments.append({
            "start": s,
            "end_exclusive": e,
            "start_hex": _hex(s),
            "end_exclusive_hex": _hex(e),
            "byte_length": e - s,
            "classification": cls_name,
            "reason": reason,
        })

    # Merge adjacent segments with identical classification & reason
    merged: List[dict[str, Any]] = []
    for seg in raw_segments:
        if (
            merged
            and merged[-1]["end_exclusive"] == seg["start"]
            and merged[-1]["classification"] == seg["classification"]
            and merged[-1]["reason"] == seg["reason"]
        ):
            prev = merged[-1]
            prev["end_exclusive"] = seg["end_exclusive"]
            prev["end_exclusive_hex"] = seg["end_exclusive_hex"]
            prev["byte_length"] = prev["end_exclusive"] - prev["start"]
        else:
            merged.append(seg)

    by_class_bytes = {"scanned": 0, "excluded": 0, "unknown": 0, "unsupported": 0}
    by_class_counts = {"scanned": 0, "excluded": 0, "unknown": 0, "unsupported": 0}
    scanned_intervals: List[Tuple[int, int]] = []
    for seg in merged:
        c = seg["classification"]
        by_class_bytes[c] += seg["byte_length"]
        by_class_counts[c] += 1
        if c == "scanned":
            if scanned_intervals and scanned_intervals[-1][1] == seg["start"]:
                scanned_intervals[-1] = (scanned_intervals[-1][0], seg["end_exclusive"])
            else:
                scanned_intervals.append((seg["start"], seg["end_exclusive"]))

    return {
        "schema": REGION_COVERAGE_SCHEMA,
        "output_schema_version": OUTPUT_SCHEMA_VERSION,
        "rom_size_bytes": n,
        "address_space": str(address_space),
        "scanned_bytes": by_class_bytes["scanned"],
        "excluded_bytes": by_class_bytes["excluded"],
        "unknown_bytes": by_class_bytes["unknown"],
        "unsupported_bytes": by_class_bytes["unsupported"],
        "region_counts": by_class_counts,
        "regions": merged,
        "scanned_intervals": scanned_intervals,
        "external_or_unmapped_domains": external_domains,
        "alias_map_provenance": _alias_provenance(address_alias_map, alias_map_sha256),
    }


def _vector_shape_metrics(vals: Sequence[int]) -> dict[str, Any]:
    """Compute explainable shape, monotonicity, step uniformity, linearity, and entropy."""
    n = len(vals)
    if n == 0:
        return {}
    if n == 1:
        return {
            "monotonicity": "single_point",
            "stored_order": "single_point",
            "distinct_values": 1,
            "uniqueness_ratio": 1.0,
            "min_value": vals[0],
            "max_value": vals[0],
            "value_range": 0,
            "min_step": 0,
            "max_step": 0,
            "mean_step": 0.0,
            "step_uniformity": 1.0,
            "linearity_rmse": 0.0,
            "linearity_r2": 1.0,
            "shannon_entropy": 0.0,
            "pattern_class": "constant_flat",
        }

    diffs = [vals[i + 1] - vals[i] for i in range(n - 1)]
    distinct_cnt = len(set(vals))
    uniqueness_ratio = round(distinct_cnt / n, 6)
    min_v = min(vals)
    max_v = max(vals)
    val_range = max_v - min_v

    all_zero = all(d == 0 for d in diffs)
    if all_zero:
        mono = "constant"
        stored_order = "constant"
    elif all(d > 0 for d in diffs):
        mono = "strictly_increasing"
        stored_order = "ascending"
    elif all(d >= 0 for d in diffs):
        mono = "non_decreasing"
        stored_order = "ascending_non_strict"
    elif all(d < 0 for d in diffs):
        mono = "strictly_decreasing"
        stored_order = "descending"
    elif all(d <= 0 for d in diffs):
        mono = "non_increasing"
        stored_order = "descending_non_strict"
    else:
        mono = "non_monotonic"
        stored_order = "non_monotonic"

    abs_diffs = [abs(d) for d in diffs]
    min_step = min(abs_diffs)
    max_step = max(abs_diffs)
    mean_step = sum(abs_diffs) / len(abs_diffs)

    # Compute OLS linearity vs index (0..n-1) in pure Python
    mean_x = (n - 1) / 2.0
    mean_y = sum(vals) / n
    ss_x = (n * (n * n - 1)) / 12.0
    cov_xy = sum((i - mean_x) * (vals[i] - mean_y) for i in range(n))
    ss_tot = sum((vals[i] - mean_y) ** 2 for i in range(n))
    if ss_x > 0:
        slope = cov_xy / ss_x
        intercept = mean_y - slope * mean_x
        ss_res = sum((vals[i] - (slope * i + intercept)) ** 2 for i in range(n))
    else:
        ss_res = 0.0
    rmse = math.sqrt(ss_res / n)
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 1.0

    # Step uniformity: 1.0 means constant step size; lower means non-uniform / piecewise
    if max_step == 0:
        step_uniformity = 1.0
    elif len(abs_diffs) > 1:
        step_var = sum((d - mean_step) ** 2 for d in abs_diffs) / len(abs_diffs)
        step_cv = math.sqrt(step_var) / mean_step if mean_step > 0 else 0.0
        step_uniformity = round(1.0 / (1.0 + step_cv), 6)
    else:
        step_uniformity = 1.0

    # Shannon entropy across element distribution (bits)
    counts = Counter(vals)
    entropy = 0.0
    for c in counts.values():
        p = c / n
        entropy -= p * math.log2(p)

    # Assign descriptive pattern class covering all WO90344 classes cleanly
    if mono == "constant":
        pattern_class = "constant_flat"
    elif mono == "non_monotonic":
        pattern_class = "non_monotonic_control"
    elif mono in ("non_decreasing", "non_increasing"):
        pattern_class = "non_strict_monotonic_with_repeats"
    else:
        # Strictly increasing or strictly decreasing: distinguish piecewise/irregular from smooth
        rel_rmse = (rmse / val_range) if val_range > 0 else 0.0
        step_ratio = (max_step / min_step) if min_step > 0 else float(max_step)
        if step_uniformity < 0.70 or rel_rmse >= 0.04 or step_ratio >= 3.0:
            pattern_class = "piecewise_irregular_monotonic"
        elif mono == "strictly_increasing":
            pattern_class = "strictly_increasing"
        else:
            pattern_class = "strictly_decreasing"

    return {
        "monotonicity": mono,
        "stored_order": stored_order,
        "distinct_values": distinct_cnt,
        "uniqueness_ratio": uniqueness_ratio,
        "min_value": min_v,
        "max_value": max_v,
        "value_range": val_range,
        "min_step": min_step,
        "max_step": max_step,
        "mean_step": round(mean_step, 6),
        "step_uniformity": step_uniformity,
        "linearity_rmse": round(rmse, 6),
        "linearity_r2": round(r2, 6),
        "shannon_entropy": round(entropy, 6),
        "pattern_class": pattern_class,
    }


def _make_vector_record(
    *,
    rom: bytes,
    rom_sha256: str,
    start: int,
    elem_type: str,
    vals: Sequence[int],
    address_space: str,
    boundary_split_kind: str,
    is_maximal_run: bool,
    retention_reason: str,
    plausibility_tier: str,
    alias_provenance: Mapping[str, Any],
    input_path: Optional[str] = None,
    container_sha256: Optional[str] = None,
) -> dict[str, Any]:
    width, _fmt, signedness, byte_order, _align = _STORAGE_SPECS[elem_type]
    count = len(vals)
    byte_len = count * width
    end = start + byte_len
    raw = rom[start:end]
    payload_sha = _sha256_bytes(raw)
    metrics = _vector_shape_metrics(vals)
    vector_id = (
        f"patvec:{rom_sha256[:12]}:{address_space}:0x{start:05X}:"
        f"{byte_len}:{elem_type}:{byte_order}:{payload_sha[:12]}"
    )
    return {
        "vector_id": vector_id,
        "target_rom_sha256": rom_sha256,
        "input_path": input_path,
        "container_sha256": container_sha256,
        "address_space": address_space,
        "alias_map_provenance": dict(alias_provenance),
        "address": start,
        "address_hex": _hex(start),
        "end_exclusive": end,
        "end_exclusive_hex": _hex(end),
        "byte_length": byte_len,
        "stride_bytes": width,
        "element_type": elem_type,
        "element_width_bytes": width,
        "signedness": signedness,
        "byte_order": byte_order,
        "count": count,
        "raw_bytes_hex": raw.hex(),
        "raw_values": list(vals),
        "payload_sha256": payload_sha,
        **metrics,
        "is_standard_length": count in STANDARD_CALIBRATION_COUNTS,
        "is_even_aligned": (start % 2) == 0,
        "is_maximal_run": bool(is_maximal_run),
        "boundary_split_kind": boundary_split_kind,
        "plausibility_tier": plausibility_tier,
        "retention_reason": retention_reason,
        "evidence_class": "target_pattern_structural",
        "derived_from_helpers": False,
        "derived_from_anchors": False,
        "is_target_proof": False,
        "semantic_equivalence_asserted": False,
    }


def _plausibility_tier(metrics: Mapping[str, Any], start: int, count: int) -> str:
    pclass = str(metrics.get("pattern_class") or "")
    mono = str(metrics.get("monotonicity") or "")
    if pclass in ("constant_flat", "non_monotonic_control"):
        return "low_control"
    if mono in ("strictly_increasing", "strictly_decreasing") and count in STANDARD_CALIBRATION_COUNTS:
        if (start % 2) == 0:
            return "high"
        return "medium"
    if mono in ("non_decreasing", "non_increasing") and float(metrics.get("uniqueness_ratio") or 0.0) >= 0.70:
        if count in STANDARD_CALIBRATION_COUNTS and (start % 2) == 0:
            return "high"
        return "medium"
    return "medium"


def discover_pattern_vectors(
    rom: bytes,
    *,
    address_space: str = "file_offset",
    region_coverage: Optional[Mapping[str, Any]] = None,
    explicit_regions: Optional[Sequence[Tuple[int, int, str, str]]] = None,
    address_alias_map: Optional[Mapping[str, Any]] = None,
    alias_map_sha256: Optional[str] = None,
    target_rom_sha256: Optional[str] = None,
    input_path: Optional[str] = None,
    container_sha256: Optional[str] = None,
    min_points: int = 6,
    min_distinct: int = 4,
    min_uniqueness_ratio: float = 0.50,
    standard_lengths: Tuple[int, ...] = STANDARD_CALIBRATION_COUNTS,
    max_run_points: int = 64,
    include_32bit: bool = False,
    max_controls: int = 64,
    exclude_ivt: bool = True,
) -> dict[str, Any]:
    """Independently discover typed pattern vectors from scanned ROM regions.

    Zero helper calls, table roots, UpRev anchors, expected axes, or A2L
    declarations are accepted or inspected. Alternate overlapping types,
    signedness, and split boundaries are preserved without forced collapse.
    """
    if min_points < 2:
        raise ValueError("min_points must be >= 2")
    rom_sha = (target_rom_sha256 or _sha256_bytes(rom)).lower()
    coverage = dict(region_coverage) if isinstance(region_coverage, Mapping) else classify_rom_regions(
        rom,
        address_space=address_space,
        explicit_regions=explicit_regions,
        address_alias_map=address_alias_map,
        alias_map_sha256=alias_map_sha256,
        fill_boundary_margin=4 if include_32bit else 2,
        exclude_ivt=exclude_ivt,
    )
    alias_prov = dict(coverage.get("alias_map_provenance") or _alias_provenance(address_alias_map, alias_map_sha256))
    scanned_intervals: List[Tuple[int, int]] = [
        (int(s), int(e)) for s, e in (coverage.get("scanned_intervals") or [])
    ]
    if not scanned_intervals and coverage.get("regions"):
        for reg in coverage["regions"]:
            if reg.get("classification") == "scanned":
                scanned_intervals.append((int(reg["start"]), int(reg["end_exclusive"])))

    active_types = ["uint8", "int8", "uint16", "int16"]
    if include_32bit:
        active_types.extend(["uint32", "int32"])

    rejected_counts: Counter[str] = Counter()
    # Keyed by (start, elem_type, count) to deduplicate overlapping boundary slices while preserving distinct types/lengths
    emitted_by_key: Dict[Tuple[int, str, int], dict[str, Any]] = {}
    constant_candidates: List[Tuple[int, str, int, List[int]]] = []
    non_monotonic_candidates: List[Tuple[int, str, int, List[int]]] = []

    ctrl_win = min(8, max(min_points, 4))

    for elem_type in active_types:
        width, fmt, _signedness, _byte_order, align = _STORAGE_SPECS[elem_type]
        for rs, re in scanned_intervals:
            rem = rs % align
            s0 = rs if rem == 0 else rs + (align - rem)
            if re - s0 < width * min_points:
                continue
            vals = [struct.unpack_from(fmt, rom, off)[0] for off in range(s0, re - width + 1, width)]
            m = len(vals)

            # 1) Maximal contiguous constant runs (>= min_points)
            c_start = 0
            for idx in range(1, m + 1):
                if idx == m or vals[idx] != vals[c_start]:
                    c_len = idx - c_start
                    if c_len >= min_points:
                        keep_len = min(c_len, max_run_points)
                        constant_candidates.append((s0 + c_start * width, elem_type, keep_len, vals[c_start : c_start + keep_len]))
                    c_start = idx

            # 2) Maximal non-strict monotonic runs (increasing and decreasing), preserving strict splits + standard boundary splits
            for want_dir in (1, -1):
                start_idx = 0
                for idx in range(1, m + 1):
                    cont = False
                    if idx < m:
                        d = vals[idx] - vals[idx - 1]
                        cont = (d >= 0) if want_dir == 1 else (d <= 0)
                    if not cont:
                        run_len = idx - start_idx
                        if run_len >= min_points:
                            sub = vals[start_idx:idx]

                            def _try_emit(a_idx: int, ln: int, split_kind: str, is_max: bool) -> None:
                                if ln < min_points:
                                    rejected_counts["below_min_points"] += 1
                                    return
                                if ln > max_run_points:
                                    rejected_counts["exceeds_max_run_points"] += 1
                                    return
                                off = s0 + a_idx * width
                                key = (off, elem_type, ln)
                                if key in emitted_by_key:
                                    rejected_counts["deduplicated_same_type_span"] += 1
                                    return
                                sl = vals[a_idx : a_idx + ln]
                                dcnt = len(set(sl))
                                if dcnt <= 1:
                                    rejected_counts["constant_flat_in_monotonic_pass"] += 1
                                    return
                                req_dist = 3 if ln < 6 else int(min_distinct)
                                if dcnt < req_dist or (dcnt / ln) < float(min_uniqueness_ratio):
                                    rejected_counts["low_diversity_plateau_below_threshold"] += 1
                                    return
                                rec = _make_vector_record(
                                    rom=rom,
                                    rom_sha256=rom_sha,
                                    start=off,
                                    elem_type=elem_type,
                                    vals=sl,
                                    address_space=address_space,
                                    boundary_split_kind=split_kind,
                                    is_maximal_run=is_max,
                                    retention_reason="",
                                    plausibility_tier="",
                                    alias_provenance=alias_prov,
                                    input_path=input_path,
                                    container_sha256=container_sha256,
                                )
                                tier = _plausibility_tier(rec, off, ln)
                                rec["plausibility_tier"] = tier
                                if not is_max:
                                    rec["retention_reason"] = f"retained_boundary_split_{rec['pattern_class']}"
                                elif rec["is_standard_length"]:
                                    rec["retention_reason"] = f"retained_standard_length_{rec['pattern_class']}"
                                else:
                                    rec["retention_reason"] = f"retained_{rec['pattern_class']}"
                                emitted_by_key[key] = rec

                            if len(set(sub)) >= 2:
                                _try_emit(start_idx, run_len, "maximal_non_strict", True)

                                # Strict monotonic sub-runs inside non-strict run (e.g. touching plateau ends like 64512 == 64512)
                                st = 0
                                for k in range(1, run_len + 1):
                                    st_cont = (k < run_len) and ((sub[k] > sub[k - 1]) if want_dir == 1 else (sub[k] < sub[k - 1]))
                                    if not st_cont:
                                        s_len = k - st
                                        if s_len >= min_points:
                                            _try_emit(start_idx + st, s_len, "maximal_strict", True)
                                            for std_len in standard_lengths:
                                                if s_len > std_len:
                                                    _try_emit(start_idx + st, std_len, "prefix_standard_length", False)
                                                    _try_emit(start_idx + k - std_len, std_len, "suffix_standard_length", False)
                                                    rem_len = s_len - std_len
                                                    if min_points <= rem_len <= max_run_points:
                                                        _try_emit(start_idx + st + std_len, rem_len, "post_prefix_remainder", False)
                                                    if rem_len <= 6:
                                                        for shift in range(1, rem_len):
                                                            _try_emit(start_idx + st + shift, std_len, "interior_standard_length_shift", False)
                                        st = k

                                # Standard-length prefix/suffix on full non-strict run (e.g. trailing repeated clamping values)
                                for std_len in standard_lengths:
                                    if run_len > std_len:
                                        _try_emit(start_idx, std_len, "prefix_standard_length", False)
                                        _try_emit(idx - std_len, std_len, "suffix_standard_length", False)
                                        if run_len - std_len <= 6:
                                            for shift in range(1, run_len - std_len):
                                                _try_emit(start_idx + shift, std_len, "interior_standard_length_shift", False)
                        start_idx = idx

            # 3) Non-monotonic negative control windows (even aligned for 16/32-bit, byte aligned for 8-bit)
            if m >= ctrl_win:
                step = ctrl_win
                for pos in range(0, m - ctrl_win + 1, step):
                    wvals = vals[pos : pos + ctrl_win]
                    if len(set(wvals)) <= 1:
                        continue
                    diffs = [wvals[k + 1] - wvals[k] for k in range(ctrl_win - 1)]
                    if not (all(d >= 0 for d in diffs) or all(d <= 0 for d in diffs)):
                        non_monotonic_candidates.append((s0 + pos * width, elem_type, ctrl_win, wvals))

    # Bounded deterministic retention for constant_flat and non_monotonic_control classes
    constant_total = len(constant_candidates)
    non_mono_total = len(non_monotonic_candidates)
    retained_constants = 0
    if constant_total > 0 and max_controls > 0:
        stride_c = max(1, constant_total // max_controls)
        chosen_c = constant_candidates[::stride_c][:max_controls]
        for off, etype, ln, cvals in chosen_c:
            key = (off, etype, ln)
            if key not in emitted_by_key:
                emitted_by_key[key] = _make_vector_record(
                    rom=rom,
                    rom_sha256=rom_sha,
                    start=off,
                    elem_type=etype,
                    vals=cvals,
                    address_space=address_space,
                    boundary_split_kind="constant_flat_run",
                    is_maximal_run=True,
                    retention_reason="retained_constant_flat_control",
                    plausibility_tier="low_control",
                    alias_provenance=alias_prov,
                    input_path=input_path,
                    container_sha256=container_sha256,
                )
                retained_constants += 1
        if constant_total > retained_constants:
            rejected_counts["constant_flat_truncated_beyond_control_cap"] += constant_total - retained_constants

    retained_non_mono = 0
    if non_mono_total > 0 and max_controls > 0:
        stride_n = max(1, non_mono_total // max_controls)
        chosen_n = non_monotonic_candidates[::stride_n][:max_controls]
        for off, etype, ln, nvals in chosen_n:
            key = (off, etype, ln)
            if key not in emitted_by_key:
                emitted_by_key[key] = _make_vector_record(
                    rom=rom,
                    rom_sha256=rom_sha,
                    start=off,
                    elem_type=etype,
                    vals=nvals,
                    address_space=address_space,
                    boundary_split_kind="non_monotonic_control_window",
                    is_maximal_run=False,
                    retention_reason="retained_non_monotonic_control",
                    plausibility_tier="low_control",
                    alias_provenance=alias_prov,
                    input_path=input_path,
                    container_sha256=container_sha256,
                )
                retained_non_mono += 1
        if non_mono_total > retained_non_mono:
            rejected_counts["non_monotonic_not_retained_beyond_control_cap"] += non_mono_total - retained_non_mono

    vectors = sorted(
        emitted_by_key.values(),
        key=lambda row: (int(row["address"]), int(row["byte_length"]), str(row["element_type"]), str(row["vector_id"])),
    )

    by_class = Counter(row["pattern_class"] for row in vectors)
    by_type = Counter(row["element_type"] for row in vectors)
    by_mono = Counter(row["monotonicity"] for row in vectors)
    by_tier = Counter(row["plausibility_tier"] for row in vectors)
    unique_payloads = len({row["payload_sha256"] for row in vectors})
    unique_starts = len({row["address"] for row in vectors})

    return {
        "schema": PATTERN_DISCOVERY_SCHEMA,
        "output_schema_version": OUTPUT_SCHEMA_VERSION,
        "target_rom_sha256": rom_sha,
        "input_path": input_path,
        "container_sha256": container_sha256,
        "address_space": address_space,
        "alias_map_provenance": alias_prov,
        "configuration": {
            "min_points": int(min_points),
            "min_distinct": int(min_distinct),
            "min_uniqueness_ratio": float(min_uniqueness_ratio),
            "standard_lengths": list(standard_lengths),
            "max_run_points": int(max_run_points),
            "include_32bit": bool(include_32bit),
            "max_controls": int(max_controls),
            "supported_storage_types": active_types,
        },
        "region_coverage": coverage,
        "summary": {
            "total_vectors_emitted": len(vectors),
            "unique_raw_payload_count": unique_payloads,
            "unique_start_address_count": unique_starts,
            "counts_by_pattern_class": dict(sorted(by_class.items())),
            "counts_by_element_type": dict(sorted(by_type.items())),
            "counts_by_monotonicity": dict(sorted(by_mono.items())),
            "counts_by_plausibility_tier": dict(sorted(by_tier.items())),
            "filtered_or_rejected_counts": dict(sorted(rejected_counts.items())),
            "control_sample_counts": {
                "constant_flat_total_detected": constant_total,
                "constant_flat_retained": retained_constants,
                "non_monotonic_total_windows_evaluated": non_mono_total,
                "non_monotonic_retained": retained_non_mono,
            },
        },
        "vectors": vectors,
        "evidence_policy": {
            "helper_calls_used_as_seeds": False,
            "anchors_or_a2l_used_as_seeds": False,
            "unmapped_addresses_coerced": False,
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
            "physical_semantics_assigned": False,
        },
    }


def discover_target_local_table_candidates(
    rom: bytes,
    pattern_vectors: Sequence[Mapping[str, Any]],
    *,
    region_coverage: Optional[Mapping[str, Any]] = None,
    address_space: str = "file_offset",
    target_rom_sha256: Optional[str] = None,
    max_candidates: int = 512,
    neighbor_word_offsets: Sequence[int] = (-8, -4, 4, 8),
    min_payload_peek_bytes: int = 16,
    min_payload_distinct_bytes: int = 4,
    min_vector_points: int = 4,
    max_axis_occurrences_per_candidate: int = 64,
) -> dict[str, Any]:
    """Independent target-local table-candidate provider (no helper/anchor seeds).

    Seeds only from decoded ROM bytes and already-discovered pattern vector
    addresses: an aligned big-endian 32-bit literal pointer to a pattern vector
    is treated as evidence of a table/axis descriptor cluster when an adjacent
    aligned literal points into a plausible non-constant payload block. Every
    candidate keeps provider provenance and marks role order and geometry as
    provisional, never target proof.
    """
    rom_sha = (target_rom_sha256 or _sha256_bytes(rom)).lower()
    intervals: List[Tuple[int, int]] = []
    if isinstance(region_coverage, Mapping):
        intervals = [(int(s), int(e)) for s, e in (region_coverage.get("scanned_intervals") or [])]
        if not intervals:
            for reg in region_coverage.get("regions") or []:
                if reg.get("classification") == "scanned":
                    intervals.append((int(reg["start"]), int(reg["end_exclusive"])))
    if not intervals:
        intervals = [(0, len(rom))]

    def _in_scanned(pos: int) -> bool:
        for s, e in intervals:
            if s <= pos < e:
                return True
        return False

    vec_by_addr: Dict[int, List[Mapping[str, Any]]] = defaultdict(list)
    skipped_vectors: Counter[str] = Counter()
    for v in pattern_vectors or ():
        if str(v.get("address_space") or "file_offset").lower() != address_space.lower():
            skipped_vectors["non_file_offset_address_space"] += 1
            continue
        pcls = str(v.get("pattern_class") or "")
        if pcls in ("constant_flat", "non_monotonic_control") or str(v.get("plausibility_tier") or "") == "low_control":
            skipped_vectors["control_or_low_information_vector"] += 1
            continue
        addr = _int_or_none(v.get("address"))
        cnt = _int_or_none(v.get("count"))
        if addr is None or cnt is None or cnt < min_vector_points:
            skipped_vectors["missing_address_or_below_min_vector_points"] += 1
            continue
        if not _in_scanned(addr):
            skipped_vectors["vector_outside_scanned_region"] += 1
            continue
        vec_by_addr[addr].append(v)

    # Locate aligned big-endian literal words equal to a pattern vector address.
    axis_literal_positions: Dict[int, int] = {}
    for s, e in intervals:
        start = s if (s % 2) == 0 else s + 1
        for p in range(start, e - 3, 2):
            val = struct.unpack_from(">I", rom, p)[0]
            if val in vec_by_addr:
                axis_literal_positions[p] = val

    rejections: Counter[str] = Counter()
    sites_by_base: Dict[int, set[int]] = defaultdict(set)
    occurrences_by_base: Dict[int, List[dict[str, Any]]] = defaultdict(list)
    for p in sorted(axis_literal_positions):
        axis_addr = axis_literal_positions[p]
        for d in neighbor_word_offsets:
            q = p + d
            if q < 0 or q + 4 > len(rom):
                rejections["neighbor_literal_out_of_bounds"] += 1
                continue
            if not _in_scanned(q):
                rejections["neighbor_literal_outside_scanned_region"] += 1
                continue
            t_val = struct.unpack_from(">I", rom, q)[0]
            if t_val in vec_by_addr:
                rejections["neighbor_literal_is_axis_vector_address"] += 1
                continue
            if t_val == 0 or (t_val % 2) != 0:
                rejections["candidate_base_zero_or_unaligned"] += 1
                continue
            if t_val + min_payload_peek_bytes > len(rom):
                rejections["candidate_base_payload_out_of_bounds"] += 1
                continue
            if not _in_scanned(t_val):
                rejections["candidate_base_outside_scanned_region"] += 1
                continue
            peek = rom[t_val : t_val + min_payload_peek_bytes]
            if len(set(peek)) < min_payload_distinct_bytes:
                rejections["candidate_payload_low_information"] += 1
                continue
            sites_by_base[t_val].add(q)
            occurrences_by_base[t_val].append({
                "table_literal_site": q,
                "axis_literal_site": p,
                "axis_address": axis_addr,
                "relative_word_offset": (p - q) // 4 if (p - q) % 4 == 0 else None,
            })

    candidates: List[dict[str, Any]] = []
    for base in sorted(sites_by_base):
        occ_rows = occurrences_by_base[base]
        # Assign provisional roles from literal order within each descriptor site.
        role_votes: Dict[Tuple[int, str, int, str], Counter[str]] = defaultdict(Counter)
        for table_site in sorted(sites_by_base[base]):
            site_axes = sorted(
                {row["axis_address"] for row in occ_rows if row["table_literal_site"] == table_site},
                key=lambda a: (abs(next(row["axis_literal_site"] for row in occ_rows if row["table_literal_site"] == table_site and row["axis_address"] == a) - table_site), a),
            )
            for idx, axis_addr in enumerate(site_axes):
                role_key = "axis1" if idx == 0 else "axis2"
                for v in vec_by_addr[axis_addr]:
                    sig = (axis_addr, str(v.get("element_type") or ""), int(v.get("count") or 0), str(v.get("payload_sha256") or ""))
                    role_votes[sig][role_key] += 1

        linked: Dict[str, Dict[Tuple[Any, ...], dict[str, Any]]] = {"axis1": {}, "axis2": {}}
        for axis_addr in sorted({row["axis_address"] for row in occ_rows}):
            for v in vec_by_addr[axis_addr]:
                sig = (axis_addr, str(v.get("element_type") or ""), int(v.get("count") or 0), str(v.get("payload_sha256") or ""))
                votes = role_votes.get(sig) or Counter()
                role_key = "axis1"
                if votes.get("axis2", 0) > votes.get("axis1", 0):
                    role_key = "axis2"
                elif votes.get("axis1", 0) == 0 and votes.get("axis2", 0) == 0:
                    role_key = "axis1"
                related = [row for row in occ_rows if row["axis_address"] == axis_addr]
                linked[role_key][sig] = {
                    "address": axis_addr,
                    "address_hex": _hex(axis_addr),
                    "count": int(v.get("count") or 0),
                    "type": str(v.get("element_type") or ""),
                    "end_exclusive": v.get("end_exclusive"),
                    "sha256": v.get("payload_sha256"),
                    "vector_id": v.get("vector_id"),
                    "source_provider": "target_local_literal_descriptor",
                    "role_basis": "literal_position_heuristic",
                    "role_order_confirmed": False,
                    "role_votes": dict(votes),
                    "literal_sites": sorted({row["axis_literal_site"] for row in related})[:max_axis_occurrences_per_candidate],
                    "table_literal_sites": sorted({row["table_literal_site"] for row in related})[:max_axis_occurrences_per_candidate],
                }
        axis1_variants = sorted(linked["axis1"].values(), key=lambda a: (a["address"], a["type"], a["count"]))
        axis2_variants = sorted(linked["axis2"].values(), key=lambda a: (a["address"], a["type"], a["count"]))

        counts1 = sorted({int(a["count"]) for a in axis1_variants if a.get("count")})
        counts2 = sorted({int(a["count"]) for a in axis2_variants if a.get("count")})
        geometry_variants: List[dict[str, Any]] = []
        if counts1:
            dim2_choices = counts2 or [None]
            for c1 in counts1[:2]:
                for c2 in dim2_choices[:2]:
                    geometry_variants.append({
                        "dim1": c1,
                        "dim2": c2,
                        "element_width_bytes": None,
                        "geometry_provisional": True,
                        "geometry_basis": "linked_axis_counts_only",
                        "dimension_order_confirmed": False,
                        "extent_complete": False,
                    })

        candidate_id = f"pattern-table:{rom_sha[:12]}:{address_space}:0x{base:05X}:literal_descriptor"
        candidates.append({
            "candidate_id": candidate_id,
            "provider": "target_local_literal_descriptor",
            "generation_method": "be32_pointer_literal_cluster_adjacent_to_pattern_vector_address",
            "address_space": address_space,
            "base": base,
            "base_hex": _hex(base),
            "file_offset": base,
            "geometry_variants": geometry_variants,
            "axis1_variants": axis1_variants,
            "axis2_variants": axis2_variants,
            "axis_links": [],
            "spans": [],
            "call_pcs": [],
            "min_observed_span_bytes": min_payload_peek_bytes,
            "literal_sites": sorted(sites_by_base[base])[:max_axis_occurrences_per_candidate],
            "axis_literal_evidence": sorted(
                occ_rows,
                key=lambda r: (r["table_literal_site"], r["axis_literal_site"]),
            )[:max_axis_occurrences_per_candidate],
            "role_order_confirmed": False,
            "geometry_provisional": True,
            "extent_unproven": True,
            "provider_provenance": {
                "provider": "target_local_literal_descriptor",
                "generation_method": "be32_pointer_literal_cluster_adjacent_to_pattern_vector_address",
                "seed_inputs": ["decoded_target_rom_bytes", "pattern_discovered_vector_addresses"],
                "helper_calls_used_as_seeds": False,
                "helper_table_bases_used_as_seeds": False,
                "expected_positive_addresses_used_as_seeds": False,
                "a2l_xml_or_donor_used_as_seeds": False,
                "target_rom_sha256": rom_sha,
                "region_coverage_basis": "explicit_scanned_intervals",
            },
            "evidence_class": "target_local_structural",
            "derived_from_helpers": False,
            "derived_from_anchors": False,
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
        })

    total_detected = len(candidates)
    truncated = 0
    if max_candidates is not None and total_detected > max_candidates:
        truncated = total_detected - max_candidates
        candidates = candidates[:max_candidates]

    return {
        "schema": TABLE_CANDIDATE_SCHEMA,
        "output_schema_version": OUTPUT_SCHEMA_VERSION,
        "target_rom_sha256": rom_sha,
        "address_space": address_space,
        "summary": {
            "total_candidates_detected": total_detected,
            "total_candidates_emitted": len(candidates),
            "truncated_at_cap": truncated,
            "eligible_vector_address_count": len(vec_by_addr),
            "axis_literal_position_count": len(axis_literal_positions),
            "skipped_vector_counts": dict(sorted(skipped_vectors.items())),
            "rejection_counts": dict(sorted(rejections.items())),
        },
        "configuration": {
            "neighbor_word_offsets": list(neighbor_word_offsets),
            "min_payload_peek_bytes": int(min_payload_peek_bytes),
            "min_payload_distinct_bytes": int(min_payload_distinct_bytes),
            "min_vector_points": int(min_vector_points),
            "max_candidates": int(max_candidates),
        },
        "candidates": candidates,
        "evidence_policy": {
            "helper_calls_used_as_seeds": False,
            "helper_table_bases_used_as_seeds": False,
            "expected_positive_addresses_used_as_seeds": False,
            "a2l_xml_or_donor_used_as_seeds": False,
            "unmapped_addresses_coerced": False,
            "role_order_confirmed": False,
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
        },
    }


def _extract_table_descriptors_legacy(
    candidates: Sequence[Mapping[str, Any]],
    direct_reader_candidates: Sequence[Mapping[str, Any]],
    observations: Sequence[Mapping[str, Any]],
    helper_axes: Sequence[Mapping[str, Any]],
) -> List[dict[str, Any]]:
    """Build normalized table-dimension descriptors without forcing single geometry choices."""
    obs_by_base: Dict[int, List[Mapping[str, Any]]] = defaultdict(list)
    for obs in observations or ():
        base = _int_or_none(obs.get("base"))
        if base is not None:
            obs_by_base[base].append(obs)

    axes_by_id: Dict[str, Mapping[str, Any]] = {
        str(ax.get("axis_id")): ax for ax in (helper_axes or ()) if ax.get("axis_id")
    }

    tables: List[dict[str, Any]] = []
    for src_provider, rows in (("helper_candidate", candidates or ()), ("direct_reader_candidate", direct_reader_candidates or ())):
        for row in rows:
            space = str(row.get("address_space") or "file_offset").strip().lower()
            if space != "file_offset":
                # Preserve separation; do not coerce rom_ea_candidate / unmapped domains into file_offset.
                continue
            base = _int_or_none(row.get("file_offset") if row.get("file_offset") is not None else row.get("base"))
            if base is None:
                continue
            cid = str(row.get("candidate_id") or f"{src_provider}:0x{base:05X}")
            geom_variants = list(row.get("geometry_variants") or [])
            spans = list(row.get("spans") or [])

            dim1_values: set[int] = set()
            dim2_values: set[int] = set()
            end_positions: List[int] = []
            payload_elem_widths: set[int] = set()

            for gv in geom_variants:
                d1 = _int_or_none(gv.get("dim1") if gv.get("dim1") is not None else gv.get("rows") or gv.get("length"))
                d2 = _int_or_none(gv.get("dim2") if gv.get("dim2") is not None else gv.get("cols"))
                if d1 is not None and d1 > 0:
                    dim1_values.add(d1)
                if d2 is not None and d2 > 0:
                    dim2_values.add(d2)
                w = _int_or_none(gv.get("element_width_bytes"))
                if w is None and gv.get("type"):
                    nt = normalize_storage_type(gv.get("type"))
                    if nt in _STORAGE_SPECS:
                        w = _STORAGE_SPECS[nt][0]
                if w:
                    payload_elem_widths.add(w)
                bl = _int_or_none(gv.get("byte_length"))
                if bl and bl > 0:
                    end_positions.append(base + bl)

            for sp in spans:
                se = _int_or_none(sp.get("end_exclusive"))
                if se is not None:
                    end_positions.append(se)

            # Support direct dim1/dim2 on row
            for d_key, d_set in (("dim1", dim1_values), ("dim2", dim2_values)):
                dv = _int_or_none(row.get(d_key))
                if dv is not None and dv > 0:
                    d_set.add(dv)

            # Axis1 / Axis2 link metadata declared by helper calls (if present)
            linked_axes: Dict[str, List[dict[str, Any]]] = {"axis1": [], "axis2": []}
            for var_key, role_key in (("axis1_variants", "axis1"), ("axis2_variants", "axis2")):
                for av in (row.get(var_key) or []):
                    a_addr = _int_or_none(av.get("address") if av.get("address") is not None else av.get("axis_address"))
                    a_cnt = _int_or_none(av.get("count"))
                    a_type = normalize_storage_type(av.get("type") or av.get("axis_type"))
                    if a_addr is not None or a_cnt is not None:
                        linked_axes[role_key].append({
                            "address": a_addr,
                            "count": a_cnt,
                            "element_type": a_type,
                            "payload_sha256": av.get("payload_sha256"),
                        })
            for av in (row.get("axes") or []):
                role_raw = str(av.get("role") or "axis1").lower()
                role_key = "axis2" if role_raw in ("axis2", "y") else "axis1"
                a_addr = _int_or_none(av.get("address") if av.get("address") is not None else av.get("axis_address"))
                a_cnt = _int_or_none(av.get("count"))
                a_type = normalize_storage_type(av.get("type") or av.get("axis_type"))
                if a_addr is not None or a_cnt is not None:
                    linked_axes[role_key].append({
                        "address": a_addr,
                        "count": a_cnt,
                        "element_type": a_type,
                        "payload_sha256": av.get("payload_sha256"),
                    })
            for addr_key, type_key, role_key in (
                ("axis1_address", "axis1_type", "axis1"),
                ("axis2_address", "axis2_type", "axis2"),
            ):
                a_addr = _int_or_none(row.get(addr_key))
                if a_addr is not None:
                    linked_axes[role_key].append({
                        "address": a_addr,
                        "count": _int_or_none(row.get("dim1" if role_key == "axis1" else "dim2")),
                        "element_type": normalize_storage_type(row.get(type_key)),
                        "payload_sha256": None,
                    })

            for link in (row.get("axis_links") or []):
                role_raw = str(link.get("role") or "axis1").lower()
                role_key = "axis2" if "2" in role_raw or role_raw == "y" else "axis1"
                aid = str(link.get("axis_id") or "")
                ax = axes_by_id.get(aid)
                if ax:
                    a_addr = _int_or_none(ax.get("address"))
                    a_cnt = _int_or_none(ax.get("count"))
                    a_type = normalize_storage_type(ax.get("axis_type") or ax.get("type"))
                    linked_axes[role_key].append({
                        "axis_id": aid,
                        "address": a_addr,
                        "count": a_cnt,
                        "element_type": a_type,
                        "payload_sha256": ax.get("sha256") or ax.get("payload_sha256"),
                    })
                    if a_cnt:
                        (dim1_values if role_key == "axis1" else dim2_values).add(a_cnt)

            if not end_positions:
                min_span = _int_or_none(row.get("min_observed_span_bytes"))
                end_positions.append(base + (min_span or 16))

            call_pcs = sorted({
                pc for pc in (
                    [_int_or_none(o.get("call_pc")) for o in obs_by_base.get(base, [])]
                    + [_int_or_none(v) for v in (row.get("call_pcs") or [])]
                ) if pc is not None
            })
            funcs = sorted({
                fn for fn in ([_int_or_none(o.get("function_ea")) for o in obs_by_base.get(base, [])])
                if fn is not None
            })

            tables.append({
                "candidate_id": cid,
                "provider": src_provider,
                "base": base,
                "base_hex": _hex(base),
                "end_exclusive": max(end_positions),
                "address_space": space,
                "dim1_values": sorted(dim1_values),
                "dim2_values": sorted(dim2_values),
                "payload_element_widths": sorted(payload_elem_widths),
                "linked_axes": linked_axes,
                "call_pcs": call_pcs,
                "function_eas": funcs,
            })
    return tables


def extract_table_descriptors_with_diagnostics(
    candidates: Sequence[Mapping[str, Any]] = (),
    direct_reader_candidates: Sequence[Mapping[str, Any]] = (),
    observations: Sequence[Mapping[str, Any]] = (),
    helper_axes: Sequence[Mapping[str, Any]] = (),
    *,
    table_candidates: Sequence[Mapping[str, Any]] = (),
    implicit_grids: Any = None,
) -> Dict[str, Any]:
    """Normalize table candidates from every provider and record drop reasons.

    Captures helper candidates, direct-reader candidates, independent
    target-local table candidates and implicit-grid records. Records with an
    unsupported shape or missing base are counted with explicit reason codes
    instead of being silently dropped. Descriptors from multiple providers at
    the same file-offset base are merged once while preserving all provider
    provenance.
    """
    obs_by_base: Dict[int, List[Mapping[str, Any]]] = defaultdict(list)
    for obs in observations or ():
        base = _int_or_none(obs.get("base"))
        if base is not None:
            obs_by_base[base].append(obs)

    axes_by_id: Dict[str, Mapping[str, Any]] = {
        str(ax.get("axis_id")): ax for ax in (helper_axes or ()) if ax.get("axis_id")
    }

    ig_rows: List[Mapping[str, Any]] = []
    ig_shape_rejects = 0
    if isinstance(implicit_grids, Mapping):
        for gkey, gval in implicit_grids.items():
            if isinstance(gval, Mapping):
                row = dict(gval)
                row.setdefault("implicit_grid_key", gkey)
                ig_rows.append(row)
            else:
                ig_shape_rejects += 1
    elif isinstance(implicit_grids, (list, tuple)):
        for gval in implicit_grids:
            if isinstance(gval, Mapping):
                ig_rows.append(dict(gval))
            else:
                ig_shape_rejects += 1

    provider_streams = (
        ("helper_candidate", list(candidates or ())),
        ("direct_reader_candidate", list(direct_reader_candidates or ())),
        ("target_local_literal_descriptor", list(table_candidates or ())),
        ("implicit_grid_candidate", ig_rows),
    )
    providers_diag: Dict[str, Dict[str, Any]] = {}
    raw_descriptors: List[dict[str, Any]] = []

    for src_provider, rows in provider_streams:
        pdiag = {
            "records_seen": len(rows),
            "descriptors_emitted": 0,
            "skipped_counts": {},
        }
        skipped: Counter[str] = Counter()
        if src_provider == "implicit_grid_candidate" and ig_shape_rejects:
            skipped["unsupported_record_shape"] += ig_shape_rejects

        for row in rows:
            space = str(
                row.get("address_space")
                or row.get("catalogue_address_space")
                or "file_offset"
            ).strip().lower()
            if space != "file_offset":
                skipped["non_file_offset_address_space"] += 1
                continue
            base = None
            for base_key in ("file_offset", "base", "object_base", "table_base", "address"):
                base = _int_or_none(row.get(base_key))
                if base is not None:
                    break
            if base is None:
                if src_provider == "implicit_grid_candidate":
                    skipped["implicit_grid_has_no_table_base"] += 1
                else:
                    skipped["missing_base_address"] += 1
                continue

            cid = str(row.get("candidate_id") or row.get("root_id") or f"{src_provider}:0x{base:05X}")
            geom_variants = list(row.get("geometry_variants") or [])
            if not geom_variants and isinstance(row.get("geometry"), Mapping):
                geom_variants = [dict(row["geometry"])]
            spans = list(row.get("spans") or [])

            dim1_values: set[int] = set()
            dim2_values: set[int] = set()
            end_positions: List[int] = []
            payload_elem_widths: set[int] = set()
            geometry_provisional = bool(row.get("geometry_provisional"))

            for gv in geom_variants:
                d1 = _int_or_none(gv.get("dim1") if gv.get("dim1") is not None else gv.get("rows") or gv.get("length"))
                d2 = _int_or_none(gv.get("dim2") if gv.get("dim2") is not None else gv.get("cols"))
                if d1 is not None and d1 > 0:
                    dim1_values.add(d1)
                if d2 is not None and d2 > 0:
                    dim2_values.add(d2)
                w = _int_or_none(gv.get("element_width_bytes"))
                if w is None and gv.get("type"):
                    nt = normalize_storage_type(gv.get("type"))
                    if nt in _STORAGE_SPECS:
                        w = _STORAGE_SPECS[nt][0]
                if w:
                    payload_elem_widths.add(w)
                bl = _int_or_none(gv.get("byte_length"))
                if bl and bl > 0:
                    end_positions.append(base + bl)
                if gv.get("geometry_provisional") or gv.get("geometry_status"):
                    geometry_provisional = True

            # Direct-reader candidates expose observed width/span instead of geometry_variants.
            if not geom_variants:
                w = _int_or_none(row.get("element_width_bytes"))
                if w:
                    payload_elem_widths.add(w)
                extent = _int_or_none(row.get("extent_bytes"))
                if extent is None:
                    extent = _int_or_none(row.get("minimum_observed_span_bytes"))
                if extent and extent > 0:
                    end_positions.append(base + extent)
                    geometry_provisional = True

            for sp in spans:
                se = _int_or_none(sp.get("end_exclusive"))
                if se is not None:
                    end_positions.append(se)
                if sp.get("extent_complete") is False:
                    geometry_provisional = True

            for d_key, d_set in (("dim1", dim1_values), ("dim2", dim2_values)):
                dv = _int_or_none(row.get(d_key))
                if dv is not None and dv > 0:
                    d_set.add(dv)

            linked_axes: Dict[str, List[dict[str, Any]]] = {"axis1": [], "axis2": []}
            linked_axes["axis1"] = [] if not isinstance(linked_axes.get("axis1"), list) else linked_axes["axis1"]
            linked_axes["axis2"] = [] if not isinstance(linked_axes.get("axis2"), list) else linked_axes["axis2"]

            def _make_ax(av: Mapping[str, Any], role_key: str) -> dict[str, Any]:
                a_addr = _int_or_none(av.get("address") if av.get("address") is not None else av.get("axis_address"))
                a_cnt = _int_or_none(av.get("count"))
                a_type = normalize_storage_type(av.get("type") or av.get("axis_type"))
                out = {
                    "address": a_addr,
                    "count": a_cnt,
                    "element_type": a_type,
                    "payload_sha256": av.get("sha256") or av.get("payload_sha256"),
                    "source_provider": src_provider,
                    "source_candidate_id": cid,
                }
                for extra_key in (
                    "role_basis", "role_order_confirmed", "role_votes",
                    "literal_sites", "table_literal_sites", "vector_id",
                ):
                    if extra_key in av:
                        out[extra_key] = av.get(extra_key)
                return out

            for var_key, role_key in (("axis1_variants", "axis1"), ("axis2_variants", "axis2")):
                for av in (row.get(var_key) or []):
                    if isinstance(av, Mapping):
                        candidate_ax = _make_ax(av, role_key)
                        if candidate_ax["address"] is not None or candidate_ax["count"] is not None:
                            linked_axes[role_key].append(candidate_ax)
            for av in (row.get("axes") or []):
                if not isinstance(av, Mapping):
                    skipped["unsupported_axis_record_shape"] += 1
                    continue
                role_raw = str(av.get("role") or "axis1").lower()
                role_key = "axis2" if role_raw in ("axis2", "y") else "axis1"
                candidate_ax = _make_ax(av, role_key)
                if candidate_ax["address"] is not None or candidate_ax["count"] is not None:
                    linked_axes[role_key].append(candidate_ax)
            for addr_key, type_key, role_key in (
                ("axis1_address", "axis1_type", "axis1"),
                ("axis2_address", "axis2_type", "axis2"),
            ):
                a_addr = _int_or_none(row.get(addr_key))
                if a_addr is not None:
                    linked_axes[role_key].append({
                        "address": a_addr,
                        "count": _int_or_none(row.get("dim1" if role_key == "axis1" else "dim2")),
                        "element_type": normalize_storage_type(row.get(type_key)),
                        "payload_sha256": None,
                        "source_provider": src_provider,
                        "source_candidate_id": cid,
                    })
            for link in (row.get("axis_links") or []):
                if not isinstance(link, Mapping):
                    skipped["unsupported_axis_link_shape"] += 1
                    continue
                role_raw = str(link.get("role") or "axis1").lower()
                role_key = "axis2" if "2" in role_raw or role_raw == "y" else "axis1"
                aid = str(link.get("axis_id") or "")
                ax = axes_by_id.get(aid)
                if ax:
                    a_addr = _int_or_none(ax.get("address"))
                    a_cnt = _int_or_none(ax.get("count"))
                    a_type = normalize_storage_type(ax.get("axis_type") or ax.get("type"))
                    linked_axes[role_key].append({
                        "axis_id": aid,
                        "address": a_addr,
                        "count": a_cnt,
                        "element_type": a_type,
                        "payload_sha256": ax.get("sha256") or ax.get("payload_sha256"),
                        "source_provider": src_provider,
                        "source_candidate_id": cid,
                    })
                    if a_cnt:
                        (dim1_values if role_key == "axis1" else dim2_values).add(a_cnt)

            if not end_positions:
                min_span = _int_or_none(row.get("min_observed_span_bytes"))
                end_positions.append(base + (min_span or 16))

            call_pcs = sorted({
                pc for pc in (
                    [_int_or_none(o.get("call_pc")) for o in obs_by_base.get(base, [])]
                    + [_int_or_none(v) for v in (row.get("call_pcs") or [])]
                ) if pc is not None
            })
            funcs = sorted({
                fn for fn in ([_int_or_none(o.get("function_ea")) for o in obs_by_base.get(base, [])])
                if fn is not None
            })

            prov_row = row.get("provider_provenance")
            if isinstance(prov_row, Mapping):
                provenance_entry = dict(prov_row)
            else:
                provenance_entry = {
                    "provider": src_provider,
                    "generation_method": row.get("generation_method"),
                    "source_kind": row.get("evidence_class") or row.get("candidate_kind"),
                }
            provenance_entry.setdefault("provider", src_provider)
            provenance_entry["candidate_id"] = cid
            provenance_entry.setdefault("generation_method", row.get("generation_method"))

            raw_descriptors.append({
                "candidate_id": cid,
                "candidate_ids": [cid],
                "provider": src_provider,
                "providers": [src_provider],
                "generation_methods": sorted(
                    {str(row.get("generation_method"))} if row.get("generation_method") else set()
                ),
                "provider_provenance": [provenance_entry],
                "base": base,
                "base_hex": _hex(base),
                "end_exclusive": max(end_positions),
                "address_space": space,
                "dim1_values": sorted(dim1_values),
                "dim2_values": sorted(dim2_values),
                "payload_element_widths": sorted(payload_elem_widths),
                "linked_axes": linked_axes,
                "call_pcs": call_pcs,
                "function_eas": funcs,
                "role_order_confirmed": bool(row.get("role_order_confirmed", True))
                and all(
                    bool(ax.get("role_order_confirmed", True))
                    for role in ("axis1", "axis2")
                    for ax in linked_axes[role]
                ),
                "geometry_provisional": geometry_provisional,
                "extent_unproven": bool(row.get("extent_unproven"))
                or not spans
                or any(sp.get("extent_complete") is False for sp in spans),
            })
            pdiag["descriptors_emitted"] += 1

        pdiag["skipped_counts"] = dict(sorted(skipped.items()))
        pdiag["skipped_total"] = sum(skipped.values())
        providers_diag[src_provider] = pdiag

    # Merge duplicate descriptors from multiple providers at the same file-offset base.
    merged_by_key: Dict[Tuple[str, int], dict[str, Any]] = {}
    merge_groups = 0
    for desc in raw_descriptors:
        key = (desc["address_space"], int(desc["base"]))
        if key not in merged_by_key:
            copy = dict(desc)
            copy["linked_axes"] = {
                role: list(desc["linked_axes"][role]) for role in ("axis1", "axis2")
            }
            merged_by_key[key] = copy
            continue
        merge_groups += 1
        cur = merged_by_key[key]
        cur["candidate_ids"] = sorted(set(cur["candidate_ids"]) | set(desc["candidate_ids"]))
        cur["providers"] = sorted(set(cur["providers"]) | set(desc["providers"]))
        cur["provider"] = cur["providers"][0] if len(cur["providers"]) == 1 else "multi_provider_merged"
        cur["generation_methods"] = sorted(set(cur["generation_methods"]) | set(desc["generation_methods"]))
        cur["provider_provenance"] = list(cur["provider_provenance"]) + list(desc["provider_provenance"])
        cur["dim1_values"] = sorted(set(cur["dim1_values"]) | set(desc["dim1_values"]))
        cur["dim2_values"] = sorted(set(cur["dim2_values"]) | set(desc["dim2_values"]))
        cur["payload_element_widths"] = sorted(
            set(cur["payload_element_widths"]) | set(desc["payload_element_widths"])
        )
        cur["end_exclusive"] = max(cur["end_exclusive"], desc["end_exclusive"])
        cur["call_pcs"] = sorted(set(cur["call_pcs"]) | set(desc["call_pcs"]))
        cur["function_eas"] = sorted(set(cur["function_eas"]) | set(desc["function_eas"]))
        cur["role_order_confirmed"] = bool(cur["role_order_confirmed"] and desc["role_order_confirmed"])
        cur["geometry_provisional"] = bool(cur["geometry_provisional"] or desc["geometry_provisional"])
        cur["extent_unproven"] = bool(cur["extent_unproven"] and desc["extent_unproven"])
        for role in ("axis1", "axis2"):
            existing = {
                (ax.get("address"), ax.get("count"), ax.get("element_type"), ax.get("payload_sha256"))
                for ax in cur["linked_axes"][role]
            }
            for ax in desc["linked_axes"][role]:
                sig = (ax.get("address"), ax.get("count"), ax.get("element_type"), ax.get("payload_sha256"))
                if sig not in existing:
                    cur["linked_axes"][role].append(ax)
                    existing.add(sig)

    descriptors = sorted(
        merged_by_key.values(),
        key=lambda d: (int(d["base"]), d["address_space"], str(d["candidate_id"])),
    )
    by_provider: Counter[str] = Counter()
    for d in descriptors:
        for prov in d.get("providers") or [d.get("provider")]:
            by_provider[str(prov)] += 1
    diagnostics = {
        "providers": providers_diag,
        "total_records_seen": sum(p["records_seen"] for p in providers_diag.values()),
        "raw_descriptors_emitted": len(raw_descriptors),
        "descriptors_after_merge": len(descriptors),
        "same_base_descriptors_merged": merge_groups,
        "descriptors_by_provider": dict(sorted(by_provider.items())),
    }
    return {"descriptors": descriptors, "diagnostics": diagnostics}


def _extract_table_descriptors(
    candidates: Sequence[Mapping[str, Any]],
    direct_reader_candidates: Sequence[Mapping[str, Any]],
    observations: Sequence[Mapping[str, Any]],
    helper_axes: Sequence[Mapping[str, Any]],
    *,
    table_candidates: Sequence[Mapping[str, Any]] = (),
    implicit_grids: Any = None,
) -> List[dict[str, Any]]:
    return extract_table_descriptors_with_diagnostics(
        candidates,
        direct_reader_candidates,
        observations,
        helper_axes,
        table_candidates=table_candidates,
        implicit_grids=implicit_grids,
    )["descriptors"]


def associate_vectors_to_tables(
    pattern_vectors: Sequence[Mapping[str, Any]],
    *,
    candidates: Sequence[Mapping[str, Any]] = (),
    direct_reader_candidates: Sequence[Mapping[str, Any]] = (),
    observations: Sequence[Mapping[str, Any]] = (),
    helper_axes: Sequence[Mapping[str, Any]] = (),
    reference_matches: Optional[Mapping[str, Any]] = None,
    proximity_window_bytes: int = 256,
    table_candidates: Sequence[Mapping[str, Any]] = (),
    implicit_grids: Any = None,
) -> dict[str, Any]:
    """Many-to-many evidence-bearing association between pattern vectors and tables.

    Separate X (`axis1`) and Y (`axis2`) dimension claims are evaluated without
    selecting a forced single winner. Unbound vectors remain first-class.
    Proximity alone is marked weak (`proximity_weak_only=True`) and is never
    sufficient on its own to prove an axis binding.
    """
    extraction = extract_table_descriptors_with_diagnostics(
        candidates,
        direct_reader_candidates,
        observations,
        helper_axes,
        table_candidates=table_candidates,
        implicit_grids=implicit_grids,
    )
    tables = extraction["descriptors"]

    # Index tables for linear-time lookup across ~15k vectors x ~300 tables
    tables_by_axis_addr: Dict[Tuple[str, int], List[dict[str, Any]]] = defaultdict(list)
    tables_by_axis_sha: Dict[Tuple[str, str], List[dict[str, Any]]] = defaultdict(list)
    tables_by_dim: Dict[Tuple[str, int], List[dict[str, Any]]] = defaultdict(list)

    for tbl in tables:
        for role_key in ("axis1", "axis2"):
            for lax in tbl["linked_axes"][role_key]:
                if lax.get("address") is not None:
                    tables_by_axis_addr[(role_key, int(lax["address"]))].append(tbl)
                if lax.get("payload_sha256"):
                    tables_by_axis_sha[(role_key, str(lax["payload_sha256"]).lower())].append(tbl)
            dims = tbl["dim1_values"] if role_key == "axis1" else tbl["dim2_values"]
            for d in dims:
                tables_by_dim[(role_key, int(d))].append(tbl)

    # Build helper-axis observations index for reader/callsite lookup.
    # decl_call_pcs records callsites whose own observation declares both table
    # base and axis address; those are the SAME evidence channel as an exact
    # declared-address link and are not independent consumer corroboration.
    obs_axis_addrs: Dict[int, set[int]] = defaultdict(set)
    decl_call_pcs: Dict[Tuple[int, int], set[int]] = defaultdict(set)
    for obs in observations or ():
        base = _int_or_none(obs.get("base"))
        pc = _int_or_none(obs.get("call_pc"))
        for field in ("axis1", "axis2", "axis"):
            ax_a = _int_or_none(obs.get(field))
            if ax_a is not None and pc is not None:
                obs_axis_addrs[ax_a].add(pc)
                if base is not None:
                    decl_call_pcs[(base, ax_a)].add(pc)

    ref_candidates = dict((reference_matches or {}).get("candidates") or {}) if isinstance(reference_matches, Mapping) else {}

    edges: List[dict[str, Any]] = []
    edge_conflicts: List[dict[str, Any]] = []
    vector_reuse_tables: Dict[str, set[str]] = defaultdict(set)
    table_dim_edges: Dict[Tuple[str, str], List[dict[str, Any]]] = defaultdict(list)

    # Exclude low_control classes from speculative table proximity edges (still eligible only if explicitly exact-linked)
    for vec in pattern_vectors:
        v_id = str(vec.get("vector_id") or "")
        v_addr = _int_or_none(vec.get("address"))
        v_end = _int_or_none(vec.get("end_exclusive"))
        v_cnt = _int_or_none(vec.get("count"))
        v_type = str(vec.get("element_type") or "")
        v_width = _int_or_none(vec.get("element_width_bytes"))
        v_sha = str(vec.get("payload_sha256") or "").lower()
        v_space = str(vec.get("address_space") or "file_offset").lower()
        v_order = str(vec.get("stored_order") or "")
        is_control = str(vec.get("pattern_class") or "") in ("constant_flat", "non_monotonic_control")
        if v_addr is None or v_end is None or v_cnt is None or v_space != "file_offset":
            continue

        # Collect candidate tables for this vector via structural indexes (avoid O(N*M) full product)
        candidate_roles: Dict[Tuple[str, str], dict[str, Any]] = {}

        def _ensure_tbl(tbl: dict[str, Any], role_key: str) -> None:
            key = (tbl["candidate_id"], role_key)
            if key not in candidate_roles:
                candidate_roles[key] = tbl

        for role_key in ("axis1", "axis2"):
            for tbl in tables_by_axis_addr.get((role_key, v_addr), ()):
                _ensure_tbl(tbl, role_key)
            if not is_control:
                for tbl in tables_by_axis_sha.get((role_key, v_sha), ()):
                    _ensure_tbl(tbl, role_key)
                # Proximity + compatible dim: only check tables matching this dimension count within proximity_window_bytes
                for tbl in tables_by_dim.get((role_key, v_cnt), ()):
                    dist = min(abs(v_addr - tbl["end_exclusive"]), abs(tbl["base"] - v_end), abs(v_addr - tbl["base"]))
                    if dist <= proximity_window_bytes:
                        _ensure_tbl(tbl, role_key)

        for (cid, role_key), tbl in candidate_roles.items():
            linked = tbl["linked_axes"][role_key]
            dims = tbl["dim1_values"] if role_key == "axis1" else tbl["dim2_values"]

            # 1) Exact / duplicate / alias address link
            exact_addr_links = [ax for ax in linked if ax.get("address") == v_addr]
            dup_payload_links = [ax for ax in linked if ax.get("payload_sha256") and str(ax["payload_sha256"]).lower() == v_sha and ax.get("address") != v_addr]

            # 2) Type / width compatibility
            declared_types = {ax.get("element_type") for ax in exact_addr_links if ax.get("element_type")}
            if exact_addr_links and declared_types:
                if v_type in declared_types:
                    type_compat = "exact_storage_type_match"
                elif v_width and any(_STORAGE_SPECS.get(dt, (0,))[0] == v_width for dt in declared_types if dt in _STORAGE_SPECS):
                    type_compat = "same_width_signedness_alternative"
                else:
                    type_compat = "type_width_conflict"
            elif tbl["payload_element_widths"]:
                type_compat = "compatible_with_table_payload_width" if v_width in tbl["payload_element_widths"] else "differs_from_table_payload_width"
            else:
                type_compat = "no_table_axis_type_declared"

            # 3) Point count vs table dimension compatibility
            if exact_addr_links and any(ax.get("count") is not None for ax in exact_addr_links):
                declared_cnts = {ax.get("count") for ax in exact_addr_links if ax.get("count") is not None}
                count_compat = "exact_axis_count_match" if v_cnt in declared_cnts else "count_conflict"
            elif dims:
                count_compat = (
                    "matches_table_dim1" if role_key == "axis1" else "matches_table_dim2"
                ) if v_cnt in dims else "count_conflict"
            else:
                count_compat = "no_table_dimension_declared"

            # 4) Address/extent & reader link
            if exact_addr_links and count_compat == "exact_axis_count_match":
                addr_extent_status = "exact_linked_axis_address_and_extent"
            elif exact_addr_links:
                addr_extent_status = "exact_linked_axis_address_extent_mismatch"
            elif dup_payload_links:
                addr_extent_status = "duplicate_payload_relocation"
            else:
                addr_extent_status = "none"

            shared_pcs = sorted(set(tbl["call_pcs"]) & obs_axis_addrs.get(v_addr, set()))
            declaration_pcs = sorted(
                set(shared_pcs) & decl_call_pcs.get((tbl["base"], v_addr), set())
            )
            independent_shared_pcs = sorted(set(shared_pcs) - set(declaration_pcs))
            genuine_independent_shared = bool(independent_shared_pcs)
            if genuine_independent_shared:
                shared_pc_class = "independent_shared_callsite"
            elif shared_pcs:
                shared_pc_class = "same_declaration_callsite_only"
            else:
                shared_pc_class = "none"
            has_reader_link = bool(shared_pcs)

            # 5) Placement proximity (strictly weak evidence)
            if v_end <= tbl["base"]:
                dist = tbl["base"] - v_end
            elif tbl["end_exclusive"] <= v_addr:
                dist = v_addr - tbl["end_exclusive"]
            else:
                dist = 0
            within_prox = dist <= proximity_window_bytes

            # Do not generate proximity-only edges when neither count nor reader/address link exists
            if addr_extent_status == "none" and not has_reader_link and not within_prox:
                continue

            contradictions: List[str] = []
            if type_compat == "type_width_conflict":
                contradictions.append("element_type_width_conflict")
            if count_compat == "count_conflict":
                contradictions.append("point_count_dimension_conflict")
            if is_control:
                contradictions.append("control_or_non_monotonic_vector")

            is_weak_only = (addr_extent_status == "none" and not has_reader_link and within_prox)
            if addr_extent_status == "exact_linked_axis_address_and_extent" and type_compat == "exact_storage_type_match":
                edge_strength = (
                    "exact_structural_and_independent_reader_link"
                    if genuine_independent_shared
                    else "exact_structural_link"
                )
            elif addr_extent_status != "none" or has_reader_link:
                edge_strength = "structural_or_payload_link"
            else:
                edge_strength = "weak_proximity_and_dim_only"

            donor_corr = []
            t_ref = ref_candidates.get(tbl["base_hex"])
            if isinstance(t_ref, Mapping) and (t_ref.get("a2l_same_address_hits") or t_ref.get("xml_address_hits")):
                donor_corr.append({
                    "source": "reference_index_table_hit",
                    "table_hex": tbl["base_hex"],
                    "is_target_proof": False,
                    "semantic_equivalence_asserted": False,
                })

            edge = {
                "edge_id": f"edge:{cid}:{role_key}:{v_id}",
                "table_candidate_id": cid,
                "table_provider": tbl["provider"],
                "table_base": tbl["base"],
                "table_base_hex": tbl["base_hex"],
                "dimension_role": role_key,
                "dimension_label": "X" if role_key == "axis1" else "Y",
                "vector_id": v_id,
                "vector_address": v_addr,
                "vector_address_hex": vec.get("address_hex"),
                "vector_element_type": v_type,
                "vector_count": v_cnt,
                "vector_payload_sha256": v_sha,
                "type_compatibility": type_compat,
                "count_dimension_compatibility": count_compat,
                "address_or_extent_link": addr_extent_status,
                "reader_or_consumer_context_linked": has_reader_link,
                "shared_call_pcs": [f"0x{pc:05X}" for pc in shared_pcs],
                "independent_shared_call_pcs": [f"0x{pc:05X}" for pc in independent_shared_pcs],
                "declaration_shared_call_pcs": [f"0x{pc:05X}" for pc in declaration_pcs],
                "shared_call_pcs_evidence_class": shared_pc_class,
                "reader_consumer_evidence_independent": genuine_independent_shared,
                "table_provider": tbl.get("provider"),
                "table_providers": list(tbl.get("providers") or [tbl.get("provider")]),
                "table_generation_methods": list(tbl.get("generation_methods") or []),
                "role_order_confirmed": bool(tbl.get("role_order_confirmed", True)),
                "geometry_provisional": bool(tbl.get("geometry_provisional", False)),
                "evidence_independence": {
                    "address_or_extent_channel": addr_extent_status != "none",
                    "independent_shared_callsite_channel": genuine_independent_shared,
                    "same_declaration_callsite_channel": bool(declaration_pcs),
                    "provider_count": len(tbl.get("providers") or [tbl.get("provider")]),
                    "duplicate_provider_edges_collapsed": True,
                    "address_and_consumer_not_double_counted": True,
                },
                "relative_placement_proximity_bytes": dist,
                "proximity_weak_only": bool(is_weak_only),
                "proximity_sufficient_by_itself": False,
                "reverse_order_detected": v_order in ("descending", "descending_non_strict"),
                "stored_order": v_order,
                "edge_strength": edge_strength,
                "contradictions": contradictions,
                "donor_corroboration": donor_corr,
                "semantic_domain_assigned": None,
                "is_target_proof": False,
                "semantic_equivalence_asserted": False,
            }
            edges.append(edge)
            vector_reuse_tables[v_id].add(cid)
            table_dim_edges[(cid, role_key)].append(edge)
            if contradictions:
                edge_conflicts.append({
                    "edge_id": edge["edge_id"],
                    "table_candidate_id": cid,
                    "dimension_role": role_key,
                    "vector_id": v_id,
                    "contradictions": list(contradictions),
                })

    # Attach vector_reuse_count onto every edge
    for edge in edges:
        edge["vector_reuse_count"] = len(vector_reuse_tables.get(edge["vector_id"], set()))

    edges.sort(key=lambda e: (e["table_base"], e["dimension_role"], e["vector_address"], e["vector_element_type"], e["vector_count"]))

    # Record multi-candidate ambiguities per (table, dimension_role) without collapsing to a single choice
    dimension_ambiguities: List[dict[str, Any]] = []
    for (cid, role_key), dim_edges in sorted(table_dim_edges.items()):
        distinct_types_counts = {(e["vector_id"], e["vector_element_type"], e["vector_count"]) for e in dim_edges}
        if len(distinct_types_counts) > 1:
            dimension_ambiguities.append({
                "table_candidate_id": cid,
                "table_base_hex": dim_edges[0]["table_base_hex"],
                "dimension_role": role_key,
                "competing_edge_count": len(dim_edges),
                "competing_vector_ids": [e["vector_id"] for e in dim_edges],
                "single_winner_forced": False,
            })

    bound_vector_ids = sorted(vector_reuse_tables.keys())
    bound_set = set(bound_vector_ids)
    unbound_vector_ids = [str(v.get("vector_id") or "") for v in pattern_vectors if str(v.get("vector_id") or "") not in bound_set]

    return {
        "schema": VECTOR_ASSOCIATION_SCHEMA,
        "output_schema_version": OUTPUT_SCHEMA_VERSION,
        "summary": {
            "total_pattern_vectors": len(pattern_vectors),
            "table_candidate_count": len(tables),
            "edge_count": len(edges),
            "bound_vector_count": len(bound_vector_ids),
            "unbound_vector_count": len(unbound_vector_ids),
            "shared_vector_count": sum(1 for tbls in vector_reuse_tables.values() if len(tbls) > 1),
            "dimension_ambiguity_count": len(dimension_ambiguities),
            "edge_conflict_count": len(edge_conflicts),
            "edges_with_reverse_order": sum(1 for e in edges if e["reverse_order_detected"]),
            "edges_weak_proximity_only": sum(1 for e in edges if e["proximity_weak_only"]),
            "edges_independent_shared_callsite": sum(1 for e in edges if e["reader_consumer_evidence_independent"]),
            "edges_same_declaration_callsite_only": sum(1 for e in edges if e["shared_call_pcs_evidence_class"] == "same_declaration_callsite_only"),
            "edges_by_table_provider": dict(sorted(Counter(
                prov for e in edges for prov in (e.get("table_providers") or [])
            ).items())),
            "table_candidates_by_provider": dict(sorted(Counter(
                prov for t in tables for prov in (t.get("providers") or [t.get("provider")])
            ).items())),
        },
        "extraction_diagnostics": extraction["diagnostics"],
        "edges": edges,
        "table_candidates": tables,
        "dimension_ambiguities": dimension_ambiguities,
        "edge_conflicts": edge_conflicts,
        "bound_vector_ids": bound_vector_ids,
        "unbound_vector_ids": unbound_vector_ids,
        "evidence_policy": {
            "single_axis_winner_forced": False,
            "unbound_vectors_first_class": True,
            "x_y_dimension_claims_separate": True,
            "proximity_sufficient_by_itself": False,
            "donor_matches_are_hypotheses_only": True,
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
        },
    }


def _pearson_and_affine(vals_a: Sequence[float], vals_b: Sequence[float]) -> Tuple[Optional[float], Optional[float], Optional[float], Optional[float], Optional[float]]:
    """Compute Pearson r, best affine fit (alpha, beta), max_abs_residual, norm_rmse."""
    n = len(vals_a)
    if n < 2 or n != len(vals_b):
        return None, None, None, None, None
    ma = sum(vals_a) / n
    mb = sum(vals_b) / n
    da = [x - ma for x in vals_a]
    db = [y - mb for y in vals_b]
    saa = sum(x * x for x in da)
    sbb = sum(y * y for y in db)
    sab = sum(x * y for x, y in zip(da, db))
    if saa <= 0 or sbb <= 0:
        return None, None, None, None, None
    r = sab / math.sqrt(saa * sbb)
    alpha = sab / saa
    beta = mb - alpha * ma
    resids = [abs(b - (alpha * a + beta)) for a, b in zip(vals_a, vals_b)]
    max_res = max(resids)
    rmse = math.sqrt(sum(e * e for e in resids) / n)
    rng_b = max(vals_b) - min(vals_b)
    norm_rmse = (rmse / rng_b) if rng_b > 0 else 0.0
    return r, alpha, beta, max_res, norm_rmse


def _subsequence_offset(seq_short: Sequence[float], seq_long: Sequence[float], *, affine_tol: float = 1e-4) -> Tuple[Optional[int], Optional[dict[str, Any]]]:
    """Check exact or affine contiguous subsequence match (len >= 4)."""
    ls, ll = len(seq_short), len(seq_long)
    if ls < 4 or ll <= ls:
        return None, None
    for off in range(0, ll - ls + 1):
        sl = seq_long[off : off + ls]
        if all(a == b for a, b in zip(seq_short, sl)):
            return off, {"mode": "exact_values", "alpha": 1.0, "beta": 0.0, "max_abs_residual": 0.0, "pearson_r": 1.0}
        if len(set(seq_short)) >= 3:
            r, alpha, beta, max_res, norm_rmse = _pearson_and_affine(seq_short, sl)
            if r is not None and r >= 0.99999 and norm_rmse is not None and norm_rmse <= affine_tol:
                return off, {
                    "mode": "affine_subsequence",
                    "alpha": round(alpha, 8) if alpha is not None else None,
                    "beta": round(beta, 8) if beta is not None else None,
                    "max_abs_residual": round(max_res, 6) if max_res is not None else None,
                    "pearson_r": round(r, 8),
                }
    return None, None


def _compare_vector_pair(vec_a: Mapping[str, Any], vec_b: Mapping[str, Any]) -> Tuple[str, dict[str, Any]]:
    """Classify one source-local vector pair into one of the 7 WO90344 correspondence classes."""
    vals_a = vec_a.get("raw_values")
    vals_b = vec_b.get("raw_values")
    if not vals_a or not vals_b or not isinstance(vals_a, Sequence) or not isinstance(vals_b, Sequence):
        return "NO_MATCH_OR_UNAVAILABLE", {"reason": "raw_vector_unavailable"}

    sha_a = str(vec_a.get("payload_sha256") or "").lower()
    sha_b = str(vec_b.get("payload_sha256") or "").lower()
    type_a = normalize_storage_type(vec_a.get("element_type") or vec_a.get("storage_type") or vec_a.get("type"))
    type_b = normalize_storage_type(vec_b.get("element_type") or vec_b.get("storage_type") or vec_b.get("type"))
    bo_a = str(vec_a.get("byte_order") or "big_endian").lower()
    bo_b = str(vec_b.get("byte_order") or "big_endian").lower()
    cnt_a = len(vals_a)
    cnt_b = len(vals_b)

    fvals_a = [float(x) for x in vals_a]
    fvals_b = [float(x) for x in vals_b]

    if cnt_a == cnt_b:
        if sha_a and sha_b and sha_a == sha_b and type_a == type_b and bo_a == bo_b:
            return "EXACT_RAW_TYPED", {
                "alpha": 1.0,
                "beta": 0.0,
                "pearson_r": 1.0,
                "max_abs_residual": 0.0,
                "normalized_rmse": 0.0,
                "comparison_basis": "identical_payload_sha256_storage_type_byte_order_count",
            }
        if (sha_a and sha_b and sha_a == sha_b) or all(a == b for a, b in zip(fvals_a, fvals_b)):
            return "EXACT_RAW_COMPATIBLE_ALTERNATE_DECL", {
                "alpha": 1.0,
                "beta": 0.0,
                "pearson_r": 1.0,
                "max_abs_residual": 0.0,
                "normalized_rmse": 0.0,
                "comparison_basis": "identical_raw_or_decoded_values_with_alternate_storage_declaration",
            }
        if len(set(fvals_a)) >= 3 and len(set(fvals_b)) >= 3:
            r, alpha, beta, max_res, norm_rmse = _pearson_and_affine(fvals_a, fvals_b)
            if r is not None and norm_rmse is not None:
                if r >= 0.99999 and norm_rmse <= 1e-3:
                    return "AFFINE_NORMALIZED_MATCH", {
                        "alpha": round(alpha, 8) if alpha is not None else None,
                        "beta": round(beta, 8) if beta is not None else None,
                        "pearson_r": round(r, 8),
                        "max_abs_residual": round(max_res, 6) if max_res is not None else None,
                        "normalized_rmse": round(norm_rmse, 8),
                        "comparison_basis": "representation_aware_affine_transform",
                    }
                if abs(r) >= 0.985 or norm_rmse <= 0.06:
                    return "NORMALIZED_SHAPE_OR_NONLINEAR_ONLY", {
                        "alpha": round(alpha, 8) if alpha is not None else None,
                        "beta": round(beta, 8) if beta is not None else None,
                        "pearson_r": round(r, 8),
                        "max_abs_residual": round(max_res, 6) if max_res is not None else None,
                        "normalized_rmse": round(norm_rmse, 8),
                        "comparison_basis": "shape_correlation_or_nonlinear_fit_only",
                    }
                if abs(r) >= 0.90:
                    return "MORPHOLOGY_ONLY_CANDIDATE", {
                        "alpha": round(alpha, 8) if alpha is not None else None,
                        "beta": round(beta, 8) if beta is not None else None,
                        "pearson_r": round(r, 8),
                        "max_abs_residual": round(max_res, 6) if max_res is not None else None,
                        "normalized_rmse": round(norm_rmse, 8),
                        "weak_generic_linear_or_morphology_only": True,
                        "comparison_basis": "coarse_monotonic_or_linear_morphology_only",
                    }
        return "NO_MATCH_OR_UNAVAILABLE", {"reason": "same_count_value_and_shape_mismatch"}

    # Different point counts: check partial / contiguous subsequence match (>= 4 elements)
    if cnt_a < cnt_b:
        off, sub_info = _subsequence_offset(fvals_a, fvals_b)
        if off is not None and sub_info is not None:
            return "PARTIAL_SUBSEQUENCE_MATCH", {
                "direction": "a_in_b",
                "subsequence_offset": off,
                **sub_info,
                "comparison_basis": "contiguous_subsequence_within_longer_vector",
            }
    else:
        off, sub_info = _subsequence_offset(fvals_b, fvals_a)
        if off is not None and sub_info is not None:
            return "PARTIAL_SUBSEQUENCE_MATCH", {
                "direction": "b_in_a",
                "subsequence_offset": off,
                **sub_info,
                "comparison_basis": "contiguous_subsequence_within_longer_vector",
            }
    return "NO_MATCH_OR_UNAVAILABLE", {"reason": f"point_count_mismatch_{cnt_a}_vs_{cnt_b}"}


def _vector_source_summary(vec: Mapping[str, Any], default_image_sha: str = "") -> dict[str, Any]:
    return {
        "vector_id": vec.get("vector_id") or vec.get("record_id") or vec.get("axis_id"),
        "image_sha256": vec.get("target_rom_sha256") or vec.get("image_sha256") or default_image_sha,
        "address_space": vec.get("address_space") or "file_offset",
        "address_hex": vec.get("address_hex") or vec.get("address"),
        "element_type": normalize_storage_type(vec.get("element_type") or vec.get("storage_type") or vec.get("type")),
        "count": vec.get("count") or len(vec.get("raw_values") or ()),
        "byte_order": vec.get("byte_order") or "big_endian",
        "payload_sha256": vec.get("payload_sha256"),
        "source_family": vec.get("source_family"),
    }


class _ShapeBallNode:
    """Dual-bound unit-sphere ball tree node for exact Pearson/norm-RMSE counting."""

    __slots__ = ("center", "radius", "mult_sum", "min_c_rmse", "left", "right", "items")

    def __init__(self, items: Sequence[Tuple[Tuple[float, ...], Tuple[float, ...], int, float]], n: int, leaf_size: int = 24) -> None:
        self.mult_sum = sum(it[2] for it in items)
        self.min_c_rmse = min(it[3] for it in items)
        c = [0.0] * n
        for z, _, _, _ in items:
            for i in range(n):
                c[i] += z[i]
        cn = math.sqrt(sum(x * x for x in c))
        c_tup = tuple(x / cn for x in c) if cn > 0.0 else items[0][0]
        self.center = c_tup
        self.radius = max(
            math.sqrt(max(0.0, 2.0 - 2.0 * sum(map(mul, it[0], c_tup))))
            for it in items
        )
        if len(items) <= leaf_size:
            self.items: Optional[List[Tuple[Tuple[float, ...], Tuple[float, ...], int, float]]] = list(items)
            self.left: Optional[_ShapeBallNode] = None
            self.right: Optional[_ShapeBallNode] = None
        else:
            best_d = max(range(n), key=lambda d: max(it[0][d] for it in items) - min(it[0][d] for it in items))
            items_sorted = sorted(items, key=lambda it: it[0][best_d])
            mid = len(items_sorted) // 2
            self.items = None
            self.left = _ShapeBallNode(items_sorted[:mid], n, leaf_size)
            self.right = _ShapeBallNode(items_sorted[mid:], n, leaf_size)


_R_DIST_090 = math.sqrt(2.0 * (1.0 - 0.90))
_R_DIST_0985 = math.sqrt(2.0 * (1.0 - 0.985))
_R_DIST_099999 = math.sqrt(2.0 * (1.0 - 0.99999))


def _unit_z_and_crmse(fvals: Tuple[float, ...]) -> Optional[Tuple[Tuple[float, ...], float]]:
    n = len(fvals)
    if n < 3 or len(set(fvals)) < 3:
        return None
    m = sum(fvals) / n
    d = [x - m for x in fvals]
    saa = sum(x * x for x in d)
    if saa <= 0.0:
        return None
    s = math.sqrt(saa)
    rng = max(fvals) - min(fvals)
    c_rmse = (math.sqrt(saa / n) / rng) if rng > 0.0 else 0.0
    return tuple(x / s for x in d), c_rmse


def _count_shape_matches_in_tree(
    node: _ShapeBallNode,
    q: Tuple[float, ...],
    allow_aff: bool,
    out: List[int],
) -> None:
    dot = sum(map(mul, q, node.center))
    dist = math.sqrt(max(0.0, 2.0 - 2.0 * dot))
    r_nl_node = 0.0 if node.min_c_rmse <= 0.06 else math.sqrt(max(0.0, 1.0 - (0.06 / node.min_c_rmse) ** 2))
    r_any = min(0.90, r_nl_node)
    r_any_dist = math.sqrt(max(0.0, 2.0 - 2.0 * r_any))
    if dist - node.radius > r_any_dist + 1e-9:
        return
    r_nl_upper = min(0.985, r_nl_node)
    r_nl_upper_dist = math.sqrt(max(0.0, 2.0 - 2.0 * r_nl_upper))
    if dist + node.radius <= _R_DIST_090 - 1e-9 and dist - node.radius >= r_nl_upper_dist + 1e-9:
        out[2] += node.mult_sum
        return
    if (not allow_aff) and dist + node.radius <= _R_DIST_0985 - 1e-9:
        out[1] += node.mult_sum
        return
    if allow_aff and dist + node.radius <= _R_DIST_0985 - 1e-9 and dist - node.radius >= _R_DIST_099999 + 1e-9:
        out[1] += node.mult_sum
        return
    if node.items is not None:
        for zb, _, mult, c_rmse in node.items:
            r = sum(map(mul, q, zb))
            if (r < 0.0) if allow_aff else (r <= 0.0):
                continue
            norm_rmse = c_rmse * math.sqrt(max(0.0, 1.0 - min(1.0, r * r)))
            if allow_aff and r >= 0.99999 and norm_rmse <= 1e-3:
                out[0] += mult
            elif r >= 0.985 or norm_rmse <= 0.06:
                out[1] += mult
            elif r >= 0.90:
                out[2] += mult
    else:
        assert node.left is not None and node.right is not None
        _count_shape_matches_in_tree(node.left, q, allow_aff, out)
        _count_shape_matches_in_tree(node.right, q, allow_aff, out)


def classify_cross_rom_vector_correspondence(
    vectors_a: Sequence[Mapping[str, Any]],
    vectors_b: Sequence[Mapping[str, Any]],
    *,
    image_a_sha256: str = "",
    image_b_sha256: str = "",
    cross_architecture: bool = False,
    related_family_non_independent: bool = False,
    include_non_matches: bool = False,
    max_pairs: int = 5000,
) -> dict[str, Any]:
    """Address-independent cross-ROM vector correspondence across 7 WO90344 classes.

    Never joins by numeric address equality across ROMs and never asserts target
    proof or physical semantic equivalence from shape/correlation/donor matches.
    """
    class_counts: Counter[str] = Counter()
    pairs: List[dict[str, Any]] = []
    truncated = False

    # Index B by (sha256) and (count) for fast candidate prefiltering on large ROMs
    b_by_sha: Dict[str, List[int]] = defaultdict(list)
    b_by_count: Dict[int, List[int]] = defaultdict(list)
    b_unavailable_indices: List[int] = []
    for idx_b, vb in enumerate(vectors_b):
        vals_b = vb.get("raw_values")
        if not vals_b:
            b_unavailable_indices.append(idx_b)
            continue
        sha_b = str(vb.get("payload_sha256") or "").lower()
        if sha_b:
            b_by_sha[sha_b].append(idx_b)
        b_by_count[len(vals_b)].append(idx_b)

    # When both sets are modest (<= 400 each), evaluate all pairs so subsequence + no_match checks cover every pair.
    exhaustive = (len(vectors_a) * len(vectors_b)) <= 160_000

    # Lazy fast batch structures for post-max_pairs counting when not exhaustive.
    fast_ready = False
    b_exact_by_count: Dict[int, Dict[Tuple[float, ...], List[int]]] = {}
    b_tree_by_count: Dict[int, _ShapeBallNode] = {}
    shape_count_cache: Dict[Tuple[int, Tuple[float, ...]], Tuple[int, int, int]] = {}

    for idx_a, va in enumerate(vectors_a):
        vals_a = va.get("raw_values")
        if (not exhaustive) and len(pairs) >= max_pairs:
            truncated = True
            if not vals_a:
                if include_non_matches:
                    class_counts["NO_MATCH_OR_UNAVAILABLE"] += len(vectors_b)
                continue
            if not fast_ready:
                raw_groups: Dict[int, Dict[Tuple[float, ...], List[int]]] = defaultdict(lambda: defaultdict(list))
                for cnt_b, idxs_b in b_by_count.items():
                    cmap = raw_groups[cnt_b]
                    for ib in idxs_b:
                        fvb = tuple(float(x) for x in vectors_b[ib]["raw_values"])
                        cmap[fvb].append(ib)
                for cnt_b, rmap in raw_groups.items():
                    b_exact_by_count[cnt_b] = dict(rmap)
                    bt_items: List[Tuple[Tuple[float, ...], Tuple[float, ...], int, float]] = []
                    for fvb, idxs_b in rmap.items():
                        uz = _unit_z_and_crmse(fvb)
                        if uz is not None:
                            bt_items.append((uz[0], fvb, len(idxs_b), uz[1]))
                    if bt_items:
                        b_tree_by_count[cnt_b] = _ShapeBallNode(bt_items, cnt_b)
                fast_ready = True

            cnt_a = len(vals_a)
            sha_a = str(va.get("payload_sha256") or "").lower()
            sha_hits = b_by_sha.get(sha_a, ())
            sha_set = set(sha_hits)
            sha_same_cnt = 0
            for idx_b in sha_hits:
                vb = vectors_b[idx_b]
                if len(vb.get("raw_values") or ()) == cnt_a:
                    sha_same_cnt += 1
                cls_name, _ = _compare_vector_pair(va, vb)
                class_counts[cls_name] += 1
            if include_non_matches:
                class_counts["NO_MATCH_OR_UNAVAILABLE"] += len(b_unavailable_indices)

            b_cnt_list = b_by_count.get(cnt_a)
            if not b_cnt_list:
                continue
            fvals_a = tuple(float(x) for x in vals_a)
            exact_idxs = b_exact_by_count.get(cnt_a, {}).get(fvals_a)
            exact_non_sha = (
                len(exact_idxs) - sum(1 for ib in exact_idxs if ib in sha_set)
                if exact_idxs
                else 0
            )
            if exact_non_sha:
                class_counts["EXACT_RAW_COMPATIBLE_ALTERNATE_DECL"] += exact_non_sha

            uz_a = _unit_z_and_crmse(fvals_a)
            tree = b_tree_by_count.get(cnt_a)
            if uz_a is None or tree is None:
                rem_no = len(b_cnt_list) - sha_same_cnt - exact_non_sha
                if rem_no:
                    class_counts["NO_MATCH_OR_UNAVAILABLE"] += rem_no
                continue

            za, _ = uz_a
            cache_key = (cnt_a, fvals_a)
            cached = shape_count_cache.get(cache_key)
            if cached is None:
                out = [0, 0, 0]
                _count_shape_matches_in_tree(tree, za, True, out)
                nza = tuple(-x for x in za)
                _count_shape_matches_in_tree(tree, nza, False, out)
                if exact_idxs:
                    out[0] -= len(exact_idxs)
                cached = (out[0], out[1], out[2])
                shape_count_cache[cache_key] = cached

            aff_cnt, nl_cnt, morph_cnt = cached
            for ib in sha_hits:
                vb = vectors_b[ib]
                vals_b = vb.get("raw_values")
                if not vals_b or len(vals_b) != cnt_a:
                    continue
                fvb = tuple(float(x) for x in vals_b)
                if fvb != fvals_a:
                    uz_b = _unit_z_and_crmse(fvb)
                    if uz_b is not None:
                        zb, c_rmse_b = uz_b
                        r = sum(map(mul, za, zb))
                        nrmse = c_rmse_b * math.sqrt(max(0.0, 1.0 - min(1.0, r * r)))
                        if r >= 0.99999 and nrmse <= 1e-3:
                            aff_cnt -= 1
                        elif abs(r) >= 0.985 or nrmse <= 0.06:
                            nl_cnt -= 1
                        elif abs(r) >= 0.90:
                            morph_cnt -= 1

            class_counts["AFFINE_NORMALIZED_MATCH"] += aff_cnt
            class_counts["NORMALIZED_SHAPE_OR_NONLINEAR_ONLY"] += nl_cnt
            class_counts["MORPHOLOGY_ONLY_CANDIDATE"] += morph_cnt
            matched_cnt = sha_same_cnt + exact_non_sha + aff_cnt + nl_cnt + morph_cnt
            rem_no = len(b_cnt_list) - matched_cnt
            if rem_no:
                class_counts["NO_MATCH_OR_UNAVAILABLE"] += rem_no
            continue

        if exhaustive:
            cand_indices = list(range(len(vectors_b)))
        elif not vals_a:
            cand_indices = list(range(len(vectors_b))) if include_non_matches else []
        else:
            cnt_a = len(vals_a)
            sha_a = str(va.get("payload_sha256") or "").lower()
            seen_b: set[int] = set()
            cand_indices = []
            for idx_b in b_by_sha.get(sha_a, ()):
                if idx_b not in seen_b:
                    seen_b.add(idx_b)
                    cand_indices.append(idx_b)
            for idx_b in b_by_count.get(cnt_a, ()):
                if idx_b not in seen_b:
                    seen_b.add(idx_b)
                    cand_indices.append(idx_b)
            if include_non_matches:
                for idx_b in b_unavailable_indices:
                    if idx_b not in seen_b:
                        seen_b.add(idx_b)
                        cand_indices.append(idx_b)

        for idx_b in cand_indices:
            vb = vectors_b[idx_b]
            cls_name, transform = _compare_vector_pair(va, vb)
            class_counts[cls_name] += 1
            if cls_name == "NO_MATCH_OR_UNAVAILABLE" and not include_non_matches:
                continue
            if len(pairs) >= max_pairs:
                truncated = True
                continue
            src_a = _vector_source_summary(va, image_a_sha256)
            src_b = _vector_source_summary(vb, image_b_sha256)
            pairs.append({
                "correspondence_class": cls_name,
                "source_a": src_a,
                "source_b": src_b,
                "transform": transform,
                "raw_numeric_address_join_used": False,
                "cross_architecture": bool(cross_architecture),
                "same_architecture_sh705x": not bool(cross_architecture),
                "related_family_non_independent": bool(related_family_non_independent),
                "is_target_proof": False,
                "semantic_equivalence_asserted": False,
            })

    if not exhaustive and include_non_matches:
        total_possible = len(vectors_a) * len(vectors_b)
        evaluated = sum(class_counts.values())
        if total_possible > evaluated:
            class_counts["NO_MATCH_OR_UNAVAILABLE"] += (total_possible - evaluated)

    pairs.sort(
        key=lambda row: (
            CORRESPONDENCE_CLASSES.index(row["correspondence_class"]),
            str(row["source_a"].get("address_hex") or ""),
            str(row["source_b"].get("address_hex") or ""),
        )
    )

    return {
        "schema": CROSS_ROM_CORRESPONDENCE_SCHEMA,
        "output_schema_version": OUTPUT_SCHEMA_VERSION,
        "image_a_sha256": image_a_sha256,
        "image_b_sha256": image_b_sha256,
        "cross_architecture": bool(cross_architecture),
        "related_family_non_independent": bool(related_family_non_independent),
        "summary": {
            "vectors_a_count": len(vectors_a),
            "vectors_b_count": len(vectors_b),
            "emitted_pair_count": len(pairs),
            "truncated_at_max_pairs": truncated,
            "counts_by_class": {k: int(class_counts.get(k, 0)) for k in CORRESPONDENCE_CLASSES},
        },
        "pairs": pairs,
        "evidence_policy": {
            "address_independent_comparison": True,
            "raw_numeric_address_equality_join": False,
            "cross_architecture_shape_only_not_independent_vote": True,
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
        },
    }


__all__ = [
    "CORRESPONDENCE_CLASSES",
    "CROSS_ROM_CORRESPONDENCE_SCHEMA",
    "OUTPUT_SCHEMA_VERSION",
    "PATTERN_DISCOVERY_SCHEMA",
    "REGION_COVERAGE_SCHEMA",
    "STANDARD_CALIBRATION_COUNTS",
    "VECTOR_ASSOCIATION_SCHEMA",
    "associate_vectors_to_tables",
    "TABLE_CANDIDATE_SCHEMA",
    "classify_cross_rom_vector_correspondence",
    "classify_rom_regions",
    "discover_pattern_vectors",
    "discover_target_local_table_candidates",
    "extract_table_descriptors_with_diagnostics",
    "normalize_storage_type",
]
