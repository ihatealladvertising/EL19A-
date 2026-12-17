#!/usr/bin/env python3
"""Generate and compare all four auto-definition output levels on one pinned EM43A image.

Levels:
  1. conservative definition
  2. consensus definition
  3. full definition
  4. exploratory raw-only research XML (full evidence match pass)

All four use the identical decoded ROM bytes, in-memory compiled Nissan KB,
scanner flow, scalar setting, and tool source revision. The exploratory output
is an independent non-tunable output contract, not a fourth semantic promotion
step in an ordered ladder.

For this comparison harness only, exploratory XML also receives the explicit
Full-profile raw single-cell backdrop needed to measure complete definition-address
coverage. Every supplemental row is retained separately in the hypotheses sidecar
as backdrop-only evidence; this does not change the normal exploratory default or
count as native Blue-Sky discovery or semantic promotion.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import platform
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib.romtool.nissan_kb import build_nissan_kb, save_nissan_kb
from tools.auto_define_rom import auto_define_rom
from tools.sh705x_rom_loader import load_any_rom, parse_nissan_metadata

TARGET_SHA256 = "a5df3efd5425442362184664be3daeb107d66509bd4b6a3019d0127270b361ca"
TARGET_FID = "6CMCAZNP2"
TARGET_CPU = "SH705822N"

LEVELS = [
    {"key": "conservative", "mode": "conservative", "output_type": "definition"},
    {"key": "consensus", "mode": "consensus", "output_type": "definition"},
    {"key": "full", "mode": "full", "output_type": "definition"},
    {
        "key": "exploratory",
        "mode": "full",
        "output_type": "exploratory",
        # Complete the comparison address union without misrepresenting these
        # supplemental raw cells as native Blue-Sky discoveries.
        "include_full_raw_backdrop": True,
    },
]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


def parse_xml_objects(path: Path) -> list[dict]:
    root = ET.parse(path).getroot()
    result = []
    for table in root.findall("./rom/table"):
        axes = []
        for axis in table.findall("./table"):
            axes.append({
                "name": axis.attrib.get("name", ""),
                "type": axis.attrib.get("type", ""),
                "address": (axis.attrib.get("storageaddress") or "").upper(),
                "storage_type": axis.attrib.get("storagetype", ""),
                "count": axis.attrib.get("sizex") or axis.attrib.get("sizey") or "",
                "scaling": axis.attrib.get("scaling", ""),
            })
        axes.sort(key=lambda x: (x["type"], x["address"], x["count"], x["storage_type"]))
        result.append({
            "address": (table.attrib.get("storageaddress") or "").upper(),
            "name": table.attrib.get("name", ""),
            "category": table.attrib.get("category", ""),
            "type": table.attrib.get("type", ""),
            "storage_type": table.attrib.get("storagetype", ""),
            "endian": table.attrib.get("endian", ""),
            "sizex": table.attrib.get("sizex", ""),
            "sizey": table.attrib.get("sizey", ""),
            "scaling": table.attrib.get("scaling", ""),
            "axes": axes,
        })
    return result


def table_shape(row: dict) -> tuple:
    return (
        row.get("type"), row.get("storage_type"), row.get("endian"),
        row.get("sizex"), row.get("sizey"),
    )


def axis_addresses(row: dict) -> tuple:
    return tuple((a["type"], a["address"], a["count"], a["storage_type"]) for a in row.get("axes", []))


def flatten_level_objects(level_objects: dict[str, list[dict]]) -> list[dict]:
    rows = []
    for level, objects in level_objects.items():
        for obj in objects:
            rows.append({
                "level": level,
                "address": obj.get("address", ""),
                "name": obj.get("name", ""),
                "category": obj.get("category", ""),
                "type": obj.get("type", ""),
                "storage_type": obj.get("storage_type", ""),
                "endian": obj.get("endian", ""),
                "sizex": obj.get("sizex", ""),
                "sizey": obj.get("sizey", ""),
                "scaling": obj.get("scaling", ""),
                "axes_json": json.dumps(obj.get("axes", []), sort_keys=True, separators=(",", ":")),
            })
    return rows


def write_tsv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, delimiter="\t", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def build_comparison(level_results: dict, level_objects: dict, out_dir: Path, manifest: dict) -> dict:
    address_maps: dict[str, dict[str, list[dict]]] = defaultdict(dict)
    level_sets: dict[str, set[str]] = {}
    summaries = {}
    for level, objects in level_objects.items():
        counts = Counter()
        by_address: dict[str, list[dict]] = defaultdict(list)
        for obj in objects:
            address = obj.get("address") or ""
            if not address:
                counts["missing_storage_address"] += 1
                continue
            by_address[address].append(obj)
            counts["root_tables"] += 1
            counts["nested_axes"] += len(obj.get("axes") or [])
            counts["raw_scalings"] += int(str(obj.get("scaling", "")).startswith("Raw_"))
            counts["named_scalings"] += int(not str(obj.get("scaling", "")).startswith("Raw_"))
            counts["research_only_names"] += int(str(obj.get("name", "")).startswith("RESEARCH_ONLY_"))
        level_sets[level] = set(by_address)
        for address, values in by_address.items():
            address_maps[address][level] = values
        res = level_results[level]
        summaries[level] = {
            "output_type": res["output_type"],
            "requested_mode": res.get("requested_mode", res.get("mode")),
            "match_mode": res.get("mode"),
            "valid": res["validation"].get("valid"),
            "validation_errors": res["validation"].get("error_count"),
            "validation_warnings": res["validation"].get("warning_count"),
            "scan_summary": res["scan_summary"],
            "match_summary": res.get("match_summary"),
            "export_summary": res.get("export_summary"),
            "hypotheses_summary": res.get("hypotheses_summary"),
            **dict(counts),
            "unique_root_addresses": len(by_address),
        }

    union = set.union(*level_sets.values()) if level_sets else set()
    intersection = set.intersection(*level_sets.values()) if level_sets else set()
    definition_address_union = set.union(*(level_sets[k] for k in ("conservative", "consensus", "full")))
    exploratory_missing_definition_addresses = definition_address_union - level_sets["exploratory"]
    exploratory_only_addresses = level_sets["exploratory"] - definition_address_union
    if exploratory_missing_definition_addresses:
        raise RuntimeError(
            "Exploratory XML lost addresses present in the definition outputs: "
            + ", ".join(sorted(exploratory_missing_definition_addresses))
        )
    pairwise = {}
    level_names = list(level_sets)
    for i, left in enumerate(level_names):
        for right in level_names[i + 1:]:
            a, b = level_sets[left], level_sets[right]
            union_pair = a | b
            pairwise[left + "_vs_" + right] = {
                "left_count": len(a),
                "right_count": len(b),
                "intersection_count": len(a & b),
                "left_only_count": len(a - b),
                "right_only_count": len(b - a),
                "jaccard": round(len(a & b) / len(union_pair), 6) if union_pair else 1.0,
            }

    matrix_rows = []
    for address in sorted(union, key=lambda s: int(s, 16) if s.startswith("0X") else 0):
        row = {"address": address}
        records = {}
        for level in level_names:
            candidates = address_maps.get(address, {}).get(level, [])
            record = candidates[0] if candidates else None
            records[level] = record
            row[level + "_present"] = bool(candidates)
            row[level + "_count_at_address"] = len(candidates)
            row[level + "_name"] = record.get("name", "") if record else ""
            row[level + "_category"] = record.get("category", "") if record else ""
            row[level + "_shape"] = json.dumps(table_shape(record), separators=(",", ":")) if record else ""
            row[level + "_axes"] = json.dumps(axis_addresses(record), separators=(",", ":")) if record else ""
            row[level + "_scaling"] = record.get("scaling", "") if record else ""
        present = [records[level] for level in level_names if records[level]]
        row["present_in_all_four"] = len(present) == len(level_names)
        row["same_geometry_storage_when_shared"] = len({table_shape(x) for x in present}) <= 1
        row["same_axis_addresses_when_shared"] = len({axis_addresses(x) for x in present}) <= 1
        row["same_scaling_name_when_shared"] = len({x.get("scaling", "") for x in present}) <= 1
        matrix_rows.append(row)

    matrix_fields = ["address"]
    for level in level_names:
        matrix_fields += [
            level + "_present", level + "_count_at_address", level + "_name",
            level + "_category", level + "_shape", level + "_axes", level + "_scaling",
        ]
    matrix_fields += [
        "present_in_all_four", "same_geometry_storage_when_shared",
        "same_axis_addresses_when_shared", "same_scaling_name_when_shared",
    ]
    write_tsv(out_dir / "EM43A_OUTPUT_LEVEL_OBJECT_MATRIX.tsv", matrix_rows, matrix_fields)
    write_tsv(
        out_dir / "EM43A_OUTPUT_LEVEL_OBJECTS_LONG.tsv",
        flatten_level_objects(level_objects),
        ["level", "address", "name", "category", "type", "storage_type", "endian",
         "sizex", "sizey", "scaling", "axes_json"],
    )

    shared_records = [r for r in matrix_rows if r["present_in_all_four"]]
    shared_shape_match = sum(bool(r["same_geometry_storage_when_shared"]) for r in shared_records)
    shared_axis_match = sum(bool(r["same_axis_addresses_when_shared"]) for r in shared_records)
    shared_scaling_match = sum(bool(r["same_scaling_name_when_shared"]) for r in shared_records)
    report = {
        "schema": "em43a-auto-definition-four-output-level-comparison-v1",
        "target": manifest["target"],
        "tool_revision": manifest["tool_revision"],
        "compiled_kb": manifest["compiled_kb"],
        "run_configuration": manifest["run_configuration"],
        "levels": summaries,
        "set_relationships": {
            "union_address_count": len(union),
            "intersection_address_count": len(intersection),
            "per_level_unique_address_count": {k: len(v) for k, v in level_sets.items()},
            "exploratory_covers_all_definition_addresses": not bool(exploratory_missing_definition_addresses),
            "exploratory_missing_definition_address_count": len(exploratory_missing_definition_addresses),
            "exploratory_only_address_count": len(exploratory_only_addresses),
            "pairwise": pairwise,
            "four_way_shared_geometry_match_count": shared_shape_match,
            "four_way_shared_axis_match_count": shared_axis_match,
            "four_way_shared_scaling_name_match_count": shared_scaling_match,
        },
        "interpretation": {
            "definition_ladder": ["conservative", "consensus", "full"],
            "exploratory_relationship": "parallel raw-only output contract; not a fourth semantic promotion tier and not intended to be tuned.",
            "exploratory_address_coverage_invariant": (
                "The comparison harness requires the exploratory XML to cover the union "
                "of definition addresses. Any addresses not found by native Blue-Sky "
                "discovery are supplied only by the separately tagged Full-profile raw "
                "single-cell backdrop and do not count as Blue-Sky discoveries or semantic promotions."
            ),
            "exploratory_full_raw_backdrop_enabled": manifest["run_configuration"]["exploratory_full_raw_backdrop"],
            "exploratory_full_raw_backdrop_object_count": (
                (level_results["exploratory"].get("hypotheses_summary") or {})
                .get("full_definition_raw_backdrop_object_count", 0)
            ),
            "comparison_unit": "unique root-table storage address; duplicate declarations at one address remain counted separately in per-level counts and LONG table.",
            "alias_map_used": manifest["run_configuration"]["scan_type"] == "alias-aware",
            "alias_map_note": (
                "The same hash-pinned EM43A RAM/ROM alias map was validated and applied to all four levels before catalogue grouping."
                if manifest["run_configuration"]["scan_type"] == "alias-aware"
                else "The standard direct decoded-ROM-offset scan was selected; no alias map was applied."
            ),
        },
    }
    write_json(out_dir / "EM43A_OUTPUT_LEVEL_COMPARISON.json", report)

    md = [
        "# EM43A — four auto-definition output levels",
        "",
        "## Inputs and reproducibility",
        "",
        "- Target: " + manifest["target"]["path"],
        "- Decoded ROM SHA-256: " + manifest["target"]["sha256"],
        "- Bytes: " + format(manifest["target"]["bytes"], ","),
        "- FID / CPU: " + manifest["target"]["fid"] + " / " + manifest["target"]["cpu"],
        "- Tool revision: " + manifest["tool_revision"],
        "- Compiled KB deterministic ID: " + manifest["compiled_kb"]["deterministic_id"],
        "- Compiled KB SHA-256: " + manifest["compiled_kb"]["sha256"],
        "- All four passes use this same ROM byte string, same in-memory KB, same CFG flow mode, same scalar inclusion, same aspiration setting, same scan strategy, and strict XML validation.",
        "- Scan strategy: " + manifest["run_configuration"]["scan_type"],
        "- Alias map: " + str(manifest["run_configuration"].get("address_map") or "not used"),
        "",
        "## Four output levels",
        "",
        "| Output | XML root tables | Nested axes | Unique root addresses | Raw scalings | Non-raw scalings | Valid |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for level in level_names:
        s = summaries[level]
        md.append(
            "| " + level + " | " + str(s.get("root_tables", 0)) + " | " +
            str(s.get("nested_axes", 0)) + " | " + str(s.get("unique_root_addresses", 0)) +
            " | " + str(s.get("raw_scalings", 0)) + " | " + str(s.get("named_scalings", 0)) +
            " | " + str(s.get("valid")) + " |"
        )
    md += [
        "",
        "## Set relationships",
        "",
        "- Union of root-table addresses: " + str(len(union)),
        "- Present in all four outputs: " + str(len(intersection)),
        "- Geometry/storage agrees across all outputs for " + str(shared_shape_match) + "/" + str(len(shared_records)) + " four-way shared addresses.",
        "- Axis-address signature agrees across all outputs for " + str(shared_axis_match) + "/" + str(len(shared_records)) + " four-way shared addresses.",
        "- Scaling-name agreement across all four outputs: " + str(shared_scaling_match) + "/" + str(len(shared_records)) + " shared addresses.",
        "",
        "| Pair | Left | Right | Shared | Left-only | Right-only | Jaccard |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for pair, data in pairwise.items():
        md.append(
            "| " + pair + " | " + str(data["left_count"]) + " | " + str(data["right_count"]) +
            " | " + str(data["intersection_count"]) + " | " + str(data["left_only_count"]) +
            " | " + str(data["right_only_count"]) + " | " + format(data["jaccard"], ".3f") + " |"
        )
    md += [
        "",
        "## Important interpretation",
        "",
        "Conservative, consensus and full are successive definition-promotion policies. Exploratory is not simply a stronger fourth tier: it is a parallel research-only XML contract. It can emit additional structurally bounded hypotheses with generic names and raw identity scaling, while retaining conflicts and alternatives in its hypothesis sidecar. It must not be used for tuning or flashing.",
        "",
        "The object matrix compares presence, labels/categories, storage/geometry, nested axis addresses and scaling names at each storage address. It is an output-delta map, not a claim that every object is semantically equivalent between levels.",
        "",
        "See EM43A_OUTPUT_LEVEL_OBJECT_MATRIX.tsv for a row-by-row presence/difference view and EM43A_OUTPUT_LEVEL_OBJECTS_LONG.tsv for every emitted object/axis relation.",
        "",
        "## Per-level XMLs and sidecars",
        "",
    ]
    for level in level_names:
        res = level_results[level]
        md.append("- " + level + ": " + res["outputs"]["xml_path"])
        md.append("  - validation: " + res["outputs"]["validation_path"])
        md.append("  - provenance: " + res["outputs"]["provenance_path"])
        md.append("  - unresolved: " + res["outputs"]["unresolved_path"])
    (out_dir / "EM43A_OUTPUT_LEVEL_COMPARISON.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return report


def run(rom_path: Path, out_dir: Path, expected_sha: str, flow_mode: str, scan_type: str, address_map_path: Path | None) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    rom_bytes = load_any_rom(rom_path)
    rom_sha = sha(rom_bytes)
    if expected_sha and rom_sha.lower() != expected_sha.lower():
        raise RuntimeError("Target ROM SHA-256 mismatch: " + rom_sha)
    meta = parse_nissan_metadata(rom_bytes)
    fid = str(meta.get("fid") or "").strip()
    cpu = str(meta.get("fid_cpu") or "").strip()
    if fid != TARGET_FID:
        raise RuntimeError("Unexpected target FID: " + repr(fid))
    if cpu and TARGET_CPU not in cpu:
        raise RuntimeError("Unexpected target CPU tag: " + repr(cpu))

    kb_path = out_dir / "nissan_sh705x_kb.json.gz"
    kb = build_nissan_kb(ROOT, include_paired_xml_roms=True, include_a2l_pairs=True,
                         include_exemplar_functions=True, include_template_library=True)
    save_nissan_kb(kb, kb_path)
    kb_sha = sha(kb_path.read_bytes())

    level_results = {}
    level_objects = {}
    common_scan_summary = None
    for spec in LEVELS:
        level_dir = out_dir / spec["key"]
        result = auto_define_rom(
            rom_path, out_dir=level_dir, stem="EM43A_" + spec["key"],
            kb_path=kb_path, kb=kb, repo_root=ROOT,
            mode=spec["mode"], flow_mode=flow_mode,
            scan_type=scan_type, address_map_path=address_map_path,
            include_scalars=True, skip_trivial=False, aspiration="auto",
            strict=True, output_type=spec["output_type"],
            include_full_raw_backdrop=bool(spec.get("include_full_raw_backdrop", False)),
        )
        if result["decoded_rom_sha256"] != rom_sha:
            raise RuntimeError("A definition run consumed different ROM bytes.")
        if result["kb"]["deterministic_id"] != kb.get("deterministic_id"):
            raise RuntimeError("A definition run consumed a different KB identity.")
        if result["validation"].get("valid") is not True:
            raise RuntimeError(spec["key"] + " XML validation failed.")
        scan_summary = result.get("scan_summary") or {}
        if common_scan_summary is None:
            common_scan_summary = scan_summary
        elif scan_summary != common_scan_summary:
            raise RuntimeError("Scanner census differed across output levels: " + spec["key"])
        objects = parse_xml_objects(Path(result["outputs"]["xml_path"]))
        if not objects:
            raise RuntimeError(spec["key"] + " emitted zero XML root tables.")
        level_results[spec["key"]] = result
        level_objects[spec["key"]] = objects
        write_json(level_dir / "run_summary.json", result)
        if spec["key"] == "exploratory":
            provenance = json.loads(Path(result["outputs"]["provenance_path"]).read_text(encoding="utf-8"))
            if provenance.get("tuning_allowed") is not False or provenance.get("flash_eligible") is not False:
                raise RuntimeError("Exploratory output did not preserve the non-tunable boundary.")
            if not list(level_dir.glob("*.hypotheses.json")):
                raise RuntimeError("Exploratory hypothesis sidecar was not emitted.")

    manifest = {
        "schema": "em43a-four-output-level-run-v1",
        "tool_revision": os.environ.get("GITHUB_SHA", "local-unpinned"),
        "python": platform.python_version(),
        "target": {
            "path": str(rom_path.relative_to(ROOT) if ROOT in rom_path.parents else rom_path),
            "sha256": rom_sha, "bytes": len(rom_bytes), "fid": fid,
            "cpu": cpu or TARGET_CPU,
        },
        "compiled_kb": {
            "path": str(kb_path.relative_to(ROOT)), "sha256": kb_sha,
            "deterministic_id": kb.get("deterministic_id"),
            "summary": kb.get("summary"), "source_count": len(kb.get("sources") or []),
        },
        "tool_sources": {},
        "run_configuration": {
            "flow_mode": flow_mode,
            "scan_type": scan_type,
            "address_map": str(address_map_path) if address_map_path else None,
            "address_map_sha256": sha(address_map_path.read_bytes()) if address_map_path else None,
            "include_scalars": True, "skip_trivial": False,
            "aspiration": "auto",
            "strict_validation": True,
            "exploratory_full_raw_backdrop": bool(
                next((row.get("include_full_raw_backdrop", False)
                      for row in LEVELS if row["key"] == "exploratory"), False)
            ),
            "exploratory_backdrop_policy": (
                "supplemental_raw_single_cell_objects_from_full_profile;"
                "hypotheses_sidecar_backdrop_only;not_native_blue_sky_discovery"
            ),
            "level_map": LEVELS,
        },
    }
    for relative in [
        "tools/auto_define_rom.py", "tools/research_xml_export.py",
        "tools/romraider_xml_export.py", "lib/romtool/nissan_kb.py",
        "tools/sh7058_cross_rom_scanner.py",
        "tools/auto_define_scan.py",
        "tools/nissan_sh705x_address_aliases.py",
        "lib/romtool/blue_sky.py",
    ]:
        manifest["tool_sources"][relative] = sha((ROOT / relative).read_bytes())
    write_json(out_dir / "run_manifest.json", manifest)
    comparison = build_comparison(level_results, level_objects, out_dir, manifest)
    write_json(out_dir / "EM43A_OUTPUT_LEVEL_RUN_RESULTS.json", {
        "levels": level_results, "scan_summary_common": common_scan_summary,
        "comparison": comparison,
    })
    return {
        "target_sha256": rom_sha,
        "kb_deterministic_id": kb.get("deterministic_id"),
        "kb_sha256": kb_sha,
        "scan_summary": common_scan_summary,
        "scan_type": scan_type,
        "address_alias_map": level_results["full"].get("address_alias_map"),
        "levels": {
            key: {
                "output_type": value["output_type"],
                "mode": value.get("requested_mode", value.get("mode")),
                "valid": value["validation"].get("valid"),
                "table_count": len(level_objects[key]),
                "axis_count": sum(len(x.get("axes") or []) for x in level_objects[key]),
                "xml": value["outputs"]["xml_path"],
            }
            for key, value in level_results.items()
        },
        "comparison": comparison.get("set_relationships"),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Compare conservative, consensus, full and exploratory EM43A XML outputs.")
    ap.add_argument("--rom", default="EVIDENCE/osiris/EM43A.OsirisROM.romdata.bin")
    ap.add_argument("--out-dir", default="out/em43a_four_output_levels")
    ap.add_argument("--expected-sha", default=TARGET_SHA256)
    ap.add_argument("--flow-mode", choices=["cfg", "bounded"], default="cfg")
    ap.add_argument("--scan-type", choices=["standard", "alias-aware"], default="alias-aware")
    ap.add_argument("--address-map", default="EVIDENCE/osiris/EM43A_RAM_ROM_ALIAS_MAP_2026-12-01.json")
    args = ap.parse_args()
    rom_path = Path(args.rom)
    if not rom_path.is_absolute():
        rom_path = ROOT / rom_path
    out_dir = Path(args.out_dir)
    if not out_dir.is_absolute():
        out_dir = ROOT / out_dir
    address_map_path = Path(args.address_map) if args.address_map else None
    if address_map_path is not None and not address_map_path.is_absolute():
        address_map_path = ROOT / address_map_path
    if args.scan_type == "standard":
        address_map_path = None
    elif address_map_path is None:
        ap.error("--address-map is required for alias-aware scan")
    result = run(rom_path, out_dir, args.expected_sha, args.flow_mode, args.scan_type, address_map_path)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
