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
import reconcile_wo90358_v23 as reconcile_mod
import v23_candidate_normalizer as norm
from lib.romtool.ncfc_corpus import match_target_to_ncfc

PINNED_V22_XML_SHA256 = "82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553"
PINNED_V22_READER_SOURCE = ROOT / "CALIBRATIONS/EL19A_SH7058_tunable_v22_reader_source.json"
PREVIEW_MANIFEST_SCHEMA = "el19a-v23-staging-preview-manifest-v1"
STAGING_MODEL_TAG = "EL19A_V23_STAGING_PREVIEW_DO_NOT_RELEASE"

# WO90358 staging bundle constants
WO90358_COMPLETION_REPORT_SCHEMA = "wo90358_completion_report/v1"
FINGERPRINT_MATCH_REPORT_SCHEMA = "wo90358_fingerprint_match_report/v1"
EL19A_TOOL_CALIBRATION_SCHEMA = "el19a_tool_calibration_report/v1"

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

# WO90366 ignition unresolved attribute annotations and scaling updates applied in wo90358_mode.
IGNITION_UNRESOLVED_ANNOTATIONS: Dict[str, Dict[str, str]] = {
    "0x09B2E": {
        "wo_ref": "WO90357/WO90366",
        "evidence_ref": "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md",
        "change_kind": "IGNITION_ATTRIBUTE_UNRESOLVED_ANNOTATION",
        "is_target_proof": "false",
        "description": (
            "[WO90366/WO90358 x-64 IGNITION DEGREE SCALING FLAG: UNPROVEN; RAW UBYTE PRESENTED IN V23 STAGING] "
            "V22 presented expression x-64 (P_Ign_Degrees_RawMinus64_Bit7Preserving) as provisional degrees. "
            "WO90366 shows the reader/scheduler path (sub_472DC -> sub_22CB8 -> sub_4410E -> sub_470CC -> sub_27720) "
            "participates in ignition scheduling but does NOT prove that the map cell payload is direct spark advance in degrees; "
            "the x-64 degree display is not target-proven scaling and is flagged/unproven here. Preserve 16x16 UBYTE geometry, "
            "X axis 0x0E4AC and Y axis 0x0E4BC raw contract, and bit-7 carry from the sampled P00 corner. "
            "Unresolved attributes: bit7_semantics, dwell_charge_assignment, cylinder_channel_assignment, map_data_value_units. "
            "No direct target path to OBD PID 0x0E (U8[FFFF85CB] <- U8[FFFF1992] at 0x470CE..0x4716C)."
        ),
    },
    "0x09C2E": {
        "wo_ref": "WO90357/WO90366",
        "evidence_ref": "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md",
        "change_kind": "IGNITION_ATTRIBUTE_UNRESOLVED_ANNOTATION",
        "is_target_proof": "false",
        "description": (
            "[WO90366/WO90358 x-64 IGNITION DEGREE SCALING FLAG: UNPROVEN; RAW UBYTE PRESENTED IN V23 STAGING] "
            "V22 presented expression x-64 (P_Ign_Degrees_RawMinus64_Bit7Preserving) as provisional degrees. "
            "WO90366 shows the reader/scheduler path (sub_472DC -> sub_22CB8 -> sub_4410E -> sub_470CC -> sub_27720; mode bit 5 selects 0x09C2E) "
            "participates in ignition scheduling but does NOT prove that the map cell payload is direct spark advance in degrees; "
            "the x-64 degree display is not target-proven scaling and is flagged/unproven here. Preserve 16x16 UBYTE geometry, "
            "X axis 0x0E4AC and Y axis 0x0E4BC raw contract, and bit-7 carry from the sampled P00 corner. "
            "Unresolved attributes: bit7_semantics, dwell_charge_assignment, cylinder_channel_assignment, map_data_value_units."
        ),
    },
    "0x09DAE": {
        "wo_ref": "WO90357/WO90366",
        "evidence_ref": "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md",
        "change_kind": "IGNITION_ATTRIBUTE_UNRESOLVED_ANNOTATION",
        "is_target_proof": "false",
        "description": (
            "[WO90366/WO90358 x-64 IGNITION DEGREE SCALING FLAG: UNPROVEN; RAW UBYTE PRESENTED IN V23 STAGING] "
            "V22 presented expression x-64 (P_Ign_Degrees_RawMinus64_Bit7Preserving) as provisional degrees. "
            "WO90366 shows the reader/scheduler path (sub_472DC -> sub_22CB8 -> sub_4410E -> sub_470CC -> sub_27720; default map when mode bit 5 clear) "
            "participates in ignition scheduling but does NOT prove that the map cell payload is direct spark advance in degrees; "
            "the x-64 degree display is not target-proven scaling and is flagged/unproven here. Preserve 16x16 UBYTE geometry, "
            "X axis 0x0E4AC and Y axis 0x0E4BC raw contract, and bit-7 carry from the sampled P00 corner. "
            "Unresolved attributes: bit7_semantics, dwell_charge_assignment, cylinder_channel_assignment, map_data_value_units."
        ),
    },
}

