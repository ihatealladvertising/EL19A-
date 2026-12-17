"""Exact-payload duplicate placement discovery for Blue-Sky exploration.

This layer starts only from payload extents already discovered by the configured
scanner. It searches the decoded target image for exact relocated copies, records
the source-candidate relationship, and never consumes expected-positive anchors.
Duplicate bytes are structural evidence, not semantic equivalence or target proof.
"""
from __future__ import annotations

import hashlib
from collections import defaultdict
from typing import Any, Mapping, Optional

_STORAGE_WIDTHS = {"uint8": 1, "int8": 1, "uint16": 2, "int16": 2}


def _number(value: Any) -> Optional[int]:
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value, 16) if value.lower().startswith("0x") else int(value)
        except ValueError:
            return None
    return None


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def discover_exact_payload_duplicate_candidates(
    catalogue: Mapping[str, Any],
    rom_bytes: bytes,
    *,
    min_byte_length: int = 16,
    min_distinct_byte_values: int = 2,
    short_extent_max_byte_length: int = 64,
    short_extent_min_distinct_byte_values: int = 4,
    max_matches_per_pattern: int = 128,
) -> dict:
    """Find exact copies of scanner-discovered extents at new target offsets.

    The source catalogue is read-only. A new candidate is created only from an
    extent already present as an in-bounds scanner geometry with a valid exact
    payload hash. Candidate identity keeps the source address, target placement,
    dimensions and storage distinct. Axis links and semantic labels are not copied.
    """
    if not isinstance(rom_bytes, bytes):
        rom_bytes = bytes(rom_bytes)
    if (
        min_byte_length <= 0
        or min_distinct_byte_values <= 0
        or short_extent_max_byte_length < 0
        or short_extent_min_distinct_byte_values < 0
        or max_matches_per_pattern <= 0
    ):
        raise ValueError("duplicate-discovery limits must be positive")

    target_sha = _sha256(rom_bytes)
    source_candidates = list(catalogue.get("candidates") or [])
    existing_bases = set()
    existing_extents: list[tuple[int, int, int]] = []
    for row in source_candidates:
        base = _number(row.get("base"))
        if base is not None:
            existing_bases.add(base)
        for span in (row.get("spans") or []):
            start = _number(span.get("start"))
            length = _number(span.get("byte_length"))
            if start is not None and length and length > 0:
                existing_extents.append((start, start + length, base if base is not None else start))

    patterns: dict[tuple, dict] = {}
    skipped = {
        "unsupported_storage_or_geometry": 0,
        "out_of_bounds_source_extent": 0,
        "source_payload_hash_mismatch": 0,
        "below_minimum_extent": 0,
        "below_minimum_byte_diversity": 0,
        "below_short_extent_byte_diversity": 0,
    }
    source_geometry_count = 0

    for candidate in source_candidates:
        base = _number(candidate.get("base"))
        if base is None:
            continue
        address_space = str(candidate.get("address_space") or "unknown")
        for geometry in (candidate.get("geometry_variants") or []):
            source_geometry_count += 1
            storage = str(geometry.get("element_type") or "").lower()
            width = _STORAGE_WIDTHS.get(storage, 0)
            dim1 = _number(geometry.get("dim1"))
            dim2 = _number(geometry.get("dim2"))
            length = _number(geometry.get("byte_length"))
            if length is None and width and dim1 and dim2:
                length = width * dim1 * dim2
            if not width or not dim1 or not dim2 or not length or length != width * dim1 * dim2:
                skipped["unsupported_storage_or_geometry"] += 1
                continue
            end = base + length
            if base < 0 or end > len(rom_bytes):
                skipped["out_of_bounds_source_extent"] += 1
                continue
            payload = rom_bytes[base:end]
            payload_sha = _sha256(payload)
            expected_sha = str(geometry.get("payload_sha256") or "").lower()
            if expected_sha and payload_sha != expected_sha:
                skipped["source_payload_hash_mismatch"] += 1
                continue
            if length < min_byte_length:
                skipped["below_minimum_extent"] += 1
                continue
            distinct_bytes = len(set(payload))
            if distinct_bytes < min_distinct_byte_values:
                skipped["below_minimum_byte_diversity"] += 1
                continue
            if (
                short_extent_min_distinct_byte_values > 0
                and length < short_extent_max_byte_length
                and distinct_bytes < short_extent_min_distinct_byte_values
            ):
                skipped["below_short_extent_byte_diversity"] += 1
                continue

            key = (payload_sha, length, storage, dim1, dim2, address_space)
            pattern = patterns.setdefault(key, {
                "payload_sha256": payload_sha,
                "byte_length": length,
                "storage": storage,
                "dim1": dim1,
                "dim2": dim2,
                "address_space": address_space,
                "distinct_byte_values": distinct_bytes,
                "source_candidates": [],
            })
            pattern["source_candidates"].append({
                "candidate_id": str(candidate.get("candidate_id") or ""),
                "source_address": base,
                "source_address_hex": str(candidate.get("base_hex") or f"0x{base:06X}"),
                "source_helper_kinds": sorted(str(x) for x in (candidate.get("helper_kinds") or [])),
            })

    additions: list[dict] = []
    pattern_rows = []
    overlaps_skipped = 0
    already_discovered_skipped = 0
    occurrence_limit_hits = 0

    for key in sorted(patterns):
        pattern = patterns[key]
        length = pattern["byte_length"]
        storage = pattern["storage"]
        width = _STORAGE_WIDTHS[storage]
        source_rows = sorted(
            pattern["source_candidates"],
            key=lambda row: (row["source_address"], row["candidate_id"]),
        )
        source_address = source_rows[0]["source_address"]
        payload = rom_bytes[source_address:source_address + length]
        payload_sha = pattern["payload_sha256"]

        matches = []
        pos = rom_bytes.find(payload)
        while pos >= 0:
            if (pos - source_address) % width == 0:
                matches.append(pos)
            pos = rom_bytes.find(payload, pos + 1)

        new_addresses = []
        overlap_addresses = []
        existing_addresses = []
        unique_matches = sorted(set(matches))
        for offset in unique_matches:
            if offset in existing_bases:
                existing_addresses.append(offset)
                already_discovered_skipped += 1
                continue
            end = offset + length
            overlaps = [
                row for row in existing_extents
                if offset < row[1] and row[0] < end
            ]
            if overlaps:
                overlap_addresses.append(offset)
                overlaps_skipped += 1
                continue
            new_addresses.append(offset)

        if len(new_addresses) > max_matches_per_pattern:
            occurrence_limit_hits += 1
            new_addresses = new_addresses[:max_matches_per_pattern]

        source_ids = sorted({row["candidate_id"] for row in source_rows if row["candidate_id"]})
        source_addresses = sorted({row["source_address_hex"] for row in source_rows})
        for ordinal, offset in enumerate(new_addresses, 1):
            end = offset + length
            geometry = {
                "helper_kind": "EXACT_PAYLOAD_DUPLICATE",
                "element_type": storage,
                "dim1": pattern["dim1"],
                "dim2": pattern["dim2"],
                "byte_length": length,
                "end_exclusive": end,
                "payload_sha256": payload_sha,
                "distinct_byte_values": pattern["distinct_byte_values"],
                "in_bounds": True,
                "axes": [],
                "call_pcs": [],
                "call_ids": [],
            }
            span = {
                "start": offset,
                "start_hex": f"0x{offset:06X}",
                "end_exclusive": end,
                "end_exclusive_hex": f"0x{end:06X}",
                "byte_length": length,
                "count": pattern["dim1"] * pattern["dim2"],
                "element_width_bytes": width,
                "element_type": storage,
                "distinct_byte_values": pattern["distinct_byte_values"],
                "sha256": payload_sha,
                "in_bounds": True,
                "status": "exact_payload_duplicate",
            }
            candidate_id = (
                f"payload-duplicate:{target_sha[:12]}:{offset:06X}:"
                f"{payload_sha[:12]}:{storage}:{pattern['dim1']}x{pattern['dim2']}"
            )
            evidence = {
                "basis": "exact_payload_sha256_plus_byte_length_storage_and_geometry",
                "source_candidate_ids": source_ids,
                "source_addresses": source_addresses,
                "source_payload_sha256": payload_sha,
                "byte_length": length,
                "storage": storage,
                "geometry": [pattern["dim1"], pattern["dim2"]],
                "duplicate_ordinal_for_pattern": ordinal,
                "axis_evidence_transferred": False,
                "semantic_equivalence_asserted": False,
                "is_target_proof": False,
            }
            additions.append({
                "candidate_id": candidate_id,
                "base": offset,
                "base_hex": f"0x{offset:06X}",
                "address": offset,
                "address_hex": f"0x{offset:06X}",
                "file_offset": offset if pattern["address_space"] == "file_offset" else None,
                "address_space": pattern["address_space"],
                "geometry_variants": [geometry],
                "spans": [span],
                "axis_links": [],
                "axis1_variants": [],
                "axis2_variants": [],
                "axis1_conflict": False,
                "axis2_conflict": False,
                "geometry_conflict": False,
                "call_pcs": [],
                "helper_addresses": [],
                "helper_kinds": ["EXACT_PAYLOAD_DUPLICATE"],
                "candidate_kind": "exact_payload_duplicate",
                "discovery_class": "EXACT_PAYLOAD_DUPLICATE",
                "discovery_evidence": evidence,
                "evidence_class": "target_payload_identity_candidate",
                "semantic_equivalence_asserted": False,
                "is_target_proof": False,
            })

        pattern_rows.append({
            "payload_sha256": payload_sha,
            "byte_length": length,
            "storage": storage,
            "geometry": [pattern["dim1"], pattern["dim2"]],
            "distinct_byte_values": pattern["distinct_byte_values"],
            "source_candidates": source_rows,
            "all_exact_occurrence_count": len(unique_matches),
            "already_discovered_addresses": [f"0x{x:06X}" for x in existing_addresses],
            "new_candidate_addresses": [f"0x{x:06X}" for x in new_addresses],
            "overlapping_candidate_addresses_not_added": [f"0x{x:06X}" for x in overlap_addresses],
            "ambiguity_flags": (
                ["low_byte_diversity"] if pattern["distinct_byte_values"] <= 4 else []
            ) + (["multiple_exact_occurrences"] if len(unique_matches) > 1 else []),
            "match_limit_applied": len(new_addresses) == max_matches_per_pattern,
        })

    additions.sort(key=lambda row: (
        row["base"], row["discovery_evidence"]["source_payload_sha256"], row["candidate_id"]
    ))
    return {
        "schema": "sh705x-exact-payload-duplicate-discovery-v1",
        "target_rom_sha256": target_sha,
        "configuration": {
            "min_byte_length": min_byte_length,
            "min_distinct_byte_values": min_distinct_byte_values,
            "short_extent_max_byte_length": short_extent_max_byte_length,
            "short_extent_min_distinct_byte_values": short_extent_min_distinct_byte_values,
            "max_matches_per_pattern": max_matches_per_pattern,
            "search_scope": "entire_decoded_rom",
            "candidate_seed_source": "normal scanner catalogue geometry only",
            "known_good_anchor_input": False,
            "axis_links_transferred": False,
            "semantic_equivalence_asserted": False,
        },
        "summary": {
            "source_candidate_count": len(source_candidates),
            "source_geometry_count": source_geometry_count,
            "eligible_payload_pattern_count": len(patterns),
            "exact_payload_duplicate_candidate_count": len(additions),
            "overlapping_matches_not_added": overlaps_skipped,
            "already_discovered_matches_skipped": already_discovered_skipped,
            "match_limit_pattern_count": occurrence_limit_hits,
            "skipped_source_geometry": skipped,
        },
        "patterns": pattern_rows,
        "candidates": additions,
        "is_target_proof": False,
    }


__all__ = ["discover_exact_payload_duplicate_candidates"]
