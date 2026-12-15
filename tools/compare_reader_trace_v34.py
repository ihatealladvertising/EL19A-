#!/usr/bin/env python3
"""WO70134: compare the V32 and V34 caller-entry diagnostics.

Writes ``v32_vs_v34_comparison.json`` and ``v32_vs_v34_reader_records.tsv``
inside the V34 diagnostic directory. V32 outputs are read-only and never
modified.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

SCHEMA = "reader-trace-v34-vs-v32-comparison-v1"
READER_PCS = (0x77CC8, 0x77CE2, 0x78238, 0x77F70, 0x7804C)
DEFAULT_V32 = Path("EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V32")
DEFAULT_V34 = Path("EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V34")
DEFAULT_SUB77608 = Path(
    "EVIDENCE/READER_TRACE_V0_1/WO70134_V34_sub77608_indirect_jump_resolution.json"
)


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _per_call_rows(directory: Path) -> dict[int, dict]:
    path = directory / "per_call_caller_entry_diagnostics.tsv"
    rows: dict[int, dict] = {}
    with path.open("r", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            try:
                rows[int(row["call_pc"], 16)] = row
            except (KeyError, ValueError):
                continue
    return rows


def _function_row(directory: Path, name: str) -> dict | None:
    path = directory / "caller_function_cfg_diagnostics.tsv"
    with path.open("r", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            if row.get("caller_function") == name:
                return row
    return None


def build_comparison(v32: Path, v34: Path, sub77608: Path) -> dict:
    s32 = _read_json(v32 / "caller_entry_diagnostic_summary.json")
    s34 = _read_json(v34 / "caller_entry_diagnostic_summary.json")
    c32, c34 = s32.get("counts", {}), s34.get("counts", {})
    count_differences = {
        key: {"v32": c32.get(key), "v34": c34.get(key)}
        for key in sorted(set(c32) | set(c34))
        if c32.get(key) != c34.get(key)
    }
    rows32, rows34 = _per_call_rows(v32), _per_call_rows(v34)
    fn32 = _function_row(v32, "sub_77608")
    fn34 = _function_row(v34, "sub_77608")
    reader_records = []
    for pc in READER_PCS:
        a, b = rows32.get(pc), rows34.get(pc)
        def status(row):
            if row is None:
                return "absent"
            value = row.get("cfg_status") or ""
            if value == "EXACT_CALL_SITE_STATE_REACHED":
                return "exact_state"
            if value == "CALL_SITE_STATE_REACHED_WITH_UNRESOLVED_CALLEE_RETURN":
                return "reachable_unresolved_callee_return"
            return value or "unknown"
        reader_records.append({
            "call_pc": f"0x{pc:05X}",
            "v32_status": status(a),
            "v34_status": status(b),
            "v32_cfg_call_pc_decoded": (a or {}).get("cfg_call_pc_decoded"),
            "v34_cfg_call_pc_decoded": (b or {}).get("cfg_call_pc_decoded"),
            "v32_unknown_transition_count": (a or {}).get("cfg_unknown_transition_count"),
            "v34_unknown_transition_count": (b or {}).get("cfg_unknown_transition_count"),
            "v34_caller_function": (b or {}).get("caller_function"),
        })
    doc = _read_json(sub77608)
    return {
        "schema": SCHEMA,
        "work_order": "WO70134",
        "v32_directory": str(v32),
        "v34_directory": str(v34),
        "v32_summary_sha256": s32.get("summary_sha256"),
        "v34_summary_sha256": s34.get("summary_sha256"),
        "count_differences": count_differences,
        "sub_77608": {
            "v32": fn32,
            "v34": fn34,
        },
        "indirect_jump_resolution": doc.get("indirect_jump_resolution"),
        "continuation_probe": doc.get("continuation_probe"),
        "reader_records": reader_records,
        "notes": [
            "V32 outputs are read-only and unchanged.",
            "Reachability is not exact-state success: unresolved callee returns "
            "keep four of five records at CALL_SITE_STATE_REACHED_WITH_UNRESOLVED_CALLEE_RETURN.",
            "Remaining blockers are unknown-callee-effects-0x779E8 (sub_2251A) and "
            "unknown-callee-effects-0x77CAA (sub_22DA8).",
        ],
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--v32", type=Path, default=DEFAULT_V32)
    parser.add_argument("--v34", type=Path, default=DEFAULT_V34)
    parser.add_argument("--sub77608", type=Path, default=DEFAULT_SUB77608)
    args = parser.parse_args(argv)
    report = build_comparison(args.v32, args.v34, args.sub77608)
    json_path = args.v34 / "v32_vs_v34_comparison.json"
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    tsv_path = args.v34 / "v32_vs_v34_reader_records.tsv"
    fields = [
        "call_pc", "v32_status", "v34_status", "v32_cfg_call_pc_decoded",
        "v34_cfg_call_pc_decoded", "v32_unknown_transition_count",
        "v34_unknown_transition_count", "v34_caller_function",
    ]
    with tsv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t")
        writer.writeheader()
        writer.writerows(report["reader_records"])
    print(f"Wrote {json_path}")
    print(f"Wrote {tsv_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
