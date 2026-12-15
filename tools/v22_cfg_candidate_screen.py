#!/usr/bin/env python3
"""Width-aware, explicitly non-semantic screening of CFG-absent V22 addresses.

The CFG helper dimensions/type define a bounded decode window for screening only.
They are not independently verified object extents and must not be promoted to
table definitions without consumer/control-flow evidence.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

FIELDS = [
    "address", "address_hex", "cfg_classification", "helper", "helper_hex",
    "helper_kind", "call_pc", "call_pc_hex", "dim1", "dim2", "elem_type",
    "byte_order", "element_width_bytes", "element_count", "window_bytes",
    "distinct_byte_values", "distinct_element_values", "element_min",
    "element_max", "payload_sha256", "rom_sha256", "extent_status",
    "screening_result", "candidate_table_status", "semantic_disposition",
]

WIDTHS = {"uint8": 1, "int8": 1, "uint16": 2, "int16": 2}


def screen_candidate(rom: bytes, row: dict[str, str], endian: str) -> dict[str, str]:
    address = int(row["address"], 0) if row["address"].lower().startswith("0x") else int(row["address"])
    dim1, dim2 = int(row["dim1"]), int(row["dim2"])
    elem_type = row["elem_type"].strip().lower()
    if dim1 <= 0 or dim2 <= 0:
        raise ValueError(f"invalid helper dimensions at {row.get('address_hex')}")
    if elem_type not in WIDTHS:
        raise ValueError(f"unsupported element type {elem_type!r} at {row.get('address_hex')}")
    width = WIDTHS[elem_type]
    count = dim1 * dim2
    length = count * width
    if address < 0 or address + length > len(rom):
        raise ValueError(f"helper-shaped window out of ROM bounds at {row.get('address_hex')}")
    payload = rom[address:address + length]
    signed = elem_type.startswith("int")
    values = [
        int.from_bytes(payload[i:i + width], byteorder=endian, signed=signed)
        for i in range(0, length, width)
    ]
    unique_values = set(values)
    rom_sha = hashlib.sha256(rom).hexdigest()
    payload_sha = hashlib.sha256(payload).hexdigest()
    return {
        "address": str(address),
        "address_hex": row.get("address_hex") or f"0x{address:05X}",
        "cfg_classification": row["classification"],
        "helper": row.get("helper", ""),
        "helper_hex": row.get("helper_hex", ""),
        "helper_kind": row.get("helper_kind", ""),
        "call_pc": row.get("call_pc", ""),
        "call_pc_hex": row.get("call_pc_hex", ""),
        "dim1": str(dim1),
        "dim2": str(dim2),
        "elem_type": elem_type,
        "byte_order": endian,
        "element_width_bytes": str(width),
        "element_count": str(count),
        "window_bytes": str(length),
        "distinct_byte_values": str(len(set(payload))),
        "distinct_element_values": str(len(unique_values)),
        "element_min": str(min(values)) if values else "",
        "element_max": str(max(values)) if values else "",
        "payload_sha256": payload_sha,
        "rom_sha256": rom_sha,
        "extent_status": "CFG_HELPER_SHAPE_ONLY_NOT_INDEPENDENTLY_VERIFIED",
        "screening_result": "NONFLAT_ELEMENT_PAYLOAD" if len(unique_values) > 1 else "FLAT_ELEMENT_PAYLOAD",
        "candidate_table_status": "NOT_ESTABLISHED",
        "semantic_disposition": "UNRESOLVED",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--reconciliation", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--expected-rom-sha256", required=True)
    parser.add_argument("--endian", choices=("big", "little"), default="big")
    args = parser.parse_args()

    rom = args.rom.read_bytes()
    actual_sha = hashlib.sha256(rom).hexdigest()
    if actual_sha.lower() != args.expected_rom_sha256.lower():
        raise SystemExit(f"ROM SHA-256 mismatch: expected {args.expected_rom_sha256}, got {actual_sha}")

    with args.reconciliation.open("r", encoding="utf-8", newline="") as handle:
        source_rows = list(csv.DictReader(handle, delimiter="\t"))
    selected = [
        row for row in source_rows
        if row.get("classification") in {"ROOT_ABSENT", "AXIS_ABSENT", "HOLD"}
    ]
    results = [screen_candidate(rom, row, args.endian) for row in selected]
    results.sort(key=lambda row: int(row["address"]))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)

    print(json.dumps({
        "rom_sha256": actual_sha,
        "selected_cfg_addresses": len(selected),
        "screened_rows": len(results),
        "results": [
            {
                "address_hex": row["address_hex"],
                "window_bytes": int(row["window_bytes"]),
                "distinct_byte_values": int(row["distinct_byte_values"]),
                "distinct_element_values": int(row["distinct_element_values"]),
                "screening_result": row["screening_result"],
                "semantic_disposition": row["semantic_disposition"],
            }
            for row in results
        ],
        "output": str(args.out),
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
