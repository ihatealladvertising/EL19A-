#!/usr/bin/env python3
"""Compile recent EL19A XML definitions into one deduplicated XML.

Sources are the EL19A XML files changed on 2026-12-22/23. Entries are merged
in priority order. An entry is skipped if its storage address already exists
or if its ROM byte range overlaps an entry already kept. Output is validated
with the repository RomRaider XML validator before it is reported.
"""
from __future__ import annotations

import copy
import hashlib
import json
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_XML = ROOT / "CALIBRATIONS/EL19A_8CMCKRN5_compiled_v1.xml"
OUT_REPORT = ROOT / "out/el19a_compiled/compile_report.json"
ROM = ROOT / "VERSA f501.bin"

# Priority order: first file wins on duplicate address or overlapping range.
SOURCES = [
    ("curated_v23", "CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml"),
    ("best_promoted_v1", "CALIBRATIONS/EL19A_8CMCKRN5_best_promoted_v1.xml"),
    ("max_pool_v1", "CALIBRATIONS/EL19A_8CMCKRN5_max_pool_v1.preview.xml"),
    ("whittled_v1", "CALIBRATIONS/EL19A_8CMCKRN5_whittled_v1.preview.xml"),
    ("tunable_v23_xdf_enriched", "out/19be2a_bridge/EL19A_SH7058_tunable_v23_xdf_enriched.preview.xml"),
    ("tunable_v23_staging", "out/v23_staging/wo90358_4415384fbc5c6cc4/EL19A_SH7058_tunable_v23.preview.xml"),
    ("release1_conservative_v4", "CALIBRATIONS/EL19A_release1_conservative_v4.xml"),
    ("curated_v23_xdf_enriched", "CALIBRATIONS/EL19A_8CMCKRN5_curated_v23_xdf_enriched.xml"),
    ("best_v23_merged", "out/el19a_best_merged/EL19A_8CMCKRN5_best_v23_merged.preview.xml"),
    ("curated_v23_xdf_enriched_refreshed", "out/19be2a_bridge/curated_base/EL19A_8CMCKRN5_curated_v23_xdf_enriched.xml"),
]


def addr_int(table: ET.Element) -> int:
    return int(table.get("storageaddress"), 16)


def extent(table: ET.Element) -> tuple[int, int]:
    start = addr_int(table)
    width = 8 if table.get("storagetype") in ("uint8", "int8") else 16
    count = int(table.get("sizex") or 1) * int(table.get("sizey") or 1)
    return start, start + count * width // 8


def normalize_axes(table: ET.Element) -> None:
    """Mark data-backed axes without a storage address as static axes."""
    for child in table.findall("table"):
        if child.get("storageaddress"):
            continue
        if not child.findall("data"):
            continue
        axis_type = (child.get("type") or "").strip()
        if axis_type == "X Axis":
            child.set("type", "Static X Axis")
        elif axis_type == "Y Axis":
            child.set("type", "Static Y Axis")
        normalize_axes(child)


def main() -> None:
    rom = ROM.read_bytes()
    rom_el = ET.parse(ROOT / SOURCES[0][1]).getroot().find("rom")
    assert rom_el is not None
    new_rom = ET.Element("rom")
    romid = rom_el.find("romid")
    assert romid is not None
    new_rom.append(copy.deepcopy(romid))
    xmlid = new_rom.find("romid/xmlid")
    xmlid.text = "EL19A_8CMCKRN5_COMPILED_V1"
    notes = new_rom.find("romid/notes")
    compiled_note = (
        "Compiled from recent EL19A XML definitions with one entry per storage "
        "address and no overlapping byte ranges. Base: curated V23. Added: "
        "max_pool_v1 raw geometry candidates (is_target_proof=false)."
    )
    notes.text = (compiled_note + "\n" + (notes.text or "")).strip()

    used_ranges: list[tuple[int, int, str]] = []
    used_addrs: dict[int, str] = {}
    kept_names: Counter[str] = Counter()
    source_report = []
    added_counts = Counter()

    for label, rel in SOURCES:
        path = ROOT / rel
        rom_src = ET.parse(path).getroot().find("rom")
        assert rom_src is not None
        tops = rom_src.findall("table")
        skipped = Counter()
        kept = 0
        for table in tops:
            addr = addr_int(table)
            start, end = extent(table)
            if addr in used_addrs:
                skipped["duplicate_address"] += 1
                continue
            if any(start < oe and os < end for os, oe, _ in used_ranges):
                skipped["overlapping_range"] += 1
                continue
            name = table.get("name") or ""
            if kept_names[name]:
                skipped["duplicate_name"] += 1
                continue
            normalize_axes(table)
            new_rom.append(copy.deepcopy(table))
            used_addrs[addr] = label
            used_ranges.append((start, end, label))
            kept_names[name] += 1
            kept += 1
            added_counts[label] += 1
        source_report.append({
            "source": label,
            "path": rel,
            "input_entries": len(tops),
            "kept": kept,
            "skipped": dict(skipped),
        })

    root = ET.Element("roms")
    root.append(new_rom)
    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    xml_bytes = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        + ET.tostring(root, encoding="unicode")
        + "\n"
    ).encode("utf-8")
    OUT_XML.write_bytes(xml_bytes)

    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import romraider_xml_export as rxml
    validation = rxml.validate_romraider_xml(
        xml_bytes.decode("utf-8"),
        rom_size=len(rom),
        rom_bytes=rom,
        require_inline_scaling=True,
    )

    top_tables = new_rom.findall("table")
    all_tables = list(new_rom.iter("table"))
    report = {
        "output": str(OUT_XML.relative_to(ROOT)).replace("\\", "/"),
        "sha256": hashlib.sha256(xml_bytes).hexdigest(),
        "bytes": len(xml_bytes),
        "top_level_entries": len(top_tables),
        "all_table_elements_including_axes": len(all_tables),
        "unique_storage_addresses": len({addr_int(t) for t in top_tables}),
        "duplicate_names_kept": sum(1 for c in kept_names.values() if c > 1),
        "kept_by_source": dict(added_counts),
        "sources": source_report,
        "validator": {
            "valid": validation["valid"],
            "errors": len(validation["errors"]),
            "warnings": len(validation["warnings"]),
            "summary": validation["summary"],
        },
    }
    OUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    OUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
