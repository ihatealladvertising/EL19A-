"""Validate additive EL19A RomRaider XML release integrity using stdlib only."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

BASELINE_GIT_BLOB_SHA1 = "2d76c998c04ae138e49a05f3d81ca68bee637429"
EXPECTED_XMLID = "EL19A_Release1_Conservative_v16"
EXPECTED_TOP_LEVEL_TABLES = 273
EXPECTED_ALL_TABLES = 585
EXPECTED_TYPES = {"3D": 61, "2D": 190, "1D": 22}
EXPECTED_LOOKUPS = {
    "0x0AB72": "[P] 4x4 UBYTE Lookup Surface (0AB72)",
    "0x0AB62": "[P] 4x4 UBYTE Lookup Surface (0AB62)",
}


def git_blob_sha1(payload: bytes) -> str:
    header = b"blob " + str(len(payload)).encode("ascii") + b"\0"
    return hashlib.sha1(header + payload).hexdigest()


def _fail(message: str) -> None:
    raise ValueError(message)


def _load(path: Path) -> tuple[ET.Element, ET.Element, str, bytes]:
    payload = path.read_bytes()
    try:
        root = ET.fromstring(payload)
    except ET.ParseError as exc:
        _fail("{} is not well-formed XML: {}".format(path, exc))
    if root.tag != "roms":
        _fail("{} root must be <roms>".format(path))
    roms = root.findall("rom")
    if len(roms) != 1:
        _fail("{} must contain exactly one <rom>; found {}".format(path, len(roms)))
    rom = roms[0]
    romid = rom.find("romid")
    if romid is None:
        _fail("{} has no <romid>".format(path))
    xmlid = (romid.findtext("xmlid") or "").strip()
    return root, rom, xmlid, payload


def _table_inventory(rom: ET.Element, label: str) -> tuple[list[ET.Element], list[ET.Element], dict[str, ET.Element], dict[str, int], set[str]]:
    top_tables = rom.findall("table")
    all_tables = rom.findall(".//table")
    if len(top_tables) != EXPECTED_TOP_LEVEL_TABLES:
        _fail("{} has {} top-level tables; expected {}".format(label, len(top_tables), EXPECTED_TOP_LEVEL_TABLES))
    if len(all_tables) != EXPECTED_ALL_TABLES:
        _fail("{} has {} table elements including nested axes; expected {}".format(label, len(all_tables), EXPECTED_ALL_TABLES))
    by_address: dict[str, ET.Element] = {}
    for table in top_tables:
        address = table.get("storageaddress")
        if not address:
            _fail("{} contains a top-level table without storageaddress".format(label))
        if address in by_address:
            _fail("{} contains duplicate top-level storageaddress {}".format(label, address))
        by_address[address] = table
    if len(by_address) != EXPECTED_TOP_LEVEL_TABLES:
        _fail("{} has non-unique top-level storage addresses".format(label))
    type_counts: dict[str, int] = {}
    for table in top_tables:
        kind = table.get("type", "")
        type_counts[kind] = type_counts.get(kind, 0) + 1
    if type_counts != EXPECTED_TYPES:
        _fail("{} table type counts {} do not match {}".format(label, type_counts, EXPECTED_TYPES))
    definitions = {
        scaling.get("name")
        for scaling in rom.findall("scaling")
        if scaling.get("name")
    }
    references = {
        table.get("scaling")
        for table in all_tables
        if table.get("scaling")
    }
    missing = {ref for ref in references if ref not in definitions}
    if missing:
        _fail("{} has unresolved scaling references: {}".format(label, ", ".join(sorted(missing))))
    return top_tables, all_tables, by_address, type_counts, definitions


def _table_signature(table: ET.Element) -> bytes:
    return ET.tostring(table, encoding="utf-8")


def validate_release_pair(
    baseline_path: str | Path,
    candidate_path: str | Path,
    *,
    expected_baseline_git_blob_sha1: str = BASELINE_GIT_BLOB_SHA1,
    expected_xmlid: str = EXPECTED_XMLID,
) -> dict[str, Any]:
    baseline_path = Path(baseline_path)
    candidate_path = Path(candidate_path)
    baseline_bytes = baseline_path.read_bytes()
    baseline_hash = git_blob_sha1(baseline_bytes)
    if baseline_hash != expected_baseline_git_blob_sha1:
        _fail("baseline Git blob SHA-1 mismatch: expected {}, observed {}".format(
            expected_baseline_git_blob_sha1, baseline_hash
        ))
    _, baseline_rom, baseline_xmlid, _ = _load(baseline_path)
    _, candidate_rom, candidate_xmlid, candidate_bytes = _load(candidate_path)
    if candidate_xmlid != expected_xmlid:
        _fail("candidate XMLID mismatch: expected {}, observed {}".format(expected_xmlid, candidate_xmlid))

    base_top, base_all, base_by_address, _, _ = _table_inventory(baseline_rom, "baseline")
    cand_top, cand_all, cand_by_address, type_counts, definitions = _table_inventory(candidate_rom, "candidate")
    if list(base_by_address) != list(cand_by_address):
        _fail("candidate top-level storage-address order differs from baseline")
    for address in base_by_address:
        if _table_signature(base_by_address[address]) != _table_signature(cand_by_address[address]):
            _fail("table structure changed at {}".format(address))

    for address, expected_name in EXPECTED_LOOKUPS.items():
        table = cand_by_address.get(address)
        if table is None:
            _fail("candidate is missing required lookup surface {}".format(address))
        if table.get("name") != expected_name:
            _fail("{} title mismatch: {}".format(address, table.get("name")))
        if table.get("category") != "SPEC//Unassigned//Lookup Surfaces":
            _fail("{} category must remain unassigned".format(address))
        if table.get("scaling") != "Raw_UBYTE" or table.get("storagetype") != "uint8":
            _fail("{} must remain Raw_UBYTE/uint8".format(address))
        if table.get("sizex") != "4" or table.get("sizey") != "4":
            _fail("{} must remain 4x4".format(address))

    text = candidate_bytes.decode("utf-8-sig")
    if "273 included objects" not in text:
        _fail("candidate XML comment does not declare 273 included objects")
    if "254 included objects" in text:
        _fail("candidate XML retains stale 254 included objects comment")
    if "Fuel Cut Timing Map 1" in text or "Fuel Cut Timing Map 2" in text:
        _fail("candidate XML retains unsupported Fuel Cut Timing titles")
    if "FND-000040" not in text or "REC-000042" not in text:
        _fail("candidate XML does not reference the current lookup finding/reconciliation")

    return {
        "status": "success",
        "baseline_path": str(baseline_path),
        "candidate_path": str(candidate_path),
        "baseline_git_blob_sha1": baseline_hash,
        "baseline_xmlid": baseline_xmlid,
        "candidate_xmlid": candidate_xmlid,
        "top_level_table_count": len(cand_top),
        "all_table_element_count": len(cand_all),
        "unique_storage_address_count": len(cand_by_address),
        "table_type_counts": type_counts,
        "scaling_definition_count": len(definitions),
        "table_structures_identical_to_baseline": True,
        "lookup_surfaces": sorted(EXPECTED_LOOKUPS),
        "candidate_git_blob_sha1": git_blob_sha1(candidate_bytes),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, default=Path("CALIBRATIONS/EL19A_release1_conservative_v15.xml"))
    parser.add_argument("--candidate", type=Path, default=Path("CALIBRATIONS/EL19A_release1_conservative_v16.xml"))
    parser.add_argument("--expected-baseline-git-blob-sha1", default=BASELINE_GIT_BLOB_SHA1)
    parser.add_argument("--expected-xmlid", default=EXPECTED_XMLID)
    args = parser.parse_args(argv)
    try:
        result = validate_release_pair(
            args.baseline,
            args.candidate,
            expected_baseline_git_blob_sha1=args.expected_baseline_git_blob_sha1,
            expected_xmlid=args.expected_xmlid,
        )
    except Exception as exc:
        print("EL19A release validation failed: {}: {}".format(type(exc).__name__, exc), file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
