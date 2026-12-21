"""Research-only XML export for broad reverse-engineering discovery.

This module deliberately separates candidate inclusion from calibration authority:
- bounded table candidates can appear even when geometry or axis evidence conflicts;
- the XML contains raw identity scalings and non-semantic names only;
- all competing geometry and semantic/donor leads remain in a sidecar ledger;
- the ordinary definition exporter and its eligibility rules are not modified.
"""
from __future__ import annotations

import copy
import hashlib
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

TOOLS_DIR = Path(__file__).resolve().parent
ROOT_DIR = TOOLS_DIR.parent
for _path in (str(ROOT_DIR), str(TOOLS_DIR)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from romraider_xml_export import (
    PROTOCOL_PRE_DEC5_CONSERVATIVE,
    _assert_safe_output_dir,
    generate_romraider_preview,
    validate_romraider_xml,
)
from sh705x_discovery_v2 import atomic_write_json, atomic_write_text
from lib.romtool.nissan_fingerprint_corpus import query_ncfc_candidate_support
from lib.romtool.nissan_kb import (
    _canon_dims,
    _decode_bytes,
    _norm_storage,
    _normalize_curve_16,
    _pearson,
)
from lib.romtool.nissan_donor_evidence import (
    M4R_SOURCE_ID_TO_KEY,
    load_m4r_function_graph_index,
)

SCHEMA_EXPLORATORY_V1 = "nissan-sh705x-exploratory-hypotheses-v1"
RESEARCH_CATEGORY = "RESEARCH ONLY - NON-TUNABLE - DO NOT USE FOR CALIBRATION"


def _bounded_variant(entry: dict, variant: dict, rom_size: int) -> bool:
    """Require an actual ROM-offset span; discovery claims alone are insufficient."""
    if not variant.get("in_bounds"):
        return False
    try:
        start = int(entry.get("address"))
        length = int(variant.get("byte_length") or 0)
        end = int(variant.get("end_exclusive") or (start + length))
    except (TypeError, ValueError):
        return False
    return 0 <= start < rom_size and length > 0 and end == start + length and end <= rom_size


def prepare_exploratory_resolution(
    resolution: dict,
    *,
    rom_size: int,
) -> Tuple[dict, dict]:
    """Make a raw-only XML view while retaining original evidence separately.

    A candidate is admitted when at least one geometry hypothesis is bounded in
    the supplied ROM. Conflicting geometries are not silently resolved: the XML
    uses one deterministic display geometry, while every alternative is recorded
    in the hypotheses sidecar. Non-ROM address spaces and unbounded spans are
    retained in that ledger but not emitted into XML.
    """
    display = copy.deepcopy(resolution)
    hypotheses: List[dict] = []
    emitted_candidate_count = 0

    for original, row in zip(
        resolution.get("resolved_candidates") or [],
        display.get("resolved_candidates") or [],
    ):
        variants = copy.deepcopy(original.get("all_geometry_variants") or [])
        addr = original.get("address")
        address_space = original.get("address_space")
        bounded = [
            variant for variant in variants
            if address_space in (None, "rom_ea", "rom_offset")
            and _bounded_variant(original, variant, rom_size)
        ]

        original_primary = original.get("primary_geometry")
        chosen = None
        if original_primary is not None:
            chosen = next(
                (v for v in bounded if v == original_primary),
                None,
            )
        if chosen is None and bounded:
            # Preserve scanner ordering: it is deterministic and is evidence,
            # not an assertion that this interpretation is semantically correct.
            chosen = bounded[0]

        if chosen is not None:
            row["primary_geometry"] = copy.deepcopy(chosen)
            row["export_eligibility"] = "eligible_research_raw"
            row["semantic_confidence"] = "research_hypothesis_only"
            # Prevent the RomRaider XML itself from inheriting any semantic
            # name, conversion, category or axis proposal.
            row["target_verified"] = None
            row["sh7058_consensus"] = None
            row["provisional_lead"] = None
            row["exemplar_match"] = None
            row["m4r_quarantined"] = False
            row["axes"] = [
                {k: v for k, v in axis.items() if k != "resolved_axis"}
                for axis in (row.get("axes") or [])
            ]
            # A conflicting axis-role proposal may contain multiple descriptors
            # for the same role. Keep one display axis per role in XML; the
            # full competing set remains in the sidecar.
            unique_axes = []
            seen_roles = set()
            for axis in row["axes"]:
                role = axis.get("role")
                if role in seen_roles:
                    continue
                seen_roles.add(role)
                unique_axes.append(axis)
            row["axes"] = unique_axes
            emitted_candidate_count += 1
        else:
            row["export_eligibility"] = (
                "excluded_non_rom_address_space"
                if address_space not in (None, "rom_ea", "rom_offset")
                else "excluded_no_bounded_geometry"
            )

        geometry_hypotheses = []
        for index, variant in enumerate(variants, start=1):
            is_bounded = (
                address_space in (None, "rom_ea", "rom_offset")
                and _bounded_variant(original, variant, rom_size)
            )
            geometry_hypotheses.append({
                "hypothesis_id": f"{original.get('address_hex', 'UNKNOWN')}:G{index}",
                "variant_index": index,
                "bounded_in_target_rom": is_bounded,
                "selected_for_xml_display": bool(chosen is not None and variant == chosen),
                "geometry": variant,
            })

        hypotheses.append({
            "candidate_id": original.get("candidate_id"),
            "address": addr,
            "address_hex": original.get("address_hex"),
            "address_space": address_space,
            "xml_status": "emitted_raw_only" if chosen is not None else "not_emitted",
            "xml_exclusion_reason": None if chosen is not None else row["export_eligibility"],
            "original_structural_confidence": original.get("structural_confidence"),
            "original_export_eligibility": original.get("export_eligibility"),
            "geometry_hypotheses": geometry_hypotheses,
            "axis_hypotheses": original.get("axes") or [],
            "semantic_hypotheses": {
                "target_verified": original.get("target_verified"),
                "sh7058_consensus": original.get("sh7058_consensus"),
                "provisional_lead": original.get("provisional_lead"),
                "exemplar_match": original.get("exemplar_match"),
                "donor_leads": original.get("donor_leads"),
            },
            "xml_semantics_promoted": False,
        })

    # Scalars get raw display entries only. Retain their original match suggestions
    # in the sidecar, rather than exposing those suggestions as XML scalings.
    original_scalars = copy.deepcopy(resolution.get("resolved_scalars") or [])
    display["resolved_scalars"] = [
        {k: v for k, v in scalar.items() if k != "resolved_scalar"}
        for scalar in (display.get("resolved_scalars") or [])
    ]

    hypotheses_doc = {
        "schema": SCHEMA_EXPLORATORY_V1,
        "output_type": "exploratory_non_tunable",
        "purpose": "Broad reverse-engineering backdrop for testing candidate tables, axes and cross-ROM hypotheses.",
        "tuning_allowed": False,
        "flash_eligible": False,
        "rom_write_eligible": False,
        "semantic_equivalence_asserted": False,
        "xml_semantics_promoted": False,
        "target_rom_sha256": resolution.get("target_rom_sha256"),
        "candidate_count": len(hypotheses),
        "candidate_emitted_raw_count": emitted_candidate_count,
        "candidate_not_emitted_count": len(hypotheses) - emitted_candidate_count,
        "geometry_hypothesis_count": sum(len(item["geometry_hypotheses"]) for item in hypotheses),
        "candidates": hypotheses,
        "scalar_hypotheses": original_scalars,
        "code_twin_hypotheses": copy.deepcopy(resolution.get("code_twin_matches") or []),
    }
    return display, hypotheses_doc


def _payload_information(raw: bytes, values: list) -> dict:
    """Describe payload variation without changing whether a candidate is retained."""
    byte_counts: Dict[int, int] = {}
    for value in raw:
        byte_counts[value] = byte_counts.get(value, 0) + 1
    distinct_bytes = len(byte_counts)
    byte_count = len(raw)

    def entropy(counts: Dict[Any, int], total: int) -> float:
        if total <= 0:
            return 0.0
        value = -sum(
            (count / total) * math.log2(count / total)
            for count in counts.values()
            if count
        )
        return round(value, 6)

    element_counts: Dict[Any, int] = {}
    for value in values or []:
        try:
            key = value if isinstance(value, (str, int, float, bool, bytes, tuple)) else repr(value)
            element_counts[key] = element_counts.get(key, 0) + 1
        except TypeError:
            key = repr(value)
            element_counts[key] = element_counts.get(key, 0) + 1

    all_zero = bool(raw) and all(value == 0x00 for value in raw)
    all_ff = bool(raw) and all(value == 0xFF for value in raw)
    byte_uniform = bool(raw) and distinct_bytes == 1
    low_byte_variety = byte_count >= 16 and distinct_bytes <= 2
    very_low_byte_variety = byte_count >= 16 and distinct_bytes <= 4

    if all_zero:
        information_class = "all_zero"
    elif all_ff:
        information_class = "all_ff"
    elif byte_uniform:
        information_class = "byte_uniform"
    elif low_byte_variety:
        information_class = "two_or_fewer_byte_values"
    elif very_low_byte_variety:
        information_class = "four_or_fewer_byte_values"
    else:
        information_class = "varied"

    low_information = all_zero or all_ff or byte_uniform or low_byte_variety
    return {
        "byte_count": byte_count,
        "distinct_byte_values": distinct_bytes,
        "byte_entropy_bits": entropy(byte_counts, byte_count),
        "byte_uniform": byte_uniform,
        "all_zero": all_zero,
        "all_ff": all_ff,
        "element_count": len(values or []),
        "distinct_element_values": len(element_counts),
        "element_uniform": bool(values) and len(element_counts) == 1,
        "element_entropy_bits": entropy(element_counts, len(values or [])),
        "information_class": information_class,
        "low_information_payload": low_information,
        "ranking_annotation": (
            "LOW_INFORMATION_DOWNRANK_ONLY" if low_information else "NO_LOW_INFORMATION_PENALTY"
        ),
        "candidate_retention_effect": "NONE",
    }


def _pattern_signature(values: List[int]) -> Optional[dict]:
    """Return scale-invariant shape and first-difference signatures."""
    normalized = _normalize_curve_16(values) if len(values or []) >= 4 else None
    if normalized is None:
        return None
    deltas = [b - a for a, b in zip(normalized, normalized[1:])]
    signs = [1 if value > 0 else -1 if value < 0 else 0 for value in deltas]
    nonzero = [value for value in signs if value]
    return {
        "normalized_16": normalized,
        "slope_signs": signs,
        "nonzero_slope_signs": nonzero,
        "monotonicity": (
            "constant" if not nonzero else
            "increasing" if all(value > 0 for value in nonzero) else
            "decreasing" if all(value < 0 for value in nonzero) else
            "non_monotonic"
        ),
    }


def _slope_sign_agreement(left: List[int], right: List[int]) -> Optional[float]:
    if len(left) != len(right) or not left:
        return None
    compared = [(a, b) for a, b in zip(left, right) if a and b]
    if not compared:
        return None
    return round(sum(1 for a, b in compared if a == b) / len(compared), 6)


def _direction_sign_agreement(left: List[float], right: List[float]) -> Optional[float]:
    """Compare signed local differences, counting matching flat/flat edges as agreement."""
    if len(left) != len(right) or not left:
        return None

    def sign(value: float) -> int:
        return 1 if value > 0 else -1 if value < 0 else 0

    return round(sum(sign(a) == sign(b) for a, b in zip(left, right)) / len(left), 6)


def _cell_motif_signature(values: List[int], dim1: int, dim2: int) -> Optional[dict]:
    """Build a dimension-preserving cell-neighbour motif only when all 16 cells are available.

    The current donor KB stores 16 normalized samples, not full donor matrices.
    For 16-cell surfaces those samples are the complete table. Larger surfaces
    are deliberately excluded from this cell-neighbour feature.
    """
    if dim1 <= 1 or dim2 <= 1 or dim1 * dim2 != 16 or len(values) != 16:
        return None
    normalized = _normalize_curve_16(values)
    if normalized is None or len(normalized) != 16:
        return None
    grid = [
        normalized[row * dim2:(row + 1) * dim2]
        for row in range(dim1)
    ]
    horizontal = [
        grid[row][col + 1] - grid[row][col]
        for row in range(dim1)
        for col in range(dim2 - 1)
    ]
    vertical = [
        grid[row + 1][col] - grid[row][col]
        for row in range(dim1 - 1)
        for col in range(dim2)
    ]
    row_means = [
        sum(grid[row]) / float(dim2)
        for row in range(dim1)
    ]
    column_means = [
        sum(grid[row][col] for row in range(dim1)) / float(dim1)
        for col in range(dim2)
    ]
    return {
        "normalized_cells": normalized,
        "dim2_stride_edge_deltas": horizontal,
        "dim1_stride_edge_deltas": vertical,
        "dim1_block_means": row_means,
        "dim2_block_means": column_means,
        "dim1": dim1,
        "dim2": dim2,
        "cell_count": 16,
        "axis_orientation_inferred": False,
        "physical_units_inferred": False,
    }


def _compare_cell_motifs(target: dict, donor: dict) -> Optional[dict]:
    """Compare same-geometry cell-neighbour patterns without asserting cell semantics."""
    if (target.get("dim1"), target.get("dim2")) != (donor.get("dim1"), donor.get("dim2")):
        return None
    profile_r = _pearson(target["normalized_cells"], donor["normalized_cells"])
    if profile_r is None or profile_r < 0.85:
        return None
    horizontal = _direction_sign_agreement(
        target["dim2_stride_edge_deltas"], donor["dim2_stride_edge_deltas"]
    )
    vertical = _direction_sign_agreement(
        target["dim1_stride_edge_deltas"], donor["dim1_stride_edge_deltas"]
    )
    row_r = _pearson(target["dim1_block_means"], donor["dim1_block_means"])
    column_r = _pearson(target["dim2_block_means"], donor["dim2_block_means"])
    features = []
    for label, value in (
        ("normalized_cell_profile_correlation", profile_r),
        ("dim1_block_mean_correlation", row_r),
        ("dim2_block_mean_correlation", column_r),
        ("dim2_stride_sign_agreement", horizontal),
        ("dim1_stride_sign_agreement", vertical),
    ):
        if value is None:
            continue
        features.append({
            "feature": label,
            "score": round(float(value), 6),
        })
    if not features:
        return None
    score = sum(item["score"] for item in features) / len(features)
    return {
        "composite_score": round(score, 6),
        "normalized_cell_profile_correlation": round(float(profile_r), 6) if profile_r is not None else None,
        "dim1_block_mean_correlation": round(float(row_r), 6) if row_r is not None else None,
        "dim2_block_mean_correlation": round(float(column_r), 6) if column_r is not None else None,
        "dim2_stride_sign_agreement": horizontal,
        "dim1_stride_sign_agreement": vertical,
        "features_compared": [item["feature"] for item in features],
        "basis": "all_16_cells_normalized_within_table_and_dimension_preserving_neighbour_features",
        "axis_orientation_inferred": False,
        "physical_units_inferred": False,
        "semantic_equivalence_asserted": False,
    }


def _axis_storage_or_none(value: Any) -> Optional[str]:
    """Normalize only explicitly supported axis storage declarations."""
    aliases = {
        "uint8": "uint8", "ubyte": "uint8",
        "int8": "int8", "sbyte": "int8",
        "uint16": "uint16", "uword": "uint16",
        "int16": "int16", "sword": "int16",
        "uint32": "uint32", "ulong": "uint32",
        "int32": "int32", "slong": "int32",
    }
    return aliases.get(str(value or "").strip().lower())


def _target_axis_fingerprints(catalogue: dict, rom_bytes: bytes) -> Dict[str, dict]:
    """Decode only axes explicitly linked by the target scanner catalogue."""
    out: Dict[str, dict] = {}
    for axis in catalogue.get("axes") or []:
        axis_id = axis.get("axis_id")
        if not axis_id:
            continue
        try:
            address = int(axis.get("address"))
            count = int(axis.get("count") or 0)
        except (TypeError, ValueError):
            continue
        storage = _axis_storage_or_none(axis.get("axis_type") or axis.get("storagetype"))
        if storage is None:
            continue
        decoded = _decode_bytes(rom_bytes, address, count, storage)
        if decoded is None:
            continue
        raw, values = decoded
        out[str(axis_id)] = {
            "sha256": hashlib.sha256(raw).hexdigest(),
            "storage": storage,
            "count": count,
            "pattern": _pattern_signature(values),
            "values": values,
            "address": address,
        }
    return out


def _donor_axis_support(
    candidate: dict,
    donor: dict,
    target_axes: Dict[str, dict],
) -> dict:
    """Compare linked axis fingerprints without assigning axis names or units."""
    target_links = [
        (link.get("role"), target_axes.get(str(link.get("axis_id"))))
        for link in candidate.get("axis_links") or []
    ]
    target_links = [(role, axis) for role, axis in target_links if axis]
    donor_axes = donor.get("axes") or []
    matches = []
    for role, target in target_links:
        role_donors = [
            axis for axis in donor_axes
            if not axis.get("role") or axis.get("role") == role
        ]
        best = None
        for source in role_donors:
            source_storage = _axis_storage_or_none(source.get("storagetype") or source.get("storage_type"))
            source_count = int(source.get("count") or len(source.get("raw_values") or []))
            if source_storage is None or source_storage != target["storage"] or source_count != target["count"]:
                continue
            source_sha = str(source.get("axis_sha256") or "").lower()
            if source_sha and source_sha == target["sha256"]:
                score = 1.0
                basis = "exact_axis_payload_storage_and_count"
                slope = 1.0
            else:
                source_pattern = _pattern_signature(source.get("raw_values") or [])
                if not source_pattern or not target.get("pattern"):
                    continue
                score = _pearson(
                    target["pattern"]["normalized_16"],
                    source_pattern["normalized_16"],
                )
                slope = _slope_sign_agreement(
                    target["pattern"]["slope_signs"],
                    source_pattern["slope_signs"],
                )
                if score is None or slope is None or score < 0.90 or slope < 0.75:
                    continue
                basis = "near_axis_shape_and_slope_storage_and_count"
            row = {
                "role": role,
                "match_basis": basis,
                "shape_correlation": round(float(score), 6),
                "slope_sign_agreement": round(float(slope), 6),
                "target_axis_address": target["address"],
                "target_axis_sha256": target["sha256"],
                "donor_axis_name_hypothesis": source.get("name"),
                "donor_axis_sha256": source_sha or None,
                "semantic_equivalence_asserted": False,
            }
            if best is None or row["shape_correlation"] > best["shape_correlation"]:
                best = row
        if best:
            matches.append(best)
    return {
        "target_linked_axis_count": len(target_links),
        "matched_axis_count": len(matches),
        "matches": matches,
        "semantic_equivalence_asserted": False,
    }


def _query_ncfc_for_candidate_geometry(
    fingerprint_index: Optional[dict],
    candidate: dict,
    variant: dict,
    dim1: int,
    dim2: int,
    storage_type: str,
    raw_target_bytes: bytes,
    target_payload_sha256: str,
    target_rom_sha256: str,
    target_axes: Dict[str, dict],
) -> Optional[dict]:
    """Query NCFC partitions using only explicit candidate geometry fields."""
    if fingerprint_index is None:
        return None
    widths = {"uint8": 1, "int8": 1, "uint16": 2, "int16": 2,
              "uint32": 4, "int32": 4}
    geometry = {
        "element_type": storage_type,
        "element_width_bytes": widths.get(storage_type),
        "dim1": dim1,
        "dim2": dim2,
    }
    table_kind = variant.get("table_kind") or variant.get("table_type")
    if table_kind not in (None, ""):
        geometry["table_kind"] = table_kind
    byte_order = variant.get("byte_order") or variant.get("endian")
    if byte_order not in (None, ""):
        geometry["byte_order"] = byte_order

    role_fields = {
        "axis1": "axis1_storage_type", "x": "axis1_storage_type",
        "x_axis": "axis1_storage_type",
        "axis2": "axis2_storage_type", "y": "axis2_storage_type",
        "y_axis": "axis2_storage_type",
    }
    for link in candidate.get("axis_links") or []:
        role = str(link.get("role") or "").strip().lower()
        field = role_fields.get(role)
        axis = target_axes.get(str(link.get("axis_id") or ""))
        if field and axis and axis.get("storage"):
            geometry[field] = axis["storage"]

    return query_ncfc_candidate_support(
        fingerprint_index,
        target_payload_sha256,
        len(raw_target_bytes),
        geometry,
        target_rom_sha256=target_rom_sha256,
    )


def build_exploratory_candidate_corpus_matches(
    catalogue: dict,
    kb: Optional[dict],
    rom_bytes: bytes,
    *,
    curve_correlation_floor: float = 0.85,
    max_curve_matches_per_geometry: int = 20,
    max_cell_motif_matches_per_geometry: int = 20,
    max_scalar_matches_per_candidate: int = 20,
    fingerprint_index: Optional[dict] = None,
    repo_root: Optional[Path | str] = None,
    m4r_graph_index: Optional[dict] = None,
) -> dict:
    """Collect unfiltered donor/axis hypotheses for the research sidecar.

    Unlike the definition matcher, this deliberately retains exact and shape-only
    clues from all KB processor/aspiration families, including conflicting names,
    quarantined symbols and conflicting axis vectors. These rows are hypotheses
    only; none are passed back into the XML emitter.
    """
    kb_available = bool(kb)
    kb = kb or {}

    target_sha = str(
        (((catalogue.get("manifest") or {}).get("input") or {}).get("decoded_rom_sha256")) or ""
    ).lower()
    target_profile = (
        (catalogue.get("target_identity") or {}).get("processor_profile")
        or (catalogue.get("target_identity") or {}).get("fid_cpu")
    )

    tables = list(kb.get("tables") or [])
    m4r_donor_rows = [
        row for row in tables
        if str(row.get("source_id") or "") in M4R_SOURCE_ID_TO_KEY
    ]
    if m4r_graph_index is None:
        m4r_graph_index = (
            load_m4r_function_graph_index(repo_root or ROOT_DIR)
            if m4r_donor_rows else
            {"status": "NOT_PRESENT_IN_KB", "by_source_symbol": {}, "summary": {}}
        )
    m4r_graph_by_symbol = m4r_graph_index.get("by_source_symbol") or {}
    m4r_seen_symbols = set()
    m4r_symbols_with_function_edges = set()
    m4r_function_edge_occurrence_count = 0
    exact_index: Dict[tuple, list] = {}
    curve_index: Dict[tuple, list] = {}
    cell_motif_index: Dict[tuple, list] = {}
    scalar_value_index: Dict[tuple, list] = {}
    for donor in tables:
        pay_sha = str(donor.get("payload_sha256") or "").lower()
        if pay_sha:
            key = (
                pay_sha,
                _canon_dims(donor.get("dim1"), donor.get("dim2")),
                _norm_storage(donor.get("element_type")),
            )
            exact_index.setdefault(key, []).append(donor)
        curve = donor.get("curve_norm16")
        if curve:
            key = (
                _canon_dims(donor.get("dim1"), donor.get("dim2")),
                _norm_storage(donor.get("element_type")),
            )
            curve_index.setdefault(key, []).append(donor)
            donor_dim1 = int(donor.get("dim1") or 1)
            donor_dim2 = int(donor.get("dim2") or 1)
            donor_storage = _norm_storage(donor.get("element_type"))
            if (
                donor_dim1 > 1
                and donor_dim2 > 1
                and donor_dim1 * donor_dim2 == 16
                and len(curve) == 16
            ):
                cell_motif_index.setdefault(
                    (donor_dim1, donor_dim2, donor_storage), []
                ).append(donor)

        donor_storage = _norm_storage(donor.get("element_type"))
        donor_type = str(donor.get("table_type") or "").strip().lower()
        donor_scalar = donor.get("raw_scalar_val")
        try:
            donor_scalar_int = int(donor_scalar) if donor_scalar is not None else None
        except (TypeError, ValueError):
            donor_scalar_int = None
        if (
            donor_type == "1d"
            and int(donor.get("dim1") or 1) * int(donor.get("dim2") or 1) == 1
            and donor_storage in ("uint8", "uint16", "uint32")
            and donor_scalar_int is not None
            and str(donor.get("source_rom_sha256") or "").strip()
        ):
            scalar_value_index.setdefault(
                (donor_storage, donor_scalar_int), []
            ).append(donor)

    def source_record(donor: dict) -> dict:
        nonlocal m4r_function_edge_occurrence_count
        keys = (
            "name", "symbol", "category", "description", "table_type",
            "dim1", "dim2", "element_type", "axes", "source_id", "source_kind",
            "source_rom_sha256", "rom_fid", "processor_profile", "authority",
            "aspiration_class", "excluded_juke", "address", "address_hex",
            "payload_sha256", "raw_name", "evidence_class", "sh705x_compatible",
            "is_target_proof", "quarantined_m4r", "semantic_equivalence_asserted",
        )
        row = {key: copy.deepcopy(donor.get(key)) for key in keys if donor.get(key) is not None}
        if donor.get("axes"):
            row["declared_axes"] = copy.deepcopy(donor.get("axes") or [])
            row["axis_relationship_authority"] = "paired_source_a2l_characteristic_axis_declarations"
        m4r_source_key = M4R_SOURCE_ID_TO_KEY.get(str(donor.get("source_id") or ""))
        if m4r_source_key:
            symbol = str(donor.get("symbol") or donor.get("raw_name") or "")
            relationship_rows = copy.deepcopy(m4r_graph_by_symbol.get((m4r_source_key, symbol), []))
            m4r_seen_symbols.add((m4r_source_key, symbol))
            if relationship_rows:
                m4r_symbols_with_function_edges.add((m4r_source_key, symbol))
                m4r_function_edge_occurrence_count += len(relationship_rows)
            row["m4r_a2l_source_key"] = m4r_source_key
            row["m4r_function_relationships"] = relationship_rows
            row["m4r_function_relationship_count"] = len(relationship_rows)
            row["m4r_relationship_graph_status"] = str(m4r_graph_index.get("status") or "UNAVAILABLE")
            row["m4r_relationship_graph_path"] = (m4r_graph_index.get("summary") or {}).get("path")
            row["m4r_relationship_graph_git_blob_sha1"] = (m4r_graph_index.get("summary") or {}).get("git_blob_sha1")
            row["m4r_relationship_graph_is_runtime_call_graph"] = False
            row["architecture_transfer_allowed"] = False
            row["semantic_hypotheses_usable"] = True
        # This function serializes donor evidence, never target-local proof.
        # Do not let sparse/legacy KB records omit the negative authority boundary.
        row["is_target_proof"] = False
        row["semantic_equivalence_asserted"] = False
        source_sha = str(donor.get("source_rom_sha256") or "").lower()
        row["source_is_target_rom"] = bool(target_sha and source_sha == target_sha)
        raw_label = str(row.get("raw_name") or row.get("name") or "")
        category_label = str(row.get("category") or "")
        is_m4r_quarantined = (
            str(row.get("source_id") or "").startswith("m4r_ems3110_")
            or str(row.get("processor_profile") or "").upper() == "EMS3110"
            or "M4R-QUARANTINED:" in raw_label
            or "M4R Cross-Arch Quarantined Leads" in category_label
        )
        if is_m4r_quarantined:
            row.update({
                "evidence_class": "cross_arch_donor",
                "processor_profile": "EMS3110",
                "sh705x_compatible": False,
                "is_target_proof": False,
                "quarantined_m4r": False,
                "architecture_transfer_allowed": False,
                "semantic_hypotheses_usable": True,
                "semantic_equivalence_asserted": False,
            })
        if target_profile and donor.get("processor_profile"):
            row["processor_profile_matches_target_label"] = (
                str(donor.get("processor_profile")).lower() == str(target_profile).lower()
            )
        else:
            row["processor_profile_matches_target_label"] = None
        return row

    target_axes = _target_axis_fingerprints(catalogue, rom_bytes)
    exact_matches: List[dict] = []
    shape_matches: List[dict] = []
    cell_motif_matches: List[dict] = []
    ncfc_candidate_queries: List[dict] = []
    ncfc_geometry_query_count = 0
    cell_motif_geometry_query_count = 0
    cell_motif_constant_target_count = 0
    cell_motif_unavailable_due_to_coarse_donor_profile_count = 0
    for candidate in catalogue.get("candidates") or []:
        if candidate.get("address_space") not in (None, "rom_ea", "rom_offset"):
            continue
        try:
            base = int(candidate.get("base"))
        except (TypeError, ValueError):
            continue
        variants = candidate.get("geometry_variants") or []
        for variant_index, variant in enumerate(variants, start=1):
            if not variant.get("in_bounds"):
                continue
            dim1 = int(variant.get("dim1") or 1)
            dim2 = int(variant.get("dim2") or 1)
            count = dim1 * dim2
            stype = _norm_storage(variant.get("element_type"))
            decoded = _decode_bytes(rom_bytes, base, count, stype)
            if decoded is None:
                continue
            raw, values = decoded
            payload_sha = hashlib.sha256(raw).hexdigest()
            dims = _canon_dims(dim1, dim2)
            geometry_id = f"{candidate.get('base_hex', 'UNKNOWN')}:G{variant_index}"
            payload_info = _payload_information(raw, values)
            ncfc_geometry_query_count += int(fingerprint_index is not None)
            ncfc_support = _query_ncfc_for_candidate_geometry(
                fingerprint_index,
                candidate,
                variant,
                dim1,
                dim2,
                stype,
                raw,
                payload_sha,
                target_sha,
                target_axes,
            )
            if ncfc_support is not None:
                ncfc_candidate_queries.append({
                    "target_candidate_id": candidate.get("candidate_id"),
                    "target_address_hex": candidate.get("base_hex"),
                    "target_address_space": candidate.get("address_space"),
                    "geometry_hypothesis_id": geometry_id,
                    "target_payload_sha256": payload_sha,
                    "target_payload_information": payload_info,
                    "target_geometry": {
                        "dim1": dim1,
                        "dim2": dim2,
                        "element_type": stype,
                        "byte_length": len(raw),
                    },
                    "ncfc_federated_support": ncfc_support,
                    "semantic_equivalence_asserted": False,
                    "target_proof_created": False,
                })
            common = {
                "target_candidate_id": candidate.get("candidate_id"),
                "target_address_hex": candidate.get("base_hex"),
                "target_address_space": candidate.get("address_space"),
                "geometry_hypothesis_id": geometry_id,
                "target_payload_sha256": payload_sha,
                "target_payload_information": payload_info,
                "target_geometry": {
                    "dim1": dim1,
                    "dim2": dim2,
                    "element_type": stype,
                    "byte_length": len(raw),
                },
                "ncfc_federated_support": ncfc_support,
            }

            donors = exact_index.get((payload_sha, dims, stype), [])
            if donors:
                source_rows = [source_record(donor) for donor in donors]
                names = sorted({str(row.get("name")) for row in source_rows if row.get("name")})
                exact_matches.append({
                    **common,
                    "match_basis": "exact_target_payload_sha256_and_canonical_geometry_and_storage",
                    "source_occurrence_count": len(source_rows),
                    "name_variants": names,
                    "name_conflict": len(names) > 1,
                    "source_occurrences": source_rows,
                    "semantic_equivalence_asserted": False,
                    "is_target_proof": False,
                })

            normalized = _normalize_curve_16(values) if count >= 16 else None
            if normalized is not None:
                pool = curve_index.get((dims, stype), [])
                target_pattern = _pattern_signature(values)
                scored = []
                for donor in pool:
                    donor_curve = donor.get("curve_norm16") or []
                    score = _pearson(normalized, donor_curve)
                    if score is None or score < curve_correlation_floor:
                        continue
                    donor_pattern = _pattern_signature(donor_curve)
                    slope_agreement = (
                        _slope_sign_agreement(
                            target_pattern["slope_signs"],
                            donor_pattern["slope_signs"],
                        )
                        if target_pattern and donor_pattern else None
                    )
                    axis_support = _donor_axis_support(candidate, donor, target_axes)
                    scored.append((float(score), float(slope_agreement or 0.0), axis_support, donor))
                scored.sort(key=lambda pair: (
                    -pair[0], -pair[1], -pair[2]["matched_axis_count"],
                    str(pair[3].get("name") or ""),
                ))
                if scored:
                    source_hashes = {
                        str(row[3].get("source_rom_sha256") or "").lower()
                        for row in scored if row[3].get("source_rom_sha256")
                    }
                    near_pattern_count = sum(
                        1 for score, slope, _axes, _donor in scored
                        if score >= 0.95 and slope >= 0.80
                    )
                    axis_supported_count = sum(
                        1 for _score, _slope, axes, _donor in scored
                        if axes["matched_axis_count"] > 0
                    )
                    shape_matches.append({
                        **common,
                        "match_basis": "normalized_value_shape_plus_derivative_and_axis_fingerprints",
                        "correlation_floor": curve_correlation_floor,
                        "matches": [
                            {
                                "pearson_r": round(score, 6),
                                "slope_sign_agreement": round(slope, 6),
                                "pattern_classification": (
                                    "near_shape_with_axis_support"
                                    if score >= 0.95 and slope >= 0.80 and axes["matched_axis_count"]
                                    else "near_shape_pattern"
                                    if score >= 0.95 and slope >= 0.80
                                    else "shape_only_hypothesis"
                                ),
                                "axis_support": axes,
                                "source": source_record(donor),
                            }
                            for score, slope, axes, donor in scored[:max_curve_matches_per_geometry]
                        ],
                        "match_count_before_cap": len(scored),
                        "distinct_source_rom_count": len(source_hashes),
                        "near_shape_pattern_occurrence_count": near_pattern_count,
                        "axis_supported_occurrence_count": axis_supported_count,
                        "prevalence_basis": "distinct_source_rom_sha256_within_matched_occurrences",
                        "prevalence_is_independent_cohort_proof": False,
                        "semantic_equivalence_asserted": False,
                        "is_target_proof": False,
                        "warning": "Normalized shape, derivative and linked-axis matches are donor hypotheses only; processor, aspiration and symbol conflicts are retained.",
                    })

            if dim1 > 1 and dim2 > 1:
                if count == 16:
                    target_motif = _cell_motif_signature(values, dim1, dim2)
                    if target_motif is not None:
                        cell_motif_geometry_query_count += 1
                        motif_scored = []
                        for donor in cell_motif_index.get((dim1, dim2, stype), []):
                            if str(donor.get("source_rom_sha256") or "").lower() == target_sha:
                                continue
                            donor_motif = _cell_motif_signature(
                                list(donor.get("curve_norm16") or []), dim1, dim2
                            )
                            if donor_motif is None:
                                continue
                            metrics = _compare_cell_motifs(target_motif, donor_motif)
                            if metrics is None:
                                continue
                            if metrics["composite_score"] < 0.80:
                                continue
                            motif_scored.append((metrics, donor))
                        motif_scored.sort(key=lambda pair: (
                            -pair[0]["composite_score"],
                            str(pair[1].get("name") or ""),
                            str(pair[1].get("source_rom_sha256") or ""),
                        ))
                        if motif_scored:
                            source_hashes = {
                                str(donor.get("source_rom_sha256") or "").lower()
                                for _metrics, donor in motif_scored
                                if donor.get("source_rom_sha256")
                            }
                            cell_motif_matches.append({
                                **common,
                                "match_basis": "dimension_preserving_16_cell_neighbour_motif",
                                "cell_count": 16,
                                "target_cell_motif": {
                                    "dim1": dim1,
                                    "dim2": dim2,
                                    "all_cells_available": True,
                                },
                                "matches": [{
                                    "cell_motif_score": metrics["composite_score"],
                                    "cell_motif_metrics": metrics,
                                    "pattern_classification": (
                                        "strong_cell_motif_hypothesis"
                                        if metrics["composite_score"] >= 0.95
                                        and (metrics["dim2_stride_sign_agreement"] or 0.0) >= 0.80
                                        and (metrics["dim1_stride_sign_agreement"] or 0.0) >= 0.80
                                        else "cell_motif_hypothesis"
                                    ),
                                    "source": {
                                        **source_record(donor),
                                        "source_raw_cell_values_available": False,
                                        "source_cell_motif_basis": (
                                            "16 stored curve_norm16 samples; because donor geometry is exactly "
                                            "16 cells, every serialized cell is represented"
                                        ),
                                    },
                                } for metrics, donor in motif_scored[:max_cell_motif_matches_per_geometry]],
                                "match_count_before_cap": len(motif_scored),
                                "distinct_source_rom_count": len(source_hashes),
                                "prevalence_basis": "distinct_source_rom_sha256_within_exact_16_cell_geometry",
                                "axis_orientation_inferred": False,
                                "semantic_equivalence_asserted": False,
                                "is_target_proof": False,
                                "warning": (
                                    "This is a normalized serialized-cell neighbourhood hypothesis. "
                                    "Dimension-stride comparisons do not establish X/Y orientation, "
                                    "physical units, table role or semantic equivalence."
                                ),
                            })
                    else:
                        cell_motif_constant_target_count += 1
                else:
                    cell_motif_unavailable_due_to_coarse_donor_profile_count += 1

    scalar_value_matches: List[dict] = []
    scalar_candidate_status_counts: Dict[str, int] = {}
    exact_scalar_match_candidate_count = 0
    adjacent_scalar_match_candidate_count = 0
    no_scalar_value_match_candidate_count = 0
    unsupported_scalar_candidate_count = 0
    scalar_usage_classes = {"scalar_bitmask", "scalar_compare", "scalar_arith", "scalar_direct_read"}
    scalar_preview_field = {
        "uint8": "u8_preview",
        "uint16": "u16_preview",
        "uint32": "u32_preview",
    }
    for scalar in catalogue.get("scalar_candidates") or []:
        address_space = str(scalar.get("address_space") or "").strip().lower()
        usage_class = str(scalar.get("usage_class") or "").strip().lower()
        storage = _norm_storage(scalar.get("inferred_storage"))
        base_record = {
            "target_address_hex": scalar.get("address_hex"),
            "target_address_space": scalar.get("address_space"),
            "target_population": "semantic_context.scalar_candidates",
            "target_scalar_provider": scalar.get("provider"),
            "target_scalar_evidence_class": scalar.get("evidence_class"),
            "target_usage_class": usage_class or None,
            "target_storage": storage or None,
            "target_value_preview_field": scalar_preview_field.get(storage),
            "target_ref_pcs": scalar.get("ref_pcs_hex") or [],
            "target_processor_profile": target_profile,
            "target_rom_sha256": target_sha or None,
            "donor_address_join_performed": False,
            "target_proof_created": False,
            "semantic_equivalence_asserted": False,
        }
        status = None
        raw_value = None
        value_source = None
        preview_field = scalar_preview_field.get(storage)
        try:
            if preview_field and scalar.get(preview_field) is not None:
                raw_value = int(scalar[preview_field])
                value_source = preview_field
        except (TypeError, ValueError):
            raw_value = None
        if address_space != "rom_ea":
            status = "UNSUPPORTED_SCALAR_ADDRESS_SPACE"
        elif usage_class not in scalar_usage_classes:
            status = "EXCLUDED_NON_SCALAR_USAGE_CLASS"
        elif preview_field is None:
            status = "UNSUPPORTED_OR_AMBIGUOUS_STORAGE"
        elif raw_value is None:
            status = "TARGET_SCALAR_VALUE_PREVIEW_UNAVAILABLE"
        else:
            exact_donors = [
                donor for donor in scalar_value_index.get((storage, raw_value), [])
                if str(donor.get("source_rom_sha256") or "").lower() != target_sha
            ]
            adjacent_donors = []
            for adjacent_value in (raw_value - 1, raw_value + 1):
                adjacent_donors.extend(
                    donor for donor in scalar_value_index.get((storage, adjacent_value), [])
                    if str(donor.get("source_rom_sha256") or "").lower() != target_sha
                )
            exact_donors.sort(key=lambda donor: (
                str(donor.get("name") or ""),
                str(donor.get("source_rom_sha256") or ""),
                str(donor.get("source_id") or ""),
            ))
            adjacent_donors.sort(key=lambda donor: (
                abs(int(donor.get("raw_scalar_val") or 0) - raw_value),
                str(donor.get("name") or ""),
                str(donor.get("source_rom_sha256") or ""),
                str(donor.get("source_id") or ""),
            ))
            exact_count = len(exact_donors)
            adjacent_count = len(adjacent_donors)
            exact_rom_count = len({
                str(donor.get("source_rom_sha256") or "").lower()
                for donor in exact_donors
                if donor.get("source_rom_sha256")
            })
            adjacent_rom_count = len({
                str(donor.get("source_rom_sha256") or "").lower()
                for donor in adjacent_donors
                if donor.get("source_rom_sha256")
            })
            if exact_donors:
                status = "EXACT_RAW_SCALAR_VALUE_HYPOTHESIS"
                exact_scalar_match_candidate_count += 1
            elif adjacent_donors:
                status = "ADJACENT_RAW_VALUE_ONLY"
                adjacent_scalar_match_candidate_count += 1
            else:
                status = "NO_DONOR_VALUE_MATCH"
                no_scalar_value_match_candidate_count += 1
            base_record.update({
                "target_storage": storage,
                "target_raw_value": raw_value,
                "target_value_preview_field": value_source,
                "exact_value_match_count_before_cap": exact_count,
                "exact_distinct_source_rom_count": exact_rom_count,
                "adjacent_value_match_count_before_cap": adjacent_count,
                "adjacent_distinct_source_rom_count": adjacent_rom_count,
                "exact_matches": [{
                    **source_record(donor),
                    "source_raw_scalar_value": int(donor.get("raw_scalar_val")),
                    "raw_value_delta": 0,
                    "match_basis": "same_storage_and_exact_raw_scalar_value",
                    "is_target_proof": False,
                    "semantic_equivalence_asserted": False,
                } for donor in exact_donors[:max_scalar_matches_per_candidate]],
                "adjacent_value_matches": [{
                    **source_record(donor),
                    "source_raw_scalar_value": int(donor.get("raw_scalar_val")),
                    "raw_value_delta": int(donor.get("raw_scalar_val")) - raw_value,
                    "match_basis": "same_storage_and_adjacent_raw_value_plus_minus_one",
                    "is_target_proof": False,
                    "semantic_equivalence_asserted": False,
                } for donor in adjacent_donors[:max_scalar_matches_per_candidate]],
                "near_value_authority": (
                    "adjacent raw scalar value is a low-specificity numeric neighbour only; "
                    "not table identity or a donor definition transfer"
                ),
            })
        if status is None:
            status = "UNRESOLVED"
        scalar_candidate_status_counts[status] = scalar_candidate_status_counts.get(status, 0) + 1
        if status in {
            "UNSUPPORTED_SCALAR_ADDRESS_SPACE",
            "EXCLUDED_NON_SCALAR_USAGE_CLASS",
            "UNSUPPORTED_OR_AMBIGUOUS_STORAGE",
            "TARGET_SCALAR_VALUE_PREVIEW_UNAVAILABLE",
        }:
            unsupported_scalar_candidate_count += 1
        scalar_value_matches.append({
            **base_record,
            "status": status,
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
        })

    axis_matches: List[dict] = []
    axis_vectors = kb.get("axis_vectors") or {}
    for axis in catalogue.get("axes") or []:
        if axis.get("address_space") not in (None, "rom_ea", "rom_offset"):
            continue
        try:
            address = int(axis.get("address"))
            count = int(axis.get("count") or 0)
        except (TypeError, ValueError):
            continue
        stype = _norm_storage(axis.get("axis_type") or axis.get("storagetype") or "uint8")
        decoded = _decode_bytes(rom_bytes, address, count, stype)
        if decoded is None:
            continue
        raw, _values = decoded
        axis_sha = hashlib.sha256(raw).hexdigest()
        key = f"{axis_sha}:{stype}:{count}"
        donor_axis = axis_vectors.get(key)
        if donor_axis:
            axis_matches.append({
                "target_axis_address_hex": axis.get("address_hex"),
                "target_axis_role_hints": [
                    {
                        "target_address_hex": candidate.get("base_hex"),
                        "role": link.get("role"),
                    }
                    for candidate in (catalogue.get("candidates") or [])
                    for link in (candidate.get("axis_links") or [])
                    if link.get("axis_id") == axis.get("axis_id")
                ],
                "target_axis_sha256": axis_sha,
                "storage_type": stype,
                "count": count,
                "match_basis": "exact_axis_vector_payload_width_and_count",
                "donor_axis_hypothesis": copy.deepcopy(donor_axis),
                "conflict_retained": bool(donor_axis.get("conflict")),
                "fi_only_retained": bool(donor_axis.get("fi_only")),
                "semantic_equivalence_asserted": False,
                "is_target_proof": False,
            })

    def _partition_supported(item: dict, partition: str) -> bool:
        support = item.get("ncfc_federated_support") or {}
        geometry = support.get("geometry_support") or {}
        counts = geometry.get("partition_match_counts") or {}
        return int((counts.get(partition) or {}).get("match_count_before_cap") or 0) > 0

    exact_xml_labels = sum(
        bool(((item.get("ncfc_federated_support") or {}).get("exact_payload_support") or {}).get("xml_label_hypothesis"))
        for item in ncfc_candidate_queries
    )
    ncfc_layer = {
        "schema": "nissan-ncfc-bounded-near-match-layer-v1",
        "status": "AVAILABLE" if fingerprint_index is not None else "NCFC_INDEX_UNAVAILABLE",
        "target_rom_sha256": target_sha or None,
        "template_kb_status": "AVAILABLE" if kb_available else "KB_UNAVAILABLE",
        "source_index_schema": (fingerprint_index or {}).get("schema"),
        "candidate_geometry_query_count": ncfc_geometry_query_count,
        "near_shape_hypothesis_count": len(shape_matches),
        "cell_motif_geometry_query_count": cell_motif_geometry_query_count,
        "cell_motif_constant_target_count": cell_motif_constant_target_count,
        "cell_motif_match_candidate_count": len(cell_motif_matches),
        "cell_motif_no_donor_match_candidate_count": max(
            0, cell_motif_geometry_query_count - len(cell_motif_matches)
        ),
        "cell_motif_unavailable_due_to_coarse_donor_profile_count": cell_motif_unavailable_due_to_coarse_donor_profile_count,
        "cell_motif_donor_record_count": sum(len(rows) for rows in cell_motif_index.values()),
        "scalar_candidate_count": len(catalogue.get("scalar_candidates") or []),
        "scalar_donor_record_count": sum(len(rows) for rows in scalar_value_index.values()),
        "scalar_value_status_counts": dict(sorted(scalar_candidate_status_counts.items())),
        "scalar_exact_value_match_candidate_count": exact_scalar_match_candidate_count,
        "scalar_adjacent_value_match_candidate_count": adjacent_scalar_match_candidate_count,
        "scalar_no_donor_value_match_candidate_count": no_scalar_value_match_candidate_count,
        "scalar_unsupported_candidate_count": unsupported_scalar_candidate_count,
        "ncfc_candidate_queries_with_frozen_geometry_support_count": sum(
            _partition_supported(item, "frozen_full_geometry") for item in ncfc_candidate_queries
        ),
        "ncfc_candidate_queries_with_live_geometry_support_count": sum(
            _partition_supported(item, "live_full_geometry") for item in ncfc_candidate_queries
        ),
        "ncfc_candidate_queries_with_independent_layout_support_count": sum(
            _partition_supported(item, "independent_layout") for item in ncfc_candidate_queries
        ),
        "ncfc_candidate_queries_with_any_partition_support_count": sum(
            any(_partition_supported(item, partition) for partition in (
                "frozen_full_geometry", "live_full_geometry", "independent_layout"
            ))
            for item in ncfc_candidate_queries
        ),
        "near_shape_with_frozen_geometry_support_count": sum(
            _partition_supported(item, "frozen_full_geometry") for item in shape_matches
        ),
        "near_shape_with_live_geometry_support_count": sum(
            _partition_supported(item, "live_full_geometry") for item in shape_matches
        ),
        "near_shape_with_independent_layout_support_count": sum(
            _partition_supported(item, "independent_layout") for item in shape_matches
        ),
        "exact_xml_payload_label_hypothesis_count": exact_xml_labels,
        "target_near_match_sweep_performed": False,
        "partition_denominators_combined": False,
        "near_shape_names_taken_from_xml_crosswalk": False,
        "semantic_equivalence_asserted": False,
        "target_proof_created": False,
        "note": (
            "Curve/derivative/linked-axis hypotheses, complete 16-cell serialized-neighbour "
            "motifs, and exact/adjacent raw-scalar value hypotheses are produced from bounded "
            "candidate evidence. Larger matrix cell motifs are not inferred from 16-sample "
            "donor profiles. NCFC geometry prevalence remains partition-local; XML crosswalk "
            "labels require exact target payload identity. No XML definitions are added."
        ),
    }

    return {
        "schema": "nissan-sh705x-exploratory-corpus-matches-v1",
        "target_rom_sha256": target_sha or None,
        "status": "AVAILABLE" if kb_available else "KB_UNAVAILABLE",
        "kb_available": kb_available,
        "ncfc_near_match_layer": ncfc_layer,
        "ncfc_candidate_queries": ncfc_candidate_queries,
        "source_table_record_count_considered": len(tables),
        "source_axis_vector_count_considered": len(axis_vectors),
        "processor_and_aspiration_filters_applied": False,
        "conflicting_donor_names_retained": True,
        "cross_architecture_shape_candidates_retained": True,
        "exact_payload_geometry_matches": exact_matches,
        "shape_only_matches": shape_matches,
        "cell_motif_matches": cell_motif_matches,
        "scalar_value_matches": scalar_value_matches,
        "scalar_value_status_counts": dict(sorted(scalar_candidate_status_counts.items())),
        "axis_vector_matches": axis_matches,
        "m4r_function_relationship_context": {
            "schema": "nissan-m4r-a2l-function-relationship-context-v1",
            "status": str(m4r_graph_index.get("status") or "UNAVAILABLE"),
            "graph": copy.deepcopy(m4r_graph_index.get("summary") or {}),
            "candidate_source_symbol_count": len(m4r_seen_symbols),
            "candidate_source_symbols_with_function_edges": len(m4r_symbols_with_function_edges),
            "function_edge_occurrence_count_for_candidate_source_symbols": m4r_function_edge_occurrence_count,
            "source_id_mapping": dict(M4R_SOURCE_ID_TO_KEY),
            "source_pair_policy": "M4R-746 and M4R-712 are source-scoped correlated variants, not independent corroboration.",
            "evidence_class": "DIRECT_A2L_DECLARATION",
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
            "architecture_transfer_allowed": False,
            "runtime_call_graph_asserted": False,
        },
        "summary": {
            "exact_payload_geometry_match_hypotheses": len(exact_matches),
            "low_information_exact_payload_hypotheses": sum(
                1 for item in exact_matches
                if (item.get("target_payload_information") or {}).get("low_information_payload")
            ),
            "shape_only_match_hypotheses": len(shape_matches),
            "cell_motif_match_hypotheses": len(cell_motif_matches),
            "scalar_candidate_count": len(scalar_value_matches),
            "scalar_exact_value_match_candidate_count": exact_scalar_match_candidate_count,
            "scalar_adjacent_value_match_candidate_count": adjacent_scalar_match_candidate_count,
            "scalar_no_donor_value_match_candidate_count": no_scalar_value_match_candidate_count,
            "scalar_unsupported_candidate_count": unsupported_scalar_candidate_count,
            "near_shape_pattern_hypotheses": sum(
                1 for item in shape_matches
                if item.get("near_shape_pattern_occurrence_count", 0) > 0
            ),
            "axis_supported_shape_hypotheses": sum(
                1 for item in shape_matches
                if item.get("axis_supported_occurrence_count", 0) > 0
            ),
            "low_information_shape_hypotheses": sum(
                1 for item in shape_matches
                if (item.get("target_payload_information") or {}).get("low_information_payload")
            ),
            "axis_vector_match_hypotheses": len(axis_matches),
            "information_ranking_is_annotation_only": True,
            "candidate_exclusion_by_information_content": False,
        },
    }


def write_exploratory_preview_bundle(
    out_dir: Path | str,
    stem: str,
    catalogue: dict,
    resolution: dict,
    *,
    rom_bytes: bytes,
    kb_match_context: Optional[dict] = None,
    kb: Optional[dict] = None,
    fingerprint_index: Optional[dict] = None,
    include_scalars: bool = True,
    strict: bool = True,
) -> dict:
    """Write an unmistakably research-only XML plus validation and hypothesis sidecars."""
    out_p = Path(out_dir)
    _assert_safe_output_dir(out_p)
    display_resolution, hypotheses = prepare_exploratory_resolution(
        resolution,
        rom_size=len(rom_bytes),
    )

    xml_text, provenance, _base_validation, unresolved = generate_romraider_preview(
        catalogue,
        display_resolution,
        rom_bytes=rom_bytes,
        allow_provisional_donor_names=False,
        allow_provisional_donor_scalings=False,
        allow_sh7058_consensus=False,
        separate_const_flat=False,
        protocol_profile=PROTOCOL_PRE_DEC5_CONSERVATIVE,
        skip_trivial=False,
        include_scalars=include_scalars,
    )

    # Stamp the XML at every practical entry point. These labels are deliberately
    # redundant because the file must never be mistaken for a calibration release.
    root = ET.fromstring(xml_text)
    rom_el = root.find("./rom")
    if rom_el is None:
        raise ValueError("Exploratory XML has no <rom> element")
    romid = rom_el.find("./romid")
    if romid is not None:
        xmlid = romid.find("./xmlid")
        if xmlid is not None:
            xmlid.text = f"RESEARCH_ONLY_{xmlid.text or stem}"
    rom_el.insert(0, ET.Comment(
        " RESEARCH ONLY / NON-TUNABLE / NOT FLASH-ELIGIBLE / DO NOT USE TO MODIFY AN ECU. "
        "All table values and axes are raw display data; consult the hypotheses JSON. "
    ))
    for table in rom_el.findall("./table"):
        old_name = table.get("name") or "UNNAMED"
        if not old_name.startswith("RESEARCH_ONLY_"):
            table.set("name", f"RESEARCH_ONLY_{old_name}")
        table.set("category", RESEARCH_CATEGORY)
    ET.indent(root, space="  ")
    xml_text = '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"

    provenance = copy.deepcopy(provenance)
    provenance["schema"] = "nissan-sh705x-exploratory-provenance-v1"
    provenance["xmlid"] = f"RESEARCH_ONLY_{provenance.get('xmlid') or stem}"
    provenance["output_type"] = "exploratory_non_tunable"
    provenance["tuning_allowed"] = False
    provenance["flash_eligible"] = False
    provenance["rom_write_eligible"] = False
    provenance["semantic_equivalence_asserted"] = False
    provenance["xml_semantics_promoted"] = False
    provenance["warning"] = (
        "Research-only candidate visualization. Do not use for calibration changes, tuning or flashing."
    )
    for record in provenance.get("emitted_tables") or []:
        if not str(record.get("xml_name") or "").startswith("RESEARCH_ONLY_"):
            record["xml_name"] = f"RESEARCH_ONLY_{record.get('xml_name') or 'UNNAMED'}"
        record["category"] = RESEARCH_CATEGORY
        record["output_type"] = "exploratory_non_tunable"
        record["tuning_allowed"] = False
        record["flash_eligible"] = False
        record["semantic_hypotheses_in_sidecar"] = True

    validation = validate_romraider_xml(
        xml_text,
        rom_size=len(rom_bytes),
        emitted_records=provenance.get("emitted_tables") or [],
        require_complete_axes=True,
        require_inline_scaling=True,
    )
    validation.setdefault("summary", {})["output_type"] = "exploratory_non_tunable"
    emitted_rows = provenance.get("emitted_tables") or []
    validation["summary"]["emitted_root_table_count"] = len(emitted_rows)
    validation["summary"]["emitted_candidate_table_count"] = sum(
        1 for row in emitted_rows if row.get("name_source") != "raw_scalar_placeholder"
    )
    validation["summary"]["emitted_raw_scalar_count"] = sum(
        1 for row in emitted_rows if row.get("name_source") == "raw_scalar_placeholder"
    )
    validation["summary"]["tuning_allowed"] = False

    unresolved = copy.deepcopy(unresolved)
    unresolved["output_type"] = "exploratory_non_tunable"
    unresolved["tuning_allowed"] = False
    unresolved["unresolved_items"] = list(unresolved.get("unresolved_items") or [])
    unresolved["unresolved_count"] = len(unresolved["unresolved_items"])

    match_context = kb_match_context or {}
    hypotheses["candidate_corpus_matches"] = build_exploratory_candidate_corpus_matches(
        catalogue,
        kb,
        rom_bytes,
        fingerprint_index=fingerprint_index,
    )
    hypotheses["kb_match_context"] = {
        "summary": match_context.get("summary"),
        "exemplar_selection": match_context.get("exemplar_selection"),
        # Preserve the entire set of matcher proposals, including alternate
        # donor names and unresolved axis/scalar suggestions, outside the XML.
        "target_verified_semantics": match_context.get("target_verified_semantics"),
        "sh7058_consensus": match_context.get("sh7058_consensus"),
        "provisional_leads": match_context.get("provisional_leads"),
        "axis_resolutions": match_context.get("axis_resolutions"),
        "scalar_resolutions": match_context.get("scalar_resolutions"),
        "template_library_match_report": match_context.get("template_library_match_report"),
    }

    if strict and not validation.get("valid"):
        raise ValueError(f"Exploratory XML failed structural validation: {validation.get('errors')}")

    paths = {
        "xml_path": out_p / f"{stem}.exploratory.xml",
        "provenance_path": out_p / f"{stem}.exploratory.provenance.json",
        "validation_path": out_p / f"{stem}.exploratory.validation.json",
        "unresolved_path": out_p / f"{stem}.exploratory.unresolved.json",
        "hypotheses_path": out_p / f"{stem}.exploratory.hypotheses.json",
    }
    atomic_write_text(paths["xml_path"], xml_text)
    atomic_write_json(paths["provenance_path"], provenance)
    atomic_write_json(paths["validation_path"], validation)
    atomic_write_json(paths["unresolved_path"], unresolved)
    atomic_write_json(paths["hypotheses_path"], hypotheses)

    return {
        **{key: str(value) for key, value in paths.items()},
        "validation": validation,
        "hypotheses_summary": {
            "candidate_count": hypotheses["candidate_count"],
            "candidate_emitted_raw_count": hypotheses["candidate_emitted_raw_count"],
            "candidate_not_emitted_count": hypotheses["candidate_not_emitted_count"],
            "geometry_hypothesis_count": hypotheses["geometry_hypothesis_count"],
            "candidate_corpus_matches": (
                hypotheses.get("candidate_corpus_matches", {}).get("summary") or {}
            ),
        },
        "output_type": "exploratory_non_tunable",
        "tuning_allowed": False,
        "flash_eligible": False,
    }
