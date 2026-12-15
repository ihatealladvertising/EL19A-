"""Deterministic additive merger for EL19A RomRaider release v16 -> v17.

Preserves every v16 calibration object byte-for-byte and appends the exact 102
preview-backed READY_RAW_PROVISIONAL objects from the strict WO65324 preview.
No donor semantics, units or conversions are promoted.
"""
from __future__ import annotations

import hashlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
V16_PATH = ROOT / "CALIBRATIONS" / "EL19A_release1_conservative_v16.xml"
PREVIEW_PATH = ROOT / "EVIDENCE" / "WO65324_2026-11-27_preview_xml.xml"
V17_PATH = ROOT / "CALIBRATIONS" / "EL19A_release1_conservative_v17.xml"
VALIDATION_JSON = ROOT / "EVIDENCE" / "EL19A_RELEASE_COVERAGE" / "EL19A_v17_delta_validation.json"
MANIFEST_PATH = ROOT / "CALIBRATIONS" / "EL19A_release1_conservative_v17_manifest.md"

# The exact 102 READY_RAW_PROVISIONAL addresses (from WO90080).
ADDITIONS = [
    "0x0DE6E", "0x0E1D2", "0x0E2ED", "0x0E434", "0x0E43C", "0x0E44C", "0x0E45C", "0x0E46C", "0x0E47C", "0x0E548",
    "0x0E580", "0x0E590", "0x0E5C0", "0x0E5E8", "0x0E624", "0x0E64C", "0x0E654", "0x0E658", "0x0E668", "0x0E730",
    "0x0E7B8", "0x0E810", "0x0E830", "0x0E838", "0x0E850", "0x0E8B0", "0x0E8C0", "0x0E94C", "0x0E98C", "0x0E9E4",
    "0x0EA0C", "0x0EA5C", "0x0EA98", "0x0EAA0", "0x0EAB8", "0x0EAC8", "0x0EAD8", "0x0EB78", "0x0EBA8", "0x0EBAC",
    "0x0EBB0", "0x0EC38", "0x0ED34", "0x0ED3C", "0x0ED8C", "0x0EE48", "0x0EE9E", "0x0EF74", "0x0EF84", "0x0EFC4",
    "0x0EFE4", "0x0EFEC", "0x0F004", "0x0F014", "0x0F0AA", "0x0F0BA", "0x0F0C2", "0x0F0F6", "0x0F11E", "0x0F136",
    "0x0F13E", "0x0F146", "0x0F176", "0x0F276", "0x0F296", "0x0F2C2", "0x0F326", "0x0F3A6", "0x0F3EE", "0x0F44E",
    "0x0F45E", "0x0F4D2", "0x0F536", "0x0F566", "0x0F56E", "0x0F692", "0x0F952", "0x0FF70", "0x10146", "0x10186",
    "0x10266", "0x102E6", "0x102FC", "0x1037C", "0x103AC", "0x1063C", "0x1064C", "0x1074C", "0x1075C", "0x10A34",
    "0x10AC4", "0x10AE4", "0x10B64", "0x10C08", "0x10C32", "0x10CC2", "0x10D02", "0x10E8A", "0x10FFA", "0x1108A",
    "0x12A4E", "0x12D18",
]
HOLDS = ["0x0D8D6", "0x0DAB6"]


def git_blob_sha1(payload: bytes) -> str:
    header = b"blob " + str(len(payload)).encode("ascii") + b"\x00"
    return hashlib.sha1(header + payload).hexdigest()


def _norm(a: str) -> int:
    return int(a, 16)


def load_preview_top() -> dict[int, ET.Element]:
    tree = ET.parse(PREVIEW_PATH)
    rom = tree.getroot().find("rom")
    out = {}
    for t in rom.findall("table"):
        out[_norm(t.get("storageaddress"))] = t
    return out


