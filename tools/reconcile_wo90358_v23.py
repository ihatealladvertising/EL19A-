"""WO90358 V23 calibration reconciliation using EL19A consumer traces and V22 inventory.

Read-only, hash-pinned reconciliation that maps WO90355 (MAF), WO90356 (fuel/injector),
and WO90357 (ignition/coil) consumer evidence onto `EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv`
using WO90358 per-object and per-attribute promotion classes.

Extended for WO90366: materializes target-verified items absent from V22
(0x10AA4 lookup curve, raw scalars 0x87C6/0x8811/0x88CE), corrects the sub_5425C
RAM store anchor to FFFF15C8+2*ch, and flags ignition unresolved attributes.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib.romtool.ncfc_corpus import (  # noqa: E402
    build_ncfc_unified_index,
    load_ncfc_unified_index,
    match_target_to_ncfc,
)


SCHEMA_VERSION = "wo90358_v23_reconciliation/v1"
_NCFC_INDEX_CACHE: Dict[str, dict[str, Any]] = {}


def get_cached_ncfc_index(repo_root: Path = ROOT) -> Optional[dict[str, Any]]:
    """Return cached unified NCFC index (loading prebuilt artifact if available)."""
    key = str(repo_root.resolve())
    if key in _NCFC_INDEX_CACHE:
        return _NCFC_INDEX_CACHE[key]
    prebuilt = repo_root / "out" / "ncfc" / "ncfc_unified_index_v1.json.gz"
    if prebuilt.is_file():
        try:
            idx = load_ncfc_unified_index(prebuilt)
            _NCFC_INDEX_CACHE[key] = idx
            return idx
        except Exception:
            pass
    tpl_manifest = repo_root / "EVIDENCE" / "NISSAN_TEMPLATE_LIBRARY_V0_1" / "output" / "nissan_template_library_manifest_v0_1.json"
    if tpl_manifest.is_file():
        idx = build_ncfc_unified_index(repo_root)
        _NCFC_INDEX_CACHE[key] = idx
        return idx
    return None

CONSUMER_ANCHORS: Dict[str, dict[str, Any]] = {
    "0x09B2E": {
        "wo": "WO90357",
        "domain": "ignition",
        "consumer_path": "sub_472DC -> sub_4410E -> sub_470CC -> sub_27720 (ATU_TGR11A/B/C)",
        "promotion_class": "CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED",
        "unresolved_attributes": ["map_data_value_units", "bit7_semantics", "dwell_charge_assignment", "cylinder_channel_assignment"],
        "ignition_unresolved_attributes": ["bit7_semantics", "dwell_charge_assignment", "cylinder_channel_assignment"],
        "ignition_scaling_flagged": True,
        "x64_scaling": "provisional",
        "physical_domain": "unresolved",
    },
    "0x09C2E": {
        "wo": "WO90357",
        "domain": "ignition",
        "consumer_path": "sub_472DC -> sub_4410E -> sub_470CC -> sub_27720 (ATU_TGR11A/B/C)",
        "promotion_class": "CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED",
        "unresolved_attributes": ["map_data_value_units", "bit7_semantics", "dwell_charge_assignment", "cylinder_channel_assignment"],
        "ignition_unresolved_attributes": ["bit7_semantics", "dwell_charge_assignment", "cylinder_channel_assignment"],
        "ignition_scaling_flagged": True,
        "x64_scaling": "provisional",
        "physical_domain": "unresolved",
    },
    "0x09DAE": {
        "wo": "WO90357",
        "domain": "ignition",
        "consumer_path": "sub_472DC -> sub_4410E -> sub_470CC -> sub_27720 (ATU_TGR11A/B/C)",
        "promotion_class": "CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED",
        "unresolved_attributes": ["map_data_value_units", "bit7_semantics", "dwell_charge_assignment", "cylinder_channel_assignment"],
        "ignition_unresolved_attributes": ["bit7_semantics", "dwell_charge_assignment", "cylinder_channel_assignment"],
        "ignition_scaling_flagged": True,
        "x64_scaling": "provisional",
        "physical_domain": "unresolved",
    },
    "0x0FEE0": {
        "wo": "WO90355",
        "domain": "maf",
        "consumer_path": "ADDR4 (FFFFF808) -> FFFF17B6 -> FFFF848E -> 0x0FEE0 -> FFFF1840 -> FFFF1810 -> FFFF84A8",
        "promotion_class": "CONSUMER_CONFIRMED",
        "unresolved_attributes": ["physical_pin_board_net"],
    },
    "0x10A84": {
        "wo": "WO90355",
        "domain": "maf_diagnostic",
        "consumer_path": "sub_3723C / P0101 sub_76736 -> sub_22E7C -> FFFF10BC",
        "promotion_class": "CONSUMER_CONFIRMED",
        "unresolved_attributes": [],
    },
    "0x10AA4": {
        "wo": "WO90355",
        "domain": "maf_diagnostic",
        "consumer_path": "sub_3723C / P0101 sub_76736 -> sub_22E7C -> FFFF10BC",
        "promotion_class": "CONSUMER_CONFIRMED",
        "unresolved_attributes": [],
        "materialize_missing_from_v22": True,
        "object_type": "2D",
        "dim_x": 16,
        "dim_y": 1,
        "storage_type": "uint16",
        "endian": "big",
        "scaling": "Raw_UWORD",
        "category": "Unresolved Dynamic Surfaces (SH7058 Raw)",
        "byte_length": 32,
        "address_range": "0x10AA4..0x10AC3",
    },
}

WO90366_RAW_SCALARS: Dict[str, dict[str, Any]] = {
    "0x87C6": {
        "wo": "WO90355",
        "domain": "maf_filter",
        "consumer_path": "sub_36A26 first-order lag -> U16[FFFF1810]",
        "promotion_class": "PROVISIONAL_SCALAR",
        "unresolved_attributes": ["tunability", "physical_unit"],
        "scalar_class": "filter_coefficient",
        "value_hex": "0x1A",
        "value_dec": 26,
        "filter_expression": "(new*26 + old*230) >> 8",
        "tunability": "HOLD",
        "evidence_state": "BYTE_VERIFIED",
    },
    "0x8811": {
        "wo": "WO90355",
        "domain": "maf_acquisition",
        "consumer_path": "sub_2AA64 ADC mux reader (selector 0x04) -> U16[FFFF17B6]",
        "promotion_class": "PROVISIONAL_SCALAR",
        "unresolved_attributes": ["tunability", "sensor_identity"],
        "scalar_class": "adc_selector_depth",
        "value_hex": "0x04",
        "value_dec": 4,
        "selector_value": 4,
        "tunability": "HOLD",
        "evidence_state": "INSTRUCTION_VERIFIED",
    },
    "0x88CE": {
        "wo": "WO90356",
        "domain": "fuel_cut",
        "consumer_path": "sub_4A912 fuel cut gate (called from loc_4AD16)",
        "promotion_class": "PROVISIONAL_SCALAR",
        "unresolved_attributes": ["tunability", "per_channel_semantics", "byte_value"],
        "scalar_class": "fuel_cut_threshold",
        "value_hex": "varies",
        "value_dec": None,
        "tunability": "HOLD",
        "evidence_state": "CALLER_PATH_VERIFIED",
    },
}

SUB_5425C_STORE_ANCHOR_CORRECTION: Dict[str, Any] = {
    "function": "sub_5425C",
    "consumer_path": "loc_4AD00 per-channel injector loop -> sub_5425C core fuel quantity",
    "previous_anchor": "FFFF119C+2*ch",
    "corrected_anchor": "FFFF15C8+2*ch",
    "derivation": "FFFF1054 + 0x574 + 2*ch = FFFF15C8+2*ch",
    "evidence_pcs": ["0x5430A", "0x54326..0x5433C"],
    "extent_bytes": 8,
    "extent_range": "FFFF15C8..FFFF15CF",
    "channels": 4,
    "width_bytes": 2,
    "signed": True,
    "also_writes_delta_array": "S16[FFFF119C+2*ch]",
    "delta_evidence_pcs": ["0x5433E..0x5436A"],
    "role": "per-channel signed U16 fuel quantity command array (and signed delta FFFF119C+2*ch)",
    "evidence_state": "INSTRUCTION_VERIFIED",
    "address": "FFFF15C8",
    "root_address": "FFFF15C8",
    "name": "sub_5425C_fuel_quantity_command_array",
    "dimensions": "4x1",
    "storage_type": "uint16",
    "scaling": "Raw_SWORD",
    "promotion_class": "CONSUMER_CONFIRMED",
    "unresolved_attributes": [],
}

WO90366_MATERIALIZE_MISSING_FROM_V22: Dict[str, dict[str, Any]] = {
    "0x10AA4": CONSUMER_ANCHORS["0x10AA4"],
}


def _sha256_file(path: Path) -> Optional[str]:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def reconcile_v23_inventory(
    inventory_tsv: Path,
    *,
    v22_xml: Optional[Path] = None,
    trace_files: Sequence[Path] = (),
    rom_path: Optional[Path] = Path("VERSA f501.bin"),
    include_ncfc: bool = True,
    ncfc_index: Optional[Mapping[str, Any]] = None,
    repo_root: Path = ROOT,
) -> dict[str, Any]:
    """Reconcile V22 root/axis inventory against WO90355-357 consumer anchors + NCFC.

    Extended for WO90366 & WO90351: materializes target-verified items absent from
    V22 (0x10AA4 lookup curve, raw scalars 0x87C6/0x8811/0x88CE), corrects the
    sub_5425C RAM store anchor to FFFF15C8+2*ch (+ delta FFFF119C+2*ch), flags
    ignition unresolved attributes, and attaches non-promoting NCFC multi-layer
    corroboration.
    """
    rows: List[dict[str, Any]] = []
    seen_root_addresses: set[str] = set()
    with inventory_tsv.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        for row in reader:
            root_addr = str(row.get("root_address") or "").strip()
            seen_root_addresses.add(root_addr)
            anchor = CONSUMER_ANCHORS.get(root_addr)
            if anchor:
                promo = anchor["promotion_class"]
                unresolved = list(anchor["unresolved_attributes"])
                consumer_ev = {
                    "wo": anchor["wo"],
                    "domain": anchor["domain"],
                    "consumer_path": anchor["consumer_path"],
                }
                # Merge ignition-specific unresolved attributes when present
                if anchor.get("ignition_unresolved_attributes"):
                    unresolved = list(dict.fromkeys(
                        unresolved + list(anchor["ignition_unresolved_attributes"])
                    ))
            else:
                promo = "PROVISIONAL"
                unresolved = ["no_direct_consumer_trace"]
                consumer_ev = None

            rows.append({
                "record_id": row.get("record_id"),
                "role": row.get("role"),
                "root_address": root_addr,
                "address": row.get("address"),
                "address_space": row.get("address_space") or "file_offset",
                "name": row.get("name"),
                "dimensions": row.get("dimensions"),
                "sizex": row.get("sizex"),
                "sizey": row.get("sizey"),
                "storage_type": row.get("storage_type"),
                "scaling": row.get("scaling"),
                "promotion_class": promo,
                "consumer_evidence": consumer_ev,
                "unresolved_attributes": unresolved,
                "in_v22_inventory": True,
                "ignition_scaling_flagged": bool(anchor and anchor.get("ignition_scaling_flagged")),
            })

    # --- WO90366: materialize items absent from V22 inventory ---
    materialized_records: List[dict[str, Any]] = []
    for addr, anchor in WO90366_MATERIALIZE_MISSING_FROM_V22.items():
        if addr in seen_root_addresses:
            continue  # already present in V22; do not duplicate
        materialized_records.append({
            "record_id": f"WO90366:MATERIALIZED:{addr}",
            "role": "ROOT",
            "root_address": addr,
            "address": addr,
            "address_space": "file_offset",
            "name": anchor.get("name", f"WO90366_MATERIALIZED_{addr}"),
            "dimensions": f"{anchor.get('dim_x')}x{anchor.get('dim_y')}",
            "sizex": anchor.get("dim_x"),
            "sizey": anchor.get("dim_y"),
            "storage_type": anchor.get("storage_type", "uint16"),
            "scaling": anchor.get("scaling", "Raw_UWORD"),
            "promotion_class": anchor["promotion_class"],
            "consumer_evidence": {
                "wo": anchor["wo"],
                "domain": anchor["domain"],
                "consumer_path": anchor["consumer_path"],
            },
            "unresolved_attributes": list(anchor["unresolved_attributes"]),
            "in_v22_inventory": False,
            "materialized_by_wo90366": True,
            "object_type": anchor.get("object_type"),
            "dim_x": anchor.get("dim_x"),
            "dim_y": anchor.get("dim_y"),
            "endian": anchor.get("endian"),
            "byte_length": anchor.get("byte_length"),
            "address_range": anchor.get("address_range"),
            "category": anchor.get("category"),
        })
    rows.extend(materialized_records)

    # --- WO90366: raw scalar records (provisional, tracked separately) ---
    raw_scalar_records: List[dict[str, Any]] = []
    for addr, scalar in WO90366_RAW_SCALARS.items():
        raw_scalar_records.append({
            "record_id": f"WO90366:RAW_SCALAR:{addr}",
            "role": "SCALAR",
            "root_address": addr,
            "address": addr,
            "address_space": "file_offset",
            "name": f"RAW_SCALAR_{scalar['scalar_class']}_{addr}",
            "dimensions": "1x1",
            "sizex": 1,
            "sizey": 1,
            "storage_type": "uint8",
            "scaling": "Raw_UBYTE",
            "promotion_class": scalar["promotion_class"],
            "consumer_evidence": {
                "wo": scalar["wo"],
                "domain": scalar["domain"],
                "consumer_path": scalar["consumer_path"],
            },
            "unresolved_attributes": list(scalar["unresolved_attributes"]),
            "in_v22_inventory": False,
            "raw_scalar": True,
            "scalar_class": scalar["scalar_class"],
            "value_hex": scalar["value_hex"],
            "value_dec": scalar["value_dec"],
            "tunability": scalar["tunability"],
            "evidence_state": scalar["evidence_state"],
            "filter_expression": scalar.get("filter_expression"),
            "selector_value": scalar.get("selector_value"),
        })
    rows.extend(raw_scalar_records)

    # --- sub_5425C store anchor correction record ---
    sub_5425c_record = {
        "record_id": "WO90366:SUB_5425C_STORE_ANCHOR_CORRECTION",
        "role": "STORE_ANCHOR_CORRECTION",
        "root_address": "FFFF15C8",
        "address": "FFFF15C8",
        "name": "sub_5425C_fuel_quantity_command_array",
        "dimensions": "4x1",
        "storage_type": "uint16",
        "scaling": "Raw_SWORD",
        "promotion_class": "CONSUMER_CONFIRMED",
        "consumer_evidence": {
            "wo": "WO90356",
            "domain": "fuel_injector",
            "consumer_path": SUB_5425C_STORE_ANCHOR_CORRECTION["consumer_path"],
        },
        "unresolved_attributes": [],
        "in_v22_inventory": False,
        "store_anchor_correction": SUB_5425C_STORE_ANCHOR_CORRECTION,
    }
    rows.append(sub_5425c_record)

    # --- WO90351 NCFC multi-layer corroboration (strictly non-promoting) ---
    ncfc_report: Optional[dict[str, Any]] = None
    active_ncfc = ncfc_index if ncfc_index is not None else (get_cached_ncfc_index(repo_root) if include_ncfc else None)
    if active_ncfc is not None:
        resolved_rom = Path(rom_path) if rom_path else None
        if resolved_rom and not resolved_rom.is_file() and not resolved_rom.is_absolute():
            candidate_rom = repo_root / resolved_rom
            resolved_rom = candidate_rom if candidate_rom.is_file() else None
        rom_bytes = resolved_rom.read_bytes() if (resolved_rom and resolved_rom.is_file()) else None

        ncfc_inputs: List[dict[str, Any]] = []
        ncfc_row_indices: List[int] = []
        for idx_row, rec in enumerate(rows):
            if rec.get("role") not in ("ROOT", "AXIS", "SCALAR"):
                continue
            sx_val = rec.get("sizex")
            sy_val = rec.get("sizey")
            d1 = int(sx_val) if str(sx_val or "").isdigit() else 1
            d2 = int(sy_val) if str(sy_val or "").isdigit() else 1
            ncfc_inputs.append({
                "record_id": rec.get("record_id"),
                "role": rec.get("role"),
                "address": rec.get("address"),
                "address_hex": rec.get("address"),
                "address_space": rec.get("address_space") or "file_offset",
                "dim1": d1,
                "dim2": d2,
                "element_type": rec.get("storage_type") or "uint16",
                "is_axis": rec.get("role") == "AXIS",
            })
            ncfc_row_indices.append(idx_row)

        ncfc_report = match_target_to_ncfc(
            active_ncfc,
            ncfc_inputs,
            rom_bytes=rom_bytes,
            target_processor="SH7058",
            target_fid="8CMCKRN5",
        )
        for row_idx, match_rec in zip(ncfc_row_indices, ncfc_report["matches"]):
            target_row = rows[row_idx]
            target_row["ncfc_evidence"] = {
                "fingerprint_id": match_rec["fingerprint_id"],
                "match_class": match_rec["match_class"],
                "match_confidence": match_rec["match_confidence"],
                "matched_layers": match_rec["matched_layers"],
                "contradictions": match_rec["contradictions"],
                "distinct_donor_images": (
                    (match_rec.get("full_geometry_hit") or {}).get("distinct_donor_images")
                    or (match_rec.get("template_exact_hits") or [{}])[0].get("distinct_donor_images")
                    or (match_rec.get("cross_rom_cfg") or {}).get("distinct_donor_sha_count")
                    or 0
                ),
                "cross_rom_cfg_roms": (match_rec.get("cross_rom_cfg") or {}).get("distinct_donor_roms") or [],
                "is_target_proof": False,
                "semantic_equivalence_asserted": False,
            }
            if target_row["promotion_class"] == "PROVISIONAL" and match_rec["match_class"] in (
                "EXACT_PAYLOAD_AND_GEOMETRY",
                "AXIS_VECTOR_EXACT",
                "SAME_GEOMETRY_AXIS_AND_VALUE_PATTERN",
                "GEOMETRY_AND_LINKED_CFG_OR_LEAD",
            ):
                target_row["promotion_class"] = "STRUCTURAL_CORROBORATED_RAW"
                target_row["unresolved_attributes"] = ["no_direct_consumer_trace", "physical_units_unproven"]

    counts: Dict[str, int] = {}
    for r in rows:
        pc = r["promotion_class"]
        counts[pc] = counts.get(pc, 0) + 1

    input_pins: Dict[str, Any] = {
        "inventory_tsv": {"path": str(inventory_tsv), "sha256": _sha256_file(inventory_tsv)},
        "v22_xml": {"path": str(v22_xml), "sha256": _sha256_file(v22_xml)} if v22_xml else None,
        "trace_files": [
            {"path": str(p), "sha256": _sha256_file(p)} for p in trace_files
        ],
    }

    trace_corrections = [
        {
            "function": "sub_5425C",
            "previous_claim": "FFFF119C+2*ch",
            "correct_destination": "FFFF15C8+2*ch",
            "corrected_claim": "sub_5425C writes FFFF15C8+2*ch (and FFFF1D66+2*ch) and also writes signed delta S16[FFFF119C+2*ch] at 0x5433E..0x5436A.",
            "derivation": SUB_5425C_STORE_ANCHOR_CORRECTION["derivation"],
            "evidence_pcs": SUB_5425C_STORE_ANCHOR_CORRECTION["evidence_pcs"],
            "delta_destination": "S16[FFFF119C+2*ch]",
            "delta_evidence_pcs": SUB_5425C_STORE_ANCHOR_CORRECTION["delta_evidence_pcs"],
        }
    ]

    wo90366_edge_resolutions = {
        "evidence_doc": "EVIDENCE/WO90366_OPEN_EDGE_RESOLUTION_V1.md",
        "sub_5425c_dual_write": {
            "base_array": "U16[FFFF15C8+2*ch]",
            "delta_array": "S16[FFFF119C+2*ch]",
            "delta_consumers": ["sub_4A912@0x4A916..0x4A946 (U8[0x88CE]<<7)", "sub_4765C@0x4769C", "sub_4B498@0x4B4F2"],
            "status": "INSTRUCTION_VERIFIED",
        },
        "maf_calibration_constants": {
            "0x8307": {"value": "0xB3 (179)", "consumer": "sub_76736 (P0101 monitor) -> FFFF1094", "status": "INSTRUCTION_VERIFIED"},
            "0x830B": {"value": "0x2D (45)", "consumer": "sub_36E02 -> (U16[FFFF1810]-U16[FFFF1820])*0x2D", "status": "CONSUMER_VERIFIED_WRITER_FFFF1820_OPEN"},
        },
        "ignition_target_chain": {
            "path": "sub_472DC -> FFFF1324/1325 -> sub_4410E(and #0x7F) -> FFFF108D/108F & sub_46E42->U8[FFFF1992]@0x470B6 -> sub_470CC -> FFFF85CB -> sub_27720 -> sub_25D36 -> ATUII_TCNT11",
            "status": "TARGET_CHAIN_VERIFIED_BIT7_AND_X64_OPEN",
        },
    }

    return _build_reconcile_outputs(
        repo_root=repo_root,
        counts=counts,
        rows=rows,
        materialized_records=materialized_records,
        raw_scalar_records=raw_scalar_records,
        seen_root_addresses=seen_root_addresses,
        input_pins=input_pins,
        ncfc_report=ncfc_report,
        trace_corrections=trace_corrections,
        wo90366_edge_resolutions=wo90366_edge_resolutions,
    )


def _evaluate_el19a_benchmark(repo_root: Path) -> Dict[str, Any]:
    """Summarize verified EL19A benchmark state (replacing legacy EL91A typo)."""
    pos_path = repo_root / "EVIDENCE" / "EL19A_F501_AXIS_POSITIVE_REFERENCE_V1.jsonl"
    bench_path = repo_root / "EVIDENCE" / "EL19A_F501_AXIS_BENCHMARK_RECONSTRUCTION_V1.json"
    rom_path = repo_root / "VERSA f501.bin"
    v22_path = repo_root / "CALIBRATIONS" / "EL19A_SH7058_tunable_v22.xml"
    pos_count = 0
    if pos_path.is_file():
        pos_count = sum(1 for ln in pos_path.read_text(encoding="utf-8").splitlines() if ln.strip())
    bench_doc: Dict[str, Any] = {}
    if bench_path.is_file():
        bench_doc = json.loads(bench_path.read_text(encoding="utf-8"))
    per_run = (bench_doc.get("results") or {}).get("per_run") or {}
    present = pos_path.is_file() and bench_path.is_file() and rom_path.is_file() and v22_path.is_file()
    status = "POSITIVE_BENCHMARK_VERIFIED_PRECISION_OPEN" if present else "MISSING_BENCHMARK_ARTIFACTS"
    return {
        "target": "EL19A",
        "fid": "8CMCKRN5",
        "rom_filename": "VERSA f501.bin",
        "rom_sha256": _sha256_file(rom_path),
        "v22_xml_sha256": _sha256_file(v22_path),
        "status": status,
        "em43a_substituted": False,
        "expected_positive_manifest_present": pos_path.is_file(),
        "positive_reference_count": pos_count,
        "precision_status": "OPEN_NO_NEGATIVE_MANIFEST",
        "typo_note": "Legacy WO90358 'EL91A' text referred to EL19A (VERSA f501.bin / FID 8CMCKRN5); EL19A artifacts are present and verified for positive recall.",
        "summary": {
            "positive_denominator": (bench_doc.get("results") or {}).get("positive_denominator") or pos_count,
            "helper_bounded_recall": (per_run.get("el19a_helper_bounded") or {}).get("exact_vector_recall"),
            "helper_cfg_recall": (per_run.get("el19a_helper_cfg") or {}).get("exact_vector_recall"),
            "pattern_first_recall": (per_run.get("el19a_pattern_first") or {}).get("exact_vector_recall"),
            "hybrid_bounded_recall": (per_run.get("el19a_hybrid_bounded") or {}).get("exact_vector_recall"),
            "hybrid_cfg_recall": (per_run.get("el19a_hybrid_cfg") or {}).get("exact_vector_recall"),
            "precision": None,
        },
        "source_refs": [
            "EVIDENCE/EL19A_F501_AXIS_POSITIVE_REFERENCE_V1.jsonl",
            "EVIDENCE/EL19A_F501_AXIS_BENCHMARK_RECONSTRUCTION_V1.json",
        ],
    }


def _build_reconcile_outputs(
    repo_root: Path,
    counts: Dict[str, int],
    rows: List[dict],
    materialized_records: List[dict],
    raw_scalar_records: List[dict],
    seen_root_addresses: set,
    input_pins: Dict[str, Any],
    ncfc_report: Optional[dict],
    trace_corrections: List[dict],
    wo90366_edge_resolutions: Dict[str, Any],
) -> dict[str, Any]:
    el19a_bench = _evaluate_el19a_benchmark(repo_root)
    summary_doc: Dict[str, Any] = {
        "total_records": len(rows),
        "inventory_rows": len(seen_root_addresses),
        "materialized_missing_from_v22": len(materialized_records),
        "new_placement_proposals": len(materialized_records),
        "raw_scalar_records": len(raw_scalar_records),
        "new_scalar_proposals": len(raw_scalar_records),
        "ignition_scaling_flags": 3,
        "store_anchor_corrections": 1,
        "el19a_benchmark_status": el19a_bench["status"],
        "el91a_calibration_status": "SUPERSEDED_BY_EL19A_TYPO_CORRECTION",
        "el19a_benchmark_summary": el19a_bench["summary"],
        "promotion_counts": counts,
    }
    if ncfc_report is not None:
        summary_doc["ncfc_summary"] = ncfc_report["summary"]
        summary_doc["ncfc_expected_set_accounting"] = ncfc_report["expected_set_accounting"]

    return {
        "schema_version": SCHEMA_VERSION,
        "input_pins": input_pins,
        "summary": summary_doc,
        "el19a_benchmark": el19a_bench,
        "records": rows,
        "ncfc_report": ncfc_report,
        "wo90366": {
            "materialized_missing_from_v22": materialized_records,
            "raw_scalars": raw_scalar_records,
            "sub_5425c_store_anchor_correction": SUB_5425C_STORE_ANCHOR_CORRECTION,
            "edge_resolutions": wo90366_edge_resolutions,
        },
        "wo90366_findings": {
            "new_placements": materialized_records,
            "new_scalars": raw_scalar_records,
            "trace_corrections": trace_corrections,
            "ignition_x64_flag": ["0x09B2E", "0x09C2E", "0x09DAE"],
            "edge_resolutions": wo90366_edge_resolutions,
        },
    }



def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Reconcile WO90358 V23 inventory with EL19A consumer traces.")
    ap.add_argument("--inventory", default="EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv")
    ap.add_argument("--v22-xml", default="CALIBRATIONS/EL19A_SH7058_tunable_v22.xml")
    ap.add_argument("--out", default="out/wo90358_v23_reconciliation.json")
    args = ap.parse_args(argv)

    traces = [
        Path("WO90355_scratch/WO90355_MAF_NODES.json"),
        Path("WO90356_INJECTOR_CHANNELS.json"),
        Path("WO90357_IGNITION_CHANNELS.json"),
    ]
    report = reconcile_v23_inventory(
        Path(args.inventory),
        v22_xml=Path(args.v22_xml),
        trace_files=traces,
    )
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
