#!/usr/bin/env python3
"""Reconcile freshly regenerated scalar candidates against the pinned V22 root/axis inventory.

This is an address-membership and bounded-overlap audit only. It does not infer
physical meaning, table dimensions for scalar candidates, or target proof.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

WIDTHS = {
    "uint8": 1, "int8": 1, "byte": 1,
    "uint16": 2, "int16": 2, "word": 2,
    "uint32": 4, "int32": 4, "float32": 4, "single": 4,
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _int(value: Any) -> int | None:
    if value is None or str(value).strip() == "":
        return None
    text = str(value).strip()
    try:
        return int(text, 0)
    except ValueError:
        return int(text, 10)


def _read_inventory(path: Path) -> tuple[list[dict], list[dict]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    roots = [r for r in rows if r.get("role") == "ROOT"]
    axes = [r for r in rows if r.get("role") == "AXIS" and _int(r.get("address_numeric")) is not None]
    return roots, axes


def _root_extent(row: dict) -> tuple[int | None, int | None, str]:
    start = _int(row.get("address_numeric"))
    if start is None:
        return None, None, "MISSING_ROOT_ADDRESS"
    stype = str(row.get("storage_type") or "").strip().lower()
    width = WIDTHS.get(stype)
    if width is None:
        return start, None, f"UNKNOWN_STORAGE_TYPE:{stype or 'blank'}"
    sx = _int(row.get("sizex")) or 1
    sy = _int(row.get("sizey")) or 1
    if sx <= 0 or sy <= 0:
        return start, None, "INVALID_DIMENSIONS"
    return start, start + sx * sy * width, "INVENTORY_DIMENSIONS_AND_STORAGE_TYPE"


def reconcile(catalogue: dict, inventory_rows: list[dict]) -> tuple[list[dict], dict]:
    roots = [r for r in inventory_rows if r.get("role") == "ROOT"]
    axes = [
        r for r in inventory_rows
        if r.get("role") == "AXIS" and _int(r.get("address_numeric")) is not None
    ]
    root_by_addr: dict[int, list[dict]] = {}
    axis_by_addr: dict[int, list[dict]] = {}
    extents: list[dict] = []
    unresolved_extent_roots = []

    for row in roots:
        start, end, basis = _root_extent(row)
        if start is not None:
            root_by_addr.setdefault(start, []).append(row)
        if start is not None and end is not None:
            extents.append({"start": start, "end": end, "row": row, "basis": basis})
        elif start is not None:
            unresolved_extent_roots.append(row)

    for row in axes:
        addr = _int(row.get("address_numeric"))
        if addr is not None:
            axis_by_addr.setdefault(addr, []).append(row)

    scalars = catalogue.get("scalar_candidates", [])
    output = []
    counts = Counter()
    for scalar in scalars:
        addr = _int(scalar.get("address"))
        root_matches = root_by_addr.get(addr, []) if addr is not None else []
        axis_matches = axis_by_addr.get(addr, []) if addr is not None else []
        overlaps = []
        if addr is not None and not root_matches and not axis_matches:
            for ex in extents:
                if ex["start"] <= addr < ex["end"]:
                    row = ex["row"]
                    overlaps.append({
                        "root_address": row.get("address"),
                        "root_address_numeric": ex["start"],
                        "root_name": row.get("name"),
                        "root_type": row.get("type"),
                        "storage_type": row.get("storage_type"),
                        "dimensions": row.get("dimensions"),
                        "extent_bytes": ex["end"] - ex["start"],
                        "byte_offset": addr - ex["start"],
                        "extent_basis": ex["basis"],
                    })

        if addr is None:
            classification = "UNRESOLVED_ADDRESS"
        elif root_matches:
            classification = "ROOT_MATCH"
        elif axis_matches:
            classification = "AXIS_MATCH"
        elif overlaps:
            classification = "ALIAS_OVERLAP"
        else:
            classification = "NOT_REPRESENTED"

        coordinate_labels = sorted({
            str(scalar.get("address_space") or ""),
            *[str(r.get("address_space") or "") for r in root_matches + axis_matches],
        } - {""})
        coordinate_label_mismatch = len(coordinate_labels) > 1
        row_out = {
            "address": addr,
            "address_hex": scalar.get("address_hex") or (f"0x{addr:05X}" if addr is not None else ""),
            "classification": classification,
            "scalar_address_space": scalar.get("address_space"),
            "matched_v22_address_spaces": coordinate_labels,
            "coordinate_label_mismatch": coordinate_label_mismatch,
            "root_matches": [
                {"record_id": r.get("record_id"), "address": r.get("address"), "name": r.get("name"), "type": r.get("type")}
                for r in root_matches
            ],
            "axis_matches": [
                {"record_id": r.get("record_id"), "root_address": r.get("root_address"), "root_name": r.get("root_name"), "slot_index": r.get("slot_index"), "name": r.get("name"), "type": r.get("type"), "address": r.get("address")}
                for r in axis_matches
            ],
            "alias_overlaps": overlaps,
            "alias_overlap_count": len(overlaps),
            "extent_checks_incomplete": bool(unresolved_extent_roots),
            "unresolved_extent_root_count": len(unresolved_extent_roots),
            "ref_count": scalar.get("ref_count"),
            "load_forms": scalar.get("load_forms"),
            "deref_hints": scalar.get("deref_hints"),
            "deref_pcs": scalar.get("deref_pcs"),
            "u8_preview": scalar.get("u8_preview"),
            "u16_preview": scalar.get("u16_preview"),
            "u32_preview": scalar.get("u32_preview"),
            "span": scalar.get("span"),
            "evidence_class": scalar.get("evidence_class"),
            "provider": scalar.get("provider"),
            "is_target_proof": False,
            "semantic_disposition": "UNRESOLVED",
        }
        output.append(row_out)
        counts[classification] += 1

    summary = {
        "schema": "el19a-scalar-v22-reconciliation-v1",
        "scalar_candidate_count": len(scalars),
        "classification_counts": dict(sorted(counts.items())),
        "v22_root_count": len(roots),
        "v22_axis_addressed_row_count": len(axes),
        "v22_unique_root_addresses": len(root_by_addr),
        "v22_unique_axis_addresses": len(axis_by_addr),
        "known_root_extent_count": len(extents),
        "unresolved_root_extent_count": len(unresolved_extent_roots),
        "coordinate_label_mismatch_count": sum(1 for r in output if r["coordinate_label_mismatch"]),
        "extent_basis": "V22 inventory dimensions multiplied by byte width from storage_type; no independent physical extent claim",
        "classification_boundary": "Exact root/axis address membership and half-open overlap against known root extents only; NOT_REPRESENTED is not a non-calibration or code-constant verdict.",
        "promotion_performed": False,
    }
    return output, summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--catalogue", type=Path, required=True)
    ap.add_argument("--inventory", type=Path, required=True)
    ap.add_argument("--rom", type=Path, required=True)
    ap.add_argument("--xml", type=Path, required=True)
    ap.add_argument("--out-tsv", type=Path, required=True)
    ap.add_argument("--out-json", type=Path, required=True)
    args = ap.parse_args(argv)

    catalogue = json.loads(args.catalogue.read_text(encoding="utf-8"))
    inventory_rows = list(csv.DictReader(args.inventory.open("r", encoding="utf-8-sig", newline=""), delimiter="\t"))
    rows, summary = reconcile(catalogue, inventory_rows)

    args.out_tsv.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    columns = [
        "address", "address_hex", "classification", "scalar_address_space",
        "matched_v22_address_spaces", "coordinate_label_mismatch",
        "root_matches", "axis_matches", "alias_overlaps", "alias_overlap_count",
        "extent_checks_incomplete", "unresolved_extent_root_count",
        "ref_count", "load_forms", "deref_hints", "deref_pcs",
        "u8_preview", "u16_preview", "u32_preview", "span",
        "evidence_class", "provider", "is_target_proof", "semantic_disposition",
    ]
    with args.out_tsv.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columns, delimiter="\t", lineterminator="\n")
        w.writeheader()
        for row in rows:
            w.writerow({k: json.dumps(row[k], sort_keys=True) if isinstance(row[k], (list, dict)) else row[k] for k in columns})

    manifest = {
        **summary,
        "inputs": {
            "catalogue": {"path": str(args.catalogue), "sha256": sha256_file(args.catalogue), "size_bytes": args.catalogue.stat().st_size},
            "inventory": {"path": str(args.inventory), "sha256": sha256_file(args.inventory), "size_bytes": args.inventory.stat().st_size},
            "target_rom": {"path": str(args.rom), "sha256": sha256_file(args.rom), "size_bytes": args.rom.stat().st_size},
            "v22_xml": {"path": str(args.xml), "sha256": sha256_file(args.xml), "size_bytes": args.xml.stat().st_size},
        },
        "outputs": {
            "tsv": {"path": str(args.out_tsv), "sha256": sha256_file(args.out_tsv), "size_bytes": args.out_tsv.stat().st_size},
        },
    }
    args.out_json.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    manifest["outputs"]["json"] = {"path": str(args.out_json), "sha256": sha256_file(args.out_json), "size_bytes": args.out_json.stat().st_size}
    # Rewrite once so the manifest contains its own output hash without circularity.
    args.out_json.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