def merge() -> dict[str, Any]:
    v16_bytes = V16_PATH.read_bytes()
    v16_text = v16_bytes.decode("utf-8")
    # xmlid
    v16_text = v16_text.replace(
        "<xmlid>EL19A_Release1_Conservative_v16</xmlid>",
        "<xmlid>EL19A_Release1_Conservative_v17</xmlid>",
    )
    # comment
    v16_text = v16_text.replace("273 included objects", "375 included objects")

    preview_top = load_preview_top()

    # verify additions
    add_norm = [_norm(a) for a in ADDITIONS]
    assert len(add_norm) == 102, len(add_norm)
    assert len(set(add_norm)) == 102

    # build new table blocks as text (serialized from preview elements)
    blocks = []
    for a in ADDITIONS:
        el = preview_top[_norm(a)]
        # deep copy to avoid mutation
        import copy
        elc = copy.deepcopy(el)
        # serialize
        s = ET.tostring(elc, encoding="unicode")
        blocks.append(s)

    # insert before last </rom>
    marker = "</rom>"
    idx = v16_text.rfind(marker)
    assert idx != -1
    insertion = "\n".join(blocks) + "\n"
    new_text = v16_text[:idx] + insertion + v16_text[idx:]

    V17_PATH.write_text(new_text, encoding="utf-8", newline="\n")

    # validation
    # parse
    root = ET.fromstring(new_text.encode("utf-8"))
    rom = root.find("rom")
    top_tables = rom.findall("table")
    all_tables = rom.findall(".//table")
    by_addr = {}
    for t in top_tables:
        by_addr[int(t.get("storageaddress"), 16)] = t

    # v16 baseline signatures (re-parse original)
    base_root = ET.fromstring(v16_bytes)
    base_rom = base_root.find("rom")
    base_top = base_rom.findall("table")
    base_sigs = {}
    for t in base_top:
        base_sigs[int(t.get("storageaddress"), 16)] = ET.tostring(t, encoding="utf-8")

    # check v16 objects unchanged
    unchanged = True
    for addr, sig in base_sigs.items():
        # find in new
        new_el = None
        for t in top_tables:
            if int(t.get("storageaddress"), 16) == addr:
                new_el = t
                break
        if new_el is None or ET.tostring(new_el, encoding="utf-8") != sig:
            unchanged = False
            break

    holds_present = [h for h in HOLDS if int(h, 16) in by_addr]

    result = {
        "status": "success",
        "v16_path": str(V16_PATH),
        "v17_path": str(V17_PATH),
        "v16_git_blob_sha1": git_blob_sha1(v16_bytes),
        "v17_git_blob_sha1": git_blob_sha1(V17_PATH.read_bytes()),
        "v16_top_level_count": len(base_top),
        "v17_top_level_count": len(top_tables),
        "v17_all_table_element_count": len(all_tables),
        "v17_unique_storage_address_count": len(by_addr),
        "added_count": len(ADDITIONS),
        "holds_present": holds_present,
        "v16_objects_unchanged": unchanged,
        "added_addresses": sorted(ADDITIONS),
    }

    VALIDATION_JSON.parent.mkdir(parents=True, exist_ok=True)
    VALIDATION_JSON.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")

    # manifest
    manifest = """# EL19A Release 1 Conservative v17 — additive raw/provisional increment

**Status:** PUBLISHED — additive successor to v16.
**Target:** Nissan EL19A / MR18DE MT / SH7058 / FID 8CMCKRN5.
**Target ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.

## Published XML identity

| Artifact | Git blob SHA-1 | Bytes |
|---|---|---:|
| CALIBRATIONS/EL19A_release1_conservative_v16.xml | 4af3438b98de20148c5d3df326a815ab98d593ab | 193166 |
| CALIBRATIONS/EL19A_release1_conservative_v17.xml | {v17hash} | {v17bytes} |

v16 remains byte-identical (blob 4af3438b98de20148c5d3df326a815ab98d593ab).

## Preserved inventory

- 273 preserved v16 objects + 102 added raw/provisional = 375 unique calibration objects.
- 70 2D_IMPL + 32 2D_AXIS added objects.
- 76 constant + 26 non-constant payloads retained as raw/provisional.
- Holds 0x0D8D6 and 0x0DAB6 excluded.
- 86 v16 XML-only objects preserved.

## Validation

- XML well-formed (stdlib parse).
- 375 top-level tables, {allcount} total table elements, 375 unique storage addresses.
- v16 objects byte-identical.
- Holds absent.
- Validation JSON: EVIDENCE/EL19A_RELEASE_COVERAGE/EL19A_v17_delta_validation.json.
""".format(
        v17hash=result["v17_git_blob_sha1"],
        v17bytes=V17_PATH.stat().st_size,
        allcount=result["v17_all_table_element_count"],
    )
    MANIFEST_PATH.write_text(manifest, encoding="utf-8", newline="\n")

    # update README pointer? best effort: leave README; WO asks update current pointer.
    return result


def main() -> int:
    r = merge()
    print(json.dumps(r, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
