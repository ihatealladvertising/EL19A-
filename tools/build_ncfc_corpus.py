#!/usr/bin/env python3
"""WO90351 unified NCFC audit, build, and target matching CLI."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any, List, Optional, Sequence

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib.romtool.ncfc_corpus import (  # noqa: E402
    audit_ncfc_sources,
    build_ncfc_unified_index,
    match_target_to_ncfc,
    save_ncfc_unified_index,
)


def load_v22_inventory_candidates(inventory_tsv: Path) -> List[dict[str, Any]]:
    candidates: List[dict[str, Any]] = []
    with inventory_tsv.open("r", encoding="utf-8", errors="replace", newline="") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            candidates.append({
                "record_id": row.get("record_id") or "",
                "role": row.get("role") or "ROOT",
                "address": row.get("address") or "",
                "address_hex": row.get("address") or "",
                "address_space": row.get("address_space") or "file_offset",
                "dim1": int(row["sizex"]) if str(row.get("sizex") or "").isdigit() else 1,
                "dim2": int(row["sizey"]) if str(row.get("sizey") or "").isdigit() else 1,
                "element_type": row.get("storage_type") or "uint16",
                "name": row.get("name") or "",
                "is_axis": str(row.get("role") or "").upper() == "AXIS",
            })
    return candidates


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Build and evaluate WO90351 unified NCFC index.")
    ap.add_argument("--repo-root", type=Path, default=ROOT)
    ap.add_argument("--out-dir", type=Path, default=ROOT / "out" / "ncfc")
    ap.add_argument("--audit-only", action="store_true")
    ap.add_argument("--with-kb", action="store_true", help="Ingest normalized donor value-pattern motifs from unified Nissan KB")
    ap.add_argument("--kb", type=Path, default=ROOT / "out" / "nissan_sh705x_kb.json.gz")
    ap.add_argument("--rom", type=Path, default=ROOT / "VERSA f501.bin")
    ap.add_argument("--inventory", type=Path, default=ROOT / "EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv")
    args = ap.parse_args(argv)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    if args.audit_only:
        audit = audit_ncfc_sources(args.repo_root)
        out_path = args.out_dir / "ncfc_source_audit.json"
        out_path.write_text(json.dumps(audit, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps({"schema": audit["schema"], "partitions": list(audit["partitions"].keys())}, indent=2))
        return 0

    kb_doc = None
    if args.with_kb:
        from lib.romtool.nissan_kb import NISSAN_KB_VERSION, build_nissan_kb, load_nissan_kb, save_nissan_kb  # noqa: E402
        kb_p = args.kb if args.kb.is_absolute() else args.repo_root / args.kb
        if kb_p.is_file():
            loaded = load_nissan_kb(kb_p)
            if loaded.get("version") == NISSAN_KB_VERSION:
                kb_doc = loaded
        if kb_doc is None:
            kb_doc = build_nissan_kb(args.repo_root)
            save_nissan_kb(kb_doc, kb_p)

    idx = build_ncfc_unified_index(args.repo_root, kb=kb_doc)
    idx_path = save_ncfc_unified_index(idx, args.out_dir / "ncfc_unified_index_v1.json.gz")
    audit_path = args.out_dir / "ncfc_source_audit.json"
    audit_path.write_text(json.dumps(idx["source_audit"], indent=2, sort_keys=True) + "\n", encoding="utf-8")

    summary: dict[str, Any] = {
        "index_path": str(idx_path),
        "deterministic_id": idx["deterministic_id"],
        "em43a_quarantine": idx["em43a_quarantine"],
    }
    if args.rom.is_file() and args.inventory.is_file():
        rom_bytes = args.rom.read_bytes()
        cands = load_v22_inventory_candidates(args.inventory)
        report = match_target_to_ncfc(idx, cands, rom_bytes=rom_bytes, target_processor="SH7058", target_fid="8CMCKRN5")
        rep_path = args.out_dir / "el19a_ncfc_match_report.json"
        rep_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        summary["match_summary"] = report["summary"]
        summary["expected_set_accounting"] = report["expected_set_accounting"]

    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
