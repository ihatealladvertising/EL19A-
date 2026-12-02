"""Deterministic, conservative cross-ROM calibration table candidate matching.

Consumes the existing full-geometry TSV export. It does not scan ROMs or assign
physical semantics. Candidate links remain hypotheses and preserve conflicting
representations and duplicate source rows.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import itertools
import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

SCHEMA = "nissan-calibration-table-candidate-pairs-v1"
DEFAULT_OBJECTS_SHA256 = "3ae7d3c7414b17ac43953ca7d44e0edfea32bfc8b9bc2c8f60274518c14c6623"
GEOMETRY_FIELDS = (
    "table_kind", "element_type", "element_width_bytes", "byte_order",
    "dim1", "dim2", "extent_bytes",
)
PAIR_FIELDS = [
    "pair_id", "image_a", "image_b", "rom_sha256_a", "rom_sha256_b",
    "table_observation_a", "table_observation_b", "address_a", "address_b",
    "extent_bytes_a", "extent_bytes_b", "table_kind_a", "table_kind_b",
    "element_type_a", "element_type_b", "element_width_bytes_a", "element_width_bytes_b",
    "byte_order_a", "byte_order_b", "dim1_a", "dim1_b", "dim2_a", "dim2_b",
    "axis1_storage_type_a", "axis1_storage_type_b", "axis2_storage_type_a", "axis2_storage_type_b",
    "payload_sha256_a", "payload_sha256_b", "geometry_compatible",
    "geometry_conflict_a", "geometry_conflict_b", "axis_conflict_a", "axis_conflict_b",
    "source_class_a", "source_class_b", "candidate_component_id_a", "candidate_component_id_b",
    "match_basis", "candidate_status", "confidence", "abstention_reason",
    "semantic_equivalence_asserted",
]
ROM_PAIR_FIELDS = [
    "image_a", "image_b", "exact_payload_geometry_matches",
    "exact_payload_representation_conflicts", "same_address_geometry_payload_changes",
    "candidate_pair_count", "semantic_equivalence_asserted",
]


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha256_json(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _norm(value: Any) -> str:
    return str(value or "").strip().lower()


def _geometry(row: Mapping[str, Any]) -> tuple[str, ...]:
    return tuple(_norm(row.get(field)) for field in GEOMETRY_FIELDS)


def _row_id(row: Mapping[str, Any], row_number: int) -> str:
    # Include stable source row number so byte-identical duplicate rows survive.
    return "tblobs:" + sha256_json({"row": row_number, "record": dict(row)})


def load_full_geometry_objects(
    path: str | Path,
    expected_sha256: str | None = DEFAULT_OBJECTS_SHA256,
) -> tuple[list[dict[str, str]], str]:
    path = Path(path)
    observed_hash = sha256_file(path)
    if expected_sha256 and observed_hash.lower() != expected_sha256.lower():
        raise ValueError(
            "full-geometry source hash mismatch: expected {}, observed {}".format(
                expected_sha256, observed_hash
            )
        )
    opener = gzip.open if path.suffix.lower() == ".gz" else open
    with opener(path, "rt", encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    required = {
        "image_id", "rom_sha256", "address", "extent_bytes", "table_kind",
        "element_type", "element_width_bytes", "byte_order", "dim1", "dim2",
        "payload_sha256",
    }
    missing = sorted(required - set(rows[0].keys())) if rows else sorted(required)
    if missing:
        raise ValueError("full-geometry source missing required columns: " + ", ".join(missing))
    return rows, observed_hash


def build_table_candidate_pairs(
    rows: Iterable[Mapping[str, Any]],
    image_ids: Sequence[str] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    """Build hypothesis links using exact payload or same-placement geometry.

    Exact payload matches are split into geometry-compatible and representation-
    conflict classes. Same-address/same-geometry rows with different payloads
    are weak candidates only. No candidate asserts semantic equivalence.
    """
    requested = sorted(set(str(x) for x in image_ids)) if image_ids else None
    selected = set(requested) if requested is not None else None
    materialized = [dict(row) for row in rows if not selected or str(row.get("image_id")) in selected]
    materialized.sort(key=lambda r: (
        str(r.get("image_id", "")),
        str(r.get("address", "")),
        str(r.get("extent_bytes", "")),
        _norm(r.get("table_kind")),
        _norm(r.get("element_type")),
        _norm(r.get("payload_sha256")),
    ))
    by_payload: dict[tuple[str, str], list[tuple[int, dict[str, Any]]]] = defaultdict(list)
    by_placement: dict[tuple[str, tuple[str, ...]], list[tuple[int, dict[str, Any]]]] = defaultdict(list)
    row_ids: dict[int, str] = {}
    image_hashes: dict[str, set[str]] = defaultdict(set)

    for index, row in enumerate(materialized, start=1):
        row_ids[index] = _row_id(row, index)
        image = str(row.get("image_id") or "")
        if row.get("rom_sha256"):
            image_hashes[image].add(_norm(row.get("rom_sha256")))
        payload, extent = _norm(row.get("payload_sha256")), _norm(row.get("extent_bytes"))
        if payload and extent:
            by_payload[(payload, extent)].append((index, row))
        address = _norm(row.get("address"))
        if address and extent:
            by_placement[(address, _geometry(row))].append((index, row))

    pair_records: dict[str, dict[str, Any]] = {}

    def emit(a_idx: int, a_row: Mapping[str, Any], b_idx: int, b_row: Mapping[str, Any],
             basis: str, compatible: bool, confidence: str, reason: str) -> None:
        a_image, b_image = str(a_row.get("image_id") or ""), str(b_row.get("image_id") or "")
        if not a_image or not b_image or a_image == b_image:
            return
        if a_image < b_image:
            idx_a, row_a, idx_b, row_b = a_idx, a_row, b_idx, b_row
        else:
            idx_a, row_a, idx_b, row_b = b_idx, b_row, a_idx, a_row
        id_a, id_b = row_ids[idx_a], row_ids[idx_b]
        pair_id = "calpair:" + sha256_json([id_a, id_b, basis])
        record: dict[str, Any] = {
            "pair_id": pair_id,
            "image_a": str(row_a.get("image_id")),
            "image_b": str(row_b.get("image_id")),
            "rom_sha256_a": _norm(row_a.get("rom_sha256")),
            "rom_sha256_b": _norm(row_b.get("rom_sha256")),
            "table_observation_a": id_a,
            "table_observation_b": id_b,
            "geometry_compatible": compatible,
            "payload_sha256_a": _norm(row_a.get("payload_sha256")),
            "payload_sha256_b": _norm(row_b.get("payload_sha256")),
            "match_basis": basis,
            "candidate_status": "hypothesis",
            "confidence": confidence,
            "abstention_reason": reason,
            "semantic_equivalence_asserted": False,
        }
        for suffix, source_row in (("a", row_a), ("b", row_b)):
            for field in (
                "address", "extent_bytes", "table_kind", "element_type",
                "element_width_bytes", "byte_order", "dim1", "dim2",
                "axis1_storage_type", "axis2_storage_type", "geometry_conflict",
                "axis_conflict", "source_class", "candidate_component_id",
            ):
                record[field + "_" + suffix] = str(source_row.get(field) or "")
        pair_records[pair_id] = record

    for (payload, extent), entries in sorted(by_payload.items()):
        for (a_idx, a_row), (b_idx, b_row) in itertools.combinations(entries, 2):
            if str(a_row.get("image_id")) == str(b_row.get("image_id")):
                continue
            compatible = _geometry(a_row) == _geometry(b_row)
            emit(
                a_idx, a_row, b_idx, b_row,
                "exact_payload_and_geometry" if compatible else "exact_payload_representation_conflict",
                compatible,
                "high" if compatible else "medium",
                "byte-identical payload; geometry compatibility is {}".format(
                    "consistent" if compatible else "conflicting or differently represented"
                ),
            )

    for (address, geometry), entries in sorted(by_placement.items()):
        for (a_idx, a_row), (b_idx, b_row) in itertools.combinations(entries, 2):
            if str(a_row.get("image_id")) == str(b_row.get("image_id")):
                continue
            if _norm(a_row.get("payload_sha256")) == _norm(b_row.get("payload_sha256")):
                continue
            emit(
                a_idx, a_row, b_idx, b_row,
                "same_address_same_geometry_payload_changed",
                True, "low",
                "same placement and storage geometry but payload differs; address/shape alone do not prove lineage",
            )

    pairs = sorted(pair_records.values(), key=lambda r: (
        r["image_a"], r["image_b"], r["match_basis"], r["pair_id"]
    ))
    aggregates: dict[tuple[str, str], dict[str, Any]] = {}
    for record in pairs:
        key = (record["image_a"], record["image_b"])
        summary = aggregates.setdefault(key, {
            "image_a": key[0], "image_b": key[1],
            "exact_payload_geometry_matches": 0,
            "exact_payload_representation_conflicts": 0,
            "same_address_geometry_payload_changes": 0,
            "candidate_pair_count": 0,
            "semantic_equivalence_asserted": False,
        })
        summary["candidate_pair_count"] += 1
        if record["match_basis"] == "exact_payload_and_geometry":
            summary["exact_payload_geometry_matches"] += 1
        elif record["match_basis"] == "exact_payload_representation_conflict":
            summary["exact_payload_representation_conflicts"] += 1
        else:
            summary["same_address_geometry_payload_changes"] += 1

    rom_pairs = [aggregates[key] for key in sorted(aggregates)]
    observed_images = {str(r.get("image_id") or "") for r in materialized}
    summary = {
        "schema": SCHEMA,
        "requested_image_ids": requested,
        "cohort_images_with_rows": sorted(observed_images),
        "cohort_images_without_rows": sorted(set(requested or []) - observed_images),
        "input_rows_selected": len(materialized),
        "unique_images_selected": len(observed_images),
        "images_with_multiple_rom_hashes": sorted(k for k, v in image_hashes.items() if len(v) > 1),
        "candidate_pair_rows": len(pairs),
        "rom_pairs_with_candidates": len(rom_pairs),
        "exact_payload_geometry_matches": sum(r["exact_payload_geometry_matches"] for r in rom_pairs),
        "exact_payload_representation_conflicts": sum(r["exact_payload_representation_conflicts"] for r in rom_pairs),
        "same_address_geometry_payload_changes": sum(r["same_address_geometry_payload_changes"] for r in rom_pairs),
        "semantic_equivalence_asserted": False,
        "selection": "explicit image_id cohort" if selected else "all source images",
    }
    return pairs, rom_pairs, summary


def write_tsv(path: str | Path, rows: Sequence[Mapping[str, Any]]) -> None:
    path = Path(path)
    if path.name == "table_candidate_pairs.tsv":
        fields = PAIR_FIELDS
    elif path.name == "rom_pair_candidate_summary.tsv":
        fields = ROM_PAIR_FIELDS
    else:
        fields = list(rows[0].keys()) if rows else []
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def build_from_files(
    objects_path: str | Path,
    out_dir: str | Path,
    image_ids: Sequence[str],
    expected_sha256: str | None = DEFAULT_OBJECTS_SHA256,
) -> dict[str, Any]:
    if not image_ids:
        raise ValueError("an explicit non-empty image_id cohort is required")
    rows, source_hash = load_full_geometry_objects(objects_path, expected_sha256)
    pairs, rom_pairs, summary = build_table_candidate_pairs(rows, image_ids)
    out = Path(out_dir)
    write_tsv(out / "table_candidate_pairs.tsv", pairs)
    write_tsv(out / "rom_pair_candidate_summary.tsv", rom_pairs)
    manifest = {
        **summary,
        "input": {
            "path": str(objects_path),
            "sha256": source_hash,
            "expected_sha256": expected_sha256,
            "source_schema": "nissan-rom-full-geometry-table-objects-v1",
        },
        "outputs": {
            "table_candidate_pairs.tsv": {
                "sha256": sha256_file(out / "table_candidate_pairs.tsv"),
                "rows": len(pairs),
            },
            "rom_pair_candidate_summary.tsv": {
                "sha256": sha256_file(out / "rom_pair_candidate_summary.tsv"),
                "rows": len(rom_pairs),
            },
        },
    }
    (out / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return manifest


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--objects", required=True, help="Existing full-geometry TSV or TSV.GZ")
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--cohort-json", required=True, help="JSON object with an explicit image_ids array")
    parser.add_argument("--expected-sha256", default=DEFAULT_OBJECTS_SHA256)
    args = parser.parse_args(argv)
    cohort = json.loads(Path(args.cohort_json).read_text(encoding="utf-8"))
    image_ids = cohort.get("image_ids")
    if not isinstance(image_ids, list) or not image_ids:
        parser.error("cohort JSON must contain a non-empty image_ids array")
    manifest = build_from_files(args.objects, args.out_dir, image_ids, args.expected_sha256)
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
