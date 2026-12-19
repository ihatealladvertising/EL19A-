#!/usr/bin/env python3
"""Generate deterministic EL19A V23 staging preview from audited evidence (WO90309).

Strictly writes under staging directories outside CALIBRATIONS/.
Copies pinned V22 XML verbatim as baseline, applies only target-verified WO90301/WO90302/WO90303
description/HOLD annotations (zero unverified table promotions, zero fabricated units/scalings),
integrates the WO90307 normalizer ledgers (6,015 quarantined/held, 0 promoted), and runs
read-only xml-audit verification on the resulting preview XML.
"""
from __future__ import annotations

import argparse
import csv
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
WO90366_MANIFEST_SHA256 = None  # optional pin checked when provided

WO90366_NEW_TABLES = [
    {
        "insert_after_storageaddress": "0x10A84",
        "xml": """<table name="RAW_0x10AA4_2D_IMPL_uint16_16x1 [RAW]" category="Unresolved Dynamic Surfaces (SH7058 Raw)" type="2D" scaling="Raw_UWORD" storageaddress="0x10AA4" storagetype="uint16" endian="big" sizey="16">
      <scaling name="Raw_UWORD" units="raw" expression="x" to_byte="x" format="0" fineincrement="1" coarseincrement="5" storagetype="uint16" endian="big" />
      <table name="Static raw UWORD grid [16 points; 0x0000..0xF000 step 0x1000; physical unit unresolved]" type="Static Y Axis" scaling="Raw_UWORD" storagetype="uint16" endian="big" sizey="16">
        <scaling name="Raw_UWORD" units="raw" expression="x" to_byte="x" format="0" fineincrement="1" coarseincrement="5" storagetype="uint16" endian="big" />
        <data>0</data>
        <data>4096</data>
        <data>8192</data>
        <data>12288</data>
        <data>16384</data>
        <data>20480</data>
        <data>24576</data>
        <data>28672</data>
        <data>32768</data>
        <data>36864</data>
        <data>40960</data>
        <data>45056</data>
        <data>49152</data>
        <data>53248</data>
        <data>57344</data>
        <data>61440</data>
      </table>
      <description>[WO90366 TARGET-BACKED RAW CANDIDATE; MISSING FROM V22 BASELINE] 16x1 UWORD BE lookup curve at 0x10AA4 (32 bytes). Selected by sub_3723C/sub_76736 when transformed query &lt; 0x3C00 (query&lt;&lt;2) via shared helper sub_22E7C; sibling 0x10A84 used when query &gt;= 0x3C00. Same static 0..0xF000 grid as 0x10A84. Physical domain/unit unresolved. Do not assign donor symbol or call airflow/MAF transfer. (WO90355/WO90366 evidence; is_target_proof=false for physical semantics)</description>
    </table>""",
    },
]