DEFAULT_WO90366_MATERIALIZED: List[Dict[str, object]] = [
    {
        "root_address": "0x10AA4",
        "name": "RAW_0x10AA4_2D_IMPL_uint16_16x1 [RAW]",
        "category": "Airflow//Load Query Conditioning",
        "object_type": "2D",
        "dim_x": 1,
        "dim_y": 16,
        "storage_type": "uint16",
        "endian": "big",
        "scaling": "Raw_UWORD",
        "byte_length": 32,
        "address_range": "0x10AA4..0x10AC3",
        "promotion_class": "CONSUMER_CONFIRMED",
        "is_target_proof": True,
        "unresolved_attributes": ["query_physical_domain", "ordinate_physical_units", "tunability"],
        "consumer_evidence": {
            "wo": "WO90366",
            "consumer_path": "sub_3723C (0x372A8) normal update -> U8[FFFF857A]; P0101 monitor sub_76736 (0x76786-0x767C8) -> FFFF1406/FFFF1407",
        },
        "description": (
            "[WO90366 TARGET-VERIFIED RAW PLACEMENT; WO90358 V23 NEW CANDIDATE; PHYSICAL DOMAIN AND TUNABILITY UNRESOLVED] "
            "Target bytes at 0x10AA4: UWORD BE 16x1 (32 bytes, 0x10AA4-0x10AC3). Shared branch-selected sub_22E7C lookup curve: "
            "query < 0x3C00 uses 0x10AA4 with query<<2; query >= 0x3C00 uses 0x10A84 with query-0x3C00. "
            "Used by normal update sub_3723C (call 0x372A8) and P0101 monitor sub_76736 (0x76786-0x767C8). "
            "Static raw grid reused from 0x10A84. Distinct from adjacent constant surface 0x10AC4."
        ),
    },
    {
        "root_address": "0x87C6",
        "name": "Raw One-Pole Filter Coefficient Scalar (0x87C6) [WO90366 RAW]",
        "category": "Airflow//MAF Internal-Level Filtering",
        "object_type": "1D",
        "dim_x": 1,
        "dim_y": 1,
        "storage_type": "uint8",
        "endian": "not_applicable",
        "scaling": "Raw_UBYTE",
        "byte_length": 1,
        "address_range": "0x87C6..0x87C6",
        "promotion_class": "CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED",
        "is_target_proof": True,
        "unresolved_attributes": ["physical_units", "tunability"],
        "consumer_evidence": {
            "wo": "WO90366",
            "consumer_path": "sub_36A26 (0x36A3A-0x36A76) -> state'=(FFFF1840*K + FFFF1810*(256-K))>>8 with K=26 into U16[FFFF1810]",
        },
        "description": (
            "[WO90366 TARGET-VERIFIED RAW SCALAR; V23 NEW CANDIDATE; PHYSICAL UNITS UNRESOLVED] "
            "Target byte 0x87C6 = 0x1A (26). One-pole filter coefficient used by sub_36A26: "
            "state = (command * 26 + old_state * (256 - 26)) >> 8 into U16[FFFF1810] from FFFF1840, "
            "with +/-1 endpoint-change rule; gate U8[FFFF861A+2].bit0 bypasses the filter. Raw UBYTE presentation only; tunability not established."
        ),
    },
    {
        "root_address": "0x8811",
        "name": "Raw Weighted-Update Selector Scalar (0x8811) [WO90366 RAW]",
        "category": "Control Strategy//Weighted State Update",
        "object_type": "1D",
        "dim_x": 1,
        "dim_y": 1,
        "storage_type": "uint8",
        "endian": "not_applicable",
        "scaling": "Raw_UBYTE",
        "byte_length": 1,
        "address_range": "0x8811..0x8811",
        "promotion_class": "CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED",
        "is_target_proof": True,
        "unresolved_attributes": ["tunability", "physical_units"],
        "consumer_evidence": {
            "wo": "WO90366",
            "consumer_path": "sub_388B4 (0x38B3A-0x38BA6) non-zero selects weighted path; passes value-1 (3) to sub_220C0, clamps into FFFF9992",
        },
        "description": (
            "[WO90366 TARGET-VERIFIED RAW CONTROL SCALAR; V23 NEW CANDIDATE; TUNABILITY HOLD] "
            "Target byte 0x8811 = 0x04 (4). In sub_388B4, non-zero selects the weighted-update path and passes value-1 (3) "
            "to weight-selection helper sub_220C0, clamping into FFFF9992. Selector/depth operand, not a physical gain or percentage."
        ),
    },
    {
        "root_address": "0x88CE",
        "name": "Raw Per-Channel Injector Judgement Threshold Scalar (0x88CE) [WO90366 RAW]",
        "category": "Fuel Delivery//Per-Channel Injector Judgement",
        "object_type": "1D",
        "dim_x": 1,
        "dim_y": 1,
        "storage_type": "uint8",
        "endian": "not_applicable",
        "scaling": "Raw_UBYTE",
        "byte_length": 1,
        "address_range": "0x88CE..0x88CE",
        "promotion_class": "CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED",
        "is_target_proof": True,
        "unresolved_attributes": ["FFFF119C_producer", "physical_units", "tunability"],
        "consumer_evidence": {
            "wo": "WO90366",
            "consumer_path": "sub_4A912 (0x4A922, 0x4A942) zero-extends U8[0x88CE]<<7 -> 0x0400 vs signed U16[FFFF119C+2*ch] -> FFFF100E",
        },
        "description": (
            "[WO90366 TARGET-VERIFIED RAW SCALAR; V23 NEW CANDIDATE; UNITS/PRODUCER UNRESOLVED] "
            "Target byte 0x88CE = 0x08 (8). sub_4A912 reads it at 0x4A922, zero-extends and shifts left 7 -> comparison threshold 0x0400; "
            "at 0x4A942 compares against signed per-channel word U16[FFFF119C+2*ch], participating in FFFF100E fire/skip state. "
            "Corrected WO90356 edge: sub_5425C writes FFFF15C8+2*ch (and FFFF1D66+2*ch), NOT FFFF119C+2*ch; "
            "the FFFF119C producer remains unresolved and must not be linked to sub_5425C."
        ),
    },
]

