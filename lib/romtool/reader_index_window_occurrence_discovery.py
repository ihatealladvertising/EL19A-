"""Blue-Sky exact occurrence discovery from reader-index address windows.

The full window is a code-derived possible-index address envelope, not a complete
object extent or proven runtime index domain. Its short prefix is retained as a
separate low-confidence fingerprint route. No calibration labels are inputs.
"""
from __future__ import annotations

import hashlib
from typing import Any, Mapping, Optional


def _number(value: Any) -> Optional[int]:
    if isinstance(value, bool):
        return None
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


def _existing_extents(catalogue: Mapping[str, Any]) -> tuple[set[int], list[tuple[int, int]]]:
    """Return only extents explicitly expressed in the decoded file-offset domain.

    Numeric equality between a ROM-EA candidate and a decoded-image offset is
    not an address translation and must not suppress a file-offset occurrence.
    """
    bases: set[int] = set()
    extents: list[tuple[int, int]] = []
    for row in catalogue.get("candidates") or []:
        explicit_file_offset = _number(row.get("file_offset"))
        address_space = str(row.get("address_space") or "").lower()
        if explicit_file_offset is None and address_space != "file_offset":
            continue
        base = explicit_file_offset if explicit_file_offset is not None else _number(row.get("base"))
        if base is not None:
            bases.add(base)
        for span in row.get("spans") or []:
            start = _number(span.get("start"))
            length = _number(span.get("byte_length"))
            if start is not None and length is not None and length > 0:
                extents.append((start, start + length))
    return bases, extents


def _existing_extent_records(
    catalogue: Mapping[str, Any],
    allowed_helper_kinds: set[str],
    *,
    require_exact_helper_kinds: bool = False,
) -> list[dict[str, Any]]:
    """Return explicitly file-offset spans with provenance for one control class."""
    records: list[dict[str, Any]] = []
    for row in catalogue.get("candidates") or []:
        helper_kinds = set(row.get("helper_kinds") or [])
        if require_exact_helper_kinds:
            if helper_kinds != allowed_helper_kinds:
                continue
        elif not (helper_kinds & allowed_helper_kinds):
            continue
        explicit_file_offset = _number(row.get("file_offset"))
        address_space = str(row.get("address_space") or "").lower()
        if explicit_file_offset is None and address_space != "file_offset":
            continue
        base = explicit_file_offset if explicit_file_offset is not None else _number(row.get("base"))
        for span in row.get("spans") or []:
            start = _number(span.get("start"))
            length = _number(span.get("byte_length"))
            if start is not None and length is not None and length > 0:
                records.append({
                    "start": start,
                    "end_exclusive": start + length,
                    "candidate_id": row.get("candidate_id"),
                    "candidate_base": base,
                    "helper_kinds": row.get("helper_kinds") or [],
                })
    return records


def _find_all(rom: bytes, sample: bytes) -> list[int]:
    found: list[int] = []
    pos = rom.find(sample)
    while pos >= 0:
        found.append(pos)
        pos = rom.find(sample, pos + 1)
    return found


def _overlap(start: int, end: int, extents: list[tuple[int, int]]) -> bool:
    return any(start < old_end and old_start < end for old_start, old_end in extents)


def _overlap_clusters(matches: list[int], sample_length: int) -> list[dict]:
    clusters: list[dict] = []
    for offset in matches:
        if clusters and offset < clusters[-1]["end_exclusive"]:
            row = clusters[-1]
            row["last_match_start"] = offset
            row["match_start_count"] += 1
            row["end_exclusive"] = offset + sample_length
        else:
            clusters.append({
                "start": offset,
                "last_match_start": offset,
                "match_start_count": 1,
                "end_exclusive": offset + sample_length,
            })
    return clusters


