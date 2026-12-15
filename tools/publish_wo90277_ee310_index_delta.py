#!/usr/bin/env python3
"""Apply the hash-pinned WO90277 EE310 structural-index delta.

The workflow applies this once against the latest main tree and verifies all source pins.

This is an additive index publication only. It does not infer CPU, Nissan FID,
or OEM application from the filename and does not rebuild the family graph.
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "EVIDENCE" / "NISSAN_ROM_FAMILY_INDEX"
DELTA = BASE / "WO90277_EE310_INDEX_DELTA_2026-12-14.json"
IMAGE_INDEX = BASE / "nissan_rom_image_index.tsv"
SCAN_SOURCES = BASE / "nissan_rom_scan_sources.tsv"
STRUCTURAL_PROFILES = BASE / "nissan_rom_structural_profiles.tsv"
MANIFEST = BASE / "nissan_rom_family_index_manifest.json"
SCAN = ROOT / "EVIDENCE" / "SH7058_CROSS_ROM_SCANS_V1" / "cross_rom_scan.json"
EXPORT_MANIFEST = ROOT / "EVIDENCE" / "SH7058_CROSS_ROM_SCANS_V1" / "export_manifest.json"
REPORT = BASE / "WO90277_EE310_INDEX_UPDATE_2026-12-14.md"
WORK_ORDER = ROOT / "CONTROL" / "WO90277.md"

EXPECTED_COUNTS = {
    "unique_decoded_images": 11311,
    "image_profile_full_geometry": 558,
    "source_scan_records": 15292,
}
NEW_COUNTS = {
    "unique_decoded_images": 11312,
    "image_profile_full_geometry": 559,
    "source_scan_records": 15293,
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def git_blob_sha1(path: Path) -> str:
    data = path.read_bytes()
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def append_row(path: Path, row: dict, key_fields: tuple[str, ...]) -> bool:
    with path.open("r", encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        header = reader.fieldnames
        if not header:
            raise RuntimeError(f"missing TSV header: {path}")
        existing = list(reader)
    key = tuple(str(row.get(field, "")) for field in key_fields)
    for current in existing:
        if tuple(current.get(field, "") for field in key_fields) == key:
            if any(str(current.get(field, "")) != str(row.get(field, "")) for field in header):
                raise RuntimeError(f"conflicting existing row in {path.name}: {key}")
            return False
    clean = {field: str(row.get(field, "")) for field in header}
    with path.open("a", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=header, delimiter="\t", lineterminator="\n")
        writer.writerow(clean)
    return True


def verify_scan(delta: dict) -> None:
    evidence = delta["evidence"]
    source = ROOT / evidence["source_path"]
    if not source.is_file():
        raise RuntimeError(f"missing exact source: {source}")
    if sha256(source) != evidence["decoded_rom_sha256"]:
        raise RuntimeError("EE310 source SHA-256 mismatch")
    if git_blob_sha1(source) != evidence["source_blob_sha1"]:
        raise RuntimeError("EE310 source Git blob SHA-1 mismatch")
    if source.stat().st_size != evidence["rom_size_bytes"]:
        raise RuntimeError("EE310 source size mismatch")
    if git_blob_sha1(SCAN) != evidence["cross_rom_scan_blob_sha1"]:
        raise RuntimeError("cross-ROM scan artifact blob mismatch")
    if git_blob_sha1(EXPORT_MANIFEST) != evidence["export_manifest_blob_sha1"]:
        raise RuntimeError("cross-ROM export manifest blob mismatch")

    scan = json.loads(SCAN.read_text(encoding="utf-8"))
    matches = [item for item in scan["scans"]
               if item.get("input", {}).get("decoded_rom_sha256") == evidence["decoded_rom_sha256"]]
    if len(matches) != 1:
        raise RuntimeError(f"expected one EE310 scan record, found {len(matches)}")
    item = matches[0]
    expected = evidence["scan_summary"]
    actual = item["summary"]
    for key in ("helper_count", "call_count", "resolved_call_count",
                "unique_resolved_table_bases", "unresolved_call_count"):
        if actual.get(key) != expected.get(key):
            raise RuntimeError(f"EE310 scan summary mismatch for {key}")
    if actual.get("tables_with_geometry_conflicts") != 0:
        raise RuntimeError("EE310 scan has unexpected geometry conflicts")
    if item["input"].get("path") != evidence["source_path"]:
        raise RuntimeError("EE310 scan path mismatch")
    if item["layout"].get("inference_method") != "infer_layout_heuristic":
        raise RuntimeError("unexpected layout inference method")


def main() -> None:
    delta = json.loads(DELTA.read_text(encoding="utf-8"))
    if delta.get("schema") != "wo90277-ee310-index-delta-v1":
        raise RuntimeError("unexpected WO90277 EE310 delta schema")
    verify_scan(delta)

    image_row = delta["image_row"]
    source_row = delta["source_row"]
    profile_row = delta["profile_row"]
    image_id = image_row["image_id"]
    digest = image_row["decoded_rom_sha256"]
    if image_row.get("cpu_tags") or image_row.get("nissan_fid_values"):
        raise RuntimeError("delta must not assert CPU or Nissan FID")
    if image_row.get("exact_catalogue_code_links") != "0" or image_row.get("exact_fid_inventory_links") != "0":
        raise RuntimeError("delta unexpectedly asserts an identifier link")

    image_added = append_row(IMAGE_INDEX, image_row, ("image_id",))
    source_added = append_row(SCAN_SOURCES, source_row, ("dataset", "source_path"))
    profile_added = append_row(STRUCTURAL_PROFILES, profile_row, ("image_id",))

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    prior = manifest.get("wo90277_ee310_additive_index_delta")
    if prior is None:
        for key, expected in EXPECTED_COUNTS.items():
            if manifest["summary"].get(key) != expected:
                raise RuntimeError(f"manifest precondition mismatch for {key}")
        for key, value in NEW_COUNTS.items():
            manifest["summary"][key] = value
        manifest["wo90277_ee310_additive_index_delta"] = {
            "applied": True,
            "created_utc": "2026-12-14",
            "image_id": image_id,
            "decoded_rom_sha256": digest,
            "source_blob_sha1": delta["evidence"]["source_blob_sha1"],
            "image_rows_added": 1,
            "scan_source_rows_added": 1,
            "structural_profile_rows_added": 1,
            "identifier_links_added": 0,
            "current_counts": NEW_COUNTS | {"identifier_links": manifest["summary"]["identifier_links"]},
            "historical_rows_overwritten": 0,
            "old_rows_retained": True,
            "metadata_normalization_recomputed": False,
            "family_json_rebuilt": False,
            "full_geometry_table_objects_export_rebuilt": False,
            "note": "One structural-only cross-ROM scan identity. CPU/FID/application fields remain unassigned; no identifier link is added."
        }
        MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    else:
        if not prior.get("applied") or prior.get("image_id") != image_id:
            raise RuntimeError("conflicting pre-existing WO90277 delta record")
        for key, expected in NEW_COUNTS.items():
            if manifest["summary"].get(key) != expected:
                raise RuntimeError(f"applied manifest count mismatch for {key}")

    report_lines = [
        "# WO90277 — EE310 additive image-index update",
        "",
        "**Status:** Applied and verified by the repository workflow.",
        "",
        "## Exact source and scan identity",
        "",
        f"- Source path: `{delta['evidence']['source_path']}`",
        f"- Source Git blob SHA-1: `{delta['evidence']['source_blob_sha1']}`",
        f"- Raw/container/decoded SHA-256: `{digest}`",
        f"- Decoded size: {delta['evidence']['rom_size_bytes']:,} bytes",
        f"- Canonical image ID: `{image_id}`",
        f"- Cross-ROM scan blob: `{delta['evidence']['cross_rom_scan_blob_sha1']}`",
        f"- Export manifest blob: `{delta['evidence']['export_manifest_blob_sha1']}`",
        "",
        "## Structural profile",
        "",
        "- Helpers: 37 (8 2D_AXIS, 10 2D_IMPL, 16 3D_AXIS, 3 3D_IMPL)",
        "- Calls: 325; resolved: 310; unresolved: 15",
        "- Unique resolved table bases: 251; geometry conflicts: 0",
        "- Unique geometry signatures: 28; payload hashes: 172",
        "- Scanner-inferred layout: calibration/code start `0x06354`; end-exclusive `0x14000`.",
        "- Layout inference is heuristic; this is not SH7058 IVT2 or CPU validation.",
        "",
        "## Additive index changes",
        "",
        f"- Image index row added: {int(image_added)}",
        f"- Scan-source row added: {int(source_added)}",
        f"- Structural-profile row added: {int(profile_added)}",
        "- Identifier links added: 0; exact catalogue/FID linkage is absent.",
        "- Counts: 11,312 decoded images; 559 full-geometry profiles; 15,293 source-scan records; identifier links unchanged.",
        "- Family JSON, relationship graph, metadata-normalization snapshot and compressed consolidated table-object export were not rebuilt.",
        "",
        "## Updated file SHA-256",
        "",
    ]
    for path in (IMAGE_INDEX, SCAN_SOURCES, STRUCTURAL_PROFILES, MANIFEST):
        report_lines.append(f"- `{path.relative_to(ROOT).as_posix()}`: `{sha256(path)}`")
    REPORT.write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    wo_text = WORK_ORDER.read_text(encoding="utf-8")
    marker = "### 2026-12-14 EE310 additive index integration"
    if marker not in wo_text:
        hashes = [f"- `{p.relative_to(ROOT).as_posix()}`: SHA-256 `{sha256(p)}`"
                  for p in (IMAGE_INDEX, SCAN_SOURCES, STRUCTURAL_PROFILES, MANIFEST, REPORT)]
        checkpoint = [
            "",
            "",
            marker,
            "",
            f"**Evidence:** [`{REPORT.relative_to(ROOT).as_posix()}`](../EVIDENCE/NISSAN_ROM_FAMILY_INDEX/WO90277_EE310_INDEX_UPDATE_2026-12-14.md) and the hash-pinned `WO90277_EE310_INDEX_DELTA_2026-12-14.json`.",
            "",
            f"The exact source `{delta['evidence']['source_path']}` was verified against Git blob SHA-1 `{delta['evidence']['source_blob_sha1']}` and SHA-256 `{digest}`. Its scan records 37 helpers, 325 calls (310 resolved), 251 resolved table bases, zero geometry conflicts and 28 geometry signatures. The `0x06354–0x14000` layout is heuristic only.",
            "",
            "One image, one source and one structural-profile row were added. No identifier link was added: CPU/FID remain blank and the filename's C11/MR18DE/MT label is not promoted to OEM application proof. The family JSON, relationship graph, metadata-normalization snapshot and consolidated table-object export were not rebuilt.",
            "",
            "Updated file hashes:",
            *hashes,
            "",
            "WO90277 remains **IN_PROGRESS**. The loader population is reconciled; remaining scope is the bounded 23701 shortlist / JD60B disposition, targeted MR18/MR20 source/application provenance and explicit acquisition outcomes.",
            ""
        ]
        WORK_ORDER.write_text(wo_text.rstrip() + "\n".join(checkpoint), encoding="utf-8")

    print(json.dumps({
        "status": "APPLIED",
        "image_rows_added": int(image_added),
        "source_rows_added": int(source_added),
        "profile_rows_added": int(profile_added),
        "identifier_links_added": 0,
        "counts": NEW_COUNTS,
        "report": REPORT.relative_to(ROOT).as_posix(),
    }, sort_keys=True))


if __name__ == "__main__":
    main()
