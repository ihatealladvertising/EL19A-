"""WO90358 V23 calibration reconciliation using EL19A consumer traces and V22 inventory.

Read-only, hash-pinned reconciliation that maps WO90355 (MAF), WO90356 (fuel/injector),
and WO90357 (ignition/coil) consumer evidence onto `EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv`
using WO90358 per-object and per-attribute promotion classes.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence


SCHEMA_VERSION = "wo90358_v23_reconciliation/v1"

CONSUMER_ANCHORS: Dict[str, dict[str, Any]] = {
    "0x09B2E": {
        "wo": "WO90357",
        "domain": "ignition",
        "consumer_path": "sub_472DC -> sub_4410E -> sub_470CC -> sub_27720 (ATU_TGR11A/B/C)",
        "promotion_class": "CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED",
        "unresolved_attributes": ["bit7_semantics", "dwell_charge_assignment", "cylinder_channel_assignment"],
    },
    "0x09C2E": {
        "wo": "WO90357",
        "domain": "ignition",
        "consumer_path": "sub_472DC -> sub_4410E -> sub_470CC -> sub_27720 (ATU_TGR11A/B/C)",
        "promotion_class": "CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED",
        "unresolved_attributes": ["bit7_semantics", "dwell_charge_assignment", "cylinder_channel_assignment"],
    },
    "0x09DAE": {
        "wo": "WO90357",
        "domain": "ignition",
        "consumer_path": "sub_472DC -> sub_4410E -> sub_470CC -> sub_27720 (ATU_TGR11A/B/C)",
        "promotion_class": "CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED",
        "unresolved_attributes": ["bit7_semantics", "dwell_charge_assignment", "cylinder_channel_assignment"],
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
    },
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
) -> dict[str, Any]:
    """Reconcile V22 root/axis inventory against WO90355-357 consumer anchors."""
    rows: List[dict[str, Any]] = []
    with inventory_tsv.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        for row in reader:
            root_addr = str(row.get("root_address") or "").strip()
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

    return {
        "schema_version": SCHEMA_VERSION,
        "input_pins": input_pins,
        "summary": {
            "total_records": len(rows),
            "promotion_counts": counts,
        },
        "records": rows,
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
