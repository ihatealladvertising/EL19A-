#!/usr/bin/env python3
"""Replay the pinned EL19A M4R master-tree reader-axis overlay.

Run this deterministic generation stage after producing a fresh master-tree XML and
before auditing/publishing it. It refuses a different target ROM, changed object
count, or stale/ambiguous table geometry rather than guessing.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from typing import Any


DEFAULT_OVERLAY = Path(
    "CALIBRATIONS/EL19A_M4R_master_tree_reader_axis_overlay_v1.json"
)
SCHEMA = "el19a-master-tree-reader-axis-overlay-v1"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_address(raw: str) -> str:
    try:
        return f"0x{int(str(raw), 16):05X}"
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid ROM address: {raw!r}") from exc


def _axis_children(parent: ET.Element) -> list[dict[str, Any]]:
    """Return direct nested RomRaider axis nodes in manifest-comparable form."""
    result: list[dict[str, Any]] = []
    for child in list(parent):
        if child.tag != "table":
            continue
        result.append(
            {
                "attributes": dict(child.attrib),
                "data": [
                    (point.text or "")
                    for point in list(child)
                    if point.tag == "data"
                ],
            }
        )
    return result


def _expected_state(record: dict[str, Any]) -> dict[str, Any]:
    description = record.get("description")
    return {
        "description": html.unescape(description) if description is not None else None,
        "axis_children": record.get("axis_children", []),
    }


def _state_matches(parent: ET.Element, expected: dict[str, Any]) -> bool:
    return (
        parent.attrib.get("description") == expected["description"]
        and _axis_children(parent) == expected["axis_children"]
    )


def apply_overlay(
    xml_text: str,
    overlay: dict[str, Any],
    target_rom: bytes,
    *,
    enforce_table_count: bool = True,
) -> tuple[str, dict[str, Any]]:
    """Apply all manifest patches or fail without returning a partial XML."""
    if overlay.get("schema") != SCHEMA:
        raise ValueError(f"Unsupported overlay schema: {overlay.get('schema')!r}")

    actual_rom_sha = sha256_bytes(target_rom)
    expected_rom_sha = overlay.get("target_rom_sha256")
    if actual_rom_sha != expected_rom_sha:
        raise ValueError(
            "Target ROM SHA-256 mismatch: "
            f"expected {expected_rom_sha}, got {actual_rom_sha}"
        )

    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
    try:
        root = ET.fromstring(xml_text, parser=parser)
    except ET.ParseError as exc:
        raise ValueError(f"Input XML is not well-formed: {exc}") from exc

    rom = root.find("./rom")
    if rom is None:
        raise ValueError("Input XML has no direct /rom element")

    top_tables = rom.findall("./table")
    if enforce_table_count:
        expected_count = int(
            overlay.get("audit_scope", {}).get("reference_table_count", 0)
        )
        if expected_count and len(top_tables) != expected_count:
            raise ValueError(
                f"Top-level table count changed: expected {expected_count}, "
                f"got {len(top_tables)}; refresh the overlay against the new build"
            )

    by_address: dict[str, ET.Element] = {}
    for table in top_tables:
        raw = table.attrib.get("storageaddress")
        if not raw:
            continue
        key = canonical_address(raw)
        if key in by_address:
            raise ValueError(f"Duplicate top-level table address: {key}")
        by_address[key] = table

    patches = overlay.get("patches", [])
    patch_addresses = [canonical_address(p["table_address"]) for p in patches]
    if len(set(patch_addresses)) != len(patch_addresses):
        raise ValueError("Overlay contains duplicate table addresses")

    applied: list[str] = []
    already_applied: list[str] = []
    counts: Counter[str] = Counter()

    for patch, address in zip(patches, patch_addresses):
        table = by_address.get(address)
        if table is None:
            raise ValueError(f"Overlay target table is missing: {address}")

        expected_type = patch.get("table_type")
        actual_type = table.attrib.get("type")
        if expected_type and actual_type != expected_type:
            raise ValueError(
                f"Table type changed at {address}: expected {expected_type}, "
                f"got {actual_type}"
            )

        before = _expected_state(patch["expected_before"])
        after = _expected_state(patch["desired_after"])

        if _state_matches(table, after):
            already_applied.append(address)
            counts[patch.get("change_kind", "unspecified")] += 1
            continue

        if not _state_matches(table, before):
            raise ValueError(
                f"Stale/conflicting table state at {address}; expected the "
                "recorded before-state or the already-applied after-state"
            )

        table.attrib["description"] = after["description"] or ""
        old_axis_children = [
            child for child in list(table) if child.tag == "table"
        ]
        insert_at = (
            min(list(table).index(child) for child in old_axis_children)
            if old_axis_children
            else len(list(table))
        )
        for child in old_axis_children:
            table.remove(child)

        new_nodes: list[ET.Element] = []
        for axis_record in after["axis_children"]:
            attrs = axis_record.get("attributes") or {}
            if attrs.get("type") not in {
                "X Axis", "Y Axis", "Static X Axis", "Static Y Axis"
            }:
                raise ValueError(
                    f"Unsupported axis type at {address}: {attrs.get('type')!r}"
                )
            axis = ET.Element(
                "table", {str(k): str(v) for k, v in attrs.items()}
            )
            for value in axis_record.get("data", []):
                point = ET.SubElement(axis, "data")
                point.text = str(value)
            new_nodes.append(axis)

        for offset, node in enumerate(new_nodes):
            table.insert(insert_at + offset, node)

        if not _state_matches(table, after):
            raise ValueError(f"Internal post-apply verification failed at {address}")

        applied.append(address)
        counts[patch.get("change_kind", "unspecified")] += 1

    ET.indent(root, space="  ")
    output = ET.tostring(
        root, encoding="unicode", xml_declaration=True, short_empty_elements=True
    ) + "\n"
    try:
        ET.fromstring(output)
    except ET.ParseError as exc:
        raise ValueError(f"Generated XML failed round-trip parse: {exc}") from exc

    report = {
        "schema": "el19a-master-tree-reader-axis-overlay-result-v1",
        "target_rom_sha256": actual_rom_sha,
        "patch_count": len(patches),
        "applied_count": len(applied),
        "already_applied_count": len(already_applied),
        "change_counts": dict(sorted(counts.items())),
        "applied_addresses": applied,
        "already_applied_addresses": already_applied,
        "output_xml_sha256": sha256_bytes(output.encode("utf-8")),
    }
    return output, report


def _atomic_write(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(
        prefix=path.name + ".", suffix=".tmp", dir=str(path.parent)
    )
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except Exception:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="fresh master-tree XML")
    parser.add_argument("--target-rom", required=True, type=Path, help="pinned VERSA f501.bin")
    parser.add_argument("--overlay", type=Path, default=DEFAULT_OVERLAY)
    parser.add_argument("--output", required=True, type=Path, help="overlaid XML output")
    parser.add_argument("--report", type=Path, help="optional JSON result report")
    args = parser.parse_args(argv)

    overlay = json.loads(args.overlay.read_text(encoding="utf-8"))
    xml_text = args.input.read_text(encoding="utf-8")
    output, report = apply_overlay(xml_text, overlay, args.target_rom.read_bytes())
    _atomic_write(args.output, output.encode("utf-8"))
    if args.report:
        _atomic_write(
            args.report,
            (json.dumps(report, indent=2, sort_keys=True) + "\n").encode("utf-8"),
        )
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