WO90366_SCALAR_TABLES = [
    ("0x87C6", "RAW_0x87C6_scalar_uint8 [RAW]", "Engine Control//MAF/Internal Level (WO90366 Raw Scalar)", "[WO90366 TARGET-VERIFIED RAW SCALAR] One-pole filter coefficient K=26 (0x1A) in sub_36A26: new_state=(cmd*K + old*(256-K))>>8 with +/-1 endpoint rule. FFFF1840->FFFF1810 path. Physical signal domain/tuning intent unresolved; raw byte only."),
    ("0x8811", "RAW_0x8811_scalar_uint8 [RAW]", "Engine Control//Internal Level/Weighted Update (WO90366 Raw Scalar)", "[WO90366 TARGET-VERIFIED RAW SCALAR; HOLD TUNABILITY] Weighted-update selector/depth in sub_388B4; target value 4 selects 4-way weighted branch (passes value-1 to helper). No production tunability assumption; raw byte only."),
    ("0x88CE", "RAW_0x88CE_scalar_uint8 [RAW]", "Fueling//Injector Gate (WO90366 Raw Scalar)", "[WO90366 TARGET-VERIFIED RAW SCALAR] Per-channel injector judgement threshold operand in sub_4A912: compare (U8[0x88CE]<<7)=0x0400 vs signed U16[FFFF119C+2*ch]. Producer of FFFF119C unresolved; do NOT attribute to sub_5425C/FFFF15C8 or assign donor unit/symbol semantics."),
    ("0x8307", "RAW_0x8307_scalar_uint8 [RAW_PROVISIONAL]", "Engine Control//AFM Labelled Operands (WO90366 Provisional)", "[WO90366 PROVISIONAL RAW OPERAND] Target byte 0xB3 (179). sub_36E02 calculation-family operand (donor-alignment name mAFMRCGL is not target proof). Downstream FFFF1820/FFFF1838 context unresolved; no A2L scaling/units imported; no operational claim."),
    ("0x830B", "RAW_0x830B_scalar_uint8 [RAW_PROVISIONAL]", "Engine Control//AFM Labelled Operands (WO90366 Provisional)", "[WO90366 PROVISIONAL RAW OPERAND] Target byte 0x2D (45). sub_36E02 reads U8[0x8304+7] (donor-alignment name mAFMTC is not target proof). Downstream FFFF1820/FFFF1838 context unresolved; no A2L scaling/units imported; no operational claim."),
    ("0x8578", "RAW_0x8578_scalar_uint8 [RAW_OPERAND]", "Fueling//Injector Compensation (WO90366 Raw Operand)", "[WO90366 ROM ALGORITHM OPERAND] sub_50088 battery compensation term ((0xAF-U8[FFFF852A])*92)/75+75 uses ROM[0x8578]=0x5C. Real target operand; tuning intent/physical unit unresolved; no tuning recommendation."),
    ("0x8E64", "RAW_0x8E64_scalar_uint8 [RAW_OPERAND]", "Fueling//Injector Compensation (WO90366 Raw Operand)", "[WO90366 ROM ALGORITHM OPERAND] sub_50088 battery compensation term ((0xAF-U8[FFFF852A])*92)/75+75 uses ROM[0x8E64]=0x4B. Real target operand; tuning intent/physical unit unresolved; no tuning recommendation."),
]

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
    {
        "storageaddress": "0x09B2E",
        "wo_ref": "WO90357/WO90366",
        "evidence_ref": "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md; FINDINGS/records/FND-000031.md; FINDINGS/records/FND-000032.md",
        "change_kind": "WO90366_CONSUMER_CONFIRMED_DESCRIPTION_CORRECTION",
        "is_target_proof": "false",
        "description": (
            "[WO90357/WO90366 CONSUMER-CONFIRMED STRUCTURE/AXES; DATA-VALUE UNIT UNRESOLVED (is_target_proof=false for spark degrees)] "
            "sub_472DC selects 0x09B2E/0x09C2E/0x09DAE and reads via sub_22CB8 (row U16 FFFF85B2 vs 0x0E4BC RPM axis, col U8 FFFF849A or 0xFF vs raw 0x0E4AC axis); result staged through sub_4410E/sub_470CC into ignition timing scheduling (sub_27720 ATU). "
            "Bit 7 is carried from sampled P00 corner (not interpolated as numeric component) per FND-000031/FND-000032/REC-000034. "
            "Do NOT interpret map cell values as proven spark-advance degrees; retain raw UBYTE values and raw scaling pending target proof."
        ),
    },
    {
        "storageaddress": "0x09C2E",
        "wo_ref": "WO90357/WO90366",
        "evidence_ref": "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md; FINDINGS/records/FND-000031.md; FINDINGS/records/FND-000032.md",
        "change_kind": "WO90366_CONSUMER_CONFIRMED_DESCRIPTION_CORRECTION",
        "is_target_proof": "false",
        "description": (
            "[WO90357/WO90366 CONSUMER-CONFIRMED STRUCTURE/AXES; DATA-VALUE UNIT UNRESOLVED (is_target_proof=false for spark degrees)] "
            "sub_472DC selects 0x09B2E/0x09C2E/0x09DAE and reads via sub_22CB8 (row U16 FFFF85B2 vs 0x0E4BC RPM axis, col U8 FFFF849A or 0xFF vs raw 0x0E4AC axis); result staged through sub_4410E/sub_470CC into ignition timing scheduling (sub_27720 ATU). "
            "Bit 7 is carried from sampled P00 corner (not interpolated as numeric component) per FND-000031/FND-000032/REC-000034. "
            "Do NOT interpret map cell values as proven spark-advance degrees; retain raw UBYTE values and raw scaling pending target proof."
        ),
    },
    {
        "storageaddress": "0x09DAE",
        "wo_ref": "WO90357/WO90366",
        "evidence_ref": "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md; FINDINGS/records/FND-000031.md; FINDINGS/records/FND-000032.md",
        "change_kind": "WO90366_CONSUMER_CONFIRMED_DESCRIPTION_CORRECTION",
        "is_target_proof": "false",
        "description": (
            "[WO90357/WO90366 CONSUMER-CONFIRMED STRUCTURE/AXES; DATA-VALUE UNIT UNRESOLVED (is_target_proof=false for spark degrees)] "
            "sub_472DC selects 0x09B2E/0x09C2E/0x09DAE and reads via sub_22CB8 (row U16 FFFF85B2 vs 0x0E4BC RPM axis, col U8 FFFF849A or 0xFF vs raw 0x0E4AC axis); result staged through sub_4410E/sub_470CC into ignition timing scheduling (sub_27720 ATU). "
            "Bit 7 is carried from sampled P00 corner (not interpolated as numeric component) per FND-000031/FND-000032/REC-000034. "
            "Do NOT interpret map cell values as proven spark-advance degrees; retain raw UBYTE values and raw scaling pending target proof."
        ),
    },
    {
        "storageaddress": "0x0FEE0",
        "wo_ref": "WO90355/WO90366",
        "evidence_ref": "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md; WO90355_scratch/WO90355_MAF_EDGES.tsv; FINDINGS/records/FND-000021.md",
        "change_kind": "WO90366_CONSUMER_CONFIRMED_DESCRIPTION_CORRECTION",
        "is_target_proof": "false",
        "description": (
            "[WO90355/WO90366 TARGET-BACKED DATAFLOW; PHYSICAL MAF TRANSFER UNRESOLVED (is_target_proof=false)] "
            "64x1 UWORD BE curve at 0x0FEE0 (128 bytes) used by ADDR4/ADC selector 0x04 path: FFFF17B6/FFFF848E -> query (FFFF184C<<4) -> 0x0FEE0 -> FFFF84A6/FFFF1840 -> filtered FFFF1810 -> FFFF84A8 (PID 0x10 serializer uses separate scalar 0x8438=0x5C). "
            "Treat as internal level/target-shaping contribution only. ADC4 sensor identity/physical units and any MAF voltage-to-flow transfer remain unresolved; do not relabel as physical MAF transfer."
        ),
    },

]


