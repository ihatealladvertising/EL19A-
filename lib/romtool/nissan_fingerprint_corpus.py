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


def query_ncfc_candidate_support(
    index: Mapping[str, Any],
    payload_sha256: str,
    byte_length: int,
    target_geometry: Mapping[str, Any],
    *,
    target_rom_sha256: str = "",
    max_geometry_results: int = 12,
    max_payload_results: int = 12,
) -> dict:
    """Join bounded target-candidate value matches to federated NCFC evidence.

    Geometry prevalence remains partition-local. XML labels are surfaced only
    for exact target payload SHA-256 + byte-length matches; a near-shape match
    never inherits a donor XML name. No donor address is used as a target
    placement and this query does not scan the target ROM.
    """
    geometry = query_geometry(
        index, target_geometry, max_results=max_geometry_results
    )
    exact_payload = query_payload_fingerprint(
        index,
        payload_sha256,
        byte_length,
        target_geometry,
        target_rom_sha256=target_rom_sha256,
        max_results=max_payload_results,
    )
    return {
        "schema": "nissan-ncfc-candidate-near-match-support-v1",
        "query_scope": (
            "one bounded scanner candidate geometry and its freshly decoded "
            "target payload; no whole-ROM near-match sweep"
        ),
        "geometry_support": geometry,
        "exact_payload_support": exact_payload,
        "xml_label_authority": (
            "exact payload SHA-256 and byte length only; near-shape donor "
            "names are not crosswalk labels"
        ),
        "partition_denominators_remain_separate": True,
        "donor_addresses_used_as_target_offsets": False,
        "target_values_copied_from_donor": False,
        "target_object_boundary_proven": False,
        "semantic_equivalence_asserted": False,
        "target_proof_created": False,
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


def reconcile_compatible_cohort_expected_geometry(
    index: Mapping[str, Any],
    catalogue: Mapping[str, Any],
    candidate_rows: Iterable[Mapping[str, Any]],
    cohort_manifest: Mapping[str, Any] | None,
    *,
    target_rom_sha256: str,
    cohort_manifest_source_info: Mapping[str, Any] | None = None,
    minimum_comparable_fields: int = 3,
) -> dict:
    """Compare a pinned application cohort with scanner geometries, not addresses.

    Only the exact full-geometry source partition pinned by the cohort manifest
    is accepted. Comparator images are selected by exact decoded SHA-256,
    processor profile and the manifest's explicit included disposition.
    Target SHA is excluded from donor prevalence. This is structural coverage
    evidence only: repeated candidate shapes remain multiple possible locations.
    """
    source_info = dict(cohort_manifest_source_info or {})
    target_sha = _norm(target_rom_sha256)
    if cohort_manifest is None:
        return {
            "schema": "nissan-compatible-cohort-expected-geometry-v1",
            "status": "COHORT_MANIFEST_UNAVAILABLE",
            "target_rom_sha256": target_sha,
            "cohort_manifest_source_info": source_info,
            "target_proof_created": False,
            "semantic_equivalence_asserted": False,
            "address_join_performed": False,
        }
    if source_info and source_info.get("pin_status") != "VERIFIED":
        return {
            "schema": "nissan-compatible-cohort-expected-geometry-v1",
            "status": "COHORT_MANIFEST_PIN_MISMATCH_OR_MISSING",
            "target_rom_sha256": target_sha,
            "cohort_manifest_source_info": source_info,
            "target_proof_created": False,
            "semantic_equivalence_asserted": False,
            "address_join_performed": False,
        }
    if cohort_manifest.get("schema") != "nissan-mr18-table-cohort-report-v1":
        return {
            "schema": "nissan-compatible-cohort-expected-geometry-v1",
            "status": "UNSUPPORTED_COHORT_MANIFEST_SCHEMA",
            "cohort_manifest_schema": cohort_manifest.get("schema"),
            "target_rom_sha256": target_sha,
            "cohort_manifest_source_info": source_info,
            "target_proof_created": False,
            "semantic_equivalence_asserted": False,
            "address_join_performed": False,
        }

    manifest_source_sha = _norm(
        (((cohort_manifest.get("source_pins") or {}).get("full_geometry_objects") or {}).get("sha256"))
    )
    frozen_pin = next((
        row for row in (index.get("source_pins") or [])
        if row.get("source_id") == "frozen_full_geometry_calibration_snapshot_2026_12_02"
    ), None)
    index_source_sha = _norm((frozen_pin or {}).get("sha256"))
    expected_source_sha = _norm((frozen_pin or {}).get("expected_sha256"))
    if (
        not manifest_source_sha
        or manifest_source_sha != index_source_sha
        or manifest_source_sha != expected_source_sha
    ):
        return {
            "schema": "nissan-compatible-cohort-expected-geometry-v1",
            "status": "COHORT_SOURCE_PARTITION_PIN_MISMATCH",
            "target_rom_sha256": target_sha,
            "cohort_manifest_source_info": source_info,
            "cohort_manifest_full_geometry_sha256": manifest_source_sha or None,
            "index_frozen_full_geometry_sha256": index_source_sha or None,
            "index_expected_frozen_full_geometry_sha256": expected_source_sha or None,
            "target_proof_created": False,
            "semantic_equivalence_asserted": False,
            "address_join_performed": False,
        }

    target_identity = catalogue.get("target_identity") or {}
    catalogue_sha = _norm(
        target_identity.get("decoded_rom_sha256")
        or (((catalogue.get("manifest") or {}).get("input") or {}).get("decoded_rom_sha256"))
    )
    if not target_sha or catalogue_sha != target_sha:
        return {
            "schema": "nissan-compatible-cohort-expected-geometry-v1",
            "status": "TARGET_ROM_IDENTITY_MISMATCH",
            "target_rom_sha256": target_sha,
            "cohort_manifest_source_info": source_info,
            "catalogue_target_rom_sha256": catalogue_sha or None,
            "target_proof_created": False,
            "semantic_equivalence_asserted": False,
            "address_join_performed": False,
        }

    members = [
        dict(row) for row in (cohort_manifest.get("cohort") or [])
        if str(row.get("disposition") or "").strip().lower() == "included"
    ]
    target_members = [
        row for row in members
        if _norm(row.get("decoded_rom_sha256")) == target_sha
        and str(row.get("role") or "").strip().lower() == "reference_target"
    ]
    if len(target_members) != 1:
        return {
            "schema": "nissan-compatible-cohort-expected-geometry-v1",
            "status": "COHORT_TARGET_MEMBER_NOT_UNIQUE",
            "target_rom_sha256": target_sha,
            "cohort_manifest_source_info": source_info,
            "included_member_count": len(members),
            "reference_target_match_count": len(target_members),
            "target_proof_created": False,
            "semantic_equivalence_asserted": False,
            "address_join_performed": False,
        }

    target_member = target_members[0]
    target_cpu = _norm(target_member.get("cpu"))
    catalogue_cpu = _norm(
        target_identity.get("cpu")
        or target_identity.get("processor")
        or target_identity.get("cpu_tag")
    )
    if catalogue_cpu and target_cpu and catalogue_cpu != target_cpu:
        return {
            "schema": "nissan-compatible-cohort-expected-geometry-v1",
            "status": "COHORT_PROCESSOR_PROFILE_MISMATCH",
            "target_rom_sha256": target_sha,
            "cohort_manifest_source_info": source_info,
            "cohort_target_cpu": target_cpu,
            "catalogue_target_cpu": catalogue_cpu,
            "target_proof_created": False,
            "semantic_equivalence_asserted": False,
            "address_join_performed": False,
        }

    comparator_by_sha: dict[str, dict] = {}
    for member in members:
        member_sha = _norm(member.get("decoded_rom_sha256"))
        if (
            not member_sha
            or member_sha == target_sha
            or str(member.get("role") or "").strip().lower() == "reference_target"
            or (target_cpu and _norm(member.get("cpu")) != target_cpu)
        ):
            continue
        existing = comparator_by_sha.get(member_sha)
        if existing is None:
            comparator_by_sha[member_sha] = {
                "decoded_rom_sha256": member_sha,
                "labels": [member.get("label")] if member.get("label") else [],
                "roles": [member.get("role")] if member.get("role") else [],
                "fids": [member.get("fid")] if member.get("fid") else [],
                "cpu": member.get("cpu"),
            }
        else:
            for key, value in (
                ("labels", member.get("label")),
                ("roles", member.get("role")),
                ("fids", member.get("fid")),
            ):
                if value and value not in existing[key]:
                    existing[key].append(value)

    comparator_members = sorted(
        comparator_by_sha.values(),
        key=lambda row: row["decoded_rom_sha256"],
    )
    if not comparator_members:
        return {
            "schema": "nissan-compatible-cohort-expected-geometry-v1",
            "status": "NO_COMPATIBLE_COMPARATOR_IMAGES",
            "target_rom_sha256": target_sha,
            "target_member": {
                "label": target_member.get("label"),
                "decoded_rom_sha256": target_sha,
                "cpu": target_member.get("cpu"),
                "fid": target_member.get("fid"),
            },
            "cohort_manifest_source_info": source_info,
            "target_proof_created": False,
            "semantic_equivalence_asserted": False,
            "address_join_performed": False,
        }

    comparator_sha_set = {row["decoded_rom_sha256"] for row in comparator_members}
    frozen_partition = (index.get("partitions") or {}).get("frozen_full_geometry")
    if frozen_partition is None:
        return {
            "schema": "nissan-compatible-cohort-expected-geometry-v1",
            "status": "PINNED_FROZEN_FULL_GEOMETRY_PARTITION_UNAVAILABLE",
            "target_rom_sha256": target_sha,
            "cohort_manifest_source_info": source_info,
            "comparator_images": comparator_members,
            "target_proof_created": False,
            "semantic_equivalence_asserted": False,
            "address_join_performed": False,
        }

    profiles = list(frozen_partition.get("profiles") or [])
    expected_profiles = []
    for profile in profiles:
        image_hashes = {
            _norm(sha)
            for values in (profile.get("fid_rom_sha256_values") or {}).values()
            for sha in (values or [])
            if _norm(sha)
        }
        image_hashes.discard(target_sha)
        present_comparator_shas = sorted(image_hashes & comparator_sha_set)
        if not present_comparator_shas:
            continue
        expected_profiles.append({
            "geometry_key": list(profile.get("geometry_key") or []),
            "distinct_comparator_rom_count": len(present_comparator_shas),
            "cohort_comparator_image_count": len(comparator_members),
            "comparator_presence_ratio": (
                len(present_comparator_shas) / len(comparator_members)
            ),
            "comparator_images": [
                {
                    **comparator_by_sha[sha],
                    "present_in_profile": True,
                }
                for sha in present_comparator_shas
            ],
            "prevalence_basis": (
                "exact_decoded_rom_sha256_membership_in_pinned_cohort; "
                "target_sha_excluded; one vote per unique comparator image"
            ),
            "target_sha_in_expected_membership": False,
            "semantic_equivalence_asserted": False,
            "is_target_proof": False,
        })

    expected_profiles.sort(key=lambda row: repr(row["geometry_key"]))
    candidates = [dict(row) for row in candidate_rows]
    provisional_rows = []
    candidate_profile_hits: dict[tuple, set[int]] = defaultdict(set)

    for profile_index, expected in enumerate(expected_profiles):
        expected_key = expected.get("geometry_key") or []
        expected_positions = [
            i for i, value in enumerate(expected_key) if value is not None
        ]
        strict_hits = []
        partial_hits = []
        comparable_candidate_count = 0

        for row in candidates:
            candidate_key = row.get("target_geometry_key") or []
            matching_positions = [
                i for i in expected_positions
                if i < len(candidate_key) and candidate_key[i] is not None
            ]
            missing_positions = [
                i for i in expected_positions
                if i >= len(candidate_key) or candidate_key[i] is None
            ]
            mismatched_positions = [
                i for i in matching_positions
                if candidate_key[i] != expected_key[i]
            ]
            if len(matching_positions) >= min(
                minimum_comparable_fields, len(expected_positions)
            ):
                comparable_candidate_count += 1
            if mismatched_positions:
                continue

            hit = {
                "candidate_id": row.get("candidate_id"),
                "geometry_variant_index": row.get("geometry_variant_index"),
                "target_address_label": row.get("target_address_label"),
                "matched_field_count": len(matching_positions),
                "expected_field_count": len(expected_positions),
                "missing_expected_fields": [
                    [
                        "table_kind", "element_type", "element_width_bytes",
                        "byte_order", "dim1", "dim2",
                        "axis1_storage_type", "axis2_storage_type",
                    ][i]
                    for i in missing_positions
                    if i < 8
                ],
                "axis_type_conflict": bool(
                    (row.get("geometry_enrichment") or {}).get("axis_type_conflict")
                ),
            }
            candidate_key_id = (
                str(row.get("candidate_id") or ""),
                str(row.get("geometry_variant_index") or ""),
                str(row.get("target_address_label") or ""),
            )
            if not missing_positions and not hit["axis_type_conflict"]:
                strict_hits.append(hit)
                candidate_profile_hits[candidate_key_id].add(profile_index)
            elif len(matching_positions) >= min(
                minimum_comparable_fields, len(expected_positions)
            ):
                partial_hits.append(hit)
                candidate_profile_hits[candidate_key_id].add(profile_index)

        unique_locations = {
            hit.get("target_address_label") for hit in strict_hits
            if hit.get("target_address_label") is not None
        }
        unlocated_strict_hits = sum(
            hit.get("target_address_label") is None for hit in strict_hits
        )
        status = (
            "STRICT_GEOMETRY_MULTIPLE_SCANNER_LOCATIONS"
            if len(unique_locations) > 1
            else "STRICT_GEOMETRY_LOCATION_PARTIALLY_UNRESOLVED"
            if strict_hits and unlocated_strict_hits
            else "STRICT_GEOMETRY_UNIQUE_SCANNER_LOCATION"
            if strict_hits and len(unique_locations) == 1
            else "STRICT_GEOMETRY_LOCATION_UNRESOLVED"
            if strict_hits
            else "PARTIAL_COMPATIBLE_MATCHES_ONLY"
            if partial_hits
            else "NOT_OBSERVED_BY_SCANNER"
            if comparable_candidate_count
            else "INSUFFICIENT_SCANNER_GEOMETRY"
        )
        provisional_rows.append({
            **expected,
            "strict_candidate_matches": strict_hits,
            "partial_candidate_matches": partial_hits,
            "strict_candidate_match_count": len(strict_hits),
            "partial_candidate_match_count": len(partial_hits),
            "unique_strict_candidate_location_count": len(unique_locations),
            "unlocated_strict_candidate_match_count": unlocated_strict_hits,
            "candidate_geometry_comparison_count": comparable_candidate_count,
            "expected_geometry_field_count": len(expected_positions),
            "minimum_comparable_geometry_fields": minimum_comparable_fields,
            "status_before_profile_overlap_check": status,
        })

    rows = []
    for profile_index, row in enumerate(provisional_rows):
        strict_hits = []
        for hit in row["strict_candidate_matches"]:
            key = (
                str(hit.get("candidate_id") or ""),
                str(hit.get("geometry_variant_index") or ""),
                str(hit.get("target_address_label") or ""),
            )
            shared_count = len(candidate_profile_hits.get(key, set()))
            strict_hits.append({
                **hit,
                "also_matches_cohort_profile_count": shared_count,
                "cohort_profile_match_is_ambiguous": shared_count > 1,
            })
        partial_hits = []
        for hit in row["partial_candidate_matches"]:
            key = (
                str(hit.get("candidate_id") or ""),
                str(hit.get("geometry_variant_index") or ""),
                str(hit.get("target_address_label") or ""),
            )
            shared_count = len(candidate_profile_hits.get(key, set()))
            partial_hits.append({
                **hit,
                "also_matches_cohort_profile_count": shared_count,
                "cohort_profile_match_is_ambiguous": shared_count > 1,
            })
        overlap_count = sum(
            1 for hit in strict_hits
            if hit.get("cohort_profile_match_is_ambiguous")
        )
        rows.append({
            **row,
            "strict_candidate_matches": strict_hits,
            "partial_candidate_matches": partial_hits,
            "strict_candidate_profile_overlap_match_count": overlap_count,
            "strict_geometry_present": bool(strict_hits),
            "partial_geometry_present": bool(partial_hits),
            "target_object_identity_proven": False,
            "semantic_equivalence_asserted": False,
        })

    strict_present = sum(row["strict_geometry_present"] for row in rows)
    partial_only = sum(
        not row["strict_geometry_present"] and row["partial_geometry_present"]
        for row in rows
    )
    unobserved = sum(
        not row["strict_geometry_present"]
        and not row["partial_geometry_present"]
        and row["status_before_profile_overlap_check"] == "NOT_OBSERVED_BY_SCANNER"
        for row in rows
    )
    insufficient = sum(
        row["status_before_profile_overlap_check"] == "INSUFFICIENT_SCANNER_GEOMETRY"
        for row in rows
    )
    insufficient_expected_profiles = sum(
        row["status_before_profile_overlap_check"] == "INSUFFICIENT_EXPECTED_GEOMETRY_FIELDS"
        for row in rows
    )
    unique_location = sum(
        row["status_before_profile_overlap_check"] == "STRICT_GEOMETRY_UNIQUE_SCANNER_LOCATION"
        for row in rows
    )
    multiple_locations = sum(
        row["status_before_profile_overlap_check"] == "STRICT_GEOMETRY_MULTIPLE_SCANNER_LOCATIONS"
        for row in rows
    )
    unresolved_locations = sum(
        row["status_before_profile_overlap_check"] in {
            "STRICT_GEOMETRY_LOCATION_PARTIALLY_UNRESOLVED",
            "STRICT_GEOMETRY_LOCATION_UNRESOLVED",
        }
        for row in rows
    )
    shared_profile_rows = sum(
        row["strict_candidate_profile_overlap_match_count"] > 0
        for row in rows
    )
    candidate_variants_reused_across_profiles = sum(
        len(profile_indices) > 1
        for profile_indices in candidate_profile_hits.values()
    )

    return {
        "schema": "nissan-compatible-cohort-expected-geometry-v1",
        "status": "AVAILABLE",
        "cohort_id": cohort_manifest.get("cohort_id") or cohort_manifest.get("schema"),
        "cohort_manifest_date": cohort_manifest.get("date"),
        "cohort_manifest_source_info": source_info,
        "cohort_manifest_source_sha256": source_info.get("sha256"),
        "cohort_application_context": {
            "documented_context_basis": (
                (cohort_manifest.get("metadata_disposition") or {}).get("documented_context_basis")
            ),
            "year_matrix_readiness": (
                (cohort_manifest.get("metadata_disposition") or {}).get("year_matrix_readiness")
            ),
            "el19a_conflict": (
                (cohort_manifest.get("metadata_disposition") or {}).get("el19a_conflict")
            ),
            "el13a": (cohort_manifest.get("metadata_disposition") or {}).get("el13a"),
            "8w83b": (cohort_manifest.get("metadata_disposition") or {}).get("8w83b"),
            "limitations": list(cohort_manifest.get("limitations") or []),
            "physical_application_equivalence_asserted": False,
            "common_model_year_asserted": False,
        },
        "strict_candidate_profile_match_row_count": sum(
            len(row.get("strict_candidate_matches") or []) for row in rows
        ),
        "partial_candidate_profile_match_row_count": sum(
            len(row.get("partial_candidate_matches") or []) for row in rows
        ),
        "cohort_source_partition": "frozen_full_geometry",
        "cohort_source_partition_sha256": manifest_source_sha,
        "cohort_source_partition_row_count": (frozen_pin or {}).get("row_count"),
        "cohort_source_pin_verified": True,
        "target_member": {
            "label": target_member.get("label"),
            "role": target_member.get("role"),
            "decoded_rom_sha256": target_sha,
            "cpu": target_member.get("cpu"),
            "fid": target_member.get("fid"),
        },
        "comparator_images": comparator_members,
        "comparator_image_count": len(comparator_members),
        "target_sha_excluded_from_comparator_prevalence": True,
        "expected_geometry_count": len(rows),
        "strict_geometry_present_count": strict_present,
        "partial_compatible_only_count": partial_only,
        "not_observed_by_scanner_count": unobserved,
        "insufficient_scanner_geometry_count": insufficient,
        "insufficient_expected_geometry_profile_count": insufficient_expected_profiles,
        "strict_unique_scanner_location_count": unique_location,
        "strict_multiple_scanner_location_count": multiple_locations,
        "strict_location_unresolved_count": unresolved_locations,
        "rows_with_candidate_profile_overlap": shared_profile_rows,
        "candidate_variants_reused_across_expected_geometries": candidate_variants_reused_across_profiles,
        "candidate_geometry_count": len(candidates),
        "minimum_comparable_geometry_fields": minimum_comparable_fields,
        "partition_policy": (
            "Only frozen_full_geometry is used because the cohort manifest's "
            "full_geometry_objects SHA-256 exactly matches this partition. The "
            "live export and independent-layout partition are separate evidence "
            "denominators and are not merged into this cohort expectation."
        ),
        "coverage_interpretation": (
            "strict_geometry_present_count measures presence of a compatible "
            "structural signature among scanner candidates, not calibration-object "
            "count. Multiple scanner locations and candidate reuse across expected "
            "profiles remain explicit ambiguities. Partial-only, unobserved and "
            "insufficient rows are not target-ROM absence claims."
        ),
        "address_join_performed": False,
        "target_object_identity_proven": False,
        "semantic_equivalence_asserted": False,
        "target_proof_created": False,
        "rows": rows,
    }


def reconcile_external_cohort_expected_geometry(
    index: Mapping[str, Any],
    catalogue: Mapping[str, Any],
    candidate_rows: Iterable[Mapping[str, Any]],
    cohort_manifest: Mapping[str, Any] | None,
    *,
    target_rom_sha256: str,
    cohort_manifest_source_info: Mapping[str, Any] | None = None,
    minimum_comparable_fields: int = 3,
) -> dict:
    """Compare an explicitly pinned external processor cohort to target scanner geometry.

    This path is intentionally distinct from same-processor compatible-cohort
    reconciliation. It is suitable for MR20 SH705828N references against the
    SH705822N EL19A target only because the manifest explicitly permits a
    cross-generation *structural-only* comparison. It never asserts processor,
    firmware, calibration or semantic compatibility.
    """
    source_info = dict(cohort_manifest_source_info or {})
    target_sha = _norm(target_rom_sha256)

    def unavailable(status: str, **extra: Any) -> dict:
        return {
            "schema": "nissan-external-cohort-expected-geometry-v1",
            "status": status,
            "target_rom_sha256": target_sha or None,
            "cohort_manifest_source_info": source_info,
            "cross_generation_structural_only": True,
            "address_join_performed": False,
            "target_object_identity_proven": False,
            "semantic_equivalence_asserted": False,
            "target_proof_created": False,
            **extra,
        }

    if cohort_manifest is None:
        return unavailable("EXTERNAL_COHORT_MANIFEST_UNAVAILABLE")
    if source_info.get("pin_status") != "VERIFIED":
        return unavailable("EXTERNAL_COHORT_MANIFEST_PIN_MISMATCH_OR_MISSING")
    if cohort_manifest.get("schema") != "nissan-mr20-structural-reference-cohort-v1":
        return unavailable(
            "UNSUPPORTED_EXTERNAL_COHORT_SCHEMA",
            cohort_manifest_schema=cohort_manifest.get("schema"),
        )
    if cohort_manifest.get("comparison_policy") != "cross_generation_structural_only":
        return unavailable("EXTERNAL_COHORT_COMPARISON_POLICY_NOT_EXPLICIT")

    manifest_source_sha = _norm(
        (((cohort_manifest.get("source_pins") or {}).get("full_geometry_objects") or {}).get("sha256"))
    )
    frozen_pin = next((
        row for row in (index.get("source_pins") or [])
        if row.get("source_id") == "frozen_full_geometry_calibration_snapshot_2026_12_02"
    ), None)
    index_source_sha = _norm((frozen_pin or {}).get("sha256"))
    expected_source_sha = _norm((frozen_pin or {}).get("expected_sha256"))
    if (
        not manifest_source_sha
        or manifest_source_sha != index_source_sha
        or manifest_source_sha != expected_source_sha
    ):
        return unavailable(
            "EXTERNAL_COHORT_SOURCE_PARTITION_PIN_MISMATCH",
            cohort_manifest_full_geometry_sha256=manifest_source_sha or None,
            index_frozen_full_geometry_sha256=index_source_sha or None,
            index_expected_frozen_full_geometry_sha256=expected_source_sha or None,
        )

    target_identity = catalogue.get("target_identity") or {}
    catalogue_sha = _norm(
        target_identity.get("decoded_rom_sha256")
        or (((catalogue.get("manifest") or {}).get("input") or {}).get("decoded_rom_sha256"))
    )
    if not target_sha or catalogue_sha != target_sha:
        return unavailable(
            "TARGET_ROM_IDENTITY_MISMATCH",
            catalogue_target_rom_sha256=catalogue_sha or None,
        )

    # auto_define_rom stores parse_nissan_metadata()'s CPU from the ROM's
    # own FID/DATABASE record as fid_cpu. Keep that independent target-side
    # identity in the comparison; do not substitute the cohort's declared CPU.
    target_cpu = _norm(
        target_identity.get("cpu")
        or target_identity.get("processor")
        or target_identity.get("fid_cpu")
        or target_identity.get("cpu_tag")
    )
    manifest_target = cohort_manifest.get("target_comparison") or {}
    manifest_target_sha = _norm(manifest_target.get("decoded_rom_sha256"))
    manifest_target_cpu = _norm(manifest_target.get("processor_profile"))
    if manifest_target_sha != target_sha or manifest_target_cpu != target_cpu:
        return unavailable(
            "EXTERNAL_COHORT_TARGET_MANIFEST_MISMATCH",
            manifest_target_rom_sha256=manifest_target_sha or None,
            catalogue_target_rom_sha256=catalogue_sha or None,
            manifest_target_processor_profile=manifest_target_cpu or None,
            catalogue_target_processor_profile=target_cpu or None,
        )
    reference_cpu = _norm(cohort_manifest.get("reference_processor_profile"))
    if not target_cpu or not reference_cpu or target_cpu == reference_cpu:
        return unavailable(
            "CROSS_GENERATION_PROCESSOR_PROFILES_NOT_DISTINCT_OR_UNRESOLVED",
            target_processor_profile=target_cpu or None,
            reference_processor_profile=reference_cpu or None,
        )

    included = [
        dict(row) for row in (cohort_manifest.get("cohort") or [])
        if str(row.get("disposition") or "").strip().lower() == "included"
    ]
    by_sha: dict[str, dict] = {}
    invalid_members = []
    target_sha_member_count = 0
    for member in included:
        member_sha = _norm(member.get("decoded_rom_sha256"))
        member_cpu = _norm(member.get("processor_profile") or member.get("cpu"))
        if not member_sha or len(member_sha) != 64 or member_cpu != reference_cpu:
            invalid_members.append({
                "label": member.get("label"),
                "decoded_rom_sha256": member_sha or None,
                "processor_profile": member_cpu or None,
                "reason": "missing_or_invalid_sha256_or_processor_profile_mismatch",
            })
            continue
        if member_sha == target_sha:
            target_sha_member_count += 1
            continue
        existing = by_sha.get(member_sha)
        if existing is None:
            by_sha[member_sha] = {
                "decoded_rom_sha256": member_sha,
                "labels": [member.get("label")] if member.get("label") else [],
                "rom_ids": [member.get("rom_id")] if member.get("rom_id") else [],
                "roles": [member.get("role")] if member.get("role") else [],
                "fids": [member.get("fid")] if member.get("fid") else [],
                "processor_profile": member_cpu,
                "active_end_exclusive": member.get("active_end_exclusive"),
                "limitations": list(member.get("limitations") or []),
            }
        else:
            for key, value in (
                ("labels", member.get("label")),
                ("rom_ids", member.get("rom_id")),
                ("roles", member.get("role")),
                ("fids", member.get("fid")),
            ):
                if value and value not in existing[key]:
                    existing[key].append(value)
            for value in member.get("limitations") or []:
                if value not in existing["limitations"]:
                    existing["limitations"].append(value)

    reference_images = sorted(by_sha.values(), key=lambda row: row["decoded_rom_sha256"])
    if not reference_images:
        return unavailable(
            "NO_VALID_EXTERNAL_REFERENCE_IMAGES",
            target_processor_profile=target_cpu,
            reference_processor_profile=reference_cpu,
            invalid_members=invalid_members,
        )

    frozen_partition = (index.get("partitions") or {}).get("frozen_full_geometry")
    if frozen_partition is None:
        return unavailable(
            "PINNED_FROZEN_FULL_GEOMETRY_PARTITION_UNAVAILABLE",
            target_processor_profile=target_cpu,
            reference_processor_profile=reference_cpu,
            reference_images=reference_images,
        )

    reference_sha_set = {row["decoded_rom_sha256"] for row in reference_images}
    profile_rows = list(frozen_partition.get("profiles") or [])
    expected_profiles = []
    member_profile_counts = {sha: 0 for sha in reference_sha_set}
    for profile in profile_rows:
        image_hashes = {
            _norm(sha)
            for values in (profile.get("fid_rom_sha256_values") or {}).values()
            for sha in (values or [])
            if _norm(sha)
        }
        present = sorted(image_hashes & reference_sha_set)
        if not present:
            continue
        for sha in present:
            member_profile_counts[sha] += 1
        expected_profiles.append({
            "geometry_key": list(profile.get("geometry_key") or []),
            "distinct_reference_rom_count": len(present),
            "reference_cohort_image_count": len(reference_images),
            "reference_presence_ratio": len(present) / len(reference_images),
            "reference_images": [
                {**by_sha[sha], "present_in_profile": True}
                for sha in present
            ],
            "prevalence_basis": (
                "exact decoded ROM SHA-256 membership in pinned MR20 reference cohort; "
                "one vote per distinct included image"
            ),
            "target_sha_in_expected_membership": False,
            "semantic_equivalence_asserted": False,
            "is_target_proof": False,
        })
    expected_profiles.sort(key=lambda row: repr(row["geometry_key"]))

    candidates = [dict(row) for row in candidate_rows]
    provisional_rows = []
    candidate_profile_hits: dict[tuple, set[int]] = defaultdict(set)
    for profile_index, expected in enumerate(expected_profiles):
        expected_key = expected.get("geometry_key") or []
        expected_positions = [i for i, value in enumerate(expected_key) if value is not None]
        expected_geometry_sufficient = len(expected_positions) >= minimum_comparable_fields
        strict_hits = []
        partial_hits = []
        comparable_candidate_count = 0
        for row in candidates:
            if not expected_geometry_sufficient:
                continue
            candidate_key = row.get("target_geometry_key") or []
            matching_positions = [
                i for i in expected_positions
                if i < len(candidate_key) and candidate_key[i] is not None
            ]
            missing_positions = [
                i for i in expected_positions
                if i >= len(candidate_key) or candidate_key[i] is None
            ]
            mismatched_positions = [
                i for i in matching_positions
                if candidate_key[i] != expected_key[i]
            ]
            minimum = minimum_comparable_fields
            if len(matching_positions) >= minimum:
                comparable_candidate_count += 1
            if mismatched_positions:
                continue
            hit = {
                "candidate_id": row.get("candidate_id"),
                "geometry_variant_index": row.get("geometry_variant_index"),
                "target_address_label": row.get("target_address_label"),
                "matched_field_count": len(matching_positions),
                "expected_field_count": len(expected_positions),
                "missing_expected_fields": [
                    [
                        "table_kind", "element_type", "element_width_bytes",
                        "byte_order", "dim1", "dim2",
                        "axis1_storage_type", "axis2_storage_type",
                    ][i]
                    for i in missing_positions if i < 8
                ],
                "axis_type_conflict": bool(
                    (row.get("geometry_enrichment") or {}).get("axis_type_conflict")
                ),
            }
            key = (
                str(row.get("candidate_id") or ""),
                str(row.get("geometry_variant_index") or ""),
                str(row.get("target_address_label") or ""),
            )
            if not missing_positions and not hit["axis_type_conflict"]:
                strict_hits.append(hit)
                candidate_profile_hits[key].add(profile_index)
            elif len(matching_positions) >= minimum:
                partial_hits.append(hit)
                candidate_profile_hits[key].add(profile_index)

        unique_locations = {
            hit.get("target_address_label") for hit in strict_hits
            if hit.get("target_address_label") is not None
        }
        unlocated = sum(hit.get("target_address_label") is None for hit in strict_hits)
        status = (
            "INSUFFICIENT_EXPECTED_GEOMETRY_FIELDS"
            if not expected_geometry_sufficient else
            "STRICT_GEOMETRY_MULTIPLE_SCANNER_LOCATIONS"
            if len(unique_locations) > 1 else
            "STRICT_GEOMETRY_LOCATION_PARTIALLY_UNRESOLVED"
            if strict_hits and unlocated else
            "STRICT_GEOMETRY_UNIQUE_SCANNER_LOCATION"
            if strict_hits and len(unique_locations) == 1 else
            "STRICT_GEOMETRY_LOCATION_UNRESOLVED"
            if strict_hits else
            "PARTIAL_COMPATIBLE_MATCHES_ONLY"
            if partial_hits else
            "NOT_OBSERVED_BY_SCANNER"
            if comparable_candidate_count else
            "INSUFFICIENT_SCANNER_GEOMETRY"
        )
        provisional_rows.append({
            **expected,
            "strict_candidate_matches": strict_hits,
            "partial_candidate_matches": partial_hits,
            "strict_candidate_match_count": len(strict_hits),
            "partial_candidate_match_count": len(partial_hits),
            "unique_strict_candidate_location_count": len(unique_locations),
            "unlocated_strict_candidate_match_count": unlocated,
            "candidate_geometry_comparison_count": comparable_candidate_count,
            "status_before_profile_overlap_check": status,
        })

    rows = []
    for profile_index, row in enumerate(provisional_rows):
        strict_hits = []
        for hit in row["strict_candidate_matches"]:
            key = (
                str(hit.get("candidate_id") or ""),
                str(hit.get("geometry_variant_index") or ""),
                str(hit.get("target_address_label") or ""),
            )
            shared = len(candidate_profile_hits.get(key, set()))
            strict_hits.append({
                **hit,
                "also_matches_external_profile_count": shared,
                "external_profile_match_is_ambiguous": shared > 1,
            })
        partial_hits = []
        for hit in row["partial_candidate_matches"]:
            key = (
                str(hit.get("candidate_id") or ""),
                str(hit.get("geometry_variant_index") or ""),
                str(hit.get("target_address_label") or ""),
            )
            shared = len(candidate_profile_hits.get(key, set()))
            partial_hits.append({
                **hit,
                "also_matches_external_profile_count": shared,
                "external_profile_match_is_ambiguous": shared > 1,
            })
        overlap_count = sum(bool(hit.get("external_profile_match_is_ambiguous")) for hit in strict_hits)
        rows.append({
            **row,
            "strict_candidate_matches": strict_hits,
            "partial_candidate_matches": partial_hits,
            "strict_candidate_profile_overlap_match_count": overlap_count,
            "strict_geometry_present": bool(strict_hits),
            "partial_geometry_present": bool(partial_hits),
            "target_object_identity_proven": False,
            "semantic_equivalence_asserted": False,
        })

    strict_present = sum(bool(row["strict_geometry_present"]) for row in rows)
    partial_only = sum(
        not row["strict_geometry_present"] and row["partial_geometry_present"]
        for row in rows
    )
    unobserved = sum(
        not row["strict_geometry_present"] and not row["partial_geometry_present"]
        and row["status_before_profile_overlap_check"] == "NOT_OBSERVED_BY_SCANNER"
        for row in rows
    )
    insufficient = sum(
        row["status_before_profile_overlap_check"] == "INSUFFICIENT_SCANNER_GEOMETRY"
        for row in rows
    )
    insufficient_expected_profiles = sum(
        row["status_before_profile_overlap_check"] == "INSUFFICIENT_EXPECTED_GEOMETRY_FIELDS"
        for row in rows
    )
    unique_location = sum(
        row["status_before_profile_overlap_check"] == "STRICT_GEOMETRY_UNIQUE_SCANNER_LOCATION"
        for row in rows
    )
    multiple_locations = sum(
        row["status_before_profile_overlap_check"] == "STRICT_GEOMETRY_MULTIPLE_SCANNER_LOCATIONS"
        for row in rows
    )
    unresolved_locations = sum(
        row["status_before_profile_overlap_check"] in {
            "STRICT_GEOMETRY_LOCATION_PARTIALLY_UNRESOLVED",
            "STRICT_GEOMETRY_LOCATION_UNRESOLVED",
        }
        for row in rows
    )
    reused_profiles = sum(len(values) > 1 for values in candidate_profile_hits.values())
    profiles_present_in_multiple_images = sum(
        row["distinct_reference_rom_count"] > 1 for row in rows
    )
    members_with_geometry = [sha for sha, count in member_profile_counts.items() if count]
    return {
        "schema": "nissan-external-cohort-expected-geometry-v1",
        "status": "AVAILABLE_CROSS_GENERATION_STRUCTURAL_ONLY",
        "cohort_id": cohort_manifest.get("cohort_id"),
        "cohort_manifest_date": cohort_manifest.get("date"),
        "cohort_manifest_source_info": source_info,
        "cohort_manifest_source_sha256": source_info.get("sha256"),
        "cohort_source_partition": "frozen_full_geometry",
        "cohort_source_partition_sha256": manifest_source_sha,
        "cohort_source_partition_row_count": (frozen_pin or {}).get("row_count"),
        "cohort_source_pin_verified": True,
        "target_rom_sha256": target_sha,
        "target_processor_profile": target_cpu,
        "reference_engine_family": cohort_manifest.get("reference_engine_family"),
        "reference_processor_profile": reference_cpu,
        "processor_profiles_differ": target_cpu != reference_cpu,
        "comparison_policy": "cross_generation_structural_only",
        "reference_images": reference_images,
        "reference_image_count": len(reference_images),
        "reference_images_with_frozen_geometry": len(members_with_geometry),
        "reference_images_without_frozen_geometry": len(reference_images) - len(members_with_geometry),
        "reference_image_geometry_profile_counts": [
            {**by_sha[sha], "geometry_profile_count": member_profile_counts[sha]}
            for sha in sorted(member_profile_counts)
        ],
        "excluded_members": [
            {
                "rom_id": row.get("rom_id"),
                "label": row.get("label"),
                "decoded_rom_sha256": row.get("decoded_rom_sha256"),
                "reason": row.get("exclusion_reason"),
            }
            for row in (cohort_manifest.get("cohort") or [])
            if str(row.get("disposition") or "").strip().lower() != "included"
        ],
        "invalid_included_members": invalid_members,
        "target_member_count_in_external_cohort": target_sha_member_count,
        "target_sha_excluded_from_reference_prevalence": True,
        "expected_geometry_count": len(rows),
        "profiles_present_in_multiple_reference_images": profiles_present_in_multiple_images,
        "strict_geometry_present_count": strict_present,
        "partial_reference_only_count": partial_only,
        "not_observed_by_scanner_count": unobserved,
        "insufficient_scanner_geometry_count": insufficient,
        "insufficient_expected_geometry_profile_count": insufficient_expected_profiles,
        "strict_unique_scanner_location_count": unique_location,
        "strict_multiple_scanner_location_count": multiple_locations,
        "strict_location_unresolved_count": unresolved_locations,
        "candidate_variants_reused_across_expected_geometries": reused_profiles,
        "strict_candidate_match_row_count": sum(len(row["strict_candidate_matches"]) for row in rows),
        "partial_candidate_match_row_count": sum(len(row["partial_candidate_matches"]) for row in rows),
        "candidate_geometry_count": len(candidates),
        "minimum_comparable_geometry_fields": minimum_comparable_fields,
        "partition_policy": (
            "Only the pinned frozen_full_geometry partition is used. The live full-geometry "
            "export and independent-layout source are separate denominators and are not merged."
        ),
        "coverage_interpretation": (
            "These are cross-generation structural-signature coverage results only. A strict hit "
            "is candidate geometry presence, not a target calibration object or semantic match. "
            "One scanner candidate may satisfy multiple reference profiles; multiple candidate "
            "locations remain ambiguous. Missing/partial coverage is not proof of target absence."
        ),
        "address_join_performed": False,
        "target_object_identity_proven": False,
        "semantic_equivalence_asserted": False,
        "target_proof_created": False,
        "rows": rows,
    }


def reconcile_catalogue_candidates(
    index: Mapping[str, Any],
    catalogue: Mapping[str, Any],
    *,
    rom_bytes: bytes | None = None,
    max_results: int = 25,
    compatible_cohort_manifest: Mapping[str, Any] | None = None,
    compatible_cohort_source_info: Mapping[str, Any] | None = None,
    external_reference_cohort_manifest: Mapping[str, Any] | None = None,
    external_reference_cohort_source_info: Mapping[str, Any] | None = None,
) -> dict:
    """Reconcile scanner geometries against independent corpus denominators."""
    rows = []
    catalogue_observations = list(catalogue.get("observations") or [])
    helper_table_kinds = {
        "2D_AXIS": "2d_axis",
        "2D_IMPL": "2d_impl",
        "3D_AXIS": "3d_axis",
        "3D_IMPL": "3d_impl",
    }
    for candidate in catalogue.get("candidates") or []:
        candidate_id = candidate.get("candidate_id") or candidate.get("id") or candidate.get("base_hex")
        candidate_base = _int(candidate.get("base"))
        candidate_base = candidate_base if candidate_base is not None else _int(candidate.get("base_hex"))
        for variant_index, variant in enumerate(candidate.get("geometry_variants") or [], start=1):
            if not variant.get("in_bounds"):
                continue

            helper_kind = variant.get("helper_kind")
            if not helper_kind:
                candidate_helper_kinds = sorted({
                    str(value) for value in candidate.get("helper_kinds") or [] if value
                })
                helper_kind = candidate_helper_kinds[0] if len(candidate_helper_kinds) == 1 else None

            matching_observations = []
            if candidate_base is not None:
                for observation in catalogue_observations:
                    if _int(observation.get("base")) != candidate_base:
                        continue
                    if helper_kind and observation.get("helper_kind") != helper_kind:
                        continue
                    if any(
                        variant.get(field) is not None
                        and observation.get(field) != variant.get(field)
                        for field in ("element_type", "element_width_bytes", "dim1", "dim2")
                    ):
                        continue
                    variant_length = _int(variant.get("byte_length") or variant.get("extent_bytes"))
                    observation_span = observation.get("table_span") or {}
                    observation_length = _int(
                        observation_span.get("byte_length")
                    )
                    if (
                        variant_length is not None
                        and observation_length is not None
                        and observation_length != variant_length
                    ):
                        continue
                    matching_observations.append(observation)

            def _unique_observed_axis_type(field: str) -> tuple[str | None, list[str]]:
                values = sorted({
                    str(observation.get(field)).strip()
                    for observation in matching_observations
                    if observation.get(field) is not None
                    and str(observation.get(field)).strip()
                })
                return (values[0] if len(values) == 1 else None, values)

            axis1_observed_type, axis1_observed_types = _unique_observed_axis_type("axis1_type")
            axis2_observed_type, axis2_observed_types = _unique_observed_axis_type("axis2_type")
            element_width = _int(variant.get("element_width_bytes"))
            if element_width is None:
                element_width = (
                    1 if variant.get("element_type") == "uint8"
                    else 2 if variant.get("element_type") == "uint16"
                    else None
                )
            inferred_byte_order = {
                1: "byte",
                2: "big_endian",
            }.get(element_width)
            target_geometry = {
                "table_kind": (
                    variant.get("table_kind")
                    or helper_table_kinds.get(str(helper_kind or "").upper())
                ),
                "element_type": variant.get("element_type"),
                "element_width_bytes": element_width,
                "byte_order": variant.get("byte_order") or inferred_byte_order,
                "dim1": variant.get("dim1"),
                "dim2": variant.get("dim2"),
                "axis1_storage_type": variant.get("axis1_storage_type") or axis1_observed_type,
                "axis2_storage_type": variant.get("axis2_storage_type") or axis2_observed_type,
                "byte_length": variant.get("byte_length") or variant.get("extent_bytes"),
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
                and address_space == "file_offset"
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
                "geometry_enrichment": {
                    "basis": "helper kind and per-call observations at the same candidate base",
                    "matching_observation_count": len(matching_observations),
                    "helper_kind": helper_kind,
                    "axis1_type_observations": axis1_observed_types,
                    "axis2_type_observations": axis2_observed_types,
                    "axis_type_conflict": (
                        len(axis1_observed_types) > 1 or len(axis2_observed_types) > 1
                    ),
                    "byte_order_basis": (
                        "explicit_variant" if variant.get("byte_order")
                        else "SH7058 element-width convention" if inferred_byte_order
                        else "unresolved"
                    ),
                },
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
        "compatible_cohort_expected_geometry": reconcile_compatible_cohort_expected_geometry(
            index,
            catalogue,
            rows,
            compatible_cohort_manifest,
            target_rom_sha256=target_sha,
            cohort_manifest_source_info=compatible_cohort_source_info,
        ),
        "external_reference_cohort_expected_geometry": reconcile_external_cohort_expected_geometry(
            index,
            catalogue,
            rows,
            external_reference_cohort_manifest,
            target_rom_sha256=target_sha,
            cohort_manifest_source_info=external_reference_cohort_source_info,
        ),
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



def _truthy(value: Any) -> bool:
    return str(value or "").strip().lower() in {"1", "true", "yes", "y"}


def _helper_address_from_label(value: Any) -> int | None:
    """Decode helper labels such as sub_22E10 without address-space coercion."""
    raw = str(value or "").strip()
    if raw.lower().startswith("sub_"):
        try:
            return int(raw[4:], 16)
        except ValueError:
            return None
    return _int(value)


def _verified_file_span(
    rom_bytes: bytes,
    *,
    offset: int | None,
    byte_length: int | None,
    expected_sha256: str,
) -> bool:
    if offset is None or byte_length is None or byte_length <= 0:
        return False
    if offset < 0 or offset + byte_length > len(rom_bytes):
        return False
    if len(expected_sha256) != 64:
        return False
    actual = hashlib.sha256(rom_bytes[offset:offset + byte_length]).hexdigest()
    return actual == expected_sha256.lower()



def _reconcile_address_register_sources(
    address_register_rows: Iterable[Mapping[str, Any]],
    address_source_crosswalk_rows: Iterable[Mapping[str, Any]],
    *,
    target_rom_sha256: str,
) -> tuple[dict, dict[int, list[dict]], dict[tuple[str, int], list[dict]]]:
    """Load the frozen EL19A address register without collapsing address spaces.

    Target records are retained only for the pinned image and explicit rom_ea
    domain. Their ROM-EA extents are never used as file offsets. Crosswalk
    references are attached by normalized/raw numeric keys or an explicit
    parent key, but the crosswalk has no address_space column; these links do
    not prove source/register address-domain equivalence. Donor-address columns
    are provenance only and are never join keys.
    """
    target_sha = _norm(target_rom_sha256)
    raw_register = [dict(row) for row in address_register_rows]
    raw_crosswalk = [dict(row) for row in address_source_crosswalk_rows]

    class_counts: dict[str, int] = defaultdict(int)
    address_space_counts: dict[str, int] = defaultdict(int)
    validation_counts: dict[str, int] = defaultdict(int)
    target_records: list[dict] = []
    definition_only_records: list[dict] = []
    target_by_address: dict[int, list[dict]] = defaultdict(list)
    target_by_payload: dict[tuple[str, int], list[dict]] = defaultdict(list)
    target_sha_mismatch_count = 0
    invalid_target_record_count = 0

    target_classes = {"TARGET_CANDIDATE", "TARGET_SUPPLEMENTAL_FND", "TARGET_SUPPLEMENTAL_OBJECT"}
    for source in raw_register:
        record_class = str(source.get("record_class") or "").strip()
        class_counts[record_class or "(blank)"] += 1
        if record_class not in target_classes:
            definition_only_records.append({
                "record_class": record_class,
                "address": source.get("address"),
                "address_space": source.get("address_space"),
                "registry_id": source.get("registry_id"),
                "registry_status": source.get("registry_status"),
                "suggested_generic_label": source.get("suggested_generic_label"),
                "findings_record_ids": source.get("findings_record_ids"),
                "export_eligibility_status": source.get("export_eligibility_status"),
                "source_warning": source.get("source_warning"),
            })
            continue
        if _norm(source.get("target_rom_sha256")) != target_sha:
            target_sha_mismatch_count += 1
            continue

        address_space = _norm(source.get("address_space"))
        address = _int(source.get("address"))
        if address is None:
            address = _int(source.get("address_numeric"))
        if address is None:
            address = _int(source.get("address_normalized"))
        byte_length = _int(source.get("byte_length"))
        start = _int(source.get("start_hex"))
        end = _int(source.get("end_exclusive_hex"))
        payload_sha = _norm(source.get("payload_sha256"))
        sha_valid = (
            len(payload_sha) == 64
            and all(ch in "0123456789abcdef" for ch in payload_sha)
        )
        validation_status = str(source.get("target_validation_status") or "")
        payload_hash_verified = "verified;hash_match=true" in validation_status.lower()
        structural_integrity_valid = (
            address_space == "rom_ea"
            and address is not None
            and start == address
            and end is not None
            and byte_length is not None
            and byte_length > 0
            and end - start == byte_length
            and sha_valid
        )
        if not structural_integrity_valid:
            invalid_target_record_count += 1
        address_space_counts[address_space or "(blank)"] += 1
        validation_counts[validation_status or "(blank)"] += 1

        registry_id = str(
            source.get("registry_id")
            or source.get("candidate_id")
            or f"{record_class}:{source.get('address') or 'UNKNOWN'}"
        )
        doc = {
            "registry_id": registry_id,
            "record_class": record_class,
            "address": source.get("address"),
            "address_normalized": source.get("address_normalized"),
            "address_space": address_space,
            "address_numeric": address,
            "target_rom_sha256": target_sha,
            "byte_length": byte_length,
            "start_address_hex": source.get("start_hex"),
            "start_address_numeric": start,
            "end_exclusive_address_hex": source.get("end_exclusive_hex"),
            "end_exclusive_address_numeric": end,
            "payload_sha256": payload_sha,
            "target_validation_status": validation_status,
            "registry_payload_hash_verified": payload_hash_verified,
            "structural_integrity_valid": structural_integrity_valid,
            "registry_status": source.get("registry_status"),
            "resolution_statuses": source.get("resolution_statuses"),
            "overlap_status": source.get("overlap_status"),
            "overlap_detail": source.get("overlap_detail"),
            "alias_mirror_status": source.get("alias_mirror_status"),
            "findings_record_ids": [
                value.strip() for value in str(source.get("findings_record_ids") or "").split(";")
                if value.strip()
            ],
            "structural_status": source.get("structural_status"),
            "semantic_status": source.get("semantic_status"),
            "export_eligibility_status": source.get("export_eligibility_status"),
            "structural_disposition": source.get("structural_disposition"),
            "suggested_generic_label": source.get("suggested_generic_label"),
            "unresolved_fields": source.get("unresolved_fields"),
            "pending_work_order": source.get("pending_work_order"),
            "source_references": [],
        }
        target_records.append(doc)
        if address_space == "rom_ea" and address is not None:
            target_by_address[address].append(doc)
        if structural_integrity_valid and payload_hash_verified:
            target_by_payload[(payload_sha, byte_length)].append(doc)

    crosswalk_parse_counts: dict[str, int] = defaultdict(int)
    crosswalk_source_counts: dict[str, int] = defaultdict(int)
    crosswalk_record_class_counts: dict[str, int] = defaultdict(int)
    crosswalk_role_counts: dict[str, int] = defaultdict(int)
    crosswalk_linked_by_source: dict[str, int] = defaultdict(int)
    crosswalk_unmatched_by_source: dict[str, int] = defaultdict(int)
    crosswalk_link_basis_counts: dict[str, int] = defaultdict(int)
    unmatched_reasons: dict[str, int] = defaultdict(int)
    malformed_rows: list[dict] = []
    linked_row_count = 0
    linked_unique_addresses: set[int] = set()
    ambiguous_link_row_count = 0

    for source in raw_crosswalk:
        source_id = str(source.get("source_id") or "(blank)")
        record_class = str(source.get("source_record_class") or "(blank)")
        role = str(source.get("address_role") or "(blank)")
        parse_status = str(source.get("parse_status") or "(blank)")
        crosswalk_parse_counts[parse_status] += 1
        crosswalk_source_counts[source_id] += 1
        crosswalk_record_class_counts[record_class] += 1
        crosswalk_role_counts[role] += 1
        if parse_status != "OK":
            unmatched_reasons[f"{source_id}:PARSE_STATUS_{parse_status}"] += 1
            malformed_rows.append({
                "source_id": source_id,
                "source_path": source.get("source_path"),
                "source_git_blob_sha": source.get("source_git_blob_sha"),
                "source_line": source.get("source_line"),
                "source_record_id": source.get("source_record_id"),
                "source_record_class": record_class,
                "raw_address": source.get("raw_address"),
                "address_role": role,
                "parse_status": parse_status,
            })
            crosswalk_unmatched_by_source[source_id] += 1
            continue

        # address_normalized is the target-side column. XML source rows do not
        # populate it in v1, so their own raw_address is parsed as a fallback.
        # Donor rows may join only through address_normalized; donor_* fields are
        # never interpreted as target addresses.
        source_address = _int(source.get("address_normalized"))
        if source_id == "donor":
            link_address = source_address
            link_basis = "target_address_normalized_only_donor_address_ignored"
        else:
            if source_address is None:
                source_address = _int(source.get("raw_address"))
            link_address = source_address
            link_basis = (
                "address_normalized"
                if _int(source.get("address_normalized")) is not None
                else "raw_target_address_hex_fallback"
            )

        parent_address = _int(source.get("parent_address_normalized"))
        if parent_address is None:
            parent_address = _int(source.get("parent_raw_address"))
        if role == "nested_axis_or_child" and parent_address is not None:
            link_address = parent_address
            link_basis = "nested_parent_target_rom_ea_address"

        crosswalk_link_basis_counts[link_basis] += 1
        candidates = (
            target_by_address.get(link_address, [])
            if link_address is not None else []
        )
        if not candidates:
            crosswalk_unmatched_by_source[source_id] += 1
            unmatched_reasons[f"{source_id}:NO_SAME_ADDRESS_TARGET_ROM_EA_RECORD"] += 1
            continue

        if len(candidates) > 1:
            ambiguous_link_row_count += 1
        linked_row_count += 1
        linked_unique_addresses.add(link_address)
        reference = {
            "source_id": source_id,
            "source_path": source.get("source_path"),
            "source_git_blob_sha": source.get("source_git_blob_sha"),
            "source_line": source.get("source_line"),
            "source_record_id": source.get("source_record_id"),
            "source_record_class": record_class,
            "raw_address": source.get("raw_address"),
            "address_normalized": source.get("address_normalized"),
            "address_role": role,
            "source_address_space": source.get("address_space") or None,
            "source_address_space_declared": bool(source.get("address_space")),
            "target_registry_address_space": "rom_ea",
            "source_address_domain_equivalence_asserted": False,
            "numeric_address_key_match_only": True,
            "parent_raw_address": source.get("parent_raw_address"),
            "parent_address_normalized": source.get("parent_address_normalized"),
            "donor_raw_address": source.get("donor_raw_address"),
            "donor_address_normalized": source.get("donor_address_normalized"),
            "object_name": source.get("object_name"),
            "object_description": source.get("object_description"),
            "category": source.get("category"),
            "storage_type": source.get("storage_type"),
            "endian": source.get("endian"),
            "geometry": source.get("geometry"),
            "extent": source.get("extent"),
            "scaling": source.get("scaling"),
            "release_disposition": source.get("release_disposition"),
            "source_status": source.get("source_status"),
            "parse_status": parse_status,
            "link_basis": link_basis,
            "source_reference_only": True,
            "donor_address_used_for_target_join": False,
        }
        for candidate in candidates:
            candidate["source_references"].append(reference)
        crosswalk_linked_by_source[source_id] += 1

    register_report = {
        "status": "AVAILABLE" if target_records else "NO_TARGET_RECORDS_FOR_ROM_SHA",
        "schema": "el19a-calibration-address-register-v1",
        "target_rom_sha256": target_sha,
        "total_register_row_count": len(raw_register),
        "record_class_counts": dict(sorted(class_counts.items())),
        "target_record_count": len(target_records),
        "target_record_class_counts": dict(sorted(
            (key, value) for key, value in class_counts.items()
            if key in target_classes
        )),
        "target_record_address_space_counts": dict(sorted(address_space_counts.items())),
        "target_validation_status_counts": dict(sorted(validation_counts.items())),
        "target_rom_sha_mismatch_excluded_count": target_sha_mismatch_count,
        "target_record_structural_integrity_valid_count": sum(
            item["structural_integrity_valid"] for item in target_records
        ),
        "target_record_structural_integrity_invalid_count": invalid_target_record_count,
        "target_record_payload_hash_verified_count": sum(
            item["registry_payload_hash_verified"] for item in target_records
        ),
        "definition_only_reference_count": len(definition_only_records),
        "definition_only_references": definition_only_records,
        "source_crosswalk": {
            "status": "AVAILABLE" if raw_crosswalk else "NOT_FOUND",
            "schema": "el19a-address-source-crosswalk-v1",
            "row_count": len(raw_crosswalk),
            "parse_status_counts": dict(sorted(crosswalk_parse_counts.items())),
            "source_id_row_counts": dict(sorted(crosswalk_source_counts.items())),
            "source_record_class_counts": dict(sorted(crosswalk_record_class_counts.items())),
            "address_role_counts": dict(sorted(crosswalk_role_counts.items())),
            "linked_source_row_count": linked_row_count,
            "unmatched_source_row_count": len(raw_crosswalk) - linked_row_count,
            "linked_target_registry_address_count": len(linked_unique_addresses),
            "ambiguous_link_row_count": ambiguous_link_row_count,
            "linked_rows_by_source_id": dict(sorted(crosswalk_linked_by_source.items())),
            "unmatched_rows_by_source_id": dict(sorted(crosswalk_unmatched_by_source.items())),
            "linked_rows_by_link_basis": dict(sorted(crosswalk_link_basis_counts.items())),
            "unmatched_reasons": dict(sorted(unmatched_reasons.items())),
            "malformed_or_unparsed_rows": malformed_rows,
            "xml_raw_address_fallback_used": True,
            "donor_address_columns_used_for_target_join": False,
            "address_space_note": (
                "The source crosswalk has no explicit address_space column. "
                "address_normalized, raw_address fallback and nested parent-key "
                "links are numeric-key provenance associations to register records "
                "declared rom_ea; they do not assert that the source-side address "
                "uses the same address domain or establish a file-offset mapping. "
                "Nested declarations remain source references."
            ),
            "source_address_domain_equivalence_asserted": False,
            "numeric_source_key_is_not_a_cross_space_mapping": True,
        },
        "target_records": target_records,
        "address_space_policy": (
            "Address-register address/start/end fields remain rom_ea. They are "
            "never used to slice rom_bytes or compared numerically to corpus "
            "file_offset placements. A cross-space bridge requires an independent "
            "same-ROM-SHA, same-rom_ea-address, exact-extent/payload match to an "
            "explicit file-offset map/axis record whose bytes are re-read."
        ),
        "target_proof_created": False,
        "semantic_equivalence_asserted": False,
        "xml_promotion_performed": False,
    }
    return register_report, target_by_address, target_by_payload


def reconcile_corpus_first_target_inventory(
    discovery: Mapping[str, Any],
    rom_bytes: bytes,
    *,
    target_rom_sha256: str,
    catalogue: Mapping[str, Any] | None = None,
    map_axis_rows: Iterable[Mapping[str, Any]] = (),
    reader_query_rows: Iterable[Mapping[str, Any]] = (),
    address_register_rows: Iterable[Mapping[str, Any]] = (),
    address_source_crosswalk_rows: Iterable[Mapping[str, Any]] = (),
) -> dict:
    """Reconcile corpus-first file-offset windows against target evidence inventories.

    File-offset matches are accepted only from explicit file-offset fields with
    target-byte hash verification, or from a callsite-anchored, object-local
    crosswalk whose target payload occurs at exactly one target file offset.
    A scanner candidate in rom_ea is never joined by numeric address equality.
    """
    target_sha = _norm(target_rom_sha256)
    address_register_report, address_register_by_address, address_register_by_payload = (
        _reconcile_address_register_sources(
            address_register_rows,
            address_source_crosswalk_rows,
            target_rom_sha256=target_sha,
        )
    )
    registry_bridge_counts = {
        "map_rows_with_same_rom_ea_address": 0,
        "map_rows_with_exact_registry_extent_payload_and_target_readback": 0,
        "map_rows_with_registry_address_conflict": 0,
        "axis_rows_with_same_rom_ea_address": 0,
        "axis_rows_with_exact_registry_extent_payload_and_target_readback": 0,
        "axis_rows_with_registry_address_conflict": 0,
        "reader_rows_with_same_rom_ea_address": 0,
        "reader_rows_with_exact_registry_extent_payload_and_target_readback": 0,
        "reader_rows_with_exact_registry_payload_unverified": 0,
        "reader_rows_with_registry_address_conflict": 0,
    }
    catalogue = catalogue or {}
    target_identity = catalogue.get("target_identity") or {}
    catalogue_sha = _norm(
        target_identity.get("decoded_rom_sha256")
        or (((catalogue.get("manifest") or {}).get("input") or {}).get("decoded_rom_sha256"))
    )
    catalogue_candidates = list(catalogue.get("candidates") or [])
    catalogue_axes = list(catalogue.get("axes") or [])
    catalogue_space = _norm(
        (catalogue.get("manifest") or {}).get("address_space")
        or (catalogue_candidates[0].get("address_space") if catalogue_candidates else "")
    )

    rows = [
        dict(row) for row in (discovery.get("rows") or [])
        if _norm(row.get("address_space")) == "file_offset"
    ]
    row_offsets_by_payload: dict[tuple[str, int], list[dict]] = defaultdict(list)
    corpus_row_byte_verification: list[bool] = []
    invalid_corpus_candidate_rows = 0
    for row in rows:
        offset = _int(row.get("target_file_offset"))
        length = _int(row.get("byte_length"))
        payload_sha = _norm(row.get("payload_sha256"))
        verified = (
            offset is not None and length is not None and length > 0
            and _verified_file_span(
                rom_bytes, offset=offset, byte_length=length,
                expected_sha256=payload_sha,
            )
        )
        corpus_row_byte_verification.append(bool(verified))
        if verified:
            row_offsets_by_payload[(payload_sha, length)].append(row)
        else:
            invalid_corpus_candidate_rows += 1

    # The map/axis register has explicit file-offset columns. The associated
    # ROM-EA fields are retained as provenance, never used as target file offsets.
    verified_maps: dict[tuple[int, int, str], dict] = {}
    verified_axes: dict[tuple[int, int, str], dict] = {}
    invalid_map_rows = 0
    invalid_axis_rows = 0
    map_source_rows = 0
    axis_source_rows = 0
    for source in map_axis_rows:
        record = dict(source)
        source_sha = _norm(record.get("target_rom_sha256"))
        if source_sha != target_sha:
            continue

        map_source_rows += 1
        map_offset = _int(record.get("map_file_offset"))
        map_length = _int(record.get("map_byte_length"))
        map_sha = _norm(record.get("map_payload_sha256_actual"))
        extent_start = _int(record.get("map_extent_start"))
        extent_end = _int(record.get("map_extent_end_exclusive"))
        map_verified = (
            _truthy(record.get("map_target_bytes_readback_verified"))
            and map_offset is not None and map_length is not None
            and map_length > 0 and extent_start is not None and extent_end is not None
            and extent_end - extent_start == map_length
            and _verified_file_span(
                rom_bytes, offset=map_offset, byte_length=map_length,
                expected_sha256=map_sha,
            )
        )
        map_address = _int(record.get("map_address"))
        map_registry_candidates = (
            address_register_by_address.get(map_address, [])
            if _norm(record.get("map_address_space")) == "rom_ea" and map_address is not None
            else []
        )
        if map_registry_candidates:
            registry_bridge_counts["map_rows_with_same_rom_ea_address"] += 1
        map_registry_matches = [
            candidate for candidate in map_registry_candidates
            if candidate["structural_integrity_valid"]
            and candidate["registry_payload_hash_verified"]
            and candidate["byte_length"] == map_length
            and candidate["payload_sha256"] == map_sha
            and candidate["start_address_numeric"] == extent_start
            and candidate["end_exclusive_address_numeric"] == extent_end
            and source_sha == target_sha
        ] if map_verified else []
        if map_verified and map_registry_matches:
            registry_bridge_counts["map_rows_with_exact_registry_extent_payload_and_target_readback"] += 1
        elif map_registry_candidates:
            registry_bridge_counts["map_rows_with_registry_address_conflict"] += 1

        if map_verified:
            key = (map_offset, map_offset + map_length, map_sha)
            item = verified_maps.setdefault(key, {
                "object_id": str(record.get("map_id") or ""),
                "object_ids": [],
                "target_file_offset": map_offset,
                "end_exclusive_file_offset": map_offset + map_length,
                "byte_length": map_length,
                "payload_sha256": map_sha,
                "source_address": record.get("map_address"),
                "source_addresses": [],
                "source_address_space": _norm(record.get("map_address_space")) or None,
                "source_address_spaces": [],
                "source_register": "map_axis_register_v2",
                "reader_or_helper": record.get("map_helper"),
                "reader_or_helpers": [],
                "call_sites": [],
                "findings": [],
                "map_register_disposition": record.get("map_register_disposition"),
                "map_register_dispositions": [],
                "canonical_address_registry_matches": [],
                "address_registry_address_conflicts": [],
            })
            for candidate in map_registry_matches:
                registry_link = {
                    "registry_id": candidate["registry_id"],
                    "record_class": candidate["record_class"],
                    "address": candidate["address"],
                    "address_space": "rom_ea",
                    "registry_status": candidate["registry_status"],
                    "target_validation_status": candidate["target_validation_status"],
                    "findings_record_ids": candidate["findings_record_ids"],
                    "link_basis": "same target SHA + same rom_ea address + exact ROM-EA extent + payload hash; explicit map_file_offset bytes independently re-read",
                    "global_rom_ea_to_file_offset_map_asserted": False,
                }
                if registry_link not in item["canonical_address_registry_matches"]:
                    item["canonical_address_registry_matches"].append(registry_link)
            for candidate in map_registry_candidates:
                if candidate not in map_registry_matches:
                    conflict = {
                        "registry_id": candidate["registry_id"],
                        "address": candidate["address"],
                        "registry_payload_sha256": candidate["payload_sha256"],
                        "map_payload_sha256": map_sha,
                        "registry_byte_length": candidate["byte_length"],
                        "map_byte_length": map_length,
                        "registry_status": candidate["registry_status"],
                    }
                    if conflict not in item["address_registry_address_conflicts"]:
                        item["address_registry_address_conflicts"].append(conflict)
            for field, value in (
                ("object_ids", record.get("map_id")),
                ("source_addresses", record.get("map_address")),
                ("source_address_spaces", _norm(record.get("map_address_space")) or None),
                ("reader_or_helpers", record.get("map_helper")),
                ("map_register_dispositions", record.get("map_register_disposition")),
            ):
                if value not in (None, "") and value not in item[field]:
                    item[field].append(value)
            for value in str(record.get("map_call_sites") or "").split(";"):
                if value.strip() and value.strip() not in item["call_sites"]:
                    item["call_sites"].append(value.strip())
            for value in str(record.get("findings") or "").split(";"):
                if value.strip() and value.strip() not in item["findings"]:
                    item["findings"].append(value.strip())
        elif map_offset is not None or map_sha:
            invalid_map_rows += 1

        axis_offset = _int(record.get("axis_file_offset"))
        if axis_offset is not None:
            axis_source_rows += 1
        axis_width = _int(record.get("axis_storage_width_bytes"))
        axis_count = _int(record.get("axis_element_count"))
        axis_length = axis_width * axis_count if axis_width and axis_count else None
        axis_sha = _norm(record.get("axis_payload_sha256"))
        axis_address = record.get("axis_rom_effective_address") or record.get("axis_address")
        axis_address_numeric = _int(axis_address)
        axis_registry_candidates = (
            address_register_by_address.get(axis_address_numeric, [])
            if _norm(record.get("axis_address_space")) == "rom_ea" and axis_address_numeric is not None
            else []
        )
        if axis_registry_candidates:
            registry_bridge_counts["axis_rows_with_same_rom_ea_address"] += 1
        axis_bytes_verified = (
            axis_offset is not None and axis_length is not None and axis_length > 0
            and _verified_file_span(
                rom_bytes, offset=axis_offset, byte_length=axis_length,
                expected_sha256=axis_sha,
            )
        )
        axis_registry_matches = [
            candidate for candidate in axis_registry_candidates
            if candidate["structural_integrity_valid"]
            and candidate["registry_payload_hash_verified"]
            and candidate["byte_length"] == axis_length
            and candidate["payload_sha256"] == axis_sha
            and candidate["start_address_numeric"] == _int(record.get("axis_extent_start"))
            and candidate["end_exclusive_address_numeric"] == _int(record.get("axis_extent_end_exclusive"))
            and source_sha == target_sha
        ] if axis_bytes_verified else []
        if axis_bytes_verified and axis_registry_matches:
            registry_bridge_counts["axis_rows_with_exact_registry_extent_payload_and_target_readback"] += 1
        elif axis_registry_candidates:
            registry_bridge_counts["axis_rows_with_registry_address_conflict"] += 1
        if axis_bytes_verified:
            key = (axis_offset, axis_offset + axis_length, axis_sha)
            item = verified_axes.setdefault(key, {
                "axis_id": str(record.get("axis_vector_id") or record.get("axis_static_record_id") or ""),
                "axis_ids": [],
                "target_file_offset": axis_offset,
                "end_exclusive_file_offset": axis_offset + axis_length,
                "byte_length": axis_length,
                "payload_sha256": axis_sha,
                "source_address": axis_address,
                "source_addresses": [],
                "source_address_space": _norm(record.get("axis_address_space")) or None,
                "source_address_spaces": [],
                "source_register": "map_axis_register_v2",
                "axis_role": record.get("axis"),
                "axis_roles": [],
                "storage_type": record.get("axis_storage_type"),
                "storage_types": [],
                "reader_orientation": record.get("axis_reader_orientation"),
                "reader_orientations": [],
                "evidence_confidence": record.get("axis_evidence_confidence"),
                "evidence_confidences": [],
                "canonical_address_registry_matches": [],
                "address_registry_address_conflicts": [],
            })
            for candidate in axis_registry_matches:
                registry_link = {
                    "registry_id": candidate["registry_id"],
                    "record_class": candidate["record_class"],
                    "address": candidate["address"],
                    "address_space": "rom_ea",
                    "registry_status": candidate["registry_status"],
                    "target_validation_status": candidate["target_validation_status"],
                    "findings_record_ids": candidate["findings_record_ids"],
                    "link_basis": "same target SHA + same rom_ea address + exact ROM-EA extent + payload hash; explicit axis_file_offset bytes independently re-read",
                    "global_rom_ea_to_file_offset_map_asserted": False,
                }
                if registry_link not in item["canonical_address_registry_matches"]:
                    item["canonical_address_registry_matches"].append(registry_link)
            for candidate in axis_registry_candidates:
                if candidate not in axis_registry_matches:
                    conflict = {
                        "registry_id": candidate["registry_id"],
                        "address": candidate["address"],
                        "registry_payload_sha256": candidate["payload_sha256"],
                        "axis_payload_sha256": axis_sha,
                        "registry_byte_length": candidate["byte_length"],
                        "axis_byte_length": axis_length,
                        "registry_status": candidate["registry_status"],
                    }
                    if conflict not in item["address_registry_address_conflicts"]:
                        item["address_registry_address_conflicts"].append(conflict)
            for field, value in (
                ("axis_ids", record.get("axis_vector_id") or record.get("axis_static_record_id")),
                ("source_addresses", axis_address),
                ("source_address_spaces", _norm(record.get("axis_address_space")) or None),
                ("axis_roles", record.get("axis")),
                ("storage_types", record.get("axis_storage_type")),
                ("reader_orientations", record.get("axis_reader_orientation")),
                ("evidence_confidences", record.get("axis_evidence_confidence")),
            ):
                if value not in (None, "") and value not in item[field]:
                    item[field].append(value)
        elif axis_offset is not None or axis_sha:
            invalid_axis_rows += 1

    # Candidate extents and axes from a scanner catalogue are usable as
    # file-offset evidence only when it explicitly declares file_offset and its
    # target SHA is the same image. The normal auto-definer catalogue is rom_ea;
    # those candidates are retained as unmapped context, not force-joined.
    scanner_file_extents: list[dict] = []
    scanner_unmapped_count = 0
    catalogue_identity_matches = bool(catalogue_sha and catalogue_sha == target_sha)
    if catalogue_identity_matches:
        for axis in catalogue_axes:
            if _norm(axis.get("address_space")) != "file_offset":
                continue
            axis_offset = _int(axis.get("address"))
            axis_count = _int(axis.get("count"))
            axis_type = _norm(axis.get("axis_type"))
            axis_width = 2 if "16" in axis_type else 1
            axis_length = axis_count * axis_width if axis_count else None
            axis_sha = _norm(axis.get("sha256"))
            if (
                axis_offset is not None and axis_length is not None
                and _verified_file_span(
                    rom_bytes, offset=axis_offset, byte_length=axis_length,
                    expected_sha256=axis_sha,
                )
            ):
                key = (axis_offset, axis_offset + axis_length, axis_sha)
                item = verified_axes.setdefault(key, {
                    "axis_id": axis.get("axis_id"),
                    "axis_ids": [],
                    "target_file_offset": axis_offset,
                    "end_exclusive_file_offset": axis_offset + axis_length,
                    "byte_length": axis_length,
                    "payload_sha256": axis_sha,
                    "source_address": axis.get("address"),
                    "source_addresses": [],
                    "source_address_space": "file_offset",
                    "source_address_spaces": [],
                    "source_register": "scanner_catalogue_file_offset",
                    "axis_role": "scanner_axis",
                    "axis_roles": [],
                    "storage_type": axis.get("axis_type"),
                    "storage_types": [],
                    "reader_orientation": None,
                    "reader_orientations": [],
                    "evidence_confidence": None,
                    "evidence_confidences": [],
                })
                for field, value in (
                    ("axis_ids", axis.get("axis_id")),
                    ("source_addresses", axis.get("address")),
                    ("source_address_spaces", "file_offset"),
                    ("axis_roles", "scanner_axis"),
                    ("storage_types", axis.get("axis_type")),
                ):
                    if value not in (None, "") and value not in item[field]:
                        item[field].append(value)
        for candidate in catalogue_candidates:
            space = _norm(candidate.get("address_space"))
            if space != "file_offset":
                scanner_unmapped_count += 1
                continue
            for variant in candidate.get("geometry_variants") or []:
                start = _int(candidate.get("base"))
                length = _int(variant.get("byte_length"))
                payload_sha = _norm(variant.get("payload_sha256"))
                if (
                    start is not None and length is not None
                    and _verified_file_span(
                        rom_bytes, offset=start, byte_length=length,
                        expected_sha256=payload_sha,
                    )
                ):
                    scanner_file_extents.append({
                        "candidate_id": candidate.get("candidate_id"),
                        "target_file_offset": start,
                        "end_exclusive_file_offset": start + length,
                        "byte_length": length,
                        "payload_sha256": payload_sha,
                        "source_register": "scanner_catalogue_file_offset",
                    })
    else:
        scanner_unmapped_count = len(catalogue_candidates)

    # This pinned register records target curve addresses in the ROM-EA domain.
    # It is joined to scanner observations only in that same domain. The
    # file-offset side is resolved from unique, verified target payload bytes.
    reader_rows_for_target = 0
    reader_rows_with_scanner_match = 0
    reader_rows_unmatched = 0
    reader_rows_with_target_byte_readback_hash = 0
    reader_verified_rows_with_scanner_match = 0
    reader_verified_rows_without_scanner_match = 0
    reader_crosswalks: list[dict] = []
    for source in reader_query_rows:
        record = dict(source)
        if _norm(record.get("target_rom_sha256")) != target_sha:
            continue
        reader_rows_for_target += 1
        target_status = str(record.get("target_payload_status") or "")
        curve_width = _int(record.get("curve_width"))
        point_count = _int(record.get("point_count"))
        byte_length = curve_width * point_count if curve_width and point_count else None
        payload_sha = _norm(record.get("target_payload_sha256"))
        curve_address = _int(record.get("curve_address"))
        reader_registry_candidates = address_register_by_address.get(curve_address, []) if curve_address is not None else []
        if reader_registry_candidates:
            registry_bridge_counts["reader_rows_with_same_rom_ea_address"] += 1
        reader_registry_exact_candidates = [
            candidate for candidate in reader_registry_candidates
            if candidate["structural_integrity_valid"]
            and candidate["byte_length"] == byte_length
            and candidate["payload_sha256"] == payload_sha
            and candidate["target_rom_sha256"] == target_sha
        ]
        reader_registry_matches = [
            candidate for candidate in reader_registry_exact_candidates
            if candidate["registry_payload_hash_verified"]
            and "TARGET_ROM_BYTES_READBACK_SHA256_VERIFIED"
            in str(record.get("target_payload_status") or "")
        ]
        reader_registry_unverified_candidates = [
            candidate for candidate in reader_registry_exact_candidates
            if candidate not in reader_registry_matches
        ]
        if reader_registry_matches:
            registry_bridge_counts["reader_rows_with_exact_registry_extent_payload_and_target_readback"] += 1
        elif reader_registry_unverified_candidates:
            registry_bridge_counts["reader_rows_with_exact_registry_payload_unverified"] += 1
        elif reader_registry_candidates:
            registry_bridge_counts["reader_rows_with_registry_address_conflict"] += 1
        call_pc = _int(record.get("reader_call_pc"))
        helper_address = _helper_address_from_label(record.get("helper_entry"))
        record_id = str(record.get("row_id") or record.get("curve_address") or "")
        payload_verified_by_source = (
            "TARGET_ROM_BYTES_READBACK_SHA256_VERIFIED" in target_status
        )
        if payload_verified_by_source:
            reader_rows_with_target_byte_readback_hash += 1
        payload_rows = row_offsets_by_payload.get((payload_sha, byte_length or 0), [])
        payload_occurrence_set_complete = bool(payload_rows) and not _truthy(
            discovery.get("candidate_rows_truncated")
        ) and not any(_truthy(row.get("payload_occurrences_truncated")) for row in payload_rows)
        payload_offsets = sorted({
            _int(row.get("target_file_offset"))
            for row in payload_rows
            if _int(row.get("target_file_offset")) is not None
        })
        observed_target_offsets_verified = [
            offset for offset in payload_offsets
            if _verified_file_span(
                rom_bytes, offset=offset, byte_length=byte_length,
                expected_sha256=payload_sha,
            )
        ] if byte_length else []
        target_offsets_verified = (
            observed_target_offsets_verified if payload_occurrence_set_complete else []
        )

        scanner_matches = []
        if catalogue_identity_matches and catalogue_space == "rom_ea":
            for candidate in catalogue_candidates:
                if (
                    _norm(candidate.get("address_space")) != "rom_ea"
                    or _int(candidate.get("base")) != curve_address
                ):
                    continue
                call_pcs = {_int(value) for value in candidate.get("call_pcs") or []}
                helper_addresses = {_int(value) for value in candidate.get("helper_addresses") or []}
                has_length = any(
                    _int(variant.get("byte_length")) == byte_length
                    for variant in candidate.get("geometry_variants") or []
                )
                if (
                    call_pc is not None and call_pc in call_pcs
                    and helper_address is not None and helper_address in helper_addresses
                    and has_length
                ):
                    scanner_matches.append({
                        "candidate_id": candidate.get("candidate_id"),
                        "address_space": "rom_ea",
                        "source_address": curve_address,
                        "reader_call_pc": call_pc,
                        "helper_address": helper_address,
                    })

        if scanner_matches:
            reader_rows_with_scanner_match += 1
            if payload_verified_by_source:
                reader_verified_rows_with_scanner_match += 1
        else:
            reader_rows_unmatched += 1
            if payload_verified_by_source:
                reader_verified_rows_without_scanner_match += 1

        if not payload_occurrence_set_complete:
            crosswalk_status = "TARGET_PAYLOAD_OCCURRENCES_TRUNCATED_OR_INCOMPLETE"
        elif not payload_verified_by_source or not target_offsets_verified:
            crosswalk_status = "TARGET_PAYLOAD_NOT_VERIFIED_OR_NOT_IN_CORPUS_LEDGER"
        elif not scanner_matches:
            crosswalk_status = "READER_CALLSITE_NOT_MATCHED_IN_SCANNER_CATALOGUE"
        elif len(target_offsets_verified) > 1:
            crosswalk_status = "AMBIGUOUS_MULTIPLE_TARGET_FILE_OFFSETS"
        elif len(scanner_matches) > 1:
            crosswalk_status = "AMBIGUOUS_MULTIPLE_SCANNER_CANDIDATES"
        else:
            crosswalk_status = "OBJECT_LOCAL_VERIFIED"

        reader_crosswalks.append({
            "reader_record_id": record_id,
            "source_register": "curve_reader_query_register_v1",
            "source_address": curve_address,
            "source_address_hex": record.get("curve_address"),
            "source_address_space": "rom_ea",
            "reader_call_pc": call_pc,
            "helper_label": record.get("helper_entry"),
            "helper_address": helper_address,
            "byte_length": byte_length,
            "payload_sha256": payload_sha,
            "target_rom_sha256": target_sha,
            "target_file_offsets": target_offsets_verified,
            "observed_target_file_offsets": observed_target_offsets_verified,
            "target_payload_occurrence_set_complete": payload_occurrence_set_complete,
            "candidate_file_offset": (
                target_offsets_verified[0]
                if crosswalk_status == "OBJECT_LOCAL_VERIFIED" else None
            ),
            "scanner_candidate_matches": scanner_matches,
            "canonical_address_registry_matches": [
                {
                    "registry_id": candidate["registry_id"],
                    "record_class": candidate["record_class"],
                    "address": candidate["address"],
                    "address_space": "rom_ea",
                    "registry_status": candidate["registry_status"],
                    "target_validation_status": candidate["target_validation_status"],
                    "registry_payload_hash_verified": candidate["registry_payload_hash_verified"],
                    "reader_payload_readback_verified": payload_verified_by_source,
                    "link_basis": "same target SHA + same rom_ea curve address + exact payload hash and byte length",
                }
                for candidate in reader_registry_matches
            ],
            "address_registry_same_address_unverified_candidates": [
                {
                    "registry_id": candidate["registry_id"],
                    "address": candidate["address"],
                    "registry_byte_length": candidate["byte_length"],
                    "reader_byte_length": byte_length,
                    "registry_payload_sha256": candidate["payload_sha256"],
                    "reader_payload_sha256": payload_sha,
                    "registry_status": candidate["registry_status"],
                    "registry_payload_hash_verified": candidate["registry_payload_hash_verified"],
                    "reader_payload_readback_verified": payload_verified_by_source,
                    "reason": "Exact address/extent/payload identity is reported, but both sides must carry target-byte readback verification before this is treated as a canonical verified bridge.",
                }
                for candidate in reader_registry_unverified_candidates
            ],
            "address_registry_same_address_conflicts": [
                {
                    "registry_id": candidate["registry_id"],
                    "address": candidate["address"],
                    "registry_byte_length": candidate["byte_length"],
                    "reader_byte_length": byte_length,
                    "registry_payload_sha256": candidate["payload_sha256"],
                    "reader_payload_sha256": payload_sha,
                    "registry_status": candidate["registry_status"],
                }
                for candidate in reader_registry_candidates
                if candidate not in reader_registry_exact_candidates
            ],
            "crosswalk_status": crosswalk_status,
            "crosswalk_basis": [
                "exact target ROM SHA-256 identity",
                "target reader register says target bytes were read back and SHA-256 verified",
                "exact payload SHA-256 and byte length in the target-local corpus ledger",
                "same-space rom_ea reader base, call PC and helper match to scanner candidate",
                "unique matching target file-offset byte span",
            ] if crosswalk_status == "OBJECT_LOCAL_VERIFIED" else [],
            "global_rom_ea_to_file_offset_map_asserted": False,
            "numeric_address_equality_used_as_join_basis": False,
            "semantic_equivalence_asserted": False,
            "is_target_proof": False,
        })

    def _intersections(
        start: int,
        end: int,
        corpus_payload_sha: str,
        inventory: Mapping[tuple[int, int, str], dict],
    ) -> list[dict]:
        matches = []
        for (known_start, known_end, known_sha), item in inventory.items():
            overlap = max(0, min(end, known_end) - max(start, known_start))
            if overlap:
                if start == known_start and end == known_end:
                    relation = (
                        "EXACT_EXTENT_AND_PAYLOAD"
                        if corpus_payload_sha == known_sha
                        else "EXACT_EXTENT_DIFFERENT_PAYLOAD"
                    )
                elif start == known_start:
                    relation = "SAME_START_DIFFERENT_EXTENT"
                elif start >= known_start and end <= known_end:
                    relation = "CORPUS_WINDOW_CONTAINED_WITHIN_KNOWN_EXTENT"
                elif overlap == 1:
                    relation = "ONE_BYTE_BOUNDARY_INTERSECTION"
                else:
                    relation = "PARTIAL_EXTENT_OVERLAP"
                matches.append({
                    **item,
                    "overlap_bytes": overlap,
                    "corpus_window_byte_length": end - start,
                    "known_extent_relation": relation,
                })
            elif end == known_start or start == known_end:
                matches.append({
                    **item,
                    "overlap_bytes": 0,
                    "corpus_window_byte_length": end - start,
                    "known_extent_relation": "ADJACENT_BOUNDARY_NO_OVERLAP",
                })
        return matches

    reader_verified_by_offset: dict[int, list[dict]] = defaultdict(list)
    reader_ambiguous_by_offset: dict[int, list[dict]] = defaultdict(list)
    reader_incomplete_by_offset: dict[int, list[dict]] = defaultdict(list)
    for crosswalk in reader_crosswalks:
        if crosswalk["crosswalk_status"] == "OBJECT_LOCAL_VERIFIED":
            reader_verified_by_offset[crosswalk["candidate_file_offset"]].append(crosswalk)
        elif crosswalk["crosswalk_status"] == "AMBIGUOUS_MULTIPLE_TARGET_FILE_OFFSETS":
            for offset in crosswalk["target_file_offsets"]:
                reader_ambiguous_by_offset[offset].append(crosswalk)
        elif crosswalk["crosswalk_status"] == "TARGET_PAYLOAD_OCCURRENCES_TRUNCATED_OR_INCOMPLETE":
            for offset in crosswalk["observed_target_file_offsets"]:
                reader_incomplete_by_offset[offset].append(crosswalk)

    reconciled_rows = []
    status_counts: dict[str, int] = defaultdict(int)
    for row_index, row in enumerate(rows):
        start = _int(row.get("target_file_offset"))
        length = _int(row.get("byte_length"))
        if start is None or length is None or length <= 0:
            continue
        end = start + length
        payload_sha = _norm(row.get("payload_sha256"))
        target_bytes_verified = corpus_row_byte_verification[row_index]
        if target_bytes_verified:
            map_matches = _intersections(start, end, payload_sha, verified_maps)
            axis_matches = _intersections(start, end, payload_sha, verified_axes)
            scanner_matches = [
                item for item in scanner_file_extents
                if max(0, min(end, item["end_exclusive_file_offset"])
                       - max(start, item["target_file_offset"])) > 0
            ]
            reader_matches = reader_verified_by_offset.get(start, [])
            reader_ambiguous = reader_ambiguous_by_offset.get(start, [])
            reader_incomplete = reader_incomplete_by_offset.get(start, [])
            registry_content_records = address_register_by_payload.get((payload_sha, length), [])
        else:
            map_matches = []
            axis_matches = []
            scanner_matches = []
            reader_matches = []
            reader_ambiguous = []
            reader_incomplete = []
            registry_content_records = []

        registry_payload_rows = row_offsets_by_payload.get((payload_sha, length), [])
        registry_payload_occurrence_set_complete = bool(registry_payload_rows) and not _truthy(
            discovery.get("candidate_rows_truncated")
        ) and not any(_truthy(source_row.get("payload_occurrences_truncated")) for source_row in registry_payload_rows)
        registry_payload_offsets = sorted({
            _int(source_row.get("target_file_offset"))
            for source_row in registry_payload_rows
            if _int(source_row.get("target_file_offset")) is not None
            and _verified_file_span(
                rom_bytes,
                offset=_int(source_row.get("target_file_offset")),
                byte_length=length,
                expected_sha256=payload_sha,
            )
        }) if registry_payload_occurrence_set_complete else []

        map_relations = [item["known_extent_relation"] for item in map_matches]
        axis_relations = [item["known_extent_relation"] for item in axis_matches]
        if not target_bytes_verified:
            classification = "INVALID_OR_UNVERIFIED_CORPUS_WINDOW"
        elif "EXACT_EXTENT_AND_PAYLOAD" in map_relations:
            classification = "KNOWN_MAP_EXACT_PAYLOAD"
        elif "EXACT_EXTENT_DIFFERENT_PAYLOAD" in map_relations:
            classification = "KNOWN_MAP_SAME_EXTENT_DIFFERENT_PAYLOAD"
        elif "SAME_START_DIFFERENT_EXTENT" in map_relations:
            classification = "KNOWN_MAP_SAME_START_DIFFERENT_EXTENT"
        elif "CORPUS_WINDOW_CONTAINED_WITHIN_KNOWN_EXTENT" in map_relations:
            classification = "NESTED_WITHIN_KNOWN_MAP_EXTENT"
        elif "EXACT_EXTENT_AND_PAYLOAD" in axis_relations:
            classification = "KNOWN_AXIS_EXACT_PAYLOAD"
        elif "EXACT_EXTENT_DIFFERENT_PAYLOAD" in axis_relations:
            classification = "KNOWN_AXIS_SAME_EXTENT_DIFFERENT_PAYLOAD"
        elif "CORPUS_WINDOW_CONTAINED_WITHIN_KNOWN_EXTENT" in axis_relations:
            classification = "WITHIN_KNOWN_AXIS_EXTENT"
        elif reader_matches:
            classification = "READER_ANCHORED_OBJECT_LOCAL"
        elif reader_ambiguous:
            classification = "AMBIGUOUS_READER_OBJECT_LOCAL_CROSSWALK"
        elif reader_incomplete:
            classification = "INCOMPLETE_READER_PAYLOAD_OCCURRENCE_SET"
        elif scanner_matches:
            classification = "MATCHED_SCANNER_FILE_OFFSET_EXTENT"
        elif registry_content_records:
            classification = "KNOWN_ADDRESS_REGISTER_PAYLOAD_CONTENT_MATCH_ONLY"
        elif "PARTIAL_EXTENT_OVERLAP" in map_relations + axis_relations:
            classification = "PARTIAL_KNOWN_EXTENT_OVERLAP"
        elif "ONE_BYTE_BOUNDARY_INTERSECTION" in map_relations + axis_relations:
            classification = "INCIDENTAL_ONE_BYTE_BOUNDARY_INTERSECTION"
        elif "ADJACENT_BOUNDARY_NO_OVERLAP" in map_relations + axis_relations:
            classification = "ADJACENT_TO_KNOWN_EXTENT_NO_OVERLAP"
        else:
            classification = "NO_MATCH_IN_AVAILABLE_FILE_OFFSET_INVENTORIES"

        status_counts[classification] += 1
        reconciled_rows.append({
            "candidate_id": row.get("candidate_id"),
            "target_file_offset": start,
            "target_file_offset_hex": row.get("target_file_offset_hex"),
            "byte_length": length,
            "end_exclusive_file_offset": end,
            "payload_sha256": payload_sha,
            "same_fid_donor_present": bool(row.get("same_fid_donor_present")),
            "target_bytes_verified": target_bytes_verified,
            "source_reported_target_bytes_verified": bool(row.get("target_bytes_verified")),
            "target_object_boundary_proven": False,
            "target_geometry_verified": False,
            "known_map_matches": map_matches,
            "known_axis_matches": axis_matches,
            "scanner_file_offset_matches": scanner_matches,
            "reader_crosswalk_matches": reader_matches,
            "ambiguous_reader_crosswalks": reader_ambiguous,
            "incomplete_reader_crosswalks": reader_incomplete,
            "address_register_content_matches": [
                {
                    "registry_id": candidate["registry_id"],
                    "record_class": candidate["record_class"],
                    "registry_address": candidate["address"],
                    "registry_address_space": "rom_ea",
                    "registry_status": candidate["registry_status"],
                    "target_validation_status": candidate["target_validation_status"],
                    "findings_record_ids": candidate["findings_record_ids"],
                    "match_basis": "same target ROM SHA + exact payload SHA-256 + exact byte length",
                    "corpus_window_address_space": "file_offset",
                    "cross_space_location_linked": False,
                    "numeric_address_equality_used_as_join_basis": False,
                    "target_payload_occurrence_set_complete": registry_payload_occurrence_set_complete,
                    "target_payload_location_count": len(registry_payload_offsets) if registry_payload_occurrence_set_complete else None,
                    "unique_target_payload_location": len(registry_payload_offsets) == 1 if registry_payload_occurrence_set_complete else None,
                    "address_relation_to_corpus_window": "UNRESOLVED_CONTENT_MATCH_ONLY",
                }
                for candidate in registry_content_records
            ],
            "classification": classification,
            "semantic_equivalence_asserted": False,
            "xml_promotion_performed": False,
        })

    return {
        "schema": "nissan-corpus-first-target-inventory-reconciliation-v1",
        "status": "AVAILABLE" if target_sha and rows else "NO_CORPUS_CANDIDATES",
        "target_rom_sha256": target_sha,
        "target_fid": discovery.get("target_fid"),
        "corpus_candidate_count": len(rows),
        "reconciled_row_count": len(reconciled_rows),
        "verified_corpus_candidate_row_count": len(rows) - invalid_corpus_candidate_rows,
        "invalid_corpus_candidate_row_count": invalid_corpus_candidate_rows,
        "classification_counts": dict(sorted(status_counts.items())),
        "verified_target_map_count": len(verified_maps),
        "invalid_target_map_source_row_count": invalid_map_rows,
        "target_map_source_row_count": map_source_rows,
        "verified_target_axis_count": len(verified_axes),
        "invalid_target_axis_source_row_count": invalid_axis_rows,
        "target_axis_source_row_count": axis_source_rows,
        "target_reader_register_row_count": reader_rows_for_target,
        "reader_rows_with_scanner_callsite_match": reader_rows_with_scanner_match,
        "reader_rows_without_scanner_callsite_match": reader_rows_unmatched,
        "reader_rows_with_target_byte_readback_hash": reader_rows_with_target_byte_readback_hash,
        "reader_verified_rows_with_scanner_callsite_match": reader_verified_rows_with_scanner_match,
        "reader_verified_rows_without_scanner_callsite_match": reader_verified_rows_without_scanner_match,
        "reader_object_local_crosswalk_count": sum(
            item["crosswalk_status"] == "OBJECT_LOCAL_VERIFIED"
            for item in reader_crosswalks
        ),
        "reader_ambiguous_target_offset_count": sum(
            item["crosswalk_status"] == "AMBIGUOUS_MULTIPLE_TARGET_FILE_OFFSETS"
            for item in reader_crosswalks
        ),
        "reader_incomplete_occurrence_set_count": sum(
            item["crosswalk_status"] == "TARGET_PAYLOAD_OCCURRENCES_TRUNCATED_OR_INCOMPLETE"
            for item in reader_crosswalks
        ),
        "reader_crosswalks": reader_crosswalks,
        "address_register": address_register_report,
        "address_register_bridge_counts": registry_bridge_counts,
        "corpus_rows_with_address_register_payload_match": sum(
            item["classification"] == "KNOWN_ADDRESS_REGISTER_PAYLOAD_CONTENT_MATCH_ONLY"
            or bool(item.get("address_register_content_matches"))
            for item in reconciled_rows
        ),
        "scanner_catalogue_target_sha_matches": catalogue_identity_matches,
        "scanner_catalogue_address_space": catalogue_space or None,
        "scanner_candidates_not_joined_due_to_address_space": scanner_unmapped_count,
        "address_space_policy": (
            "Corpus rows are file_offset. Scanner rom_ea candidates are not joined "
            "by numeric equality. A reader crosswalk requires same-space rom_ea "
            "base/call-PC/helper evidence plus unique target-byte extent/hash. "
            "Explicit file_offset map/axis records are independently re-read and "
            "SHA-256 verified against this target image."
        ),
        "no_match_interpretation": (
            "No match in the available, target-hash-matched file-offset map/axis/"
            "reader and address-register inventories; content-hash-only address-register "
            "matches are reported separately and do not establish a ROM-EA/file-offset "
            "location link. This is not proof of no target reader, no object, or absence "
            "from other findings."
        ),
        "target_proof_created": False,
        "semantic_equivalence_asserted": False,
        "xml_promotion_performed": False,
        "rows": reconciled_rows,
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