WO90366_EXISTING_V22_ANNOTATIONS: Dict[str, Dict[str, str]] = {
    "0x0FEE0": {
        "wo_ref": "WO90366",
        "evidence_ref": "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md",
        "change_kind": "WO90366_INTERNAL_LEVEL_SHAPING_ANNOTATION",
        "is_target_proof": "false",
        "description": (
            "[WO90366 ANNOTATION; RAW 64x1 UWORD GEOMETRY CONFIRMED; NOT A PROVEN PHYSICAL MAF TRANSFER] "
            "Target lookup path: ADC selector 0x04 -> FFFF17B6 -> FFFF848E -> query FFFF184C<<4 -> sub_22E98 lookup 0x0FEE0 "
            "-> FFFF84A6 -> FFFF1840 -> sub_36A26 filter -> FFFF1810. Internal level/target-shaping contribution; "
            "PID 0x10 serializer independently reads FFFF84A8 and multiplies by 0x8438=0x5C. ADC4 source identity and physical units remain unresolved; keep raw curve."
        ),
    },
    "0x10A84": {
        "wo_ref": "WO90366",
        "evidence_ref": "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md",
        "change_kind": "WO90366_SIBLING_PLACEMENT_ANNOTATION",
        "is_target_proof": "true",
        "description": (
            "[WO90366 ANNOTATION; BRANCH-SELECTED SIBLING OF NEW RAW 16x1 UWORD 0x10AA4] "
            "sub_22E7C lookup: query < 0x3C00 uses 0x10AA4 with query<<2; query >= 0x3C00 uses 0x10A84 with query-0x3C00. "
            "Callers: normal update sub_3723C (0x372A8) and P0101 sub_76736 (0x76786-0x767C8). "
            "Physical domain of transformed query/ordinates unresolved; keep raw."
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


def _normalize_materialized_record(rec: dict) -> dict:
    addr = str(rec.get("root_address") or rec.get("address") or "").strip().upper()
    if addr.startswith("0X"):
        addr = "0x" + addr[2:]
    defaults = {str(d["root_address"]).upper(): d for d in DEFAULT_WO90366_MATERIALIZED}
    base = dict(defaults.get(addr.upper(), {}))
    merged = {**base, **rec}
    merged["root_address"] = base.get("root_address", rec.get("root_address", addr))
    if merged["root_address"].upper() in ("0X87C6", "0X8811", "0X88CE"):
        merged["object_type"] = "1D"
        merged["scaling"] = "Raw_UBYTE"
        merged["storage_type"] = "uint8"
        merged["endian"] = "not_applicable"
        merged["dim_x"] = 1
        merged["dim_y"] = 1
    elif merged["root_address"].upper() == "0X10AA4":
        merged["object_type"] = "2D"
        merged["scaling"] = "Raw_UWORD"
        merged["storage_type"] = "uint16"
        merged["endian"] = "big"
        # In XML, 1D/2D curves follow 0x10A84 convention: sizey="16" (no sizex), Static Y Axis
        merged["dim_x"] = None
        merged["dim_y"] = 16
    return merged


def _collect_wo90366_materialized(
    wo90366_block: Optional[dict],
    normalizer_dir: Path,
) -> List[dict]:
    items_by_addr: Dict[str, dict] = {}
    if wo90366_block:
        for r in wo90366_block.get("materialized_missing_from_v22") or []:
            nr = _normalize_materialized_record(r)
            items_by_addr[nr["root_address"].upper()] = nr
        for r in wo90366_block.get("raw_scalars") or []:
            nr = _normalize_materialized_record(r)
            items_by_addr[nr["root_address"].upper()] = nr

    jsonl_path = normalizer_dir / "candidate_records.jsonl"
    if not items_by_addr and jsonl_path.is_file():
        defaults = {str(d["root_address"]).upper(): dict(d) for d in DEFAULT_WO90366_MATERIALIZED}
        for line in jsonl_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            cand = json.loads(line)
            if cand.get("disposition") != "PROMOTION_PENDING_GATE":
                continue
            start = int(cand["object"]["start"])
            key = f"0X{start:04X}"
            if key in defaults:
                items_by_addr[key] = defaults[key]
            elif f"0X{start:05X}" in defaults:
                items_by_addr[f"0X{start:05X}"] = defaults[f"0X{start:05X}"]

    if not items_by_addr:
        for d in DEFAULT_WO90366_MATERIALIZED:
            items_by_addr[str(d["root_address"]).upper()] = dict(d)

    order = {"0X10AA4": 0, "0X87C6": 1, "0X8811": 2, "0X88CE": 3}
    return sorted(items_by_addr.values(), key=lambda x: (order.get(str(x["root_address"]).upper(), 99), str(x["root_address"])))


def _add_wo90366_materialized_tables(root: ET.Element, materialized: List[dict]) -> List[dict]:
    """Add WO90366 materialized missing-from-V22 entries & raw scalars as staging <table> elements."""
    rom_el = root.find("./rom")
    if rom_el is None:
        raise ValueError("Invalid V22 XML structure: missing <rom> node")

    applied: List[dict] = []
    existing_addrs = {
        (tbl.attrib.get("storageaddress") or "").strip().upper()
        for tbl in rom_el.findall("./table")
    }

    for raw_rec in materialized:
        rec = _normalize_materialized_record(raw_rec)
        addr = str(rec.get("root_address", ""))
        if addr.upper() in existing_addrs:
            continue
        name = str(rec.get("name", f"WO90366_MATERIALIZED_{addr}"))
        obj_type = str(rec.get("object_type", "2D"))
        dim_x = rec.get("dim_x")
        dim_y = rec.get("dim_y")
        storage_type = str(rec.get("storage_type", "uint16"))
        scaling = str(rec.get("scaling", "Raw_UWORD" if storage_type == "uint16" else "Raw_UBYTE"))
        endian = str(rec.get("endian", "big" if storage_type == "uint16" else "not_applicable"))
        category = str(rec.get("category", "Unresolved Dynamic Surfaces (SH7058 Raw)"))
        byte_length = rec.get("byte_length")
        address_range = str(rec.get("address_range", ""))
        unresolved = ";".join(rec.get("unresolved_attributes") or [])
        consumer_wo = str((rec.get("consumer_evidence") or {}).get("wo", "WO90366"))
        consumer_path = str((rec.get("consumer_evidence") or {}).get("consumer_path", ""))
        is_scalar = obj_type == "1D" or obj_type == "SCALAR"
        desc = str(rec.get("description") or (
            f"[WO90366 MATERIALIZED MISSING_FROM_V22; WO={consumer_wo}; PROMOTION_CLASS={rec.get('promotion_class')}] "
            f"New {obj_type} placement at {addr} ({address_range}), {storage_type} {endian}. "
            f"Consumer path: {consumer_path}. Unresolved attributes: {unresolved or 'none'}. "
            "Physical unit/domain unresolved; staging-only, not for release."
        ))

        table = ET.Element("table")
        table.attrib["name"] = name
        table.attrib["category"] = category
        table.attrib["type"] = "1D" if is_scalar else obj_type
        table.attrib["scaling"] = scaling
        table.attrib["storageaddress"] = addr
        table.attrib["storagetype"] = storage_type
        table.attrib["endian"] = endian
        if dim_x is not None:
            table.attrib["sizex"] = str(dim_x)
        if dim_y is not None:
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
        scaling_el.attrib["endian"] = "big"
        table.append(scaling_el)
        _indent_for_table_child(table, scaling_el)

        if not is_scalar and addr.upper() == "0X10AA4":
            axis_y = ET.Element("table")
            axis_y.attrib["name"] = "Static raw UWORD grid [16 points; 0x0000..0xF000 step 0x1000; physical unit unresolved; reused from 0x10A84 per WO90366]"
            axis_y.attrib["type"] = "Static Y Axis"
            axis_y.attrib["scaling"] = scaling
            axis_y.attrib["storagetype"] = storage_type
            axis_y.attrib["endian"] = "big"
            axis_y.attrib["sizey"] = "16"
            ay_scaling = ET.Element("scaling")
            ay_scaling.attrib["name"] = scaling
            ay_scaling.attrib["units"] = "raw"
            ay_scaling.attrib["expression"] = "x"
            ay_scaling.attrib["to_byte"] = "x"
            ay_scaling.attrib["format"] = "0"
            ay_scaling.attrib["fineincrement"] = "1"
            ay_scaling.attrib["coarseincrement"] = "5"
            ay_scaling.attrib["storagetype"] = storage_type
            ay_scaling.attrib["endian"] = "big"
            axis_y.append(ay_scaling)
            _indent_for_table_child(axis_y, ay_scaling)
            for idx in range(16):
                d_el = ET.Element("data")
                d_el.text = str(idx * 4096)
                axis_y.append(d_el)
                _indent_for_table_child(axis_y, d_el)
            table.append(axis_y)
            _indent_for_table_child(table, axis_y)

        desc_el = ET.Element("description")
        desc_el.text = desc
        table.append(desc_el)
        _indent_for_table_child(table, desc_el)

        rom_el.append(table)
        _indent_for_table_child(rom_el, table)
        existing_addrs.add(addr.upper())

        applied.append({
            "storageaddress": addr,
            "table_name": name,
            "object_type": "1D" if is_scalar else obj_type,
            "dim_x": "" if dim_x is None else str(dim_x),
            "dim_y": "" if dim_y is None else str(dim_y),
            "storage_type": storage_type,
            "endian": endian,
            "byte_length": str(byte_length) if byte_length is not None else "",
            "change_kind": "WO90366_NEW_TARGET_VERIFIED_RAW_SCALAR" if is_scalar else "WO90366_MATERIALIZE_MISSING_FROM_V22",
            "wo_ref": "WO90366",
            "evidence_ref": "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md",
            "is_target_proof": "true" if rec.get("is_target_proof") else "false",
            "disposition": rec.get("promotion_class", "STAGING_RAW"),
            "old_description_sha256": "",
            "new_description_sha256": _sha256_bytes(desc.encode("utf-8")),
            "consumer_wo": consumer_wo,
            "consumer_path": consumer_path,
            "unresolved_attributes": unresolved,
        })

    return applied


def _apply_ignition_unresolved_annotations(root: ET.Element) -> List[dict]:
    """Apply WO90366 ignition Raw_UBYTE presentation & x-64 flag annotations to existing V22 ignition tables."""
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
        tbl.attrib["scaling"] = "Raw_UBYTE"
        scaling_el = tbl.find("./scaling")
        if scaling_el is not None:
            scaling_el.attrib["name"] = "Raw_UBYTE"
            scaling_el.attrib["units"] = "raw"
            scaling_el.attrib["expression"] = "x"
            scaling_el.attrib["to_byte"] = "x"
            scaling_el.attrib["format"] = "0"
            scaling_el.attrib["fineincrement"] = "1"
            scaling_el.attrib["coarseincrement"] = "5"
            scaling_el.attrib["storagetype"] = "uint8"
            scaling_el.attrib["endian"] = "big"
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
            "unresolved_attributes": ";".join([
                "bit7_semantics",
                "dwell_charge_assignment",
                "cylinder_channel_assignment",
                "map_data_value_units",
            ]),
        })
    return applied


def _apply_wo90366_existing_annotations(root: ET.Element) -> List[dict]:
    """Apply WO90366 annotations to existing V22 tables (0x0FEE0, 0x10A84)."""
    rom_el = root.find("./rom")
    if rom_el is None:
        raise ValueError("Invalid V22 XML structure: missing <rom> node")

    applied: List[dict] = []
    by_lower = {k.lower(): v for k, v in WO90366_EXISTING_V22_ANNOTATIONS.items()}
    for tbl in rom_el.findall("./table"):
        sa = (tbl.attrib.get("storageaddress") or "").strip().lower()
        if sa not in by_lower:
            continue
        ann = by_lower[sa]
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
            "disposition": "EXISTING_V22_MEMBERSHIP",
            "old_description_sha256": _sha256_bytes(old_desc.encode("utf-8")),
            "new_description_sha256": _sha256_bytes(ann["description"].encode("utf-8")),
            "consumer_wo": "WO90366",
            "consumer_path": ann["description"],
            "unresolved_attributes": "",
        })
    return applied


