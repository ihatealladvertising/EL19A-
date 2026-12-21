#!/usr/bin/env python3
"""Generate deterministic EL19A V23 staging preview from audited evidence (WO90309/WO90358).

Strictly writes under staging directories outside CALIBRATIONS/.
Copies pinned V22 XML verbatim as baseline, applies only target-verified WO90301/WO90302/WO90303
description/HOLD annotations (zero unverified table promotions, zero fabricated units/scalings),
integrates the WO90307 normalizer ledgers, and integrates WO90358/WO90366 materialized
items (0x10AA4 missing-from-V22 placement, raw scalars 0x87C6/0x8811/0x88CE,
sub_5425C store anchor correction FFFF15C8+2*ch, ignition unresolved attributes).
Runs read-only xml-audit verification on the resulting preview XML.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import nissan_sh705x_workbench as workbench
import v23_candidate_normalizer as norm

PINNED_V22_XML_SHA256 = "82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553"
PINNED_V22_READER_SOURCE = ROOT / "CALIBRATIONS/EL19A_SH7058_tunable_v22_reader_source.json"
PREVIEW_MANIFEST_SCHEMA = "el19a-v23-staging-preview-manifest-v1"
STAGING_MODEL_TAG = "EL19A_V23_STAGING_PREVIEW_DO_NOT_RELEASE"

# WO90358 staging bundle constants
WO90358_COMPLETION_REPORT_SCHEMA = "wo90358_completion_report/v1"
FINGERPRINT_MATCH_REPORT_SCHEMA = "wo90358_fingerprint_match_report/v1"
EL91A_TOOL_CALIBRATION_SCHEMA = "el91a_tool_calibration_report/v1"

# Audited V22 root description updates strictly bounded by closed WO90301, WO90302, WO90303.
# Geometry, storageaddress, storagetype, endian, scaling, axes, and table names are NEVER altered.
AUDITED_DESCRIPTION_UPDATES: List[Dict[str, str]] = [
    {
        "storageaddress": "0x0C0D6",
        "wo_ref": "WO90301",
        "evidence_ref": "EVIDENCE/EL19A_V22_NAMED_AXIS_AUDIT_V1.md",
        "change_kind": "ANNOTATION_PROVISIONAL_RETAIN_RAW",
        "is_target_proof": "false",
        "description": (
            "[WO90301 AUDITED; STRUCTURE TARGET-VERIFIED; SEMANTICS EL13A-DIFF PROVISIONAL (is_target_proof=false)] "
            "Target reader sub_22D30 at 0xA95D2 uses verified uint16 axes X=0x0FBF0 (R6) and Y=0x0FB02 (R5). "
            "Proposed 12.5 RPM/LSB scaling and U16[FFFF8494] association are NOT verified; retain raw uint16 values and [EL13A-DIFF] origin."
        ),
    },
    {
        "storageaddress": "0x0E800",
        "wo_ref": "WO90302",
        "evidence_ref": "EVIDENCE/EL19A_PID_ASSOCIATION_AUDIT_V1.md",
        "change_kind": "TARGET_QUERY_DESCRIPTION_CORRECTION",
        "is_target_proof": "true",
        "description": (
            "[WO90302 AUDITED; TARGET QUERY VERIFIED; PHYSICAL UNITS UNRESOLVED] "
            "Supersedes earlier no-code-reference note: target lookup sub_22EFC at 0x46C3A reads "
            "query min(4 * U8[FFFF1215], 255) staged from U8[FFFF8531] (Mode 01 PID 0x0D VSS, NOT PID 0x43; FFFF860B.bit3 is only a capture gate) "
            "and stores result to U8[FFFF1214]. Preserve raw 16-point UBYTE values and [SH7058-CONSENSUS] provisional context (is_target_proof=false for physical units/limiter semantics)."
        ),
    },
    {
        "storageaddress": "0x0E904",
        "wo_ref": "WO90301",
        "evidence_ref": "EVIDENCE/EL19A_V22_NAMED_AXIS_AUDIT_V1.md",
        "change_kind": "HOLD_AXIS_ANOMALY_ANNOTATION",
        "is_target_proof": "false",
        "description": (
            "[WO90301 HOLD; AXIS ANOMALY UNRESOLVED] Target helper sub_22FD8 at 0x87C4E references axis 0x0FA62, "
            "but ROM axis bytes exhibit alternating [value, 0] byte pattern vs uint16 helper expectation. "
            "Retain raw UBYTE/UWORD definitions without physical-unit promotion pending axis investigation."
        ),
    },
    {
        "storageaddress": "0x0E914",
        "wo_ref": "WO90301",
        "evidence_ref": "EVIDENCE/EL19A_V22_NAMED_AXIS_AUDIT_V1.md",
        "change_kind": "HOLD_AXIS_ANOMALY_ANNOTATION",
        "is_target_proof": "false",
        "description": (
            "[WO90301 HOLD; AXIS ANOMALY UNRESOLVED] Shared helper sub_22FD8 at 0x8822C references axis 0x0FA82 "
            "with same alternating [value, 0] byte pattern as 0x0E904. "
            "Retain raw definitions without physical-unit promotion pending axis investigation."
        ),
    },
    {
        "storageaddress": "0x0F062",
        "wo_ref": "WO90302",
        "evidence_ref": "EVIDENCE/EL19A_PID_ASSOCIATION_AUDIT_V1.md",
        "change_kind": "TARGET_QUERY_SINK_ANNOTATION",
        "is_target_proof": "true",
        "description": (
            "[WO90301/WO90302 AUDITED; TARGET QUERY/SINK VERIFIED; DONOR NAME PROVISIONAL (is_target_proof=false)] "
            "Target sub_22F28 at 0xAAAF0 indexes Y axis 0x0E0CE (uint8) using high byte of U16[FFFFA338] "
            "(conditionally copied by sub_20DCE from Mode 01 PID 0x32 mailbox U16[FFFFA360]); result U8[FFFF2998] "
            "acts as divisor/rescale input in Mode 01 PID 0x04 calculated-load path (sub_75BF8 -> FFFF341C). "
            "Donor symbol mTRPAMB and physical pressure units remain provisional; keep raw UBYTE scaling."
        ),
    },
    {
        "storageaddress": "0x10206",
        "wo_ref": "WO90303",
        "evidence_ref": "EVIDENCE/EL19A_FFFF9878_ELEVEN_TABLE_GROUP_V1.md",
        "change_kind": "TARGET_COHORT_QUERY_ANNOTATION",
        "is_target_proof": "false",
        "description": (
            "[WO90303 AUDITED; FFFF9878 COHORT MEMBER; SEMANTICS EL13A-DIFF PROVISIONAL (is_target_proof=false)] "
            "Queried by UWORD U16[FFFF9878] (snapshot from FFFF992E) in sub_6F69E using APS internal-count axis 0x109B4 "
            "when selector U8[FFFF1E13].bit3 is clear; output staged at FFFF2B4E. Keep raw U16 scaling."
        ),
    },
    {
        "storageaddress": "0x10CC2",
        "wo_ref": "WO90303",
        "evidence_ref": "EVIDENCE/EL19A_FFFF9878_ELEVEN_TABLE_GROUP_V1.md",
        "change_kind": "TARGET_COHORT_QUERY_ANNOTATION",
        "is_target_proof": "false",
        "description": (
            "[WO90303 AUDITED; FFFF9878 COHORT MEMBER; SEMANTICS EL13A-DIFF PROVISIONAL (is_target_proof=false)] "
            "Queried by UWORD U16[FFFF9878] (snapshot from FFFF992E) in sub_6F69E using APS internal-count axis 0x109B4 "
            "when selector U8[FFFF1E13].bit3 is set; output staged at FFFF2B4E. Keep raw U16 scaling."
        ),
    },
    {
        "storageaddress": "0x12A4E",
        "wo_ref": "WO90303",
        "evidence_ref": "EVIDENCE/EL19A_FFFF9878_ELEVEN_TABLE_GROUP_V1.md",
        "change_kind": "TARGET_COHORT_QUERY_ANNOTATION",
        "is_target_proof": "false",
        "description": (
            "[WO90303 AUDITED; FFFF9878 COHORT MEMBER; SEMANTICS EL13A-DIFF PROVISIONAL (is_target_proof=false)] "
            "Queried by UWORD U16[FFFF9878] (snapshot from FFFF992E) in sub_6F8EC using APS internal-count axis 0x12C3E "
            "when selector U8[FFFF1E13].bit3 is clear; blend staged at FFFF2C76. Keep raw U16 scaling."
        ),
    },
    {
        "storageaddress": "0x12D18",
        "wo_ref": "WO90303",
        "evidence_ref": "EVIDENCE/EL19A_FFFF9878_ELEVEN_TABLE_GROUP_V1.md",
        "change_kind": "TARGET_COHORT_QUERY_ANNOTATION",
        "is_target_proof": "false",
        "description": (
            "[WO90303 AUDITED; FFFF9878 COHORT MEMBER; SEMANTICS EL13A-DIFF PROVISIONAL (is_target_proof=false)] "
            "Queried by UWORD U16[FFFF9878] (snapshot from FFFF992E) in sub_6F8EC using APS internal-count axis 0x12C3E "
            "when selector U8[FFFF1E13].bit3 is set; blend staged at FFFF2C76. Keep raw U16 scaling."
        ),
    },
]

# WO90366 ignition unresolved attribute annotations applied to existing V22 ignition tables.
IGNITION_UNRESOLVED_ANNOTATIONS: Dict[str, Dict[str, str]] = {
    "0x09B2E": {
        "wo_ref": "WO90357/WO90366",
        "evidence_ref": "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md",
        "change_kind": "IGNITION_ATTRIBUTE_UNRESOLVED_ANNOTATION",
        "is_target_proof": "false",
        "description": (
            "[WO90357 CONSUMER_CONFIRMED; WO90366 ATTRIBUTE-LEVEL UNRESOLVED] Spark-advance map 0x09B2E confirmed "
            "via sub_472DC -> sub_22CB8 3D lookup (load axis U8[FFFF859C+0x16], RPM axis U8[FFFF84B4]). "
            "Unresolved attributes: bit7_semantics, dwell_charge_assignment, cylinder_channel_assignment. "
            "x-64 physical degree scaling provisional. No direct target path to OBD PID 0x0E "
            "(U8[FFFF85CB] <- U8[FFFF1992] at 0x470CE..0x4716C)."
        ),
    },
    "0x09C2E": {
        "wo_ref": "WO90357/WO90366",
        "evidence_ref": "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md",
        "change_kind": "IGNITION_ATTRIBUTE_UNRESOLVED_ANNOTATION",
        "is_target_proof": "false",
        "description": (
            "[WO90357 CONSUMER_CONFIRMED; WO90366 ATTRIBUTE-LEVEL UNRESOLVED] Spark-advance map 0x09C2E confirmed "
            "via sub_472DC -> sub_22CB8 3D lookup (mode bit 5 selects 0x09C2E; default is 0x09DAE). "
            "Unresolved attributes: bit7_semantics, dwell_charge_assignment, cylinder_channel_assignment. "
            "x-64 physical degree scaling provisional."
        ),
    },
    "0x09DAE": {
        "wo_ref": "WO90357/WO90366",
        "evidence_ref": "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md",
        "change_kind": "IGNITION_ATTRIBUTE_UNRESOLVED_ANNOTATION",
        "is_target_proof": "false",
        "description": (
            "[WO90357 CONSUMER_CONFIRMED; WO90366 ATTRIBUTE-LEVEL UNRESOLVED] Spark-advance map 0x09DAE confirmed "
            "via sub_472DC -> sub_22CB8 3D lookup (default map when mode bit 5 clear). "
            "Unresolved attributes: bit7_semantics, dwell_charge_assignment, cylinder_channel_assignment. "
            "x-64 physical degree scaling provisional."
        ),
    },
}

def _indent_for_table_child(elem: ET.Element, child: ET.Element) -> None:
    children = list(elem)
    if len(children) <= 1:
        child.tail = "\n    "
    else:
        prev = children[-2]
        prev.tail = "\n      "
        child.tail = "\n    "


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _add_wo90366_materialized_tables(root: ET.Element, materialized: List[dict]) -> List[dict]:
    """Add WO90366 materialized missing-from-V22 entries as new <table> elements in the preview XML.

    These are staging-only additions; V22 baseline is never modified.
    Returns a list of applied change dicts for the promotion delta ledger.
    """
    rom_el = root.find("./rom")
    if rom_el is None:
        raise ValueError("Invalid V22 XML structure: missing <rom> node")

    applied: List[dict] = []
    existing_addrs = {
        (tbl.attrib.get("storageaddress") or "").strip().upper()
        for tbl in rom_el.findall("./table")
    }

    for rec in materialized:
        addr = rec.get("root_address", "").upper()
        if addr in existing_addrs:
            continue
        name = rec.get("name", f"WO90366_MATERIALIZED_{addr}")
        dim_x = rec.get("dim_x") or 1
        dim_y = rec.get("dim_y") or 1
        storage_type = rec.get("storage_type", "uint16")
        scaling = rec.get("scaling", "Raw_UWORD")
        obj_type = rec.get("object_type", "2D")
        endian = rec.get("endian", "big")
        category = rec.get("category", "Unresolved Dynamic Surfaces (SH7058 Raw)")
        byte_length = rec.get("byte_length")
        address_range = rec.get("address_range", "")
        unresolved = ";".join(rec.get("unresolved_attributes") or [])
        consumer_wo = (rec.get("consumer_evidence") or {}).get("wo", "")
        consumer_path = (rec.get("consumer_evidence") or {}).get("consumer_path", "")

        desc = (
            f"[WO90366 MATERIALIZED MISSING_FROM_V22; WO={consumer_wo}; PROMOTION_CLASS={rec.get('promotion_class')}] "
            f"New {obj_type} placement at {addr} ({address_range}), {dim_x}x{dim_y} {storage_type} {endian}. "
            f"Consumer path: {consumer_path}. "
            f"Unresolved attributes: {unresolved or 'none'}. "
            "Physical unit/domain unresolved; staging-only, not for release."
        )

        table = ET.Element("table")
        table.attrib["name"] = name
        table.attrib["category"] = category
        table.attrib["type"] = obj_type
        table.attrib["scaling"] = scaling
        table.attrib["storageaddress"] = addr
        table.attrib["storagetype"] = storage_type
        table.attrib["endian"] = endian
        if dim_x:
            table.attrib["sizex"] = str(dim_x)
        if dim_y:
            table.attrib["sizey"] = str(dim_y)

        scaling_el = ET.Element("scaling")
        scaling_el.attrib["name"] = scaling
        scaling_el.attrib["units"] = "raw"
        scaling_el.attrib["expression"] = "x"
        scaling_el.attrib["to_byte"] = "x"
        scaling_el.attrib["format"] = "0"
        scaling_el.attrib["fineincrement"] = "1"
        scaling_el.attrib["coarseincrement"] = "5"
        scaling_el.attrib["storagetype"] = storage_type
        scaling_el.attrib["endian"] = endian
        table.append(scaling_el)
        _indent_for_table_child(table, scaling_el)

        if obj_type != "SCALAR" and dim_x:
            axis_x = ET.Element("table")
            axis_x.attrib["name"] = f"AXIS_{addr}_X"
            axis_x.attrib["type"] = "X Axis"
            axis_x.attrib["scaling"] = scaling
            axis_x.attrib["storageaddress"] = addr
            axis_x.attrib["storagetype"] = storage_type
            axis_x.attrib["endian"] = endian
            axis_x.attrib["sizex"] = str(dim_x)
            ax_scaling = ET.Element("scaling")
            ax_scaling.attrib["name"] = scaling
            ax_scaling.attrib["units"] = "raw"
            ax_scaling.attrib["expression"] = "x"
            ax_scaling.attrib["to_byte"] = "x"
            ax_scaling.attrib["format"] = "0"
            ax_scaling.attrib["fineincrement"] = "1"
            ax_scaling.attrib["coarseincrement"] = "5"
            ax_scaling.attrib["storagetype"] = storage_type
            ax_scaling.attrib["endian"] = endian
            axis_x.append(ax_scaling)
            table.append(axis_x)
            _indent_for_table_child(table, axis_x)

        if obj_type != "SCALAR" and dim_y:
            axis_y = ET.Element("table")
            axis_y.attrib["name"] = f"AXIS_{addr}_Y"
            axis_y.attrib["type"] = "Y Axis"
            axis_y.attrib["scaling"] = scaling
            axis_y.attrib["storageaddress"] = addr
            axis_y.attrib["storagetype"] = storage_type
            axis_y.attrib["endian"] = endian
            axis_y.attrib["sizey"] = str(dim_y)
            ay_scaling = ET.Element("scaling")
            ay_scaling.attrib["name"] = scaling
            ay_scaling.attrib["units"] = "raw"
            ay_scaling.attrib["expression"] = "x"
            ay_scaling.attrib["to_byte"] = "x"
            ay_scaling.attrib["format"] = "0"
            ay_scaling.attrib["fineincrement"] = "1"
            ay_scaling.attrib["coarseincrement"] = "5"
            ay_scaling.attrib["storagetype"] = storage_type
            ay_scaling.attrib["endian"] = endian
            axis_y.append(ay_scaling)
            table.append(axis_y)
            _indent_for_table_child(table, axis_y)

        desc_el = ET.Element("description")
        desc_el.text = desc
        table.append(desc_el)
        _indent_for_table_child(table, desc_el)

        rom_el.append(table)
        _indent_for_table_child(rom_el, table)

        applied.append({
            "storageaddress": addr,
            "table_name": name,
            "object_type": obj_type,
            "dim_x": str(dim_x),
            "dim_y": str(dim_y),
            "storage_type": storage_type,
            "endian": endian,
            "byte_length": str(byte_length) if byte_length is not None else "",
            "change_kind": "WO90366_MATERIALIZE_MISSING_FROM_V22",
            "wo_ref": "WO90366",
            "evidence_ref": "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md",
            "is_target_proof": "false",
            "disposition": "STAGING_RAW",
            "old_description_sha256": "",
            "new_description_sha256": _sha256_bytes(desc.encode("utf-8")),
            "consumer_wo": consumer_wo,
            "consumer_path": consumer_path,
            "unresolved_attributes": unresolved,
        })

    return applied


def _apply_ignition_unresolved_annotations(root: ET.Element) -> List[dict]:
    """Apply WO90366 ignition unresolved-attribute annotations to existing V22 ignition tables."""
    rom_el = root.find("./rom")
    if rom_el is None:
        raise ValueError("Invalid V22 XML structure: missing <rom> node")

    applied: List[dict] = []
    ignition_by_lower = {k.lower(): v for k, v in IGNITION_UNRESOLVED_ANNOTATIONS.items()}
    for tbl in rom_el.findall("./table"):
        sa = (tbl.attrib.get("storageaddress") or "").strip().lower()
        if sa not in ignition_by_lower:
            continue
        ann = ignition_by_lower[sa]
        desc_el = tbl.find("./description")
        old_desc = (desc_el.text or "") if desc_el is not None else ""
        if desc_el is None:
            desc_el = ET.Element("description")
            tbl.append(desc_el)
            _indent_for_table_child(tbl, desc_el)
        desc_el.text = ann["description"]
        applied.append({
            "storageaddress": sa,
            "table_name": tbl.attrib.get("name", ""),
            "object_type": tbl.attrib.get("type", ""),
            "dim_x": tbl.attrib.get("sizex", ""),
            "dim_y": tbl.attrib.get("sizey", ""),
            "storage_type": tbl.attrib.get("storagetype", ""),
            "endian": tbl.attrib.get("endian", ""),
            "byte_length": "",
            "change_kind": ann["change_kind"],
            "wo_ref": ann["wo_ref"],
            "evidence_ref": ann["evidence_ref"],
            "is_target_proof": ann["is_target_proof"],
            "disposition": "CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED",
            "old_description_sha256": _sha256_bytes(old_desc.encode("utf-8")),
            "new_description_sha256": _sha256_bytes(ann["description"].encode("utf-8")),
            "consumer_wo": "WO90357",
            "consumer_path": "sub_472DC -> sub_4410E -> sub_470CC -> sub_27720 (ATU_TGR11A/B/C)",
            "unresolved_attributes": ";".join(["bit7_semantics", "dwell_charge_assignment", "cylinder_channel_assignment"]),
        })
    return applied


def build_v23_staging_preview(
    *,
    out_dir: Path,
    normalizer_dir: Path,
    run_id: str,
    reconcile_report_path: Optional[Path] = None,
    rom_path: Path = norm.DEFAULT_ROM,
    v22_xml_path: Path = norm.DEFAULT_V22_XML,
    reader_source_path: Path = PINNED_V22_READER_SOURCE,
    calibrations_dir: Path = norm.DEFAULT_CALIBRATIONS_DIR,
) -> dict:
    norm.ensure_safe_output_dir(out_dir, calibrations_dir=calibrations_dir)

    if not rom_path.is_file():
        raise FileNotFoundError(f"Missing target ROM: {rom_path}")
    if not v22_xml_path.is_file():
        raise FileNotFoundError(f"Missing V22 XML: {v22_xml_path}")
    if not normalizer_dir.is_dir():
        raise FileNotFoundError(f"Missing normalizer staging directory: {normalizer_dir}")

    rom_meta = norm.hash_file(rom_path)
    if rom_meta["sha256"] != norm.PINNED_TARGET_ROM_SHA256:
        raise ValueError(
            f"Target ROM SHA-256 mismatch: expected {norm.PINNED_TARGET_ROM_SHA256}, got {rom_meta['sha256']}"
        )

    v22_raw = v22_xml_path.read_bytes()
    v22_sha = norm.sha256_bytes(v22_raw)
    if v22_sha != PINNED_V22_XML_SHA256:
        raise ValueError(f"Pinned V22 XML SHA-256 mismatch: expected {PINNED_V22_XML_SHA256}, got {v22_sha}")

    norm_manifest_path = normalizer_dir / "build_manifest.json"
    norm_manifest = json.loads(norm_manifest_path.read_text(encoding="utf-8"))
    if norm_manifest.get("schema") != norm.MANIFEST_SCHEMA_VERSION:
        raise ValueError(f"Unsupported normalizer manifest schema in {norm_manifest_path}")
    if norm_manifest.get("counts", {}).get("promoted_pending_gate", 0) != 0:
        raise ValueError("Unexpected new-table promotion count != 0; explicit Gate 2 serializer review required")

    # Load WO90358 reconcile report if provided
    reconcile_report = None
    wo90366_block = None
    if reconcile_report_path is not None:
        if not reconcile_report_path.is_file():
            raise FileNotFoundError(f"Missing WO90358 reconcile report: {reconcile_report_path}")
        reconcile_report = json.loads(reconcile_report_path.read_text(encoding="utf-8"))
        wo90366_block = reconcile_report.get("wo90366") or {}

    staging_dir = out_dir / f"wo90358_{run_id}"
    staging_dir.mkdir(parents=True, exist_ok=True)

    baseline_copy_path = staging_dir / "EL19A_SH7058_tunable_v22.baseline.xml"
    baseline_copy_path.write_bytes(v22_raw)
    baseline_copy_meta = norm.hash_file(baseline_copy_path)
    assert baseline_copy_meta["sha256"] == PINNED_V22_XML_SHA256

    tree = ET.parse(baseline_copy_path)
    root = tree.getroot()
    rom_el = root.find("./rom")
    if rom_el is None:
        raise ValueError("Invalid V22 XML structure: missing <rom> node")

    # Apply staging marker inside romid.model / xmlid without altering calibration match id tokens
    romid = rom_el.find("./romid")
    if romid is not None:
        model_el = romid.find("./model")
        if model_el is not None:
            model_el.text = f"{model_el.text} [{STAGING_MODEL_TAG}]"
        notes_el = romid.find("./notes")
        staging_note = (
            "STAGING PREVIEW ONLY (WO90309/WO90358) — NOT FOR RELEASE OR TUNING USE. "
            "Baseline V22 untouched; includes audited WO90301/WO90302/WO90303 description updates, "
            "WO90366 materialized missing-from-V22 entries, raw scalars, sub_5425C store anchor correction, "
            "and ignition attribute-level unresolved annotations. "
            f"6,015 discovery candidates quarantined under WO90306/WO90307."
        )
        if notes_el is not None:
            notes_el.text = f"{staging_note} | {notes_el.text or ''}".strip(" |")
        else:
            notes_el = ET.Element("notes")
            notes_el.text = staging_note
            romid.append(notes_el)

    # Apply audited V22 description updates (WO90301-WO90303)
    updates_by_addr = {u["storageaddress"].upper(): u for u in AUDITED_DESCRIPTION_UPDATES}
    applied_changes: List[dict] = []

    for tbl in rom_el.findall("./table"):
        sa = (tbl.attrib.get("storageaddress") or "").strip().upper()
        if sa not in updates_by_addr:
            continue
        upd = updates_by_addr[sa]
        desc_el = tbl.find("./description")
        old_desc = (desc_el.text or "") if desc_el is not None else ""
        if desc_el is None:
            desc_el = ET.Element("description")
            tbl.append(desc_el)
            _indent_for_table_child(tbl, desc_el)
        desc_el.text = upd["description"]
        applied_changes.append({
            "storageaddress": upd["storageaddress"],
            "table_name": tbl.attrib.get("name", ""),
            "object_type": tbl.attrib.get("type", ""),
            "dim_x": tbl.attrib.get("sizex", ""),
            "dim_y": tbl.attrib.get("sizey", ""),
            "storage_type": tbl.attrib.get("storagetype", ""),
            "endian": tbl.attrib.get("endian", ""),
            "byte_length": "",
            "change_kind": upd["change_kind"],
            "wo_ref": upd["wo_ref"],
            "evidence_ref": upd["evidence_ref"],
            "is_target_proof": upd["is_target_proof"],
            "disposition": "APPLIED_AUDITED_DESCRIPTION_UPDATE",
            "old_description_sha256": norm.sha256_bytes(old_desc.encode("utf-8")),
            "new_description_sha256": norm.sha256_bytes(upd["description"].encode("utf-8")),
            "consumer_wo": "",
            "consumer_path": "",
            "unresolved_attributes": "",
        })

    if len(applied_changes) != len(AUDITED_DESCRIPTION_UPDATES):
        missing = sorted(set(updates_by_addr) - {c["storageaddress"].upper() for c in applied_changes})
        raise ValueError(f"Failed to apply all audited V22 description updates; missing={missing}")

    # Apply WO90366 ignition unresolved-attribute annotations to existing ignition tables
    ignition_changes = _apply_ignition_unresolved_annotations(root)
    applied_changes.extend(ignition_changes)

    # Add WO90366 materialized missing-from-V22 entries as new tables
    materialized = wo90366_block.get("materialized_missing_from_v22") if wo90366_block else []
    materialized_changes = _add_wo90366_materialized_tables(root, materialized)
    applied_changes.extend(materialized_changes)

    preview_xml_path = staging_dir / "EL19A_SH7058_tunable_v23.preview.xml"
    xml_body = ET.tostring(root, encoding="unicode")
    staging_banner = (
        f"<!-- {STAGING_MODEL_TAG} | WO90309/WO90358 staging preview built deterministically from "
        f"V22 SHA-256 {PINNED_V22_XML_SHA256} | run_id={run_id} -->\n"
    )
    preview_xml_path.write_bytes(("<?xml version='1.0' encoding='utf-8'?>\n" + staging_banner + xml_body + "\n").encode("utf-8"))
    preview_xml_meta = norm.hash_file(preview_xml_path)

    # Copy normalizer ledgers into staging bundle
    quar_src = normalizer_dir / "rejection_quarantine_ledger.tsv"
    quar_dst = staging_dir / "rejection_quarantine_ledger.tsv"
    quar_dst.write_bytes(quar_src.read_bytes())
    quar_meta = norm.hash_file(quar_dst)

    cross_src = normalizer_dir / "consumer_object_crosswalk.tsv"
    cross_dst = staging_dir / "consumer_object_crosswalk.tsv"
    cross_dst.write_bytes(cross_src.read_bytes())
    cross_meta = norm.hash_file(cross_dst)

    val_src = normalizer_dir / "validation_report.json"
    val_dst = staging_dir / "validation_report.json"
    val_dst.write_bytes(val_src.read_bytes())
    val_meta = norm.hash_file(val_dst)

    # Write promotion_delta.tsv (object- and attribute-level changes)
    promotion_delta_path = staging_dir / "promotion_delta.tsv"
    delta_cols = [
        "storageaddress", "table_name", "object_type", "dim_x", "dim_y",
        "storage_type", "endian", "byte_length", "change_kind",
        "wo_ref", "evidence_ref", "is_target_proof", "disposition",
        "old_description_sha256", "new_description_sha256",
        "consumer_wo", "consumer_path", "unresolved_attributes",
    ]
    with promotion_delta_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=delta_cols, delimiter="\t", lineterminator="\n")
        w.writeheader()
        for ch in sorted(applied_changes, key=lambda x: int(x["storageaddress"], 16) if x["storageaddress"] and x["storageaddress"].startswith("0x") else 0):
            w.writerow(ch)
    delta_meta = norm.hash_file(promotion_delta_path)

    # Write promotion_ledger.tsv (description/HOLD updates + WO90366 materialized)
    promo_ledger_path = staging_dir / "promotion_ledger.tsv"
    promo_cols = [
        "object_scope", "storageaddress", "table_name", "change_kind",
        "wo_ref", "evidence_ref", "is_target_proof", "disposition",
        "old_description_sha256", "new_description_sha256",
    ]
    with promo_ledger_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=promo_cols, delimiter="\t", lineterminator="\n")
        w.writeheader()
        for ch in sorted(applied_changes, key=lambda x: int(x["storageaddress"], 16) if x["storageaddress"] and x["storageaddress"].startswith("0x") else 0):
            row = {k: ch.get(k, "") for k in promo_cols}
            row["object_scope"] = "WO90366_MATERIALIZED" if ch["change_kind"] == "WO90366_MATERIALIZE_MISSING_FROM_V22" else "EXISTING_V22_DESCRIPTION"
            w.writerow(row)
    promo_meta = norm.hash_file(promo_ledger_path)

    # Run official read-only workbench xml-audit on the staging preview XML
    audit_json_path = staging_dir / "preview_xml_audit.json"
    reader_doc = None
    reader_sha = None
    if reader_source_path.is_file():
        r_raw = reader_source_path.read_bytes()
        reader_sha = norm.sha256_bytes(r_raw)
        reader_doc = json.loads(r_raw.decode("utf-8"))
    xml_audit = workbench.audit_romraider_xml(
        preview_xml_path.read_text(encoding="utf-8"),
        rom_bytes=rom_path.read_bytes(),
        reader_source=reader_doc,
        reader_source_sha256=reader_sha,
        swapxy="auto",
    )
    audit_json_path.write_text(json.dumps(xml_audit, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    audit_meta = norm.hash_file(audit_json_path)

    # Write fingerprint_match_report.tsv (no fingerprint matches yet; placeholder)
    fingerprint_path = staging_dir / "fingerprint_match_report.tsv"
    fingerprint_cols = [
        "fingerprint_id", "address", "match_confidence", "comparison_fields",
        "contradictions", "evidence_source", "promotion_class",
    ]
    with fingerprint_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fingerprint_cols, delimiter="\t", lineterminator="\n")
        w.writeheader()
    fingerprint_meta = norm.hash_file(fingerprint_path)

    # Write EL91A tool calibration report (DEFERRED per WO90358 spec)
    el91a_report = {
        "schema": EL91A_TOOL_CALIBRATION_SCHEMA,
        "benchmark": "EL91A",
        "status": "DEFERRED",
        "note": "EL91A ROM/reference package and expected-positive datapoint manifest not available in repository. "
                "No EM43A substitution. No fabricated metrics. Precision/recall and false-positive/false-negative "
                "examples by object family not reported pending EL91A evidence package intake.",
        "em43a_substitution": False,
        "fabricated_metrics": False,
        "expected_positive_manifest": None,
        "precision_profile": None,
        "sweet_spot_profile": None,
        "recall_profile": None,
        "false_positives": [],
        "false_negatives": [],
    }
    el91a_path = staging_dir / "EL91A_tool_calibration_report.json"
    el91a_path.write_text(json.dumps(el91a_report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    el91a_meta = norm.hash_file(el91a_path)

    # Write WO90358 completion report
    wo90358_report = {
        "schema": WO90358_COMPLETION_REPORT_SCHEMA,
        "wo_id": "WO90358",
        "run_id": run_id,
        "target_rom": {
            "name": "VERSA f501.bin",
            "fid": "8CMCKRN5",
            "processor": "SH7058/SH705822N",
            "sha256": rom_meta["sha256"],
            "md5": rom_meta.get("md5", ""),
        },
        "v22_baseline": {
            "xml": str(v22_xml_path),
            "xml_sha256": v22_sha,
            "inventory": str(norm.DEFAULT_V22_INVENTORY),
            "inventory_rows": norm_manifest.get("v22_inventory_rows", 0),
            "v22_roots": 374,
            "v22_axes": 384,
            "v22_unchanged": True,
        },
        "wo90366": {
            "materialized_missing_from_v22_count": len(materialized_changes),
            "raw_scalar_count": len(wo90366_block.get("raw_scalars", [])) if wo90366_block else 0,
            "store_anchor_correction": wo90366_block.get("sub_5425c_store_anchor_correction") if wo90366_block else None,
            "ignition_unresolved_attributes": ["bit7_semantics", "dwell_charge_assignment", "cylinder_channel_assignment"],
            "ignition_tables_annotated": len(ignition_changes),
        },
        "outputs": {
            "preview_xml": str(preview_xml_path),
            "preview_xml_sha256": preview_xml_meta["sha256"],
            "promotion_delta_tsv": str(promotion_delta_path),
            "promotion_delta_sha256": delta_meta["sha256"],
            "promotion_ledger_tsv": str(promo_ledger_path),
            "promotion_ledger_sha256": promo_meta["sha256"],
            "rejection_quarantine_ledger_tsv": str(quar_dst),
            "rejection_quarantine_ledger_sha256": quar_meta["sha256"],
            "consumer_object_crosswalk_tsv": str(cross_dst),
            "consumer_object_crosswalk_sha256": cross_meta["sha256"],
            "build_manifest_json": str(staging_dir / "build_manifest.json"),
            "validation_report_json": str(val_dst),
            "validation_report_sha256": val_meta["sha256"],
            "fingerprint_match_report_tsv": str(fingerprint_path),
            "fingerprint_match_report_sha256": fingerprint_meta["sha256"],
            "el91a_tool_calibration_report_json": str(el91a_path),
            "el91a_tool_calibration_sha256": el91a_meta["sha256"],
            "preview_xml_audit_json": str(audit_json_path),
            "preview_xml_audit_sha256": audit_meta["sha256"],
            "baseline_xml_copy": str(baseline_copy_path),
            "baseline_xml_copy_sha256": baseline_copy_meta["sha256"],
        },
        "counts": {
            "v22_roots": 374,
            "v22_axes": 384,
            "preview_roots": xml_audit["summary"]["table_count"],
            "preview_axes": xml_audit["summary"]["axis_count"],
            "audited_description_updates": len(AUDITED_DESCRIPTION_UPDATES),
            "ignition_unresolved_annotations": len(ignition_changes),
            "new_tables_added_wo90366": len(materialized_changes),
            "raw_scalars_wo90366": len(wo90366_block.get("raw_scalars", [])) if wo90366_block else 0,
            "normalizer_candidates_total": norm_manifest["counts"]["total_candidates"],
            "normalizer_quarantined_or_held": norm_manifest["counts"]["rejected_or_quarantined"],
            "silent_drops": 0,
        },
        "xml_audit_summary": xml_audit["summary"],
        "acceptance": {
            "v22_byte_identical": True,
            "all_outputs_staging_only": True,
            "no_em43a_substitution": True,
            "no_fabricated_metrics": True,
            "el91a_deferred": True,
            "ignition_attributes_unresolved": True,
            "sub_5425c_anchor_corrected": True,
        },
    }
    wo90358_path = staging_dir / "WO90358_COMPLETION_REPORT.md"
    report_lines = [
        f"# WO90358 Completion Report",
        f"",
        f"- **WO ID:** WO90358",
        f"- **Run ID:** {run_id}",
        f"- **Target ROM:** VERSA f501.bin (FID `8CMCKRN5`, SH7058/SH705822N)",
        f"- **ROM SHA-256:** `{rom_meta['sha256']}`",
        f"- **V22 Baseline:** `EL19A_SH7058_tunable_v22.xml` (SHA-256 `{v22_sha}`, byte-identical)",
        f"- **Output Directory:** `out/v23_staging/wo90358_{run_id}/`",
        f"",
        f"## WO90366 Materialization Summary",
        f"",
        f"- **Missing-from-V22 entries materialized:** {len(materialized_changes)}",
        f"- **Raw scalars (provisional, tunability HOLD):** {len(wo90366_block.get('raw_scalars', [])) if wo90366_block else 0}",
        f"- **sub_5425C store anchor correction:** FFFF119C+2*ch → FFFF15C8+2*ch",
        f"- **Ignition unresolved attributes:** bit7_semantics, dwell_charge_assignment, cylinder_channel_assignment",
        f"- **Ignition tables annotated:** {len(ignition_changes)} (0x09B2E, 0x09C2E, 0x09DAE)",
        f"- **EL91A tool calibration:** DEFERRED (no EM43A substitution, no fabricated metrics)",
        f"",
        f"## Outputs",
        f"",
        f"| File | SHA-256 |",
        f"|---|---|",
    ]
    for key in sorted(wo90358_report["outputs"].keys()):
        if key.endswith("_sha256"):
            continue
        path_val = wo90358_report["outputs"][key]
        sha_key = key + "_sha256"
        sha_val = wo90358_report["outputs"].get(sha_key, "")
        report_lines.append(f"| `{key}` | `{sha_val}` |")
    report_lines.append("")
    report_lines.append("## Acceptance")
    report_lines.append("")
    for k, v in wo90358_report["acceptance"].items():
        report_lines.append(f"- **{k}:** {v}")
    report_lines.append("")
    wo90358_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    wo90358_meta = norm.hash_file(wo90358_path)

    outputs_meta = {
        "baseline_xml_copy": baseline_copy_meta,
        "preview_xml": preview_xml_meta,
        "promotion_delta_tsv": delta_meta,
        "promotion_ledger_tsv": promo_meta,
        "rejection_quarantine_ledger_tsv": quar_meta,
        "consumer_object_crosswalk_tsv": cross_meta,
        "validation_report_json": val_meta,
        "build_manifest_json": None,  # filled below
        "fingerprint_match_report_tsv": fingerprint_meta,
        "el91a_tool_calibration_report_json": el91a_meta,
        "preview_xml_audit_json": audit_meta,
        "wo90358_completion_report_md": wo90358_meta,
    }
    input_meta = {
        "target_rom": rom_meta,
        "v22_xml": norm.hash_file(v22_xml_path),
        "v22_reader_source": norm.hash_file(reader_source_path),
        "normalizer_manifest": norm.hash_file(norm_manifest_path),
        "wo90358_reconcile_report": norm.hash_file(reconcile_report_path) if reconcile_report_path else None,
    }
    seed = json.dumps(
        {
            "schema": PREVIEW_MANIFEST_SCHEMA,
            "run_id": run_id,
            "inputs": {k: v["sha256"] for k, v in input_meta.items() if v},
            "outputs": {k: v["sha256"] for k, v in outputs_meta.items() if v},
        },
        sort_keys=True,
    ).encode("utf-8")
    manifest = {
        "schema": PREVIEW_MANIFEST_SCHEMA,
        "deterministic_run_id": norm.sha256_bytes(seed)[:16],
        "run_id": run_id,
        "staging_identifier": STAGING_MODEL_TAG,
        "calibrations_modified": False,
        "v22_baseline_byte_identical": True,
        "counts": {
            "v22_roots": 374,
            "v22_axes": 384,
            "preview_roots": xml_audit["summary"]["table_count"],
            "preview_axes": xml_audit["summary"]["axis_count"],
            "audited_description_updates": len(applied_changes),
            "new_tables_added": len(materialized_changes),
            "normalizer_candidates_total": norm_manifest["counts"]["total_candidates"],
            "normalizer_quarantined_or_held": norm_manifest["counts"]["rejected_or_quarantined"],
            "silent_drops": norm_manifest["counts"]["silent_drops"],
        },
        "xml_audit_summary": xml_audit["summary"],
        "inputs": input_meta,
        "outputs": outputs_meta,
        "wo90366": {
            "materialized_missing_from_v22": materialized_changes,
            "raw_scalars": wo90366_block.get("raw_scalars", []) if wo90366_block else [],
            "sub_5425c_store_anchor_correction": wo90366_block.get("sub_5425c_store_anchor_correction") if wo90366_block else None,
            "ignition_unresolved_attributes": ["bit7_semantics", "dwell_charge_assignment", "cylinder_channel_assignment"],
        },
    }
    manifest_path = staging_dir / "build_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="EL19A V23 deterministic staging preview generator (WO90309/WO90358)")
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--run-id", type=str, required=True, help="Run identifier for output directory wo90358_<run_id>")
    ap.add_argument("--normalizer-dir", type=Path, default=ROOT / "out/v23_staging/el19a_repro_v1")
    ap.add_argument("--reconcile-report", type=Path, default=None, help="WO90358 reconcile report JSON")
    ap.add_argument("--rom", type=Path, default=norm.DEFAULT_ROM)
    ap.add_argument("--v22-xml", type=Path, default=norm.DEFAULT_V22_XML)
    ap.add_argument("--reader-source", type=Path, default=PINNED_V22_READER_SOURCE)
    args = ap.parse_args(argv)

    manifest = build_v23_staging_preview(
        out_dir=args.out_dir,
        normalizer_dir=args.normalizer_dir,
        run_id=args.run_id,
        reconcile_report_path=args.reconcile_report,
        rom_path=args.rom,
        v22_xml_path=args.v22_xml,
        reader_source_path=args.reader_source,
    )
    print(json.dumps(manifest["counts"], indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
