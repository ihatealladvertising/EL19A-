#!/usr/bin/env python3
"""WO70135: staged caller-entry diagnostics for the two return-effect helpers.

Runs the existing caller-entry diagnostic three times with a restricted proven
helper map so each helper can be evaluated independently:

  V35A  only sub_2251A applies (call PC 0x779E8)
  V35B  only sub_22DA8 applies (call PC 0x77CAA)
  V35C  both helpers apply (combined diagnostic)

V32 and V34 outputs are never written: every stage owns a new directory.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.diagnose_reader_trace_caller_entry import (  # noqa: E402
    build_parser,
    run,
)
from tools.reader_trace_listing_source import sha256_bytes  # noqa: E402
from tools.reader_trace_static_flow_adapter import (  # noqa: E402
    proven_helper_effects_for_rom,
)
from tools.diagnose_reader_trace_caller_entry import (  # noqa: E402
    EXPECTED_ROM_SHA256,
)

SCHEMA = "reader-trace-v35-staged-helper-effect-diagnostic-v1"
READER_PCS = (0x77CC8, 0x77CE2, 0x78238, 0x77F70, 0x7804C)
EVENTS = {"sub_2251A": (0x779E8, 0x2251A), "sub_22DA8": (0x77CAA, 0x22DA8)}
TARGETS = (0x2251A, 0x22DA8)
# Each stage keeps every helper that was already proven at the V34 baseline and
# drops exactly one target, so a missing nested helper (sub_224EC, ...) can never
# masquerade as a new blocker.
STAGES: Tuple[Tuple[str, Tuple[int, ...], Path], ...] = (
    ("V35A", (0x22DA8,), Path("EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V35A")),
    ("V35B", (0x2251A,), Path("EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V35B")),
    ("V35C", (), Path("EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V35C")),
)
OUT = Path("EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V35")


def _stage_args(excluded: Tuple[int, ...], output_dir: Path) -> argparse.Namespace:
    args = build_parser().parse_args([])
    args.work_order = "WO70135"
    args.output_dir = output_dir
    # The diagnostic's allowlist is the full proven baseline minus the excluded
    # target(s); stage C excludes nothing, so all pinned summaries apply.
    args.helper_effect_exclude = excluded
    return args


def _per_call_rows(directory: Path) -> Dict[int, dict]:
    path = directory / "per_call_caller_entry_diagnostics.tsv"
    rows: Dict[int, dict] = {}
    with path.open("r", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            rows[int(row["call_pc"], 16)] = row
    return rows


def _helper_event_rows(directory: Path, helper_ea: int) -> List[dict]:
    rows: List[dict] = []
    for call_pc, row in sorted(_per_call_rows(directory).items()):
        diagnostic = json.loads(row["caller_cfg_diagnostic"])
        for transition in diagnostic.get("first_unknown_transitions", []):
            if transition.get("required_evidence", "").find(f"sub_{helper_ea:05X}") < 0:
                continue
            if transition.get("at_pc") != call_pc:
                continue
            rows.append({
                "record_id": row["record_id"],
                "call_pc": row["call_pc"],
                "cfg_status": row["cfg_status"],
                "at_pc": f"0x{transition['at_pc']:05X}",
                "reason": transition["reason"],
                "required_evidence": transition["required_evidence"],
            })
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


def build_stage_report(
    stage: str,
    excluded: Tuple[int, ...],
    directory: Path,
) -> dict:
    summary = json.loads(
        (directory / "caller_entry_diagnostic_summary.json").read_text(encoding="utf-8")
    )
    rows = _per_call_rows(directory)
    return {
        "stage": stage,
        "directory": directory.as_posix(),
        "helper_effects_excluded": [f"0x{ea:05X}" for ea in excluded],
        "helper_effect_allowlist": sorted(
            summary.get("helper_effects", {}).get("proven_profile_addresses", [])
        ),
        "summary_sha256": summary.get("summary_sha256"),
        "counts": summary.get("counts"),
        "helper_effects": summary.get("helper_effects"),
        "remaining_helper_events": {
            name: _helper_event_rows(directory, helper_ea)
            for name, (_, helper_ea) in EVENTS.items()
        },
        "reader_records": [
            {
                "call_pc": f"0x{pc:05X}",
                "record_id": (rows.get(pc) or {}).get("record_id"),
                "cfg_status": _status(rows.get(pc)),
                "cfg_call_pc_decoded": (rows.get(pc) or {}).get("cfg_call_pc_decoded"),
                "unknown_transition_count": (rows.get(pc) or {}).get("cfg_unknown_transition_count"),
            }
            for pc in READER_PCS
        ],
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=OUT)
    args = parser.parse_args(argv)

    rom = Path("VERSA f501.bin").read_bytes()
    if sha256_bytes(rom) != EXPECTED_ROM_SHA256:
        raise SystemExit("EL19A ROM SHA-256 mismatch")
    baseline = proven_helper_effects_for_rom("SH7058", EXPECTED_ROM_SHA256)
    missing = [ea for ea in TARGETS if ea not in baseline]
    if missing:
        raise SystemExit(
            "target helper summary absent from baseline: "
            + ", ".join(f"0x{ea:05X}" for ea in missing)
        )

    reports = []
    for stage, excluded, directory in STAGES:
        keep = tuple(ea for ea in baseline if ea not in set(excluded))
        args = _stage_args(tuple(excluded), directory)
        args.helper_effect_allowlist = keep
        run(args)
        reports.append(build_stage_report(stage, tuple(excluded), directory))

    document = {
        "schema": SCHEMA,
        "work_order": "WO70135",
        "stages": reports,
        "baseline": {
            "v34": Path("EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V34").as_posix(),
            "v32": Path("EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V32").as_posix(),
        },
        "untouched": [
            "EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V32",
            "EVIDENCE/READER_TRACE_BATCH_CALLER_ENTRY_DIAGNOSTIC_V34",
        ],
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    path = args.output_dir / "WO70135_staged_helper_effect_diagnostics.json"
    text = json.dumps(document, indent=2) + "\n"
    path.write_text(text, encoding="utf-8")
    print(f"Wrote {path} sha256={sha256_bytes(text.encode('utf-8'))}")
    print(json.dumps({
        stage["stage"]: {
            "exact_call_site_states": (stage["counts"] or {}).get("exact_call_site_states"),
            "unresolved_callee_return_states": (stage["counts"] or {}).get(
                "candidate_call_site_states_after_unresolved_callee_return"
            ),
            "reader_records": [row["cfg_status"] for row in stage["reader_records"]],
        }
        for stage in reports
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