def _set_inline_scaling(el: ET.Element, *, name: str, units: str, expr: str, to_byte: str, fmt: str, fine: str, coarse: str, storagetype: str) -> None:
    el.attrib["scaling"] = name
    sc = el.find("./scaling")
    if sc is None:
        sc = ET.Element("scaling")
        el.insert(0, sc)
        _indent_for_table_child(el, sc)
    sc.attrib["name"] = name
    sc.attrib["units"] = units
    sc.attrib["expression"] = expr
    sc.attrib["to_byte"] = to_byte
    sc.attrib["format"] = fmt
    sc.attrib["fineincrement"] = fine
    sc.attrib["coarseincrement"] = coarse
    sc.attrib["storagetype"] = storagetype
    sc.attrib["endian"] = "big"


def _apply_2026_12_22_staging_refinements(root: ET.Element) -> List[dict]:
    """Apply audited 2026-12-22 V23 RPM sanity, sentinel UWORD, title, and category refinements (wo90358_mode only)."""
    rom_el = root.find("./rom")
    if rom_el is None:
        raise ValueError("Invalid V22 XML structure: missing <rom> node")

    applied: List[dict] = []

    def _record_table_change(tbl: ET.Element, change_kind: str, evidence_ref: str, old_desc: str, new_desc: str, consumer_path: str = "") -> None:
        sa = (tbl.attrib.get("storageaddress") or "").strip()
        applied.append({
            "storageaddress": sa,
            "table_name": tbl.attrib.get("name", ""),
            "object_type": tbl.attrib.get("type", ""),
            "dim_x": tbl.attrib.get("sizex", ""),
            "dim_y": tbl.attrib.get("sizey", ""),
            "storage_type": tbl.attrib.get("storagetype", ""),
            "endian": tbl.attrib.get("endian", ""),
            "byte_length": "",
            "change_kind": change_kind,
            "wo_ref": "WO90358/WO90375",
            "evidence_ref": evidence_ref,
            "is_target_proof": "false",
            "disposition": "STAGING_2026_12_22_REFINEMENT",
            "old_description_sha256": _sha256_bytes(old_desc.encode("utf-8")),
            "new_description_sha256": _sha256_bytes(new_desc.encode("utf-8")),
            "consumer_wo": "WO90358",
            "consumer_path": consumer_path,
            "unresolved_attributes": "",
        })

    def _prepend_desc(tbl: ET.Element, prefix: str) -> Tuple[str, str]:
        desc_el = tbl.find("./description")
        old_desc = (desc_el.text or "") if desc_el is not None else ""
        if desc_el is None:
            desc_el = ET.Element("description")
            tbl.append(desc_el)
            _indent_for_table_child(tbl, desc_el)
        new_desc = f"{prefix} {old_desc}".strip() if prefix not in old_desc else old_desc
        desc_el.text = new_desc
        return old_desc, new_desc

    for tbl in rom_el.findall("./table"):
        sa_lower = (tbl.attrib.get("storageaddress") or "").strip().lower()
        cat = tbl.attrib.get("category", "")
        name = tbl.attrib.get("name", "")
        changed_kinds: List[str] = []
        ev_refs: List[str] = []
        old_desc = tbl.findtext("./description") or ""
        new_desc = old_desc

        # 1. RPM sanity corrections on child axes
        for ch in tbl.findall("./table"):
            ch_sc = ch.attrib.get("scaling", "")
            ch_sa = (ch.attrib.get("storageaddress") or "").strip().lower()
            ch_name = ch.attrib.get("name", "")
            if ch_sc == "Axis_RPM_x400_P":
                _set_inline_scaling(
                    ch,
                    name="Axis_RPM_x50_P",
                    units="RPM (P; 50 RPM/point)",
                    expr="x*50",
                    to_byte="x/50",
                    fmt="0",
                    fine="50",
                    coarse="200",
                    storagetype=ch.attrib.get("storagetype", "uint8"),
                )
                ch.attrib["name"] = ch_name.replace("400 RPM/bin, capped", "50 RPM/point, provisional").replace("400 RPM/bin", "50 RPM/point, provisional")
                changed_kinds.append("V23_RPM_AXIS_50_PER_POINT_CORRECTION")
                ev_refs.append("EVIDENCE/EL19A_V23_RPM_AXIS_SANITY_CORRECTION_PASS_2026-12-22.md")
            elif ch_sc == "Axis_RPM_x200_plus3200_Static":
                _set_inline_scaling(
                    ch,
                    name="Axis_RPM_x25_plus400_Static",
                    units="RPM (P)",
                    expr="x*25+400",
                    to_byte="(x-400)/25",
                    fmt="0",
                    fine="25",
                    coarse="200",
                    storagetype=ch.attrib.get("storagetype", "uint16"),
                )
                ch.attrib["name"] = "Engine Speed (RPM) [q=min(max(U8 FFFF85A4-8,0)<<1,255); 400..6400 provisional]"
                changed_kinds.append("V23_RPM_AXIS_STATIC_GRID_CORRECTION")
                ev_refs.append("EVIDENCE/EL19A_V23_RPM_AXIS_SANITY_CORRECTION_PASS_2026-12-22.md")
            elif sa_lower in ("0x0e678", "0x0e688") and ch.attrib.get("type") == "Static Y Axis" and ch_sc == "Raw_UWORD":
                _set_inline_scaling(
                    ch,
                    name="Axis_RPM_x25_Static_P",
                    units="RPM (P)",
                    expr="x*25",
                    to_byte="x/25",
                    fmt="0",
                    fine="25",
                    coarse="100",
                    storagetype=ch.attrib.get("storagetype", "uint16"),
                )
                ch.attrib["name"] = "Engine Speed (RPM; 25 RPM/point provisional 0..6000)"
                changed_kinds.append("V23_DASHPOT_RPM_AXIS_CORRECTION")
                ev_refs.append("EVIDENCE/EL19A_V23_RPM_AXIS_SANITY_CORRECTION_PASS_2026-12-22.md")

            if sa_lower == "0x0a452" and ch_sa == "0x0f57e":
                _set_inline_scaling(
                    ch,
                    name="Axis_Raw",
                    units="raw",
                    expr="x",
                    to_byte="x",
                    fmt="0",
                    fine="1",
                    coarse="5",
                    storagetype=ch.attrib.get("storagetype", "uint8"),
                )
                ch.attrib["name"] = "AN27 ADC Raw Counts [U8 FFFF84BA]"
                changed_kinds.append("V23_0x0A452_AN27_ADC_AXIS_CORRECTION")
                ev_refs.append("EVIDENCE/EL19A_V23_RPM_AXIS_SANITY_CORRECTION_PASS_2026-12-22.md")

        if any(k.startswith("V23_RPM_") or k.startswith("V23_DASHPOT_") for k in changed_kinds):
            old_desc, new_desc = _prepend_desc(
                tbl,
                "[2026-12-22 RPM SANITY PASS; PROVISIONAL] Replaced implausible 400 RPM/bin (or raw static RPM) display with plausible 50 RPM/point (or 25 RPM/point) provisional presentation; final U8[FFFF85A4] physical scaling remains provisional.",
            )

        # 2. Parent corrections for 0x0AB62 / 0x0AB72, 0x08438, 0x095DC / 0x095E4
        if sa_lower == "0x0ab62":
            tbl.attrib["name"] = "ETC Diagnostic Threshold Map A (4x4; threshold units unresolved) [SH7058-TARGET AXES]"
            old_desc, new_desc = _prepend_desc(tbl, "[2026-12-22 FOLLOW-UP] Paired ETC diagnostic threshold map A (query1 U8[FFFF33E6+8] -> FFFF2B4B; Y=0x0F54E 50 RPM/pt provisional).")
            changed_kinds.append("V23_ETC_DIAG_MAP_RELABEL")
            ev_refs.append("EVIDENCE/EL19A_V23_RPM_AXIS_SANITY_CORRECTION_PASS_2026-12-22.md")
        elif sa_lower == "0x0ab72":
            tbl.attrib["name"] = "ETC Diagnostic Threshold Map B (4x4; threshold units unresolved) [SH7058-TARGET AXES]"
            old_desc, new_desc = _prepend_desc(tbl, "[2026-12-22 FOLLOW-UP] Paired ETC diagnostic threshold map B (query1 U8[FFFF859C+8] -> FFFF2BF7; Y=0x0F54E 50 RPM/pt provisional).")
            changed_kinds.append("V23_ETC_DIAG_MAP_RELABEL")
            ev_refs.append("EVIDENCE/EL19A_V23_RPM_AXIS_SANITY_CORRECTION_PASS_2026-12-22.md")
        elif sa_lower == "0x08438":
            tbl.attrib["name"] = "OBD PID 0x10 MAF Reporting Scale Multiplier [SH7058-TARGET] (0x08438)"
            changed_kinds.append("V23_WHOLE_XML_TITLE_REFINEMENT")
            ev_refs.append("EVIDENCE/EL19A_V23_WHOLE_XML_DISPOSITION_REVIEW_2026-12-22.md")
        elif sa_lower in ("0x095dc", "0x095e4"):
            _set_inline_scaling(
                tbl,
                name="Raw_UWORD",
                units="raw",
                expr="x",
                to_byte="x",
                fmt="0",
                fine="1",
                coarse="5",
                storagetype="uint16",
            )
            old_desc, new_desc = _prepend_desc(
                tbl,
                "[2026-12-22 SENTINEL FIX] 0xFFFE is the disabled alternate rev-limiter gate sentinel; retained as Raw_UWORD to avoid fictitious 819175 RPM scaling.",
            )
            changed_kinds.append("V23_SENTINEL_UWORD_RAW_FIX")
            ev_refs.append("EVIDENCE/EL19A_V23_RPM_AXIS_SANITY_CORRECTION_PASS_2026-12-22.md")

        # 3. Whole-XML category disposition refinements
        if sa_lower == "0x0fee0":
            tbl.attrib["category"] = "Airflow//MAF Internal-Level Conditioning"
            changed_kinds.append("V23_TARGET_EVIDENCE_CATEGORY_PROMOTION")
            ev_refs.append("EVIDENCE/EL19A_V23_WHOLE_XML_DISPOSITION_REVIEW_2026-12-22.md")
        elif sa_lower == "0x10a84":
            tbl.attrib["category"] = "Airflow//Load Query Conditioning"
            changed_kinds.append("V23_TARGET_EVIDENCE_CATEGORY_PROMOTION")
            ev_refs.append("EVIDENCE/EL19A_V23_WHOLE_XML_DISPOSITION_REVIEW_2026-12-22.md")
        elif sa_lower in ("0x0ff60", "0x10c28"):
            tbl.attrib["category"] = "System//Verified Non-Tunable Constants"
            changed_kinds.append("V23_CONSTANTS_SPLIT_NON_TUNABLE")
            ev_refs.append("EVIDENCE/EL19A_V23_WHOLE_XML_DISPOSITION_REVIEW_2026-12-22.md")
        elif cat in ("[System & Non-Tunable // Constant Surfaces]", "System & Non-Tunable // Constant Surfaces"):
            tbl.attrib["category"] = "System//Static or Constant Data (Tunability Unproven)"
            changed_kinds.append("V23_CONSTANTS_SPLIT_STATIC_UNPROVEN")
            ev_refs.append("EVIDENCE/EL19A_V23_WHOLE_XML_DISPOSITION_REVIEW_2026-12-22.md")
        elif cat in ("Unresolved Dynamic Surfaces (SH7058 Raw)", "Unassigned//Scalars") or sa_lower in ("0x0a452", "0x0af72"):
            tbl.attrib["category"] = "Unknown"
            changed_kinds.append("V23_WHOLE_XML_UNKNOWN_CLASSIFICATION")
            ev_refs.append("EVIDENCE/EL19A_V23_WHOLE_XML_DISPOSITION_REVIEW_2026-12-22.md")
        elif cat == "Active Tuned Surfaces // EL13A Sister-ROM Diffs":
            tbl.attrib["category"] = "EL13A Sister-ROM Differences (Tuning Status Unproven)"
            changed_kinds.append("V23_EL13A_DIFF_RELABEL")
            ev_refs.append("EVIDENCE/EL19A_V23_WHOLE_XML_DISPOSITION_REVIEW_2026-12-22.md")
        elif cat == "M4R Cross-Arch Quarantined Leads (Raw Only)":
            tbl.attrib["category"] = "M4R Donor Hypotheses (Raw Only; Non-Target-Proof)"
            if "[M4R-QUARANTINED:" in name:
                tbl.attrib["name"] = name.replace("[M4R-QUARANTINED:", "[M4R-HYPOTHESIS:")
            old_desc, new_desc = _prepend_desc(
                tbl,
                "[M4R A2L HYPOTHESIS; architecture_transfer_allowed=false; is_target_proof=false; semantic_equivalence_asserted=false; Raw Only]",
            )
            changed_kinds.append("V23_M4R_HYPOTHESIS_RELABEL")
            ev_refs.append("EVIDENCE/EL19A_V23_RPM_AXIS_SANITY_CORRECTION_PASS_2026-12-22.md")

        if changed_kinds:
            _record_table_change(
                tbl,
                ";".join(dict.fromkeys(changed_kinds)),
                ";".join(dict.fromkeys(ev_refs)),
                old_desc,
                new_desc,
            )

    return applied


