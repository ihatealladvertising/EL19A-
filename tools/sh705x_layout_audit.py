#!/usr/bin/env python3
"""Standalone per-ROM SH705x region and address-map evidence audit."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

from sh705x_rom_loader import load_any_rom, parse_nissan_metadata  # noqa: E402
from nissan_sh705x_workbench import rom_fingerprint  # noqa: E402
from sh7058_cross_rom_scanner import build_scan_export, extract_calls  # noqa: E402
from lib.romtool.profiles.nissan_sh705x import discover_helpers, infer_layout  # noqa: E402
from lib.romtool.profiles.sh705x_layout import detect_sh705x_layout_evidence  # noqa: E402
from lib.romtool.processors.sh705x_direct import (  # noqa: E402
    DEFAULT_MAX_BLOCKS_PER_ROUTINE,
    DEFAULT_MAX_INSTRUCTIONS_PER_BLOCK,
    MAX_BLOCKS_PER_ROUTINE_CAP,
    discover_direct_rom_reads,
)
from lib.romtool.evidence.direct_reader_audit_provider import load_direct_reader_audit  # noqa: E402


IMAGE_SPECS = (
    {
        "label": "EL19A",
        "path": "VERSA f501.bin",
        "expected_decoded_sha256": "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a",
        "live_direct_reader": False,
    },
    {
        "label": "Qashqai_1TRKH1HN6",
        "path": "EVIDENCE/Nissan_Qashqai_2006_2.0i_140_hp_Hitachi_BEDxxx_MECxxx_OBD_NR.zip",
        "expected_decoded_sha256": "6c8073482993f55cb9821b94be08b95cd8d2a53243db79c018ced6b61f8448d2",
        "live_direct_reader": True,
    },
    {
        "label": "14ME6B_20180703",
        "path": "EVIDENCE/rr roms/14ME6B_2XHK19BDF1-20180703-184814.bin.zip",
        "expected_decoded_sha256": "059508601a8c259535446df0e3cc6a0e76676576099ff72e898bab91d5e26354",
        "live_direct_reader": False,
    },
)

EL19A_OBJECT_BLOB_SHA1 = "1b14867232f4479c3318b7f923ed117eed1513de"
EL19A_PATH_BLOB_SHA1 = "b1ccf6e2cb6b2f2fe0ac746bae00678474777cd8"
EL19A_ROM_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"
EL19A_LST_SHA256 = "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549"

QASHQAI_REFERENCE_BOUNDARY = {
    "start": 0x08200,
    "end_exclusive": 0x19260,
    "name": "calibration_object_reference_envelope",
    "basis": (
        "user-supplied prior binary inspection: last referenced calibration byte "
        "0x1925F; this audit records but does not independently re-derive it"
    ),
}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _load_source(path: Path) -> tuple[bytes, dict]:
    container = path.read_bytes()
    source = {
        "container_path": str(path),
        "container_size_bytes": len(container),
        "container_sha256": _sha256(container),
        "selected_member": None,
        "selected_member_size_bytes": None,
        "selected_member_sha256": None,
        "selected_member_offset_space": None,
        "decoder": "sh705x_rom_loader.load_any_rom",
        "container_format": "ZIP" if path.suffix.lower() == ".zip" else "RAW_FILE",
    }
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive:
            members = [info for info in archive.infolist() if not info.is_dir()]
            bins = [info for info in members if info.filename.lower().endswith(".bin")]
            selected = max(bins or members, key=lambda info: info.file_size)
            member_bytes = archive.read(selected)
            source.update({
                "selected_member": selected.filename,
                "selected_member_size_bytes": len(member_bytes),
                "selected_member_sha256": _sha256(member_bytes),
                "selected_member_offset_space": "archive_member_offset",
                "selected_member_compression_type": selected.compress_type,
                "selected_member_compressed_size_bytes": selected.compress_size,
                "selected_member_local_header_offset": selected.header_offset,
            })
    else:
        member_bytes = container
        source.update({
            "selected_member": path.name,
            "selected_member_size_bytes": len(member_bytes),
            "selected_member_sha256": _sha256(member_bytes),
            "selected_member_offset_space": "raw_input_file_offset",
        })
    decoded = load_any_rom(path)
    source["decoded_rom_size_bytes"] = len(decoded)
    source["decoded_rom_sha256"] = _sha256(decoded)
    source["selected_member_bytes_equal_decoded"] = (
        len(member_bytes) == len(decoded) and _sha256(member_bytes) == _sha256(decoded)
    )
    return decoded, source


def _write_tsv(path: Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    dynamic_fields = list(fields)
    for row in rows:
        for key in row:
            if key not in dynamic_fields:
                dynamic_fields.append(key)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=dynamic_fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({
                key: json.dumps(value, sort_keys=True) if isinstance(value, (dict, list)) else value
                for key, value in row.items()
            })


def _flatten_regions(label: str, evidence: dict) -> list[dict]:
    rows: list[dict] = []
    for row in evidence["byte_regions"]["erased_fill_runs"]:
        rows.append({"image": label, "kind": "ERASED_FILL_RUN", **row, "basis": "observed byte run"})
    for row in evidence["byte_regions"]["active_regions_complement_of_reported_fill"]:
        rows.append({"image": label, "kind": "ACTIVE_NON_FILL_REGION", **row})
    for row in evidence["checksum_coverage"]:
        rows.append({
            "image": label, "kind": "CHECKSUM_COVERAGE",
            "start": row.get("coverage_start"), "end_exclusive": row.get("coverage_end_exclusive"),
            "length_bytes": None, "basis": row.get("basis"),
            "detail": row,
        })
    for row in evidence["helper_reference_evidence"]["table_spans"]:
        rows.append({"image": label, "kind": "HELPER_TABLE_REFERENCE", **row})
    for row in evidence["helper_reference_evidence"]["axis_spans"]:
        rows.append({"image": label, "kind": "HELPER_AXIS_REFERENCE", **row})
    for row in evidence["direct_reader_reference_evidence"]["candidate_references"]:
        rows.append({"image": label, "kind": "DIRECT_READER_REFERENCE", **row})
    for row in evidence["user_supplied_boundaries"]:
        rows.append({
            "image": label, "kind": "USER_SUPPLIED_BOUNDARY",
            "start": row.get("start"), "end_exclusive": row.get("end_exclusive"),
            "basis": row.get("basis"), "detail": row,
        })
    return rows


def _flatten_maps(label: str, evidence: dict) -> list[dict]:
    rows: list[dict] = []
    for mapping in evidence["address_maps"]:
        points = mapping.get("points") or [None]
        for point in points:
            rows.append({
                "image": label,
                "from_space": mapping.get("from_space"),
                "to_space": mapping.get("to_space"),
                "start": mapping.get("start") if point is None else point.get("rom_ea_candidate"),
                "end_exclusive": mapping.get("end_exclusive") if point is None else None,
                "status": mapping.get("status"),
                "global_mapping": mapping.get("global_mapping"),
                "basis": mapping.get("basis") if point is None else point.get("basis"),
            })
    return rows


def run_audit(repo_root: Path, out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    audit_sources = load_direct_reader_audit(
        repo_root / "EVIDENCE/EL19A_DIRECT_INDEX_STRUCTURES/direct_index_object_register_v1.tsv",
        repo_root / "EVIDENCE/EL19A_DIRECT_INDEX_STRUCTURES/direct_index_access_paths_v1.tsv",
        expected_object_blob_sha1=EL19A_OBJECT_BLOB_SHA1,
        expected_paths_blob_sha1=EL19A_PATH_BLOB_SHA1,
        expected_target_decoded_rom_sha256=EL19A_ROM_SHA256,
    )

    layouts: dict[str, dict] = {}
    image_summaries: list[dict] = []
    region_rows: list[dict] = []
    map_rows: list[dict] = []

    for spec in IMAGE_SPECS:
        path = repo_root / spec["path"]
        rom, source_identity = _load_source(path)
        decoded_sha = source_identity["decoded_rom_sha256"]
        if decoded_sha != spec["expected_decoded_sha256"]:
            raise ValueError(
                f"{spec['label']} decoded-ROM SHA-256 mismatch: {decoded_sha}"
            )

        metadata = parse_nissan_metadata(rom)
        fingerprint = rom_fingerprint(rom)
        helpers = discover_helpers(rom)
        calls = extract_calls(rom, helpers) if helpers else []
        helper_scan = build_scan_export(str(path), rom, helpers, calls)
        helper_layout_tuple = infer_layout(rom, helpers) if helpers else None
        helper_layout = None
        if helper_layout_tuple:
            helper_layout = {
                "code_start": helper_layout_tuple[0],
                "calibration_low": helper_layout_tuple[1],
                "calibration_high": helper_layout_tuple[2],
                "basis": "legacy helper-profile infer_layout heuristic; comparison only",
            }

        direct_reader = None
        supplied_boundaries = []
        if spec["label"] == "Qashqai_1TRKH1HN6":
            supplied_boundaries = [QASHQAI_REFERENCE_BOUNDARY]
            code_start = helper_layout_tuple[0] if helper_layout_tuple else 0x20000
            direct_reader = discover_direct_rom_reads(
                rom,
                code_start=code_start,
                data_low=QASHQAI_REFERENCE_BOUNDARY["start"],
                data_high=QASHQAI_REFERENCE_BOUNDARY["end_exclusive"],
                helper_addresses=helpers.keys(),
                max_function_lookback=0x1000,
                max_routines=2048,
                max_blocks_per_routine=DEFAULT_MAX_BLOCKS_PER_ROUTINE,
                max_blocks_per_routine_cap=MAX_BLOCKS_PER_ROUTINE_CAP,
                max_instructions_per_block=DEFAULT_MAX_INSTRUCTIONS_PER_BLOCK,
                continue_after_unknown_callee=True,
                evidence_ref=f"ev:layout-audit:Qashqai:{decoded_sha}",
                data_window_basis=QASHQAI_REFERENCE_BOUNDARY["basis"],
            )

        audited_direct = audit_sources if spec["label"] == "EL19A" else None
        evidence = detect_sh705x_layout_evidence(
            rom,
            source_identity=source_identity,
            metadata=metadata,
            fingerprint=fingerprint,
            helper_scan=helper_scan,
            direct_reader=direct_reader,
            audited_direct_reader=audited_direct,
            profile_layout_heuristic=helper_layout,
            user_supplied_boundaries=supplied_boundaries,
        )
        evidence["input_spec"] = {
            "label": spec["label"],
            "path": spec["path"],
            "expected_decoded_sha256": spec["expected_decoded_sha256"],
            "live_direct_reader": bool(spec["live_direct_reader"]),
        }
        layouts[spec["label"]] = evidence
        image_summaries.append({
            "label": spec["label"],
            "decoded_rom_sha256": decoded_sha,
            "decoded_size_bytes": len(rom),
            "fid": metadata.get("fid"),
            "cpu": metadata.get("fid_cpu"),
            "loader": metadata.get("loader"),
            "helper_count": len(helpers),
            "helper_call_count": len(calls),
            "direct_reader_candidate_count": len((direct_reader or {}).get("candidates") or []),
            "direct_reader_observation_count": (direct_reader or {}).get("coverage", {}).get("direct_rom_read_observation_count", 0),
            "direct_reader_budget_omissions": (direct_reader or {}).get("coverage", {}).get("routine_omitted_by_budget", 0),
            "fill_run_count": len(evidence["byte_regions"]["erased_fill_runs"]),
            "active_region_count": len(evidence["byte_regions"]["active_regions_complement_of_reported_fill"]),
            "checksum_coverage_count": len(evidence["checksum_coverage"]),
        })
        region_rows.extend(_flatten_regions(spec["label"], evidence))
        map_rows.extend(_flatten_maps(spec["label"], evidence))

    qashqai = layouts["Qashqai_1TRKH1HN6"]
    qdirect = qashqai["direct_reader_reference_evidence"]
    if qdirect["candidate_count"] <= 0 or qdirect["observation_count"] <= 0:
        raise RuntimeError("Qashqai layout audit has no direct-reader references")
    if qdirect["coverage"].get("routine_omitted_by_budget") != 0:
        raise RuntimeError("Qashqai direct-reader layout source has routine budget omissions")

    manifest = {
        "schema": "sh705x-layout-audit-run-manifest-v1",
        "image_count": len(layouts),
        "images": image_summaries,
        "audit_sources": {
            "el19a_wo70090_object_register_git_blob_sha1": EL19A_OBJECT_BLOB_SHA1,
            "el19a_wo70090_access_paths_git_blob_sha1": EL19A_PATH_BLOB_SHA1,
            "el19a_target_decoded_rom_sha256": EL19A_ROM_SHA256,
            "el19a_stage16_lst_sha256": EL19A_LST_SHA256,
        },
        "policy": {
            "single_calibration_boundary_selected": False,
            "checksum_coverage_is_object_boundary": False,
            "global_rom_ea_mapping_assumed": False,
            "direct_read_extent_inferred_from_single_access": False,
            "semantic_promotions": False,
        },
    }

    layout_path = out_dir / "sh705x_layout_evidence.json"
    regions_path = out_dir / "sh705x_layout_regions.tsv"
    maps_path = out_dir / "sh705x_address_maps.tsv"
    summary_path = out_dir / "sh705x_layout_summary.json"
    layout_path.write_text(json.dumps(layouts, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    _write_tsv(
        regions_path, region_rows,
        ["image", "kind", "start", "end_exclusive", "length_bytes", "basis",
         "byte_length", "extent_status", "width_bytes", "discovery_class", "detail"],
    )
    _write_tsv(
        maps_path, map_rows,
        ["image", "from_space", "to_space", "start", "end_exclusive", "status",
         "global_mapping", "basis"],
    )
    manifest["outputs"] = {}
    for path in (layout_path, regions_path, maps_path):
        data = path.read_bytes()
        manifest["outputs"][path.name] = {
            "size_bytes": len(data),
            "sha256": _sha256(data),
        }
    manifest_path = out_dir / "sh705x_layout_run_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    summary_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=ROOT)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    result = run_audit(args.repo_root.resolve(), args.out_dir.resolve())
    print(json.dumps({
        "image_count": result["image_count"],
        "images": result["images"],
        "outputs": result["outputs"],
        "single_calibration_boundary_selected": False,
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
