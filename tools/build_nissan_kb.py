#!/usr/bin/env python3
"""
Build and inspect the compiled Nissan SH705x Calibration Knowledge Base.

Usage:
  python3 tools/build_nissan_kb.py --out out/nissan_sh705x_kb.json.gz
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional, Sequence

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from lib.romtool.nissan_kb import build_nissan_kb, save_nissan_kb


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Compile unified Nissan SH705x calibration knowledge base")
    ap.add_argument("--root", default=".", help="Repository root containing CALIBRATIONS/, EVIDENCE/, upload/")
    ap.add_argument("--out", default="out/nissan_sh705x_kb.json.gz", help="Output KB path (.json or .json.gz)")
    ap.add_argument("--no-xml-corpus", action="store_true", help="Skip linked RomRaider XML+ROM corpus")
    ap.add_argument("--no-a2l-pairs", action="store_true", help="Skip paired A2L+ROM corpora")
    ap.add_argument("--json", action="store_true", help="Print build summary JSON")
    args = ap.parse_args(argv)

    kb = build_nissan_kb(
        args.root,
        include_paired_xml_roms=not args.no_xml_corpus,
        include_a2l_pairs=not args.no_a2l_pairs,
    )
    out_path = save_nissan_kb(kb, args.out)
    summary = {
        "out_path": str(out_path),
        "deterministic_id": kb["deterministic_id"],
        "summary": kb["summary"],
        "sources": kb["sources"],
    }
    if args.json:
        print(json.dumps(summary, indent=2, sort_keys=True))
    else:
        s = kb["summary"]
        print(
            f"Built Nissan KB -> {out_path} ({s['total_table_entries']} tables, "
            f"{s['nontrivial_table_entries']} non-trivial, {s['scalar_entries']} scalars, "
            f"{s['unique_axis_vectors']} unique axis vectors, "
            f"{s['consensus_axis_vectors']} consensus axes, det_id={kb['deterministic_id'][:12]})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