def build_v23_staging_preview(
    *,
    out_dir: Path,
    normalizer_dir: Path,
    run_id: Optional[str] = None,
    wo90358_mode: bool = False,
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

    use_wo90358 = bool(wo90358_mode or reconcile_report_path is not None)
    promoted_cnt = norm_manifest.get("counts", {}).get("promoted_pending_gate", 0)
    if not use_wo90358 and promoted_cnt != 0:
        raise ValueError("Unexpected new-table promotion count != 0; explicit Gate 2 serializer review required")

    reconcile_report = None
    wo90366_block = None
    if reconcile_report_path is not None:
        if not reconcile_report_path.is_file():
            raise FileNotFoundError(f"Missing WO90358 reconcile report: {reconcile_report_path}")
        reconcile_report = json.loads(reconcile_report_path.read_text(encoding="utf-8"))
        wo90366_block = reconcile_report.get("wo90366") or {}

    effective_run_id = run_id or norm_manifest.get("deterministic_run_id", "wo90358_v1")
    staging_dir = (out_dir / f"wo90358_{run_id}") if run_id else out_dir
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

    romid = rom_el.find("./romid")
    if romid is not None:
        model_el = romid.find("./model")
        if model_el is not None:
            model_el.text = f"{model_el.text} [{STAGING_MODEL_TAG}]"
        notes_el = romid.find("./notes")
        if use_wo90358:
            staging_note = (
                "STAGING PREVIEW ONLY (WO90358/WO90366 + 2026-12-22 REVIEWS) — NOT FOR RELEASE OR TUNING USE. "
                "Baseline V22 untouched; includes WO90366 target-local missing placement 0x10AA4, "
                "raw scalars 0x87C6/0x8811/0x88CE, raw UBYTE presentation with x-64 ignition degree scaling flagged unproven, "
                "RPM 50/point sanity corrections, 0x095DC/0x095E4 0xFFFE sentinel raw UWORD handling, whole-XML category refinements, "
                "and WO90301-WO90303 description updates. EL19A positive benchmark verified (negative precision open)."
            )
        else:
            staging_note = (
                "STAGING PREVIEW ONLY (WO90309) — NOT FOR RELEASE OR TUNING USE. "
                "Baseline V22 untouched; includes audited WO90301/WO90302/WO90303 description updates."
            )
        if notes_el is not None:
            notes_el.text = f"{staging_note} | {notes_el.text or ''}".strip(" |")
        else:
            notes_el = ET.Element("notes")
            notes_el.text = staging_note
            romid.append(notes_el)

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

    ignition_changes: List[dict] = []
    materialized_changes: List[dict] = []
    existing_wo90366_changes: List[dict] = []
    refinement_changes: List[dict] = []
    if use_wo90358:
        ignition_changes = _apply_ignition_unresolved_annotations(root)
        applied_changes.extend(ignition_changes)
        existing_wo90366_changes = _apply_wo90366_existing_annotations(root)
        applied_changes.extend(existing_wo90366_changes)
        refinement_changes = _apply_2026_12_22_staging_refinements(root)
        applied_changes.extend(refinement_changes)
        materialized = _collect_wo90366_materialized(wo90366_block, normalizer_dir)
        materialized_changes = _add_wo90366_materialized_tables(root, materialized)
        applied_changes.extend(materialized_changes)

    preview_xml_path = staging_dir / "EL19A_SH7058_tunable_v23.preview.xml"
    xml_body = ET.tostring(root, encoding="unicode")
    staging_banner = (
        f"<!-- {STAGING_MODEL_TAG} | WO90309/WO90358 staging preview built deterministically from "
        f"V22 SHA-256 {PINNED_V22_XML_SHA256} -->\n"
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
    if cross_src.is_file():
        cross_dst.write_bytes(cross_src.read_bytes())
    else:
        cross_dst.write_text("candidate_id\taddress_hex\trole\tobject_type\tdisposition\n", encoding="utf-8")
    cross_meta = norm.hash_file(cross_dst)

    # Write promotion_delta.tsv
    promotion_delta_path = staging_dir / "promotion_delta.tsv"
    delta_cols = [
        "storageaddress", "table_name", "object_type", "dim_x", "dim_y",
        "storage_type", "endian", "byte_length", "change_kind",
        "wo_ref", "evidence_ref", "is_target_proof", "disposition",
        "old_description_sha256", "new_description_sha256",
        "consumer_wo", "consumer_path", "unresolved_attributes",
    ]
    delta_rows = list(applied_changes)
    if use_wo90358:
        delta_rows.append({
            "storageaddress": "FFFF15C8+2*ch",
            "table_name": "WO90366-SUB5425C-DESTINATION",
            "object_type": "TRACE_CORRECTION",
            "dim_x": "",
            "dim_y": "",
            "storage_type": "uint16",
            "endian": "big",
            "byte_length": "8",
            "change_kind": "WO90366_SUB5425C_STORE_ANCHOR_CORRECTION",
            "wo_ref": "WO90366",
            "evidence_ref": "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md",
            "is_target_proof": "true",
            "disposition": "TRACE_CORRECTION",
            "old_description_sha256": "",
            "new_description_sha256": _sha256_bytes(b"FFFF15C8+2*ch"),
            "consumer_wo": "WO90366",
            "consumer_path": "sub_5425C writes FFFF1D66+2*ch and FFFF15C8+2*ch (FFFF1054+0x574), NOT FFFF119C+2*ch",
            "unresolved_attributes": "FFFF119C_producer",
        })
    with promotion_delta_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=delta_cols, delimiter="\t", lineterminator="\n")
        w.writeheader()
        for ch in sorted(delta_rows, key=lambda x: int(x["storageaddress"], 16) if x["storageaddress"].startswith("0x") else 0xFFFFFFFF):
            w.writerow(ch)
    delta_meta = norm.hash_file(promotion_delta_path)

    # Write promotion_ledger.tsv (matching v23_preview_audit expectations on existing V22 + materialized)
    promo_ledger_path = staging_dir / "promotion_ledger.tsv"
    promo_cols = [
        "object_scope", "storageaddress", "table_name", "change_kind",
        "wo_ref", "evidence_ref", "is_target_proof", "disposition",
        "old_description_sha256", "new_description_sha256",
    ]
    with promo_ledger_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=promo_cols, delimiter="\t", lineterminator="\n")
        w.writeheader()
        for ch in sorted(applied_changes, key=lambda x: int(x["storageaddress"], 16) if x["storageaddress"].startswith("0x") else 0):
            row = {k: ch.get(k, "") for k in promo_cols}
            if ch["change_kind"] in ("WO90366_MATERIALIZE_MISSING_FROM_V22", "WO90366_NEW_TARGET_VERIFIED_RAW_SCALAR"):
                row["object_scope"] = "WO90366_MATERIALIZED"
            else:
                row["object_scope"] = "EXISTING_V22_DESCRIPTION"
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

    # Write fingerprint_match_report.tsv & ncfc_coverage_report.json (WO90351 + WO90358)
    fingerprint_path = staging_dir / "fingerprint_match_report.tsv"
    fingerprint_cols = [
        "fingerprint_id", "address", "match_confidence", "comparison_fields",
        "contradictions", "evidence_source", "promotion_class",
    ]
    ncfc_report_doc: Optional[dict] = None
    ncfc_idx = reconcile_mod.get_cached_ncfc_index(ROOT)
    inv_path = ROOT / "EVIDENCE" / "EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv"
    if ncfc_idx is not None and inv_path.is_file():
        ncfc_inputs = []
        with inv_path.open("r", encoding="utf-8", errors="replace", newline="") as inv_fh:
            for row in csv.DictReader(inv_fh, delimiter="\t"):
                ncfc_inputs.append({
                    "record_id": row.get("record_id") or "",
                    "role": row.get("role") or "ROOT",
                    "address": row.get("address") or "",
                    "address_hex": row.get("address") or "",
                    "address_space": row.get("address_space") or "file_offset",
                    "dim1": int(row["sizex"]) if str(row.get("sizex") or "").isdigit() else 1,
                    "dim2": int(row["sizey"]) if str(row.get("sizey") or "").isdigit() else 1,
                    "element_type": row.get("storage_type") or "uint16",
                    "is_axis": str(row.get("role") or "").upper() == "AXIS",
                })
        if use_wo90358:
            ncfc_inputs.append({
                "record_id": "WO90366:MATERIALIZED:0x10AA4",
                "role": "ROOT",
                "address": "0x10AA4",
                "address_hex": "0x10AA4",
                "address_space": "file_offset",
                "dim1": 16,
                "dim2": 1,
                "element_type": "uint16",
                "is_axis": False,
            })
            for sc_addr in ("0x87C6", "0x8811", "0x88CE"):
                ncfc_inputs.append({
                    "record_id": f"WO90366:RAW_SCALAR:{sc_addr}",
                    "role": "SCALAR",
                    "address": sc_addr,
                    "address_hex": sc_addr,
                    "address_space": "file_offset",
                    "dim1": 1,
                    "dim2": 1,
                    "element_type": "uint8",
                    "is_axis": False,
                })
        ncfc_report_doc = match_target_to_ncfc(
            ncfc_idx,
            ncfc_inputs,
            rom_bytes=rom_path.read_bytes(),
            target_processor="SH7058",
            target_fid="8CMCKRN5",
        )

    with fingerprint_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fingerprint_cols, delimiter="\t", lineterminator="\n")
        w.writeheader()
        if ncfc_report_doc is not None:
            sorted_matches = sorted(
                ncfc_report_doc["matches"],
                key=lambda m: (int(m["address"], 16) if m["address"].startswith("0x") else 0xFFFFFFFF, m["role"], m["fingerprint_id"]),
            )
            for m in sorted_matches:
                fg_hit = m.get("full_geometry_hit") or {}
                cfg_hit = m.get("cross_rom_cfg") or {}
                tpl_hits = m.get("template_exact_hits") or []
                lead = m.get("corpus_lead") or {}
                sources = []
                if tpl_hits:
                    sources.append(f"template_lib({len(tpl_hits)})")
                if fg_hit:
                    sources.append(f"full_geom({fg_hit.get('distinct_donor_images', 0)}imgs)")
                if m.get("axis_hits"):
                    sources.append(f"axis_tpl({len(m['axis_hits'])})")
                if m.get("near_motif_hits"):
                    sources.append(f"near_motif({m['near_motif_hits'][0].get('pearson_r')})")
                if cfg_hit:
                    sources.append("cfg:" + ",".join(cfg_hit.get("distinct_donor_roms") or []))
                if lead:
                    sources.append(f"lead:{lead.get('lock_tier') or 'linked'}")
                w.writerow({
                    "fingerprint_id": m["fingerprint_id"],
                    "address": m["address"],
                    "match_confidence": f"{m['match_class']}:{m['match_confidence']}",
                    "comparison_fields": ",".join(m.get("matched_layers") or ["none"]),
                    "contradictions": ";".join(m.get("contradictions") or []),
                    "evidence_source": ";".join(sources) if sources else "target_local_only",
                    "promotion_class": m["promotion_class"],
                })
    fingerprint_meta = norm.hash_file(fingerprint_path)

    ncfc_cov_path = staging_dir / "ncfc_coverage_report.json"
    ncfc_cov_payload = {
        "schema": "wo90358_ncfc_coverage_report/v1",
        "status": "OK" if ncfc_report_doc is not None else "NCFC_UNAVAILABLE",
        "is_target_proof": False,
        "semantic_equivalence_asserted": False,
        "transfer_applied": False,
        "summary": ncfc_report_doc["summary"] if ncfc_report_doc else {},
        "expected_set_accounting": ncfc_report_doc["expected_set_accounting"] if ncfc_report_doc else {},
        "em43a_quarantine": ncfc_report_doc["em43a_quarantine"] if ncfc_report_doc else {},
    }
    ncfc_cov_path.write_text(json.dumps(ncfc_cov_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    ncfc_cov_meta = norm.hash_file(ncfc_cov_path)

    # Write EL19A tool calibration report (clarifying legacy WO90358 'EL91A' typo)
    el19a_bench = reconcile_mod._evaluate_el19a_benchmark(ROOT)
    el19a_report = {
        "schema": "wo90358_el19a_tool_calibration_report/v1",
        "primary_benchmark": "EL19A",
        "legacy_typo_identifier": "EL91A",
        "typo_resolved_to": "EL19A",
        "fid": "8CMCKRN5",
        "rom_filename": "VERSA f501.bin",
        "rom_sha256": el19a_bench["rom_sha256"],
        "status": el19a_bench["status"],
        "em43a_substituted": False,
        "el19a_rom_identity_substituted": False,
        "expected_positive_manifest_present": el19a_bench["expected_positive_manifest_present"],
        "positive_reference_count": el19a_bench["positive_reference_count"],
        "precision": None,
        "recall": (el19a_bench["summary"] or {}).get("hybrid_cfg_recall"),
        "recall_by_mode": {
            "helper_bounded": (el19a_bench["summary"] or {}).get("helper_bounded_recall"),
            "helper_cfg": (el19a_bench["summary"] or {}).get("helper_cfg_recall"),
            "pattern_first": (el19a_bench["summary"] or {}).get("pattern_first_recall"),
            "hybrid_bounded": (el19a_bench["summary"] or {}).get("hybrid_bounded_recall"),
            "hybrid_cfg": (el19a_bench["summary"] or {}).get("hybrid_cfg_recall"),
        },
        "ncfc_corroboration_summary": ncfc_cov_payload.get("summary") or {},
        "profiles": ["precision_noise_minimizing", "sweet_spot", "recall_permissive"],
        "false_positive_examples": [],
        "false_negative_examples": [],
        "notes": [
            "Legacy 'EL91A' text in WO90358 was clarified as a typo for existing EL19A (VERSA f501.bin / FID 8CMCKRN5).",
            "WO90344 V2 reconstruction (EVIDENCE/EL19A_F501_AXIS_BENCHMARK_RECONSTRUCTION_V1.json) and EVIDENCE/EL19A_F501_AXIS_POSITIVE_REFERENCE_V1.jsonl verify 59/59 (100%) positive axis recall in helper_cfg, pattern_first, and hybrid modes (55/59 = 93.22% bounded).",
            "Independent negative-set precision remains open (no independently adjudicated negative manifest or EM43A substitution).",
        ],
    }
    el19a_path = staging_dir / "EL19A_tool_calibration_report.json"
    el19a_path.write_text(json.dumps(el19a_report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    el19a_meta = norm.hash_file(el19a_path)

    # Build validation_report.json matching WO90358 & normalizer checks
    val_failures: List[str] = []
    if not xml_audit.get("valid") or xml_audit["summary"]["error_count"] != 0:
        val_failures.append(f"xml_audit_error_count={xml_audit['summary']['error_count']}")
    if norm_manifest["counts"].get("silent_drops", 0) != 0:
        val_failures.append(f"silent_drops={norm_manifest['counts'].get('silent_drops')}")
    validation_report = {
        "schema": "wo90358_v23_validation_report/v1",
        "passed": len(val_failures) == 0,
        "failures": val_failures,
        "checks": {
            "calibrations_modified": False,
            "el19a_benchmark": el19a_report["status"],
            "el91a_typo_resolved_to": "EL19A",
            "new_wo90366_tables_emitted": len(materialized_changes),
            "promoted_pending_gate": norm_manifest["counts"]["promoted_pending_gate"],
            "quarantined_or_held": norm_manifest["counts"]["rejected_or_quarantined"],
            "silent_drops": norm_manifest["counts"]["silent_drops"],
            "target_rom_sha256": rom_meta["sha256"],
            "v22_baseline_byte_identical": True,
            "v22_baseline_copy_sha256": baseline_copy_meta["sha256"],
            "v22_baseline_sha256": v22_sha,
            "xml_audit_error_count": xml_audit["summary"]["error_count"],
            "xml_audit_valid": bool(xml_audit.get("valid")),
            "xml_axis_count": xml_audit["summary"]["axis_count"],
            "xml_table_count": xml_audit["summary"]["table_count"],
        },
        "workbench_xml_audit_summary": xml_audit["summary"],
    }
    val_dst = staging_dir / "validation_report.json"
    val_dst.write_text(json.dumps(validation_report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    val_meta = norm.hash_file(val_dst)

    # Write change_summary.md
    change_summary_path = staging_dir / "change_summary.md"
    change_lines = [
        "# EL19A V23 Staging Preview — Change Summary",
        "",
        f"- **Staging tag:** `{STAGING_MODEL_TAG}`",
        f"- **Mode:** `{'WO90358/WO90366' if use_wo90358 else 'WO90309_AUDITED_DESCRIPTIONS'}`",
        f"- **Target ROM:** `VERSA f501.bin` (`{rom_meta['sha256']}`)",
        f"- **Pinned V22 baseline (untouched):** `EL19A_SH7058_tunable_v22.xml` (`{v22_sha}`)",
        f"- **XML audit:** `valid={xml_audit.get('valid')}`, `tables={xml_audit['summary']['table_count']}`, `axes={xml_audit['summary']['axis_count']}`, `errors={xml_audit['summary']['error_count']}`",
        f"- **New tables/scalars added:** {len(materialized_changes)}",
        f"- **Applied table updates:** {len(applied_changes)}",
        "",
    ]
    change_summary_path.write_text("\n".join(change_lines), encoding="utf-8")
    change_summary_meta = norm.hash_file(change_summary_path)

    # Write WO90358_COMPLETION_REPORT.md
    wo90358_path = staging_dir / "WO90358_COMPLETION_REPORT.md"
    report_lines = [
        "# WO90358 Completion Report",
        "",
        "- **WO ID:** WO90358",
        f"- **Run ID:** {effective_run_id}",
        "- **Target ROM:** VERSA f501.bin (FID `8CMCKRN5`, SH7058/SH705822N)",
        f"- **ROM SHA-256:** `{rom_meta['sha256']}`",
        f"- **V22 Baseline:** `EL19A_SH7058_tunable_v22.xml` (SHA-256 `{v22_sha}`, byte-identical)",
        f"- **WO90358 Mode:** `{use_wo90358}`",
        "",
        "## Summary",
        "",
        f"- **New entries materialized (WO90366):** {len(materialized_changes)}",
        "- **sub_5425C store anchor correction:** FFFF119C+2*ch -> FFFF15C8+2*ch (also writes signed delta S16[FFFF119C+2*ch] at 0x5433E..0x5436A)",
        "- **Ignition unresolved attributes:** bit7_semantics, dwell_charge_assignment, cylinder_channel_assignment, map_data_value_units (target chain sub_472DC->sub_4410E->sub_46E42[FFFF1992]->sub_470CC->sub_27720->ATUII_TCNT11 verified)",
        f"- **Ignition tables annotated:** {len(ignition_changes)}",
        f"- **NCFC fingerprint summary:** {json.dumps(ncfc_cov_payload.get('summary') or {}, sort_keys=True)}",
        f"- **EL19A benchmark calibration:** {el19a_report['status']} (legacy 'EL91A' typo clarified as EL19A; 59/59 positive axis recall verified, negative-set precision open, no EM43A substitution)",
        f"- **2026-12-22 XML refinements applied:** {len(refinement_changes)}",
        "",
    ]
    wo90358_path.write_text("\n".join(report_lines), encoding="utf-8")
    wo90358_meta = norm.hash_file(wo90358_path)

    outputs_meta = {
        "baseline_xml_copy": baseline_copy_meta,
        "preview_xml": preview_xml_meta,
        "promotion_delta_tsv": delta_meta,
        "promotion_ledger_tsv": promo_meta,
        "rejection_quarantine_ledger_tsv": quar_meta,
        "consumer_object_crosswalk_tsv": cross_meta,
        "validation_report_json": val_meta,
        "fingerprint_match_report_tsv": fingerprint_meta,
        "ncfc_coverage_report_json": ncfc_cov_meta,
        "EL19A_tool_calibration_report_json": el19a_meta,
        "preview_xml_audit_json": audit_meta,
        "change_summary_md": change_summary_meta,
        "WO90358_COMPLETION_REPORT_md": wo90358_meta,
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
            "wo90358_mode": use_wo90358,
            "inputs": {k: v["sha256"] for k, v in input_meta.items() if v},
            "outputs": {k: v["sha256"] for k, v in outputs_meta.items() if v},
        },
        sort_keys=True,
    ).encode("utf-8")
    manifest = {
        "schema": PREVIEW_MANIFEST_SCHEMA,
        "deterministic_run_id": norm.sha256_bytes(seed)[:16],
        "run_id": effective_run_id,
        "wo90358_mode": use_wo90358,
        "el19a_benchmark_status": el19a_report["status"],
        "el91a_typo_resolved_to": "EL19A",
        "staging_identifier": STAGING_MODEL_TAG,
        "calibrations_modified": False,
        "v22_baseline_byte_identical": True,
        "counts": {
            "v22_roots": 374,
            "v22_axes": 384,
            "preview_roots": xml_audit["summary"]["table_count"],
            "preview_axes": xml_audit["summary"]["axis_count"],
            "audited_description_updates": len(applied_changes),
            "refinement_updates": len(refinement_changes),
            "new_tables_added": len(materialized_changes),
            "normalizer_candidates_total": norm_manifest["counts"]["total_candidates"],
            "normalizer_quarantined_or_held": norm_manifest["counts"]["rejected_or_quarantined"],
            "silent_drops": norm_manifest["counts"]["silent_drops"],
        },
        "xml_audit_summary": xml_audit["summary"],
        "ncfc_summary": ncfc_cov_payload.get("summary") or {},
        "ncfc_expected_set_accounting": ncfc_cov_payload.get("expected_set_accounting") or {},
        "inputs": input_meta,
        "outputs": outputs_meta,
        "wo90366": {
            "materialized_missing_from_v22": materialized_changes,
            "raw_scalars": [m for m in materialized_changes if m["storageaddress"].upper() in ("0X87C6", "0X8811", "0X88CE")],
            "sub_5425c_store_anchor_correction": wo90366_block.get("sub_5425c_store_anchor_correction") if wo90366_block else None,
            "ignition_unresolved_attributes": [
                "bit7_semantics",
                "dwell_charge_assignment",
                "cylinder_channel_assignment",
                "map_data_value_units",
            ],
        },
    }
    manifest_path = staging_dir / "build_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="EL19A V23 deterministic staging preview generator (WO90309/WO90358)")
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--run-id", type=str, default=None, help="Optional run identifier for subdirectory wo90358_<run_id>")
    ap.add_argument("--wo90358", action="store_true", help="Enable WO90358/WO90366 staging preview mode")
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
        wo90358_mode=args.wo90358,
        reconcile_report_path=args.reconcile_report,
        rom_path=args.rom,
        v22_xml_path=args.v22_xml,
        reader_source_path=args.reader_source,
    )
    print(json.dumps(manifest["counts"], indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

