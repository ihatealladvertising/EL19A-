"""CLI entrypoint for WO90354 — EL19A DTC monitor-to-scalar & signal/actuator tracer."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib.romtool.dtc_endpoint_tracer import run_dtc_endpoint_trace, write_wo90354_outputs


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Run WO90354 EL19A DTC endpoint trace")
    p.add_argument("--rom", default="VERSA f501.bin", help="Target EL19A ROM path")
    p.add_argument("--index-dir", default="INDEX", help="Directory containing 198-slot DTC TSVs")
    p.add_argument("--control-dir", default="CONTROL", help="CONTROL directory for WO90352 check")
    p.add_argument("--evidence-dir", default="EVIDENCE", help="Output EVIDENCE directory")
    p.add_argument("--write", action="store_true", help="Write TSV/JSON/MD deliverables")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    bundle = run_dtc_endpoint_trace(
        rom_path=args.rom,
        index_dir=args.index_dir,
        control_dir=args.control_dir,
        evidence_dir=args.evidence_dir,
        write_outputs=False,
    )
    artifacts = write_wo90354_outputs(bundle, args.evidence_dir) if args.write else {}
    print(json.dumps({"summary": bundle["summary"], "artifacts": artifacts}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
