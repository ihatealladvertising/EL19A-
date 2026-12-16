#!/usr/bin/env python3
"""Reconcile EL19A target definitions with helper, reader, and donor evidence.

This report builder keeps target-address evidence separate from numeric-only
direct-reader joins and cross-ROM donor correlations. It never edits calibration
XML or promotes donor semantics.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable, Optional, Sequence

ROOT = Path(__file__).resolve().parents[1]
PINNED_ROM_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"
PINNED_V22_XML_SHA256 = "82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553"
PINNED_INVENTORY_SHA256 = "33c5cd1a27dace7e1013024801c396ca353b66c6e4e7c33725031fef7eb5852d"

DEFAULT_INVENTORY = ROOT / "EVIDENCE" / "EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv"
DEFAULT_V22_XML = ROOT / "CALIBRATIONS" / "EL19A_SH7058_tunable_v22.xml"
DEFAULT_CFG_RECON = ROOT / "EVIDENCE" / "EL19A_CFG_V22_ACTUAL_ADDRESS_RECONCILIATION_V1.tsv"
DEFAULT_CFG_SWEEP = ROOT / "EVIDENCE" / "EL19A_CFG_1074_CONTEXT_SWEEP_V2_ACTUAL_V22.tsv"
DEFAULT_CFG_QUERY = ROOT / "EVIDENCE" / "EL19A_V22_CFG_QUERY_SINK_JOIN_V1.tsv"
DEFAULT_CORPUS_JOIN = ROOT / "EVIDENCE" / "EL19A_CORPUS_LEADS_SCANNER_JOIN_V2.tsv"
DEFAULT_MR20_MATRIX = ROOT / "EVIDENCE" / "EL19A_MR18_MR20_TWIN_MATRIX_V22_RAW_AXIS_MR20_V1.tsv"
DEFAULT_M4R = ROOT / "EVIDENCE" / "EL19A_M4R_V22_ABSENT_QUARANTINE_V1.tsv"
DEFAULT_POPB_AXES = ROOT / "EVIDENCE" / "EL19A_V22_POPB_42_AXIS_SLOT_RECONCILIATION_V1.tsv"
DEFAULT_NAMED_AXIS_AUDIT = ROOT / "EVIDENCE" / "EL19A_V22_NAMED_AXIS_AUDIT_V1.tsv"
DEFAULT_MAP_AXIS_REGISTER = ROOT / "EVIDENCE" / "EL19A_AXIS_COMPLETION" / "map_axis_register_v2.tsv"
DEFAULT_MAP_QUERY_REGISTER = ROOT / "EVIDENCE" / "EL19A_AXIS_COMPLETION" / "map_reader_query_register_v7.tsv"
DEFAULT_M4R_AXIS_CROSSWALK = ROOT / "EVIDENCE" / "M4R_MR18_FAMILY_FOLLOWUP" / "el19a_m4r_axis_crosswalk_v1.tsv.gz"
DEFAULT_MR_ATLAS = ROOT / "EVIDENCE" / "MR_CORPUS_A2L_XML_BIN_ANCHOR_ATLAS_V1.tsv"
DEFAULT_CURVE_READER_REGISTER = ROOT / "EVIDENCE" / "EL19A_AXIS_COMPLETION" / "curve_reader_query_register_v1.tsv"

INVENTORY_COLUMNS = {
    "record_id", "role", "root_address", "slot_index", "address",
    "address_numeric", "address_space", "name", "type", "dimensions",
    "sizex", "sizey", "storage_type", "endian", "scaling", "category",
}
CFG_COLUMNS = {"address", "address_hex", "classification", "call_pc", "helper_kind", "dim1", "dim2", "elem_type"}
CFG_QUERY_COLUMNS = {
    "table_addr", "table_hex", "table_kind", "call_pc", "query_type",
    "query_resolved_flag", "sink_addr", "sink_resolved_flag",
}
CFG_SWEEP_COLUMNS = {
    "addr_type", "address", "address_hex", "call_pc", "call_pc_hex",
    "helper", "helper_hex", "helper_kind", "dim1", "dim2", "elem_type",
    "axis1_addr", "axis1_hex", "axis2_addr", "axis2_hex",
}
DIRECT_READER_COLUMNS = {
    "candidate_id", "object_base", "object_base_hex", "classification",
    "candidate_address_space", "coordinate_mapping_verified", "element_width_bytes",
    "extent_status", "reader_sites", "discovery_class", "is_target_proof",
}
SCALAR_COLUMNS = {"address", "classification", "ref_count", "span", "is_target_proof"}
CORPUS_COLUMNS = {
    "role", "addr", "bytes", "payload_sha256", "address_space", "join_status",
    "external_xml_names", "evidence_class", "is_target_proof",
}
MR20_COLUMNS = {"record_kind", "address", "bytes", "el13a_same", "mr20_hit_count", "query_hint_or_type", "label"}
M4R_COLUMNS = {
    "address", "name", "type", "storage", "sizex", "sizey", "payload_bytes",
    "extent_status", "payload_class", "evidence_tier", "m4r_top_lead",
}
POPB_COLUMNS = {
    "table_address", "axis_type", "axis_address", "new_axis_name", "new_scaling",
    "query_ram_and_transform", "helper_call_pcs", "coverage_class", "semantic_disposition",
}
NAMED_AXIS_COLUMNS = {"address", "xml_name", "reader_reader_id", "reader_call_pc", "disposition", "notes"}
MAP_AXIS_COLUMNS = {
    "map_address", "map_source_class", "axis", "axis_rom_effective_address",
    "axis_raw_values", "axis_resolution_status", "axis_evidence_confidence",
    "axis_source_evidence",
}
MAP_QUERY_COLUMNS = {
    "map_address", "map_source_class", "dimension", "call_pc_or_range",
    "reader_variant", "helper", "axis_address_or_grid", "query_operand",
    "query_source_class", "query_transform", "physical_domain_status",
    "supported_physical_conversion", "result_or_consumer_boundary",
    "evidence_anchors", "confidence", "unresolved_boundary",
}
M4R_AXIS_COLUMNS = {
    "target_axis_address", "donor_source", "donor_axis_name",
    "comparison_class", "evidence_strength", "evidence_rank_score",
    "donor_input_quantity", "donor_characteristic_references",
    "donor_function_list", "representation_compatibility",
    "semantic_transfer", "is_target_proof",
}
MR_ATLAS_COLUMNS = {
    "el19a_ea", "dims", "m4r_best_symbol", "m4r_match_class",
    "m4r_unit", "m4r_functions",
}
CURVE_READER_COLUMNS = {
    "cohort_id", "cohort_class", "curve_address", "curve_storage", "curve_width",
    "curve_signedness", "point_count", "target_payload_status", "target_payload_sha256",
    "reader_call_pc", "caller_function", "helper_entry", "query_operand",
    "query_source_class", "query_producer_lineage", "ordered_query_transform",
    "axis_kind", "axis_rom_address", "axis_raw_values_or_grid",
    "lookup_search_interpolation_clamp", "result_staging_or_first_consumer",
    "physical_domain_status", "supported_physical_conversion",
    "semantic_completion_status", "evidence_anchors", "unresolved_boundary",
    "target_rom_sha256",
}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _file_meta(path: Path) -> dict[str, Any]:
    data = path.read_bytes()
    canonical = data.replace(b"\r\n", b"\n") if path.suffix.lower() in {".tsv", ".json", ".xml", ".md"} else data
    return {"path": str(path), "sha256": _sha256(canonical), "size_bytes": len(canonical)}


def _as_int(value: Any) -> Optional[int]:
    if value is None or isinstance(value, bool):
        return None
    text = str(value).strip()
    if not text or text.lower() in {"none", "null", "n/a", "unknown"}:
        return None
    try:
        return int(text, 0)
    except ValueError:
        return int(text, 10)


def _as_bool(value: Any) -> bool:
    return value is True or str(value).strip().lower() in {"true", "1", "yes"}


def _read_tsv(path: Path, required: set[str], label: str) -> list[dict[str, str]]:
    if not path.is_file():
        raise FileNotFoundError(f"Missing {label}: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        missing = sorted(required - set(reader.fieldnames or ()))
        if missing:
            raise ValueError(f"{label} schema missing columns {missing}: {path}")
        return list(reader)


def _read_gzip_tsv(path: Path, required: set[str], label: str) -> list[dict[str, str]]:
    if not path.is_file():
        raise FileNotFoundError(f"Missing {label}: {path}")
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        missing = sorted(required - set(reader.fieldnames or ()))
        if missing:
            raise ValueError(f"{label} schema missing columns {missing}: {path}")
        return list(reader)


def _compact_m4r_axis_context(rows: list[dict[str, str]]) -> Optional[dict]:
    if not rows:
        return None
    counts = Counter(row.get("comparison_class", "") for row in rows)
    ranked = sorted(
        rows,
        key=lambda row: (
            _as_int(row.get("evidence_rank_score")) or 0,
            row.get("comparison_class", ""),
            row.get("donor_axis_name", ""),
        ),
        reverse=True,
    )
    return {
        "pair_rows": len(rows),
        "comparison_classes": dict(sorted(counts.items())),
        "top_structural_leads": [
            {
                "donor_source": row.get("donor_source"),
                "donor_axis_name": row.get("donor_axis_name"),
                "comparison_class": row.get("comparison_class"),
                "evidence_strength": row.get("evidence_strength"),
                "evidence_rank_score": _as_int(row.get("evidence_rank_score")),
                "donor_input_quantity": row.get("donor_input_quantity"),
                "donor_characteristic_references": row.get("donor_characteristic_references"),
                "donor_function_list": row.get("donor_function_list"),
                "representation_compatibility": row.get("representation_compatibility"),
                "semantic_transfer": _as_bool(row.get("semantic_transfer")),
                "target_proof": _as_bool(row.get("is_target_proof")),
            }
            for row in ranked[:5]
        ],
        "donor_variants_are_independent_votes": False,
        "semantic_transfer_applied": False,
    }


def _compact_map_query(row: dict[str, str]) -> dict:
    return {
        "map_source_class": row.get("map_source_class"),
        "dimension": row.get("dimension"),
        "call_pc_or_range": row.get("call_pc_or_range"),
        "reader_variant": row.get("reader_variant"),
        "helper": row.get("helper"),
        "axis_address_or_grid": row.get("axis_address_or_grid"),
        "query_operand": row.get("query_operand"),
        "query_source_class": row.get("query_source_class"),
        "query_transform": row.get("query_transform"),
        "physical_domain_status": row.get("physical_domain_status"),
        "supported_physical_conversion": row.get("supported_physical_conversion"),
        "result_or_consumer_boundary": row.get("result_or_consumer_boundary"),
        "evidence_anchors": row.get("evidence_anchors"),
        "confidence": row.get("confidence"),
        "unresolved_boundary": row.get("unresolved_boundary"),
    }


def _compact_map_axis(row: dict[str, str]) -> dict:
    return {
        "map_address": row.get("map_address"),
        "map_source_class": row.get("map_source_class"),
        "axis_role": row.get("axis"),
        "axis_address": row.get("axis_rom_effective_address"),
        "axis_raw_values": row.get("axis_raw_values"),
        "axis_resolution_status": row.get("axis_resolution_status"),
        "axis_evidence_confidence": row.get("axis_evidence_confidence"),
        "axis_source_evidence": row.get("axis_source_evidence"),
    }


def _external_reader_candidate(
    row: dict[str, str],
    v22_root_addresses: set[int],
    rom: bytes,
    m4r_axis_by_address: dict[int, list[dict[str, str]]],
) -> dict:
    address = _normal_address(row.get("curve_address"))
    storage = (row.get("curve_storage") or "").lower()
    width = _as_int(row.get("curve_width"))
    if width is None:
        width = {"uint8": 1, "int8": 1, "uint16": 2, "int16": 2}.get(storage)
    points = _as_int(row.get("point_count"))
    byte_length = width * points if width and points else None
    end = address + byte_length if address is not None and byte_length is not None else None
    in_bounds = address is not None and end is not None and 0 <= address <= end <= len(rom)
    payload = rom[address:end] if in_bounds else b""
    actual_hash = _sha256(payload) if in_bounds else None
    expected_hash = (row.get("target_payload_sha256") or "").lower() or None
    elements = [
        payload[offset:offset + width]
        for offset in range(0, len(payload), width or 1)
    ] if width else []
    reader_pc = (row.get("reader_call_pc") or "").strip()
    reader_observed = bool(reader_pc and "NO_DIRECT_READER_LOCATED" not in reader_pc.upper())
    axis_address = _normal_address(row.get("axis_rom_address"))
    return {
        "cohort_id": row.get("cohort_id"),
        "address": address,
        "address_hex": row.get("curve_address"),
        "cohort_class": row.get("cohort_class"),
        "v22_member": address in v22_root_addresses if address is not None else False,
        "storage": row.get("curve_storage"),
        "element_width_bytes": width,
        "point_count": points,
        "byte_length": byte_length,
        "target_rom_in_bounds": in_bounds,
        "target_payload_sha256_expected": expected_hash,
        "target_payload_sha256_actual": actual_hash,
        "payload_hash_matches_target": bool(expected_hash and expected_hash == actual_hash),
        "target_payload_status": row.get("target_payload_status"),
        "target_payload_hex": payload.hex() if in_bounds else None,
        "distinct_element_count": len(set(elements)) if elements else None,
        "target_reader_observed": reader_observed,
        "reader_call_pc": reader_pc,
        "caller_function": row.get("caller_function"),
        "helper_entry": row.get("helper_entry"),
        "query_operand": row.get("query_operand"),
        "query_source_class": row.get("query_source_class"),
        "query_producer_lineage": row.get("query_producer_lineage"),
        "ordered_query_transform": row.get("ordered_query_transform"),
        "axis_kind": row.get("axis_kind"),
        "axis_rom_address": row.get("axis_rom_address"),
        "axis_vector_record_id": row.get("axis_vector_record_id"),
        "axis_static_record_id": row.get("axis_static_record_id"),
        "axis_raw_values_or_grid": row.get("axis_raw_values_or_grid"),
        "m4r_axis_context": _compact_m4r_axis_context(
            m4r_axis_by_address.get(axis_address, []) if axis_address is not None else []
        ),
        "lookup_contract": row.get("lookup_search_interpolation_clamp"),
        "curve_role_at_call": row.get("curve_role_at_call"),
        "selector_or_mode_branch": row.get("selector_or_mode_branch"),
        "result_width": row.get("result_width"),
        "result_staging_or_first_consumer": row.get("result_staging_or_first_consumer"),
        "physical_domain_status": row.get("physical_domain_status"),
        "supported_physical_conversion": row.get("supported_physical_conversion"),
        "semantic_completion_status": row.get("semantic_completion_status"),
        "related_findings": row.get("related_findings"),
        "confidence": row.get("confidence"),
        "evidence_anchors": row.get("evidence_anchors"),
        "unresolved_boundary": row.get("unresolved_boundary"),
        "target_rom_sha256": row.get("target_rom_sha256"),
        "semantic_transfer_applied": False,
    }


def _load_json(path: Path, label: str) -> dict:
    if not path.is_file():
        raise FileNotFoundError(f"Missing {label}: {path}")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be a JSON object: {path}")
    return value


def _normal_address(value: Any) -> Optional[int]:
    try:
        return _as_int(value)
    except (TypeError, ValueError):
        return None


def geometry_alignment(candidate_geometry: dict, inventory_root: dict) -> str:
    """Compare helper dimensions to XML geometry, allowing the explicit X/Y swap."""
    x = _as_int(candidate_geometry.get("dim1"))
    y = _as_int(candidate_geometry.get("dim2"))
    root_x = _as_int(inventory_root.get("sizex"))
    root_y = _as_int(inventory_root.get("sizey"))
    if None in (x, y):
        return "UNKNOWN"
    x = x or 1
    y = y or 1
    root_x = root_x or 1
    root_y = root_y or 1
    if candidate_geometry.get("element_type") and inventory_root.get("storage_type"):
        if candidate_geometry["element_type"].lower() != inventory_root["storage_type"].lower():
            return "STORAGE_TYPE_DIFFERENT"
    if (x, y) == (root_x, root_y):
        return "EXACT"
    if (x, y) == (root_y, root_x):
        return "XY_SWAPPED"
    return "DIMENSION_DIFFERENT"


def direct_reader_join_label(row: dict) -> str:
    """Never turn a numeric ROM-EA/file-offset equality into an address proof."""
    if _as_bool(row.get("coordinate_mapping_verified")):
        return str(row.get("classification") or "MAPPED")
    return f"NUMERIC_ONLY_UNVERIFIED:{row.get('classification', 'UNKNOWN')}"


def _inventory_maps(rows: list[dict[str, str]]) -> tuple[dict[int, list[dict]], dict[int, list[dict]]]:
    roots: dict[int, list[dict]] = defaultdict(list)
    axes: dict[int, list[dict]] = defaultdict(list)
    for row in rows:
        address = _normal_address(row.get("address_numeric"))
        if address is None:
            continue
        role = row.get("role", "").upper()
        if role == "ROOT":
            roots[address].append(row)
        elif role == "AXIS":
            axes[address].append(row)
    return roots, axes


def _geometry_variant(candidate: dict) -> dict:
    variants = candidate.get("geometry_variants") or []
    return variants[0] if variants else {}


def _compact_scan_candidate(
    candidate: dict,
    roots: dict[int, list[dict]],
    axes: dict[int, list[dict]],
    cfg_by_pc: dict[int, list[dict]],
    rom: bytes,
) -> dict:
    base = _as_int(candidate.get("base"))
    geometry = _geometry_variant(candidate)
    byte_length = _as_int(geometry.get("byte_length"))
    end = base + byte_length if base is not None and byte_length is not None else None
    pcs = [_as_int(pc) for pc in candidate.get("call_pcs") or []]
    pcs = [pc for pc in pcs if pc is not None]
    cfg_matches = [row for pc in pcs for row in cfg_by_pc.get(pc, [])]
    cfg_bases = sorted({
        _normal_address(row.get("address"))
        for row in cfg_matches
        if _normal_address(row.get("address")) is not None
    })
    root_match = base in roots if base is not None else False
    axis_match = base in axes if base is not None else False
    mismatched_call = any(address != base for address in cfg_bases)

    payload_hash = geometry.get("payload_sha256")
    payload_hash_match: Optional[bool] = None
    in_bounds: Optional[bool] = None
    if base is not None and byte_length is not None and byte_length > 0:
        in_bounds = 0 <= base <= len(rom) and end is not None and end <= len(rom)
        if in_bounds:
            payload_hash_match = not payload_hash or _sha256(rom[base:end]) == payload_hash

    if root_match:
        status = "V22_ROOT_MATCH"
    elif axis_match:
        status = "V22_AXIS_ADDRESS_MATCH"
    elif mismatched_call:
        status = "CALLSITE_ADDRESS_CONFLICT"
    elif cfg_matches and in_bounds:
        status = "TARGET_HELPER_EXTENT_REVIEW"
    else:
        status = "UNRESOLVED_TARGET_CANDIDATE"

    root_geometry = roots.get(base, [])
    alignments = sorted({geometry_alignment(geometry, row) for row in root_geometry})
    return {
        "candidate_id": candidate.get("candidate_id"),
        "address": base,
        "address_hex": f"0x{base:05X}" if base is not None else "",
        "status": status,
        "helper_kind": geometry.get("helper_kind"),
        "element_type": geometry.get("element_type"),
        "element_width_bytes": _as_int(geometry.get("element_width_bytes")),
        "dim1": _as_int(geometry.get("dim1")),
        "dim2": _as_int(geometry.get("dim2")),
        "byte_length": byte_length,
        "end_exclusive": end,
        "rom_in_bounds": in_bounds,
        "payload_sha256": payload_hash,
        "payload_hash_matches_target": payload_hash_match,
        "call_pcs": pcs,
        "cfg_call_bases": cfg_bases,
        "cfg_call_address_conflict": mismatched_call,
        "v22_root_geometry_alignment": alignments,
        "v22_root_match_count": len(roots.get(base, [])) if base is not None else 0,
        "v22_axis_match_count": len(axes.get(base, [])) if base is not None else 0,
        "target_proof": False,
        "semantic_equivalence_asserted": False,
    }


def _counter_values(values: Iterable[str]) -> dict[str, int]:
    return dict(sorted(Counter(value for value in values if value).items()))


def build_report(
    *,
    rom_path: Path,
    v22_xml_path: Path,
    inventory_path: Path,
    catalogue_path: Path,
    exemplar_path: Path,
    cfg_recon_path: Path,
    cfg_sweep_path: Path,
    cfg_query_path: Path,
    direct_reader_path: Path,
    scalar_path: Path,
    corpus_path: Path,
    mr20_path: Path,
    m4r_path: Path,
    popb_path: Path,
    named_axis_path: Path,
    map_axis_path: Path,
    map_query_path: Path,
    m4r_axis_path: Path,
    mr_atlas_path: Path,
    curve_reader_path: Path,
) -> tuple[dict, list[dict], list[dict], list[dict]]:
    rom = rom_path.read_bytes()
    rom_sha = _sha256(rom)
    if rom_sha != PINNED_ROM_SHA256:
        raise ValueError(f"Target ROM SHA-256 mismatch: expected {PINNED_ROM_SHA256}, got {rom_sha}")
    v22_sha = _sha256(v22_xml_path.read_bytes().replace(b"\r\n", b"\n"))
    if v22_sha != PINNED_V22_XML_SHA256:
        raise ValueError(f"V22 XML SHA-256 mismatch: expected {PINNED_V22_XML_SHA256}, got {v22_sha}")
    inventory_sha = _sha256(inventory_path.read_bytes().replace(b"\r\n", b"\n"))
    if inventory_sha != PINNED_INVENTORY_SHA256:
        raise ValueError(f"V22 inventory SHA-256 mismatch: expected {PINNED_INVENTORY_SHA256}, got {inventory_sha}")

    inventory = _read_tsv(inventory_path, INVENTORY_COLUMNS, "V22 inventory")
    catalogue = _load_json(catalogue_path, "target scan catalogue")
    catalogue_identity = catalogue.get("target_identity") or {}
    if catalogue_identity.get("decoded_rom_sha256") != rom_sha:
        raise ValueError("Target scan catalogue does not identify the pinned EL19A ROM")
    exemplar = _load_json(exemplar_path, "exemplar matches")
    if exemplar.get("target_rom_sha256") != rom_sha:
        raise ValueError("Exemplar matches do not identify the pinned EL19A ROM")
    if not isinstance(catalogue.get("candidates"), list) or not isinstance(catalogue.get("axes"), list):
        raise ValueError("Unsupported target scan catalogue schema")
    exemplar_rows = exemplar.get("candidates")
    if not isinstance(exemplar_rows, dict):
        raise ValueError("Unsupported exemplar match schema")

    cfg_rows = _read_tsv(cfg_recon_path, CFG_COLUMNS, "CFG reconciliation")
    cfg_sweep_rows = _read_tsv(cfg_sweep_path, CFG_SWEEP_COLUMNS, "CFG context sweep")
    cfg_query_rows = _read_tsv(cfg_query_path, CFG_QUERY_COLUMNS, "CFG query/sink evidence")
    direct_rows = _read_tsv(direct_reader_path, DIRECT_READER_COLUMNS, "direct-reader reconciliation")
    scalar_rows = _read_tsv(scalar_path, SCALAR_COLUMNS, "scalar reconciliation")
    corpus_rows = _read_tsv(corpus_path, CORPUS_COLUMNS, "corpus lead join")
    mr20_rows = _read_tsv(mr20_path, MR20_COLUMNS, "MR20 axis matrix")
    m4r_rows = _read_tsv(m4r_path, M4R_COLUMNS, "M4R quarantine")
    popb_rows = _read_tsv(popb_path, POPB_COLUMNS, "Population-B axis reconciliation")
    named_axis_rows = _read_tsv(named_axis_path, NAMED_AXIS_COLUMNS, "named-axis audit")
    map_axis_rows = _read_tsv(map_axis_path, MAP_AXIS_COLUMNS, "target map-axis register")
    map_query_rows = _read_tsv(map_query_path, MAP_QUERY_COLUMNS, "target map-reader query register")
    m4r_axis_rows = _read_gzip_tsv(m4r_axis_path, M4R_AXIS_COLUMNS, "M4R axis crosswalk")
    mr_atlas_rows = _read_tsv(mr_atlas_path, MR_ATLAS_COLUMNS, "MR corpus A2L/XML/BIN atlas")
    curve_reader_rows = _read_tsv(
        curve_reader_path, CURVE_READER_COLUMNS, "target curve-reader/query register"
    )
    mismatched_curve_rom_rows = [
        row for row in curve_reader_rows
        if row.get("target_rom_sha256", "").lower() != rom_sha
    ]
    if mismatched_curve_rom_rows:
        raise ValueError(
            "Target curve-reader/query register contains rows for a different ROM: "
            + ", ".join(row.get("row_id", "?") for row in mismatched_curve_rom_rows[:5])
        )

    roots, axes = _inventory_maps(inventory)
    map_axis_by_root: dict[int, list[dict]] = defaultdict(list)
    map_axis_by_address: dict[int, list[dict]] = defaultdict(list)
    for row in map_axis_rows:
        map_address = _normal_address(row.get("map_address"))
        axis_address = _normal_address(row.get("axis_rom_effective_address"))
        if map_address is not None:
            map_axis_by_root[map_address].append(row)
        if axis_address is not None:
            map_axis_by_address[axis_address].append(row)

    map_query_by_root: dict[int, list[dict]] = defaultdict(list)
    map_query_by_axis: dict[int, list[dict]] = defaultdict(list)
    for row in map_query_rows:
        map_address = _normal_address(row.get("map_address"))
        axis_address = _normal_address(row.get("axis_address_or_grid"))
        if map_address is not None:
            map_query_by_root[map_address].append(row)
        if axis_address is not None:
            map_query_by_axis[axis_address].append(row)

    m4r_axis_by_address: dict[int, list[dict]] = defaultdict(list)
    for row in m4r_axis_rows:
        address = _normal_address(row.get("target_axis_address"))
        if address is not None:
            m4r_axis_by_address[address].append(row)
    mr_atlas_by_address: dict[int, dict] = {}
    for row in mr_atlas_rows:
        address = _normal_address(row.get("el19a_ea"))
        if address is not None:
            mr_atlas_by_address[address] = row

    cfg_by_addr: dict[int, list[dict]] = defaultdict(list)
    cfg_by_pc: dict[int, list[dict]] = defaultdict(list)
    for row in cfg_rows:
        address = _normal_address(row.get("address"))
        pc = _normal_address(row.get("call_pc"))
        if address is not None:
            cfg_by_addr[address].append(row)
        if pc is not None:
            cfg_by_pc[pc].append(row)

    cfg_query_by_pc: dict[int, list[dict]] = defaultdict(list)
    for row in cfg_query_rows:
        pc = _normal_address(row.get("call_pc"))
        if pc is not None:
            cfg_query_by_pc[pc].append(row)

    sweep_tables_by_addr: dict[int, list[dict]] = defaultdict(list)
    sweep_axes_by_addr: dict[int, list[dict]] = defaultdict(list)
    sweep_tables_by_pc: dict[int, list[dict]] = defaultdict(list)
    for row in cfg_sweep_rows:
        address = _normal_address(row.get("address"))
        pc = _normal_address(row.get("call_pc"))
        if row.get("addr_type") == "table" and address is not None:
            sweep_tables_by_addr[address].append(row)
            if pc is not None:
                sweep_tables_by_pc[pc].append(row)
        if row.get("addr_type") in {"axis1", "axis2"} and address is not None:
            sweep_axes_by_addr[address].append(row)

    direct_by_addr: dict[int, list[dict]] = defaultdict(list)
    for row in direct_rows:
        address = _normal_address(row.get("object_base"))
        if address is not None:
            direct_by_addr[address].append(row)

    scalar_by_addr: dict[int, list[dict]] = defaultdict(list)
    for row in scalar_rows:
        address = _normal_address(row.get("address") or row.get("scalar_address"))
        if address is not None:
            scalar_by_addr[address].append(row)

    corpus_by_addr: dict[tuple[str, int], list[dict]] = defaultdict(list)
    for row in corpus_rows:
        address = _normal_address(row.get("addr"))
        if address is not None:
            corpus_by_addr[(row.get("address_space") or "", address)].append(row)

    mr20_by_addr: dict[int, list[dict]] = defaultdict(list)
    for row in mr20_rows:
        address = _normal_address(row.get("address"))
        if address is not None:
            mr20_by_addr[address].append(row)

    popb_by_slot: dict[tuple[int, int, str], list[dict]] = defaultdict(list)
    for row in popb_rows:
        root_address = _normal_address(row.get("table_address"))
        axis_address = _normal_address(row.get("axis_address"))
        if root_address is not None and axis_address is not None:
            popb_by_slot[(root_address, axis_address, (row.get("axis_type") or "").lower())].append(row)
    named_axis_by_root: dict[int, list[dict]] = defaultdict(list)
    for row in named_axis_rows:
        address = _normal_address(row.get("address"))
        if address is not None:
            named_axis_by_root[address].append(row)

    scan_by_addr: dict[int, list[dict]] = defaultdict(list)
    scan_cfg_by_pc: dict[int, list[dict]] = defaultdict(list)
    for pc, rows in cfg_by_pc.items():
        scan_cfg_by_pc[pc].extend(rows)
    for pc, rows in sweep_tables_by_pc.items():
        scan_cfg_by_pc[pc].extend(rows)
    scan_review_rows = [
        _compact_scan_candidate(candidate, roots, axes, scan_cfg_by_pc, rom)
        for candidate in catalogue["candidates"]
    ]
    for candidate in scan_review_rows:
        if candidate["address"] is not None:
            scan_by_addr[candidate["address"]].append(candidate)

    cfg_spans = []
    widths = {"uint8": 1, "int8": 1, "uint16": 2, "int16": 2, "uint32": 4, "int32": 4}
    for row in cfg_rows:
        start = _normal_address(row.get("address"))
        width = widths.get((row.get("elem_type") or "").lower())
        dim1 = _as_int(row.get("dim1"))
        dim2 = _as_int(row.get("dim2")) or 1
        if start is not None and width is not None and dim1 is not None and dim1 > 0 and dim2 > 0:
            cfg_spans.append((start, start + width * dim1 * dim2, row))
    for candidate in scan_review_rows:
        start = candidate["address"]
        end = candidate["end_exclusive"]
        if start is None or end is None or candidate["status"] in {"V22_ROOT_MATCH", "V22_AXIS_ADDRESS_MATCH"}:
            candidate["overlaps_target_cfg_extents"] = []
            continue
        overlaps = []
        for cfg_start, cfg_end, cfg in cfg_spans:
            if cfg_start == start or start >= cfg_end or end <= cfg_start:
                continue
            overlaps.append({
                "address_hex": cfg.get("address_hex"),
                "call_pc_hex": cfg.get("call_pc_hex"),
                "helper_kind": cfg.get("helper_kind"),
                "overlap_start": max(start, cfg_start),
                "overlap_end_exclusive": min(end, cfg_end),
            })
        candidate["overlaps_target_cfg_extents"] = overlaps
        if overlaps and candidate["status"] == "TARGET_HELPER_EXTENT_REVIEW":
            candidate["status"] = "TARGET_HELPER_OVERLAP_REVIEW"

    object_rows: list[dict] = []
    for item in inventory:
        address = _normal_address(item.get("address_numeric"))
        address_space = item.get("address_space") or ""
        key = (address_space, address) if address is not None else None
        scan_matches = scan_by_addr.get(address, []) if address is not None else []
        table_calls = sweep_tables_by_addr.get(address, []) if address is not None and item.get("role") == "ROOT" else []
        axis_calls = sweep_axes_by_addr.get(address, []) if address is not None and item.get("role") == "AXIS" else []
        axis_consumers = []
        if address is not None and item.get("role") == "AXIS":
            for sweep in cfg_sweep_rows:
                if sweep.get("addr_type") != "table":
                    continue
                for axis_role in ("axis1", "axis2"):
                    if _normal_address(sweep.get(f"{axis_role}_addr")) == address:
                        axis_consumers.append((sweep, axis_role))
        direct_matches = direct_by_addr.get(address, []) if address is not None else []
        scalar_matches = scalar_by_addr.get(address, []) if address is not None else []
        corpus_matches = corpus_by_addr.get(key, []) if key else []
        mr20_matches = mr20_by_addr.get(address, []) if address is not None else []
        root_address = _normal_address(item.get("root_address"))
        popb_matches = (
            popb_by_slot.get((root_address, address, (item.get("type") or "").lower()), [])
            if address is not None and root_address is not None
            else []
        )
        named_axis_matches = named_axis_by_root.get(address, []) if address is not None and item.get("role") == "ROOT" else []
        prior_map_axis_rows = (
            map_axis_by_root.get(address, [])
            if address is not None and item.get("role") == "ROOT"
            else map_axis_by_address.get(address, []) if address is not None else []
        )
        prior_map_query_rows = (
            map_query_by_root.get(address, [])
            if address is not None and item.get("role") == "ROOT"
            else map_query_by_axis.get(address, []) if address is not None else []
        )
        m4r_axis_rows_for_object = (
            m4r_axis_by_address.get(address, [])
            if address is not None and item.get("role") == "AXIS"
            else []
        )
        atlas_row = (
            mr_atlas_by_address.get(address)
            if address is not None and item.get("role") == "ROOT"
            else None
        )
        ex_match = exemplar_rows.get(f"0x{address:05X}") if address is not None else None
        if ex_match is None and address is not None:
            ex_match = next(
                (value for label, value in exemplar_rows.items() if _normal_address(label) == address),
                None,
            )
        cfg_context = []
        for cfg in table_calls:
            pc = _normal_address(cfg.get("call_pc"))
            class_rows = cfg_by_addr.get(address, [])
            cfg_context.append({
                "classification": sorted({row.get("classification") for row in class_rows if row.get("classification")}),
                "call_pc": pc,
                "helper_kind": cfg.get("helper_kind"),
                "dimensions": [cfg.get("dim1"), cfg.get("dim2")],
                "axes": {
                    "axis1": cfg.get("axis1_hex"),
                    "axis2": cfg.get("axis2_hex"),
                },
                "query_sink": [
                    {
                        "query_address": query.get("query_hex"),
                        "query_type": query.get("query_type"),
                        "query_resolved": query.get("query_resolved_flag"),
                        "sink_address": query.get("sink_hex"),
                        "sink_resolved": query.get("sink_resolved_flag"),
                    }
                    for query in cfg_query_by_pc.get(pc, [])
                ],
            })
        axis_reader_context = [
            {
                "kind": "axis_argument",
                "axis_role": role,
                "table_address": sweep.get("address_hex"),
                "call_pc": sweep.get("call_pc_hex"),
                "helper_kind": sweep.get("helper_kind"),
                "query_sink": [
                    {
                        "query_address": query.get("query_hex"),
                        "query_type": query.get("query_type"),
                        "query_resolved": query.get("query_resolved_flag"),
                        "sink_address": query.get("sink_hex"),
                        "sink_resolved": query.get("sink_resolved_flag"),
                    }
                    for query in cfg_query_by_pc.get(_normal_address(sweep.get("call_pc")) or -1, [])
                ],
            }
            for sweep, role in axis_consumers
        ] + [
            {
                "kind": "direct_axis_observation",
                "axis_role": sweep.get("addr_type"),
                "call_pc": sweep.get("call_pc_hex"),
                "helper_kind": sweep.get("helper_kind"),
            }
            for sweep in axis_calls
        ]
        corpus_exact = [
            row for row in corpus_matches
            if row.get("join_status") == "EXACT_TARGET_EXTENT_AND_PAYLOAD_MATCH"
        ]
        object_rows.append({
            **item,
            "target_presence": "V22_DEFINITION_MEMBER",
            "numeric_address": address,
            "helper_scan_matches": scan_matches,
            "cfg_context": cfg_context,
            "axis_reader_context": axis_reader_context,
            "prior_map_axis_context": [
                _compact_map_axis(row) for row in prior_map_axis_rows
            ],
            "prior_map_reader_context": [
                _compact_map_query(row) for row in prior_map_query_rows
            ],
            "m4r_axis_context": _compact_m4r_axis_context(m4r_axis_rows_for_object),
            "m4r_table_context": None if atlas_row is None else {
                "dimensions": atlas_row.get("dims"),
                "candidate_symbol": atlas_row.get("m4r_best_symbol"),
                "match_class": atlas_row.get("m4r_match_class"),
                "donor_unit": atlas_row.get("m4r_unit"),
                "donor_functions": atlas_row.get("m4r_functions"),
                "evidence_class": "cross-modal donor hypothesis",
                "target_proof": False,
                "semantic_transfer_applied": False,
            },
            "direct_reader_numeric_only": [
                {
                    "candidate_id": row.get("candidate_id"),
                    "classification": direct_reader_join_label(row),
                    "reader_sites": row.get("reader_sites"),
                    "extent_status": row.get("extent_status"),
                    "address_space": row.get("candidate_address_space"),
                }
                for row in direct_matches
            ],
            "scalar_reader_references": [
                {
                    "classification": row.get("classification"),
                    "ref_count": row.get("ref_count"),
                    "is_target_proof": _as_bool(row.get("is_target_proof")),
                }
                for row in scalar_matches
            ],
            "corpus_corroboration": [
                {
                    "role": row.get("role"),
                    "join_status": row.get("join_status"),
                    "source_rom_count": row.get("sh7058_fid_count"),
                    "external_names": row.get("external_xml_names"),
                    "payload_sha256": row.get("payload_sha256"),
                    "is_target_proof": False,
                    "semantic_equivalence_asserted": False,
                }
                for row in corpus_matches
            ],
            "corpus_exact_payload_match_count": len(corpus_exact),
            "mr20_axis_context": [
                {
                    "record_kind": row.get("record_kind"),
                    "el13a_same": row.get("el13a_same"),
                    "mr20_hit_count": _as_int(row.get("mr20_hit_count")),
                    "query_hint_or_type": row.get("query_hint_or_type"),
                    "label": row.get("label"),
                }
                for row in mr20_matches
            ],
            "popb_axis_reconciliation": [
                {
                    "coverage_class": row.get("coverage_class"),
                    "semantic_disposition": row.get("semantic_disposition"),
                    "new_axis_name": row.get("new_axis_name"),
                    "new_scaling": row.get("new_scaling"),
                    "query_ram_and_transform": row.get("query_ram_and_transform"),
                    "helper_call_pcs": row.get("helper_call_pcs"),
                }
                for row in popb_matches
            ],
            "named_axis_audit": [
                {
                    "reader_id": row.get("reader_reader_id"),
                    "reader_call_pc": row.get("reader_call_pc"),
                    "disposition": row.get("disposition"),
                    "notes": row.get("notes"),
                }
                for row in named_axis_matches
            ],
            "exemplar_context": None if ex_match is None else {
                "function_match_count": len(ex_match.get("function_matches") or []),
                "name_consensus": ex_match.get("name_consensus"),
                "name_conflict": bool(ex_match.get("name_conflict")),
                "axis_hint_group_count": len(ex_match.get("axis_hints") or []),
                "transfer_applied": bool(ex_match.get("transfer_applied")),
                "target_proof": bool(ex_match.get("target_proof")),
            },
        })

    lead_rows: list[dict] = []
    for row in scan_review_rows:
        lead_rows.append({
            "source": "helper_scan",
            "source_id": row.get("candidate_id"),
            "address": row.get("address"),
            "address_hex": row.get("address_hex"),
            "classification": row.get("status"),
            "detail": json.dumps(row, sort_keys=True),
            "target_proof": False,
        })
    for row in cfg_rows:
        address = _normal_address(row.get("address"))
        cls = row.get("classification") or ""
        if cls in {"ROOT_ABSENT", "HOLD"}:
            lead_rows.append({
                "source": "target_cfg",
                "source_id": f"CFG:{row.get('call_pc_hex') or row.get('call_pc')}:{row.get('address_hex')}",
                "address": address,
                "address_hex": row.get("address_hex"),
                "classification": cls,
                "detail": json.dumps(row, sort_keys=True),
                "target_proof": False,
            })
    for row in corpus_rows:
        if row.get("join_status") not in {"NO_SCANNER_COUNTERPART", "ADDRESS_ONLY"}:
            continue
        lead_rows.append({
            "source": "corpus_context",
            "source_id": f"CORPUS:{row.get('lead_row_index')}:{row.get('role')}",
            "address": _normal_address(row.get("addr")),
            "address_hex": row.get("addr"),
            "classification": row.get("join_status"),
            "detail": json.dumps({
                "role": row.get("role"),
                "bytes": row.get("bytes"),
                "external_names": row.get("external_xml_names"),
                "sample_sh7058_fids": row.get("sample_sh7058_fids"),
                "is_target_proof": False,
            }, sort_keys=True),
            "target_proof": False,
        })
    for row in direct_rows:
        label = direct_reader_join_label(row)
        lead_rows.append({
            "source": "direct_reader_numeric_only",
            "source_id": row.get("candidate_id"),
            "address": _normal_address(row.get("object_base")),
            "address_hex": row.get("object_base_hex"),
            "classification": label,
            "detail": json.dumps({
                "address_space": row.get("candidate_address_space"),
                "element_width_bytes": row.get("element_width_bytes"),
                "extent_status": row.get("extent_status"),
                "reader_sites": row.get("reader_sites"),
                "discovery_class": row.get("discovery_class"),
                "coordinate_mapping_verified": _as_bool(row.get("coordinate_mapping_verified")),
            }, sort_keys=True),
            "target_proof": False,
        })
    for row in scalar_rows:
        address = _normal_address(row.get("address") or row.get("scalar_address"))
        lead_rows.append({
            "source": "scalar_reader",
            "source_id": f"SCALAR:{row.get('address_hex') or row.get('scalar_address_hex') or address}",
            "address": address,
            "address_hex": row.get("address_hex") or row.get("scalar_address_hex"),
            "classification": row.get("classification"),
            "detail": json.dumps({
                "ref_count": row.get("ref_count"),
                "span": row.get("span"),
                "is_target_proof": _as_bool(row.get("is_target_proof")),
            }, sort_keys=True),
            "target_proof": False,
        })
    for row in m4r_rows:
        lead_rows.append({
            "source": "m4r_donor_only",
            "source_id": f"M4R:{row.get('address')}",
            "address": _normal_address(row.get("address")),
            "address_hex": row.get("address"),
            "classification": "DONOR_LAYOUT_LEAD_ONLY",
            "detail": json.dumps({
                "name": row.get("name"),
                "type": row.get("type"),
                "storage": row.get("storage"),
                "dimensions": [row.get("sizex"), row.get("sizey")],
                "target_raw_payload_class": row.get("payload_class"),
                "target_extent_status": row.get("extent_status"),
                "m4r_top_lead": row.get("m4r_top_lead"),
                "evidence_tier": row.get("evidence_tier"),
            }, sort_keys=True),
            "target_proof": False,
        })

    class_by_cfg = Counter(row.get("classification", "") for row in cfg_rows)
    direct_classes = Counter(row.get("classification", "") for row in direct_rows)
    scalar_classes = Counter(row.get("classification", "") for row in scalar_rows)
    inventory_roots = [row for row in inventory if row.get("role") == "ROOT"]
    inventory_axes = [row for row in inventory if row.get("role") == "AXIS"]
    addressed_axis_addresses = {
        _normal_address(row.get("address_numeric"))
        for row in inventory_axes
        if _normal_address(row.get("address_numeric")) is not None
    }
    scan_axis_addresses = {
        _normal_address(row.get("address"))
        for row in catalogue["axes"]
        if _normal_address(row.get("address")) is not None
    }
    exemplar_summary = exemplar.get("summary") or {}
    corpus_statuses = Counter(row.get("join_status", "") for row in corpus_rows)
    mr20_raw = [row for row in mr20_rows if row.get("record_kind") == "V22_RAW_AXIS_99"]
    m4r_axis_classes = Counter(row.get("comparison_class", "") for row in m4r_axis_rows)
    m4r_table_strong = {
        "NORMALIZED_16_BIN_EXACT", "PEARSON_GE_0_990",
    }

    candidate_statuses = Counter(row["status"] for row in scan_review_rows)
    curve_source_only_rows = [
        row for row in curve_reader_rows
        if row.get("cohort_class") == "DEFERRED_SOURCE_ONLY_NOT_TARGET_EXPORT"
    ]
    v22_root_addresses = {
        address for row in inventory_roots
        if (address := _normal_address(row.get("address_numeric"))) is not None
    }
    curve_source_only_candidates = [
        _external_reader_candidate(row, v22_root_addresses, rom, m4r_axis_by_address)
        for row in curve_source_only_rows
    ]
    curve_source_only_roots = {
        address for row in curve_source_only_candidates
        if (address := row.get("address")) is not None
    }
    curve_outside_v22_roots = curve_source_only_roots - v22_root_addresses
    curve_source_only_roots_with_reader_and_hash = {
        row["address"] for row in curve_source_only_candidates
        if row["address"] is not None
        and row["target_reader_observed"]
        and row["payload_hash_matches_target"]
    }
    curve_outside_v22_roots_with_reader_and_hash = (
        curve_source_only_roots_with_reader_and_hash - v22_root_addresses
    )
    curve_source_only_axis_addresses = {
        address for row in curve_source_only_candidates
        if (address := _normal_address(row.get("axis_rom_address"))) is not None
    }
    curve_outside_v22_axis_addresses = curve_source_only_axis_addresses - addressed_axis_addresses
    summary = {
        "target_rom_sha256": rom_sha,
        "v22_xml_sha256": v22_sha,
        "v22_inventory_sha256": inventory_sha,
        "v22_roots": len(inventory_roots),
        "v22_axis_child_elements": len(inventory_axes),
        "v22_addressed_axis_child_elements": sum(
            1 for row in inventory_axes if _normal_address(row.get("address_numeric")) is not None
        ),
        "v22_unique_addressed_axis_addresses": len(addressed_axis_addresses),
        "v22_static_inline_axis_child_elements": sum(
            1 for row in inventory_axes if row.get("address_space") == "static_inline"
        ),
        "helper_scan_candidates": len(scan_review_rows),
        "helper_scan_candidate_statuses": dict(sorted(candidate_statuses.items())),
        "helper_scan_root_geometry_alignment": dict(sorted(Counter(
            alignment
            for row in scan_review_rows
            for alignment in row["v22_root_geometry_alignment"]
        ).items())),
        "helper_scan_axis_objects": len(catalogue["axes"]),
        "helper_scan_unique_axis_addresses": len(scan_axis_addresses),
        "helper_scan_axes_not_found_in_v22": sorted(
            f"0x{address:05X}" for address in scan_axis_addresses - addressed_axis_addresses
        ),
        "v22_unique_axis_addresses_not_seen_by_helper_scan": sorted(
            f"0x{address:05X}" for address in addressed_axis_addresses - scan_axis_addresses
        ),
        "cfg_unique_address_rows": len(cfg_rows),
        "cfg_classifications": dict(sorted(class_by_cfg.items())),
        "cfg_context_sweep_rows": len(cfg_sweep_rows),
        "cfg_context_sweep_roles": _counter_values(row.get("addr_type", "") for row in cfg_sweep_rows),
        "cfg_query_sink_rows": len(cfg_query_rows),
        "prior_map_axis_register_rows": len(map_axis_rows),
        "prior_map_axis_reader_confirmed_rows": sum(
            1 for row in map_axis_rows if row.get("axis_resolution_status") == "READER_CONFIRMED"
        ),
        "prior_map_reader_query_rows": len(map_query_rows),
        "prior_map_reader_callsite_specific_rows": sum(
            1 for row in map_query_rows
            if row.get("call_pc_or_range")
            and "REUSED_NO_INDEPENDENT_CALLSITE" not in row.get("call_pc_or_range", "")
            and "NO_SEPARATE_CALLSITE" not in row.get("call_pc_or_range", "")
        ),
        "curve_reader_register_rows": len(curve_reader_rows),
        "curve_reader_source_only_rows": len(curve_source_only_rows),
        "curve_reader_source_only_unique_roots": len(curve_source_only_roots),
        "curve_reader_source_only_roots_already_in_v22": len(curve_source_only_roots & v22_root_addresses),
        "curve_reader_source_only_roots_outside_v22": len(curve_outside_v22_roots),
        "curve_reader_source_only_roots_outside_v22_with_reader_and_payload_hash": len(
            curve_outside_v22_roots_with_reader_and_hash
        ),
        "curve_reader_source_only_outside_v22_addresses": [
            f"0x{address:05X}" for address in sorted(curve_outside_v22_roots)
        ],
        "curve_reader_source_only_rows_with_target_reader": sum(
            1 for row in curve_source_only_candidates if row["target_reader_observed"]
        ),
        "curve_reader_source_only_rows_with_verified_rom_payload_hash": sum(
            1 for row in curve_source_only_candidates if row["payload_hash_matches_target"]
        ),
        "curve_reader_source_only_rows_with_explicit_rom_axis": sum(
            1 for row in curve_source_only_candidates if row.get("axis_rom_address")
        ),
        "curve_reader_source_only_unique_explicit_axes": len(curve_source_only_axis_addresses),
        "curve_reader_source_only_explicit_axes_outside_v22": [
            f"0x{address:05X}" for address in sorted(curve_outside_v22_axis_addresses)
        ],
        "curve_reader_register_target_rom_mismatches": len(mismatched_curve_rom_rows),
        "m4r_axis_crosswalk_rows": len(m4r_axis_rows),
        "m4r_axis_comparison_classes": dict(sorted(m4r_axis_classes.items())),
        "m4r_axis_exact_raw_pairs": m4r_axis_classes.get("EXACT_RAW_VECTOR_COMPATIBLE_REPRESENTATION", 0),
        "m4r_axis_affine_normalized_shape_pairs": m4r_axis_classes.get("AFFINE_NORMALIZED_SHAPE_EXACT_NONLINEAR", 0),
        "mr_a2l_atlas_rows": len(mr_atlas_rows),
        "m4r_strong_value_shape_roots": sum(
            1 for row in mr_atlas_rows if row.get("m4r_match_class") in m4r_table_strong
        ),
        "direct_reader_candidate_rows": len(direct_rows),
        "direct_reader_classifications_numeric_only": dict(sorted(direct_classes.items())),
        "direct_reader_coordinate_mapping_verified_rows": sum(
            1 for row in direct_rows if _as_bool(row.get("coordinate_mapping_verified"))
        ),
        "scalar_candidate_rows": len(scalar_rows),
        "scalar_classifications": dict(sorted(scalar_classes.items())),
        "corpus_join_rows": len(corpus_rows),
        "corpus_join_statuses": dict(sorted(corpus_statuses.items())),
        "mr20_raw_axis_rows": len(mr20_raw),
        "mr20_raw_axis_el13a_same_rows": sum(1 for row in mr20_raw if _as_bool(row.get("el13a_same"))),
        "mr20_raw_axis_mr20_hit_total": sum(_as_int(row.get("mr20_hit_count")) or 0 for row in mr20_raw),
        "popb_reconciled_axis_slots": len(popb_rows),
        "popb_axis_slot_population": 91,
        "popb_axis_slots_remaining": max(0, 91 - len(popb_rows)),
        "named_axis_audit_rows": len(named_axis_rows),
        "named_axis_audit_dispositions": _counter_values(row.get("disposition", "") for row in named_axis_rows),
        "m4r_donor_rows": len(m4r_rows),
        "m4r_rows_with_explicit_top_lead": sum(1 for row in m4r_rows if (row.get("m4r_top_lead") or "").strip()),
        "exemplar_index_summary": {
            "matched_candidates": exemplar_summary.get("matched_candidate_count"),
            "matched_function_profiles": exemplar_summary.get("matched_function_profile_count"),
            "exact_slot_geometry": exemplar_summary.get("exact_slot_geometry_count"),
            "name_consensus_count": exemplar_summary.get("name_consensus_count"),
            "name_conflict_count": exemplar_summary.get("name_conflict_count"),
            "target_candidate_component_id": exemplar_summary.get("target_candidate_component_id"),
        },
        "target_object_rows": len(object_rows),
        "candidate_review_rows": len(lead_rows),
        "proof_boundary": (
            "V22 rows are pinned definition membership. Helper/CFG rows are target-side structural observations; "
            "legacy query and axis registers retain their source/callsite class. Direct-reader joins stay numeric-only "
            "unless coordinate_mapping_verified=true. Corpus, MR20, and M4R data are corroboration only; donor names, "
            "units, and semantics are never promoted. Source-only curve-reader rows remain outside V22 membership "
            "unless the pinned inventory independently contains their root address."
        ),
    }
    source_paths = [
        rom_path, v22_xml_path, inventory_path, catalogue_path, exemplar_path,
        cfg_recon_path, cfg_sweep_path, cfg_query_path, direct_reader_path, scalar_path,
        corpus_path, mr20_path, m4r_path, popb_path, named_axis_path,
        map_axis_path, map_query_path, m4r_axis_path, mr_atlas_path, curve_reader_path,
    ]
    report = {
        "schema": "el19a-context-reconciliation-v1",
        "summary": summary,
        "inputs": [_file_meta(path) for path in sorted(set(source_paths), key=str)],
        "target_only_findings": [
            {
                "address": row["address_hex"],
                "status": row["status"],
                "call_pcs": row["call_pcs"],
                "cfg_call_bases": row["cfg_call_bases"],
                "byte_length": row["byte_length"],
                "rom_in_bounds": row["rom_in_bounds"],
                "payload_hash_matches_target": row["payload_hash_matches_target"],
            }
            for row in scan_review_rows
            if row["status"] not in {"V22_ROOT_MATCH", "V22_AXIS_ADDRESS_MATCH"}
        ],
    }
    return report, object_rows, lead_rows, curve_source_only_candidates


def _write_tsv(path: Path, rows: list[dict], columns: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({
                key: json.dumps(row.get(key), sort_keys=True, separators=(",", ":"))
                if isinstance(row.get(key), (list, dict))
                else ("" if row.get(key) is None else row.get(key))
                for key in columns
            })


def write_report(
    out_dir: Path,
    report: dict,
    objects: list[dict],
    leads: list[dict],
    curve_candidates: list[dict],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    object_columns = [
        "record_id", "role", "root_address", "slot_index", "address", "address_numeric",
        "address_space", "name", "type", "dimensions", "sizex", "sizey", "storage_type",
        "endian", "scaling", "category", "target_presence", "helper_scan_matches",
        "cfg_context", "direct_reader_numeric_only", "scalar_reader_references",
        "axis_reader_context", "prior_map_axis_context", "prior_map_reader_context",
        "m4r_axis_context", "m4r_table_context",
        "corpus_corroboration", "corpus_exact_payload_match_count", "mr20_axis_context",
        "popb_axis_reconciliation", "named_axis_audit", "exemplar_context",
    ]
    lead_columns = ["source", "source_id", "address", "address_hex", "classification", "detail", "target_proof"]
    curve_candidate_columns = [
        "cohort_id", "address", "address_hex", "cohort_class", "v22_member",
        "storage", "element_width_bytes", "point_count", "byte_length",
        "target_rom_in_bounds", "target_payload_sha256_expected",
        "target_payload_sha256_actual", "payload_hash_matches_target",
        "target_payload_status", "target_payload_hex", "distinct_element_count",
        "target_reader_observed", "reader_call_pc",
        "caller_function", "helper_entry", "query_operand", "query_source_class",
        "query_producer_lineage", "ordered_query_transform", "axis_kind",
        "axis_rom_address", "axis_vector_record_id", "axis_static_record_id",
        "axis_raw_values_or_grid", "m4r_axis_context", "lookup_contract",
        "curve_role_at_call", "selector_or_mode_branch", "result_width",
        "result_staging_or_first_consumer",
        "physical_domain_status", "supported_physical_conversion",
        "semantic_completion_status", "related_findings", "confidence",
        "evidence_anchors", "unresolved_boundary", "target_rom_sha256",
        "semantic_transfer_applied",
    ]
    _write_tsv(out_dir / "target_objects.tsv", objects, object_columns)
    _write_tsv(out_dir / "candidate_review.tsv", leads, lead_columns)
    _write_tsv(
        out_dir / "source_only_curve_candidates.tsv",
        curve_candidates,
        curve_candidate_columns,
    )
    (out_dir / "context_reconciliation.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROOT / "VERSA f501.bin")
    parser.add_argument("--v22-xml", type=Path, default=DEFAULT_V22_XML)
    parser.add_argument("--inventory", type=Path, default=DEFAULT_INVENTORY)
    parser.add_argument("--catalogue", type=Path, required=True)
    parser.add_argument("--exemplar-matches", type=Path, required=True)
    parser.add_argument("--cfg-recon", type=Path, default=DEFAULT_CFG_RECON)
    parser.add_argument("--cfg-sweep", type=Path, default=DEFAULT_CFG_SWEEP)
    parser.add_argument("--cfg-query-sink", type=Path, default=DEFAULT_CFG_QUERY)
    parser.add_argument("--direct-reader", type=Path, required=True)
    parser.add_argument("--scalar-recon", type=Path, required=True)
    parser.add_argument("--corpus-join", type=Path, default=DEFAULT_CORPUS_JOIN)
    parser.add_argument("--mr20-axis-matrix", type=Path, default=DEFAULT_MR20_MATRIX)
    parser.add_argument("--m4r-quarantine", type=Path, default=DEFAULT_M4R)
    parser.add_argument("--popb-axis-slots", type=Path, default=DEFAULT_POPB_AXES)
    parser.add_argument("--named-axis-audit", type=Path, default=DEFAULT_NAMED_AXIS_AUDIT)
    parser.add_argument("--map-axis-register", type=Path, default=DEFAULT_MAP_AXIS_REGISTER)
    parser.add_argument("--map-query-register", type=Path, default=DEFAULT_MAP_QUERY_REGISTER)
    parser.add_argument("--m4r-axis-crosswalk", type=Path, default=DEFAULT_M4R_AXIS_CROSSWALK)
    parser.add_argument("--mr-atlas", type=Path, default=DEFAULT_MR_ATLAS)
    parser.add_argument("--curve-reader-register", type=Path, default=DEFAULT_CURVE_READER_REGISTER)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    report, objects, leads, curve_candidates = build_report(
        rom_path=args.rom,
        v22_xml_path=args.v22_xml,
        inventory_path=args.inventory,
        catalogue_path=args.catalogue,
        exemplar_path=args.exemplar_matches,
        cfg_recon_path=args.cfg_recon,
        cfg_sweep_path=args.cfg_sweep,
        cfg_query_path=args.cfg_query_sink,
        direct_reader_path=args.direct_reader,
        scalar_path=args.scalar_recon,
        corpus_path=args.corpus_join,
        mr20_path=args.mr20_axis_matrix,
        m4r_path=args.m4r_quarantine,
        popb_path=args.popb_axis_slots,
        named_axis_path=args.named_axis_audit,
        map_axis_path=args.map_axis_register,
        map_query_path=args.map_query_register,
        m4r_axis_path=args.m4r_axis_crosswalk,
        mr_atlas_path=args.mr_atlas,
        curve_reader_path=args.curve_reader_register,
    )
    write_report(args.out_dir, report, objects, leads, curve_candidates)
    print(json.dumps(report["summary"], indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
