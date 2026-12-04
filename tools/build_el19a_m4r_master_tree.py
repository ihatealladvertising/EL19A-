#!/usr/bin/env python3
"""WO90049 — deterministic two-stage builder for the EL19A/M4R master symbol tree.

The committed definition ``CALIBRATIONS/EL19A_M4R_master_tree_v1.xml`` (441 calibration
objects, 434 axis declarations) was authored directly.  Its base stage and its
reader-axis overlay stage were never separable: only the overlay stage
(``tools/apply_el19a_master_tree_reader_overlay.py``) was ever checked in.

This builder restores a reproducible two-stage procedure:

* **base stage** — the pre-overlay tree.  Because no independent base source was
  preserved, the base is derived by inverting the pinned overlay from the committed
  XML (each patch must be in its recorded after-state).  The derivation is verified
  by composing the overlay forward again and comparing bytes.
* **overlay stage** — the pinned reader-axis overlay, replayed through the existing
  tool as a separate, idempotent stage.
* **evidence-only base stage** — a *partial* base built from the preserved evidence
  inputs alone (coverage crosswalk + target ROM), used to measure exactly which
  fields still have no deterministic source.  It contains no invented text.

Reproducibility result (see ``EVIDENCE/EL19A_M4R_MASTER_TREE_REPRODUCIBILITY_2026-12-04.md``):
object identity/geometry attributes are 441/441 derivable from the coverage
crosswalk; axis declarations are 246/434 carriable from pinned baseline XMLs; the
authoring strings (descriptions, axis labels/breakpoints) have no deterministic
source and remain editorial inputs.

Not authorized: modifying the committed XML, the overlay, the manifest, the
conservative production definition or any Findings record.

Examples::

    python tools/build_el19a_m4r_master_tree.py --mode check
    python tools/build_el19a_m4r_master_tree.py --mode all --out /tmp/el19a-master-tree
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Sequence

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from apply_el19a_master_tree_reader_overlay import apply_overlay  # noqa: E402

COMMITTED_XML = Path("CALIBRATIONS/EL19A_M4R_master_tree_v1.xml")
OVERLAY = Path("CALIBRATIONS/EL19A_M4R_master_tree_reader_axis_overlay_v1.json")
TARGET_ROM = Path("VERSA f501.bin")
COVERAGE_TSV = Path("CALIBRATIONS/EL19A_M4R_master_tree_coverage.tsv")
STAGE3_LEADS = Path("EVIDENCE/STAGE3_EL19A_UNIFIED_LEADS.json")

SCHEMA = "el19a-master-tree-build-v1"
XML_DECLARATION = "<?xml version='1.0' encoding='UTF-8'?>"
EXPECTED_OBJECTS = 441
EXPECTED_AXES = 434
EXPECTED_TYPE_COUNTS = {"3D": 62, "2D": 310, "1D": 69}
EXPECTED_TIER_COUNTS = {
    "DONOR_HYPOTHESIS": 115,
    "ESTABLISHED": 2,
    "RAW_STRUCTURAL": 52,
    "TARGET_PROVISIONAL": 272,
}
# The pinned overlay records reference_table_count=372.  That value is the count of
# top-level tables that carry axis declarations (372 of 441), not the top-level table
# count, and the overlay tool compares it against every top-level table.  The builder
# therefore validates the real object count itself and replays the overlay with the
# stale count check disabled.
STALE_OVERLAY_REFERENCE_TABLE_COUNT = 372
OVERLAY_ONLY_MARKERS = (
    "[ORIENTATION_CORRECTED_FROM_V10:",
    "[AXIS_WIRED:",
    "[AXIS_FIXED:",
)
CALIBRATION_TYPES = ("1D", "2D", "3D")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(Path(path).read_bytes())


def calibration_tables(root: ET.Element) -> list[ET.Element]:
    rom = root.find("./rom")
    if rom is None:
        raise ValueError("XML has no /rom element")
    return [t for t in rom.findall("./table") if t.attrib.get("type") in CALIBRATION_TYPES]


def render(root: ET.Element) -> str:
    """Serialize deterministically with the committed ``UTF-8`` declaration."""
    ET.indent(root, space="  ")
    body = ET.tostring(
        root, encoding="unicode", xml_declaration=False, short_empty_elements=True
    )
    # The committed artifact ends at </roms> with no trailing newline.
    text = f"{XML_DECLARATION}\n{body}"
    ET.fromstring(text)
    return text


def parse(xml_text: str) -> ET.Element:
    return ET.fromstring(xml_text)


def load_overlay(path: Path = OVERLAY) -> dict[str, Any]:
    overlay = json.loads(Path(path).read_text(encoding="utf-8"))
    if overlay.get("schema") != "el19a-master-tree-reader-axis-overlay-v1":
        raise ValueError(f"Unsupported overlay schema: {overlay.get('schema')!r}")
    return overlay


def canonical_address(raw: Any) -> str:
    return f"0x{int(str(raw), 16):05X}"


def _axis_records(parent: ET.Element) -> list[dict[str, Any]]:
    return [
        {
            "attributes": dict(child.attrib),
            "data": [(point.text or "") for point in list(child) if point.tag == "data"],
        }
        for child in list(parent)
        if child.tag == "table"
    ]


def _state(table: ET.Element) -> dict[str, Any]:
    description = table.attrib.get("description")
    return {
        "description": html.unescape(description) if description is not None else None,
        "axis_children": _axis_records(table),
    }


def _build_axis_nodes(axis_children: Sequence[dict[str, Any]]) -> list[ET.Element]:
    nodes: list[ET.Element] = []
    for axis_record in axis_children:
        attrs = axis_record.get("attributes") or {}
        axis = ET.Element(
            "table", {str(k): html.unescape(str(v)) for k, v in attrs.items()}
        )
        for value in axis_record.get("data", []):
            point = ET.SubElement(axis, "data")
            point.text = str(value)
        nodes.append(axis)
    return nodes


def derive_base(
    committed_text: str, overlay: dict[str, Any], *, expected_objects: int = EXPECTED_OBJECTS
) -> tuple[str, dict[str, Any]]:
    """Invert the pinned overlay from the committed XML to obtain the base stage.

    Every patch must be in its recorded after-state; a partial or conflicting state is
    refused rather than guessed.
    """
    patches = overlay.get("patches", [])
    root = parse(committed_text)
    tables = calibration_tables(root)
    if len(tables) != expected_objects:
        raise ValueError(
            f"Committed XML has {len(tables)} calibration objects, expected {expected_objects}"
        )
    by_address: dict[str, ET.Element] = {}
    for table in tables:
        address = table.attrib.get("storageaddress")
        if not address:
            continue
        key = canonical_address(address)
        if key in by_address:
            raise ValueError(f"Duplicate top-level table address: {key}")
        by_address[key] = table

    reverted: list[str] = []
    change_counts: dict[str, int] = {}
    for patch in patches:
        address = canonical_address(patch["table_address"])
        table = by_address.get(address)
        if table is None:
            raise ValueError(f"Overlay target table is missing: {address}")
        expected_type = patch.get("table_type")
        if expected_type and table.attrib.get("type") != expected_type:
            raise ValueError(
                f"Table type changed at {address}: expected {expected_type}, "
                f"got {table.attrib.get('type')}"
            )
        after = patch["desired_after"]
        before = patch["expected_before"]
        if _state(table) != {
            "description": html.unescape(after.get("description"))
            if after.get("description") is not None
            else None,
            "axis_children": after.get("axis_children", []),
        }:
            raise ValueError(
                f"Cannot invert overlay at {address}: the committed state is not the "
                "recorded after-state"
            )

        description = before.get("description")
        if description is None:
            table.attrib.pop("description", None)
        else:
            # The overlay manifest stores these strings HTML-escaped; ET escapes the
            # ampersand again on serialization, so unescape before rebuilding.
            table.attrib["description"] = html.unescape(description)

        old_axes = [child for child in list(table) if child.tag == "table"]
        insert_at = (
            min(list(table).index(child) for child in old_axes)
            if old_axes
            else len(list(table))
        )
        for child in old_axes:
            table.remove(child)
        for offset, node in enumerate(_build_axis_nodes(before.get("axis_children", []))):
            table.insert(insert_at + offset, node)

        kind = patch.get("change_kind", "unspecified")
        change_counts[kind] = change_counts.get(kind, 0) + 1
        reverted.append(address)

    base_text = render(root)
    for marker in OVERLAY_ONLY_MARKERS:
        if marker in base_text:
            raise ValueError(f"Base stage still contains overlay marker {marker!r}")

    info = {
        "patch_count": len(patches),
        "reverted_count": len(reverted),
        "change_counts": dict(sorted(change_counts.items())),
        "reverted_addresses": reverted,
        "base_xml_sha256": sha256_bytes(base_text.encode("utf-8")),
        "base_object_count": len(calibration_tables(parse(base_text))),
        "base_axis_count": sum(
            len(t.findall("./table")) for t in calibration_tables(parse(base_text))
        ),
    }
    return base_text, info


def compose_final(
    base_text: str, overlay: dict[str, Any], target_rom: bytes
) -> tuple[str, dict[str, Any]]:
    """Replay the pinned overlay stage on the base stage and normalize the render."""
    output, report = apply_overlay(
        base_text, overlay, target_rom, enforce_table_count=False
    )
    root = parse(output)
    objects = calibration_tables(root)
    if len(objects) != EXPECTED_OBJECTS:
        raise ValueError(
            f"Overlaid XML has {len(objects)} calibration objects, expected {EXPECTED_OBJECTS}"
        )
    text = render(root)
    report = dict(report)
    report["output_xml_sha256"] = sha256_bytes(text.encode("utf-8"))
    report["normalized_declaration"] = True
    return text, report


def evidence_only_base(coverage_path: Path = COVERAGE_TSV) -> tuple[str, dict[str, Any]]:
    """Build the partial base that the preserved evidence inputs can justify alone.

    Object identity/geometry attributes come from the pinned coverage crosswalk.  The
    authoring strings (descriptions) and every axis declaration have no deterministic
    source and are left out rather than invented; they are counted in the manifest.
    """
    rows = list(
        csv.DictReader(Path(coverage_path).read_text(encoding="utf-8").splitlines(), delimiter="\t")
    )
    root = ET.Element("roms")
    rom = ET.SubElement(root, "rom")
    romid = ET.SubElement(rom, "romid")
    for tag, value in (
        ("xmlid", "EL19A_8CMCKRN5_M4R_MASTER_TREE_V1"),
        ("internalidaddress", "0x13A98"),
        ("internalidstring", "8CMCKRN5"),
        ("ecuid", "1EL19A"),
        ("year", "2008"),
        ("market", "USDM"),
        ("make", "Nissan"),
        ("model", "Versa"),
        ("submodel", "MR18DE MT (EL19A + M4R A2L Master Symbol Tree)"),
        ("memmodel", "SH7058"),
        ("endian", "Big"),
        ("flashmethod", "Nisprog"),
        ("filesize", "1024kb"),
    ):
        ET.SubElement(romid, tag).text = value

    unresolved_descriptions: list[str] = []
    for row in rows:
        attrib: dict[str, str] = {}
        name = row.get("name", "")
        category = row.get("category", "")
        attrib["name"] = name
        if category:
            attrib["category"] = category
        attrib["type"] = row.get("type", "")
        attrib["scaling"] = row.get("scaling", "")
        attrib["storageaddress"] = row.get("address_hex", "")
        attrib["storagetype"] = row.get("storagetype", "")
        attrib["endian"] = "big"
        # The committed tree emits sizex for 1D and 3D objects and omits it for 2D ones.
        if row.get("type") in ("1D", "3D"):
            attrib["sizex"] = row.get("sizex", "")
        attrib["sizey"] = row.get("sizey", "")
        ET.SubElement(rom, "table", attrib)
        unresolved_descriptions.append(row.get("address_hex", ""))

    text = render(root)
    info = {
        "object_count": len(rows),
        "axis_count": 0,
        "unresolved_description_addresses": unresolved_descriptions,
        "derivable_attribute_fields": [
            "name",
            "category",
            "type",
            "scaling",
            "storagetype",
            "endian",
            "sizex (1D/3D only)",
            "sizey",
            "storageaddress",
        ],
        "output_xml_sha256": sha256_bytes(text.encode("utf-8")),
    }
    return text, info


def compare_attributes(committed_text: str, candidate_text: str) -> dict[str, Any]:
    """Compare the derivable object attributes of a candidate base against committed."""
    committed = {
        t.attrib["storageaddress"].upper(): t.attrib
        for t in calibration_tables(parse(committed_text))
    }
    candidate = {
        t.attrib["storageaddress"].upper(): t.attrib
        for t in calibration_tables(parse(candidate_text))
    }
    mismatched: list[dict[str, Any]] = []
    fields = ("name", "category", "type", "scaling", "storagetype", "endian", "sizex", "sizey")
    for address, attrs in candidate.items():
        reference = committed.get(address)
        if reference is None:
            mismatched.append({"address": address, "reason": "absent_from_committed"})
            continue
        diffs = {f: [reference.get(f, ""), attrs.get(f, "")] for f in fields if reference.get(f, "") != attrs.get(f, "")}
        if diffs:
            mismatched.append({"address": address, "differences": diffs})
    return {
        "candidate_count": len(candidate),
        "committed_count": len(committed),
        "mismatched_count": len(mismatched),
        "mismatched": mismatched,
    }


def check_calibration_counts(root: ET.Element) -> dict[str, Any]:
    objects = calibration_tables(root)
    axes = sum(len(t.findall("./table")) for t in objects)
    type_counts: dict[str, int] = {}
    for table in objects:
        kind = table.attrib.get("type", "")
        type_counts[kind] = type_counts.get(kind, 0) + 1
    tier_counts = {tier: 0 for tier in EXPECTED_TIER_COUNTS}
    for row in csv.DictReader(
        COVERAGE_TSV.read_text(encoding="utf-8").splitlines(), delimiter="\t"
    ):
        tier_counts[row["evidence_tier"]] = tier_counts.get(row["evidence_tier"], 0) + 1
    problems: list[str] = []
    if len(objects) != EXPECTED_OBJECTS:
        problems.append(f"object_count {len(objects)} != {EXPECTED_OBJECTS}")
    if axes != EXPECTED_AXES:
        problems.append(f"axis_count {axes} != {EXPECTED_AXES}")
    if type_counts != EXPECTED_TYPE_COUNTS:
        problems.append(f"type_counts {type_counts} != {EXPECTED_TYPE_COUNTS}")
    if tier_counts != EXPECTED_TIER_COUNTS:
        problems.append(f"tier_counts {tier_counts} != {EXPECTED_TIER_COUNTS}")
    return {
        "object_count": len(objects),
        "axis_count": axes,
        "type_counts": dict(sorted(type_counts.items())),
        "tier_counts": dict(sorted(tier_counts.items())),
        "problems": problems,
    }


def build_all(out_dir: Path) -> dict[str, Any]:
    committed_bytes = COMMITTED_XML.read_bytes()
    committed_text = committed_bytes.decode("utf-8")
    overlay = load_overlay()
    target_rom = TARGET_ROM.read_bytes()

    base_text, base_info = derive_base(committed_text, overlay)
    final_text, overlay_report = compose_final(base_text, overlay, target_rom)
    partial_text, partial_info = evidence_only_base()
    attribute_check = compare_attributes(committed_text, partial_text)
    counts = check_calibration_counts(parse(committed_text))

    out_dir.mkdir(parents=True, exist_ok=True)
    # Pinned artifacts are LF-only; write bytes so Windows newline translation
    # cannot change the recorded hashes.
    (out_dir / "EL19A_M4R_master_tree_v1.base.xml").write_bytes(base_text.encode("utf-8"))
    (out_dir / "EL19A_M4R_master_tree_v1.xml").write_bytes(final_text.encode("utf-8"))
    (out_dir / "EL19A_M4R_master_tree_v1.evidence_only_base.xml").write_bytes(
        partial_text.encode("utf-8")
    )

    final_sha = sha256_bytes(final_text.encode("utf-8"))
    committed_sha = sha256_bytes(committed_bytes)
    evidence_only_sha = partial_info["output_xml_sha256"]
    manifest_path = out_dir / "EL19A_M4R_master_tree_v1.build_manifest.json"
    manifest = {
        "schema": SCHEMA,
        "target_rom": {
            "path": str(TARGET_ROM),
            "sha256": sha256_bytes(target_rom),
            "bytes": len(target_rom),
        },
        "inputs": {
            "committed_xml": {
                "path": str(COMMITTED_XML),
                "sha256": committed_sha,
                "bytes": len(committed_bytes),
            },
            "overlay": {"path": str(OVERLAY), "sha256": sha256_file(OVERLAY)},
            "coverage_tsv": {
                "path": str(COVERAGE_TSV),
                "sha256": sha256_file(COVERAGE_TSV),
            },
            "stage3_leads": {
                "path": str(STAGE3_LEADS),
                "sha256": sha256_file(STAGE3_LEADS),
            },
        },
        "stages": {
            "base": base_info,
            "overlay": overlay_report,
            "evidence_only_base": {
                "object_count": partial_info["object_count"],
                "axis_count": partial_info["axis_count"],
                "unresolved_description_count": len(
                    partial_info["unresolved_description_addresses"]
                ),
                "derivable_attribute_fields": partial_info[
                    "derivable_attribute_fields"
                ],
                "output_xml_sha256": partial_info["output_xml_sha256"],
            },
        },
        "outputs": {
            "base_xml_sha256": base_info["base_xml_sha256"],
            "final_xml_sha256": final_sha,
            "evidence_only_base_sha256": evidence_only_sha,
        },
        "deterministic_reproduction": {
            "final_equals_committed": final_sha == committed_sha,
            "objects": final_sha == committed_sha,
        },
        "calibration_counts": counts,
        "evidence_only_attribute_check": {
            "candidate_count": attribute_check["candidate_count"],
            "committed_count": attribute_check["committed_count"],
            "mismatched_count": attribute_check["mismatched_count"],
        },
        "stale_pins": {
            "overlay_reference_table_count": {
                "pinned": STALE_OVERLAY_REFERENCE_TABLE_COUNT,
                "observed_top_level_tables": counts["object_count"],
                "observed_axis_bearing_tables": sum(
                    1
                    for t in calibration_tables(parse(committed_text))
                    if t.find("./table") is not None
                ),
                "disposition": "SDK/overlay count check bypassed by the builder and recorded; the overlay JSON was not modified",
            },
            "manifest_xml_sha256": {
                "manifest_path": "CALIBRATIONS/EL19A_M4R_master_tree_v1_manifest.md",
                "recorded": "e9c311ce897db2e4a10024640ac599aefdb671c180d6d4ccea208b0e48685d5d",
                "observed_committed": committed_sha,
                "disposition": "stale manifest pin retained unchanged; recorded in the WO90049 report",
            },
        },
        "limitations": [
            "The base stage has no independent structural source; it is derived by inverting the pinned overlay from the committed XML.",
            "Authoring strings (descriptions and axis labels/breakpoints) have no deterministic evidence source and remain editorial inputs.",
        ],
    }
    manifest_path.write_bytes(
        (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
    )
    manifest["manifest_path"] = str(manifest_path)
    manifest["paths"] = {
        "base_xml": str(out_dir / "EL19A_M4R_master_tree_v1.base.xml"),
        "final_xml": str(out_dir / "EL19A_M4R_master_tree_v1.xml"),
        "evidence_only_base_xml": str(out_dir / "EL19A_M4R_master_tree_v1.evidence_only_base.xml"),
    }
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--mode",
        choices=("check", "base", "final", "evidence-only-base", "all"),
        default="check",
        help="check = rebuild and byte-compare against the committed XML",
    )
    parser.add_argument("--out", type=Path, help="output directory for built stages")
    args = parser.parse_args(argv)

    out_dir = args.out or Path("out/el19a_m4r_master_tree_build")
    manifest = build_all(out_dir)
    print(
        json.dumps(
            {
                "final_equals_committed": manifest["deterministic_reproduction"]["final_equals_committed"],
                "final_xml_sha256": manifest["outputs"]["final_xml_sha256"],
                "base_xml_sha256": manifest["outputs"]["base_xml_sha256"],
                "evidence_only_base_sha256": manifest["outputs"]["evidence_only_base_sha256"],
                "evidence_only_attribute_mismatches": manifest["evidence_only_attribute_check"][
                    "mismatched_count"
                ],
                "calibration_counts": manifest["calibration_counts"],
                "manifest_path": manifest["manifest_path"],
                "paths": manifest["paths"],
            },
            indent=2,
            sort_keys=True,
        )
    )
    if not manifest["deterministic_reproduction"]["final_equals_committed"]:
        print("FAIL: built final XML is not byte-identical to the committed XML", file=sys.stderr)
        return 1
    if manifest["calibration_counts"]["problems"]:
        print(f"FAIL: {manifest['calibration_counts']['problems']}", file=sys.stderr)
        return 1
    if manifest["evidence_only_attribute_check"]["mismatched_count"]:
        print("FAIL: evidence-only base contradicts committed object attributes", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
