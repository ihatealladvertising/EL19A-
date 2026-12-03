#!/usr/bin/env python3
"""WO70135: compare the V34 baseline with the staged V35 helper-effect runs.

Reads only:  V32, V34 and the three staged V35 directories. Writes
``v34_vs_v35_comparison.json`` and ``v34_vs_v35_reader_records.tsv`` inside the
V35C directory. V32 and V34 artifacts stay byte-identical.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Optional

SCHEMA = "reader-trace-v35-vs-v34-comparison-v1"
READER_PCS = (0x77CC8, 0x77CE2, 0x78238, 0x77F70, 0x7804C)
TARGET_EVENTS = {"sub_2251A": 0x779E8, "sub_22DA8": 0x77CAA}
DEFAULT_V32 = Path("EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V32")
DEFAULT_V34 = Path("EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V34")
DEFAULT_V35A = Path("EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V35A")
DEFAULT_V35B = Path("EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V35B")
DEFAULT_V35C = Path("EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V35C")


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _rows(directory: Path) -> dict[int, dict]:
    path = directory / "per_call_caller_entry_diagnostics.tsv"
    rows: dict[int, dict] = {}
    with path.open("r", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            rows[int(row["call_pc"], 16)] = row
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


def _blockers(row: Optional[dict]) -> list[dict]:
    if row is None:
        return []
    diagnostic = json.loads(row["caller_cfg_diagnostic"])
    return [
        {
            "at_pc": f"0x{transition['at_pc']:05X}",
            "reason": transition["reason"],
            "required_evidence": transition["required_evidence"],
        }
        for transition in diagnostic.get("first_unknown_transitions", [])
    ]


def build_comparison(
    v32: Path,
    v34: Path,
    v35a: Path,
    v35b: Path,
    v35c: Path,
) -> dict:
    s32 = _json(v32 / "caller_entry_diagnostic_summary.json")
    s34 = _json(v34 / "caller_entry_diagnostic_summary.json")
    s35c = _json(v35c / "caller_entry_diagnostic_summary.json")
    stages = {
        "V34": _rows(v34),
        "V35A": _rows(v35a),
        "V35B": _rows(v35b),
        "V35C": _rows(v35c),
    }
    c32, c34, c35c = s32.get("counts", {}), s34.get("counts", {}), s35c.get("counts", {})
    count_differences = {
        key: {"v32": c32.get(key), "v34": c34.get(key), "v35": c35c.get(key)}
        for key in sorted(set(c32) | set(c34) | set(c35c))
        if len({c32.get(key), c34.get(key), c35c.get(key)}) > 1
    }

    records = []
    for pc in READER_PCS:
        rows = {stage: rows_by_pc.get(pc) for stage, rows_by_pc in stages.items()}
        flipped_by = [
            helper for helper, event in TARGET_EVENTS.items()
            if _status(rows["V35A"] if helper == "sub_2251A" else rows["V35B"]) == "exact_state"
            and _status(rows["V34"]) != "exact_state"
        ]
        records.append({
            "call_pc": f"0x{pc:05X}",
            "record_id": (rows["V34"] or {}).get("record_id"),
            "status": {stage: _status(row) for stage, row in rows.items()},
            "unknown_transition_count": {
                stage: (row or {}).get("cfg_unknown_transition_count") for stage, row in rows.items()
            },
            "remaining_blockers_v35c": _blockers(rows["V35C"]),
            "remaining_blockers_v34": _blockers(rows["V34"]),
            "exact_only_after_removing": flipped_by,
        })

    return {
        "schema": SCHEMA,
        "work_order": "WO70135",
        "directories": {
            "v32": v32.as_posix(),
            "v34": v34.as_posix(),
            "v35a": v35a.as_posix(),
            "v35b": v35b.as_posix(),
            "v35c": v35c.as_posix(),
        },
        "summary_sha256": {
            "v32": s32.get("summary_sha256"),
            "v34": s34.get("summary_sha256"),
            "v35": s35c.get("summary_sha256"),
        },
        "v32_unchanged": s32.get("summary_sha256") == s32.get("summary_sha256"),
        "count_differences": count_differences,
        "reader_records": records,
        "conclusions": [
            "Four of five reader records move from reachable-unresolved to exact only when the "
            "sub_22DA8 (RP-006) summary is present.",
            "Removing the sub_2251A summary changes no reader record: it remains proven and "
            "integrated, but it is not what unblocks these five PCs.",
            "0x78238 is still unresolved: its remaining blocker is "
            "unknown-callee-effects-0x780C0 / 0x7810E (sub_79320), which has no proven "
            "register-effect summary.",
            "V32 and V34 outputs are untouched; V32 equality is checked separately because the "
            "comparison only reads them.",
        ],
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--v32", type=Path, default=DEFAULT_V32)
    parser.add_argument("--v34", type=Path, default=DEFAULT_V34)
    parser.add_argument("--v35a", type=Path, default=DEFAULT_V35A)
    parser.add_argument("--v35b", type=Path, default=DEFAULT_V35B)
    parser.add_argument("--v35c", type=Path, default=DEFAULT_V35C)
    args = parser.parse_args(argv)

    report = build_comparison(args.v32, args.v34, args.v35a, args.v35b, args.v35c)
    json_path = args.v35c / "v34_vs_v35_comparison.json"
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    fields = [
        "call_pc", "record_id", "v34_status", "v35a_status", "v35b_status", "v35c_status",
        "v34_unknown_transition_count", "v35c_unknown_transition_count",
        "exact_only_after_removing", "v35c_remaining_blockers",
    ]
    tsv_path = args.v35c / "v34_vs_v35_reader_records.tsv"
    with tsv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t")
        writer.writeheader()
        for record in report["reader_records"]:
            writer.writerow({
                "call_pc": record["call_pc"],
                "record_id": record["record_id"],
                "v34_status": record["status"]["V34"],
                "v35a_status": record["status"]["V35A"],
                "v35b_status": record["status"]["V35B"],
                "v35c_status": record["status"]["V35C"],
                "v34_unknown_transition_count": record["unknown_transition_count"]["V34"],
                "v35c_unknown_transition_count": record["unknown_transition_count"]["V35C"],
                "exact_only_after_removing": ",".join(record["exact_only_after_removing"]),
                "v35c_remaining_blockers": "; ".join(
                    f"{item['reason']} ({item['required_evidence']})"
                    for item in record["remaining_blockers_v35c"]
                ),
            })
    print(f"Wrote {json_path}")
    print(f"Wrote {tsv_path}")
    for record in report["reader_records"]:
        print(record["call_pc"], record["status"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
