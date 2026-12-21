#!/usr/bin/env python3
"""Generate deterministic EL19A V23 staging preview from audited evidence (WO90309).

Default mode (WO90309/WO90310): strictly writes under staging directories outside
CALIBRATIONS/. Copies pinned V22 XML verbatim as baseline, applies only target-verified
WO90301/WO90302/WO90303 description/HOLD annotations (zero unverified table promotions,
zero fabricated units/scalings), integrates the WO90307 normalizer ledgers, and runs
read-only xml-audit verification on the resulting preview XML.

WO90358 mode (`--wo90358`, EL91A calibration deferred): additionally consumes the
WO90366 final-consumer backslice findings and the normalizer promotion ledger:
- emits the target-verified raw 16x1 UWORD candidate `0x10AA4` (missing from V22);
- emits raw scalars `0x87C6`, `0x8811`, `0x88CE`;
- flags the `x-64` ignition spark-degree scaling as unproven and presents raw UBYTE
  values for `0x09B2E`/`0x09C2E`/`0x09DAE` while preserving axes and geometry;
- writes the WO90358 staging deliverables (promotion_delta.tsv, crosswalk,
  fingerprint_match_report.tsv, EL91A_tool_calibration_report.json,
  validation_report.json, WO90358_COMPLETION_REPORT.md, build_manifest.json).
Still staging-only; never writes into `CALIBRATIONS/`.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional, Sequence

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import nissan_sh705x_workbench as workbench
import v23_candidate_normalizer as norm
try:
    from tools import reconcile_wo90358_v23 as wo90358
except ImportError:  # tools/ directly on sys.path
    import reconcile_wo90358_v23 as wo90358

PINNED_V22_XML_SHA256 = "82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553"
PINNED_V22_READER_SOURCE = ROOT / "CALIBRATIONS/EL19A_SH7058_tunable_v22_reader_source.json"
PREVIEW_MANIFEST_SCHEMA = "el19a-v23-staging-preview-manifest-v1"
STAGING_MODEL_TAG = "EL19A_V23_STAGING_PREVIEW_DO_NOT_RELEASE"

# Audited V22 root description updates strictly bounded by closed WO90301, WO90302, WO90303.
# Geometry, storageaddress, storagetype, endian, scaling, axes, and table names are NEVER altered
# in the default WO90309 preview path.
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

# WO90358 additional description annotations for existing V22 objects (WO90366 findings).
WO90358_DESCRIPTION_ANNOTATIONS: Dict[str, Dict[str, str]] = {
    "0x0FEE0": {
        "wo_ref": "WO90366",
        "evidence_ref": "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md",
        "change_kind": "WO90366_INTERNAL_LEVEL_SHAPING_ANNOTATION",
        "is_target_proof": "false",
        "description": (
            " [WO90366 ANNOTATION; RAW 64x1 UWORD GEOMETRY CONFIRMED; NOT A PROVEN PHYSICAL MAF TRANSFER] "
            "Target lookup path: ADC selector 0x04 -> FFFF17B6 -> FFFF848E -> query FFFF184C<<4 -> "
            "sub_22E98 lookup 0x0FEE0 -> FFFF84A6 -> FFFF1840 -> sub_36A26 filter -> FFFF1810. "
            "Internal level/target-shaping contribution; PID 0x10 serializer independently reads FFFF84A8 "
            "and multiplies by 0x8438=0x5C. ADC4 source identity and physical units remain unresolved; keep raw curve."
        ),
    },
    "0x10A84": {
        "wo_ref": "WO90366",
        "evidence_ref": "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md",
        "change_kind": "WO90366_SIBLING_PLACEMENT_ANNOTATION",
        "is_target_proof": "true",
        "description": (
            " [WO90366 ANNOTATION; BRANCH-SELECTED SIBLING OF NEW RAW 16x1 UWORD 0x10AA4] "
            "sub_22E7C lookup: query < 0x3C00 uses 0x10AA4 with query<<2; query >= 0x3C00 uses 0x10A84 "
            "with query-0x3C00. Callers: normal update sub_3723C (0x372A8) and P0101 sub_76736 "
            "(0x76786-0x767C8). Physical domain of transformed query/ordinates unresolved; keep raw."
        ),
    },
}

IGNITION_X64_ADDRESSES = ("0x09B2E", "0x09C2E", "0x09DAE")
IGNITION_X64_DESCRIPTION = (
    "[WO90366/WO90358 x-64 IGNITION DEGREE SCALING FLAG: UNPROVEN; RAW UBYTE PRESENTED IN V23 STAGING] "
    "V22 presented expression x-64 (P_Ign_Degrees_RawMinus64_Bit7Preserving) as provisional degrees. "
    "WO90366 shows the reader/scheduler path participates in ignition scheduling but does NOT prove that "
    "the map cell payload is direct spark advance in degrees; the x-64 degree display is not target-proven scaling "
    "and is flagged/unproven here. Preserve 16x16 UBYTE geometry, X axis 0x0E4AC and Y axis 0x0E4BC raw contract, "
    "and bit-7 carry from the sampled P00 corner (not interpolated as a numeric component). "
    "Reader contract: row query UWORD FFFF85B2 vs 4x stored 0x0E4BC breakpoints; column query UBYTE FFFF849A "
    "or constant 0xFF vs raw 0x0E4AC breakpoints. Map data-value semantics remain unresolved."
)


def _indent_for_table_child(elem: ET.Element, child: ET.Element) -> None:
    children = list(elem)
    if len(children) <= 1:
        child.tail = "\n    "
    else:
        prev = children[-2]
        prev.tail = "\n      "
        child.tail = "\n    "


def _scaling_attrib(name: str, stype: str, endian: str) -> Dict[str, str]:
    return {
        "name": name,
        "units": "raw",
        "expression": "x",
        "to_byte": "x",
        "format": "0",
        "fineincrement": "1",
        "coarseincrement": "5",
        "storagetype": stype,
        "endian": endian,
    }


def _lookup_wo90366_spec(addr_int: int):
    for mapping in (wo90358.WO90366_NEW_PLACEMENTS, wo90358.WO90366_NEW_SCALARS):
        for key, spec in mapping.items():
            if int(key, 16) == addr_int:
                return key, spec
    return None, None


def _insert_table_sorted(rom_el: ET.Element, new_tbl: ET.Element, addr: int) -> None:
    for child in list(rom_el):
        if child.tag != "table":
            continue
        try:
            c_addr = int((child.attrib.get("storageaddress") or "0x0").strip(), 16)
        except ValueError:
            continue
        if c_addr > addr:
            rom_el.insert(list(rom_el).index(child), new_tbl)
            return
    rom_el.append(new_tbl)


def _build_new_placement_table(spec: Dict[str, object], rom_bytes: bytes) -> ET.Element:
    addr_int = int(str(spec["address"]), 16)
    byte_len = int(spec["byte_length"])
    payload = rom_bytes[addr_int:addr_int + byte_len]
    if payload.hex().upper() != str(spec["target_bytes_hex"]).upper():
        raise ValueError(f"Target payload mismatch while serializing WO90366 placement {spec['address']}")
    tbl = ET.Element("table", {
        "name": str(spec["name"]),
        "category": str(spec["category"]),
        "type": str(spec["display_type"]),
        "scaling": str(spec["scaling_name"]),
        "storageaddress": str(spec["address"]),
        "storagetype": str(spec["storage_type"]),
        "endian": str(spec["endian"]),
        "sizey": str(spec["dim_y"]),
    })
    sc = ET.SubElement(tbl, "scaling", _scaling_attrib(str(spec["scaling_name"]), str(spec["storage_type"]), str(spec["endian"])))
    sc.tail = "\n      "
    axis = ET.SubElement(tbl, "table", {
        "name": str(spec["static_y_axis_name"]),
        "type": "Static Y Axis",
        "scaling": str(spec["scaling_name"]),
        "storagetype": str(spec["storage_type"]),
        "endian": str(spec["endian"]),
        "sizey": str(len(spec["grid"])),  # type: ignore[arg-type]
    })
    axis_sc = ET.SubElement(axis, "scaling", _scaling_attrib(str(spec["scaling_name"]), str(spec["storage_type"]), str(spec["endian"])))
    axis_sc.tail = "\n        "
    grid = list(spec["grid"])  # type: ignore[arg-type]
    for i, value in enumerate(grid):
        data = ET.SubElement(axis, "data")
        data.text = str(value)
        data.tail = "\n      " if i == len(grid) - 1 else "\n        "
    axis.tail = "\n      "
    desc = ET.SubElement(tbl, "description")
    desc.text = str(spec["description"])
    desc.tail = "\n    "
    return tbl


def _build_new_scalar_table(spec: Dict[str, object], rom_bytes: bytes) -> ET.Element:
    addr_int = int(str(spec["address"]), 16)
    payload = rom_bytes[addr_int:addr_int + 1]
    if payload.hex().upper() != str(spec["target_bytes_hex"]).upper():
        raise ValueError(f"Target byte mismatch while serializing WO90366 scalar {spec['address']}")
    tbl = ET.Element("table", {
        "name": str(spec["name"]),
        "category": str(spec["category"]),
        "type": "1D",
        "scaling": str(spec["scaling_name"]),
        "storageaddress": str(spec["address"]),
        "storagetype": str(spec["storage_type"]),
        "endian": str(spec["endian"]),
        "sizex": "1",
        "sizey": "1",
    })
    sc = ET.SubElement(tbl, "scaling", _scaling_attrib(str(spec["scaling_name"]), str(spec["storage_type"]), "big"))
    sc.tail = "\n      "
    desc = ET.SubElement(tbl, "description")
    desc.text = str(spec["description"])
    desc.tail = "\n    "
    return tbl


def _replace_scaling_with_raw(tbl: ET.Element) -> None:
    old = tbl.find("./scaling")
    raw = ET.Element("scaling", _scaling_attrib("Raw_UBYTE", "uint8", "big"))
    raw.tail = "\n      "
    if old is not None:
        idx = list(tbl).index(old)
        tbl.remove(old)
        tbl.insert(idx, raw)
    else:
        tbl.insert(0, raw)
    tbl.set("scaling", "Raw_UBYTE")


def _write_tsv(path: Path, fields: Sequence[str], rows: Sequence[Dict[str, object]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(fields), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r.get(k, "") for k in fields})


def _load_ncfc_candidate_match_report(path: Path, *, target_rom_sha256: str) -> dict:
    """Load a target-pinned exploratory NCFC sidecar; never convert candidates to V23 objects."""
    raw = path.read_bytes()
    doc = json.loads(raw.decode("utf-8"))
    if doc.get("schema") != "nissan-sh705x-exploratory-corpus-matches-v1":
        raise ValueError(f"Unsupported NCFC candidate report schema: {doc.get('schema')!r}")
    if str(doc.get("target_rom_sha256") or "").lower() != target_rom_sha256.lower():
        raise ValueError("NCFC candidate report target ROM SHA-256 does not match V23 target ROM")
    layer = doc.get("ncfc_near_match_layer") or {}
    if layer.get("schema") != "nissan-ncfc-bounded-near-match-layer-v1":
        raise ValueError("NCFC candidate report is missing the bounded near-match layer")
    if str(layer.get("target_rom_sha256") or "").lower() != target_rom_sha256.lower():
        raise ValueError("NCFC near-match layer target ROM SHA-256 does not match V23 target ROM")
    queries = doc.get("ncfc_candidate_queries")
    if not isinstance(queries, list):
        raise ValueError("NCFC candidate report ncfc_candidate_queries must be a list")
    for index, item in enumerate(queries):
        if not isinstance(item, dict):
            raise ValueError(f"NCFC candidate query {index} is not an object")
        support = item.get("ncfc_federated_support")
        if not isinstance(support, dict):
            raise ValueError(f"NCFC candidate query {index} has no federated support record")
    for field in ("cell_motif_matches", "scalar_value_matches"):
        rows = doc.get(field, [])
        if not isinstance(rows, list):
            raise ValueError(f"NCFC candidate report {field} must be a list")
        for index, item in enumerate(rows):
            if not isinstance(item, dict):
                raise ValueError(f"NCFC candidate report {field}[{index}] is not an object")
    return {
        "document": doc,
        "sha256": norm.sha256_bytes(raw),
        "byte_length": len(raw),
        "query_count": len(queries),
        "layer": layer,
    }


def _ncfc_candidate_fingerprint_rows(report: dict, *, evidence_ref: str) -> List[Dict[str, object]]:
    """Render read-only NCFC/shape evidence; deliberately leave V23 object_address blank."""
    doc = report["document"]
    rows: List[Dict[str, object]] = [{
        "object_address": "",
        "fingerprint_id": "NCFC-BOUNDED-NEAR-MATCH-LAYER",
        "family": "federated NCFC support",
        "match_class": "READ_ONLY_CANDIDATE_SIDECAR",
        "confidence": "TARGET_ROM_SHA256_PINNED",
        "status": "SIDECAR_ATTACHED_NO_V23_OBJECT_BINDING",
        "evidence_ref": evidence_ref,
        "note": (
            f"target_sha256={doc.get('target_rom_sha256')}; "
            f"candidate_queries={report['query_count']}; "
            "no candidate-to-V23 object join, XML insertion, or promotion performed"
        ),
    }]
    partition_names = ("frozen_full_geometry", "live_full_geometry", "independent_layout")
    for query in doc.get("ncfc_candidate_queries") or []:
        support = query.get("ncfc_federated_support") or {}
        geometry = support.get("geometry_support") or {}
        counts = geometry.get("partition_match_counts") or {}
        target_ref = (
            f"candidate_id={query.get('target_candidate_id') or 'UNSPECIFIED'};"
            f"address={query.get('target_address_hex') or 'UNSPECIFIED'};"
            f"address_space={query.get('target_address_space') or 'UNSPECIFIED'};"
            f"geometry={query.get('geometry_hypothesis_id') or 'UNSPECIFIED'}"
        )
        for partition in partition_names:
            summary = counts.get(partition) or {}
            count = int(summary.get("match_count_before_cap") or 0)
            if count <= 0:
                continue
            matches = ((geometry.get("partition_matches") or {}).get(partition) or [])
            rows.append({
                "object_address": "",
                "fingerprint_id": "NCFC-GEOMETRY-SUPPORT",
                "family": partition,
                "match_class": "PARTITION_GEOMETRY_HYPOTHESIS",
                "confidence": "STRUCTURAL_FIELDS_ONLY",
                "contradictions": "",
                "status": "UNMAPPED_CANDIDATE_NOT_V23_OBJECT",
                "evidence_ref": evidence_ref,
                "note": (
                    f"{target_ref}; partition_match_count={count}; "
                    f"profiles_returned={len(matches)}; "
                    f"matches_truncated={bool(summary.get('matches_truncated'))}; "
                    "partition prevalence is separate and is not object identity"
                ),
            })
        payload = support.get("exact_payload_support") or {}
        label = payload.get("xml_label_hypothesis")
        if label:
            rows.append({
                "object_address": "",
                "fingerprint_id": "NCFC-EXACT-PAYLOAD-XML-LABEL",
                "family": "XML payload crosswalk",
                "match_class": "EXACT_PAYLOAD_LABEL_HYPOTHESIS",
                "confidence": "EXACT_TARGET_PAYLOAD_SHA256_AND_LENGTH",
                "contradictions": "",
                "status": "DONOR_LABEL_ONLY_NOT_TARGET_NAME",
                "evidence_ref": evidence_ref,
                "note": (
                    f"{target_ref}; candidate_names={';'.join(label.get('candidate_names') or [])}; "
                    "crosswalk provenance is not target semantic proof"
                ),
            })
    for match in doc.get("shape_only_matches") or []:
        top = (match.get("matches") or [{}])[0]
        source = top.get("source") or {}
        rows.append({
            "object_address": "",
            "fingerprint_id": "TEMPLATE-NORMALIZED-VALUE-SHAPE",
            "family": "template-library value/derivative/axis hypothesis",
            "match_class": str(top.get("pattern_classification") or "SHAPE_ONLY_HYPOTHESIS"),
            "confidence": f"pearson_r={top.get('pearson_r')}; slope_sign={top.get('slope_sign_agreement')}",
            "contradictions": "",
            "status": "DONOR_SHAPE_HYPOTHESIS_ONLY",
            "evidence_ref": evidence_ref,
            "note": (
                f"candidate={match.get('target_address_hex') or 'UNSPECIFIED'};"
                f"geometry={match.get('geometry_hypothesis_id') or 'UNSPECIFIED'};"
                f"donor={source.get('name') or 'UNNAMED'};"
                f"source_id={source.get('source_id') or 'UNSPECIFIED'}; "
                "no target object, label, scaling or XML promotion inferred"
            ),
        })
    layer = doc.get("ncfc_near_match_layer") or {}
    cell_matches = doc.get("cell_motif_matches") or []
    cell_query_count = int(layer.get("cell_motif_geometry_query_count") or 0)
    cell_unavailable_count = int(
        layer.get("cell_motif_unavailable_due_to_coarse_donor_profile_count") or 0
    )
    if cell_query_count or cell_unavailable_count:
        rows.append({
            "object_address": "",
            "fingerprint_id": "CELL-MOTIF-ACCOUNTING",
            "family": "dimension-preserving 16-cell neighbour motif",
            "match_class": "READ_ONLY_CELL_MOTIF_COVERAGE",
            "confidence": "NORMALIZED_CELL_VALUES_AND_DIMENSION_STRIDE_NEIGHBOURS",
            "contradictions": "",
            "status": "CELL_MOTIF_ACCOUNTING_RECORDED",
            "evidence_ref": evidence_ref,
            "note": (
                f"eligible_16_cell_queries={cell_query_count}; "
                f"matched_candidate_geometries={len(cell_matches)}; "
                f"16_cell_queries_without_donor_match={layer.get('cell_motif_no_donor_match_candidate_count', 0)}; "
                f"constant_16_cell_candidates={layer.get('cell_motif_constant_target_count', 0)}; "
                f"larger_2d_candidates_not_comparable={cell_unavailable_count}; "
                "larger surfaces are not reconstructed from the donor KB's 16 sampled values; "
                "no X/Y orientation, units, target object identity or XML promotion inferred"
            ),
        })
    for match in cell_matches:
        for hypothesis in match.get("matches") or []:
            source = hypothesis.get("source") or {}
            rows.append({
                "object_address": "",
                "fingerprint_id": "CELL-MOTIF-16",
                "family": "dimension-preserving serialized-cell neighbour motif",
                "match_class": str(hypothesis.get("pattern_classification") or "CELL_MOTIF_HYPOTHESIS"),
                "confidence": f"cell_motif_score={hypothesis.get('cell_motif_score')}",
                "contradictions": "",
                "status": "DONOR_CELL_MOTIF_HYPOTHESIS_ONLY",
                "evidence_ref": evidence_ref,
                "note": (
                    f"candidate={match.get('target_address_hex') or 'UNSPECIFIED'};"
                    f"geometry={match.get('geometry_hypothesis_id') or 'UNSPECIFIED'};"
                    f"donor={source.get('name') or 'UNNAMED'};"
                    f"source_id={source.get('source_id') or 'UNSPECIFIED'};"
                    f"source_rom_sha256={source.get('source_rom_sha256') or 'UNSPECIFIED'}; "
                    "16 cells fully represented in normalized sample; physical axis orientation and semantic role unresolved"
                ),
            })
    scalar_candidates = doc.get("scalar_value_matches") or []
    if scalar_candidates:
        rows.append({
            "object_address": "",
            "fingerprint_id": "SCALAR-VALUE-ACCOUNTING",
            "family": "raw scalar donor-value comparison",
            "match_class": "READ_ONLY_SCALAR_CANDIDATE_COVERAGE",
            "confidence": "SAME_STORAGE_RAW_VALUE_ONLY",
            "contradictions": "",
            "status": "SCALAR_VALUE_ACCOUNTING_RECORDED",
            "evidence_ref": evidence_ref,
            "note": (
                f"candidate_count={len(scalar_candidates)}; "
                f"status_counts={json.dumps(doc.get('scalar_value_status_counts') or {}, sort_keys=True)}; "
                "scalar values are previews from the target scalar-candidate provider; "
                "exact/adjacent donor values are not table identity or definition transfer"
            ),
        })
    for scalar in scalar_candidates:
        exact = scalar.get("exact_matches") or []
        adjacent = scalar.get("adjacent_value_matches") or []
        exact_text = ";".join(
            f"{item.get('name') or 'UNNAMED'}@{item.get('source_id') or 'UNSPECIFIED'}"
            for item in exact
        )
        adjacent_text = ";".join(
            f"{item.get('name') or 'UNNAMED'}:{item.get('raw_value_delta')}@{item.get('source_id') or 'UNSPECIFIED'}"
            for item in adjacent
        )
        rows.append({
            "object_address": "",
            "fingerprint_id": "SCALAR-RAW-VALUE",
            "family": "raw scalar value donor comparison",
            "match_class": (
                "EXACT_RAW_SCALAR_VALUE" if exact else
                "ADJACENT_RAW_VALUE_PLUS_MINUS_ONE" if adjacent else
                "NO_RAW_SCALAR_VALUE_MATCH"
            ),
            "confidence": "SAME_STORAGE_RAW_VALUE_ONLY",
            "contradictions": "",
            "status": str(scalar.get("status") or "UNRESOLVED"),
            "evidence_ref": evidence_ref,
            "note": (
                f"candidate={scalar.get('target_address_hex') or 'UNSPECIFIED'};"
                f"address_space={scalar.get('target_address_space') or 'UNSPECIFIED'};"
                f"usage={scalar.get('target_usage_class') or 'UNSPECIFIED'};"
                f"storage={scalar.get('target_storage') or 'UNRESOLVED'};"
                f"raw_value={scalar.get('target_raw_value')};"
                f"exact_matches={scalar.get('exact_value_match_count_before_cap', len(exact))};"
                f"adjacent_matches={scalar.get('adjacent_value_match_count_before_cap', len(adjacent))};"
                f"exact_donors={exact_text};adjacent_donors={adjacent_text}; "
                "raw-value similarity is not table identity, semantics or a definition transfer"
            ),
        })
    external = (
        (doc.get("federated_structural_corpus") or {}).get(
            "external_reference_cohort_expected_geometry"
        ) or {}
    )
    if external:
        rows.append({
            "object_address": "",
            "fingerprint_id": "MR20-EXTERNAL-REFERENCE-COHORT",
            "family": "MR20 SH705828N cross-generation structural reference",
            "match_class": "EXPECTED_GEOMETRY_COVERAGE_SUMMARY",
            "confidence": "STRUCTURAL_FIELDS_ONLY_CROSS_GENERATION",
            "contradictions": "",
            "status": str(external.get("status") or "UNAVAILABLE"),
            "evidence_ref": evidence_ref,
            "note": (
                f"target_cpu={external.get('target_processor_profile')}; "
                f"reference_cpu={external.get('reference_processor_profile')}; "
                f"reference_images={external.get('reference_image_count')}; "
                f"expected_geometry={external.get('expected_geometry_count')}; "
                f"strict_present={external.get('strict_geometry_present_count')}; "
                f"partial_only={external.get('partial_reference_only_count')}; "
                f"not_observed={external.get('not_observed_by_scanner_count')}; "
                f"insufficient_scanner={external.get('insufficient_scanner_geometry_count')}; "
                f"insufficient_expected_profiles={external.get('insufficient_expected_geometry_profile_count')}; "
                "cross-generation structural-only; not processor compatibility, "
                "semantic equivalence, target object identity or XML promotion"
            ),
        })
        for expected in external.get("rows") or []:
            geometry_key = expected.get("geometry_key") or []
            reference_labels = sorted({
                str(label)
                for image in expected.get("reference_images") or []
                for label in (image.get("labels") or [])
                if label
            })
            strict_hits = [
                {
                    "candidate_id": hit.get("candidate_id"),
                    "geometry_variant_index": hit.get("geometry_variant_index"),
                    "target_address_label": hit.get("target_address_label"),
                    "also_matches_external_profile_count": hit.get("also_matches_external_profile_count"),
                    "external_profile_match_is_ambiguous": hit.get("external_profile_match_is_ambiguous"),
                }
                for hit in expected.get("strict_candidate_matches") or []
            ]
            partial_hits = [
                {
                    "candidate_id": hit.get("candidate_id"),
                    "geometry_variant_index": hit.get("geometry_variant_index"),
                    "target_address_label": hit.get("target_address_label"),
                    "missing_expected_fields": hit.get("missing_expected_fields"),
                }
                for hit in expected.get("partial_candidate_matches") or []
            ]
            detail = {
                "target_processor_profile": external.get("target_processor_profile"),
                "reference_processor_profile": external.get("reference_processor_profile"),
                "comparison_policy": external.get("comparison_policy"),
                "geometry_key": geometry_key,
                "distinct_reference_rom_count": expected.get("distinct_reference_rom_count"),
                "reference_labels": reference_labels,
                "status_before_profile_overlap_check": expected.get("status_before_profile_overlap_check"),
                "strict_candidate_matches": strict_hits,
                "partial_candidate_matches": partial_hits,
                "strict_candidate_profile_overlap_match_count": expected.get("strict_candidate_profile_overlap_match_count"),
                "semantic_equivalence_asserted": False,
                "target_object_identity_proven": False,
            }
            rows.append({
                "object_address": "",
                "fingerprint_id": "MR20-EXPECTED-GEOMETRY",
                "family": "MR20 SH705828N cross-generation structural reference",
                "match_class": "EXPECTED_GEOMETRY_STRUCTURAL_COVERAGE",
                "confidence": "STRUCTURAL_FIELDS_ONLY_CROSS_GENERATION",
                "contradictions": "",
                "status": str(expected.get("status_before_profile_overlap_check") or "UNRESOLVED"),
                "evidence_ref": evidence_ref,
                "note": json.dumps(detail, sort_keys=True, separators=(",", ":")),
            })
    registry = doc.get("donor_source_registry") or {}
    mr20_registry = registry.get("mr20_structural_reference") or {}
    if mr20_registry:
        included = mr20_registry.get("included_references") or []
        sensitivity = mr20_registry.get("sensitivity_only_references") or []
        rows.append({
            "object_address": "", "fingerprint_id": "MR20-REFERENCE-POPULATION",
            "family": "MR20 SH705828N source population",
            "match_class": "PINNED_COHORT_MEMBERSHIP",
            "confidence": "MANIFEST_MEMBERSHIP_ONLY_CROSS_GENERATION",
            "contradictions": "", "status": str(mr20_registry.get("status") or "UNAVAILABLE"),
            "evidence_ref": evidence_ref,
            "note": (
                f"included_reference_count={mr20_registry.get('included_reference_count', len(included))}; "
                f"included_rom_ids={','.join(str(item.get('rom_id')) for item in included)}; "
                f"sensitivity_only_count={mr20_registry.get('sensitivity_only_reference_count', len(sensitivity))}; "
                f"sensitivity_only_rom_ids={','.join(str(item.get('rom_id')) for item in sensitivity)}; "
                "BB13D/9AH3E are an inner same-FID control, not the full cohort; "
                "no sensitivity-only members; 3HN8A is HR12DE and outside the MR20 cohort; structural-only, not semantic equivalence or processor compatibility"
            ),
        })
    m4r_registry = registry.get("m4r_ems3110_relational") or {}
    if m4r_registry:
        counts = m4r_registry.get("counts") or {}
        target_join = m4r_registry.get("target_join") or {}
        crosswalk = m4r_registry.get("axis_crosswalk") or {}
        graph = m4r_registry.get("function_graph") or {}
        loader_inputs = m4r_registry.get("kb_loader_calibration_inputs") or {}
        loader_statuses = ";".join(
            f"{key}:{item.get('status') or 'UNRESOLVED'}:"
            f"file={(item.get('kb_loader_calibration') or {}).get('status') or 'MISSING'}"
            for key, item in sorted(loader_inputs.items())
        )
        loader_paths = ";".join(
            f"{key}:loader={(item.get('kb_loader_calibration') or {}).get('path') or 'UNKNOWN'}:"
            f"relational={item.get('relational_calibration_path') or 'UNKNOWN'}"
            for key, item in sorted(loader_inputs.items())
        )
        source_keys = m4r_registry.get("source_keys") or [
            str(item.get("source_key")) for item in m4r_registry.get("sources") or []
        ]
        rows.append({
            "object_address": "", "fingerprint_id": "M4R-RELATIONAL-EVIDENCE-COVERAGE",
            "family": "M4R EMS3110 cross-architecture source relationships",
            "match_class": "SOURCE_SCOPED_A2L_AND_TARGET_CROSSWALK",
            "confidence": "DONOR_DECLARATIONS_AND_STRUCTURAL_CANDIDATES_ONLY",
            "contradictions": "", "status": str(m4r_registry.get("status") or "UNAVAILABLE"),
            "evidence_ref": evidence_ref,
            "note": (
                f"source_keys={','.join(source_keys)}; "
                f"relational_records={counts.get('relational_records')}; characteristics={counts.get('characteristics')}; "
                f"measurements={counts.get('measurements')}; axis_pts={counts.get('axis_pts')}; "
                f"functions={counts.get('functions')}; target_join_rows={target_join.get('rows')}; "
                f"target_addresses_joined={target_join.get('target_addresses_joined')}; "
                f"axis_crosswalk_pairs={crosswalk.get('pair_rows')}; "
                f"reader_context_axes={crosswalk.get('target_axes_with_reader_context')}; "
                f"graph_status={graph.get('status')}; graph_edges={graph.get('edge_count')}; "
                f"function_def_edges={graph.get('function_definition_edge_count')}; "
                f"function_ref_edges={graph.get('function_reference_edge_count')}; "
                f"source_inputs_verified={m4r_registry.get('source_inputs_verified')}; "
                f"kb_loader_container_statuses={loader_statuses}; "
                f"kb_loader_vs_relational_paths={loader_paths}; "
                "M4R-746/M4R-712 are correlated variants; EMS3110 is cross-architecture; "
                "A2L declarations are not runtime flow; no address, units, scaling or semantics transferred"
            ),
        })
    five_registry = registry.get("nissan_five_a2l_strata") or {}
    if five_registry:
        source_labels = [
            f"{item.get('source_key')}:{item.get('compatibility_partition')}"
            for item in five_registry.get("sources") or []
        ]
        rows.append({
            "object_address": "", "fingerprint_id": "NISSAN-FIVE-A2L-STRATA",
            "family": "Nissan/Renault A2L donor source strata",
            "match_class": "SOURCE_REGISTRY_NOT_A_SINGLE_VOTE_POOL",
            "confidence": "SOURCE_IDENTITY_AND_COMPATIBILITY_PARTITIONS",
            "contradictions": "", "status": str(five_registry.get("status") or "UNAVAILABLE"),
            "evidence_ref": evidence_ref,
            "note": (
                f"logical_source_count={five_registry.get('logical_source_count')}; "
                f"sources={','.join(source_labels)}; "
                "M4R cross-arch, JUKE/V6 SH7058RFCC and V4Y713 SH7058FCC remain separate; "
                "source membership is not semantic corroboration"
            ),
        })
    return rows


def build_v23_staging_preview(
    *,
    out_dir: Path,
    normalizer_dir: Path,
    rom_path: Path = norm.DEFAULT_ROM,
    v22_xml_path: Path = norm.DEFAULT_V22_XML,
    reader_source_path: Path = PINNED_V22_READER_SOURCE,
    calibrations_dir: Path = norm.DEFAULT_CALIBRATIONS_DIR,
    wo90358_mode: bool = False,
    reconcile_report_path: Optional[Path] = None,
    reconcile_report: Optional[dict] = None,
    ncfc_candidate_match_report_path: Optional[Path] = None,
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
    promoted_count = norm_manifest.get("counts", {}).get("promoted_pending_gate", 0)
    if promoted_count != 0 and not wo90358_mode:
        raise ValueError("Unexpected new-table promotion count != 0; explicit Gate 2 serializer review required")

    reconcile_doc: Optional[dict] = reconcile_report
    if wo90358_mode and reconcile_doc is None:
        if reconcile_report_path is not None and reconcile_report_path.is_file():
            reconcile_doc = json.loads(reconcile_report_path.read_text(encoding="utf-8"))
        else:
            reconcile_doc = wo90358.reconcile_v23_inventory(
                wo90358.DEFAULT_INVENTORY,
                v22_xml=v22_xml_path,
                trace_files=[wo90358.ROOT / p for p in wo90358.TRACE_FILES_DEFAULT],
                target_rom=rom_path,
            )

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
        if wo90358_mode:
            staging_note = (
                "STAGING PREVIEW ONLY (WO90358/WO90366) — NOT FOR RELEASE OR TUNING USE. "
                "Baseline V22 untouched; includes WO90366 target-local missing placement 0x10AA4, "
                "raw scalars 0x87C6/0x8811/0x88CE, raw UBYTE presentation with x-64 ignition degree "
                "scaling flagged unproven, and WO90301-WO90303 description updates. EL91A benchmark deferred."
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
            "wo_ref": upd["wo_ref"],
            "evidence_ref": upd["evidence_ref"],
            "change_kind": upd["change_kind"],
            "is_target_proof": upd["is_target_proof"],
            "old_description_sha256": norm.sha256_bytes(old_desc.encode("utf-8")),
            "new_description_sha256": norm.sha256_bytes(upd["description"].encode("utf-8")),
            "disposition": "APPLIED_AUDITED_DESCRIPTION_UPDATE",
        })

    if len(applied_changes) != len(AUDITED_DESCRIPTION_UPDATES):
        missing = sorted(set(updates_by_addr) - {c["storageaddress"].upper() for c in applied_changes})
        raise ValueError(f"Failed to apply all audited V22 description updates; missing={missing}")

    new_tables_count = 0
    if wo90358_mode:
        # Additional WO90366 annotations on existing V22 objects (append to existing description).
        annot_by_upper = {k.upper(): v for k, v in WO90358_DESCRIPTION_ANNOTATIONS.items()}
        ignition_upper = {a.upper() for a in IGNITION_X64_ADDRESSES}
        for tbl in rom_el.findall("./table"):
            sa = (tbl.attrib.get("storageaddress") or "").strip().upper()
            if sa not in annot_by_upper:
                continue
            ann = annot_by_upper[sa]
            desc_el = tbl.find("./description")
            old_desc = (desc_el.text or "") if desc_el is not None else ""
            if desc_el is None:
                desc_el = ET.Element("description")
                tbl.append(desc_el)
                _indent_for_table_child(tbl, desc_el)
            new_desc = (old_desc + ann["description"]).strip()
            desc_el.text = new_desc
            applied_changes.append({
                "storageaddress": sa,
                "table_name": tbl.attrib.get("name", ""),
                "wo_ref": ann["wo_ref"],
                "evidence_ref": ann["evidence_ref"],
                "change_kind": ann["change_kind"],
                "is_target_proof": ann["is_target_proof"],
                "old_description_sha256": norm.sha256_bytes(old_desc.encode("utf-8")),
                "new_description_sha256": norm.sha256_bytes(new_desc.encode("utf-8")),
                "disposition": "APPLIED_WO90366_ANNOTATION",
            })

        # Ignition x-64 scaling flag: present raw UBYTE and flag x-64 degrees as unproven.
        for tbl in rom_el.findall("./table"):
            sa = (tbl.attrib.get("storageaddress") or "").strip().upper()
            if sa not in ignition_upper:
                continue
            old_scaling = tbl.attrib.get("scaling", "")
            old_desc_el = tbl.find("./description")
            old_desc = (old_desc_el.text or "") if old_desc_el is not None else ""
            _replace_scaling_with_raw(tbl)
            desc_el = tbl.find("./description")
            if desc_el is None:
                desc_el = ET.Element("description")
                tbl.append(desc_el)
                _indent_for_table_child(tbl, desc_el)
            desc_el.text = IGNITION_X64_DESCRIPTION
            applied_changes.append({
                "storageaddress": sa,
                "table_name": tbl.attrib.get("name", ""),
                "wo_ref": "WO90366",
                "evidence_ref": "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md",
                "change_kind": f"WO90366_FLAG_X_MINUS_64_DEGREE_SCALING_UNPROVEN ({old_scaling} -> Raw_UBYTE)",
                "is_target_proof": "false",
                "old_description_sha256": norm.sha256_bytes(old_desc.encode("utf-8")),
                "new_description_sha256": norm.sha256_bytes(IGNITION_X64_DESCRIPTION.encode("utf-8")),
                "disposition": "APPLIED_WO90366_SCALING_FLAG_AND_DESCRIPTION",
            })

        # Emit target-verified promoted WO90366 candidates as new raw XML objects.
        if promoted_count:
            cand_path = normalizer_dir / "candidate_records.jsonl"
            if not cand_path.is_file():
                raise FileNotFoundError(f"Missing normalizer candidate records: {cand_path}")
            promoted_ids: set[str] = set()
            with (normalizer_dir / "promotion_ledger.tsv").open("r", encoding="utf-8", newline="") as fh:
                for row in csv.DictReader(fh, delimiter="\t"):
                    promoted_ids.add(row["candidate_id"])
            rom_bytes = rom_path.read_bytes()
            emitted: List[tuple[int, ET.Element, dict]] = []
            for line in cand_path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                rec = json.loads(line)
                if rec.get("candidate_id") not in promoted_ids:
                    continue
                addr_int = int(rec["object"]["start"])
                addr, spec = _lookup_wo90366_spec(addr_int)
                if addr is not None and addr in wo90358.WO90366_NEW_PLACEMENTS:
                    tbl = _build_new_placement_table(spec, rom_bytes)
                    row = {
                        "storageaddress": str(spec["address"]),
                        "table_name": str(spec["name"]),
                        "wo_ref": "WO90366",
                        "evidence_ref": "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md",
                        "change_kind": "WO90366_NEW_TARGET_LOCAL_16X1_UWORD_PLACEMENT",
                        "is_target_proof": "true",
                        "old_description_sha256": "",
                        "new_description_sha256": norm.sha256_bytes(str(spec["description"]).encode("utf-8")),
                        "disposition": "ADDED_NEW_WO90366_RAW_TABLE",
                        "object_scope": "NEW_WO90366_TABLE",
                    }
                elif addr is not None and addr in wo90358.WO90366_NEW_SCALARS:
                    tbl = _build_new_scalar_table(spec, rom_bytes)
                    row = {
                        "storageaddress": str(spec["address"]),
                        "table_name": str(spec["name"]),
                        "wo_ref": "WO90366",
                        "evidence_ref": "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md",
                        "change_kind": "WO90366_NEW_TARGET_VERIFIED_RAW_SCALAR",
                        "is_target_proof": "true",
                        "old_description_sha256": "",
                        "new_description_sha256": norm.sha256_bytes(str(spec["description"]).encode("utf-8")),
                        "disposition": "ADDED_NEW_WO90366_RAW_SCALAR",
                        "object_scope": "NEW_WO90366_SCALAR",
                    }
                else:
                    raise ValueError(
                        f"Unsupported promoted candidate outside WO90366 target-local findings: {addr} {rec.get('candidate_id')}"
                    )
                emitted.append((addr_int, tbl, row))
            if len(emitted) != promoted_count:
                raise ValueError(
                    f"Promoted ledger count {promoted_count} != serialized WO90366 objects {len(emitted)}"
                )
            for addr_int, tbl, row in sorted(emitted, key=lambda x: x[0]):
                _insert_table_sorted(rom_el, tbl, addr_int)
                applied_changes.append(row)
                new_tables_count += 1

    preview_xml_path = out_dir / "EL19A_SH7058_tunable_v23.preview.xml"
    xml_body = ET.tostring(root, encoding="unicode")
    staging_banner = (
        f"<!-- {STAGING_MODEL_TAG} | WO90309 staging preview built deterministically from "
        f"V22 SHA-256 {PINNED_V22_XML_SHA256} -->\n"
    )
    if wo90358_mode:
        staging_banner = (
            f"<!-- {STAGING_MODEL_TAG} | WO90358/WO90366 staging completion preview built deterministically "
            f"from V22 SHA-256 {PINNED_V22_XML_SHA256}; EL91A calibration deferred -->\n"
        )
    preview_xml_path.write_bytes(("<?xml version='1.0' encoding='utf-8'?>\n" + staging_banner + xml_body + "\n").encode("utf-8"))

    # Copy deterministic quarantine ledger & emit preview promotion/change ledger
    quar_src = normalizer_dir / "rejection_quarantine_ledger.tsv"
    quar_dst = out_dir / "rejection_quarantine_ledger.tsv"
    if quar_src.resolve() != quar_dst.resolve():
        quar_dst.write_bytes(quar_src.read_bytes())

    promo_ledger_path = out_dir / "promotion_ledger.tsv"
    promo_cols = [
        "object_scope", "storageaddress", "table_name", "change_kind",
        "wo_ref", "evidence_ref", "is_target_proof", "disposition",
        "old_description_sha256", "new_description_sha256",
    ]
    with promo_ledger_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=promo_cols, delimiter="\t", lineterminator="\n")
        w.writeheader()
        for ch in sorted(applied_changes, key=lambda x: (int(x["storageaddress"], 16), x.get("change_kind", ""))):
            w.writerow({
                "object_scope": ch.get("object_scope", "EXISTING_V22_DESCRIPTION"),
                **{k: ch.get(k, "") for k in promo_cols if k != "object_scope"},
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
        "# EL19A V23 Staging Preview — Change Summary (WO90358/WO90366)" if wo90358_mode
        else "# EL19A V23 Staging Preview — Change Summary (WO90309)",
        "",
        f"- **Staging tag:** `{STAGING_MODEL_TAG}`",
        f"- **Target ROM:** `{rom_path.name}` (SHA-256 `{rom_meta['sha256']}`)",
        f"- **Pinned V22 baseline (untouched):** `EL19A_SH7058_tunable_v22.xml` (SHA-256 `{v22_sha}`)",
        f"- **XML audit result:** `valid={xml_audit['valid']}`, `tables={xml_audit['summary']['table_count']}`, `axes={xml_audit['summary']['axis_count']}`, `errors={xml_audit['summary']['error_count']}`, `warnings={xml_audit['summary']['warning_count']}`",
        "",
        "## New-Object Additions vs Discovery Quarantine",
        f"- Normalizer input candidates (`out/v23_staging/{normalizer_dir.name}/`): `{norm_manifest['counts']['total_candidates']}`",
        f"- New objects promoted (`PROMOTION_PENDING_GATE`): `{promoted_count}`",
        f"- Held / quarantined (`rejection_quarantine_ledger.tsv`): `{norm_manifest['counts']['rejected_or_quarantined']}` (`0` silent drops)",
        "",
        "## Staging Description / HOLD / WO90366 Updates Applied",
        "",
        "| Address | Table Name | Kind | WO Ref | `is_target_proof` |",
        "|---|---|---|---|---|",
    ]
    for ch in sorted(applied_changes, key=lambda x: (int(x["storageaddress"], 16), x.get("change_kind", ""))):
        lines.append(
            f"| `{ch['storageaddress']}` | {ch['table_name']} | `{ch['change_kind']}` | `{ch['wo_ref']}` | `{ch['is_target_proof']}` |"
        )
    if wo90358_mode:
        lines.extend([
            "",
            "## WO90358 / WO90366 Notes",
            "- EL91A expected-positive package is absent; benchmark precision/recall is DEFERRED, not substituted with EM43A.",
            "- WO90366 corrections recorded: sub_5425C writes FFFF15C8+2*ch, not FFFF119C+2*ch; FFFF119C producer remains unresolved.",
            "- Ignition x-64 degree scaling is flagged unproven; raw UBYTE values and axis/bit-7 contract retained.",
        ])
    summary_md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    outputs_meta: Dict[str, object] = {
        "baseline_xml_copy": baseline_copy_meta,
        "preview_xml": norm.hash_file(preview_xml_path),
        "promotion_ledger_tsv": norm.hash_file(promo_ledger_path),
        "rejection_quarantine_ledger_tsv": norm.hash_file(quar_dst),
        "preview_xml_audit_json": norm.hash_file(audit_json_path),
        "change_summary_md": norm.hash_file(summary_md_path),
    }
    input_meta: Dict[str, object] = {
        "target_rom": rom_meta,
        "v22_xml": norm.hash_file(v22_xml_path),
        "v22_reader_source": norm.hash_file(reader_source_path),
        "normalizer_manifest": None,
    }
    # If the builder writes into the normalizer directory, preserve the normalizer
    # manifest before the final preview manifest replaces build_manifest.json.
    norm_manifest_meta_path = norm_manifest_path
    if norm_manifest_path.resolve() == (out_dir / "build_manifest.json").resolve():
        preserved = out_dir / "normalizer_build_manifest.json"
        preserved.write_bytes(norm_manifest_path.read_bytes())
        norm_manifest_meta_path = preserved
    input_meta["normalizer_manifest"] = norm.hash_file(norm_manifest_meta_path)

    ncfc_report: Optional[dict] = None
    ncfc_report_status = "NOT_SUPPLIED"
    if ncfc_candidate_match_report_path is not None:
        if not wo90358_mode:
            raise ValueError("NCFC candidate sidecar input is supported only in --wo90358 staging mode")
        if not ncfc_candidate_match_report_path.is_file():
            raise FileNotFoundError(f"Missing NCFC candidate report: {ncfc_candidate_match_report_path}")
        ncfc_report = _load_ncfc_candidate_match_report(
            ncfc_candidate_match_report_path,
            target_rom_sha256=rom_meta["sha256"],
        )
        ncfc_report_status = "ATTACHED_READ_ONLY"
        input_meta["ncfc_candidate_match_report"] = {
            **norm.hash_file(ncfc_candidate_match_report_path),
            "query_count": ncfc_report["query_count"],
        }

    validation_report: Optional[dict] = None
    if wo90358_mode:
        assert reconcile_doc is not None
        # Copy crosswalk/reconciliation artifacts into the run directory.
        crosswalk_path = out_dir / "consumer_object_crosswalk.tsv"
        wo90358.write_consumer_crosswalk_tsv(reconcile_doc, crosswalk_path)
        recon_out = out_dir / "wo90366_reconciliation.json"
        if not (reconcile_report_path is not None and recon_out.resolve() == reconcile_report_path.resolve()):
            recon_out.write_text(json.dumps(reconcile_doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")

        # promotion_delta.tsv: object/attribute changes, provisional operands and trace corrections.
        delta_rows: List[Dict[str, object]] = []
        for addr, spec in wo90358.WO90366_NEW_PLACEMENTS.items():
            delta_rows.append({
                "object_address": addr,
                "object_name": str(spec["name"]),
                "attribute": "object_definition",
                "old_status": "ABSENT_FROM_V22",
                "new_status": "V23_STAGING_RAW_16X1_UWORD_BE",
                "promotion_class": str(spec["promotion_class"]),
                "fingerprint_evidence": ("NCFC_SIDECAR_ATTACHED_READ_ONLY_NO_OBJECT_BINDING; EL91A_DEFERRED"
                    if ncfc_report is not None else "NOT_RUN_NCFC_CANDIDATE_SIDECAR_NOT_SUPPLIED; EL91A_PACKAGE_MISSING"),
                "target_evidence": "exact target bytes verified; 32-byte extent IN_BOUNDS; consumer call paths 0x372A8/0x767C8",
                "consumer_evidence": "; ".join(cp["path"] for cp in spec["consumer_paths"]),
                "contradictions": "none; distinct from adjacent 0x10AC4 constant surface",
                "rationale": "WO90366 target-local missing-placement path; consumer-confirmed branch-selected curve",
                "is_target_proof": "true",
            })
        for addr, spec in wo90358.WO90366_NEW_SCALARS.items():
            delta_rows.append({
                "object_address": addr,
                "object_name": str(spec["name"]),
                "attribute": "object_definition",
                "old_status": "ABSENT_FROM_V22",
                "new_status": "V23_STAGING_RAW_UBYTE_SCALAR",
                "promotion_class": str(spec["promotion_class"]),
                "fingerprint_evidence": ("NCFC_SIDECAR_ATTACHED_READ_ONLY_NO_OBJECT_BINDING; EL91A_DEFERRED"
                    if ncfc_report is not None else "NOT_RUN_NCFC_CANDIDATE_SIDECAR_NOT_SUPPLIED; EL91A_PACKAGE_MISSING"),
                "target_evidence": f"target byte {spec['target_bytes_hex']} verified; path/role established",
                "consumer_evidence": str(spec["consumer_path"]),
                "contradictions": "tunability unresolved; physical units unresolved where stated",
                "rationale": "WO90366 raw target scalar with exact description; no unit/tunability over-promotion",
                "is_target_proof": "true",
            })
        for addr in IGNITION_X64_ADDRESSES:
            delta_rows.append({
                "object_address": addr,
                "object_name": "Ignition Candidate Family (bit7 unresolved)",
                "attribute": "scaling_and_data_value_semantics",
                "old_status": "V22_PROVISIONAL_DEGREES_X_MINUS_64_DISPLAY",
                "new_status": "V23_RAW_UBYTE_WITH_X_MINUS_64_DEGREE_SCALING_FLAGGED_UNPROVEN",
                "promotion_class": "CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED",
                "fingerprint_evidence": ("NCFC_SIDECAR_ATTACHED_READ_ONLY_NO_OBJECT_BINDING; EL91A_DEFERRED"
                    if ncfc_report is not None else "NOT_RUN_NCFC_CANDIDATE_SIDECAR_NOT_SUPPLIED; EL91A_PACKAGE_MISSING"),
                "target_evidence": "reader/scheduler path and axes confirmed; map cell values not proven degrees",
                "consumer_evidence": "WO90357 sub_472DC -> sub_22CB8 -> sub_4410E -> sub_470CC -> sub_27720",
                "contradictions": "x-64 degree presentation not target-proven; bit7 carried from P00 corner",
                "rationale": "WO90366 section 3.4/action 5; retain raw UBYTE, geometry and axis contract",
                "is_target_proof": "false",
            })
        for addr in ("0x0FEE0", "0x10A84"):
            ann = WO90358_DESCRIPTION_ANNOTATIONS[addr]
            delta_rows.append({
                "object_address": addr,
                "object_name": "existing V22 object",
                "attribute": "description_annotation",
                "old_status": "V22_DESCRIPTION",
                "new_status": str(ann["change_kind"]),
                "promotion_class": "EXISTING_V22_MEMBERSHIP",
                "fingerprint_evidence": ("NCFC_SIDECAR_ATTACHED_READ_ONLY_NO_OBJECT_BINDING; EL91A_DEFERRED"
                    if ncfc_report is not None else "NOT_RUN_NCFC_CANDIDATE_SIDECAR_NOT_SUPPLIED; EL91A_PACKAGE_MISSING"),
                "target_evidence": "WO90366 target-side consumer reconciliation",
                "consumer_evidence": str(ann["evidence_ref"]),
                "contradictions": "none; geometry preserved",
                "rationale": str(ann["description"]).strip(),
                "is_target_proof": ann["is_target_proof"],
            })
        for op in wo90358.WO90366_PROVISIONAL_OPERANDS:
            delta_rows.append({
                "object_address": op["address"],
                "object_name": op["role"],
                "attribute": "operand_ledger",
                "old_status": "ABSENT_FROM_V22",
                "new_status": "PROVISIONAL_OPERAND_LEDGER_ONLY_NOT_EMITTED_IN_XML",
                "promotion_class": "PROVISIONAL",
                "fingerprint_evidence": ("NCFC_SIDECAR_ATTACHED_READ_ONLY_NO_OBJECT_BINDING; EL91A_DEFERRED"
                    if ncfc_report is not None else "NOT_RUN_NCFC_CANDIDATE_SIDECAR_NOT_SUPPLIED; EL91A_PACKAGE_MISSING"),
                "target_evidence": f"target value {op['target_value']}; {op['provisional_meaning']}",
                "consumer_evidence": op["disposition"],
                "contradictions": str(op["unresolved"]),
                "rationale": "WO90366 keeps raw provisional operands out of tunable XML definitions",
                "is_target_proof": "false",
            })
        for corr in wo90358.WO90366_TRACE_CORRECTIONS:
            delta_rows.append({
                "object_address": "FFFF119C/FFFF15C8",
                "object_name": str(corr["correction_id"]),
                "attribute": "consumer_trace_edge",
                "old_status": "WO90356_LABELED_FFFF119C_PLUS_2CH",
                "new_status": "CORRECTED_TO_FFFF15C8_PLUS_2CH",
                "promotion_class": "TRACE_CORRECTION",
                "fingerprint_evidence": "N/A",
                "target_evidence": str(corr["corrected_claim"]),
                "consumer_evidence": str(corr["evidence_ref"]),
                "contradictions": str(corr["unresolved_edge"]),
                "rationale": "WO90366 section 3.1 materially corrects the sub_5425C store destination",
                "is_target_proof": "true",
            })
        delta_fields = [
            "object_address", "object_name", "attribute", "old_status", "new_status",
            "promotion_class", "fingerprint_evidence", "target_evidence", "consumer_evidence",
            "contradictions", "rationale", "is_target_proof",
        ]
        delta_path = out_dir / "promotion_delta.tsv"
        _write_tsv(delta_path, delta_fields, delta_rows)

        # fingerprint_match_report.tsv: the NCFC sidecar is optional and read-only.
        fp_fields = [
            "object_address", "fingerprint_id", "family", "match_class", "confidence",
            "contradictions", "status", "evidence_ref", "note",
        ]
        fp_rows: List[Dict[str, object]] = (
            _ncfc_candidate_fingerprint_rows(
                ncfc_report,
                evidence_ref=str(ncfc_candidate_match_report_path),
            )
            if ncfc_report is not None else [{
                "object_address": "",
                "status": "NOT_RUN_NCFC_SIDECAR_NOT_SUPPLIED_EL91A_PACKAGE_DEFERRED",
                "evidence_ref": "CONTROL/WO90358.md; EVIDENCE/EL19A_V23_DEFINITION_WORKSTREAM.md",
                "note": "No target-pinned NCFC candidate sidecar supplied; EL91A expected-positive package remains unavailable. No donor/fingerprint promotion invented.",
            }]
        )
        for addr, spec in wo90358.WO90366_NEW_PLACEMENTS.items():
            fp_rows.append({
                "object_address": addr,
                "fingerprint_id": "WO90366-TARGET-LOCAL-16X1-UWORD",
                "family": "branch-selected lookup curve",
                "match_class": "target_local_exact_bytes",
                "confidence": "target_verified_structural",
                "status": "TARGET_LOCAL_ONLY",
                "evidence_ref": "EVIDENCE/WO90366_NEW_CALIBRATION_INPUTS.tsv",
                "note": "not a donor fingerprint match; physical domain unresolved",
            })
        for addr, spec in wo90358.WO90366_NEW_SCALARS.items():
            fp_rows.append({
                "object_address": addr,
                "fingerprint_id": "WO90366-TARGET-LOCAL-SCALAR",
                "family": "final-consumer operand",
                "match_class": "target_local_exact_bytes",
                "confidence": "target_verified_structural",
                "status": "TARGET_LOCAL_ONLY",
                "evidence_ref": "EVIDENCE/WO90366_NEW_CALIBRATION_INPUTS.tsv",
                "note": "raw scalar; physical units/tunability boundaries documented",
            })
        fp_path = out_dir / "fingerprint_match_report.tsv"
        _write_tsv(fp_path, fp_fields, fp_rows)

        # EL91A calibration report: explicitly deferred, no EM43A substitution.
        el91a_path = out_dir / "EL91A_tool_calibration_report.json"
        el91a_doc = {
            "schema": "wo90358_el91a_tool_calibration_report/v1",
            "status": "DEFERRED_MISSING_EL91A_PACKAGE",
            "primary_benchmark": "EL91A",
            "expected_positive_manifest_present": False,
            "el19a_rom_identity_substituted": False,
            "em43a_substituted": False,
            "profiles": ["precision_noise_minimizing", "sweet_spot", "recall_permissive"],
            "precision": None,
            "recall": None,
            "false_positive_examples": [],
            "false_negative_examples": [],
            "notes": [
                "EL91A ROM and expected-positive datapoint manifest are not present in the repository.",
                "WO90358 section 3C forbids EM43A substitution or manufactured expected positives.",
                "Target-side EL19A structural/consumer reconciliation completed; benchmark calibration remains open.",
            ],
            "historical_reference_only": "EM43A run #294 profiles remain historical comparison material only.",
        }
        el91a_path.write_text(json.dumps(el91a_doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")

        # validation_report.json
        failures: List[str] = []
        if not xml_audit.get("valid") or xml_audit["summary"]["error_count"] != 0:
            failures.append(f"workbench xml-audit failed: valid={xml_audit.get('valid')} errors={xml_audit['summary']['error_count']}")
        preview_tree = ET.parse(preview_xml_path)
        preview_rom = preview_tree.getroot().find("./rom")
        assert preview_rom is not None
        present_by_int = {}
        for tbl in preview_rom.findall("./table"):
            raw_sa = (tbl.attrib.get("storageaddress") or "").strip()
            try:
                present_by_int[int(raw_sa, 16)] = tbl
            except ValueError:
                continue
        for addr in list(wo90358.WO90366_NEW_PLACEMENTS) + list(wo90358.WO90366_NEW_SCALARS):
            if int(addr, 16) not in present_by_int:
                failures.append(f"WO90366 promoted object missing from preview XML: {addr}")
        for addr in IGNITION_X64_ADDRESSES:
            tbl = present_by_int.get(int(addr, 16))
            if tbl is None:
                failures.append(f"Ignition table missing: {addr}")
            elif tbl.attrib.get("scaling") != "Raw_UBYTE":
                failures.append(f"Ignition table scaling is not Raw_UBYTE: {addr}")
            elif "x-64 IGNITION DEGREE SCALING FLAG" not in (tbl.findtext("./description") or ""):
                failures.append(f"Ignition x-64 flag description missing: {addr}")
        # Bounds and no overlap with V22 root extents for the WO90366 emitted objects.
        baseline = norm.load_v22_baseline(wo90358.DEFAULT_INVENTORY)
        rom_len = rom_path.stat().st_size
        for addr, spec in list(wo90358.WO90366_NEW_PLACEMENTS.items()) + list(wo90358.WO90366_NEW_SCALARS.items()):
            start = int(addr, 16)
            end = start + int(spec["byte_length"])
            if end > rom_len:
                failures.append(f"WO90366 object out of ROM bounds: {addr}")
            for space, r_start, r_end, _ in baseline["root_extents"]:
                if space == "file_offset" and start < r_end and end > r_start:
                    failures.append(f"WO90366 object overlaps V22 root 0x{r_start:05X}: {addr}")
        # Quarantine consistency: no rejected/quarantined candidate leaked into new objects.
        promoted_ints = {int(a, 16) for a in list(wo90358.WO90366_NEW_PLACEMENTS) + list(wo90358.WO90366_NEW_SCALARS)}
        with quar_dst.open("r", encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh, delimiter="\t"):
                try:
                    ah_int = int((row.get("address_hex") or "").strip(), 16)
                except ValueError:
                    continue
                if ah_int in promoted_ints:
                    failures.append(f"Promoted WO90366 address appears in quarantine ledger: 0x{ah_int:05X}")
        if tree.getroot().find("./rom") is None:
            failures.append("Preview XML missing <rom>")
        validation_report = {
            "schema": "wo90358_v23_validation_report/v1",
            "passed": not failures,
            "failures": failures,
            "checks": {
                "target_rom_sha256": rom_meta["sha256"],
                "v22_baseline_sha256": v22_sha,
                "v22_baseline_copy_sha256": baseline_copy_meta["sha256"],
                "v22_baseline_byte_identical": baseline_copy_meta["sha256"] == v22_sha,
                "calibrations_modified": False,
                "xml_audit_valid": bool(xml_audit.get("valid")),
                "xml_audit_error_count": xml_audit["summary"]["error_count"],
                "xml_table_count": xml_audit["summary"]["table_count"],
                "xml_axis_count": xml_audit["summary"]["axis_count"],
                "new_wo90366_tables_emitted": new_tables_count,
                "promoted_pending_gate": promoted_count,
                "quarantined_or_held": norm_manifest["counts"]["rejected_or_quarantined"],
                "silent_drops": norm_manifest["counts"]["silent_drops"],
                "el91a_benchmark": "DEFERRED_MISSING_EL91A_PACKAGE",
            },
            "workbench_xml_audit_summary": xml_audit["summary"],
        }
        validation_path = out_dir / "validation_report.json"
        validation_path.write_text(json.dumps(validation_report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

        # WO90358 completion report
        report_path = out_dir / "WO90358_COMPLETION_REPORT.md"
        rec_lines = [
            "# WO90358 V23 Completion Report — EL91A Calibration Deferred",
            "",
            f"- **Target ROM:** `{rom_path.name}` (SHA-256 `{rom_meta['sha256']}`)",
            f"- **Pinned V22 baseline (byte-identical, untouched):** `EL19A_SH7058_tunable_v22.xml` (SHA-256 `{v22_sha}`)",
            f"- **Normalizer deterministic run ID:** `{norm_manifest['deterministic_run_id']}`",
            f"- **Staging XML:** `{preview_xml_path.name}` (SHA-256 `{outputs_meta['preview_xml']['sha256']}`)",
            f"- **Validation:** `passed={validation_report['passed']}`; `xml_valid={xml_audit.get('valid')}`; `errors={xml_audit['summary']['error_count']}`",
            "",
            "## Status",
            "- Repository-side WO90366 wiring and V23 staging generation are complete.",
            f"- EL91A expected-positive package is unavailable; benchmark calibration remains deferred (no EM43A substitution). NCFC sidecar status: {ncfc_report_status}. Any attached candidate/shape evidence is read-only and not bound to V23 objects.",
            "",
            "## WO90366 findings wired",
            f"- New target-local 16x1 UWORD BE placement `0x10AA4` (32 bytes, raw values verified from target ROM; reuses 0x10A84 static grid).",
            "- New raw target scalars `0x87C6` (one-pole filter coefficient 26/256), `0x8811` (weighted-update selector/depth = 4), `0x88CE` (per-channel injector judgement threshold = 0x08 << 7).",
            "- Provisional operand ledger only: `0x8307`, `0x830B`, `0x8578`, `0x8E64` (not emitted as tunable XML scalars).",
            "- Trace correction: `sub_5425C` writes `FFFF15C8+2*ch` (and `FFFF1D66+2*ch`), not `FFFF119C+2*ch`; producer of `FFFF119C+2*ch` remains unresolved.",
            "- Ignition `x-64` spark-degree scaling flagged unproven on `0x09B2E`/`0x09C2E`/`0x09DAE`; V23 preview presents raw UBYTE and preserves axes, 16x16 geometry and bit-7 P00 corner semantics.",
            "- `0x0FEE0` kept as raw 64x1 UWORD with internal-level/target-shaping annotation (not a proven MAF transfer); `0x10A84` annotated as sibling of `0x10AA4`.",
            "",
            "## Outputs",
            "- `EL19A_SH7058_tunable_v23.preview.xml`",
            "- `promotion_delta.tsv`",
            "- `promotion_ledger.tsv`",
            "- `rejection_quarantine_ledger.tsv`",
            "- `fingerprint_match_report.tsv`",
            "- `consumer_object_crosswalk.tsv`",
            "- `EL91A_tool_calibration_report.json`",
            "- `build_manifest.json`",
            "- `validation_report.json`",
            "- `wo90366_reconciliation.json`",
            "- `change_summary.md`",
            "",
            "## Boundaries",
            "- V22 and CALIBRATIONS/ were not modified. All outputs are staging-only.",
            "- Physical units, tunability intent, `FFFF119C` producer and fingerprint/NCFC matches remain unresolved where documented.",
        ]
        report_path.write_text("\n".join(rec_lines) + "\n", encoding="utf-8")

        outputs_meta.update({
            "promotion_delta_tsv": norm.hash_file(delta_path),
            "consumer_object_crosswalk_tsv": norm.hash_file(crosswalk_path),
            "fingerprint_match_report_tsv": norm.hash_file(fp_path),
            "EL91A_tool_calibration_report_json": norm.hash_file(el91a_path),
            "validation_report_json": norm.hash_file(validation_path),
            "WO90358_COMPLETION_REPORT_md": norm.hash_file(report_path),
            "wo90366_reconciliation_json": norm.hash_file(recon_out),
        })
        if reconcile_doc.get("input_pins", {}).get("wo90366_tsv"):
            input_meta["wo90366_tsv"] = reconcile_doc["input_pins"]["wo90366_tsv"]
        if reconcile_doc.get("input_pins", {}).get("wo90366_manifest"):
            input_meta["wo90366_manifest"] = reconcile_doc["input_pins"]["wo90366_manifest"]

    seed = json.dumps(
        {
            "schema": PREVIEW_MANIFEST_SCHEMA,
            "inputs": {k: v["sha256"] for k, v in input_meta.items()},
            "outputs": {k: v["sha256"] for k, v in outputs_meta.items()},
        },
        sort_keys=True,
    ).encode("utf-8")
    manifest = {
        "schema": PREVIEW_MANIFEST_SCHEMA,
        "deterministic_run_id": norm.sha256_bytes(seed)[:16],
        "staging_identifier": STAGING_MODEL_TAG,
        "wo90358_mode": wo90358_mode,
        "calibrations_modified": False,
        "v22_baseline_byte_identical": True,
        "counts": {
            "v22_roots": 374,
            "v22_axes": 384,
            "preview_roots": xml_audit["summary"]["table_count"],
            "preview_axes": xml_audit["summary"]["axis_count"],
            "audited_description_updates": len(applied_changes),
            "new_tables_added": new_tables_count,
            "normalizer_candidates_total": norm_manifest["counts"]["total_candidates"],
            "normalizer_quarantined_or_held": norm_manifest["counts"]["rejected_or_quarantined"],
            "silent_drops": norm_manifest["counts"]["silent_drops"],
        },
        "xml_audit_summary": xml_audit["summary"],
        "inputs": input_meta,
        "outputs": outputs_meta,
    }
    if wo90358_mode:
        manifest["el91a_status"] = "DEFERRED_MISSING_EL91A_PACKAGE"
        manifest["ncfc_candidate_report_status"] = ncfc_report_status
        manifest["ncfc_candidate_query_count"] = ncfc_report["query_count"] if ncfc_report else 0
        manifest["ncfc_cell_motif_match_candidate_count"] = (
            len(ncfc_report["document"].get("cell_motif_matches") or []) if ncfc_report else 0
        )
        manifest["ncfc_cell_motif_geometry_query_count"] = (
            int((ncfc_report["document"].get("ncfc_near_match_layer") or {}).get("cell_motif_geometry_query_count") or 0)
            if ncfc_report else 0
        )
        manifest["ncfc_cell_motif_constant_target_count"] = (
            int((ncfc_report["document"].get("ncfc_near_match_layer") or {}).get("cell_motif_constant_target_count") or 0)
            if ncfc_report else 0
        )
        manifest["ncfc_cell_motif_unavailable_due_to_coarse_donor_profile_count"] = (
            int((ncfc_report["document"].get("ncfc_near_match_layer") or {}).get("cell_motif_unavailable_due_to_coarse_donor_profile_count") or 0)
            if ncfc_report else 0
        )
        manifest["ncfc_scalar_candidate_count"] = (
            len(ncfc_report["document"].get("scalar_value_matches") or []) if ncfc_report else 0
        )
        manifest["ncfc_scalar_value_status_counts"] = (
            ncfc_report["document"].get("scalar_value_status_counts") or {} if ncfc_report else {}
        )
        donor_registry = ncfc_report["document"].get("donor_source_registry") or {} if ncfc_report else {}
        mr20_registry = donor_registry.get("mr20_structural_reference") or {}
        m4r_registry = donor_registry.get("m4r_ems3110_relational") or {}
        m4r_counts = m4r_registry.get("counts") or {}
        m4r_graph = m4r_registry.get("function_graph") or {}
        manifest["ncfc_donor_source_registry_status"] = donor_registry.get("status", "NOT_SUPPLIED")
        manifest["ncfc_mr20_included_reference_count"] = int(mr20_registry.get("included_reference_count") or 0)
        manifest["ncfc_mr20_sensitivity_only_reference_count"] = int(mr20_registry.get("sensitivity_only_reference_count") or 0)
        manifest["ncfc_m4r_source_count"] = int(m4r_registry.get("source_count") or 0)
        manifest["ncfc_m4r_characteristic_count"] = int(m4r_counts.get("characteristics") or 0)
        manifest["ncfc_m4r_measurement_count"] = int(m4r_counts.get("measurements") or 0)
        manifest["ncfc_m4r_axis_pts_count"] = int(m4r_counts.get("axis_pts") or 0)
        manifest["ncfc_m4r_function_graph_status"] = m4r_graph.get("status", "NOT_SUPPLIED")
        manifest["ncfc_m4r_function_definition_edge_count"] = int(m4r_graph.get("function_definition_edge_count") or 0)
        manifest["ncfc_m4r_function_reference_edge_count"] = int(m4r_graph.get("function_reference_edge_count") or 0)
        manifest["ncfc_m4r_source_inputs_verified"] = bool(m4r_registry.get("source_inputs_verified"))
        manifest["ncfc_m4r_kb_loader_inputs_present"] = bool(m4r_registry.get("kb_loader_inputs_present"))
        loader_inputs = m4r_registry.get("kb_loader_calibration_inputs") or {}
        manifest["ncfc_m4r_kb_loader_file_statuses"] = {
            key: (item.get("kb_loader_calibration") or {}).get("status")
            for key, item in sorted(loader_inputs.items())
        }
        manifest["ncfc_m4r_kb_loader_calibration_statuses"] = {
            key: item.get("status") for key, item in sorted(loader_inputs.items())
        }
        manifest["ncfc_m4r_kb_loader_calibration_paths"] = {
            key: {
                "loader_path": (item.get("kb_loader_calibration") or {}).get("path"),
                "relational_path": item.get("relational_calibration_path"),
                "same_container_path": item.get("same_container_path"),
                "calibration_container_equivalence_asserted": item.get("calibration_container_equivalence_asserted"),
            }
            for key, item in sorted(loader_inputs.items())
        }
        manifest["wo90366_findings"] = {
            "new_placement_addresses": list(wo90358.WO90366_NEW_PLACEMENTS),
            "new_scalar_addresses": list(wo90358.WO90366_NEW_SCALARS),
            "provisional_operand_addresses": [o["address"] for o in wo90358.WO90366_PROVISIONAL_OPERANDS],
            "trace_corrections": [c["correction_id"] for c in wo90358.WO90366_TRACE_CORRECTIONS],
            "ignition_x64_flag_addresses": list(IGNITION_X64_ADDRESSES),
        }
    manifest_path = out_dir / "build_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="EL19A V23 deterministic staging preview generator (WO90309/WO90358)")
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--normalizer-dir", type=Path, default=ROOT / "out/v23_staging/el19a_repro_v1")
    ap.add_argument("--rom", type=Path, default=norm.DEFAULT_ROM)
    ap.add_argument("--v22-xml", type=Path, default=norm.DEFAULT_V22_XML)
    ap.add_argument("--reader-source", type=Path, default=PINNED_V22_READER_SOURCE)
    ap.add_argument("--wo90358", action="store_true", help="Enable WO90358/WO90366 V23 completion mode (EL91A deferred)")
    ap.add_argument("--reconcile-json", type=Path, default=None, help="WO90358 reconciliation JSON (optional in --wo90358 mode)")
    ap.add_argument("--ncfc-candidate-report", type=Path, default=None, help="Target-ROM-pinned auto-definition cross_rom_fingerprints.json (read-only; optional)")
    args = ap.parse_args(argv)

    manifest = build_v23_staging_preview(
        out_dir=args.out_dir,
        normalizer_dir=args.normalizer_dir,
        rom_path=args.rom,
        v22_xml_path=args.v22_xml,
        reader_source_path=args.reader_source,
        wo90358_mode=args.wo90358,
        reconcile_report_path=args.reconcile_json,
        ncfc_candidate_match_report_path=args.ncfc_candidate_report,
    )
    print(json.dumps(manifest["counts"], indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
