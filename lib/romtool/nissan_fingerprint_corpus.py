#!/usr/bin/env python3
"""Federated, provenance-preserving query layer over existing Nissan fingerprint corpora.

This module deliberately does not copy source corpora into a new data lake. It
loads the verified partitions on demand, keeps their denominators separate,
and exposes shape/fingerprint queries with ROM-SHA-deduplicated prevalence.
Donor evidence is never target proof or semantic equivalence.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable, Iterator, Mapping

SCHEMA = "nissan-federated-calibration-fingerprint-index-v4"
FAMILY_DIR = Path("EVIDENCE/NISSAN_ROM_FAMILY_INDEX")
BASE_DIR = Path("EVIDENCE/NISSAN_BASE_TABLE_SET_2026-11-27")

PARTITIONS = {
    "frozen_full_geometry": (
        FAMILY_DIR / "nissan_rom_full_geometry_table_objects_calibration_snapshot_2026-12-02.tsv.gz",
        "rom_sha256",
    ),
    "live_full_geometry": (
        FAMILY_DIR / "nissan_rom_full_geometry_table_objects.tsv.gz",
        "rom_sha256",
    ),
    "independent_layout": (
        BASE_DIR / "NISSAN_BASE_TABLE_OBJECTS_2026-11-27.tsv.gz",
        "rom_sha256",
    ),
}

CROSSWALK_PATH = FAMILY_DIR / "nissan_xml_table_payload_crosswalk.tsv.gz"


def _read_tsv(path: Path) -> Iterator[dict[str, str]]:
    """Yield TSV rows lazily so large corpus partitions are not materialized."""
    opener = gzip.open if path.suffix.lower() == ".gz" else open
    with opener(path, "rt", encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream, delimiter="\t")


def _int(value: Any) -> int | None:
    if value is None or str(value).strip() == "":
        return None
    try:
        return int(str(value).strip(), 0)
    except ValueError:
        try:
            return int(str(value).strip())
        except ValueError:
            return None


def _norm(value: Any) -> str:
    return str(value or "").strip().lower()


def _geometry_key(row: Mapping[str, Any]) -> tuple:
    """Conservative structural key; absent fields stay absent, never defaulted."""
    width = _int(row.get("element_width_bytes"))
    if width is None:
        byte_length = _int(row.get("byte_length") or row.get("extent_bytes"))
        d1, d2 = _int(row.get("dim1")), _int(row.get("dim2"))
        if byte_length is not None and d1 and d2 and byte_length % (d1 * d2) == 0:
            width = byte_length // (d1 * d2)
        else:
            width = None
    return (
        _norm(row.get("table_kind") or row.get("table_type")) or None,
        _norm(row.get("element_type")) or None,
        width,
        _norm(row.get("byte_order")) or None,
        _int(row.get("dim1")),
        _int(row.get("dim2")),
        _norm(row.get("axis1_storage_type")) or None,
        _norm(row.get("axis2_storage_type")) or None,
    )


def _row_rom_sha(row: Mapping[str, Any]) -> str:
    return _norm(row.get("rom_sha256") or row.get("decoded_rom_sha256"))


def _row_fid(row: Mapping[str, Any]) -> str:
    return str(row.get("primary_fid") or row.get("fid") or "").strip().upper()


def _profile_partition(rows: Iterable[dict[str, str]], partition: str) -> dict:
    by_key: dict[tuple, dict] = {}
    payload_entries: dict[tuple, dict] = {}
    partition_roms: set[str] = set()
    observation_count = 0
    for row in rows:
        observation_count += 1
        key = _geometry_key(row)
        item = by_key.setdefault(key, {
            "geometry_key": list(key),
            "observation_count": 0,
            "rom_shas": set(),
            "fids": set(),
            "payload_shas": set(),
            "roms_by_fid": defaultdict(set),
            "addresses_are_donor_local_only": True,
        })
        item["observation_count"] += 1
        sha = _row_rom_sha(row)
        if sha:
            item["rom_shas"].add(sha)
            partition_roms.add(sha)
        fid = _row_fid(row)
        if fid:
            item["fids"].add(fid)
            if sha:
                item["roms_by_fid"][fid].add(sha)
        payload = _norm(row.get("payload_sha256"))
        if payload:
            item["payload_shas"].add(payload)
            byte_length = _int(row.get("byte_length") or row.get("extent_bytes"))
            if byte_length is not None and byte_length > 0:
                payload_key = (payload, byte_length, key)
                payload_item = payload_entries.setdefault(payload_key, {
                    "observation_count": 0,
                    "rom_shas": set(),
                    "roms_by_fid": defaultdict(set),
                })
                payload_item["observation_count"] += 1
                if sha:
                    payload_item["rom_shas"].add(sha)
                    if fid:
                        payload_item["roms_by_fid"][fid].add(sha)
    profiles = []
    partition_rom_count = len(partition_roms)
    for key, item in sorted(by_key.items(), key=lambda pair: repr(pair[0])):
        rom_count = len(item["rom_shas"])
        profiles.append({
            "geometry_key": item["geometry_key"],
            "observation_count": item["observation_count"],
            "distinct_decoded_rom_count": rom_count,
            "distinct_fid_count": len(item["fids"]),
            "fid_rom_counts": {
                fid: len(roms) for fid, roms in sorted(item["roms_by_fid"].items())
            },
            "fid_rom_sha256_values": {
                fid: sorted(roms) for fid, roms in sorted(item["roms_by_fid"].items())
            },
            "payload_variant_count": len(item["payload_shas"]),
            "prevalence_fraction": round(rom_count / max(1, partition_rom_count), 8),
            "prevalence_basis": "distinct_decoded_rom_sha256_within_partition",
            "semantic_equivalence_asserted": False,
            "is_target_proof": False,
        })
    payload_index: dict[str, list[dict]] = defaultdict(list)
    for (payload_sha, byte_length, geometry_key), item in sorted(
        payload_entries.items(), key=lambda entry: (entry[0][0], entry[0][1], repr(entry[0][2]))
    ):
        payload_index[f"{payload_sha}:{byte_length}"].append({
            "geometry_key": list(geometry_key),
            "observation_count": item["observation_count"],
            "distinct_decoded_rom_count": len(item["rom_shas"]),
            "rom_sha256_values": sorted(item["rom_shas"]),
            "fid_rom_counts": {
                fid: len(roms) for fid, roms in sorted(item["roms_by_fid"].items())
            },
            "fid_rom_sha256_values": {
                fid: sorted(roms) for fid, roms in sorted(item["roms_by_fid"].items())
            },
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
        })
    return {
        "partition": partition,
        "observation_count": observation_count,
        "distinct_decoded_rom_count": len(partition_roms),
        "profile_count": len(profiles),
        "payload_fingerprint_key_count": len(payload_index),
        "payload_index": dict(payload_index),
        "profiles": profiles,
    }


def _crosswalk_summary(rows: Iterable[dict[str, str]]) -> dict:
    row_count = 0
    classes: dict[str, int] = defaultdict(int)
    labels: dict[tuple[str, int], dict] = {}
    docs: set[str] = set()
    xml_hashes: set[str] = set()
    for row in rows:
        row_count += 1
        classes[str(row.get("classification") or "UNCLASSIFIED")] += 1
        doc = str(row.get("xml_doc_id") or "")
        if doc:
            docs.add(doc)
        source_sha = _norm(row.get("xml_source_sha256"))
        if source_sha:
            xml_hashes.add(source_sha)
        payload = _norm(row.get("payload_sha256"))
        length = _int(row.get("byte_length"))
        name = str(row.get("table_name") or "").strip()
        if payload and length is not None and name:
            key = (payload, length)
            item = labels.setdefault(key, {
                "names": set(), "xml_doc_ids": set(), "source_hashes": set(),
                "classifications": set(), "identity_statuses": set(),
            })
            item["names"].add(name)
            classification = str(row.get("classification") or "")
            identity_status = str(row.get("identity_link_status") or "")
            if classification:
                item["classifications"].add(classification)
            if identity_status:
                item["identity_statuses"].add(identity_status)
            if doc:
                item["xml_doc_ids"].add(doc)
            if source_sha:
                item["source_hashes"].add(source_sha)
    label_lookup = {}
    for (payload, length), item in sorted(labels.items()):
        label_lookup[f"{payload}:{length}"] = {
            "payload_sha256": payload,
            "byte_length": length,
            "candidate_names": sorted(item["names"]),
            "classification_evidence": sorted(item["classifications"]),
            "identity_link_statuses": sorted(item["identity_statuses"]),
            "xml_document_count": len(item["xml_doc_ids"]),
            "xml_source_hash_count": len(item["source_hashes"]),
            "authority": "donor_xml_declaration_hypothesis",
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
        }
    return {
        "row_count": row_count,
        "classification_counts": dict(sorted(classes.items())),
        "xml_document_count": len(docs),
        "distinct_xml_source_sha256_count": len(xml_hashes),
        "payload_label_key_count": len(label_lookup),
        "payload_label_lookup": label_lookup,
        "row_count_is_not_unique_placement_count": True,
    }


def build_fingerprint_corpus_index(
    repo_root: Path | str = ".",
    *,
    require_verified_sources: bool = True,
    _source_audit: dict | None = None,
) -> dict:
    """Load existing verified partitions as a logical index; never merge denominators."""
    root = Path(repo_root).resolve()
    from tools.audit_nissan_fingerprint_sources import build_source_audit

    audit = _source_audit or build_source_audit(root)
    if require_verified_sources and audit.get("unresolved_source_count") != 0:
        unresolved = [s for s in audit.get("sources", []) if s.get("status") != "verified"]
        raise ValueError(f"Fingerprint source audit has unresolved partitions: {unresolved}")

    partitions = {}
    for name, (relative, _sha_field) in PARTITIONS.items():
        path = root / relative
        partition = _profile_partition(_read_tsv(path), name)
        if not partition["observation_count"]:
            raise ValueError(f"Fingerprint partition is empty: {relative}")
        partitions[name] = partition

    crosswalk = _crosswalk_summary(_read_tsv(root / CROSSWALK_PATH))
    return {
        "schema": SCHEMA,
        "read_only": True,
        "source_audit": {
            "schema": audit.get("schema"),
            "verified_source_count": audit.get("verified_source_count"),
            "unresolved_source_count": audit.get("unresolved_source_count"),
        },
        "source_pins": [
            {
                key: source.get(key)
                for key in ("source_id", "path", "sha256", "bytes", "row_count",
                            "unique_image_count", "manifest_sha256", "expected_sha256")
                if source.get(key) is not None
            }
            for source in audit.get("sources", [])
        ],
        "partitions": partitions,
        "xml_crosswalk": crosswalk,
        "denominator_policy": {
            "partitions_are_additive": False,
            "prevalence_is_deduplicated_by": "decoded_rom_sha256",
            "crosswalk_rows_are_not_independent_votes": True,
            "summary_only_images_are_not_full_geometry_votes": True,
            "donor_addresses_are_not_target_offsets": True,
            "donor_values_never_populate_target_xml": True,
            "em43a_mirror_fixture_included": False,
        },
    }


def query_geometry(
    index: Mapping[str, Any],
    target_geometry: Mapping[str, Any],
    *,
    max_results: int = 25,
) -> dict:
    """Query exact structural-key support independently in each corpus partition."""
    key = list(_geometry_key(target_geometry))
    matches = {}
    partition_match_counts = {}
    known_positions = [i for i, value in enumerate(key) if value is not None]
    sufficient_geometry = len(known_positions) >= 3
    for name, partition in (index.get("partitions") or {}).items():
        found = []
        unresolved_profiles = 0
        if sufficient_geometry:
            for row in partition.get("profiles", []):
                donor_key = row.get("geometry_key") or []
                common = [
                    i for i in known_positions
                    if i < len(donor_key) and donor_key[i] is not None
                ]
                if len(common) < 3:
                    unresolved_profiles += 1
                    continue
                if not all(donor_key[i] == key[i] for i in common):
                    continue
                found.append((row, common))
        found.sort(key=lambda pair: (
            -int(pair[0].get("distinct_decoded_rom_count") or 0),
            -int(pair[0].get("observation_count") or 0),
            repr(pair[0].get("geometry_key") or []),
        ))
        matches[name] = [
            {
                **row,
                "match_specificity": "complete" if len(common) == len(key) else "partial",
                "matched_geometry_fields": len(common),
                "available_geometry_fields": len(key),
            }
            for row, common in found[:max_results]
        ]
        partition_match_counts[name] = {
            "match_count_before_cap": len(found),
            "matches_returned": len(matches[name]),
            "matches_truncated": len(found) > len(matches[name]),
            "unresolved_profile_count": unresolved_profiles,
        }
    return {
        "schema": "nissan-fingerprint-geometry-query-v1",
        "target_geometry_key": key,
        "status": "AVAILABLE" if sufficient_geometry else "INSUFFICIENT_TARGET_GEOMETRY",
        "known_geometry_field_count": len(known_positions),
        "minimum_geometry_field_count": 3,
        "partition_matches": matches,
        "partition_match_counts": partition_match_counts,
        "target_proof_created": False,
        "semantic_equivalence_asserted": False,
        "address_join_performed": False,
    }


def query_payload_fingerprint(
    index: Mapping[str, Any],
    payload_sha256: str,
    byte_length: int,
    target_geometry: Mapping[str, Any],
    *,
    target_rom_sha256: str = "",
    max_results: int = 50,
) -> dict:
    """Query exact payload bytes while retaining geometry conflicts per partition."""
    payload_key = f"{_norm(payload_sha256)}:{int(byte_length)}"
    target_key = list(_geometry_key(target_geometry))
    known_positions = [i for i, value in enumerate(target_key) if value is not None]
    sufficient_geometry = len(known_positions) >= 3
    target_sha = _norm(target_rom_sha256)
    crosswalk_label = (index.get("xml_crosswalk") or {}).get("payload_label_lookup", {}).get(payload_key)
    partition_matches = {}
    partition_match_counts = {}
    for name, partition in (index.get("partitions") or {}).items():
        donors = list((partition.get("payload_index") or {}).get(payload_key, []))
        def donor_rank(donor: Mapping[str, Any]) -> tuple:
            donor_key = donor.get("geometry_key") or []
            common = [
                i for i in known_positions
                if i < len(donor_key) and donor_key[i] is not None
            ]
            compatible = (
                sufficient_geometry and len(common) >= 3
                and all(donor_key[i] == target_key[i] for i in common)
            )
            return (
                0 if compatible else 1,
                -int(donor.get("distinct_decoded_rom_count") or 0),
                repr(donor_key),
            )
        donors.sort(key=donor_rank)
        matches = []
        for donor in donors[:max_results]:
            donor_key = donor.get("geometry_key") or []
            common_positions = [
                i for i in known_positions
                if i < len(donor_key) and donor_key[i] is not None
            ]
            comparable_geometry = len(common_positions) >= 3
            compatible = (
                sufficient_geometry and comparable_geometry
                and all(donor_key[i] == target_key[i] for i in common_positions)
            )
            geometry_exact = compatible and len(common_positions) == len(target_key)
            donor_shas = donor.get("rom_sha256_values") or []
            donor_count = len(donor_shas)
            target_excluded = bool(target_sha and target_sha in donor_shas)
            fid_donor_counts = {}
            for fid, count in (donor.get("fid_rom_counts") or {}).items():
                fid_shas = (donor.get("fid_rom_sha256_values") or {}).get(fid, [])
                fid_donor_counts[fid] = max(0, int(count) - int(bool(target_sha and target_sha in fid_shas)))
            matches.append({
                "geometry_key": donor_key,
                "geometry_class": (
                    "EXACT_PAYLOAD_AND_COMPLETE_GEOMETRY"
                    if geometry_exact else
                    "EXACT_PAYLOAD_WITH_PARTIAL_GEOMETRY"
                    if compatible else
                    "EXACT_PAYLOAD_GEOMETRY_CONFLICT"
                    if sufficient_geometry and comparable_geometry else
                    "EXACT_PAYLOAD_GEOMETRY_UNRESOLVED"
                ),
                "observation_count": donor.get("observation_count"),
                "distinct_donor_rom_count": max(0, donor_count - int(target_excluded)),
                "target_sha_excluded": target_excluded,
                "fid_donor_rom_counts": fid_donor_counts,
                "is_target_proof": False,
                "semantic_equivalence_asserted": False,
            })
        partition_matches[name] = matches
        partition_match_counts[name] = {
            "match_count_before_cap": len(donors),
            "matches_returned": len(matches),
            "matches_truncated": len(donors) > len(matches),
        }
    return {
        "schema": "nissan-fingerprint-exact-payload-query-v1",
        "payload_sha256": _norm(payload_sha256),
        "byte_length": int(byte_length),
        "partition_matches": partition_matches,
        "partition_match_counts": partition_match_counts,
        "max_results_per_partition": max_results,
        "xml_label_hypothesis": crosswalk_label,
        "candidate_name_conflict": bool(
            crosswalk_label and len(crosswalk_label.get("candidate_names") or []) > 1
        ),
        "target_proof_created": False,
        "semantic_equivalence_asserted": False,
        "donor_address_join_performed": False,
    }


def discover_corpus_first_exact_payload_occurrences(
    index: Mapping[str, Any],
    rom_bytes: bytes,
    *,
    target_rom_sha256: str = "",
    target_fid: str = "",
    min_byte_length: int = 16,
    max_occurrences_per_pattern: int = 32,
    max_candidate_rows: int = 10000,
    max_geometry_variants_per_partition: int = 25,
) -> dict:
    """Find donor-indexed exact payloads anywhere in target bytes, without donor addresses.

    This is intentionally a raw candidate-discovery pass. A byte-exact occurrence
    verifies the target byte window, not the target object's semantic identity or
    geometry. Donor geometry and XML names remain separate hypotheses.
    """
    target_sha = _norm(target_rom_sha256)
    fid = str(target_fid or "").strip().upper()
    patterns: dict[int, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    partition_pattern_keys: dict[str, set[tuple[str, int]]] = defaultdict(set)

    for partition_name, partition in (index.get("partitions") or {}).items():
        for payload_key, donor_rows in (partition.get("payload_index") or {}).items():
            try:
                payload_sha, length_text = str(payload_key).rsplit(":", 1)
                byte_length = int(length_text)
            except (TypeError, ValueError):
                continue
            payload_sha = _norm(payload_sha)
            if len(payload_sha) != 64 or byte_length < min_byte_length or byte_length <= 0:
                continue
            for donor in donor_rows:
                donor_shas = {
                    _norm(value) for value in (donor.get("rom_sha256_values") or [])
                    if _norm(value)
                }
                target_sha_excluded = bool(target_sha and target_sha in donor_shas)
                donor_shas.discard(target_sha)
                if not donor_shas:
                    continue

                fid_donor_counts = {}
                for donor_fid, raw_count in (donor.get("fid_rom_counts") or {}).items():
                    fid_shas = {
                        _norm(value) for value in
                        ((donor.get("fid_rom_sha256_values") or {}).get(donor_fid) or [])
                        if _norm(value)
                    }
                    if fid_shas:
                        adjusted = len(fid_shas - ({target_sha} if target_sha else set()))
                    else:
                        adjusted = max(0, int(raw_count or 0) - int(bool(target_sha and target_sha_excluded)))
                    if adjusted:
                        fid_donor_counts[str(donor_fid).strip().upper()] = adjusted

                patterns[byte_length][payload_sha].append({
                    "source_partition": partition_name,
                    "geometry_key": donor.get("geometry_key") or [],
                    "observation_count": int(donor.get("observation_count") or 0),
                    "distinct_donor_rom_count": len(donor_shas),
                    "fid_donor_rom_counts": fid_donor_counts,
                    "target_sha_excluded": target_sha_excluded,
                })
                partition_pattern_keys[partition_name].add((payload_sha, byte_length))

    view = memoryview(rom_bytes)
    rows = []
    row_indices_by_pattern: dict[tuple[int, str], list[int]] = defaultdict(list)
    occurrence_counts: dict[tuple[int, str], int] = defaultdict(int)
    pattern_info: dict[tuple[int, str], dict] = {}
    matched_patterns = set()
    scanned_window_count = 0
    candidate_rows_truncated = False
    low_information_occurrence_count = 0
    low_information_pattern_count = 0
    candidate_occurrence_count = 0
    same_fid_candidate_count = 0

    for byte_length, lookup in sorted(patterns.items()):
        window_count = max(0, len(rom_bytes) - byte_length + 1)
        scanned_window_count += window_count
        for offset in range(window_count):
            payload_sha = hashlib.sha256(view[offset:offset + byte_length]).hexdigest()
            donor_rows = lookup.get(payload_sha)
            if not donor_rows:
                continue

            pattern_key = (byte_length, payload_sha)
            occurrence_counts[pattern_key] += 1
            matched_patterns.add(pattern_key)
            if pattern_key not in pattern_info:
                target_window = bytes(view[offset:offset + byte_length])
                distinct_values = len(set(target_window))
                by_partition: dict[str, list[dict]] = defaultdict(list)
                for donor in donor_rows:
                    by_partition[donor["source_partition"]].append({
                        "geometry_key": donor["geometry_key"],
                        "observation_count": donor["observation_count"],
                        "distinct_donor_rom_count": donor["distinct_donor_rom_count"],
                        "fid_donor_rom_counts": donor["fid_donor_rom_counts"],
                        "target_sha_excluded": donor["target_sha_excluded"],
                    })
                partition_matches = {}
                partition_match_counts = {}
                for partition_name, matches in by_partition.items():
                    matches.sort(key=lambda row: (
                        -int(row.get("distinct_donor_rom_count") or 0),
                        repr(row.get("geometry_key") or []),
                    ))
                    partition_matches[partition_name] = matches[:max_geometry_variants_per_partition]
                    partition_match_counts[partition_name] = {
                        "geometry_variant_count": len(matches),
                        "geometry_variants_returned": len(partition_matches[partition_name]),
                        "geometry_variants_truncated": len(matches) > len(partition_matches[partition_name]),
                    }
                xml_labels = (
                    (index.get("xml_crosswalk") or {}).get("payload_label_lookup") or {}
                ).get(f"{payload_sha}:{byte_length}")
                same_fid = any(
                    int(((donor.get("fid_donor_rom_counts") or {}).get(fid, 0))) > 0
                    for donor in donor_rows
                ) if fid else False
                pattern_info[pattern_key] = {
                    "distinct_target_byte_values": distinct_values,
                    # Constant and near-constant windows are low-information at every size.
                    "low_information_pattern": distinct_values < 4,
                    "source_partition_matches": partition_matches,
                    "source_partition_match_counts": partition_match_counts,
                    "xml_label_hypothesis": xml_labels,
                    "same_fid_donor_present": same_fid,
                }
                if pattern_info[pattern_key]["low_information_pattern"]:
                    low_information_pattern_count += 1

            info = pattern_info[pattern_key]
            if info["low_information_pattern"]:
                # Retain aggregate counts, but do not let repeated fill/sentinel
                # windows consume the bounded candidate ledger or starve useful
                # payloads later in the ROM.
                low_information_occurrence_count += 1
                continue
            candidate_occurrence_count += 1
            if len(row_indices_by_pattern[pattern_key]) >= max_occurrences_per_pattern:
                candidate_rows_truncated = True
                continue
            if len(rows) >= max_candidate_rows:
                candidate_rows_truncated = True
                continue

            row = {
                "candidate_id": f"corpus-exact:{payload_sha[:16]}:{offset:08X}:{byte_length}",
                "target_file_offset": offset,
                "target_file_offset_hex": f"0x{offset:06X}",
                "address_space": "file_offset",
                "byte_length": byte_length,
                "payload_sha256": payload_sha,
                "target_bytes_verified": True,
                "target_object_boundary_proven": False,
                "target_geometry_verified": False,
                "distinct_target_byte_values": info["distinct_target_byte_values"],
                "low_information_pattern": info["low_information_pattern"],
                "source_partition_matches": info["source_partition_matches"],
                "source_partition_match_counts": info["source_partition_match_counts"],
                "xml_label_hypothesis": info["xml_label_hypothesis"],
                "same_fid_donor_present": info["same_fid_donor_present"],
                "source_addresses_used": False,
                "donor_payload_values_copied": False,
                "semantic_equivalence_asserted": False,
            }
            row_indices_by_pattern[pattern_key].append(len(rows))
            rows.append(row)

    for pattern_key, indices in row_indices_by_pattern.items():
        total = occurrence_counts[pattern_key]
        truncated = total > len(indices)
        for index_in_rows in indices:
            rows[index_in_rows]["target_occurrence_count_for_payload"] = total
            rows[index_in_rows]["payload_occurrences_truncated"] = truncated

    same_fid_candidate_count = sum(bool(row["same_fid_donor_present"]) for row in rows)
    return {
        "schema": "nissan-fingerprint-corpus-first-exact-payload-discovery-v1",
        "status": "AVAILABLE",
        "target_rom_sha256": target_sha or None,
        "target_fid": fid or None,
        "minimum_payload_byte_length": min_byte_length,
        "payload_pattern_count": sum(len(values) for values in patterns.values()),
        "payload_pattern_count_by_length": {
            str(length): len(values) for length, values in sorted(patterns.items())
        },
        "source_partition_pattern_counts": {
            name: len(keys) for name, keys in sorted(partition_pattern_keys.items())
        },
        "scanned_window_count": scanned_window_count,
        "matched_payload_pattern_count": len(matched_patterns),
        "target_payload_occurrence_count": sum(occurrence_counts.values()),
        "candidate_row_count": len(rows),
        "candidate_row_limit": max_candidate_rows,
        "candidate_rows_truncated": candidate_rows_truncated,
        "patterns_with_truncated_target_occurrences": sum(
            not pattern_info[key]["low_information_pattern"]
            and occurrence_counts[key] > len(row_indices_by_pattern.get(key, []))
            for key in occurrence_counts
        ),
        "low_information_patterns_suppressed": low_information_pattern_count,
        "low_information_pattern_count": low_information_pattern_count,
        "low_information_occurrence_count": low_information_occurrence_count,
        "candidate_occurrence_count": candidate_occurrence_count,
        "same_fid_candidate_count": same_fid_candidate_count,
        "target_offsets_are_file_offsets": True,
        "donor_addresses_used": False,
        "target_bytes_verified": True,
        "target_object_boundary_proven": False,
        "target_proof_created": False,
        "semantic_equivalence_asserted": False,
        "interpretation": (
            "Exact donor payload bytes found at target file offsets. This creates raw "
            "candidate-boundary hypotheses only; geometry, axis links, functional role, "
            "and semantic identity require independent target evidence."
        ),
        "rows": rows,
    }


def reconcile_catalogue_candidates(
    index: Mapping[str, Any],
    catalogue: Mapping[str, Any],
    *,
    rom_bytes: bytes | None = None,
    max_results: int = 25,
) -> dict:
    """Reconcile every in-bounds scanner geometry variant without address joins."""
    rows = []
    for candidate in catalogue.get("candidates") or []:
        candidate_id = candidate.get("candidate_id") or candidate.get("id") or candidate.get("base_hex")
        for variant_index, variant in enumerate(candidate.get("geometry_variants") or [], start=1):
            if not variant.get("in_bounds"):
                continue
            target_geometry = {
                "table_kind": variant.get("table_kind"),
                "element_type": variant.get("element_type"),
                "element_width_bytes": variant.get("element_width_bytes"),
                "byte_order": variant.get("byte_order"),
                "dim1": variant.get("dim1"),
                "dim2": variant.get("dim2"),
                "axis1_storage_type": variant.get("axis1_storage_type"),
                "axis2_storage_type": variant.get("axis2_storage_type"),
                "byte_length": variant.get("byte_length"),
            }
            result = query_geometry(index, target_geometry, max_results=max_results)
            partition_matches = result["partition_matches"]
            matched_profiles = sum(len(matches) for matches in partition_matches.values())
            payload_query = None
            base = _int(candidate.get("base"))
            byte_length = _int(variant.get("byte_length") or variant.get("extent_bytes"))
            address_space = candidate.get("address_space")
            if (
                rom_bytes is not None
                and address_space in (None, "rom_ea", "rom_offset")
                and base is not None and byte_length is not None and byte_length > 0
                and base >= 0 and base + byte_length <= len(rom_bytes)
            ):
                target_payload = rom_bytes[base:base + byte_length]
                target_payload_sha = hashlib.sha256(target_payload).hexdigest()
                payload_query = query_payload_fingerprint(
                    index, target_payload_sha, byte_length, target_geometry,
                    target_rom_sha256=str(
                        (((catalogue.get("manifest") or {}).get("input") or {}).get("decoded_rom_sha256")) or ""
                    ),
                )
            payload_match_count = sum(
                int(counts.get("match_count_before_cap") or 0)
                for counts in (payload_query or {}).get("partition_match_counts", {}).values()
            )
            rows.append({
                "candidate_id": candidate_id,
                "geometry_variant_index": variant_index,
                "target_address_label": candidate.get("base_hex"),
                "target_geometry_key": result["target_geometry_key"],
                "status": (
                    "INSUFFICIENT_TARGET_GEOMETRY"
                    if result["status"] == "INSUFFICIENT_TARGET_GEOMETRY"
                    else "CORPUS_MATCH" if matched_profiles
                    else "INSUFFICIENT_CORPUS_GEOMETRY"
                    if sum(int(c.get("unresolved_profile_count") or 0)
                           for c in result.get("partition_match_counts", {}).values())
                    else "NOT_FOUND_IN_CORPUS"
                ),
                "partition_matches": partition_matches,
                "exact_payload_query": payload_query,
                "exact_payload_match_count": payload_match_count,
                "address_join_performed": False,
                "is_target_proof": False,
                "semantic_equivalence_asserted": False,
            })
    target_identity = catalogue.get("target_identity") or {}
    target_fid = str(target_identity.get("fid") or "").strip().upper()
    target_sha = _norm(
        (((catalogue.get("manifest") or {}).get("input") or {}).get("decoded_rom_sha256"))
    )
    expected_by_partition = {}
    for partition_name, partition in (index.get("partitions") or {}).items():
        expected = []
        for profile in partition.get("profiles", []):
            donor_count = int((profile.get("fid_rom_counts") or {}).get(target_fid, 0))
            if target_fid and donor_count:
                # The target image itself is not allowed to create its own expected prior.
                # Profile counts are SHA-deduplicated, so subtract only if target SHA is
                # represented in this exact FID/geometry bucket.
                target_is_in_bucket = bool(
                    target_sha
                    and target_fid
                    and target_sha in (profile.get("fid_rom_sha256_values") or {}).get(target_fid, [])
                )
                adjusted = donor_count - int(target_is_in_bucket)
                if adjusted > 0:
                    expected.append({
                        "geometry_key": profile.get("geometry_key"),
                        "distinct_donor_rom_count": adjusted,
                        "prevalence_basis": "exact_target_fid_distinct_rom_sha256_excluding_target_sha",
                        "semantic_equivalence_asserted": False,
                        "is_target_proof": False,
                    })
        expected.sort(key=lambda row: (repr(row["geometry_key"]), -row["distinct_donor_rom_count"]))
        expected_rows = []
        provisional_rows = []
        candidate_expected_counts: dict[tuple, int] = defaultdict(int)
        for item in expected:
            expected_key = item["geometry_key"] or []
            candidate_hits = []
            candidate_geometry_available = False
            for row in rows:
                candidate_key = row.get("target_geometry_key") or []
                known = [i for i, value in enumerate(candidate_key) if value is not None]
                common = [
                    i for i in known
                    if i < len(expected_key) and expected_key[i] is not None
                ]
                if len(common) < 3:
                    continue
                candidate_geometry_available = True
                if all(expected_key[i] == candidate_key[i] for i in common):
                    candidate_key_id = (row.get("candidate_id"), row.get("geometry_variant_index"))
                    candidate_expected_counts[candidate_key_id] += 1
                    candidate_hits.append({
                        "candidate_id": row.get("candidate_id"),
                        "geometry_variant_index": row.get("geometry_variant_index"),
                        "target_address_label": row.get("target_address_label"),
                    })
            provisional_rows.append((item, candidate_hits, candidate_geometry_available))
        for item, candidate_hits, candidate_geometry_available in provisional_rows:
            ambiguous_candidate = any(
                candidate_expected_counts.get((hit.get("candidate_id"), hit.get("geometry_variant_index")), 0) > 1
                for hit in candidate_hits
            )
            status = (
                "UNRESOLVED_TARGET_GEOMETRY" if not candidate_geometry_available
                else "NOT_OBSERVED_BY_SCANNER" if not candidate_hits
                else "FOUND_BY_SCANNER_GEOMETRY"
                if len(candidate_hits) == 1 and not ambiguous_candidate
                else "AMBIGUOUS_MULTIPLE_SCANNER_CANDIDATES"
            )
            expected_rows.append({
                **item,
                "status": status,
                "scanner_candidate_matches": candidate_hits,
            })
        expected_by_partition[partition_name] = {
            "target_fid": target_fid or None,
            "target_sha_excluded": target_sha or None,
            "expected_geometry_count": len(expected_rows),
            "found_by_scanner_count": sum(r["status"] == "FOUND_BY_SCANNER_GEOMETRY" for r in expected_rows),
            "not_observed_by_scanner_count": sum(r["status"] == "NOT_OBSERVED_BY_SCANNER" for r in expected_rows),
            "ambiguous_count": sum(r["status"] == "AMBIGUOUS_MULTIPLE_SCANNER_CANDIDATES" for r in expected_rows),
            "unresolved_target_geometry_count": sum(r["status"] == "UNRESOLVED_TARGET_GEOMETRY" for r in expected_rows),
            "rows": expected_rows,
            "interpretation": "FID-cohort expected structural geometries compared to scanner candidates; NOT_OBSERVED_BY_SCANNER is not proof of target ROM absence",
        }
    return {
        "schema": "nissan-fingerprint-catalogue-reconciliation-v1",
        "target_fid": target_fid or None,
        "candidate_geometry_count": len(rows),
        "corpus_match_count": sum(row["status"] == "CORPUS_MATCH" for row in rows),
        "not_found_in_corpus_count": sum(row["status"] == "NOT_FOUND_IN_CORPUS" for row in rows),
        "exact_payload_candidate_count": sum(row.get("exact_payload_match_count", 0) > 0 for row in rows),
        "insufficient_geometry_count": sum(row["status"] == "INSUFFICIENT_TARGET_GEOMETRY" for row in rows),
        "not_found_interpretation": "no structural-key match in the selected partitions; not proof of target absence",
        "rows": rows,
        "fid_expected_geometry_by_partition": expected_by_partition,
    }


def reconcile_target_candidates(
    index: Mapping[str, Any],
    candidates: Iterable[Mapping[str, Any]],
    *,
    max_results: int = 25,
) -> dict:
    """Expected/found structural reconciliation for scanner-supplied target candidates.

    This reports only exact geometry-key support. It does not claim that the
    corpus enumerates every target object; absent matches are NOT_FOUND_IN_CORPUS,
    not proof that a target object is missing from the ROM.
    """
    rows = []
    for candidate in candidates:
        result = query_geometry(index, candidate, max_results=max_results)
        total = sum(len(v) for v in result["partition_matches"].values())
        rows.append({
            "candidate_id": candidate.get("candidate_id") or candidate.get("id") or candidate.get("address"),
            "geometry_key": result["target_geometry_key"],
            "status": "CORPUS_MATCH" if total else "NOT_FOUND_IN_CORPUS",
            "partition_matches": result["partition_matches"],
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
            "address_join_performed": False,
        })
    return {
        "schema": "nissan-fingerprint-target-reconciliation-v1",
        "candidate_count": len(rows),
        "corpus_match_count": sum(r["status"] == "CORPUS_MATCH" for r in rows),
        "not_found_in_corpus_count": sum(r["status"] == "NOT_FOUND_IN_CORPUS" for r in rows),
        "not_found_interpretation": "no exact structural-key observation in the selected corpus partitions; not proof of target absence",
        "rows": rows,
    }

def load_or_build_fingerprint_corpus_index(
    repo_root: Path | str = ".",
    *,
    cache_path: Path | str | None = None,
) -> tuple[dict, Path, str]:
    """Load a source-pin-current cache or build it once; return index, path, action."""
    root = Path(repo_root).resolve()
    cache = Path(cache_path) if cache_path is not None else root / "out" / "nissan_fingerprint_corpus_index_v4.json.gz"
    if not cache.is_absolute():
        cache = root / cache
    from tools.audit_nissan_fingerprint_sources import build_source_audit
    audit = build_source_audit(root)
    if audit.get("unresolved_source_count") != 0:
        raise ValueError("Cannot use fingerprint corpus while source audit has unresolved partitions")
    current_pins = [
        {
            key: source.get(key)
            for key in ("source_id", "path", "sha256", "bytes", "row_count",
                        "unique_image_count", "manifest_sha256", "expected_sha256")
            if source.get(key) is not None
        }
        for source in audit.get("sources", [])
    ]
    if cache.is_file():
        try:
            with gzip.open(cache, "rt", encoding="utf-8") as stream:
                cached = json.load(stream)
            if cached.get("schema") == SCHEMA and cached.get("source_pins") == current_pins:
                return cached, cache, "CACHE_HIT"
        except (OSError, ValueError, json.JSONDecodeError):
            pass
    index = build_fingerprint_corpus_index(root, _source_audit=audit)
    cache.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(index, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\\n").encode("utf-8")
    with cache.open("wb") as stream:
        with gzip.GzipFile(filename="", mode="wb", fileobj=stream, compresslevel=6, mtime=0) as gz:
            gz.write(payload)
    return index, cache, "BUILT"
