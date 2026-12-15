#!/usr/bin/env python3
"""Reconcile WO90288 DAT basename ambiguity using inventory and historical SHA-256.

This is a metadata-only join. It never opens or decodes DAT payloads.
Run from any working directory; paths are resolved relative to the repository root.
"""
from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "EVIDENCE" / "REPROGRAMMING_CORPUS_DISCOVERY"
UNRESOLVED = BASE / "repro_unresolved_references.tsv"
INVENTORY = BASE / "repro_file_inventory.tsv"
SCAN_SOURCES = ROOT / "EVIDENCE" / "NISSAN_ROM_FAMILY_INDEX" / "nissan_rom_scan_sources.tsv"
OUTPUT = BASE / "repro_dat_identity_reconciliation.tsv"
TARGET_TYPES = {
    "conflicting_container_sha_for_basename_in_historical_index",
    "ambiguous_basename_multiple_inventory_paths",
}


def read_tsv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def norm_sha(value: str) -> str:
    value = (value or "").strip().lower()
    if value.startswith("dat:"):
        value = value[4:]
    return value


def basename(value: str) -> str:
    return (value or "").replace("\\", "/").rsplit("/", 1)[-1].casefold()


def main() -> None:
    unresolved = [r for r in read_tsv(UNRESOLVED) if r["unresolved_type"] in TARGET_TYPES]
    inventory = read_tsv(INVENTORY)
    scan_sources = read_tsv(SCAN_SOURCES)

    inv_by_name: dict[str, list[dict[str, str]]] = defaultdict(list)
    scan_by_name: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in inventory:
        inv_by_name[basename(row["rel_path"])].append(row)
    for row in scan_sources:
        scan_by_name[basename(row["filename"])].append(row)

    names = sorted({r["subject"].casefold() for r in unresolved})
    fields = [
        "unresolved_ids", "unresolved_types", "basename", "inventory_record_ids",
        "inventory_paths", "inventory_path_count", "inventory_size_bytes",
        "inventory_sha256", "historical_scan_row_count", "historical_datasets",
        "raw_container_sha256_forms", "normalized_historical_container_sha256",
        "decoded_rom_sha256_values", "historical_scan_statuses",
        "exact_inventory_historical_sha_match", "duplicate_paths_same_sha_and_size",
        "resolution_class", "disposition",
    ]
    output = []
    for name in names:
        ur = [r for r in unresolved if r["subject"].casefold() == name]
        ir = inv_by_name.get(name, [])
        sr = scan_by_name.get(name, [])
        inv_hashes = sorted({norm_sha(r["sha256"]) for r in ir if r["sha256"]})
        hist_hashes = sorted({norm_sha(r["container_sha256"]) for r in sr if r["container_sha256"]})
        raw_hashes = sorted({r["container_sha256"] for r in sr if r["container_sha256"]})
        sizes = sorted({r["bytes"] for r in ir if r["bytes"]})
        paths = sorted({r["rel_path"] for r in ir if r["rel_path"]})
        decoded = sorted({r["decoded_rom_sha256"] for r in sr if r["decoded_rom_sha256"]})
        datasets = sorted({r["dataset"] for r in sr if r["dataset"]})
        statuses = sorted({r["scan_status"] for r in sr if r["scan_status"]})
        conflict = any(r["unresolved_type"] == "conflicting_container_sha_for_basename_in_historical_index" for r in ur)
        ambiguous = any(r["unresolved_type"] == "ambiguous_basename_multiple_inventory_paths" for r in ur)
        hash_match = len(inv_hashes) == 1 and len(hist_hashes) == 1 and inv_hashes[0] == hist_hashes[0]
        paths_equal = len(paths) <= 1 or (len(inv_hashes) == 1 and len(sizes) == 1 and len(ir) == len(paths))
        if conflict and ambiguous:
            cls = "PREFIX_NORMALIZED_AND_DUPLICATE_PATHS_IDENTICAL"
        elif conflict:
            cls = "PREFIX_NORMALIZED_CONTAINER_SHA"
        else:
            cls = "DUPLICATE_PATHS_IDENTICAL_SHA"
        output.append({
            "unresolved_ids": ";".join(sorted(r["unresolved_id"] for r in ur)),
            "unresolved_types": ";".join(sorted({r["unresolved_type"] for r in ur})),
            "basename": name,
            "inventory_record_ids": ";".join(r["record_id"] for r in ir),
            "inventory_paths": ";".join(paths),
            "inventory_path_count": str(len(paths)),
            "inventory_size_bytes": ";".join(sizes),
            "inventory_sha256": ";".join(inv_hashes),
            "historical_scan_row_count": str(len(sr)),
            "historical_datasets": ";".join(datasets),
            "raw_container_sha256_forms": ";".join(raw_hashes),
            "normalized_historical_container_sha256": ";".join(hist_hashes),
            "decoded_rom_sha256_values": ";".join(decoded),
            "historical_scan_statuses": ";".join(statuses),
            "exact_inventory_historical_sha_match": str(hash_match).lower(),
            "duplicate_paths_same_sha_and_size": str(paths_equal).lower(),
            "resolution_class": cls,
            "disposition": "RESOLVED_NO_DECODE_REQUIRED" if hash_match and paths_equal else "BLOCKED_REVIEW_REQUIRED",
        })

    if len(output) != 49 or any(r["disposition"] != "RESOLVED_NO_DECODE_REQUIRED" for r in output):
        raise SystemExit(f"Reconciliation gate failed: rows={len(output)}")
    with OUTPUT.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(output)
    print(f"Wrote {len(output)} reconciled DAT basenames to {OUTPUT}")


if __name__ == "__main__":
    main()
