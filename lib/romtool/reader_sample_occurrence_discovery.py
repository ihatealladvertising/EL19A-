"""Blue-Sky reader-sample exact-occurrence candidate formation.

Seeds are only independently emitted direct-reader scalar candidates and sparse
reader roots. Calibration anchors, donor rows and the optional UpRev object
crosswalk are never inputs. Sparse-root geometry represents only the minimum
observed read span, not a complete object extent.
"""
from __future__ import annotations

import hashlib
from typing import Any, Mapping, Optional

_STORAGE_WIDTHS = {"uint8": 1, "int8": 1, "uint16": 2, "int16": 2}


def _number(value: Any) -> Optional[int]:
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    if isinstance(value, str):
        try:
            return int(value, 16) if value.lower().startswith("0x") else int(value)
        except ValueError:
            return None
    return None


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _existing_extents(catalogue: Mapping[str, Any]) -> tuple[set[int], list[tuple[int, int]]]:
    bases: set[int] = set()
    extents: list[tuple[int, int]] = []
    for row in catalogue.get("candidates") or []:
        base = _number(row.get("base"))
        if base is not None:
            bases.add(base)
        for span in row.get("spans") or []:
            start = _number(span.get("start"))
            length = _number(span.get("byte_length"))
            if start is not None and length is not None and length > 0:
                extents.append((start, start + length))
    return bases, extents


def _find_occurrences(
    rom: bytes, sample: bytes, *, alignment: int, seed_base: int, maximum: int
) -> tuple[list[int], int]:
    if not sample or alignment <= 0 or maximum <= 0:
        raise ValueError("sample, alignment and maximum occurrence count must be positive")
    found: list[int] = []
    total = 0
    pos = rom.find(sample)
    while pos >= 0:
        if (pos - seed_base) % alignment == 0:
            total += 1
            if len(found) < maximum:
                found.append(pos)
        pos = rom.find(sample, pos + 1)
    return found, total