def discover_reader_index_window_occurrence_candidates(
    catalogue: Mapping[str, Any],
    rom_bytes: bytes,
    reader_index_window_report: Mapping[str, Any] | None,
    *,
    enabled: bool = False,
    include_full_window: bool = True,
    include_prefix_clusters: bool = False,
    max_prefix_clusters: int = 128,
    min_prefix_cluster_starts: int = 1,
    suppress_prefix_clusters_fully_contained_by_helper_spans: bool = False,
    suppress_prefix_clusters_fully_contained_by_payload_duplicate_spans: bool = False,
) -> dict:
    """Discover raw byte-window occurrences after validating reader-only provenance.

    Full-window candidates represent the byte window selected by a static
    code-derived selector envelope. Prefix candidates are one candidate per
    connected cluster of overlapping exact prefix matches. Their byte lengths
    are fingerprint lengths only, never complete-object extent claims. An
    optional filter suppresses prefix windows only when fully contained in an
    existing explicit file-offset span; partial overlaps remain candidates.
    """
    if not isinstance(rom_bytes, bytes):
        rom_bytes = bytes(rom_bytes)
    if max_prefix_clusters <= 0:
        raise ValueError("max_prefix_clusters must be positive")
    if min_prefix_cluster_starts <= 0:
        raise ValueError("min_prefix_cluster_starts must be positive")
    if (
        suppress_prefix_clusters_fully_contained_by_helper_spans
        and suppress_prefix_clusters_fully_contained_by_payload_duplicate_spans
    ):
        raise ValueError("helper-span and payload-duplicate containment controls must be run independently")

    target_sha = _sha256(rom_bytes)
    config = {
        "enabled": enabled,
        "include_full_window": include_full_window,
        "include_prefix_clusters": include_prefix_clusters,
        "max_prefix_clusters": max_prefix_clusters,
        "min_prefix_cluster_starts": min_prefix_cluster_starts,
        "suppress_prefix_clusters_fully_contained_by_helper_spans": suppress_prefix_clusters_fully_contained_by_helper_spans,
        "suppress_prefix_clusters_fully_contained_by_payload_duplicate_spans": suppress_prefix_clusters_fully_contained_by_payload_duplicate_spans,
        "containment_controls_are_mutually_exclusive": True,
        "search_scope": "entire_decoded_image",
        "sample_source": "reader-derived indexed-read address window",
        "prefix_match_clustering": "merge only exact matches whose byte spans overlap",
        "known_good_anchor_input": False,
        "uprev_crosswalk_input": False,
        "donor_input": False,
        "axes_transferred": False,
        "semantic_transfer": False,
        "runtime_index_domain_proven": False,
        "complete_object_extent_inferred": False,
        "is_target_proof": False,
    }
    empty_summary = {
        "full_window_occurrence_count": 0,
        "prefix_exact_occurrence_count": 0,
        "prefix_overlap_cluster_count": 0,
        "formed_full_window_candidate_count": 0,
        "formed_prefix_cluster_candidate_count": 0,
        "formed_candidate_count": 0,
        "skipped_existing_candidate_or_overlap_count": 0,
        "truncated_prefix_cluster_count": 0,
        "filtered_prefix_cluster_below_minimum_count": 0,
        "eligible_prefix_cluster_count": 0,
        "skipped_fully_contained_prefix_cluster_count": 0,
        "skipped_fully_contained_by_helper_span_count": 0,
        "skipped_fully_contained_by_payload_duplicate_span_count": 0,
        "skipped_fully_contained_prefix_clusters": [],
        "known_good_anchor_input": False,
    }
    if not enabled:
        return {
            "schema": "sh705x-reader-index-window-occurrence-discovery-v1",
            "target_rom_sha256": target_sha,
            "configuration": config,
            "summary": empty_summary,
            "patterns": [],
            "candidates": [],
            "is_target_proof": False,
        }

    if not isinstance(reader_index_window_report, Mapping):
        raise ValueError("enabled reader-index-window discovery requires its reader-derived window report")
    report = reader_index_window_report
    if str(report.get("target_rom_sha256") or "").lower() != target_sha:
        raise ValueError("reader-index-window report target SHA does not match supplied ROM")
    if report.get("schema") != "sh705x-reader-index-window-probe-v1":
        raise ValueError("reader-index-window report schema is not supported")

    input_contract = report.get("input_contract") or {}
    translated = report.get("alias_translation") or {}
    reader = report.get("reader_observation") or {}
    envelope = report.get("selector_code_envelope") or {}
    extracted = report.get("extracted_window") or {}
    policy = report.get("search_and_output_policy") or {}
    if input_contract.get("known_good_anchor_input") is not False:
        raise ValueError("reader-index-window seed must not use known-good anchor input")
    if input_contract.get("uprev_crosswalk_input") is not False:
        raise ValueError("reader-index-window seed must not use UpRev crosswalk input")
    if input_contract.get("donor_input") is not False:
        raise ValueError("reader-index-window seed must not use donor input")
    if translated.get("translation_basis") != "explicit_rom_ea_to_file_offset_delta":
        raise ValueError("reader-index-window seed lacks the explicit RAM alias translation basis")
    if reader.get("addressing_mode") != "indexed" or reader.get("element_width_bytes") != 1:
        raise ValueError("reader-index-window seed is not a byte-indexed reader")
    if envelope.get("is_proven_runtime_index_domain") is not False:
        raise ValueError("reader-index-window report must preserve unresolved runtime index domain")
    if envelope.get("window_is_complete_object_extent") is not False:
        raise ValueError("reader-index-window report must not claim a complete object extent")
    if policy.get("evaluation_labels_used_during_extraction") is not False:
        raise ValueError("reader-index-window extraction must be anchor-free")
    if policy.get("candidate_count_added") != 0 or policy.get("xml_declarations_added") != 0:
        raise ValueError("reader-index-window source report must be a non-promoting diagnostic")
    if report.get("evaluation_after_extraction") is not None:
        raise ValueError("reader-index-window discovery requires the anchor-free report without post-hoc labels")

    base = _number(translated.get("file_offset"))
    reported_base = _number(extracted.get("start"))
    window_length = _number(extracted.get("byte_length"))
    try:
        window = bytes.fromhex(str(extracted.get("bytes_hex") or ""))
    except ValueError as exc:
        raise ValueError("reader-index-window report contains invalid window hex") from exc
    if base is None or reported_base != base or window_length != len(window) or len(window) < 4:
        raise ValueError("reader-index-window report has inconsistent base or window length")
    if base < 0 or base + len(window) > len(rom_bytes):
        raise ValueError("reader-index-window window is outside the decoded ROM")
    if rom_bytes[base:base + len(window)] != window:
        raise ValueError("reader-index-window bytes do not match the pinned decoded ROM")
    if str(extracted.get("sha256") or "").lower() != _sha256(window):
        raise ValueError("reader-index-window payload hash does not match its bytes")

    selector_values = list(envelope.get("values") or [])
    reader_seed = {
        "reader_pc": reader.get("reader_pc"),
        "reader_instruction": reader.get("reader_instruction"),
        "base_ram_ea": reader.get("base_ram_ea"),
        "base_file_offset": f"0x{base:06X}",
        "alias_id": translated.get("alias_id"),
        "selector_code_values": selector_values,
        "selector_code_basis": envelope.get("basis"),
        "runtime_index_domain_proven": False,
        "window_is_complete_object_extent": False,
        "window_sha256": _sha256(window),
        "window_byte_length": len(window),
    }

    existing_bases, existing_extents = _existing_extents(catalogue)
    containment_filter_kind = None
    existing_extent_records: list[dict[str, Any]] = []
    if suppress_prefix_clusters_fully_contained_by_helper_spans:
        containment_filter_kind = "helper_span"
        existing_extent_records = _existing_extent_records(
            catalogue, {"2D_IMPL", "2D_AXIS", "3D_AXIS", "3D_IMPL"}
        )
    elif suppress_prefix_clusters_fully_contained_by_payload_duplicate_spans:
        containment_filter_kind = "payload_duplicate_span"
        existing_extent_records = _existing_extent_records(
            catalogue, {"EXACT_PAYLOAD_DUPLICATE"}, require_exact_helper_kinds=True
        )
    skipped_fully_contained_prefix_clusters: list[dict[str, Any]] = []
    formed: dict[tuple[int, int, str, str], dict] = {}
    formed_extents: list[tuple[int, int]] = []
    patterns: list[dict] = []
    skipped = 0
    truncated = 0

    def emit_candidate(
        offset: int,
        sample: bytes,
        *,
        kind: str,
        extent_status: str,
        basis: str,
        match_cluster: dict | None = None,
    ) -> dict:
        end = offset + len(sample)
        sample_sha = _sha256(sample)
        dim1 = len(sample)
        helper_kind = (
            "READER_INDEX_WINDOW_OCCURRENCE"
            if kind == "reader_index_window_occurrence_candidate"
            else "READER_INDEX_PREFIX_CLUSTER"
        )
        geometry = {
            "geometry_id": f"0x{offset:06X}:{helper_kind}",
            "helper_kind": helper_kind,
            "element_type": "int8",
            "dim1": dim1,
            "dim2": 1,
            "byte_length": len(sample),
            "end_exclusive": end,
            "in_bounds": True,
            "payload_sha256": sample_sha,
            "distinct_byte_values": len(set(sample)),
            "axes": [],
            "call_pcs": [],
            "call_ids": [],
            "geometry_status": extent_status,
            "complete_extent_proven": False,
        }
        span = {
            "start": offset,
            "start_hex": f"0x{offset:06X}",
            "end_exclusive": end,
            "end_exclusive_hex": f"0x{end:06X}",
            "byte_length": len(sample),
            "count": len(sample),
            "element_width_bytes": 1,
            "element_type": "int8",
            "distinct_byte_values": len(set(sample)),
            "sha256": sample_sha,
            "in_bounds": True,
            "status": extent_status,
            "complete_extent_proven": False,
        }
        id_prefix = "reader-index-window" if kind == "reader_index_window_occurrence_candidate" else "reader-index-prefix"
        candidate_id = (
            f"{id_prefix}:{target_sha[:12]}:{offset:06X}:"
            f"{sample_sha[:12]}:int8:{len(sample)}"
        )
        evidence = {
            "basis": basis,
            "seed_source": "pinned direct-reader indexed access plus explicit RAM alias",
            "source_reader_window_base": f"0x{base:06X}",
            "source_reader_window_sha256": _sha256(window),
            "source_reader_window_length": len(window),
            "source_reader_pc": reader_seed["reader_pc"],
            "source_reader_instruction": reader_seed["reader_instruction"],
            "source_ram_base": reader_seed["base_ram_ea"],
            "alias_id": reader_seed["alias_id"],
            "alias_translation_basis": "explicit_rom_ea_to_file_offset_delta",
            "selector_code_values": selector_values,
            "runtime_index_domain_proven": False,
            "window_is_complete_object_extent": False,
            "sample_byte_length": len(sample),
            "sample_sha256": sample_sha,
            "sample_hex": sample.hex(),
            "element_type": "int8",
            "element_width_bytes": 1,
            "extent_status": extent_status,
            "complete_object_extent_proven": False,
            "geometry_hypothesis": {
                "dim1": dim1,
                "dim2": 1,
                "basis": "code_derived_index_window_length" if kind == "reader_index_window_occurrence_candidate" else "reader_window_prefix_fingerprint_length",
                "not_a_complete_extent_claim": True,
            },
            "search_scope": "entire_decoded_image",
            "alignment": 1,
            "match_cluster": match_cluster,
            "known_good_anchor_input": False,
            "uprev_crosswalk_input": False,
            "axes_transferred": False,
            "semantic_equivalence_asserted": False,
            "physical_semantics": "UNRESOLVED",
            "is_target_proof": False,
        }
        return {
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
            "candidate_kind": kind,
            "discovery_class": helper_kind,
            "discovery_evidence": evidence,
            "evidence_class": kind,
            "semantic_equivalence_asserted": False,
            "physical_semantics": "UNRESOLVED",
            "extent_status": extent_status,
            "complete_object_extent_proven": False,
            "is_target_proof": False,
        }

    def add_candidate(
        offset: int,
        sample: bytes,
        kind: str,
        extent_status: str,
        basis: str,
        cluster: dict | None = None,
        *,
        suppress_if_fully_contained: bool = False,
    ) -> bool:
        nonlocal skipped
        end = offset + len(sample)
        if offset in existing_bases:
            skipped += 1
            return False
        if suppress_if_fully_contained:
            containing = [
                row for row in existing_extent_records
                if row["start"] <= offset and end <= row["end_exclusive"]
            ]
            if containing:
                skipped += 1
                skipped_fully_contained_prefix_clusters.append({
                    "candidate_offset": f"0x{offset:06X}",
                    "candidate_end_exclusive": f"0x{end:06X}",
                    "sample_byte_length": len(sample),
                    "matched_existing_spans": [
                        {
                            "start": f"0x{row['start']:06X}",
                            "end_exclusive": f"0x{row['end_exclusive']:06X}",
                            "candidate_id": row.get("candidate_id"),
                            "candidate_base": f"0x{row['candidate_base']:06X}" if row.get("candidate_base") is not None else None,
                            "helper_kinds": row.get("helper_kinds") or [],
                        }
                        for row in containing
                    ],
                    "containment_filter": containment_filter_kind,
                    "rejection_reason": (
                        "prefix_window_fully_contained_in_existing_helper_file_offset_span"
                        if containment_filter_kind == "helper_span"
                        else "prefix_window_fully_contained_in_exact_payload_duplicate_file_offset_span"
                    ),
                })
                return False
        # Partial overlap with an existing file-offset span is not enough
        # to suppress a candidate. The opt-in containment filter above is
        # deliberately stricter; provider-local overlapping hypotheses remain
        # deduplicated here.
        if _overlap(offset, end, formed_extents):
            skipped += 1
            return False
        sample_sha = _sha256(sample)
        key = (offset, len(sample), sample_sha, kind)
        if key in formed:
            return False
        candidate = emit_candidate(
            offset, sample, kind=kind, extent_status=extent_status,
            basis=basis, match_cluster=cluster,
        )
        formed[key] = candidate
        formed_extents.append((offset, end))
        return True

    full_matches: list[int] = []
    if include_full_window:
        full_matches = _find_all(rom_bytes, window)
        pattern = {
            "sample_kind": "reader_index_window",
            "seed_address": f"0x{base:06X}",
            "sample_byte_length": len(window),
            "sample_sha256": _sha256(window),
            "sample_hex": window.hex(),
            "extent_status": "code_derived_possible_index_window_only",
            "complete_object_extent_proven": False,
            "exact_occurrence_count": len(full_matches),
            "match_offsets": [f"0x{x:06X}" for x in full_matches],
            "candidate_offsets_added": [],
            "skipped_offsets": [],
        }
        for offset in full_matches:
            if add_candidate(
                offset, window,
                "reader_index_window_occurrence_candidate",
                "code_derived_possible_index_window_only",
                "exact_reader_index_window_bytes_found_at_decoded_image_offset",
            ):
                pattern["candidate_offsets_added"].append(f"0x{offset:06X}")
            else:
                pattern["skipped_offsets"].append(f"0x{offset:06X}")
        patterns.append(pattern)

    prefix_matches: list[int] = []
    prefix_clusters: list[dict] = []
    if include_prefix_clusters:
        prefix = window[:4]
        prefix_matches = _find_all(rom_bytes, prefix)
        all_clusters = _overlap_clusters(prefix_matches, len(prefix))
        eligible_clusters = [cluster for cluster in all_clusters if cluster["match_start_count"] >= min_prefix_cluster_starts]
        filtered_below_minimum = len(all_clusters) - len(eligible_clusters)
        if len(eligible_clusters) > max_prefix_clusters:
            truncated += 1
        prefix_clusters = eligible_clusters[:max_prefix_clusters]
        pattern = {
            "sample_kind": "reader_index_window_prefix_fingerprint",
            "seed_address": f"0x{base:06X}",
            "sample_byte_length": len(prefix),
            "sample_sha256": _sha256(prefix),
            "sample_hex": prefix.hex(),
            "extent_status": "reader_window_prefix_fingerprint_only",
            "complete_object_extent_proven": False,
            "exact_occurrence_count": len(prefix_matches),
            "overlap_cluster_count": len(all_clusters),
            "cluster_limit": max_prefix_clusters,
            "minimum_match_start_count": min_prefix_cluster_starts,
            "all_cluster_count": len(all_clusters),
            "eligible_cluster_count": len(eligible_clusters),
            "filtered_below_minimum_count": filtered_below_minimum,
            "filtered_clusters_below_minimum": [
                {"start": "0x%06X" % cluster["start"], "match_start_count": cluster["match_start_count"]}
                for cluster in all_clusters if cluster["match_start_count"] < min_prefix_cluster_starts
            ],
            "cluster_list_truncated": len(prefix_clusters) < len(eligible_clusters),
            "clusters": [],
            "candidate_offsets_added": [],
            "skipped_offsets": [],
            "skipped_fully_contained_clusters": [],
        }
        for cluster in prefix_clusters:
            public_cluster = {
                "start": f"0x{cluster['start']:06X}",
                "last_match_start": f"0x{cluster['last_match_start']:06X}",
                "match_start_count": cluster["match_start_count"],
                "overlap_region_end_exclusive": f"0x{cluster['end_exclusive']:06X}",
            }
            pattern["clusters"].append(public_cluster)
            if add_candidate(
                cluster["start"], prefix,
                "reader_index_prefix_cluster_candidate",
                "reader_window_prefix_fingerprint_only",
                "exact_reader_window_prefix_in_overlapping_match_cluster",
                public_cluster,
                suppress_if_fully_contained=bool(containment_filter_kind),
            ):
                pattern["candidate_offsets_added"].append(f"0x{cluster['start']:06X}")
            else:
                pattern["skipped_offsets"].append(f"0x{cluster['start']:06X}")
        cluster_offsets = {f"0x{cluster['start']:06X}" for cluster in prefix_clusters}
        pattern["skipped_fully_contained_clusters"] = [
            row for row in skipped_fully_contained_prefix_clusters
            if row["candidate_offset"] in cluster_offsets
        ]
        patterns.append(pattern)

    candidates = sorted(formed.values(), key=lambda row: (row["base"], row["candidate_kind"]))
    summary = {
        "full_window_occurrence_count": len(full_matches),
        "prefix_exact_occurrence_count": len(prefix_matches),
        "prefix_overlap_cluster_count": len(_overlap_clusters(prefix_matches, 4)) if include_prefix_clusters else 0,
        "formed_full_window_candidate_count": sum(
            row["candidate_kind"] == "reader_index_window_occurrence_candidate" for row in candidates
        ),
        "formed_prefix_cluster_candidate_count": sum(
            row["candidate_kind"] == "reader_index_prefix_cluster_candidate" for row in candidates
        ),
        "formed_candidate_count": len(candidates),
        "skipped_existing_candidate_or_overlap_count": skipped,
        "truncated_prefix_cluster_count": truncated,
        "filtered_prefix_cluster_below_minimum_count": sum(
            cluster["match_start_count"] < min_prefix_cluster_starts
            for cluster in _overlap_clusters(prefix_matches, 4)
        ) if include_prefix_clusters else 0,
        "eligible_prefix_cluster_count": sum(
            cluster["match_start_count"] >= min_prefix_cluster_starts
            for cluster in _overlap_clusters(prefix_matches, 4)
        ) if include_prefix_clusters else 0,
        "min_prefix_cluster_starts": min_prefix_cluster_starts,
        "containment_filter": containment_filter_kind,
        "skipped_fully_contained_prefix_cluster_count": len(skipped_fully_contained_prefix_clusters),
        "skipped_fully_contained_by_helper_span_count": (
            len(skipped_fully_contained_prefix_clusters) if containment_filter_kind == "helper_span" else 0
        ),
        "skipped_fully_contained_by_payload_duplicate_span_count": (
            len(skipped_fully_contained_prefix_clusters) if containment_filter_kind == "payload_duplicate_span" else 0
        ),
        "skipped_fully_contained_prefix_clusters": skipped_fully_contained_prefix_clusters,
        "known_good_anchor_input": False,
    }
    return {
        "schema": "sh705x-reader-index-window-occurrence-discovery-v1",
        "target_rom_sha256": target_sha,
        "configuration": config,
        "reader_seed": reader_seed,
        "summary": summary,
        "patterns": patterns,
        "candidates": candidates,
        "is_target_proof": False,
    }


__all__ = ["discover_reader_index_window_occurrence_candidates"]
