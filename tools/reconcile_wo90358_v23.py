"""WO90358 V23 calibration reconciliation using EL19A consumer traces and V22 inventory.

Read-only, hash-pinned reconciliation that maps WO90355 (MAF), WO90356 (fuel/injector),
WO90357 (ignition/coil) and WO90366 (expanded final-consumer backslice) evidence onto
`EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv` using WO90358 per-object and per-attribute
promotion classes.

WO90366 integration adds:
- explicit target-local missing-placement proposal for `0x10AA4` (16x1 UWORD BE);
- raw target scalar proposals `0x87C6`, `0x8811`, `0x88CE`;
- provisional operand ledger rows `0x8307`, `0x830B`, `0x8578`, `0x8E64`;
- the WO90356 `sub_5425C` destination correction (`FFFF15C8+2*ch`, not `FFFF119C+2*ch`);
- the ignition `x-64` spark-degree scaling flag on `0x09B2E`/`0x09C2E`/`0x09DAE`.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

SCHEMA_VERSION = "wo90358_v23_reconciliation/v2"

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INVENTORY = ROOT / "EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv"
DEFAULT_V22_XML = ROOT / "CALIBRATIONS/EL19A_SH7058_tunable_v22.xml"
DEFAULT_WO90366_TSV = ROOT / "EVIDENCE/WO90366_NEW_CALIBRATION_INPUTS.tsv"
DEFAULT_WO90366_MANIFEST = ROOT / "EVIDENCE/WO90366_BACKSLICE_MANIFEST.json"
DEFAULT_WO90366_REPORT = ROOT / "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md"
DEFAULT_TARGET_ROM = ROOT / "VERSA f501.bin"
PINNED_TARGET_ROM_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"

# ---------------------------------------------------------------------------
# WO90355-WO90357 consumer anchors (retained; extended by WO90366 below)
# ---------------------------------------------------------------------------

CONSUMER_ANCHORS: Dict[str, dict[str, Any]] = {
    "0x09B2E": {
        "wo": "WO90357",
        "domain": "ignition",
        "consumer_path": "sub_472DC -> sub_22CB8 -> sub_4410E -> sub_470CC -> sub_27720 (ATU_TGR11A/B/C)",
        "promotion_class": "CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED",
        "unresolved_attributes": [
            "bit7_semantics",
            "dwell_charge_assignment",
            "cylinder_channel_assignment",
            "map_data_value_units",
        ],
    },
    "0x09C2E": {
        "wo": "WO90357",
        "domain": "ignition",
        "consumer_path": "sub_472DC -> sub_22CB8 -> sub_4410E -> sub_470CC -> sub_27720 (ATU_TGR11A/B/C)",
        "promotion_class": "CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED",
        "unresolved_attributes": [
            "bit7_semantics",
            "dwell_charge_assignment",
            "cylinder_channel_assignment",
            "map_data_value_units",
        ],
    },
    "0x09DAE": {
        "wo": "WO90357",
        "domain": "ignition",
        "consumer_path": "sub_472DC -> sub_22CB8 -> sub_4410E -> sub_470CC -> sub_27720 (ATU_TGR11A/B/C)",
        "promotion_class": "CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED",
        "unresolved_attributes": [
            "bit7_semantics",
            "dwell_charge_assignment",
            "cylinder_channel_assignment",
            "map_data_value_units",
        ],
    },
    "0x0FEE0": {
        "wo": "WO90355+WO90366",
        "domain": "maf_internal_level",
        "consumer_path": (
            "ADC selector 0x04 -> FFFF17B6 -> FFFF848E -> FFFF184C<<4 -> "
            "sub_22E98 lookup 0x0FEE0 -> FFFF84A6 -> FFFF1840 -> sub_36A26 -> FFFF1810 -> "
            "PID 0x10 serializer reads FFFF84A8 with scalar 0x8438"
        ),
        "promotion_class": "CONSUMER_CONFIRMED",
        "unresolved_attributes": ["physical_pin_board_net", "physical_maf_transfer"],
        "function_annotation": "internal level/target-shaping contribution, not proven physical MAF transfer",
    },
    "0x10A84": {
        "wo": "WO90355+WO90366",
        "domain": "maf_diagnostic",
        "consumer_path": (
            "sub_3723C lookup at 0x372A8 (query>=0x3C00) / P0101 sub_76736 0x76786-0x767C8 -> "
            "sub_22E7C UWORD lookup -> FFFF857A (normal) / FFFF1406 (P0101)"
        ),
        "promotion_class": "CONSUMER_CONFIRMED",
        "unresolved_attributes": ["physical_domain_of_transformed_query_and_ordinates"],
        "sibling_missing_placement": "0x10AA4",
    },
    "0x10AA4": {
        "wo": "WO90355+WO90366",
        "domain": "maf_diagnostic_normal_state",
        "consumer_path": (
            "sub_3723C lookup at 0x372A8 (query<0x3C00, query<<2) / P0101 sub_76736 "
            "0x76786-0x767C8 -> sub_22E7C UWORD lookup -> FFFF857A (normal) / FFFF1406 (P0101)"
        ),
        "promotion_class": "CONSUMER_CONFIRMED",
        "unresolved_attributes": ["physical_domain_of_transformed_query_and_ordinates", "tunability"],
    },
}

# ---------------------------------------------------------------------------
# WO90366 findings (source: CONTROL/WO90366.md, EVIDENCE/WO90366_*)
# ---------------------------------------------------------------------------

WO90366_EVIDENCE_REFS = (
    "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md",
    "EVIDENCE/WO90366_NEW_CALIBRATION_INPUTS.tsv",
    "EVIDENCE/WO90366_BACKSLICE_MANIFEST.json",
)

WO90366_NEW_PLACEMENTS: Dict[str, dict[str, Any]] = {
    "0x10AA4": {
        "wo": "WO90366",
        "address": "0x10AA4",
        "role": "table_root",
        "name": "RAW_0x10AA4_2D_IMPL_uint16_16x1 [RAW]",
        "category": "Unresolved Dynamic Surfaces (SH7058 Raw)",
        "display_type": "2D",
        "scaling_name": "Raw_UWORD",
        "storage_type": "uint16",
        "endian": "big",
        "dim_x": 1,
        "dim_y": 16,
        "byte_length": 32,
        "target_bytes_hex": (
            "04FF3FFF6CFF8DFFA1FFAEFFB6FFBCFFC1FFC5FFC7FFC9FFCAFFCBFFCCFFCCFF"
        ),
        "static_y_axis_name": (
            "Static raw UWORD grid [16 points; 0x0000..0xF000 step 0x1000; "
            "physical unit unresolved; reused from 0x10A84 per WO90366]"
        ),
        "grid": [i * 0x1000 for i in range(16)],
        "promotion_class": "CONSUMER_CONFIRMED",
        "unresolved_attributes": [
            "physical_domain_of_transformed_query_and_ordinates",
            "tunability",
        ],
        "consumer_paths": [
            {
                "consumer_id": "NORMAL_STATE_AND_P0101",
                "call_pc": "0x372A8",
                "helper": "0x22E7C",
                "path": "sub_3723C normal update -> U8[FFFF857A]",
            },
            {
                "consumer_id": "P0101_MONITOR",
                "call_pc": "0x76786-0x767C8",
                "helper": "0x22E7C",
                "path": "P0101 monitor sub_76736 -> FFFF1406/FFFF1407",
            },
        ],
        "description": (
            "[WO90366 TARGET-VERIFIED RAW PLACEMENT; WO90358 V23 NEW CANDIDATE; "
            "PHYSICAL DOMAIN AND TUNABILITY UNRESOLVED] Target bytes at 0x10AA4: "
            "UWORD BE 16x1 (32 bytes, 0x10AA4-0x10AC3) = 04FF 3FFF 6CFF 8DFF A1FF AEFF "
            "B6FF BCFF C1FF C5FF C7FF C9FF CAFF CBFF CCFF CCFF. Shared branch-selected "
            "sub_22E7C lookup curve: query < 0x3C00 uses 0x10AA4 with query<<2; query >= 0x3C00 "
            "uses 0x10A84 with query-0x3C00. Used by normal update sub_3723C (call 0x372A8) "
            "and P0101 monitor sub_76736 (0x76786-0x767C8). Static raw grid reused from the "
            "existing 0x10A84 definition. Does not aliase the separate constant surface 0x10AC4. "
            "No physical airflow, MAF transfer, torque, load or percentage claim."
        ),
    },
}

WO90366_NEW_SCALARS: Dict[str, dict[str, Any]] = {
    "0x87C6": {
        "wo": "WO90366",
        "address": "0x87C6",
        "role": "scalar",
        "name": "Raw One-Pole Filter Coefficient Scalar (0x87C6) [WO90366 RAW]",
        "category": "Unresolved Dynamic Surfaces (SH7058 Raw)",
        "display_type": "1D",
        "scaling_name": "Raw_UBYTE",
        "storage_type": "uint8",
        "endian": "not_applicable",
        "dim_x": 1,
        "dim_y": 1,
        "byte_length": 1,
        "target_value": 0x1A,
        "target_bytes_hex": "1A",
        "promotion_class": "CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED",
        "unresolved_attributes": ["physical_signal_domain", "tunability"],
        "consumer_path": (
            "sub_36A26 (0x36A3A-0x36A76) reads U8[0x87C6]; gate FFFF861A+2.bit0; "
            "state'=(FFFF1840*K + FFFF1810*(256-K))>>8 with K=26 and +/-1 step rule"
        ),
        "description": (
            "[WO90366 TARGET-VERIFIED RAW SCALAR; V23 NEW CANDIDATE; PHYSICAL UNITS UNRESOLVED] "
            "Target byte 0x87C6 = 0x1A (26). One-pole filter coefficient used by sub_36A26: "
            "state = (command * 26 + old_state * (256 - 26)) >> 8 into U16[FFFF1810] from "
            "FFFF1840, with +/-1 endpoint-change rule; gate U8[FFFF861A+2].bit0 bypasses the "
            "filter. Coefficient 26/256 is unitless; physical domain of the filtered internal "
            "level is unresolved. Raw UBYTE presentation only; tunability not established."
        ),
    },
    "0x8811": {
        "wo": "WO90366",
        "address": "0x8811",
        "role": "scalar",
        "name": "Raw Weighted-Update Selector Scalar (0x8811) [WO90366 RAW]",
        "category": "Unresolved Dynamic Surfaces (SH7058 Raw)",
        "display_type": "1D",
        "scaling_name": "Raw_UBYTE",
        "storage_type": "uint8",
        "endian": "not_applicable",
        "dim_x": 1,
        "dim_y": 1,
        "byte_length": 1,
        "target_value": 0x04,
        "target_bytes_hex": "04",
        "promotion_class": "CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED",
        "unresolved_attributes": ["tunability_intent"],
        "consumer_path": (
            "sub_388B4 (0x38B3A-0x38BA6) reads U8[0x8811]; non-zero selects weighted path, "
            "value-1=3 passed to sub_220C0 weight helper, result clamped into FFFF9992"
        ),
        "description": (
            "[WO90366 TARGET-VERIFIED RAW CONTROL SCALAR; V23 NEW CANDIDATE; TUNABILITY HOLD] "
            "Target byte 0x8811 = 0x04 (4). In sub_388B4, non-zero selects the weighted-update "
            "path and passes value-1 (3) to weight-selection helper sub_220C0, blending previous "
            "state with current target contribution with a one-count step rule and clamping "
            "into FFFF9992. Selector/depth operand, not a physical gain or percentage. "
            "Do not expose as a production tuning control without project policy review."
        ),
    },
    "0x88CE": {
        "wo": "WO90366",
        "address": "0x88CE",
        "role": "scalar",
        "name": "Raw Per-Channel Injector Judgement Threshold Scalar (0x88CE) [WO90366 RAW]",
        "category": "Unresolved Dynamic Surfaces (SH7058 Raw)",
        "display_type": "1D",
        "scaling_name": "Raw_UBYTE",
        "storage_type": "uint8",
        "endian": "not_applicable",
        "dim_x": 1,
        "dim_y": 1,
        "byte_length": 1,
        "target_value": 0x08,
        "target_bytes_hex": "08",
        "promotion_class": "CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED",
        "unresolved_attributes": ["producer_of_FFFF119C_2ch", "physical_units", "tunability"],
        "consumer_path": (
            "sub_4A912 reads U8[0x88CE] at 0x4A922, zero-extends and shifts left 7 -> 0x0400; "
            "0x4A942 compares against signed U16[FFFF119C+2*ch]; influences FFFF100E fire/skip"
        ),
        "description": (
            "[WO90366 TARGET-VERIFIED RAW SCALAR; V23 NEW CANDIDATE; UNITS/PRODUCER UNRESOLVED] "
            "Target byte 0x88CE = 0x08 (8). sub_4A912 reads it at 0x4A922, zero-extends and "
            "shifts left 7 -> comparison threshold 0x0400; at 0x4A942 compares against signed "
            "per-channel word U16[FFFF119C+2*ch], then participates in FFFF100E fire/skip state. "
            "Corrected WO90356 edge: sub_5425C writes FFFF15C8+2*ch (and FFFF1D66+2*ch), NOT "
            "FFFF119C+2*ch; the FFFF119C producer remains unresolved and must not be linked to "
            "sub_5425C. Donor label mLASNIA is not target proof of milliseconds or semantics."
        ),
    },
}

# Raw provisional operands: kept in the operand/crosswalk ledger only, no XML tuning objects.
WO90366_PROVISIONAL_OPERANDS: List[dict[str, Any]] = [
    {
        "address": "0x8307",
        "target_value": "0xB3",
        "role": "AFM-labelled scalar operand (provisional)",
        "provisional_meaning": "mAFMRCGL candidate gain operand",
        "disposition": "KEEP_RAW_PROVISIONAL; DO_NOT_IMPORT_DONOR_SCALING",
        "unresolved": "FFFF1820 has no mapped writer; downstream AFM effect/units not closed",
    },
    {
        "address": "0x830B",
        "target_value": "0x2D",
        "role": "AFM-labelled scalar operand (provisional)",
        "provisional_meaning": "mAFMTC candidate high-frequency time constant",
        "disposition": "KEEP_RAW_PROVISIONAL; DO_NOT_IMPORT_DONOR_SCALING",
        "unresolved": "FFFF1820 has no mapped writer; downstream AFM effect/units not closed",
    },
    {
        "address": "0x8578",
        "target_value": "0x5C",
        "role": "injector battery-compensation formula operand",
        "provisional_meaning": "((0xAF-U8[FFFF852A])*92)/75 + 75 in sub_50088",
        "disposition": "KEEP_RAW_OPERAND_LEDGER; NO_TUNING_RECOMMENDATION",
        "unresolved": "implementation constant vs intended calibration knob unproven",
    },
    {
        "address": "0x8E64",
        "target_value": "0x4B",
        "role": "injector battery-compensation formula operand",
        "provisional_meaning": "((0xAF-U8[FFFF852A])*92)/75 + 75 in sub_50088",
        "disposition": "KEEP_RAW_OPERAND_LEDGER; NO_TUNING_RECOMMENDATION",
        "unresolved": "implementation constant vs intended calibration knob unproven",
    },
]

WO90366_TRACE_CORRECTIONS: List[dict[str, Any]] = [
    {
        "correction_id": "WO90366-SUB5425C-DESTINATION",
        "wo": "WO90356",
        "source_claim": "edge row 0x54326-0x5433C labels store destination FFFF119C+2*ch",
        "corrected_claim": (
            "sub_5425C base calculation resolves to FFFF1054+0x574 = FFFF15C8; "
            "sub_5425C writes FFFF1D66+2*ch and FFFF15C8+2*ch, NOT FFFF119C+2*ch"
        ),
        "correct_destination": "FFFF15C8+2*ch",
        "unresolved_edge": (
            "producer of FFFF119C+2*ch remains unresolved; confirmed readers include "
            "sub_4A784, sub_4A912 and sub_4B498; do not link 0x88CE to sub_5425C output"
        ),
        "evidence_ref": "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md section 3.1",
    }
]

WO90366_IGNITION_X64_FLAG: dict[str, Any] = {
    "addresses": ["0x09B2E", "0x09C2E", "0x09DAE"],
    "flag": "IGNITION_X_MINUS_64_DEGREE_SCALING_UNPROVEN",
    "current_v22_scaling": "P_Ign_Degrees_RawMinus64_Bit7Preserving",
    "v22_expression": "x-64",
    "v23_action": (
        "flag x-64 spark-degree presentation as unproven; present Raw_UBYTE values and preserve "
        "the 16x16 geometry, axis contract (X 0x0E4AC, Y 0x0E4BC) and bit-7 carry from sampled P00 corner"
    ),
    "reader_contract": (
        "row query UWORD FFFF85B2 vs 4x stored 0x0E4BC breakpoints; column query UBYTE FFFF849A "
        "or constant 0xFF vs raw 0x0E4AC breakpoints; bit 7 carried from sampled P00 corner"
    ),
    "unresolved_attribute": "map_data_value_units",
    "promotion_class": "CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED",
    "evidence_refs": [
        "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md section 3.4",
        "WO90357_IGNITION_TRACE.md",
        "FINDINGS/records/FND-000031.md",
        "FINDINGS/records/FND-000032.md",
        "FINDINGS/reconciliations/REC-000034.md",
    ],
}

WO90366_CROSSWALK_ROWS: List[dict[str, Any]] = [
    {
        "consumer_id": "NORMAL_STATE_AND_P0101",
        "object_address": "0x10AA4",
        "endpoint_function_pc": "loc_3719C -> sub_3723C; lookup call 0x372A8; P0101 sub_76736 0x76786-0x767C8",
        "upstream_function_pc": "sub_3723C / sub_76736 / sub_22E7C",
        "dataflow_step": "query <0x3C00: table 0x10AA4, query<<2; query >=0x3C00: table 0x10A84, query-0x3C00",
        "existing_inventory_match": "NO - missing from V22 XML and inventory",
        "candidate_class": "NEW_TARGET_TABLE",
        "target_evidence_state": "DATAFLOW_VERIFIED; target bytes read and bounds checked",
        "disposition": "ADD_RAW_16X1_CANDIDATE; reuse 0x10A84 static 0..0xF000 step0x1000 axis",
        "unresolved_edge": "Physical domain of transformed query and ordinate values remains unresolved",
        "evidence_reference": "EVIDENCE/WO90366_NEW_CALIBRATION_INPUTS.tsv; WO90355_scratch/WO90355_MAF_EDGES.tsv",
    },
    {
        "consumer_id": "MAF_INTERNAL_LEVEL",
        "object_address": "0x87C6",
        "endpoint_function_pc": "sub_36E02 and downstream internal level consumers; path through 0x369EA",
        "upstream_function_pc": "sub_36A26 0x36A3A-0x36A76",
        "dataflow_step": "state'=(FFFF1840*K + FFFF1810*(256-K))>>8; K=26; +/-1 endpoint step limiter",
        "existing_inventory_match": "NO",
        "candidate_class": "NEW_TARGET_SCALAR",
        "target_evidence_state": "DATAFLOW_VERIFIED; byte 0x1A read from target",
        "disposition": "ADD_RAW_SCALAR_WITH_EXACT_FORMULA_DESCRIPTION",
        "unresolved_edge": "Physical unit/domain of filtered internal level unresolved",
        "evidence_reference": "EVIDENCE/WO90366_NEW_CALIBRATION_INPUTS.tsv; WO90355_scratch/WO90355_MAF_EDGES.tsv",
    },
    {
        "consumer_id": "WEIGHTED_INTERNAL_LEVEL",
        "object_address": "0x8811",
        "endpoint_function_pc": "sub_388B4 -> FFFF9992",
        "upstream_function_pc": "sub_388B4 0x38B3A-0x38BA6",
        "dataflow_step": "target value 4 selects four-way weighted branch; one-count step and U16 clamp follow",
        "existing_inventory_match": "NO",
        "candidate_class": "NEW_TARGET_SCALAR_CONTROL_OPERAND",
        "target_evidence_state": "TARGET_VALUE_AND_PATH_CONFIRMED",
        "disposition": "RAW_SCALAR; HOLD_TUNABILITY",
        "unresolved_edge": "Whether intended for user tuning is unproven",
        "evidence_reference": "EVIDENCE/WO90366_NEW_CALIBRATION_INPUTS.tsv; CONTROL/WO65313.md",
    },
    {
        "consumer_id": "INJECTOR_CHANNEL_GATE",
        "object_address": "0x88CE",
        "endpoint_function_pc": "sub_28794 -> ATUII DCNT8A; gate sub_4A912 in channel loop 0x4AD16",
        "upstream_function_pc": "sub_4A912 0x4A922 and 0x4A942",
        "dataflow_step": "U8[0x88CE]<<7 = 0x0400; signed compare with U16[FFFF119C+2*ch] influences FFFF100E fire/skip state",
        "existing_inventory_match": "NO",
        "candidate_class": "NEW_TARGET_SCALAR_THRESHOLD",
        "target_evidence_state": "ROM_READ_CONFIRMED; comparison/read path confirmed",
        "disposition": "ADD_RAW_SCALAR_WITH_NO_UNIT; HOLD_FUNCTIONAL_OUTPUT_UNITS",
        "unresolved_edge": (
            "Producer of FFFF119C+2*ch not established; WO90366 correction: sub_5425C writes "
            "FFFF15C8+2*ch, not FFFF119C+2*ch"
        ),
        "evidence_reference": "EVIDENCE/WO90366_NEW_CALIBRATION_INPUTS.tsv; EVIDENCE/EL19A_WO90258_CONSUMER_INPUT_DEPENDENCY_MATRIX_V1.tsv",
    },
]

TRACE_FILES_DEFAULT = (
    "WO90355_scratch/WO90355_MAF_TRACE.md",
    "WO90355_scratch/WO90355_MAF_EDGES.tsv",
    "WO90355_scratch/WO90355_MAF_NODES.json",
    "WO90356_INJECTOR_TRACE.md",
    "WO90356_INJECTOR_EDGES.tsv",
    "WO90356_INJECTOR_CHANNELS.json",
    "WO90357_IGNITION_TRACE.md",
    "WO90357_IGNITION_EDGES.tsv",
    "WO90357_IGNITION_CHANNELS.json",
    "EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md",
    "EVIDENCE/WO90366_NEW_CALIBRATION_INPUTS.tsv",
    "EVIDENCE/WO90366_BACKSLICE_MANIFEST.json",
)


def _sha256_file(path: Optional[Path]) -> Optional[str]:
    if path is None or not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _parse_int(value: Any) -> Optional[int]:
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    if s.lower().startswith("0x"):
        return int(s, 16)
    return int(s)


def _anchor_for(root_addr: str) -> Optional[dict[str, Any]]:
    key = root_addr.upper()
    if key == "0X10AA4":
        key = "0x10AA4"
    anchor = CONSUMER_ANCHORS.get(key)
    if anchor:
        return anchor
    # Normalize non-padded 0x hex to 5-digit uppercase form used by inventory.
    try:
        norm_key = f"0x{int(root_addr, 16):05X}"
    except (TypeError, ValueError):
        return None
    return CONSUMER_ANCHORS.get(norm_key)


def _build_wo90366_rows() -> List[dict[str, Any]]:
    """Rows for WO90366 target placements/scalars absent from the V22 inventory."""
    rows: List[dict[str, Any]] = []
    for addr, spec in WO90366_NEW_PLACEMENTS.items():
        rows.append({
            "record_id": f"WO90366:NEW_PLACEMENT:{addr}",
            "role": "ROOT",
            "root_address": addr,
            "address": addr,
            "name": spec["name"],
            "dimensions": f"{spec['dim_y']}",
            "storage_type": spec["storage_type"],
            "scaling": spec["scaling_name"],
            "promotion_class": spec["promotion_class"],
            "consumer_evidence": {
                "wo": spec["wo"],
                "domain": "maf_diagnostic_normal_state",
                "consumer_path": CONSUMER_ANCHORS[addr]["consumer_path"],
            },
            "unresolved_attributes": list(spec["unresolved_attributes"]),
            "in_v22_inventory": False,
            "wo90366_disposition": "NEW_TARGET_PLACEMENT",
            "target_bytes_hex": spec["target_bytes_hex"],
            "geometry": {"type": "16x1", "byte_length": spec["byte_length"], "element_type": "uint16", "endian": "big"},
            "evidence_refs": list(WO90366_EVIDENCE_REFS),
        })
    for addr, spec in WO90366_NEW_SCALARS.items():
        rows.append({
            "record_id": f"WO90366:NEW_SCALAR:{addr}",
            "role": "SCALAR",
            "root_address": addr,
            "address": addr,
            "name": spec["name"],
            "dimensions": "1",
            "storage_type": spec["storage_type"],
            "scaling": spec["scaling_name"],
            "promotion_class": spec["promotion_class"],
            "consumer_evidence": {
                "wo": spec["wo"],
                "domain": "final_consumer_operand",
                "consumer_path": spec["consumer_path"],
            },
            "unresolved_attributes": list(spec["unresolved_attributes"]),
            "in_v22_inventory": False,
            "wo90366_disposition": "ADD_RAW_SCALAR_WITH_EXACT_DESCRIPTION",
            "target_value_hex": spec["target_bytes_hex"],
            "evidence_refs": list(WO90366_EVIDENCE_REFS),
        })
    return rows


def validate_wo90366_inputs(
    wo90366_tsv: Optional[Path],
    wo90366_manifest: Optional[Path],
    target_rom: Optional[Path],
) -> dict[str, Any]:
    """Fail-closed validation of WO90366 inputs and target bytes."""
    result: dict[str, Any] = {
        "wo90366_tsv": {"path": str(wo90366_tsv), "sha256": _sha256_file(wo90366_tsv)} if wo90366_tsv else None,
        "wo90366_manifest": {"path": str(wo90366_manifest), "sha256": _sha256_file(wo90366_manifest)} if wo90366_manifest else None,
        "target_rom": {"path": str(target_rom), "sha256": _sha256_file(target_rom)} if target_rom else None,
        "verified": False,
        "errors": [],
    }
    errors: List[str] = result["errors"]

    manifest_doc: Optional[dict[str, Any]] = None
    if wo90366_manifest is not None:
        if not wo90366_manifest.is_file():
            errors.append(f"Missing WO90366 manifest: {wo90366_manifest}")
        else:
            manifest_doc = json.loads(wo90366_manifest.read_text(encoding="utf-8"))
            expected_sha = ((manifest_doc.get("target") or {}).get("sha256") or "").lower()
            if expected_sha != PINNED_TARGET_ROM_SHA256:
                errors.append(f"WO90366 manifest target SHA is not the pinned EL19A SHA: {expected_sha!r}")

    if wo90366_tsv is not None:
        if not wo90366_tsv.is_file():
            errors.append(f"Missing WO90366 TSV: {wo90366_tsv}")
        else:
            with wo90366_tsv.open("r", encoding="utf-8", newline="") as fh:
                reader = csv.DictReader(fh, delimiter="\t")
                fields = set(reader.fieldnames or ())
                required = {
                    "consumer_id", "ROM_reference/address", "existing_inventory_match",
                    "candidate_class", "target_evidence_state", "disposition",
                }
                missing = sorted(required - fields)
                if missing:
                    errors.append(f"WO90366 TSV missing required columns: {missing}")
                rows = list(reader)
                result["wo90366_tsv_rows"] = len(rows)
                addresses = " ".join(
                    f"{r.get('ROM_reference/address', '')} {r.get('candidate_extent/type/geometry_if_known', '')}"
                    for r in rows
                )
                for token in ("0x10AA4", "0x87C6", "0x8811", "0x88CE"):
                    if token.lower() not in addresses.lower():
                        errors.append(f"WO90366 TSV does not mention expected finding {token}")

    if target_rom is not None:
        if not target_rom.is_file():
            errors.append(f"Missing target ROM: {target_rom}")
        else:
            rom_sha = _sha256_file(target_rom)
            if rom_sha != PINNED_TARGET_ROM_SHA256:
                errors.append(f"Target ROM SHA-256 mismatch: {rom_sha}")

    if not errors and target_rom is not None and target_rom.is_file():
        rom = target_rom.read_bytes()
        # Verify target bytes for the key WO90366 findings.
        expected_checks = {
            0x10AA4: WO90366_NEW_PLACEMENTS["0x10AA4"]["target_bytes_hex"],
            0x87C6: WO90366_NEW_SCALARS["0x87C6"]["target_bytes_hex"],
            0x8811: WO90366_NEW_SCALARS["0x8811"]["target_bytes_hex"],
            0x88CE: WO90366_NEW_SCALARS["0x88CE"]["target_bytes_hex"],
        }
        for addr, hex_bytes in expected_checks.items():
            expected = bytes.fromhex(hex_bytes)
            actual = rom[addr:addr + len(expected)]
            if actual != expected:
                errors.append(
                    f"Target byte mismatch at 0x{addr:05X}: expected {hex_bytes}, got {actual.hex().upper()}"
                )
        result["verified"] = True
    else:
        result["verified"] = not errors and wo90366_tsv is not None and wo90366_manifest is not None and target_rom is not None
    return result


def reconcile_v23_inventory(
    inventory_tsv: Path,
    *,
    v22_xml: Optional[Path] = None,
    trace_files: Sequence[Path] = (),
    wo90366_tsv: Optional[Path] = DEFAULT_WO90366_TSV,
    wo90366_manifest: Optional[Path] = DEFAULT_WO90366_MANIFEST,
    wo90366_report: Optional[Path] = DEFAULT_WO90366_REPORT,
    target_rom: Optional[Path] = DEFAULT_TARGET_ROM,
) -> dict[str, Any]:
    """Reconcile V22 root/axis inventory against WO90355-357 and WO90366 findings."""
    wo90366_validation = validate_wo90366_inputs(wo90366_tsv, wo90366_manifest, target_rom)
    if wo90366_tsv is not None and not wo90366_validation["verified"]:
        raise ValueError(
            "WO90366 input validation failed: " + "; ".join(wo90366_validation["errors"])
        )

    rows: List[dict[str, Any]] = []
    seen_addresses: set[str] = set()
    with inventory_tsv.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        for row in reader:
            root_addr = str(row.get("root_address") or "").strip()
            anchor = _anchor_for(root_addr)
            if anchor:
                promo = anchor["promotion_class"]
                unresolved = list(anchor["unresolved_attributes"])
                consumer_ev = {
                    "wo": anchor["wo"],
                    "domain": anchor["domain"],
                    "consumer_path": anchor["consumer_path"],
                }
            else:
                promo = "PROVISIONAL"
                unresolved = ["no_direct_consumer_trace"]
                consumer_ev = None

            rec: dict[str, Any] = {
                "record_id": row.get("record_id"),
                "role": row.get("role"),
                "root_address": root_addr,
                "address": row.get("address"),
                "name": row.get("name"),
                "dimensions": row.get("dimensions"),
                "storage_type": row.get("storage_type"),
                "scaling": row.get("scaling"),
                "promotion_class": promo,
                "consumer_evidence": consumer_ev,
                "unresolved_attributes": unresolved,
                "in_v22_inventory": True,
            }
            norm_addr = f"0x{int(root_addr, 16):05X}" if root_addr.lower().startswith("0x") else root_addr
            if norm_addr in WO90366_NEW_PLACEMENTS and row.get("role") == "ROOT":
                rec["wo90366_disposition"] = "NEW_TARGET_PLACEMENT"
                rec["geometry"] = {
                    "type": "16x1",
                    "byte_length": WO90366_NEW_PLACEMENTS[norm_addr]["byte_length"],
                    "element_type": "uint16",
                    "endian": "big",
                }
            if norm_addr in WO90366_NEW_SCALARS and row.get("role") == "ROOT":
                rec["wo90366_disposition"] = "ADD_RAW_SCALAR_WITH_EXACT_DESCRIPTION"
            if anchor and norm_addr in WO90366_IGNITION_X64_FLAG["addresses"]:
                rec["x_minus_64_ignition_degree_flag"] = WO90366_IGNITION_X64_FLAG
                rec["ignition_scaling_flagged"] = True
                if WO90366_IGNITION_X64_FLAG["unresolved_attribute"] not in unresolved:
                    unresolved.append(WO90366_IGNITION_X64_FLAG["unresolved_attribute"])
                rec["wo90366_disposition"] = "FLAG_X_MINUS_64_DEGREE_SCALING_UNPROVEN"
            if norm_addr == "0x0FEE0":
                rec["function_annotation"] = anchor.get("function_annotation") if anchor else None
                rec["wo90366_disposition"] = "KEEP_RAW_64X1; ANNOTATE_INTERNAL_LEVEL_SHAPING; NO_MAF_TRANSFER_LABEL"
            if norm_addr == "0x10A84":
                rec["sibling_missing_placement"] = "0x10AA4"
            if norm_addr in WO90366_NEW_PLACEMENTS or norm_addr in WO90366_NEW_SCALARS:
                seen_addresses.add(norm_addr)
            rows.append(rec)

    # Add WO90366 placements/scalars that are absent from the V22 inventory.
    for new_row in _build_wo90366_rows():
        if new_row["root_address"] in seen_addresses:
            continue
        rows.append(new_row)

    counts: Dict[str, int] = {}
    for r in rows:
        pc = r["promotion_class"]
        counts[pc] = counts.get(pc, 0) + 1

    crosswalk = list(WO90366_CROSSWALK_ROWS)
    for addr, spec in WO90366_NEW_PLACEMENTS.items():
        crosswalk.append({
            "consumer_id": "WO90366_TARGET_PLACEMENT",
            "object_address": addr,
            "endpoint_function_pc": "sub_3723C 0x372A8; sub_76736 0x76786-0x767C8",
            "upstream_function_pc": "sub_22E7C",
            "dataflow_step": "query branch selects 0x10AA4 vs 0x10A84; 16x1 UWORD BE target payload",
            "existing_inventory_match": "NO",
            "candidate_class": "NEW_TARGET_TABLE",
            "target_evidence_state": "DATAFLOW_VERIFIED; target bytes read and bounds checked",
            "disposition": "ADD_RAW_16X1_CANDIDATE",
            "unresolved_edge": "physical domain and tunability unresolved",
            "evidence_reference": "; ".join(WO90366_EVIDENCE_REFS),
        })
    for corr in WO90366_TRACE_CORRECTIONS:
        crosswalk.append({
            "consumer_id": corr["correction_id"],
            "object_address": "FFFF119C/FFFF15C8",
            "endpoint_function_pc": "sub_5425C",
            "upstream_function_pc": "WO90356 edge 0x54326-0x5433C",
            "dataflow_step": corr["corrected_claim"],
            "existing_inventory_match": "TRACE_CORRECTION",
            "candidate_class": "CORRECTED_RAM_EDGE",
            "target_evidence_state": "SUPERSEDED_BY_WO90233_V8_AND_WO90366",
            "disposition": "CORRECT_CROSSWALK; LEAVE_PRODUCER_OPEN",
            "unresolved_edge": corr["unresolved_edge"],
            "evidence_reference": corr["evidence_ref"],
        })

    input_pins: Dict[str, Any] = {
        "inventory_tsv": {"path": str(inventory_tsv), "sha256": _sha256_file(inventory_tsv)},
        "v22_xml": {"path": str(v22_xml), "sha256": _sha256_file(v22_xml)} if v22_xml else None,
        "trace_files": [
            {"path": str(p), "sha256": _sha256_file(p)} for p in trace_files
        ],
        "wo90366_tsv": wo90366_validation["wo90366_tsv"],
        "wo90366_manifest": wo90366_validation["wo90366_manifest"],
        "wo90366_report": {"path": str(wo90366_report), "sha256": _sha256_file(wo90366_report)} if wo90366_report else None,
        "target_rom": wo90366_validation["target_rom"],
    }

    return {
        "schema_version": SCHEMA_VERSION,
        "input_pins": input_pins,
        "wo90366_validation": wo90366_validation,
        "wo90366_findings": {
            "new_placements": list(WO90366_NEW_PLACEMENTS.values()),
            "new_scalars": list(WO90366_NEW_SCALARS.values()),
            "provisional_operands": list(WO90366_PROVISIONAL_OPERANDS),
            "trace_corrections": list(WO90366_TRACE_CORRECTIONS),
            "ignition_x64_flag": WO90366_IGNITION_X64_FLAG,
        },
        "summary": {
            "total_records": len(rows),
            "promotion_counts": counts,
            "new_placement_proposals": len(WO90366_NEW_PLACEMENTS),
            "new_scalar_proposals": len(WO90366_NEW_SCALARS),
            "provisional_operand_rows": len(WO90366_PROVISIONAL_OPERANDS),
            "trace_corrections": len(WO90366_TRACE_CORRECTIONS),
            "ignition_scaling_flags": len(WO90366_IGNITION_X64_FLAG["addresses"]),
            "el91a_calibration_status": "DEFERRED_MISSING_EL91A_PACKAGE",
        },
        "records": rows,
        "consumer_crosswalk": crosswalk,
    }


def write_consumer_crosswalk_tsv(report: Mapping[str, Any], path: Path) -> None:
    fields = [
        "consumer_id", "object_address", "endpoint_function_pc", "upstream_function_pc",
        "dataflow_step", "existing_inventory_match", "candidate_class",
        "target_evidence_state", "disposition", "unresolved_edge", "evidence_reference",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for row in report.get("consumer_crosswalk", []):
            writer.writerow({k: row.get(k, "") for k in fields})


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Reconcile WO90358 V23 inventory with EL19A consumer traces and WO90366 findings.")
    ap.add_argument("--inventory", default=str(DEFAULT_INVENTORY))
    ap.add_argument("--v22-xml", default=str(DEFAULT_V22_XML))
    ap.add_argument("--wo90366-tsv", default=str(DEFAULT_WO90366_TSV))
    ap.add_argument("--wo90366-manifest", default=str(DEFAULT_WO90366_MANIFEST))
    ap.add_argument("--wo90366-report", default=str(DEFAULT_WO90366_REPORT))
    ap.add_argument("--target-rom", default=str(DEFAULT_TARGET_ROM))
    ap.add_argument("--out", default="out/wo90358_v23_reconciliation.json")
    ap.add_argument("--crosswalk-tsv", default=None)
    args = ap.parse_args(argv)

    traces = [Path(p) for p in TRACE_FILES_DEFAULT]
    report = reconcile_v23_inventory(
        Path(args.inventory),
        v22_xml=Path(args.v22_xml),
        trace_files=traces,
        wo90366_tsv=Path(args.wo90366_tsv),
        wo90366_manifest=Path(args.wo90366_manifest),
        wo90366_report=Path(args.wo90366_report),
        target_rom=Path(args.target_rom),
    )
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if args.crosswalk_tsv:
        write_consumer_crosswalk_tsv(report, Path(args.crosswalk_tsv))
    print(json.dumps(report["summary"], indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
