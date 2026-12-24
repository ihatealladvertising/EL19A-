#!/usr/bin/env python3
"""Small, read-only front end for SH7055/SH7058 lookup-table discovery.

This command deliberately stays much smaller than auto_define_rom.py and the
context-aware scanner. It runs the repository's existing helper/call scanner
for one ROM and writes a compact list of call-backed table candidates.

It does not infer names, units, semantic roles, or tuning scalings. It cannot
guarantee discovery of data arrays that are not referenced through a currently
recognized lookup helper.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
for item in (ROOT, TOOLS):
    if str(item) not in sys.path:
        sys.path.insert(0, str(item))

from sh7058_cross_rom_scanner import (  # noqa: E402
    build_scan_export,
    discover_helpers,
    extract_calls,
    load_xml_tables,
)
from sh705x_rom_loader import load_any_rom, parse_nissan_metadata  # noqa: E402


TABLE_FIELDS = [
    "table_address",
    "helper_kind",
    "element_type",
    "dim1",
    "dim2",
    "byte_length",
    "end_exclusive",
    "in_bounds",
    "distinct_byte_values",
    "payload_sha256",
    "call_site_count",
    "call_sites",
    "axis1_variants",
    "axis2_variants",
    "geometry_conflict",
    "axis1_conflict",
    "axis2_conflict",
]

AXIS_FIELDS = [
    "axis_address",
    "axis_number",
    "element_type",
    "point_count",
    "end_exclusive",
    "sha256",
    "table_addresses",
]

UNRESOLVED_FIELDS = [
    "call_pc",
    "helper_hex",
    "helper_kind",
    "call_form",
    "raw_r4",
    "raw_r5",
    "raw_r6",
    "resolution_status",
]


def _json_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, sort_keys=True, separators=(",", ":"))
    return str(value)


def _write_tsv(path: Path, fields: List[str], rows: Iterable[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=fields, delimiter="\t",
            lineterminator="\n", extrasaction="ignore",
        )
        writer.writeheader()
        for row in rows:
            writer.writerow({key: _json_cell(row.get(key)) for key in fields})


def _safe_stem(path: Path) -> str:
    stem = path.stem or "rom"
    return re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._") or "rom"


def _table_rows(scan: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for table in scan.get("tables", []):
        for variant in table.get("geometry_variants", []):
            rows.append({
                "table_address": table.get("table_hex"),
                "helper_kind": variant.get("helper_kind"),
                "element_type": variant.get("element_type"),
                "dim1": variant.get("dim1"),
                "dim2": variant.get("dim2"),
                "byte_length": variant.get("byte_length"),
                "end_exclusive": variant.get("end_exclusive_hex"),
                "in_bounds": variant.get("in_bounds"),
                "distinct_byte_values": variant.get("distinct_byte_values"),
                "payload_sha256": variant.get("payload_sha256"),
                "call_site_count": len(table.get("call_pcs", [])),
                "call_sites": table.get("call_pcs", []),
                "axis1_variants": table.get("axis1_variants", []),
                "axis2_variants": table.get("axis2_variants", []),
                "geometry_conflict": table.get("geometry_conflict"),
                "axis1_conflict": table.get("axis1_conflict"),
                "axis2_conflict": table.get("axis2_conflict"),
            })
    return rows


def _axis_rows(scan: Dict[str, Any]) -> List[Dict[str, Any]]:
    # The scanner has already computed typed byte spans and hashes. Preserve
    # those source facts rather than guessing engineering units or monotonicity.
    axes: Dict[tuple, Dict[str, Any]] = {}
    for table in scan.get("tables", []):
        for axis_number, key in ((1, "axis1_variants"), (2, "axis2_variants")):
            for axis in table.get(key, []):
                ident = (
                    axis_number, axis.get("address"), axis.get("type"), axis.get("count"),
                    axis.get("end_exclusive"), axis.get("sha256"),
                )
                row = axes.setdefault(ident, {
                    "axis_address": axis.get("address"),
                    "axis_number": axis_number,
                    "element_type": axis.get("type"),
                    "point_count": axis.get("count"),
                    "end_exclusive": axis.get("end_exclusive"),
                    "sha256": axis.get("sha256"),
                    "table_addresses": [],
                })
                table_address = table.get("table_hex")
                if table_address and table_address not in row["table_addresses"]:
                    row["table_addresses"].append(table_address)
    result = list(axes.values())
    for row in result:
        row["table_addresses"].sort()
    result.sort(key=lambda x: (
        x.get("axis_address") or "", x.get("axis_number") or 0,
        x.get("point_count") or 0, x.get("sha256") or "",
    ))
    return result


def run_scan(rom_path: Path, out_dir: Path, xml_path: Optional[Path] = None) -> Dict[str, Any]:
    rom = load_any_rom(rom_path)
    rom_sha256 = hashlib.sha256(rom).hexdigest()

    helpers = discover_helpers(rom)
    calls = extract_calls(rom, helpers, flow_mode="bounded")

    xml_tables = None
    if xml_path is not None:
        if not xml_path.is_file():
            raise FileNotFoundError(f"XML reference not found: {xml_path}")
        xml_tables = load_xml_tables(xml_path)

    scan = build_scan_export(
        str(rom_path), rom, helpers, calls,
        str(xml_path) if xml_path is not None else None,
        xml_tables,
    )

    metadata: Dict[str, Any]
    try:
        metadata = parse_nissan_metadata(rom)
    except Exception as exc:  # Metadata is supplementary; scanning can still succeed.
        metadata = {"status": "unavailable", "reason": str(exc)}

    tables = _table_rows(scan)
    axes = _axis_rows(scan)
    unresolved = [
        {
            "call_pc": row.get("call_pc_hex"),
            "helper_hex": row.get("helper_hex"),
            "helper_kind": row.get("helper_kind"),
            "call_form": row.get("call_form"),
            "raw_r4": (row.get("raw_registers") or {}).get("r4", {}).get("hex"),
            "raw_r5": (row.get("raw_registers") or {}).get("r5", {}).get("hex"),
            "raw_r6": (row.get("raw_registers") or {}).get("r6", {}).get("hex"),
            "resolution_status": row.get("resolution_status"),
        }
        for row in scan.get("calls", []) if row.get("table") is None
    ]

    out_dir.mkdir(parents=True, exist_ok=True)
    _write_tsv(out_dir / "tables.tsv", TABLE_FIELDS, tables)
    _write_tsv(out_dir / "axes.tsv", AXIS_FIELDS, axes)
    _write_tsv(out_dir / "unresolved_calls.tsv", UNRESOLVED_FIELDS, unresolved)

    summary = {
        "schema": "rom-table-finder-summary-v1",
        "input": {
            "path": str(rom_path),
            "decoded_rom_size_bytes": len(rom),
            "decoded_rom_sha256": rom_sha256,
            "metadata": metadata,
        },
        "method": {
            "name": "SH705x helper-call table discovery",
            "flow_mode": "bounded",
            "address_space": "decoded ROM file offsets",
            "xml_reference": str(xml_path) if xml_path is not None else None,
            "semantic_names_or_units_inferred": False,
            "semantic_equivalence_asserted": False,
        },
        "counts": {
            "helpers": scan["summary"]["helper_count"],
            "helper_calls": scan["summary"]["call_count"],
            "resolved_calls": scan["summary"]["resolved_call_count"],
            "unresolved_calls": scan["summary"]["unresolved_call_count"],
            "unique_table_bases": scan["summary"]["unique_resolved_table_bases"],
            "geometry_variants": len(tables),
            "unique_axis_vectors": len(axes),
            "tables_with_geometry_conflicts": scan["summary"]["tables_with_geometry_conflicts"],
            "resolved_calls_with_unverified_extent": scan["summary"]["resolved_calls_with_unverified_extent"],
        },
        "outputs": {
            "tables_tsv": str(out_dir / "tables.tsv"),
            "axes_tsv": str(out_dir / "axes.tsv"),
            "unresolved_calls_tsv": str(out_dir / "unresolved_calls.tsv"),
            "scan_json": str(out_dir / "scan.json"),
        },
        "limitations": [
            "Only tables reached through lookup-helper signatures recognized by the SH705x backend are discovered.",
            "Unreferenced arrays, unknown helper families, code constants, and non-table data may be missed.",
            "A discovered pointer/shape is a structural candidate, not proof of a physical table role, units, or tuning meaning.",
            "This first version targets Nissan/Hitachi SH7055/SH7058-style SH-2 lookup helpers; it is not a universal scanner for every ECU or CPU.",
            "Donor/XML matches, when supplied, are comparison evidence only and do not promote semantics.",
        ],
    }

    with (out_dir / "scan.json").open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(scan, stream, indent=2, sort_keys=True)
        stream.write("\n")
    with (out_dir / "summary.json").open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(summary, stream, indent=2, sort_keys=True)
        stream.write("\n")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Find call-backed table candidates in one Nissan/Hitachi SH7055/SH7058 ROM."
    )
    parser.add_argument("rom", type=Path, help="ROM image (.bin, .dat, .s19, .hex, .zip, or supported Osiris)")
    parser.add_argument("--out-dir", type=Path, help="Output directory (default: rom_table_finder_out/<rom>_<sha8>)")
    parser.add_argument("--xml", type=Path, help="Optional RomRaider XML for address/geometry comparison only")
    args = parser.parse_args()

    try:
        rom_bytes = load_any_rom(args.rom)
        sha8 = hashlib.sha256(rom_bytes).hexdigest()[:8]
        out_dir = args.out_dir or (Path.cwd() / "rom_table_finder_out" / f"{_safe_stem(args.rom)}_{sha8}")
        summary = run_scan(args.rom, out_dir, args.xml)
    except Exception as exc:
        parser.exit(2, f"rom_table_finder: error: {exc}\n")

    counts = summary["counts"]
    print(f"ROM: {args.rom} ({summary['input']['decoded_rom_size_bytes']} bytes)")
    print(f"SHA-256: {summary['input']['decoded_rom_sha256']}")
    print(
        "Found: {unique_table_bases} candidate table bases, {geometry_variants} geometry variants, "
        "{unique_axis_vectors} axis vectors; {unresolved_calls} unresolved lookup calls.".format(**counts)
    )
    print(f"Output: {out_dir}")
    print("No physical names, units, or tuning meanings were inferred.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
