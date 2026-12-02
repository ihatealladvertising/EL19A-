#!/usr/bin/env python3
"""Build the exact-image MR18 calibration-table cohort from canonical exports.

This is a bounded evidence adapter: it never scans ROMs, infers years from
filenames, promotes donor names, or equates table geometry with semantics.
"""
from __future__ import annotations

import argparse
import collections
import csv
import gzip
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Iterable, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib.romtool.calibration_lineage import build_table_candidate_pairs, write_tsv  # noqa: E402

SCHEMA = "nissan-mr18-table-cohort-v1"
EXPECTED_OBJECTS_SHA256 = "3ae7d3c7414b17ac43953ca7d44e0edfea32bfc8b9bc2c8f60274518c14c6623"

COHORT_INPUTS = {
    "EVIDENCE/NISSAN_ROM_FAMILY_INDEX/mr18_function_lineage_inputs.json": "bb3f2325eb26f9a41c1d482bad3b6a5ac416088b1caf72e586859b91ecacb7bb",
}

ROLE_BY_SHA = {
    "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a": "reference_target",
    "50acb08f0e913a048d96846b0a87da633e787627b33dfea29110bd8b5d1af54a": "lineage_candidate",
    "b515a81f80bb32993b3ccf7376792f612fc19fec2421ac462a3eceb89ef23606": "lineage_candidate",
    "680be19d3483c0d6b338ee7c2f7f9ee176f75469a1393721c74142ab4daa110f": "lineage_candidate",
    "28119daaca1a0641e739ed85d74eacc134988dace10bf00a09875196c9186d42": "secondary_architecture_comparison",
}
MR18_SHA = set(list(ROLE_BY_SHA)[:4])


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_tsv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def yes(value: Any) -> bool:
    return str(value or "").strip().upper() in {"YES", "TRUE", "1", "Y"}


def split_values(value: Any) -> list[str]:
    return [x.strip() for x in str(value or "").split(";") if x.strip()]


def canonical_bytes_hash(value: Any) -> str:
    data = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    return hashlib.sha256(data).hexdigest()