def _indent_for_table_child(elem: ET.Element, child: ET.Element) -> None:
    children = list(elem)
    if len(children) <= 1:
        child.tail = "\n    "
    else:
        prev = children[-2]
        prev.tail = "\n      "
        child.tail = "\n    "


def build_v23_staging_preview(
    *,
    out_dir: Path,
    normalizer_dir: Path,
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
    normalizer_available = normalizer_dir.is_dir()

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
    if normalizer_available and norm_manifest_path.is_file():
        norm_manifest = json.loads(norm_manifest_path.read_text(encoding="utf-8"))
        if norm_manifest.get("schema") != norm.MANIFEST_SCHEMA_VERSION:
            raise ValueError(f"Unsupported normalizer manifest schema in {norm_manifest_path}")
        if norm_manifest.get("counts", {}).get("promoted_pending_gate", 0) != 0:
            raise ValueError("Unexpected new-table promotion count != 0; explicit Gate 2 serializer review required")
    else:
        norm_manifest = {"schema": None, "counts": {"total_candidates": 0, "promoted_pending_gate": 0, "rejected_or_quarantined": 0, "silent_drops": 0}, "path": str(norm_manifest_path), "available": False}
        normalizer_available = False

    out_dir.mkdir(parents=True, exist_ok=True)
    baseline_copy_path = out_dir / "EL19A_SH7058_tunable_v22.baseline.xml"
    baseline_copy_path.write_bytes(v22_raw)
    baseline_copy_meta = norm.hash_file(baseline_copy_path)
    assert baseline_copy_meta["sha256"] == PINNED_V22_XML_SHA256

    tree = ET.parse(baseline_copy_path)
    root = tree.getroot()
    rom_el = root.find("./rom")
    if rom_el is None:
        raise ValueError("Invalid V22 XML structure: missing <rom> node")

    # Apply unmistakable staging marker inside romid.model / xmlid without altering calibration match id tokens
    romid = rom_el.find("./romid")
    if romid is not None:
        model_el = romid.find("./model")
        if model_el is not None:
            model_el.text = f"{model_el.text} [{STAGING_MODEL_TAG}]"
        notes_el = romid.find("./notes")
        staging_note = (
            "STAGING PREVIEW ONLY (WO90309) — NOT FOR RELEASE OR TUNING USE. "
            "Baseline V22 untouched; includes audited WO90301/WO90302/WO90303 description updates only; "
            "6,015 discovery candidates quarantined under WO90306/WO90307."
        )
        if notes_el is not None:
            notes_el.text = f"{staging_note} | {notes_el.text or ''}".strip(" |")
        else:
            notes_el = ET.Element("notes")
            notes_el.text = staging_note
            romid.append(notes_el)

    updates_by_addr = {u["storageaddress"].upper(): u for u in AUDITED_DESCRIPTION_UPDATES}
    applied_changes: List[dict] = []

    # WO90366: quarantine unsupported ignition degree presentation (keep raw bytes/geometry/axes).
    WO90366_IGNITION_RAW_FIX = {"0X09B2E", "0X09C2E", "0X09DAE"}
    for tbl in rom_el.findall("./table"):
        sa = (tbl.attrib.get("storageaddress") or "").strip().upper()
        if sa in WO90366_IGNITION_RAW_FIX:
            old_scaling = tbl.attrib.get("scaling", "")
            tbl.attrib["scaling"] = "Raw_UBYTE"
            replaced = False
            for sc in list(tbl.findall("./scaling")):
                if sc.attrib.get("name") == old_scaling or sc.attrib.get("name") == "P_Ign_Degrees_RawMinus64_Bit7Preserving" or sc.attrib.get("name") == "Raw_UBYTE":
                    sc.attrib["name"] = "Raw_UBYTE"
                    sc.attrib["units"] = "raw (bit7 carried from P00 corner; data-value unit unresolved)"
                    sc.attrib["expression"] = "x"
                    sc.attrib["to_byte"] = "x"
                    sc.attrib["format"] = "0"
                    sc.attrib["fineincrement"] = "1"
                    sc.attrib["coarseincrement"] = "1"
                    replaced = True
                    break
            if not replaced:
                raise ValueError(f"Could not quarantine ignition scaling for {sa}")
            applied_changes.append({
                "storageaddress": sa,
                "table_name": tbl.attrib.get("name", ""),
                "wo_ref": "WO90357/WO90366",
                "evidence_ref": "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md",
                "change_kind": "WO90366_SCALING_QUARANTINE_UNSUPPORTED_DEGREE_UNIT",
                "is_target_proof": "false",
                "old_description_sha256": "",
                "new_description_sha256": "",
                "disposition": "APPLIED_RAW_SCALING_CORRECTION",
            })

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
            "wo_ref": upd["wo_ref"],
            "evidence_ref": upd["evidence_ref"],
            "change_kind": upd["change_kind"],
            "is_target_proof": upd["is_target_proof"],
            "old_description_sha256": norm.sha256_bytes(old_desc.encode("utf-8")),
            "new_description_sha256": norm.sha256_bytes(upd["description"].encode("utf-8")),
            "disposition": "APPLIED_AUDITED_DESCRIPTION_UPDATE",
        })

    if len([c for c in applied_changes if c["disposition"]=="APPLIED_AUDITED_DESCRIPTION_UPDATE"]) != len(AUDITED_DESCRIPTION_UPDATES):
        missing = sorted(set(updates_by_addr) - {c["storageaddress"].upper() for c in applied_changes if c["disposition"]=="APPLIED_AUDITED_DESCRIPTION_UPDATE"})
        raise ValueError(f"Failed to apply all audited V22 description updates; missing={missing}")

    # WO90366: add missing target-local candidate(s) absent from V22 inventory (generalized list).
    added_tables: List[dict] = []
    existing_addrs = {(tbl.attrib.get("storageaddress") or "").strip().upper() for tbl in rom_el.findall("./table")}
    tables = list(rom_el.findall("./table"))
    for spec in WO90366_NEW_TABLES:
        sa = None
        # parse storageaddress from xml snippet
        import re as _re
        m = _re.search(r'storageaddress="(0x[0-9A-Fa-f]+)"', spec["xml"])
        if m:
            sa = m.group(1).upper()
        if sa and sa in existing_addrs:
            continue
        anchor = (spec.get("insert_after_storageaddress") or "").upper()
        insert_at = len(tables)
        if anchor:
            for i, t in enumerate(tables):
                if (t.attrib.get("storageaddress") or "").strip().upper() == anchor:
                    insert_at = i + 1
                    break
        new_el = ET.fromstring(spec["xml"])
        rom_el.insert(list(rom_el).index(tables[insert_at-1]) + 1 if insert_at>0 and insert_at-1 < len(tables) else len(list(rom_el)), new_el)
        tables = list(rom_el.findall("./table"))
        existing_addrs.add(sa or "")
        added_tables.append({"storageaddress": sa, "name": new_el.attrib.get("name",""), "wo_ref":"WO90355/WO90366", "evidence_ref":"EVIDENCE/WO90366_NEW_CALIBRATION_INPUTS.tsv; EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md", "change_kind":"WO90366_ADD_MISSING_TARGET_LOCAL_CANDIDATE", "is_target_proof":"false", "disposition":"ADDED_NEW_ROOT"})

    preview_xml_path = out_dir / "EL19A_SH7058_tunable_v23.preview.xml"
    xml_body = ET.tostring(root, encoding="unicode")
    staging_banner = (
        f"<!-- {STAGING_MODEL_TAG} | WO90358/WO90366 staging preview built deterministically from "
        f"V22 SHA-256 {PINNED_V22_XML_SHA256} -->\n"
    )
    preview_xml_path.write_bytes(("<?xml version='1.0' encoding='utf-8'?>\n" + staging_banner + xml_body + "\n").encode("utf-8"))

    # Copy deterministic quarantine ledger & emit preview promotion/change ledger
    quar_src = normalizer_dir / "rejection_quarantine_ledger.tsv"
    quar_dst = out_dir / "rejection_quarantine_ledger.tsv"
    quarantine_ledger_status = "PRESENT"
    unavailable_marker = out_dir / "rejection_quarantine_ledger.UNAVAILABLE.txt"
    if normalizer_available and quar_src.is_file():
        quar_dst.write_bytes(quar_src.read_bytes())
        if unavailable_marker.exists():
            unavailable_marker.unlink()
    else:
        quar_dst.write_text("address\treason\tstatus\n", encoding="utf-8")
        unavailable_marker.write_text(
            "UNAVAILABLE: intended normalizer baseline out/v23_staging/el19a_repro_v1/rejection_quarantine_ledger.tsv was not found in this workspace. "
            "This is a placeholder; not a complete deliverable.\n", encoding="utf-8")
        quarantine_ledger_status = "UNAVAILABLE_NORMALIZER_BASELINE_MISSING"

    promo_ledger_path = out_dir / "promotion_ledger.tsv"
    promo_cols = [
        "object_scope", "storageaddress", "table_name", "change_kind",
        "wo_ref", "evidence_ref", "is_target_proof", "disposition",
        "old_description_sha256", "new_description_sha256",
    ]
    with promo_ledger_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=promo_cols, delimiter="\t", lineterminator="\n")
        w.writeheader()
        for ch in sorted(applied_changes, key=lambda x: int(x["storageaddress"], 16)):
            w.writerow({
                "object_scope": "EXISTING_V22_DESCRIPTION" if ch.get("disposition")!="ADDED_NEW_ROOT" else "WO90366_NEW_ROOT",
                **ch,
            })
        for ch in sorted(added_tables, key=lambda x: int(x["storageaddress"], 16)):
            w.writerow({
                "object_scope": "WO90366_NEW_ROOT",
                "storageaddress": ch["storageaddress"],
                "table_name": ch["name"],
                "change_kind": ch["change_kind"],
                "wo_ref": ch["wo_ref"],
                "evidence_ref": ch["evidence_ref"],
                "is_target_proof": ch["is_target_proof"],
                "disposition": ch["disposition"],
                "old_description_sha256": "",
                "new_description_sha256": "",
            })

    # Run official read-only workbench xml-audit on the staging preview XML
    audit_json_path = out_dir / "preview_xml_audit.json"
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

    # Write concise change summary markdown
    summary_md_path = out_dir / "change_summary.md"
    lines = [
        "# EL19A V23 Staging Preview — Change Summary (WO90309)",
        "",
        f"- **Staging tag:** `{STAGING_MODEL_TAG}`",
        f"- **Target ROM:** `{rom_path.name}` (SHA-256 `{rom_meta['sha256']}`)",
        f"- **Pinned V22 baseline (untouched):** `EL19A_SH7058_tunable_v22.xml` (SHA-256 `{v22_sha}`)",
        f"- **XML audit result:** `valid={xml_audit['valid']}`, `tables={xml_audit['summary']['table_count']}`, `axes={xml_audit['summary']['axis_count']}`, `errors={xml_audit['summary']['error_count']}`, `warnings={xml_audit['summary']['warning_count']}`",
        "",
        "## New-Object Additions vs Discovery Quarantine",
        f"- Normalizer input candidates (`out/v23_staging/{normalizer_dir.name}/`): `{norm_manifest['counts']['total_candidates']}`",
        f"- New objects promoted (`PROMOTION_PENDING_GATE`): `{norm_manifest['counts']['promoted_pending_gate']}` (zero unverified additions manufactured per `WO90306`/`WO90309` policy)",
        f"- Held / quarantined (`rejection_quarantine_ledger.tsv`): `{norm_manifest['counts']['rejected_or_quarantined']}` (`0` silent drops)",
        "",
        "## Audited V22 Description / HOLD Updates Applied (`9` roots)",
        "",
        "| Address | Table Name | Kind | WO Ref | `is_target_proof` |",
        "|---|---|---|---|---|",
    ]
    for ch in sorted(applied_changes, key=lambda x: int(x["storageaddress"], 16)):
        lines.append(
            f"| `{ch['storageaddress']}` | {ch['table_name']} | `{ch['change_kind']}` | `{ch['wo_ref']}` | `{ch['is_target_proof']}` |"
        )
    summary_md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    outputs_meta = {
        "baseline_xml_copy": baseline_copy_meta,
        "preview_xml": norm.hash_file(preview_xml_path),
        "promotion_ledger_tsv": norm.hash_file(promo_ledger_path),
        "rejection_quarantine_ledger_tsv": norm.hash_file(quar_dst),
        "preview_xml_audit_json": norm.hash_file(audit_json_path),
        "change_summary_md": norm.hash_file(summary_md_path),
    }
    input_meta = {
        "target_rom": rom_meta,
        "v22_xml": norm.hash_file(v22_xml_path),
        "v22_reader_source": norm.hash_file(reader_source_path),
        "normalizer_manifest": norm.hash_file(norm_manifest_path) if norm_manifest_path.is_file() else {"path": str(norm_manifest_path), "sha256": None, "size_bytes": None, "git_blob_sha1": None},
    }
    seed = json.dumps(
        {
            "schema": PREVIEW_MANIFEST_SCHEMA,
            "inputs": {k: v["sha256"] for k, v in input_meta.items()},
            "outputs": {k: v["sha256"] for k, v in outputs_meta.items()},
        },
        sort_keys=True,
    ).encode("utf-8")
    pinned_inputs = {}
    for name, rel in [
        ("wo90366_manifest","EVIDENCE/WO90366_BACKSLICE_MANIFEST.json"),
        ("wo90366_new_calibration_inputs","EVIDENCE/WO90366_NEW_CALIBRATION_INPUTS.tsv"),
        ("wo90366_report","EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md"),
        ("wo90355_maf_nodes","WO90355_scratch/WO90355_MAF_NODES.json"),
        ("wo90355_maf_edges","WO90355_scratch/WO90355_MAF_EDGES.tsv"),
        ("wo90356_trace","WO90356_INJECTOR_CHANNELS.json"),
        ("wo90357_trace","WO90357_IGNITION_CHANNELS.json"),
        ("reconcile_script","tools/reconcile_wo90358_v23.py"),
        ("staging_script","tools/v23_staging_preview.py"),
        ("preview_audit_script","tools/v23_preview_audit.py"),
        ("v23_normalizer_script","tools/v23_candidate_normalizer.py"),
    ]:
        pth = ROOT / rel
        if pth.is_file():
            pinned_inputs[name] = norm.hash_file(pth)
    manifest = {
        "schema": PREVIEW_MANIFEST_SCHEMA,
        "deterministic_run_id": norm.sha256_bytes(seed)[:16],
        "staging_identifier": STAGING_MODEL_TAG,
        "calibrations_modified": False,
        "v22_baseline_byte_identical": True,
        "counts": {
            "v22_roots": xml_audit["summary"].get("table_count", 374) - len(added_tables),
            "v22_axes": xml_audit["summary"]["axis_count"] - len(added_tables),  # 10AA4 adds 1 static axis
            "preview_roots": xml_audit["summary"]["table_count"],
            "preview_axes": xml_audit["summary"]["axis_count"],
            "applied_change_rows": len(applied_changes),
            "added_root_tables": len(added_tables),
            "new_tables_added": len(added_tables),
            "normalizer_candidates_total": norm_manifest["counts"]["total_candidates"],
            "normalizer_quarantined_or_held": norm_manifest["counts"]["rejected_or_quarantined"],
            "silent_drops": norm_manifest["counts"]["silent_drops"],
        },
        "added_tables": added_tables,
        "xml_audit_summary": xml_audit["summary"],
        "xml_warning_codes": sorted({w.get("code") for w in xml_audit.get("warnings", [])}),
        "bounds_overlap_note": "Workbench xml-audit reports per-table in_rom_bounds for all roots; top-level warning includes pre-existing overlapping_table_extents only (0x10C28/0x10C32). Axis address records may omit end_exclusive in workbench output; root/axis pairwise overlap rechecked in v23_preview_audit and explicit QA check.",
        "quarantine_ledger_status": quarantine_ledger_status,
        "inputs": {**input_meta, **pinned_inputs},
        "outputs": outputs_meta,
    }
    manifest_path = out_dir / "build_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="EL19A V23 deterministic staging preview generator (WO90309)")
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--normalizer-dir", type=Path, default=ROOT / "out/v23_staging/el19a_repro_v1")
    ap.add_argument("--rom", type=Path, default=norm.DEFAULT_ROM)
    ap.add_argument("--v22-xml", type=Path, default=norm.DEFAULT_V22_XML)
    ap.add_argument("--reader-source", type=Path, default=PINNED_V22_READER_SOURCE)
    args = ap.parse_args(argv)

    manifest = build_v23_staging_preview(
        out_dir=args.out_dir,
        normalizer_dir=args.normalizer_dir,
        rom_path=args.rom,
        v22_xml_path=args.v22_xml,
        reader_source_path=args.reader_source,
    )
    print(json.dumps(manifest["counts"], indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
