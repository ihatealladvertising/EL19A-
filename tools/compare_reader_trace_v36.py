#!/usr/bin/env python3
"""WO70137: compare the V34/V35C baseline with the V36 sub_79320 diagnostic."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Dict, Optional

READER_PCS = (0x77CC8, 0x77CE2, 0x78238, 0x77F70, 0x7804C)
SUB79320_CALL_PCS = (0x780C0, 0x7810E, 0x78180)
DEFAULT_V34 = Path("EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V34")
DEFAULT_V35C = Path("EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V35C")
DEFAULT_V36 = Path("EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V36")


def _per_call(directory: Path) -> Dict[int, dict]:
    path = directory / "per_call_caller_entry_diagnostics.tsv"
    rows: Dict[int, dict] = {}
    with path.open("r", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            value = row.get("call_pc", "")
            if value:
                rows[int(value, 16)] = row
    return rows


def _status(row: Optional[dict]) -> str:
    if row is None:
        return "absent"
    value = row.get("cfg_status") or ""
    if value == "EXACT_CALL_SITE_STATE_REACHED":
        return "exact_state"
    if value == "CALL_SITE_STATE_REACHED_WITH_UNRESOLVED_CALLEE_RETURN":
        return "reachable_unresolved_callee_return"
    return value or "unknown"


def _helper_call_audit(rows: Dict[int, dict]) -> dict:
    result = {}
    for call_pc in SUB79320_CALL_PCS:
        unresolved = []
        seen = set()
        for reader_pc, row in sorted(rows.items()):
            raw = row.get("caller_cfg_diagnostic") or "{}"
            diagnostic = json.loads(raw)
            for transition in diagnostic.get("all_unknown_transitions", []):
                if int(transition.get("at_pc", -1)) != call_pc:
                    continue
                signature = (
                    row.get("record_id"),
                    transition.get("reason"),
                    transition.get("required_evidence"),
                )
                if signature in seen:
                    continue
                seen.add(signature)
                unresolved.append({
                    "reader_call_pc": row.get("call_pc"),
                    "record_id": row.get("record_id"),
                    "reason": transition.get("reason"),
                    "required_evidence": transition.get("required_evidence"),
                })
        result[f"0x{call_pc:05X}"] = {
            "unresolved_record_count": len(unresolved),
            "unresolved_records": unresolved,
        }
    return result


def build_report(v34: Path, v35c: Path, v36: Path) -> dict:
    rows34, rows35, rows36 = _per_call(v34), _per_call(v35c), _per_call(v36)
    summary34 = json.loads((v34 / "caller_entry_diagnostic_summary.json").read_text(encoding="utf-8"))
    summary35 = json.loads((v35c / "caller_entry_diagnostic_summary.json").read_text(encoding="utf-8"))
    summary36 = json.loads((v36 / "caller_entry_diagnostic_summary.json").read_text(encoding="utf-8"))
    records = []
    for pc in READER_PCS:
        a, b, c = rows34.get(pc), rows35.get(pc), rows36.get(pc)
        records.append({
            "call_pc": f"0x{pc:05X}",
            "record_id": (c or b or a or {}).get("record_id"),
            "status": {
                "V34": _status(a),
                "V35C": _status(b),
                "V36": _status(c),
            },
            "newly_exact_in_v36": _status(c) == "exact_state" and _status(b) != "exact_state",
            "v36_unknown_transitions": json.loads((c or {}).get("caller_cfg_diagnostic") or "{}").get("all_unknown_transitions", []),
        })
    return {
        "schema": "reader-trace-v36-sub79320-vs-prior-comparison-v1",
        "work_order": "WO70137",
        "baselines": {
            "V34": v34.as_posix(),
            "V35C": v35c.as_posix(),
            "V36": v36.as_posix(),
        },
        "counts": {
            "V34": summary34.get("counts"),
            "V35C": summary35.get("counts"),
            "V36": summary36.get("counts"),
        },
        "reader_records": records,
        "sub_79320_call_sites": {
            "expected_call_pcs": [f"0x{pc:05X}" for pc in SUB79320_CALL_PCS],
            "V35C": _helper_call_audit(rows35),
            "V36": _helper_call_audit(rows36),
        },
        "unchanged_artifacts": [
            "EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V32",
            "EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V34",
            "EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V35",
            "EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V35A",
            "EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V35B",
            "EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V35C",
        ],
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--v34", type=Path, default=DEFAULT_V34)
    parser.add_argument("--v35c", type=Path, default=DEFAULT_V35C)
    parser.add_argument("--v36", type=Path, default=DEFAULT_V36)
    args = parser.parse_args(argv)
    report = build_report(args.v34, args.v35c, args.v36)
    json_path = args.v36 / "v34_v35c_vs_v36_comparison.json"
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    fields = ["call_pc", "record_id", "v34_status", "v35c_status", "v36_status", "newly_exact_in_v36", "v36_unknown_transitions"]
    tsv_path = args.v36 / "v34_v35c_vs_v36_reader_records.tsv"
    with tsv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t")
        writer.writeheader()
        for row in report["reader_records"]:
            writer.writerow({
                "call_pc": row["call_pc"],
                "record_id": row["record_id"],
                "v34_status": row["status"]["V34"],
                "v35c_status": row["status"]["V35C"],
                "v36_status": row["status"]["V36"],
                "newly_exact_in_v36": row["newly_exact_in_v36"],
                "v36_unknown_transitions": json.dumps(row["v36_unknown_transitions"], sort_keys=True),
            })
    print(json.dumps({
        "counts": report["counts"],
        "reader_records": [{"call_pc": row["call_pc"], "status": row["status"]} for row in report["reader_records"]],
        "sub_79320_call_sites": report["sub_79320_call_sites"],
    }, indent=2))
    print(f"Wrote {json_path}")
    print(f"Wrote {tsv_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