def discover_reader_sample_occurrence_candidates(
    catalogue: Mapping[str, Any],
    rom_bytes: bytes,
    direct_reader_discovery: Mapping[str, Any],
    *,
    enabled: bool = False,
    include_minimum_span_roots: bool = True,
    include_scalar_occurrences: bool = False,
    max_occurrences_per_pattern: int = 128,
) -> dict:
    """Form provisional candidates from exact occurrences of reader-derived bytes.

    Sparse roots contribute the contiguous bytes from base through the maximum
    directly observed offset plus load width. This is a minimum access span only.
    Scalar candidates contribute exactly their directly observed load width.
    """
    if not isinstance(rom_bytes, bytes):
        rom_bytes = bytes(rom_bytes)
    if max_occurrences_per_pattern <= 0:
        raise ValueError("max_occurrences_per_pattern must be positive")
    target_sha = _sha256(rom_bytes)
    if str(direct_reader_discovery.get("target_rom_sha256") or "").lower() != target_sha:
        raise ValueError("direct-reader discovery target SHA does not match supplied ROM")

    configuration = {
        "enabled": enabled,
        "include_minimum_span_roots": include_minimum_span_roots,
        "include_scalar_occurrences": include_scalar_occurrences,
        "max_occurrences_per_pattern": max_occurrences_per_pattern,
        "search_scope": "entire_decoded_image",
        "seed_sources": [
            name for name, active in (
                ("explicit_alias_mapped_sparse_reader_roots", include_minimum_span_roots),
                ("explicit_alias_mapped_scalar_candidates", include_scalar_occurrences),
            ) if active
        ],
        "required_address_space": "file_offset",
        "required_alias_translation_basis": "explicit_rom_ea_to_file_offset_delta",
        "known_good_anchor_input": False,
        "uprev_crosswalk_input": False,
        "donor_input": False,
        "axes_transferred": False,
        "semantic_transfer": False,
        "complete_extent_inferred": False,
        "is_target_proof": False,
    }
    if not enabled:
        return {
            "schema": "sh705x-reader-sample-occurrence-candidate-discovery-v1",
            "target_rom_sha256": target_sha,
            "configuration": configuration,
            "summary": {
                "source_scalar_candidate_count": 0,
                "source_sparse_root_count": 0,
                "sample_pattern_count": 0,
                "total_exact_occurrence_hits": 0,
                "formed_candidate_count": 0,
                "skipped_existing_candidate_or_overlap_count": 0,
                "truncated_pattern_count": 0,
            },
            "patterns": [],
            "candidates": [],
            "is_target_proof": False,
        }

    existing_bases, existing_extents = _existing_extents(catalogue)
    direct_scalar_bases = {
        _number(row.get("base"))
        for row in (direct_reader_discovery.get("candidates") or [])
        if row.get("candidate_kind") == "direct_reader_candidate"
        and row.get("address_space") == "file_offset"
        and _number(row.get("base")) is not None
    }
    existing_bases.update(direct_scalar_bases)
    for row in (direct_reader_discovery.get("candidates") or []):
        if row.get("candidate_kind") != "direct_reader_candidate" or row.get("address_space") != "file_offset":
            continue
        base = _number(row.get("base"))
        geom = next(iter(row.get("geometry_variants") or []), {})
        width = _STORAGE_WIDTHS.get(str(geom.get("element_type") or "").lower(), 0)
        if base is not None and width:
            existing_extents.append((base, base + width))
    formed_by_key: dict[tuple[int, int, str], dict] = {}
    formed_extents: list[tuple[int, int]] = []
    patterns: list[dict] = []
    skipped_overlap = 0
    total_hits = 0
    truncated_patterns = 0

    def add_pattern_candidates(
        *,
        sample_id: str,
        sample_kind: str,
        seed_base: int,
        width: int,
        storage: str,
        sample: bytes,
        offsets: list[int],
        reader_sites: list[Any],
        observation_count: Optional[int],
        extent_status: str,
        complete_extent_proven: bool,
        seed_metadata: dict,
    ) -> None:
        nonlocal skipped_overlap, total_hits, truncated_patterns
        matches, occurrence_count = _find_occurrences(
            rom_bytes, sample, alignment=width, seed_base=seed_base,
            maximum=max_occurrences_per_pattern,
        )
        total_hits += occurrence_count
        if occurrence_count > len(matches):
            truncated_patterns += 1
        pattern_sha = _sha256(sample)
        pattern_row = {
            "sample_id": sample_id,
            "sample_kind": sample_kind,
            "seed_address": f"0x{seed_base:06X}",
            "seed_address_space": "file_offset",
            "sample_byte_length": len(sample),
            "sample_sha256": pattern_sha,
            "sample_hex": sample.hex(),
            "element_type": storage,
            "element_width_bytes": width,
            "observed_offsets": offsets,
            "reader_sites": reader_sites,
            "reader_observation_count": observation_count,
            "minimum_observed_span_bytes": len(sample),
            "extent_status": extent_status,
            "complete_object_extent_proven": complete_extent_proven,
            "exact_occurrence_count": occurrence_count,
            "match_offsets": [f"0x{x:06X}" for x in matches],
            "match_list_truncated": occurrence_count > len(matches),
            "candidate_offsets_added": [],
            "skipped_offsets": [],
        }
        for offset in matches:
            end = offset + len(sample)
            # Scalar seeds already exist as V3 direct-reader declarations; sparse
            # roots do not, and may become a provisional minimum-span candidate.
            if sample_kind == "direct_reader_scalar_load" and offset == seed_base:
                pattern_row["skipped_offsets"].append({
                    "address": f"0x{offset:06X}",
                    "reason": "source_scalar_already_emitted_by_direct_reader_provider",
                })
                continue
            if offset in existing_bases or any(
                offset < old_end and old_start < end
                for old_start, old_end in existing_extents + formed_extents
            ):
                skipped_overlap += 1
                pattern_row["skipped_offsets"].append({
                    "address": f"0x{offset:06X}",
                    "reason": "overlaps_existing_scanner_or_reader_sample_candidate",
                })
                continue

            key = (offset, len(sample), pattern_sha)
            if key in formed_by_key:
                sources = formed_by_key[key]["discovery_evidence"]["source_samples"]
                if sample_id not in {row["sample_id"] for row in sources}:
                    sources.append({
                        "sample_id": sample_id,
                        "seed_address": f"0x{seed_base:06X}",
                        "sample_kind": sample_kind,
                    })
                pattern_row["candidate_offsets_added"].append(f"0x{offset:06X}")
                continue

            is_scalar = sample_kind == "direct_reader_scalar_load"
            dim1, dim2 = (1, 1) if is_scalar else (len(sample) // width, 1)
            helper_kind = (
                "DIRECT_READER_SCALAR_OCCURRENCE"
                if is_scalar else "DIRECT_READER_MINIMUM_SPAN_OCCURRENCE"
            )
            geometry = {
                "geometry_id": f"0x{offset:06X}:READER-SAMPLE",
                "helper_kind": helper_kind,
                "element_type": storage,
                "dim1": dim1,
                "dim2": dim2,
                "byte_length": len(sample),
                "end_exclusive": end,
                "in_bounds": True,
                "payload_sha256": pattern_sha,
                "distinct_byte_values": len(set(sample)),
                "axes": [],
                "call_pcs": [],
                "call_ids": [],
                "geometry_status": extent_status,
                "complete_extent_proven": complete_extent_proven,
            }
            span = {
                "start": offset,
                "start_hex": f"0x{offset:06X}",
                "end_exclusive": end,
                "end_exclusive_hex": f"0x{end:06X}",
                "byte_length": len(sample),
                "count": dim1 * dim2,
                "element_width_bytes": width,
                "element_type": storage,
                "distinct_byte_values": len(set(sample)),
                "sha256": pattern_sha,
                "in_bounds": True,
                "status": extent_status,
                "complete_extent_proven": complete_extent_proven,
            }
            candidate_id = (
                f"reader-sample:{target_sha[:12]}:{offset:06X}:"
                f"{pattern_sha[:12]}:{storage}:{len(sample)}"
            )
            candidate = {
                "candidate_id": candidate_id,
                "base": offset,
                "base_hex": f"0x{offset:06X}",
                "address": offset,
                "address_hex": f"0x{offset:06X}",
                "file_offset": offset,
                "address_space": "file_offset",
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
                "helper_kinds": [helper_kind],
                "candidate_kind": "reader_sample_occurrence_candidate",
                "discovery_class": helper_kind,
                "discovery_evidence": {
                    "basis": "exact_reader_seed_bytes_found_at_aligned_decoded_image_offset",
                    "source_samples": [{
                        "sample_id": sample_id,
                        "seed_address": f"0x{seed_base:06X}",
                        "sample_kind": sample_kind,
                    }],
                    "sample_byte_length": len(sample),
                    "sample_sha256": pattern_sha,
                    "element_type": storage,
                    "element_width_bytes": width,
                    "observed_offsets": offsets,
                    "reader_sites": reader_sites,
                    "reader_observation_count": observation_count,
                    "extent_status": extent_status,
                    "complete_object_extent_proven": complete_extent_proven,
                    "geometry_hypothesis": {
                        "dim1": dim1,
                        "dim2": dim2,
                        "basis": "direct_scalar_load_width" if is_scalar else "minimum_observed_access_span",
                        "not_a_complete_extent_claim": True,
                    },
                    "search_scope": "entire_decoded_image",
                    "alignment": width,
                    "anchors_used": False,
                    "axes_transferred": False,
                    "semantic_equivalence_asserted": False,
                    "is_target_proof": False,
                    **seed_metadata,
                },
                "evidence_class": "reader_sample_occurrence_candidate",
                "semantic_equivalence_asserted": False,
                "physical_semantics": "UNRESOLVED",
                "extent_status": extent_status,
                "complete_object_extent_proven": complete_extent_proven,
                "is_target_proof": False,
            }
            formed_by_key[key] = candidate
            formed_extents.append((offset, end))
            pattern_row["candidate_offsets_added"].append(f"0x{offset:06X}")
        patterns.append(pattern_row)

    if include_minimum_span_roots:
        roots = [
            row for row in (direct_reader_discovery.get("roots") or [])
            if row.get("address_space") == "file_offset"
            and row.get("root_status") == "sparse_reader_root_lower_bound_only"
        ]
        for root in sorted(roots, key=lambda row: _number(row.get("base")) if _number(row.get("base")) is not None else -1):
            base = _number(root.get("base"))
            width = _number(root.get("element_width_bytes"))
            storage = str(root.get("element_type_hypothesis") or "").lower()
            offsets = sorted({_number(x) for x in (root.get("observed_offsets") or []) if _number(x) is not None})
            if base is None or width not in (1, 2) or storage not in _STORAGE_WIDTHS:
                continue
            if _STORAGE_WIDTHS[storage] != width or not offsets or offsets[0] != 0:
                continue
            minimum_span = max(offsets) + width
            if _number(root.get("minimum_observed_span_bytes")) != minimum_span:
                continue
            if base < 0 or base + minimum_span > len(rom_bytes):
                continue
            sample = rom_bytes[base:base + minimum_span]
            add_pattern_candidates(
                sample_id=str(root.get("root_id") or f"sparse-reader:{base:06X}"),
                sample_kind="sparse_reader_observed_minimum_span",
                seed_base=base,
                width=width,
                storage=storage,
                sample=sample,
                offsets=offsets,
                reader_sites=list(root.get("reader_sites") or []),
                observation_count=_number(root.get("observation_count")),
                extent_status="minimum_observed_access_span_only",
                complete_extent_proven=False,
                seed_metadata={
                    "source_direct_reader_candidate_id": root.get("source_direct_reader_candidate_id"),
                    "reader_site_count": root.get("reader_site_count"),
                    "minimum_observed_span_bytes": minimum_span,
                },
            )

    if include_scalar_occurrences:
        scalar_candidates = list(direct_reader_discovery.get("candidates") or [])
        for candidate in sorted(
            (row for row in scalar_candidates
             if row.get("candidate_kind") == "direct_reader_candidate"
             and row.get("address_space") == "file_offset"),
            key=lambda row: _number(row.get("base")) if _number(row.get("base")) is not None else -1,
        ):
            base = _number(candidate.get("base"))
            geometry = next(iter(candidate.get("geometry_variants") or []), {})
            storage = str(geometry.get("element_type") or "").lower()
            width = _STORAGE_WIDTHS.get(storage, 0)
            evidence = candidate.get("discovery_evidence") or {}
            if base is None or width not in (1, 2) or evidence.get("basis") != "explicit_ram_alias_translated_resolved_direct_pointer_reads":
                continue
            if base < 0 or base + width > len(rom_bytes):
                continue
            sample = rom_bytes[base:base + width]
            add_pattern_candidates(
                sample_id=str(candidate.get("candidate_id") or f"scalar:{base:06X}"),
                sample_kind="direct_reader_scalar_load",
                seed_base=base,
                width=width,
                storage=storage,
                sample=sample,
                offsets=[0],
                reader_sites=list(candidate.get("reader_sites") or []),
                observation_count=_number(evidence.get("observation_count")),
                extent_status="observed_scalar_load_width_only",
                complete_extent_proven=False,
                seed_metadata={
                    "source_direct_reader_candidate_id": candidate.get("candidate_id"),
                    "reader_site_count": evidence.get("reader_site_count"),
                },
            )

    candidates = sorted(formed_by_key.values(), key=lambda row: (row["base"], row["candidate_id"]))
    return {
        "schema": "sh705x-reader-sample-occurrence-candidate-discovery-v1",
        "target_rom_sha256": target_sha,
        "configuration": configuration,
        "summary": {
            "source_scalar_candidate_count": sum(
                1 for row in (direct_reader_discovery.get("candidates") or [])
                if row.get("candidate_kind") == "direct_reader_candidate"
            ),
            "source_sparse_root_count": sum(
                1 for row in (direct_reader_discovery.get("roots") or [])
                if row.get("root_status") == "sparse_reader_root_lower_bound_only"
            ),
            "sample_pattern_count": len(patterns),
            "total_exact_occurrence_hits": total_hits,
            "formed_candidate_count": len(candidates),
            "skipped_existing_candidate_or_overlap_count": skipped_overlap,
            "truncated_pattern_count": truncated_patterns,
            "known_good_anchor_input": False,
        },
        "patterns": patterns,
        "candidates": candidates,
        "is_target_proof": False,
    }


__all__ = ["discover_reader_sample_occurrence_candidates"]
