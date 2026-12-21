#!/usr/bin/env python3
"""Audit the existing Nissan calibration-fingerprint source lineage.

This is a read-only inventory step. It does not rebuild or merge source corpora,
infer calibration semantics, or treat repeated declarations as independent ROMs.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
SCHEMA = "nissan-calibration-fingerprint-source-audit-v1"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_tsv_stats(path: Path, *, image_field: str | None = None) -> dict[str, Any]:
    opener = gzip.open if path.suffix.lower() == ".gz" else open
    row_count = 0
    images: set[str] = set()
    fields: list[str] = []
    with opener(path, "rt", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        fields = list(reader.fieldnames or [])
        if image_field and image_field not in fields:
            raise ValueError(f"{path}: required image field {image_field!r} is absent")
        for row in reader:
            row_count += 1
            if image_field and row.get(image_field):
                images.add(str(row[image_field]))
    return {
        "row_count": row_count,
        "unique_image_count": len(images) if image_field else None,
        "fields": fields,
    }


def _verified_manifest_output(
    root: Path, manifest: dict, relative_path: str
) -> dict[str, Any]:
    path = root / relative_path
    expected = (manifest.get("outputs") or {}).get(path.name)
    if not isinstance(expected, dict):
        return {
            "path": relative_path,
            "status": "manifest_entry_missing",
            "exists": path.is_file(),
        }
    if not path.is_file():
        return {
            "path": relative_path,
            "status": "file_missing",
            "expected_sha256": expected.get("sha256"),
            "expected_bytes": expected.get("bytes"),
        }
    observed_sha = sha256_file(path)
    observed_bytes = path.stat().st_size
    valid = (
        observed_sha.lower() == str(expected.get("sha256") or "").lower()
        and observed_bytes == expected.get("bytes")
    )
    return {
        "path": relative_path,
        "status": "verified" if valid else "hash_or_size_mismatch",
        "sha256": observed_sha,
        "bytes": observed_bytes,
        "expected_sha256": expected.get("sha256"),
        "expected_bytes": expected.get("bytes"),
    }


def build_source_audit(repo_root: Path | str = ROOT) -> dict[str, Any]:
    root = Path(repo_root).resolve()
    evidence = root / "EVIDENCE"
    sources: list[dict[str, Any]] = []

    # Strictly labelled template library. Its loader checks the pinned manifest,
    # all input/output hashes, row counts and donor-only boundaries.
    library_dir = evidence / "NISSAN_TEMPLATE_LIBRARY_V0_1"
    if library_dir.is_dir():
        from lib.romtool.nissan_template_library import load_nissan_template_library

        library = load_nissan_template_library(library_dir)
        sources.append({
            "source_id": "strict_labelled_template_library_v0_1",
            "status": "verified",
            "path": str(library_dir.relative_to(root)),
            "manifest_sha256": library.get("manifest_sha256"),
            "counts": library.get("counts"),
            "authority": "strict_donor_label_and_payload_evidence",
            "is_target_proof": False,
        })
    else:
        sources.append({
            "source_id": "strict_labelled_template_library_v0_1",
            "status": "missing",
            "path": str(library_dir.relative_to(root)),
        })

    # Frozen calibration-recognition denominator. It is deliberately separate
    # from the mutable current family-index export.
    snapshot_manifest_path = (
        evidence / "NISSAN_ROM_FAMILY_INDEX"
        / "nissan_rom_full_geometry_table_objects_calibration_snapshot_2026-12-02.manifest.json"
    )
    if snapshot_manifest_path.is_file():
        snapshot_manifest = json.loads(snapshot_manifest_path.read_text(encoding="utf-8"))
        snapshot = snapshot_manifest.get("snapshot") or {}
        snapshot_path = root / str(snapshot.get("path") or "")
        if snapshot_path.is_file():
            observed_sha = sha256_file(snapshot_path)
            observed_bytes = snapshot_path.stat().st_size
            stats = read_tsv_stats(snapshot_path, image_field="image_id")
            valid = (
                observed_sha.lower() == str(snapshot.get("sha256") or "").lower()
                and observed_bytes == snapshot.get("bytes")
                and stats["row_count"] == snapshot.get("rows")
                and stats["unique_image_count"] == snapshot.get("unique_images")
            )
            sources.append({
                "source_id": "frozen_full_geometry_calibration_snapshot_2026_12_02",
                "status": "verified" if valid else "manifest_or_count_mismatch",
                "path": str(snapshot_path.relative_to(root)),
                "sha256": observed_sha,
                "bytes": observed_bytes,
                "row_count": stats["row_count"],
                "unique_image_count": stats["unique_image_count"],
                "expected_sha256": snapshot.get("sha256"),
                "expected_rows": snapshot.get("rows"),
                "expected_unique_images": snapshot.get("unique_images"),
                "schema": snapshot.get("source_schema"),
                "authority": "frozen_cross_rom_structural_observations",
                "semantic_equivalence_asserted": False,
            })
        else:
            sources.append({
                "source_id": "frozen_full_geometry_calibration_snapshot_2026_12_02",
                "status": "file_missing",
                "path": snapshot.get("path"),
            })
    else:
        sources.append({
            "source_id": "frozen_full_geometry_calibration_snapshot_2026_12_02",
            "status": "manifest_missing",
            "path": str(snapshot_manifest_path.relative_to(root)),
        })

    # Live family-index outputs: trust only their current family-index manifest,
    # not a historical hash copied into this script or an old WO.
    family_dir = evidence / "NISSAN_ROM_FAMILY_INDEX"
    family_manifest_path = family_dir / "nissan_rom_family_index_manifest.json"
    if family_manifest_path.is_file():
        family_manifest = json.loads(family_manifest_path.read_text(encoding="utf-8"))
        live_specs = (
            ("live_full_geometry_structural_export",
             "EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_full_geometry_table_objects.tsv.gz",
             "image_id"),
            ("xml_table_payload_crosswalk",
             "EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_xml_table_payload_crosswalk.tsv.gz",
             None),
        )
        for source_id, relative_path, image_field in live_specs:
            verification = _verified_manifest_output(root, family_manifest, relative_path)
            if verification.get("status") == "verified":
                stats = read_tsv_stats(root / relative_path, image_field=image_field)
                verification.update(stats)
            verification.update({
                "source_id": source_id,
                "authority": (
                    "live_cross_rom_structural_observations"
                    if source_id == "live_full_geometry_structural_export"
                    else "xml_declaration_to_payload_and_geometry_crosswalk"
                ),
                "denominator_is_independent": False,
                "semantic_equivalence_asserted": False,
            })
            sources.append(verification)
    else:
        sources.append({
            "source_id": "live_family_index_manifest",
            "status": "manifest_missing",
            "path": str(family_manifest_path.relative_to(root)),
        })

    # The independent-layout base-table corpus has its own package manifest.
    # Its compressed deliverables are pinned by the package manifest, while the
    # companion source manifest records the uncompressed builder outputs.
    base_dir = evidence / "NISSAN_BASE_TABLE_SET_2026-11-27"
    base_manifest_path = base_dir / "NISSAN_BASE_TABLE_SET_manifest.json"
    base_package_path = base_dir / "NISSAN_BASE_TABLE_SET_package_manifest.json"
    if base_manifest_path.is_file() and base_package_path.is_file():
        base_manifest = json.loads(base_manifest_path.read_text(encoding="utf-8"))
        package = json.loads(base_package_path.read_text(encoding="utf-8"))
        package_files = package.get("files") or {}
        manifest_entry = package_files.get(base_manifest_path.name) or {}
        manifest_sha = sha256_file(base_manifest_path)
        manifest_valid = (
            manifest_sha.lower() == str(manifest_entry.get("sha256") or "").lower()
            and base_manifest_path.stat().st_size == manifest_entry.get("bytes")
        )
        sources.append({
            "source_id": "independent_layout_base_table_manifest_2026_11_27",
            "status": "verified" if manifest_valid else "manifest_hash_or_size_mismatch",
            "path": str(base_manifest_path.relative_to(root)),
            "sha256": manifest_sha,
            "expected_sha256": manifest_entry.get("sha256"),
            "bytes": base_manifest_path.stat().st_size,
            "authority": "base_table_set_build_manifest",
        })
        base_specs = (
            ("independent_layout_base_table_objects_2026_11_27",
             "NISSAN_BASE_TABLE_OBJECTS_2026-11-27.tsv.gz", 129481),
            ("independent_layout_base_axis_links_2026_11_27",
             "NISSAN_BASE_AXIS_LINKS_2026-11-27.tsv.gz", 75110),
            ("independent_layout_base_shape_profiles_2026_11_27",
             "NISSAN_BASE_SHAPE_PROFILE_2026-11-27.tsv.gz", 48),
            ("independent_layout_base_fid_profiles_2026_11_27",
             "NISSAN_BASE_FID_FAMILY_PROFILE_2026-11-27.tsv.gz", 39),
        )
        for source_id, filename, expected_rows in base_specs:
            path = base_dir / filename
            expected = package_files.get(filename) or {}
            if not path.is_file():
                sources.append({
                    "source_id": source_id,
                    "status": "file_missing",
                    "path": str(path.relative_to(root)),
                })
                continue
            observed_sha = sha256_file(path)
            observed_bytes = path.stat().st_size
            stats = read_tsv_stats(path)
            valid = (
                manifest_valid
                and observed_sha.lower() == str(expected.get("sha256") or "").lower()
                and observed_bytes == expected.get("bytes")
                and stats["row_count"] == expected.get("data_rows", expected_rows)
                and stats["row_count"] == expected_rows
            )
            sources.append({
                "source_id": source_id,
                "status": "verified" if valid else "package_manifest_or_row_count_mismatch",
                "path": str(path.relative_to(root)),
                "sha256": observed_sha,
                "bytes": observed_bytes,
                "row_count": stats["row_count"],
                "expected_sha256": expected.get("sha256"),
                "expected_bytes": expected.get("bytes"),
                "expected_rows": expected_rows,
                "authority": "independent_layout_structural_observations",
                "denominator_is_independent": False,
                "semantic_equivalence_asserted": False,
            })
    else:
        sources.append({
            "source_id": "independent_layout_base_table_set_2026_11_27",
            "status": "package_or_manifest_missing",
            "manifest_path": str(base_manifest_path.relative_to(root)),
            "package_path": str(base_package_path.relative_to(root)),
        })

    statuses = [str(row.get("status") or "") for row in sources]
    return {
        "schema": SCHEMA,
        "read_only": True,
        "target_proof_created": False,
        "semantic_equivalence_asserted": False,
        "source_denominators_are_additive": False,
        "em43a_mirror_fixture_included": False,
        "source_count": len(sources),
        "verified_source_count": sum(status == "verified" for status in statuses),
        "unresolved_source_count": sum(status != "verified" for status in statuses),
        "sources": sources,
        "policy": {
            "deduplicate_prevalence_by": "decoded_rom_sha256",
            "do_not_count_xml_rows_as_unique_placements": True,
            "do_not_add_frozen_live_or_independent_layout_denominators": True,
            "summary_only_images_are_not_full_geometry_votes": True,
            "donor_values_never_populate_target_xml": True,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    report = build_source_audit(args.root)
    output = Path(args.out)
    if not output.is_absolute():
        output = Path(args.root).resolve() / output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "path": str(output),
        "schema": report["schema"],
        "source_count": report["source_count"],
        "verified_source_count": report["verified_source_count"],
        "unresolved_source_count": report["unresolved_source_count"],
        "statuses": {row["source_id"]: row["status"] for row in report["sources"]},
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
