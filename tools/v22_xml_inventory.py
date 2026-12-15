#!/usr/bin/env python3
"""Generate a deterministic row-level inventory of V22 root tables and direct axis children.

The inventory is structural only. ROM storageaddress values are treated as file offsets
because the V22 XML is pinned to the 1 MiB VERSA f501.bin image. Static axes without
storageaddress are recorded as STATIC_INLINE with a blank numeric address.
"""
from __future__ import annotations

import argparse
import csv
import xml.etree.ElementTree as ET
from pathlib import Path

FIELDS = [
    "record_id", "role", "root_address", "root_name", "slot_index", "name",
    "type", "address", "address_numeric", "address_space", "dimensions",
    "sizex", "sizey", "storage_type", "endian", "scaling", "category",
]


def _hex_number(value: str | None) -> str:
    if not value:
        return ""
    return str(int(value, 16))


def build_inventory(xml_path: Path) -> list[dict[str, str]]:
    tree = ET.parse(xml_path)
    roms = tree.getroot().findall("./rom")
    if len(roms) != 1:
        raise ValueError(f"expected exactly one <rom>, found {len(roms)}")
    rows: list[dict[str, str]] = []
    seen_root_addresses: set[str] = set()

    for root in roms[0].findall("./table"):
        root_addr = root.attrib.get("storageaddress", "")
        if not root_addr:
            raise ValueError(f"root table lacks storageaddress: {root.attrib.get('name', '')}")
        root_num = int(root_addr, 16)
        if root_num in seen_root_addresses:
            raise ValueError(f"duplicate root storageaddress: {root_addr}")
        seen_root_addresses.add(root_num)
        root_name = root.attrib.get("name", "")

        def record(role: str, element: ET.Element, slot: str) -> dict[str, str]:
            a = element.attrib
            addr = a.get("storageaddress", "")
            dims = "x".join(v for v in (a.get("sizex", ""), a.get("sizey", "")) if v)
            return {
                "record_id": f"ROOT:{root_addr}" if role == "ROOT" else f"AXIS:{root_addr}:{slot}",
                "role": role,
                "root_address": root_addr,
                "root_name": root_name,
                "slot_index": slot,
                "name": a.get("name", ""),
                "type": a.get("type", ""),
                "address": addr,
                "address_numeric": _hex_number(addr),
                "address_space": "ROM_FILE_OFFSET" if addr else "STATIC_INLINE",
                "dimensions": dims,
                "sizex": a.get("sizex", ""),
                "sizey": a.get("sizey", ""),
                "storage_type": a.get("storagetype", ""),
                "endian": a.get("endian", ""),
                "scaling": a.get("scaling", ""),
                "category": a.get("category", ""),
            }

        rows.append(record("ROOT", root, ""))
        for slot, axis in enumerate(root.findall("./table"), start=1):
            axis_type = axis.attrib.get("type", "")
            if "Axis" not in axis_type:
                raise ValueError(f"unexpected non-axis child table under {root_addr}: {axis_type}")
            rows.append(record("AXIS", axis, str(slot)))

    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--xml", type=Path, default=Path("CALIBRATIONS/EL19A_SH7058_tunable_v22.xml"))
    parser.add_argument("--out", type=Path, default=Path("EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv"))
    args = parser.parse_args()
    rows = build_inventory(args.xml)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    roots = sum(r["role"] == "ROOT" for r in rows)
    axes = sum(r["role"] == "AXIS" for r in rows)
    print(f"wrote {len(rows)} rows: roots={roots}, axis_child_elements={axes}, output={args.out}")


if __name__ == "__main__":
    main()
