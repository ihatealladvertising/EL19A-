#!/usr/bin/env python3
"""Validate EMS3110 Motorola S-record images and split exact populated regions.

This is an import-preparation utility, not a firmware disassembler. It preserves
holes, normalizes direct 1 MiB offsets into the TriCore 0xA0000000 alias, and
labels bytes outside the A2L-declared CAL segment as unclassified. It never
asserts that such bytes are executable code.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

FLASH_BASE_DEFAULT = 0xA0000000
FLASH_SIZE_DEFAULT = 0x00100000
CAL_BASE_DEFAULT = 0xA0020000
CAL_SIZE_DEFAULT = 0x0001E400

_ADDRESS_BYTES = {
    "0": 2, "1": 2, "2": 3, "3": 4,
    "5": 2, "6": 3,
    "7": 4, "8": 3, "9": 2,
}
_DATA_TYPES = {"1", "2", "3"}
_TERMINATION_TYPES = {"7", "8", "9"}


@dataclass(frozen=True)
class SRecord:
    record_type: str
    address: int
    data: bytes
    line_number: int


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_srecord_line(line: str, line_number: int) -> SRecord | None:
    line = line.strip()
    if not line:
        return None
    if len(line) < 4 or line[0] != "S" or line[1] not in _ADDRESS_BYTES:
        raise ValueError(f"line {line_number}: unsupported S-record header")
    payload_hex = line[2:]
    if len(payload_hex) % 2 or not re.fullmatch(r"[0-9A-Fa-f]+", payload_hex):
        raise ValueError(f"line {line_number}: malformed hexadecimal record")
    raw = bytes.fromhex(payload_hex)
    count = raw[0]
    if len(raw) != count + 1:
        raise ValueError(
            f"line {line_number}: count says {count} bytes, record contains {len(raw)-1}"
        )
    if (sum(raw) & 0xFF) != 0xFF:
        raise ValueError(f"line {line_number}: S-record checksum mismatch")

    record_type = line[1]
    address_bytes = _ADDRESS_BYTES[record_type]
    if count < address_bytes + 1:
        raise ValueError(f"line {line_number}: record too short for address/checksum")
    address = int.from_bytes(raw[1:1 + address_bytes], "big")
    data = raw[1 + address_bytes:-1]

    if record_type in _DATA_TYPES:
        return SRecord(record_type, address, data, line_number)
    if record_type in _TERMINATION_TYPES:
        return SRecord(record_type, address, data, line_number)
    return SRecord(record_type, address, data, line_number)


def parse_srecords(text: str) -> tuple[list[SRecord], Counter[str]]:
    records: list[SRecord] = []
    counts: Counter[str] = Counter()
    for number, raw_line in enumerate(text.splitlines(), start=1):
        if not raw_line.strip():
            continue
        rec = parse_srecord_line(raw_line, number)
        if rec is None:
            continue
        records.append(rec)
        counts[rec.record_type] += 1
    if not records:
        raise ValueError("no S-records found")
    return records, counts


def normalize_address(
    address: int, flash_base: int = FLASH_BASE_DEFAULT,
    flash_size: int = FLASH_SIZE_DEFAULT,
) -> int:
    """Convert direct image offsets to the TriCore flash alias; preserve aliases."""
    if 0 <= address < flash_size:
        normalized = flash_base + address
    elif flash_base <= address < flash_base + flash_size:
        normalized = address
    else:
        raise ValueError(f"record address 0x{address:X} outside accepted flash window")
    return normalized


def build_sparse_image(
    records: Iterable[SRecord],
    flash_base: int = FLASH_BASE_DEFAULT,
    flash_size: int = FLASH_SIZE_DEFAULT,
) -> tuple[dict[int, int], dict[str, int]]:
    memory: dict[int, int] = {}
    payload_bytes = 0
    data_record_count = 0
    entry_records: list[dict[str, int | str]] = []
    duplicate_same_byte_writes = 0

    for rec in records:
        if rec.record_type in _DATA_TYPES:
            data_record_count += 1
            payload_bytes += len(rec.data)
            start = normalize_address(rec.address, flash_base, flash_size)
            end = start + len(rec.data)
            if end > flash_base + flash_size:
                raise ValueError(
                    f"line {rec.line_number}: data crosses the end of the flash window"
                )
            for offset, value in enumerate(rec.data):
                address = start + offset
                previous = memory.get(address)
                if previous is not None:
                    if previous != value:
                        raise ValueError(
                            f"line {rec.line_number}: conflicting overlap at 0x{address:X}"
                        )
                    duplicate_same_byte_writes += 1
                else:
                    memory[address] = value
        elif rec.record_type in _TERMINATION_TYPES:
            entry_records.append({
                "record_type": rec.record_type,
                "raw_address": rec.address,
                "address_interpretation": (
                    "termination-record address preserved raw; execution-entry semantics "
                    "are unverified and it is not used as a load address"
                ),
                "line_number": rec.line_number,
            })

    if not memory:
        raise ValueError("no S1/S2/S3 data records found")
    stats = {
        "data_record_count": data_record_count,
        "record_payload_bytes": payload_bytes,
        "unique_populated_bytes": len(memory),
        "duplicate_same_byte_writes": duplicate_same_byte_writes,
        "entry_record_count": len(entry_records),
    }
    return memory, {"stats": stats, "entries": entry_records}  # type: ignore[return-value]


def contiguous_regions(memory: dict[int, int]) -> list[tuple[int, bytes]]:
    addresses = sorted(memory)
    if not addresses:
        return []
    regions: list[tuple[int, bytearray]] = []
    start = previous = addresses[0]
    chunk = bytearray([memory[start]])
    for address in addresses[1:]:
        if address == previous + 1:
            chunk.append(memory[address])
        else:
            regions.append((start, bytes(chunk)))
            start = address
            chunk = bytearray([memory[address]])
        previous = address
    regions.append((start, bytes(chunk)))
    return regions


def classify_region(
    start: int, end_exclusive: int, cal_base: int, cal_size: int
) -> str:
    cal_end = cal_base + cal_size
    if start >= cal_base and end_exclusive <= cal_end:
        return "A2L_CAL"
    if end_exclusive <= cal_base or start >= cal_end:
        return "OUTSIDE_A2L_CAL_UNCLASSIFIED"
    return "CROSSES_A2L_CAL_BOUNDARY_SPLIT_REQUIRED"


def split_at_cal_boundary(
    regions: list[tuple[int, bytes]], cal_base: int, cal_size: int
) -> list[tuple[int, bytes, str]]:
    cal_end = cal_base + cal_size
    result: list[tuple[int, bytes, str]] = []
    for start, data in regions:
        end = start + len(data)
        cuts = sorted({start, end, *(x for x in (cal_base, cal_end) if start < x < end)})
        for left, right in zip(cuts, cuts[1:]):
            segment = data[left - start:right - start]
            result.append((
                left, segment,
                classify_region(left, right, cal_base, cal_size),
            ))
    return result


def convert_file(
    source: Path, output_dir: Path, flash_base: int = FLASH_BASE_DEFAULT,
    flash_size: int = FLASH_SIZE_DEFAULT, cal_base: int = CAL_BASE_DEFAULT,
    cal_size: int = CAL_SIZE_DEFAULT,
) -> dict:
    raw = source.read_bytes()
    text = raw.decode("ascii")
    records, type_counts = parse_srecords(text)
    memory, detail = build_sparse_image(records, flash_base, flash_size)
    regions = split_at_cal_boundary(contiguous_regions(memory), cal_base, cal_size)
    output_dir.mkdir(parents=True, exist_ok=True)

    region_rows = []
    for index, (start, data, classification) in enumerate(regions):
        end = start + len(data)
        name = f"region_{index:02d}_{start:08X}_{end:08X}_{classification}.bin"
        (output_dir / name).write_bytes(data)
        region_rows.append({
            "file": name,
            "start": f"0x{start:08X}",
            "end_exclusive": f"0x{end:08X}",
            "length": len(data),
            "sha256": sha256(data),
            "classification": classification,
            "executable": False,
        })

    manifest = {
        "schema": "ems3110-srec-segment-manifest-v1",
        "source_file": source.name,
        "source_sha256": sha256(raw),
        "flash_base": f"0x{flash_base:08X}",
        "flash_size": f"0x{flash_size:X}",
        "a2l_cal_segment": {
            "start": f"0x{cal_base:08X}",
            "end_exclusive": f"0x{cal_base + cal_size:08X}",
            "size": cal_size,
        },
        "record_type_counts": dict(sorted(type_counts.items())),
        **detail["stats"],
        "termination_records": detail["entries"],
        "regions": region_rows,
        "interpretation": (
            "Address-normalized sparse S-record regions only. "
            "OUTSIDE_A2L_CAL_UNCLASSIFIED does not mean executable code."
        ),
    }
    (output_dir / "image_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return manifest


def _hex_int(value: str) -> int:
    return int(value, 0)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Input Motorola S-record .ULP/.S19/.HEX")
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--flash-base", type=_hex_int, default=FLASH_BASE_DEFAULT)
    parser.add_argument("--flash-size", type=_hex_int, default=FLASH_SIZE_DEFAULT)
    parser.add_argument("--cal-base", type=_hex_int, default=CAL_BASE_DEFAULT)
    parser.add_argument("--cal-size", type=_hex_int, default=CAL_SIZE_DEFAULT)
    args = parser.parse_args()
    manifest = convert_file(
        args.source, args.out_dir, args.flash_base, args.flash_size,
        args.cal_base, args.cal_size,
    )
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
