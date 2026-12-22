#!/usr/bin/env python3
"""Build a thin, deterministic, provenance-preserving NCFC row index.

The index stores source-row references and structural/identity metadata only.
It never copies ROM cell bytes or promotes donor labels to target proof.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import os
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any, Iterator

SCHEMA = "nissan-calibration-fingerprint-index-v1"
RECORD_SCHEMA = "nissan-calibration-fingerprint-record-v1"


TEXT_FILE_SUFFIXES = {".json", ".jsonl", ".md", ".tsv", ".csv", ".txt"}


def _canonical_file_bytes(path: Path) -> bytes:
    """Return repository-canonical bytes, normalising CRLF text in memory only."""
    data = path.read_bytes()
    if path.suffix.lower() in TEXT_FILE_SUFFIXES:
        return data.replace(b"\r\n", b"\n")
    return data


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _git_blob_sha1_bytes(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()


def file_pin(path: Path) -> tuple[int, str, str]:
    """Return canonical (byte size, SHA-256, Git blob SHA-1) for a pinned file."""
    data = _canonical_file_bytes(path)
    return len(data), _sha256_bytes(data), _git_blob_sha1_bytes(data)


def sha256_file(path: Path) -> str:
    return _sha256_bytes(_canonical_file_bytes(path))


def git_blob_sha1(path: Path) -> str:
    return _git_blob_sha1_bytes(_canonical_file_bytes(path))


def read_tsv_rows(path: Path) -> Iterator[tuple[int, dict[str, str]]]:
    opener = gzip.open if path.suffix.lower() == ".gz" else open
    with opener(path, "rt", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        if not reader.fieldnames:
            raise ValueError(f"TSV has no header: {path}")
        for row_number, row in enumerate(reader, start=1):
            yield row_number, {str(k): (v if v is not None else "") for k, v in row.items()}


def _first(row: dict[str, str], *keys: str) -> str | None:
    for key in keys:
        value = row.get(key, "").strip()
        if value:
            return value
    return None


def _integer(value: str | None) -> int | None:
    if not value:
        return None
    try:
        return int(value, 0)
    except ValueError:
        try:
            return int(value, 10)
        except ValueError:
            return None


def _canonical_hash(value: Any) -> str | None:
    if value in (None, "", {}, []):
        return None
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _normalise_record(source: dict[str, Any], row_number: int, row: dict[str, str]) -> dict[str, Any]:
    partition_id = source["partition_id"]
    source_sha = source["sha256"]
    record_type = source["record_type"]

    rom_sha = _first(row, "rom_sha256", "linked_decoded_rom_sha256", "source_rom_sha256", "c12w_rom_sha256")
    counterpart_sha = _first(row, "counterpart_decoded_rom_sha256", "juke_s19_rom_sha256")
    image_id = _first(row, "image_id", "counterpart_image_id")
    address_raw = _first(row, "address", "storageaddress_hex", "counterpart_address_hex", "table_address", "table_addr", "base_hex")
    address_int = _integer(address_raw)
    address = f"0x{address_int:X}" if address_int is not None else address_raw
    end_raw = _first(row, "end_exclusive", "table_end_exclusive")
    end_int = _integer(end_raw)
    end_exclusive = f"0x{end_int:X}" if end_int is not None else end_raw
    extent = _integer(_first(row, "extent_bytes", "byte_length", "bytes", "extent"))

    geometry = {
        "table_kind": _first(row, "table_kind", "kind", "helper_kind", "caller_kind"),
        "xml_table_type": _first(row, "table_type") if record_type == "xml_table_declaration" else None,
        "element_type": _first(row, "element_type", "elem_type", "caller_elem_type"),
        "element_width_bytes": _integer(_first(row, "element_width_bytes", "element_width", "width")),
        "byte_order": _first(row, "byte_order", "endian"),
        "dim1": _integer(_first(row, "dim1", "sizex", "caller_dim1")),
        "dim2": _integer(_first(row, "dim2", "sizey", "caller_dim2")),
        "axis1_storage_type": _first(row, "axis1_storage_type", "axis1_type"),
        "axis2_storage_type": _first(row, "axis2_storage_type", "axis2_type"),
        "axis_storage_signature": _first(row, "axis_storage_signature"),
    }
    geometry = {key: value for key, value in geometry.items() if value not in (None, "")}

    axis = {
        "axis1_addresses": _first(row, "axis1_addresses", "axis1s"),
        "axis2_addresses": _first(row, "axis2_addresses", "axis2s"),
        "axis_role": _first(row, "axis_role"),
        "axis_address": _first(row, "axis_address"),
        "axis_storage_type": _first(row, "axis_storage_type"),
        "axis_payload_sha256": _first(row, "axis_payload_sha256"),
        "axis_details_json": _first(row, "axis_details_json"),
        "axis_signature_sha256": _first(row, "axis_signature_sha256"),
        "axis_value_kind": _first(row, "axis_value_kind"),
        "axis_value_count": _integer(_first(row, "axis_value_count", "value_count")),
        "axis_values_raw_json": _first(row, "values_raw_json", "axis_values_raw_json"),
        "axis_values_normalized_json": _first(row, "values_normalized_json", "axis_values_normalized_json"),
        "axis_name": _first(row, "axis_name"),
        "axis_scaling": _first(row, "axis_scaling"),
        "axis_storageaddress": _first(row, "axis_storageaddress"),
        "axis_storagetype": _first(row, "axis_storagetype"),
    }
    axis = {key: value for key, value in axis.items() if value not in (None, "")}

    payload_sha = _first(row, "payload_sha256", "bin_payload_sha256", "c12w_payload_sha256")
    payloads = {
        "source_payload_sha256": _first(row, "payload_sha256", "bin_payload_sha256", "c12w_payload_sha256"),
        "counterpart_payload_sha256": _first(row, "counterpart_payload_sha256", "juke_s19_payload_sha256"),
        "xml_payload_sha256": _first(row, "payload_sha256") if record_type == "xml_table_declaration" else None,
    }
    payloads = {key: value.lower() if value else None for key, value in payloads.items()}
    join_class = _first(row, "classification", "comparison_class", "link_status")
    evidence_class = _first(row, "evidence_class", "evidence_tier", "source_class", "record_class") or source.get("evidence_class")
    source_path = _first(row, "source_paths", "source_file", "xml_source_path", "source_path", "xml_archive_member")
    source_doc = _first(row, "xml_doc_id", "document_id")
    label = _first(row, "table_name", "table_label", "name", "donor_family_label")

    fingerprints = {
        "geometry_sha256": _canonical_hash(geometry),
        "payload_geometry_sha256": _canonical_hash({"payload_sha256": payload_sha, "geometry": geometry}) if payload_sha and geometry else None,
        "axis_metadata_sha256": _canonical_hash(axis),
        "axis_vector_sha256": _first(row, "axis_signature_sha256"),
        "counterpart_payload_geometry_sha256": _canonical_hash({"payload_sha256": payloads["counterpart_payload_sha256"], "geometry": geometry}) if payloads["counterpart_payload_sha256"] and geometry else None,
        "value_pattern_sha256": None,
    }
    return {
        "schema": RECORD_SCHEMA,
        "record_id": f"{partition_id}:{source_sha}:{row_number}",
        "partition_id": partition_id,
        "record_type": record_type,
        "source": {
            "path": source["path"],
            "sha256": source_sha,
            "row_number": row_number,
            "row_ref": f"{source['path']}#data-row={row_number}",
        },
        "identity": {
            "decoded_rom_sha256": rom_sha.lower() if rom_sha else None,
            "counterpart_decoded_rom_sha256": counterpart_sha.lower() if counterpart_sha else None,
            "image_id": image_id,
            "source_document_id": source_doc,
            "fid": _first(row, "primary_fid", "linked_fid", "counterpart_fid"),
            "processor": _first(row, "cpu", "processor_profile"),
        },
        "placement": {
            "address": address,
            "end_exclusive": end_exclusive,
            "extent_bytes": extent,
            "source_path": source_path,
            "counterpart_address": _first(row, "counterpart_address_hex"),
            "counterpart_extent_bytes": _integer(_first(row, "counterpart_byte_length")),
        },
        "geometry": geometry,
        "axis": axis,
        "payload_sha256": payload_sha.lower() if payload_sha else None,
        "payloads": payloads,
        "fingerprints": fingerprints,
        "join_class": join_class,
        "identity_link_status": _first(row, "identity_link_status"),
        "identity_match_basis": _first(row, "identity_match_basis"),
        "evidence_class": evidence_class,
        "donor_label": label,
        "donor_metadata_only": partition_id == "xml_payload_crosswalk" or partition_id.startswith("template_library_"),
        "target_proof": False,
    }


def build_index(registry_path: Path, root: Path, output_dir: Path) -> dict[str, Any]:
    registry_bytes = _canonical_file_bytes(registry_path)
    registry_sha = _sha256_bytes(registry_bytes)
    registry = json.loads(registry_bytes.decode("utf-8"))
    if registry.get("schema") != "nissan-calibration-fingerprint-source-registry-v1":
        raise ValueError("unsupported NCFC source registry schema")

    for metadata in registry.get("metadata_sources", []):
        metadata_path = (root / metadata["path"]).resolve()
        if not metadata_path.is_file():
            raise FileNotFoundError(f"missing metadata source {metadata['source_id']}: {metadata_path}")
        actual_bytes, actual_sha, actual_blob = file_pin(metadata_path)
        if metadata.get("bytes") is not None and actual_bytes != metadata["bytes"]:
            raise ValueError(f"metadata byte-size mismatch for {metadata['source_id']}: {actual_bytes}/{metadata['bytes']}")
        if metadata.get("sha256") and actual_sha != metadata["sha256"]:
            raise ValueError(f"metadata SHA-256 mismatch for {metadata['source_id']}: {actual_sha}/{metadata['sha256']}")
        if metadata.get("git_blob_sha1") and actual_blob != metadata["git_blob_sha1"]:
            raise ValueError(f"metadata Git blob SHA-1 mismatch for {metadata['source_id']}: {actual_blob}/{metadata['git_blob_sha1']}")
        if metadata.get("rows") is not None:
            if metadata_path.suffix.lower() == ".jsonl":
                with metadata_path.open("rb") as handle:
                    metadata_rows = sum(1 for _ in handle)
            else:
                metadata_rows = sum(1 for _ in read_tsv_rows(metadata_path))
            if metadata_rows != metadata["rows"]:
                raise ValueError(f"metadata row count mismatch for {metadata['source_id']}: {metadata_rows}/{metadata['rows']}")

    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "nissan_calibration_fingerprint_index_v1.jsonl.gz"
    partition_summaries: list[dict[str, Any]] = []
    total_rows = 0

    fd, temp_name = tempfile.mkstemp(prefix="ncfc-", suffix=".gz", dir=str(output_dir))
    os.close(fd)
    temp_path = Path(temp_name)
    try:
        with temp_path.open("wb") as raw_out:
            with gzip.GzipFile(filename="", fileobj=raw_out, mode="wb", mtime=0, compresslevel=6) as gz_out:
                for source in registry["sources"]:
                    path = (root / source["path"]).resolve()
                    if not path.is_file():
                        raise FileNotFoundError(f"missing source {source['partition_id']}: {path}")
                    actual_bytes, actual_sha, _ = file_pin(path)
                    if actual_bytes != source["bytes"] or actual_sha != source["sha256"]:
                        raise ValueError(
                            f"source pin mismatch for {source['partition_id']}: "
                            f"bytes {actual_bytes}/{source['bytes']} sha256 {actual_sha}/{source['sha256']}"
                        )

                    row_count = 0
                    image_hashes: set[str] = set()
                    document_ids: set[str] = set()
                    join_counts: Counter[str] = Counter()
                    for row_number, row in read_tsv_rows(path):
                        source_target_proof = row.get("is_target_proof", "").strip().lower()
                        if source_target_proof not in ("", "false", "0", "no"):
                            raise ValueError(f"source row claims target proof in {source['partition_id']} row {row_number}")
                        record = _normalise_record(source, row_number, row)
                        gz_out.write((json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode("utf-8"))
                        row_count += 1
                        rom_sha = record["identity"]["decoded_rom_sha256"]
                        counterpart_sha = record["identity"]["counterpart_decoded_rom_sha256"]
                        if rom_sha:
                            image_hashes.add(rom_sha)
                        if counterpart_sha:
                            image_hashes.add(counterpart_sha)
                        doc_id = record["identity"]["source_document_id"]
                        if doc_id:
                            document_ids.add(doc_id)
                        if record["join_class"]:
                            join_counts[record["join_class"]] += 1
                    expected_rows = source.get("rows")
                    if expected_rows is not None and row_count != expected_rows:
                        raise ValueError(f"row count mismatch for {source['partition_id']}: {row_count}/{expected_rows}")
                    expected_images = source.get("unique_images")
                    if expected_images is not None and len(image_hashes) != expected_images:
                        raise ValueError(f"image count mismatch for {source['partition_id']}: {len(image_hashes)}/{expected_images}")
                    expected_join_counts = source.get("classification_counts")
                    if expected_join_counts is not None and dict(join_counts) != expected_join_counts:
                        raise ValueError(f"join-class count mismatch for {source['partition_id']}: {dict(join_counts)}")
                    expected_docs = source.get("unique_docs_with_rows")
                    if expected_docs is not None and len(document_ids) != expected_docs:
                        raise ValueError(f"document count mismatch for {source['partition_id']}: {len(document_ids)}/{expected_docs}")
                    total_rows += row_count
                    partition_summaries.append({
                        "partition_id": source["partition_id"],
                        "record_type": source["record_type"],
                        "source_path": source["path"],
                        "source_sha256": source["sha256"],
                        "rows": row_count,
                        "unique_decoded_roms_in_rows": len(image_hashes),
                        "unique_documents_with_rows": len(document_ids),
                        "join_class_counts": dict(sorted(join_counts.items())),
                    })
        if registry.get("expected_total_rows") is not None and total_rows != registry["expected_total_rows"]:
            raise ValueError(f"total row count mismatch: {total_rows}/{registry['expected_total_rows']}")
        temp_path.replace(output_path)
    except Exception:
        temp_path.unlink(missing_ok=True)
        raise

    manifest = {
        "schema": SCHEMA,
        "source_registry_path": str(registry_path.relative_to(root)) if registry_path.is_relative_to(root) else str(registry_path),
        "source_registry_sha256": registry_sha,
        "source_snapshot": registry.get("source_snapshot", {}),
        "validation_controls": registry.get("validation_controls", []),
        "target_proof_policy": "false_for_all_records",
        "cell_value_policy": "no ROM cell bytes or donor table-cell vectors are copied; static axis vectors remain explicitly axis metadata; target values must be read from the target ROM",
        "denominator_policy": "source partitions remain separate; never sum image counts across partitions; deduplicate prevalence by decoded ROM SHA-256 within a compatible cohort",
        "total_records": total_rows,
        "metadata_sources_verified": [item["source_id"] for item in registry.get("metadata_sources", [])],
        "partitions": partition_summaries,
        "output": {
            "path": output_path.name,
            "bytes": output_path.stat().st_size,
            "sha256": sha256_file(output_path),
            "format": "deterministic gzip JSONL; mtime=0; stable source and row order",
        },
    }
    manifest_path = output_dir / "nissan_calibration_fingerprint_index_v1.manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return {"manifest": manifest, "manifest_path": manifest_path, "index_path": output_path}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--registry", type=Path, default=Path("EVIDENCE/NISSAN_CALIBRATION_FINGERPRINT_CORPUS_V1/source_registry.json"))
    parser.add_argument("--out-dir", type=Path, default=Path("out/wo90351_ncfc_v1"))
    args = parser.parse_args()
    root = args.root.resolve()
    registry = args.registry if args.registry.is_absolute() else root / args.registry
    output_dir = args.out_dir if args.out_dir.is_absolute() else root / args.out_dir
    result = build_index(registry, root, output_dir)
    print(json.dumps({
        "manifest_path": str(result["manifest_path"]),
        "index_path": str(result["index_path"]),
        "records": result["manifest"]["total_records"],
        "index_sha256": result["manifest"]["output"]["sha256"],
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
