"""WO90358 V23 calibration reconciliation using EL19A consumer traces and V22 inventory.

Read-only, hash-pinned reconciliation that maps WO90355 (MAF), WO90356 (fuel/injector),
and WO90357 (ignition/coil) consumer evidence onto `EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv`
using WO90358 per-object and per-attribute promotion classes.

Also ingests WO90366 new-calibration inputs so target-backed candidates missing from the
V22 inventory (e.g. 0x10AA4) are emitted as explicit staging candidates instead of being
silently dropped.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

SCHEMA_VERSION = "wo90358_v23_reconciliation/v2"

CONSUMER_ANCHORS: Dict[str, dict[str, Any]] = {
    "0x09B2E": {
        "wo": "WO90357",
        "domain": "ignition",
        "consumer_path": "sub_472DC -> sub_4410E -> sub_470CC -> sub_27720 (ATU_TGR11A/B/C)",
        "promotion_class": "CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED",
        "unresolved_attributes": ["bit7_semantics", "dwell_charge_assignment", "cylinder_channel_assignment", "cell_value_physical_unit"],
    },
    "0x09C2E": {
        "wo": "WO90357",
        "domain": "ignition",
        "consumer_path": "sub_472DC -> sub_4410E -> sub_470CC -> sub_27720 (ATU_TGR11A/B/C)",
        "promotion_class": "CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED",
        "unresolved_attributes": ["bit7_semantics", "dwell_charge_assignment", "cylinder_channel_assignment", "cell_value_physical_unit"],
    },
    "0x09DAE": {
        "wo": "WO90357",
        "domain": "ignition",
        "consumer_path": "sub_472DC -> sub_4410E -> sub_470CC -> sub_27720 (ATU_TGR11A/B/C)",
        "promotion_class": "CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED",
        "unresolved_attributes": ["bit7_semantics", "dwell_charge_assignment", "cylinder_channel_assignment", "cell_value_physical_unit"],
    },
    "0x0FEE0": {
        "wo": "WO90355",
        "domain": "maf",
        "consumer_path": "ADDR4 (FFFFF808) -> FFFF17B6 -> FFFF848E -> 0x0FEE0 -> FFFF1840 -> FFFF1810 -> FFFF84A8",
        "promotion_class": "CONSUMER_CONFIRMED",
        "unresolved_attributes": ["physical_pin_board_net", "physical_sensor_unit", "physical_maf_transfer"],
    },
    "0x10A84": {
        "wo": "WO90355",
        "domain": "maf_diagnostic",
        "consumer_path": "sub_3723C / P0101 sub_76736 -> sub_22E7C -> FFFF10BC",
        "promotion_class": "CONSUMER_CONFIRMED",
        "unresolved_attributes": ["physical_query_domain", "physical_output_unit"],
    },
    "0x10AA4": {
        "wo": "WO90355",
        "domain": "maf_diagnostic",
        "consumer_path": "sub_3723C / P0101 sub_76736 -> sub_22E7C -> FFFF10BC",
        "promotion_class": "CONSUMER_CONFIRMED",
        "unresolved_attributes": ["physical_query_domain", "physical_output_unit"],
    },
}

WO90366_NEW_CANDIDATES: Dict[str, dict[str, Any]] = {
    "0x10AA4": {
        "record_id": "ROOT:0x10AA4",
        "role": "ROOT",
        "root_address": "0x10AA4",
        "address": "0x10AA4",
        "name": "RAW_0x10AA4_2D_IMPL_uint16_16x1 [RAW]",
        "dimensions": "16x1",
        "storage_type": "uint16",
        "scaling": "Raw_UWORD",
        "category": "Unresolved Dynamic Surfaces (SH7058 Raw)",
        "promotion_class": "CONSUMER_CONFIRMED",
        "consumer_evidence": CONSUMER_ANCHORS["0x10AA4"],
        "unresolved_attributes": list(CONSUMER_ANCHORS["0x10AA4"]["unresolved_attributes"]),
        "evidence_source": "EVIDENCE/WO90366_NEW_CALIBRATION_INPUTS.tsv",
        "notes": "Missing V22 root; target-backed 16x1 UWORD BE curve, same static 0..0xF000 grid as 0x10A84; no physical domain/unit claim.",
    },
}

WO90366_SCALAR_OPERANDS: List[dict[str, Any]] = [
    {"address": "0x87C6", "role": "SCALAR_OPERAND", "name": "RAW_0x87C6_scalar_uint8 [RAW]", "storage_type": "uint8", "dimensions": "1", "promotion_class": "TARGET_VERIFIED_RAW_SCALAR", "consumer_evidence": {"wo": "WO90355/WO65313/WO65493", "domain": "maf_internal_level", "consumer_path": "sub_36A26 filter coefficient -> FFFF1810"}, "unresolved_attributes": ["physical_signal_domain", "tuning_intent"], "notes": "One-pole coefficient K=26 (0x1A): new_state=(cmd*K + old*(256-K))>>8 with +/-1 endpoint rule. Raw/provisional; no unit claim."},
    {"address": "0x8811", "role": "SCALAR_OPERAND", "name": "RAW_0x8811_scalar_uint8 [RAW]", "storage_type": "uint8", "dimensions": "1", "promotion_class": "TARGET_VERIFIED_RAW_SCALAR", "consumer_evidence": {"wo": "WO65313", "domain": "weighted_internal_level", "consumer_path": "sub_388B4 selector/depth -> weighted update -> FFFF9992"}, "unresolved_attributes": ["tuning_intent", "production_tunability"], "notes": "Weighted-update selector/depth; value 4 selects 4-way weighted branch (passes value-1 to helper). Raw; do not assume production tunability."},
    {"address": "0x88CE", "role": "SCALAR_OPERAND", "name": "RAW_0x88CE_scalar_uint8 [RAW]", "storage_type": "uint8", "dimensions": "1", "promotion_class": "TARGET_VERIFIED_RAW_SCALAR", "consumer_evidence": {"wo": "WO90258/WO90356", "domain": "injector_channel_gate", "consumer_path": "sub_4A912 compares (U8[0x88CE]<<7) vs U16[FFFF119C+2*ch]"}, "unresolved_attributes": ["producer_of_FFFF119C", "physical_unit", "tuning_intent"], "notes": "Per-channel injector judgement threshold operand; raw UBYTE multiplied by 128 in code. Do not assign donor units/symbol semantics."},
    {"address": "0x8307", "role": "SCALAR_OPERAND", "name": "RAW_0x8307_scalar_uint8 [RAW_PROVISIONAL]", "storage_type": "uint8", "dimensions": "1", "promotion_class": "PROVISIONAL_RAW_OPERAND", "consumer_evidence": {"wo": "WO65328/WO65493/WO90355", "domain": "afm_labelled_operand", "consumer_path": "sub_36E02 calculation family; downstream context incomplete"}, "unresolved_attributes": ["operational_role", "physical_unit", "downstream_sink_context", "donor_scaling_not_target_proof"], "notes": "Target byte B3 (179). Keep raw/provisional; do not import A2L scaling/units; FFFF1820 sink unresolved."},
    {"address": "0x830B", "role": "SCALAR_OPERAND", "name": "RAW_0x830B_scalar_uint8 [RAW_PROVISIONAL]", "storage_type": "uint8", "dimensions": "1", "promotion_class": "PROVISIONAL_RAW_OPERAND", "consumer_evidence": {"wo": "WO65328/WO65493/WO90355", "domain": "afm_labelled_operand", "consumer_path": "sub_36E02 reads U8[0x8304+7]; downstream context incomplete"}, "unresolved_attributes": ["operational_role", "physical_unit", "downstream_sink_context", "donor_scaling_not_target_proof"], "notes": "Target byte 2D (45). Keep raw/provisional; do not import A2L scaling/units; FFFF1820 sink unresolved."},
    {"address": "0x8578", "role": "SCALAR_OPERAND", "name": "RAW_0x8578_scalar_uint8 [RAW_OPERAND]", "storage_type": "uint8", "dimensions": "1", "promotion_class": "ROM_ALGORITHM_OPERAND", "consumer_evidence": {"wo": "WO90356/WO90252", "domain": "injector_battery_compensation", "consumer_path": "sub_50088 ((0xAF-U8[FFFF852A])*ROM[0x8578])/ROM[0x8E64]+75"}, "unresolved_attributes": ["tuning_intent", "physical_unit"], "notes": "Injector compensation formula operand (92). Real target ROM operand; do not assume tuner exposure."},
    {"address": "0x8E64", "role": "SCALAR_OPERAND", "name": "RAW_0x8E64_scalar_uint8 [RAW_OPERAND]", "storage_type": "uint8", "dimensions": "1", "promotion_class": "ROM_ALGORITHM_OPERAND", "consumer_evidence": {"wo": "WO90356/WO90252", "domain": "injector_battery_compensation", "consumer_path": "sub_50088 ((0xAF-U8[FFFF852A])*ROM[0x8578])/ROM[0x8E64]+75"}, "unresolved_attributes": ["tuning_intent", "physical_unit"], "notes": "Injector compensation formula operand (75). Real target ROM operand; do not assume tuner exposure."},
]


def _sha256_file(path: Path) -> Optional[str]:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_wo90366_new_calibration_inputs(path: Optional[Path]) -> List[dict[str, Any]]:
    if not path or not path.is_file():
        return []
    rows: List[dict[str, Any]] = []
    with path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        for row in reader:
            rows.append({k: (v or "") for k, v in row.items()})
    return rows


def reconcile_v23_inventory(
    inventory_tsv: Path,
    *,
    v22_xml: Optional[Path] = None,
    trace_files: Sequence[Path] = (),
    wo90366_tsv: Optional[Path] = None,
) -> dict[str, Any]:
    """Reconcile V22 root/axis inventory against WO90355-357 consumer anchors."""
    rows: List[dict[str, Any]] = []
    seen_root_addrs: set[str] = set()
    with inventory_tsv.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        for row in reader:
            root_addr = str(row.get("root_address") or "").strip()
            if row.get("role") == "ROOT":
                seen_root_addrs.add(root_addr.upper())
            anchor = CONSUMER_ANCHORS.get(root_addr)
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

            rows.append({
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
            })

    added_missing_candidates: List[dict[str, Any]] = []
    for addr, cand in WO90366_NEW_CANDIDATES.items():
        if addr.upper() in seen_root_addrs:
            continue
        rec = dict(cand)
        rec["missing_from_baseline_inventory"] = True
        rows.append(rec)
        added_missing_candidates.append(rec)

    counts: Dict[str, int] = {}
    for r in rows:
        pc = r["promotion_class"]
        counts[pc] = counts.get(pc, 0) + 1

    input_pins: Dict[str, Any] = {
        "inventory_tsv": {"path": str(inventory_tsv), "sha256": _sha256_file(inventory_tsv)},
        "v22_xml": {"path": str(v22_xml), "sha256": _sha256_file(v22_xml)} if v22_xml else None,
        "trace_files": [{"path": str(p), "sha256": _sha256_file(p)} for p in trace_files],
        "wo90366_new_calibration_inputs_tsv": {"path": str(wo90366_tsv), "sha256": _sha256_file(wo90366_tsv)} if wo90366_tsv else None,
    }
    wo90366_rows = _load_wo90366_new_calibration_inputs(wo90366_tsv)
    return {
        "schema_version": SCHEMA_VERSION,
        "input_pins": input_pins,
        "summary": {
            "total_records": len(rows),
            "promotion_counts": counts,
            "added_missing_candidates": [r["root_address"] for r in added_missing_candidates],
            "scalar_operand_ledger_count": len(WO90366_SCALAR_OPERANDS),
            "wo90366_input_rows": len(wo90366_rows),
        },
        "added_missing_candidates": added_missing_candidates,
        "scalar_operand_ledger": WO90366_SCALAR_OPERANDS,
        "wo90366_new_calibration_inputs": wo90366_rows,
        "records": rows,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Reconcile WO90358 V23 inventory with EL19A consumer traces.")
    ap.add_argument("--inventory", default="EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv")
    ap.add_argument("--v22-xml", default="CALIBRATIONS/EL19A_SH7058_tunable_v22.xml")
    ap.add_argument("--wo90366-tsv", default="EVIDENCE/WO90366_NEW_CALIBRATION_INPUTS.tsv")
    ap.add_argument("--out", default="out/wo90358_v23_reconciliation.json")
    args = ap.parse_args(argv)

    traces = [
        Path("WO90355_scratch/WO90355_MAF_NODES.json"),
        Path("WO90356_INJECTOR_CHANNELS.json"),
        Path("WO90357_IGNITION_CHANNELS.json"),
        Path("EVIDENCE/WO90366_BACKSLICE_MANIFEST.json"),
        Path("EVIDENCE/WO90366_NEW_CALIBRATION_INPUTS.tsv"),
    ]
    report = reconcile_v23_inventory(
        Path(args.inventory),
        v22_xml=Path(args.v22_xml),
        trace_files=traces,
        wo90366_tsv=Path(args.wo90366_tsv),
    )
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