def table_row_metrics(rows: list[dict[str, str]]) -> dict[str, Any]:
    kind_counts = collections.Counter(r.get("table_kind", "") or "(blank)" for r in rows)
    geometry_counts = collections.Counter(
        (
            r.get("table_kind", ""),
            r.get("element_type", ""),
            r.get("element_width_bytes", ""),
            r.get("byte_order", ""),
            r.get("dim1", ""),
            r.get("dim2", ""),
            r.get("extent_bytes", ""),
        )
        for r in rows
    )
    exact_row_counts = collections.Counter(
        canonical_bytes_hash(r) for r in rows
    )
    payload_counts = collections.Counter(
        r.get("payload_sha256", "").lower() for r in rows if r.get("payload_sha256")
    )
    return {
        "row_count": len(rows),
        "table_kind_counts": dict(sorted(kind_counts.items())),
        "unique_geometry_signatures": len(geometry_counts),
        "geometry_signature_counts": [
            {"signature": list(k), "observations": v}
            for k, v in sorted(geometry_counts.items())
        ],
        "geometry_conflict_rows": sum(yes(r.get("geometry_conflict")) for r in rows),
        "axis_conflict_rows": sum(yes(r.get("axis_conflict")) for r in rows),
        "exact_duplicate_source_rows": sum(n - 1 for n in exact_row_counts.values() if n > 1),
        "payload_hashes_repeated_within_image": sum(n - 1 for n in payload_counts.values() if n > 1),
        "observations_missing_payload_hash": sum(not r.get("payload_sha256") for r in rows),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=ROOT)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    root, out = args.repo_root.resolve(), args.out_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)

    paths = {
        "image_index": root / "EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_image_index.tsv",
        "identifier_links": root / "EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_identifier_links.tsv",
        "rom_codes": root / "EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_master_rom_code_index.tsv",
        "master_groups": root / "EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_master_rom_groups.tsv",
        "vehicle_catalog": root / "EVIDENCE/NISSAN_ROM_VEHICLE_CATALOG_2026-11-27.tsv",
        "ecu_fid_catalog": root / "EVIDENCE/NISSAN_ECU_FID_CATALOG_2026-11-27.tsv",
        "full_geometry": root / "EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_full_geometry_table_objects.tsv.gz",
        "cohort_inputs": root / "EVIDENCE/NISSAN_ROM_FAMILY_INDEX/mr18_function_lineage_inputs.json",
    }
    for key, path in paths.items():
        if not path.is_file():
            raise FileNotFoundError("{} input unavailable: {}".format(key, path))

    objects_hash = sha256_file(paths["full_geometry"])
    if objects_hash != EXPECTED_OBJECTS_SHA256:
        raise ValueError("full-geometry SHA mismatch: expected {}, observed {}".format(
            EXPECTED_OBJECTS_SHA256, objects_hash
        ))
    cohort_input_hash = sha256_file(paths["cohort_inputs"])
    expected_cohort_input_hash = COHORT_INPUTS["EVIDENCE/NISSAN_ROM_FAMILY_INDEX/mr18_function_lineage_inputs.json"]
    if cohort_input_hash != expected_cohort_input_hash:
        raise ValueError("MR18 cohort-input SHA mismatch: expected {}, observed {}".format(
            expected_cohort_input_hash, cohort_input_hash
        ))
    cohort_spec = read_json(paths["cohort_inputs"])
    source_context = {
        str(row.get("expected_sha256", "")).lower(): row
        for row in cohort_spec.get("images", [])
        if row.get("expected_sha256")
    }

    image_rows = read_tsv(paths["image_index"])
    links = read_tsv(paths["identifier_links"])
    rom_codes = read_tsv(paths["rom_codes"])
    master_groups = read_tsv(paths["master_groups"])
    vehicle_rows = read_tsv(paths["vehicle_catalog"])
    ecu_rows = read_tsv(paths["ecu_fid_catalog"])
    image_by_hash: dict[str, list[dict[str, str]]] = collections.defaultdict(list)
    for row in image_rows:
        image_by_hash[row.get("decoded_rom_sha256", "").lower()].append(row)

    link_by_image: dict[str, list[dict[str, str]]] = collections.defaultdict(list)
    for row in links:
        link_by_image[row.get("image_id", "")].append(row)
    codes_by_id: dict[str, list[dict[str, str]]] = collections.defaultdict(list)
    for row in rom_codes:
        codes_by_id[row.get("ROM_ID_Normalized", "").strip().upper()].append(row)
    groups_by_id: dict[str, list[dict[str, str]]] = collections.defaultdict(list)
    for row in master_groups:
        groups_by_id[row.get("master_rom_id", "").strip().upper()].append(row)
    vehicles_by_id: dict[str, list[dict[str, str]]] = collections.defaultdict(list)
    for row in vehicle_rows:
        vehicles_by_id[row.get("MasterROM_ID", "").strip().upper()].append(row)
    ecu_by_fid: dict[str, list[dict[str, str]]] = collections.defaultdict(list)
    for row in ecu_rows:
        ecu_by_fid[row.get("FID", "").strip().upper()].append(row)

    with gzip.open(paths["full_geometry"], "rt", encoding="utf-8-sig", newline="") as stream:
        geometry_rows = list(csv.DictReader(stream, delimiter="\t"))
    geometry_by_image: dict[str, list[dict[str, str]]] = collections.defaultdict(list)
    for row in geometry_rows:
        geometry_by_image[row.get("image_id", "")].append(row)

    image_records = []
    cohort_ids = []
    for digest, role in ROLE_BY_SHA.items():
        exact_images = image_by_hash.get(digest, [])
        ctx = source_context.get(digest, {})
        rec: dict[str, Any] = {
            "role": role,
            "decoded_rom_sha256": digest,
            "documented_source_context": {
                "cohort_label": ctx.get("cohort_label", ""),
                "role_in_wo70100": ctx.get("role", ""),
                "source_path_from_pinned_function_input": ctx.get("path", ""),
                "expected_sha256": ctx.get("expected_sha256", ""),
                "basis": "WO70100 pinned image-input manifest; contextual family label, not a vehicle-catalogue join",
            },
            "source_context_engine_label": next(
                (part for part in str(ctx.get("cohort_label", "")).split("_")
                 if part.startswith("MR") and len(part) >= 5), ""
            ),
            "metadata_conflicts": [],
            "exact_image_index_matches": len(exact_images),
            "image_index_matches": [],
            "full_geometry": {"row_count": 0, "available": False},
            "catalogue_metadata": {
                "identifier_links": [],
                "exact_rom_code_rows": [],
                "master_group_rows": [],
                "vehicle_catalog_rows": [],
                "exact_fid_catalog_rows": [],
                "classification": "unresolved",
            },
            "cohort_disposition": "unresolved",
            "exclusion_reason": "",
        }
        if len(exact_images) == 1:
            image = exact_images[0]
            iid = image["image_id"]
            rec["image_index_matches"] = [image]
            rec["image_index_profile"] = {
                key: image.get(key, "") for key in (
                    "rom_size_bytes", "cpu_tags", "nissan_fid_values", "loader_values",
                    "scan_datasets", "source_count", "source_paths", "exact_catalogue_code_links",
                    "exact_fid_inventory_links", "observed_rom_codes", "master_rom_groups",
                    "master_status_values", "catalogue_vehicle_years", "profile_basis",
                    "structural_observation_count", "unique_geometry_signatures",
                    "helper_count", "call_count", "resolved_calls", "table_count",
                    "nontrivial_table_count", "candidate_component_id",
                )
            }
            table_rows = geometry_by_image.get(iid, [])
            rec["full_geometry"] = {
                **table_row_metrics(table_rows),
                "available": bool(table_rows),
                "image_index_profile_basis": image.get("profile_basis", ""),
                "image_index_structural_observation_count": image.get("structural_observation_count", ""),
                "matches_image_index_count": (
                    str(len(table_rows)) == str(image.get("structural_observation_count", ""))
                ),
            }
            rec["catalogue_metadata"]["identifier_links"] = link_by_image.get(iid, [])
            raw_fids = set(split_values(image.get("nissan_fid_values", "")))
            for row in table_rows:
                if row.get("primary_fid"):
                    raw_fids.add(row["primary_fid"].strip().upper())
            rec["catalogue_metadata"]["exact_fid_catalog_rows"] = [
                row for fid in sorted(raw_fids) for row in ecu_by_fid.get(fid, [])
            ]
            exact_code_ids = sorted({
                row.get("normalized_identifier", "").strip().upper()
                for row in link_by_image.get(iid, [])
                if row.get("identifier_namespace") == "UPREV_ROM_CODE"
                and row.get("link_status", "").startswith("EXACT")
            })
            for code in exact_code_ids:
                for code_row in codes_by_id.get(code, []):
                    rec["catalogue_metadata"]["exact_rom_code_rows"].append(code_row)
                    master_id = code_row.get("MasterROM_ID", "").strip().upper()
                    rec["catalogue_metadata"]["master_group_rows"].extend(groups_by_id.get(master_id, []))
                    rec["catalogue_metadata"]["vehicle_catalog_rows"].extend(vehicles_by_id.get(master_id, []))
            if rec["catalogue_metadata"]["exact_fid_catalog_rows"] or rec["catalogue_metadata"]["vehicle_catalog_rows"]:
                rec["catalogue_metadata"]["classification"] = "exact_catalogue_claims_present_review_required"
            elif rec["catalogue_metadata"]["identifier_links"]:
                rec["catalogue_metadata"]["classification"] = "identifier_links_present_without_exact_vehicle_join"
            else:
                rec["catalogue_metadata"]["classification"] = "no_exact_vehicle_catalogue_join"
            # Preserve exact catalogue claims, but explicitly flag conflicts with
            # the separately sourced WO70100 cohort labels. Never choose a winner.
            context_engine = rec["source_context_engine_label"]
            exact_vehicle_claims_raw = (
                rec["catalogue_metadata"]["exact_rom_code_rows"]
                + rec["catalogue_metadata"]["exact_fid_catalog_rows"]
                + rec["catalogue_metadata"]["vehicle_catalog_rows"]
            )
            exact_vehicle_claims = []
            seen_claims = set()
            for claim in exact_vehicle_claims_raw:
                claim_key = tuple(str(claim.get(key, "")) for key in (
                    "SourceLine", "SourcePath", "Model", "VehicleYear", "EngineCode", "Transmission",
                    "source_line", "source_path", "model", "vehicle_year", "engine_code", "transmission",
                ))
                if claim_key not in seen_claims:
                    seen_claims.add(claim_key)
                    exact_vehicle_claims.append(claim)
            for claim in exact_vehicle_claims:
                catalogue_engine = str(claim.get("EngineCode") or claim.get("engine_code") or "").strip()
                if context_engine and catalogue_engine and context_engine.upper() != catalogue_engine.upper():
                    rec["metadata_conflicts"].append({
                        "field": "engine_code",
                        "documented_source_context_value": context_engine,
                        "exact_catalogue_value": catalogue_engine,
                        "catalogue_model": claim.get("Model", claim.get("model", "")),
                        "catalogue_year_raw": claim.get("VehicleYear", claim.get("vehicle_year", claim.get("YearText", ""))),
                        "catalogue_transmission": claim.get("Transmission", claim.get("transmission", "")),
                        "catalogue_source_line": claim.get("SourceLine", claim.get("source_line", "")),
                        "catalogue_source_path": claim.get("SourcePath", claim.get("source_path", "")),
                        "catalogue_source_url": claim.get("SourceURL", claim.get("source_url", "")),
                        "disposition": "CONFLICT_PRESERVED_NO_WINNER",
                    })
            if digest == "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a" and rec["catalogue_metadata"]["vehicle_catalog_rows"]:
                rec["metadata_conflicts"].append({
                    "field": "model",
                    "documented_source_context_value": "VERSA / EL19A target image context",
                    "exact_catalogue_value": sorted({str(x.get("Model", "")) for x in rec["catalogue_metadata"]["vehicle_catalog_rows"]}),
                    "disposition": "CONFLICT_PRESERVED_NO_WINNER",
                    "note": "Exact EL19A ROM-code catalogue row is not target vehicle identity proof; preserve catalogue claim separately from target-grounded ROM identity.",
                })
            if role == "secondary_architecture_comparison":
                rec["cohort_disposition"] = "excluded_secondary_architecture"
                rec["exclusion_reason"] = "SH705828N / FID 0KHDCFDZ7; exact catalogue claim resolves to Tiida/MR16DDT/2013/CVT, separate from the MR18DE C11 cohort"
            elif role in {"lineage_candidate", "reference_target"}:
                if table_rows:
                    rec["cohort_disposition"] = "included_table_candidate_cohort"
                    cohort_ids.append(iid)
                else:
                    rec["cohort_disposition"] = "excluded_no_full_geometry_rows"
                    rec["exclusion_reason"] = "no row in the pinned family-index full-geometry export"
            else:
                rec["cohort_disposition"] = "excluded_by_role"
        elif len(exact_images) > 1:
            rec["cohort_disposition"] = "excluded_ambiguous_image_identity"
            rec["exclusion_reason"] = "multiple image-index rows share decoded SHA; no row was selected"
            rec["image_index_matches"] = exact_images
        else:
            rec["cohort_disposition"] = "excluded_no_exact_image_index_match"
            rec["exclusion_reason"] = "decoded SHA absent from canonical 11,294-image family index"
            if digest == "680be19d3483c0d6b338ee7c2f7f9ee176f75469a1393721c74142ab4daa110f":
                rec["exclusion_reason"] += "; earlier source map/WO70109 reports zero family-index hits for EE310"

        image_records.append(rec)

    cohort_ids = sorted(set(cohort_ids))
    # Keep Tiida outside the MR18 table-pair run; it is recorded in the cohort
    # file as a separate SH705828N/MR20-family comparison reference.
    matcher = {"executed": False, "reason": "fewer than two exact MR18 images have full-geometry rows"}
    pair_summary: dict[str, Any] = {}
    pair_rows: list[dict[str, Any]] = []
    rom_pair_rows: list[dict[str, Any]] = []
    if len(cohort_ids) >= 2:
        pair_rows, rom_pair_rows, pair_summary = build_table_candidate_pairs(geometry_rows, cohort_ids)
        matcher = {
            "executed": True,
            **pair_summary,
            "source_geometry_sha256": objects_hash,
            "cohort_image_ids": cohort_ids,
        }
        write_tsv(out / "table_candidate_pairs.tsv", pair_rows)
        write_tsv(out / "rom_pair_candidate_summary.tsv", rom_pair_rows)
        # Independent source-row verification for one emitted record of each
        # basis, retaining the exact raw source rows by address/extent/payload.
        source_lookup = collections.defaultdict(list)
        for row in geometry_rows:
            source_lookup[(row.get("image_id"), row.get("address"), row.get("extent_bytes"), row.get("payload_sha256", "").lower())].append(row)
        samples = []
        sampled = set()
        for record in pair_rows:
            basis = record["match_basis"]
            if basis in sampled:
                continue
            a_key = (record["image_a"], record["address_a"], record["extent_bytes_a"], record["payload_sha256_a"])
            b_key = (record["image_b"], record["address_b"], record["extent_bytes_b"], record["payload_sha256_b"])
            a_matches = source_lookup.get(a_key, [])
            b_matches = source_lookup.get(b_key, [])
            samples.append({
                "match_basis": basis,
                "pair_id": record["pair_id"],
                "image_a_source_row_matches": len(a_matches),
                "image_b_source_row_matches": len(b_matches),
                "both_source_rows_verified": bool(a_matches and b_matches),
                "semantic_equivalence_asserted": False,
            })
            sampled.add(basis)
        matcher["source_row_sample_checks"] = samples
        matcher["sample_check_basis_count"] = len(samples)

        # Flat/uniform payloads often recur across unrelated calibration
        # observations. Detect exact SHA-256 matches against byte-repeated
        # payloads for each observed extent; retain them but report separately.
        extents = sorted({
            int(row["extent_bytes_a"])
            for row in pair_rows
            if str(row.get("extent_bytes_a", "")).isdigit() and int(row["extent_bytes_a"]) > 0
        })
        constant_payload_by_hash: dict[tuple[str, str], int] = {}
        for extent in extents:
            for byte_value in range(256):
                digest = hashlib.sha256(bytes([byte_value]) * extent).hexdigest()
                constant_payload_by_hash[(digest, str(extent))] = byte_value
        quality_by_basis: dict[str, dict[str, Any]] = {}
        for record in pair_rows:
            basis = record["match_basis"]
            stats = quality_by_basis.setdefault(basis, {
                "candidate_pair_rows": 0,
                "uniform_constant_byte_payload_pair_rows": 0,
                "nonuniform_payload_pair_rows": 0,
                "unique_payload_extent_keys": set(),
                "uniform_payload_extent_keys": set(),
                "uniform_byte_value_counts": collections.Counter(),
            })
            stats["candidate_pair_rows"] += 1
            payload_key_a = (record["payload_sha256_a"], str(record["extent_bytes_a"]))
            payload_key_b = (record["payload_sha256_b"], str(record["extent_bytes_b"]))
            stats["unique_payload_extent_keys"].add(payload_key_a)
            stats["unique_payload_extent_keys"].add(payload_key_b)
            uniform_a = payload_key_a in constant_payload_by_hash
            uniform_b = payload_key_b in constant_payload_by_hash
            if uniform_a:
                stats["uniform_payload_extent_keys"].add(payload_key_a)
                stats["uniform_byte_value_counts"][str(constant_payload_by_hash[payload_key_a])] += 1
            if uniform_b:
                stats["uniform_payload_extent_keys"].add(payload_key_b)
                stats["uniform_byte_value_counts"][str(constant_payload_by_hash[payload_key_b])] += 1
            if uniform_a and uniform_b:
                stats["uniform_constant_byte_payload_pair_rows"] += 1
            else:
                stats["nonuniform_payload_pair_rows"] += 1
        matcher["payload_information_audit"] = {}
        for basis, stats in sorted(quality_by_basis.items()):
            matcher["payload_information_audit"][basis] = {
                "candidate_pair_rows": stats["candidate_pair_rows"],
                "uniform_constant_byte_payload_pair_rows": stats["uniform_constant_byte_payload_pair_rows"],
                "nonuniform_payload_pair_rows": stats["nonuniform_payload_pair_rows"],
                "unique_payload_extent_keys": len(stats["unique_payload_extent_keys"]),
                "uniform_payload_extent_keys": len(stats["uniform_payload_extent_keys"]),
                "uniform_byte_value_endpoint_counts": dict(sorted(stats["uniform_byte_value_counts"].items())),
                "note": "Uniformity is identified by exact SHA-256 equality with byte-repeated payloads of the recorded extent; these rows are retained, not treated as strong calibration correspondences.",
            }

        # Enrich the sample checks with full row-field equality, not only the
        # image/address/extent/payload lookup key.
        for sample in matcher["source_row_sample_checks"]:
            record = next(row for row in pair_rows if row["pair_id"] == sample["pair_id"])
            fields = (
                ("image_id", "image_a"), ("address", "address_a"),
                ("extent_bytes", "extent_bytes_a"), ("table_kind", "table_kind_a"),
                ("element_type", "element_type_a"), ("element_width_bytes", "element_width_bytes_a"),
                ("byte_order", "byte_order_a"), ("dim1", "dim1_a"), ("dim2", "dim2_a"),
                ("axis1_storage_type", "axis1_storage_type_a"), ("axis2_storage_type", "axis2_storage_type_a"),
                ("payload_sha256", "payload_sha256_a"), ("geometry_conflict", "geometry_conflict_a"),
                ("axis_conflict", "axis_conflict_a"), ("source_class", "source_class_a"),
                ("candidate_component_id", "candidate_component_id_a"),
            )
            source_a = source_lookup.get((record["image_a"], record["address_a"], record["extent_bytes_a"], record["payload_sha256_a"]), [])
            source_b = source_lookup.get((record["image_b"], record["address_b"], record["extent_bytes_b"], record["payload_sha256_b"]), [])
            def matches_fields(source_row: dict[str, str], suffix: str) -> bool:
                return all(
                    str(source_row.get(field) or "") == str(record.get(out_field.replace("_a", "_" + suffix)) or "")
                    for field, out_field in fields
                )
            sample["full_source_fields_verified"] = bool(
                len(source_a) == 1 and len(source_b) == 1
                and matches_fields(source_a[0], "a") and matches_fields(source_b[0], "b")
            )
        matcher["outputs"] = {
            "table_candidate_pairs.tsv": {
                "sha256": sha256_file(out / "table_candidate_pairs.tsv"),
                "rows": len(pair_rows),
            },
            "rom_pair_candidate_summary.tsv": {
                "sha256": sha256_file(out / "rom_pair_candidate_summary.tsv"),
                "rows": len(rom_pair_rows),
            },
        }
    else:
        matcher["eligible_mr18_image_count"] = len(cohort_ids)
        matcher["eligible_image_ids"] = cohort_ids

    source_pins = {}
    for name, path in paths.items():
        source_pins[name] = {"path": str(path.relative_to(root)), "bytes": path.stat().st_size, "sha256": sha256_file(path)}
    result = {
        "schema": SCHEMA,
        "source_pins": source_pins,
        "expected_full_geometry_sha256": EXPECTED_OBJECTS_SHA256,
        "image_index_rows": len(image_rows),
        "identifier_link_rows": len(links),
        "rom_code_rows": len(rom_codes),
        "master_group_rows": len(master_groups),
        "vehicle_catalog_rows": len(vehicle_rows),
        "ecu_fid_catalog_rows": len(ecu_rows),
        "full_geometry_rows": len(geometry_rows),
        "full_geometry_unique_images": len({r.get("image_id") for r in geometry_rows}),
        "images": image_records,
        "mr18_candidate_image_ids": cohort_ids,
        "matcher": matcher,
        "interpretation_limits": [
            "Decoded SHA-256 is the image identity; image_id is accepted only after exact hash join.",
            "A FULL_GEOMETRY image-index profile is not assumed to imply rows in the separate 155,276-row family export; row presence was counted directly.",
            "MasterROM_ID, ROM-code and part-number joins are catalogue identity context, not calibration or engine equivalence proof.",
            "The EL19A exact filename-token ROM-code join is preserved as an attributed catalogue claim; its Sentra/MR20DE fields conflict with the independently pinned EL19A/MR18DE target identity and must not be used as target application metadata.",
            "Raw/model/year/transmission labels from the WO70100 cohort input are retained as source context, not substituted for exact vehicle-catalogue joins.",
            "No year, model, engine or transmission was inferred from ROM filenames or code chronology.",
            "Exact payload and same-address/geometry comparisons are hypotheses, never semantic equivalence claims.",
        ],
    }
    (out / "MR18_TABLE_COHORT_2026-12-02.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (out / "run_summary.json").write_text(
        json.dumps({
            "schema": SCHEMA,
            "eligible_mr18_image_count": len(cohort_ids),
            "cohort_image_ids": cohort_ids,
            "matcher": matcher,
            "cohort_json_sha256": sha256_file(out / "MR18_TABLE_COHORT_2026-12-02.json"),
        }, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "eligible_mr18_image_count": len(cohort_ids),
        "cohort_image_ids": cohort_ids,
        "matcher": matcher,
        "output_dir": str(out),
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
