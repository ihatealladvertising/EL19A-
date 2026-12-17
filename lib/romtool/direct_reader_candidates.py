"""Blue-Sky candidate expansion from explicit alias-mapped direct-reader evidence.

This module consumes only actual direct-reader candidates/observations already
produced by the scanner. It never consumes calibration anchors, known-good address
lists, OEM/UpRev source maps, or crosswalks. Sparse read extents are retained as
minimum-observed-span hypotheses, not represented as proven complete object sizes.
"""
from __future__ import annotations

import hashlib
from typing import Any, Mapping


_STORAGE_BY_WIDTH = {1: "uint8", 2: "uint16"}


def _number(value: Any) -> int | None:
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


def expand_alias_mapped_direct_readers(
    catalogue: Mapping[str, Any],
    rom_bytes: bytes,
    *,
    min_scalar_observations: int = 2,
    min_block_observations: int = 3,
    min_block_reader_sites: int = 2,
    max_minimum_observed_span_bytes: int = 64,
) -> dict:
    """Create raw-only scalar and lower-bound vector candidates from reader events.

    Scalar candidates require at least two resolved offset-zero reads through an
    explicit alias. Block candidates require multiple distinct resolved offsets,
    multiple reader sites, valid element alignment, and a small observed lower
    bound. Their dimensions are hypotheses only: maximum observed offset does not
    establish the complete object extent.
    """
    if (
        min_scalar_observations < 1
        or min_block_observations < 1
        or min_block_reader_sites < 1
        or max_minimum_observed_span_bytes < 1
    ):
        raise ValueError("direct-reader expansion thresholds must be positive")

    candidates = list(catalogue.get("direct_reader_candidates") or [])
    observations = list(catalogue.get("direct_reader_observations") or [])
    observations_by_id = {
        str(row.get("observation_id")): row
        for row in observations if row.get("observation_id") is not None
    }
    existing_bases = {
        _number(row.get("base"))
        for row in (catalogue.get("candidates") or [])
        if _number(row.get("base")) is not None
    }

    scalar_candidates = []
    root_candidates = []
    decisions = []
    skipped = {
        "not_file_offset": 0,
        "no_explicit_alias_identity": 0,
        "invalid_base_or_width": 0,
        "no_resolved_file_offset_reads": 0,
        "already_helper_discovered": 0,
        "insufficient_scalar_observations": 0,
        "insufficient_block_evidence": 0,
        "minimum_span_too_large": 0,
        "misaligned_read_offsets": 0,
        "out_of_bounds_minimum_span": 0,
    }

    target_sha = _sha256(rom_bytes)
    for candidate in candidates:
        base = _number(candidate.get("object_base"))
        width = _number(candidate.get("element_width_bytes"))
        alias_ids = sorted(set(str(x) for x in (candidate.get("ram_alias_ids") or []) if str(x)))
        kind = str(candidate.get("discovery_class") or "")

        if str(candidate.get("address_space") or "") != "file_offset":
            skipped["not_file_offset"] += 1
            decisions.append({
                "candidate_id": candidate.get("candidate_id"),
                "outcome": "not_promoted",
                "reason_code": "candidate_not_in_file_offset_domain",
            })
            continue
        if not alias_ids:
            skipped["no_explicit_alias_identity"] += 1
            decisions.append({
                "candidate_id": candidate.get("candidate_id"),
                "outcome": "not_promoted",
                "reason_code": "no_explicit_ram_alias_id",
            })
            continue
        if base is None or width not in _STORAGE_BY_WIDTH:
            skipped["invalid_base_or_width"] += 1
            continue
        if base in existing_bases:
            skipped["already_helper_discovered"] += 1
            decisions.append({
                "candidate_id": candidate.get("candidate_id"),
                "address_hex": f"0x{base:06X}",
                "outcome": "already_represented",
                "reason_code": "helper_candidate_already_exists_at_base",
            })
            continue

        observation_rows = [
            observations_by_id[str(observation_id)]
            for observation_id in (candidate.get("observations") or [])
            if str(observation_id) in observations_by_id
        ]
        resolved = []
        for row in observation_rows:
            if (
                str(row.get("address_space") or "") != "file_offset"
                or str(row.get("ram_alias_id") or "") not in alias_ids
            ):
                continue
            effective = _number(row.get("effective_ea"))
            offset = _number(row.get("byte_offset_from_base"))
            if offset is None and effective is not None:
                offset = effective - base
            if offset is None or offset < 0 or effective is None:
                continue
            if effective != base + offset:
                continue
            resolved.append((offset, row))

        if not resolved:
            skipped["no_resolved_file_offset_reads"] += 1
            decisions.append({
                "candidate_id": candidate.get("candidate_id"),
                "address_hex": f"0x{base:06X}",
                "outcome": "unresolved_seed_only",
                "reason_code": "no_resolved_effective_file_offset",
                "observation_count": len(observation_rows),
                "alias_ids": alias_ids,
                "is_target_proof": False,
            })
            continue

        offsets = sorted(set(offset for offset, _ in resolved))
        reader_sites = sorted({
            _number(row.get("reader_pc"))
            for _, row in resolved if _number(row.get("reader_pc")) is not None
        })
        resolved_observation_ids = sorted({
            str(row.get("observation_id")) for _, row in resolved if row.get("observation_id") is not None
        })
        evidence = {
            "basis": "explicit_ram_alias_translation_plus_resolved_effective_read_events",
            "source_candidate_id": str(candidate.get("candidate_id") or ""),
            "source_discovery_class": kind,
            "source_ram_alias_ids": alias_ids,
            "reader_sites": [f"0x{x:05X}" for x in reader_sites],
            "resolved_observation_ids": resolved_observation_ids,
            "resolved_observation_count": len(resolved),
            "distinct_byte_offsets": offsets,
            "element_width_bytes": width,
            "address_space": "file_offset",
            "target_rom_sha256": target_sha,
            "axes_transferred": False,
            "semantic_equivalence_asserted": False,
            "is_target_proof": False,
        }

        # Single-cell scalar: only resolved offset-zero reads, not indexed or
        # displaced reads. Repeated reads provide a modest corroboration floor.
        if (
            offsets == [0]
            and len(resolved) >= min_scalar_observations
            and kind == "DIRECT_POINTER_READ"
        ):
            storage = _STORAGE_BY_WIDTH[width]
            scalar_candidates.append({
                "address": base,
                "address_hex": f"0x{base:06X}",
                "inferred_storage": storage,
                "usage_class": "direct_reader_alias_scalar_candidate",
                "candidate_id": f"direct-reader-scalar:{target_sha[:12]}:{base:06X}:{storage}",
                "direct_reader_evidence": evidence,
                "evidence_class": "explicit_alias_mapped_reader",
                "semantic_equivalence_asserted": False,
                "is_target_proof": False,
            })
            decisions.append({
                "candidate_id": candidate.get("candidate_id"),
                "address_hex": f"0x{base:06X}",
                "outcome": "scalar_candidate",
                "reason_code": "repeated_resolved_offset_zero_reader_events",
                "evidence": evidence,
            })
            continue

        # Multi-offset block: preserve only a small minimum observed span. This is
        # a provisional 1D raw proposal and must remain visibly non-complete.
        if (
            len(offsets) >= 2
            and len(resolved) >= min_block_observations
            and len(reader_sites) >= min_block_reader_sites
        ):
            if any(offset % width for offset in offsets):
                skipped["misaligned_read_offsets"] += 1
                continue
            minimum_span = max(offset + width for offset in offsets)
            if minimum_span > max_minimum_observed_span_bytes:
                skipped["minimum_span_too_large"] += 1
                decisions.append({
                    "candidate_id": candidate.get("candidate_id"),
                    "address_hex": f"0x{base:06X}",
                    "outcome": "root_only_minimum_span_too_large",
                    "reason_code": "minimum_observed_span_above_configured_limit",
                    "minimum_observed_span_bytes": minimum_span,
                    "evidence": evidence,
                })
                continue
            if base < 0 or base + minimum_span > len(rom_bytes):
                skipped["out_of_bounds_minimum_span"] += 1
                continue

            storage = _STORAGE_BY_WIDTH[width]
            count = minimum_span // width
            payload = rom_bytes[base:base + minimum_span]
            geometry_id = f"0x{base:06X}:DIRECT_READER_MIN_SPAN:{count}"
            geometry = {
                "geometry_id": geometry_id,
                "helper_kind": "DIRECT_READER_ALIAS_MINIMUM_SPAN",
                "element_type": storage,
                "dim1": count,
                "dim2": 1,
                "byte_length": minimum_span,
                "end_exclusive": base + minimum_span,
                "in_bounds": True,
                "distinct_byte_values": len(set(payload)),
                "axes": [],
                "call_pcs": [],
                "call_ids": [],
                "geometry_status": "minimum_observed_span_only_not_complete_extent",
                "extent_complete": False,
                "semantic_equivalence_asserted": False,
                "is_target_proof": False,
            }
            span = {
                "start": base,
                "start_hex": f"0x{base:06X}",
                "end_exclusive": base + minimum_span,
                "end_exclusive_hex": f"0x{base + minimum_span:06X}",
                "byte_length": minimum_span,
                "count": count,
                "element_width_bytes": width,
                "element_type": storage,
                "sha256": _sha256(payload),
                "in_bounds": True,
                "status": "minimum_observed_span_only_not_complete_extent",
                "extent_complete": False,
            }
            root_candidates.append({
                "candidate_id": f"direct-reader-root:{target_sha[:12]}:{base:06X}:{width}:{minimum_span}",
                "base": base,
                "base_hex": f"0x{base:06X}",
                "address": base,
                "address_hex": f"0x{base:06X}",
                "file_offset": base,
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
                "helper_kinds": ["DIRECT_READER_ALIAS_MINIMUM_SPAN"],
                "candidate_kind": "direct_reader_alias_minimum_span",
                "discovery_class": "DIRECT_READER_ALIAS_MINIMUM_SPAN",
                "discovery_evidence": {
                    **evidence,
                    "minimum_observed_span_bytes": minimum_span,
                    "geometry_is_lower_bound_hypothesis": True,
                    "extent_complete": False,
                },
                "evidence_class": "explicit_alias_mapped_reader_minimum_span",
                "semantic_equivalence_asserted": False,
                "is_target_proof": False,
            })
            decisions.append({
                "candidate_id": candidate.get("candidate_id"),
                "address_hex": f"0x{base:06X}",
                "outcome": "minimum_span_candidate",
                "reason_code": "multiple_aligned_resolved_offsets_and_reader_sites",
                "minimum_observed_span_bytes": minimum_span,
                "evidence": evidence,
            })
            continue

        skipped["insufficient_block_evidence"] += 1
        decisions.append({
            "candidate_id": candidate.get("candidate_id"),
            "address_hex": f"0x{base:06X}",
            "outcome": "not_promoted",
            "reason_code": "reader_observation_threshold_not_met",
            "observation_count": len(resolved),
            "distinct_offset_count": len(offsets),
            "reader_site_count": len(reader_sites),
            "evidence": evidence,
        })

    root_candidates.sort(key=lambda row: row["base"])
    scalar_candidates.sort(key=lambda row: row["address"])
    return {
        "schema": "sh705x-blue-sky-direct-reader-expansion-v1",
        "target_rom_sha256": target_sha,
        "configuration": {
            "min_scalar_observations": min_scalar_observations,
            "min_block_observations": min_block_observations,
            "min_block_reader_sites": min_block_reader_sites,
            "max_minimum_observed_span_bytes": max_minimum_observed_span_bytes,
            "requires_file_offset_address_space": True,
            "requires_explicit_ram_alias_ids": True,
            "uses_known_good_anchor_input": False,
            "uses_object_crosswalk": False,
            "transfers_axes": False,
            "semantics_promoted": False,
        },
        "summary": {
            "direct_reader_candidate_count": len(candidates),
            "scalar_candidate_count": len(scalar_candidates),
            "minimum_span_root_candidate_count": len(root_candidates),
            "candidate_decision_count": len(decisions),
            "skipped": skipped,
        },
        "scalar_candidates": scalar_candidates,
        "root_candidates": root_candidates,
        "decisions": decisions,
        "is_target_proof": False,
    }


__all__ = ["expand_alias_mapped_direct_readers"]
