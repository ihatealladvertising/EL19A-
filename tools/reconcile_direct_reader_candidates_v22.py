#!/usr/bin/env python3
"""Numeric-only reconciliation of direct-reader candidate bases against V22 inventory.

Direct-reader candidates use coordinate label rom_ea_candidate while V22
inventory rows use file_offset. This report preserves that mismatch and does
not claim a verified address-space translation.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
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


def as_int(value: Any) -> int | None:
    if value is None or str(value).strip() == "":
        return None
    value = str(value).strip()
    try:
        return int(value, 0)
    except ValueError:
        return int(value, 10)


def root_extent(row: dict) -> tuple[int | None, int | None, str]:
    start = as_int(row.get("address_numeric"))
    if start is None:
        return None, None, "MISSING_ROOT_ADDRESS"
    storage = str(row.get("storage_type") or "").strip().lower()
    width = WIDTHS.get(storage)
    if width is None:
        return start, None, f"UNKNOWN_STORAGE_TYPE:{storage or 'blank'}"
    sx = as_int(row.get("sizex")) or 1
    sy = as_int(row.get("sizey")) or 1
    if sx <= 0 or sy <= 0:
        return start, None, "INVALID_DIMENSIONS"
    return start, start + sx * sy * width, "V22_INVENTORY_DIMENSIONS_AND_STORAGE_WIDTH"


def reconcile(direct_scan: dict, inventory_rows: list[dict]) -> tuple[list[dict], dict]:
    roots = [r for r in inventory_rows if r.get("role") == "ROOT"]
    axes = [
        r for r in inventory_rows
        if r.get("role") == "AXIS" and as_int(r.get("address_numeric")) is not None
    ]
    root_by_addr: dict[int, list[dict]] = defaultdict(list)
    axis_by_addr: dict[int, list[dict]] = defaultdict(list)
    extents = []
    unresolved_extents = []

    for root in roots:
        start, end, basis = root_extent(root)
        if start is not None:
            root_by_addr[start].append(root)
        if start is not None and end is not None:
            extents.append({"start": start, "end": end, "row": root, "basis": basis})
        elif start is not None:
            unresolved_extents.append(root)

    for axis in axes:
        addr = as_int(axis.get("address_numeric"))
        if addr is not None:
            axis_by_addr[addr].append(axis)

    candidates = direct_scan.get("candidates", [])
    rows = []
    counts = Counter()
    for candidate in candidates:
        addr = as_int(candidate.get("object_base"))
        roots_at = root_by_addr.get(addr, []) if addr is not None else []
        axes_at = axis_by_addr.get(addr, []) if addr is not None else []
        overlaps = []
        if addr is not None and not roots_at and not axes_at:
            for extent in extents:
                if extent["start"] <= addr < extent["end"]:
                    root = extent["row"]
                    overlaps.append({
                        "root_address": root.get("address"),
                        "root_address_numeric": extent["start"],
                        "root_name": root.get("name"),
                        "root_type": root.get("type"),
                        "storage_type": root.get("storage_type"),
                        "dimensions": root.get("dimensions"),
                        "extent_bytes": extent["end"] - extent["start"],
                        "byte_offset": addr - extent["start"],
                        "extent_basis": extent["basis"],
                    })

        if addr is None:
            classification = "UNRESOLVED_OBJECT_BASE"
        elif roots_at:
            classification = "ROOT_NUMERIC_MATCH"
        elif axes_at:
            classification = "AXIS_NUMERIC_MATCH"
        elif overlaps:
            classification = "ALIAS_OVERLAP_NUMERIC"
        else:
            classification = "NOT_REPRESENTED_NUMERIC"

        row = {
            "candidate_id": candidate.get("candidate_id"),
            "object_base": addr,
            "object_base_hex": candidate.get("object_base_hex") or (f"0x{addr:05X}" if addr is not None else ""),
            "classification": classification,
            "candidate_address_space": candidate.get("address_space"),
            "v22_address_space": "file_offset",
            "coordinate_join_basis": "numeric equality only; rom_ea_candidate to file_offset translation is not independently verified",
            "coordinate_mapping_verified": False,
            "root_matches": [
                {"record_id": x.get("record_id"), "address": x.get("address"), "name": x.get("name"), "type": x.get("type")}
                for x in roots_at
            ],
            "axis_matches": [
                {"record_id": x.get("record_id"), "root_address": x.get("root_address"), "root_name": x.get("root_name"), "slot_index": x.get("slot_index"), "name": x.get("name"), "type": x.get("type"), "address": x.get("address")}
                for x in axes_at
            ],
            "alias_overlaps": overlaps,
            "alias_overlap_count": len(overlaps),
            "extent_checks_incomplete": bool(unresolved_extents),
            "unresolved_root_extent_count": len(unresolved_extents),
            "element_width_bytes": candidate.get("element_width_bytes"),
            "extent_bytes": candidate.get("extent_bytes"),
            "extent_status": candidate.get("extent_status"),
            "minimum_observed_span_bytes": candidate.get("minimum_observed_span_bytes"),
            "observed_offsets": candidate.get("observed_offsets"),
            "reader_sites": candidate.get("reader_sites"),
            "discovery_class": candidate.get("discovery_class"),
            "target_read_instruction_observed": candidate.get("target_read_instruction_observed"),
            "candidate_window": candidate.get("candidate_window"),
            "observation_ids": candidate.get("observations"),
            "physical_semantics": candidate.get("physical_semantics", "UNRESOLVED"),
            "is_target_proof": False,
            "semantic_disposition": "UNRESOLVED",
        }
        rows.append(row)
        counts[classification] += 1

    base_counts = Counter(as_int(c.get("object_base")) for c in candidates)
    duplicate_bases = {
        f"0x{addr:05X}": count for addr, count in sorted(base_counts.items())
        if addr is not None and count > 1
    }
    coverage = direct_scan.get("coverage", {})
    summary = {
        "schema": "el19a-direct-reader-v22-numeric-reconciliation-v1",
        "direct_reader_candidate_rows": len(candidates),
        "unique_direct_reader_object_bases": len([x for x in base_counts if x is not None]),
        "duplicate_base_rows": sum(n - 1 for n in base_counts.values() if n > 1),
        "duplicate_base_details": duplicate_bases,
        "classification_counts": dict(sorted(counts.items())),
        "v22_root_count": len(roots),
        "v22_addressed_axis_row_count": len(axes),
        "v22_unique_root_addresses": len(root_by_addr),
        "v22_unique_axis_addresses": len(axis_by_addr),
        "known_root_extent_count": len(extents),
        "unresolved_root_extent_count": len(unresolved_extents),
        "provider_coverage": {
            "direct_rom_read_candidate_count": coverage.get("direct_rom_read_candidate_count"),
            "direct_rom_read_observation_count": coverage.get("direct_rom_read_observation_count"),
            "unresolved_base_or_provenance_count": coverage.get("unresolved_base_or_provenance_count"),
            "literal_pointer_seed_count": coverage.get("literal_pointer_seed_count"),
            "routine_scanned_count": coverage.get("routine_scanned_count"),
            "routine_failure_count": coverage.get("routine_failure_count"),
        },
        "historical_wo90296_objective_count": 2066,
        "historical_count_delta_rows": len(candidates) - 2066,
        "historical_count_note": "WO90296 objective cites 2,066 direct-read candidates; this rerun is 2,072 candidate rows. The historical raw candidate set was not available for row-level comparison.",
        "coordinate_join_status": "NUMERIC_ONLY_UNVERIFIED",
        "extent_basis": "V22 inventory dimensions multiplied by byte width from storage_type; candidate extents remain NOT_PROVEN.",
        "classification_boundary": "Numeric root/axis membership and half-open overlap against known V22 root extents only. NOT_REPRESENTED_NUMERIC is not a non-calibration or code-constant verdict.",
        "promotion_performed": False,
    }
    return rows, summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--direct-reader-json", type=Path, required=True)
    ap.add_argument("--inventory", type=Path, required=True)
    ap.add_argument("--rom", type=Path, required=True)
    ap.add_argument("--xml", type=Path, required=True)
    ap.add_argument("--out-tsv", type=Path, required=True)
    ap.add_argument("--out-json", type=Path, required=True)
    args = ap.parse_args(argv)

    direct_scan = json.loads(args.direct_reader_json.read_text(encoding="utf-8"))
    with args.inventory.open("r", encoding="utf-8-sig", newline="") as f:
        inventory_rows = list(csv.DictReader(f, delimiter="\t"))
    rows, summary = reconcile(direct_scan, inventory_rows)

    args.out_tsv.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    columns = [
        "candidate_id", "object_base", "object_base_hex", "classification",
        "candidate_address_space", "v22_address_space", "coordinate_join_basis",
        "coordinate_mapping_verified", "root_matches", "axis_matches",
        "alias_overlaps", "alias_overlap_count", "extent_checks_incomplete",
        "unresolved_root_extent_count", "element_width_bytes", "extent_bytes",
        "extent_status", "minimum_observed_span_bytes", "observed_offsets",
        "reader_sites", "discovery_class", "target_read_instruction_observed",
        "candidate_window", "observation_ids", "physical_semantics",
        "is_target_proof", "semantic_disposition",
    ]
    with args.out_tsv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({
                key: json.dumps(row[key], sort_keys=True) if isinstance(row[key], (list, dict)) else row[key]
                for key in columns
            })

    manifest = {
        **summary,
        "inputs": {
            "direct_reader_json": {"path": str(args.direct_reader_json), "sha256": sha256_file(args.direct_reader_json), "size_bytes": args.direct_reader_json.stat().st_size},
            "inventory": {"path": str(args.inventory), "sha256": sha256_file(args.inventory), "size_bytes": args.inventory.stat().st_size},
            "target_rom": {"path": str(args.rom), "sha256": sha256_file(args.rom), "size_bytes": args.rom.stat().st_size},
            "v22_xml": {"path": str(args.xml), "sha256": sha256_file(args.xml), "size_bytes": args.xml.stat().st_size},
        },
        "outputs": {
            "tsv": {"path": str(args.out_tsv), "sha256": sha256_file(args.out_tsv), "size_bytes": args.out_tsv.stat().st_size},
        },
    }
    args.out_json.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
