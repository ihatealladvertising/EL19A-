"""Evidence-bounded candidate formation from explicit alias-mapped SH705x reads.

This layer consumes only direct-reader observations emitted by the scanner.
Expected-positive manifests, object crosswalks, donor semantics and axes are not
inputs. It distinguishes scalar candidates (which have a directly observed
element-width extent) from root-only block evidence (where accesses are sparse
and no complete geometry or extent has been proven).
"""
from __future__ import annotations

import hashlib
from collections import defaultdict
from typing import Any, Mapping, Optional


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


def discover_alias_reader_candidates(
    catalogue: Mapping[str, Any],
    rom_bytes: bytes,
    *,
    enabled: bool = True,
    min_scalar_reader_sites: int = 1,
    min_scalar_observations: int = 2,
    min_vector_reader_sites: int = 2,
    min_vector_distinct_offsets: int = 4,
    max_vector_span_bytes: int = 256,
) -> dict:
    """Form raw scalar candidates and retain sparse vectors as root-only evidence.

    Eligible evidence must be explicitly in file_offset and carry both a RAM
    alias ID and the explicit_rom_ea_to_file_offset_delta translation basis.

    A scalar candidate requires a resolved DIRECT_POINTER_READ at offset zero,
    repeated observations and consistent element width/signedness. Its candidate
    span is exactly the observed load width, not a guessed multi-byte object.

    A vector/root-only record requires multiple distinct, aligned offsets starting
    at zero and at least two distinct reader PCs. It records only the minimum
    observed read span and offsets. It has no geometry, payload hash, dimensions,
    or XML table representation until another independent layer establishes them.
    """
    if min_scalar_reader_sites <= 0 or min_scalar_observations <= 0:
        raise ValueError("scalar corroboration thresholds must be positive")
    if min_vector_reader_sites <= 0 or min_vector_distinct_offsets < 2 or max_vector_span_bytes <= 0:
        raise ValueError("vector corroboration thresholds are invalid")

    rom = bytes(rom_bytes)
    target_sha = _sha256(rom)
    source_candidates = list(catalogue.get("direct_reader_candidates") or [])
    source_observations = list(catalogue.get("direct_reader_observations") or [])
    observations_by_id = {
        str(row.get("observation_id") or ""): row
        for row in source_observations
        if row.get("observation_id")
    }
    helper_bases = {
        _number(row.get("base"))
        for row in (catalogue.get("candidates") or [])
        if _number(row.get("base")) is not None
    }

    config = {
        "enabled": enabled,
        "min_scalar_reader_sites": min_scalar_reader_sites,
        "min_scalar_observations": min_scalar_observations,
        "min_vector_reader_sites": min_vector_reader_sites,
        "min_vector_distinct_offsets": min_vector_distinct_offsets,
        "max_vector_span_bytes": max_vector_span_bytes,
        "eligible_address_space": "file_offset",
        "required_translation_basis": "explicit_rom_ea_to_file_offset_delta",
        "required_alias_id": True,
        "candidate_seed_source": "direct_reader_catalogue_only",
        "known_good_anchor_input": False,
        "uprev_crosswalk_input": False,
        "axes_transferred": False,
        "donor_scaling_or_semantics_transferred": False,
        "sparse_vector_geometry_synthesized": False,
    }
    if not enabled:
        return {
            "schema": "sh705x-alias-reader-candidate-discovery-v1",
            "target_rom_sha256": target_sha,
            "configuration": config,
            "summary": {
                "source_reader_candidate_count": len(source_candidates),
                "source_reader_observation_count": len(source_observations),
                "formed_scalar_candidate_count": 0,
                "formed_vector_root_count": 0,
                "formed_candidate_count": 0,
                "rejected_reader_candidate_count": 0,
                "ignored_non_file_offset_candidate_count": 0,
            },
            "candidates": [],
            "roots": [],
            "rejected": [],
            "is_target_proof": False,
        }

    formed: list[dict] = []
    roots: list[dict] = []
    rejected: list[dict] = []
    reason_counts: dict[str, int] = defaultdict(int)
    seen_bases: set[tuple[int, int]] = set()
    ignored_non_file_offset = 0
    scalar_count = 0

    for source in sorted(
        source_candidates,
        key=lambda row: (
            _number(row.get("object_base")) if _number(row.get("object_base")) is not None else -1,
            _number(row.get("element_width_bytes")) if _number(row.get("element_width_bytes")) is not None else -1,
            str(row.get("candidate_id") or ""),
        ),
    ):
        base = _number(source.get("object_base"))
        width = _number(source.get("element_width_bytes"))
        candidate_id = str(source.get("candidate_id") or "")
        address_space = str(source.get("address_space") or "unknown")
        alias_ids = sorted({str(x) for x in (source.get("ram_alias_ids") or []) if x})
        if address_space != "file_offset":
            ignored_non_file_offset += 1
            continue

        def reject(reason: str, *, details: Optional[dict] = None) -> None:
            reason_counts[reason] += 1
            rejected.append({
                "source_candidate_id": candidate_id,
                "object_base": base,
                "object_base_hex": f"0x{base:06X}" if base is not None else None,
                "element_width_bytes": width,
                "address_space": address_space,
                "reason_code": reason,
                "reason_confidence": "proven",
                "details": details or {},
                "is_target_proof": False,
            })

        if base is None or width not in (1, 2):
            reject("unsupported_base_or_element_width")
            continue
        if not alias_ids:
            reject("missing_explicit_ram_alias_identity")
            continue
        if (base, width) in seen_bases:
            reject("duplicate_reader_candidate_key")
            continue
        seen_bases.add((base, width))
        if base < 0 or base + width > len(rom):
            reject("scalar_or_base_access_out_of_bounds")
            continue
        if base in helper_bases:
            reject("already_discovered_by_helper_scan")
            continue

        obs_rows = [
            observations_by_id[oid]
            for oid in (source.get("observations") or [])
            if str(oid) in observations_by_id
        ]
        obs_rows = [
            row for row in obs_rows
            if row.get("address_space") == "file_offset"
            and row.get("ram_alias_id") in alias_ids
            and row.get("ram_alias_translation_basis") == "explicit_rom_ea_to_file_offset_delta"
            and row.get("effective_ea") is not None
            and _number(row.get("element_width_bytes")) == width
        ]
        if not obs_rows:
            reject("no_resolved_effective_address_in_explicit_alias_domain")
            continue

        signedness_values = sorted({
            str(row.get("element_signedness") or "").lower()
            for row in obs_rows
        } - {""})
        if len(signedness_values) != 1 or signedness_values[0] not in ("signed", "unsigned"):
            reject(
                "reader_signedness_not_consistent",
                details={"signedness_values": signedness_values},
            )
            continue
        signedness = signedness_values[0]
        storage = ("int8" if width == 1 else "int16") if signedness == "signed" else (
            "uint8" if width == 1 else "uint16"
        )

        observed_offsets = sorted({
            _number(row.get("byte_offset_from_base"))
            for row in obs_rows
            if _number(row.get("byte_offset_from_base")) is not None
        })
        reader_sites = sorted({
            _number(row.get("reader_pc"))
            for row in obs_rows
            if _number(row.get("reader_pc")) is not None
        })
        access_modes = sorted({str(row.get("addressing_mode") or "unknown") for row in obs_rows})
        observation_ids = sorted({str(row.get("observation_id") or "") for row in obs_rows})
        load_extensions = sorted({str(row.get("load_extension") or "") for row in obs_rows if row.get("load_extension")})
        min_span = max(observed_offsets) + width if observed_offsets else None

        if (
            str(source.get("discovery_class") or "") == "DIRECT_POINTER_READ"
            and observed_offsets == [0]
            and all(_number(row.get("effective_ea")) == base for row in obs_rows)
        ):
            if len(obs_rows) < min_scalar_observations:
                reject(
                    "insufficient_scalar_observation_count",
                    details={
                        "observation_count": len(obs_rows),
                        "required_observations": min_scalar_observations,
                        "reader_sites": [f"0x{x:05X}" for x in reader_sites],
                    },
                )
                continue
            if len(reader_sites) < min_scalar_reader_sites:
                reject(
                    "insufficient_scalar_reader_sites",
                    details={
                        "reader_site_count": len(reader_sites),
                        "required_reader_sites": min_scalar_reader_sites,
                    },
                )
                continue
            byte_length = width
            end = base + byte_length
            payload = rom[base:end]
            payload_sha = _sha256(payload)
            evidence = {
                "basis": "explicit_ram_alias_translated_resolved_direct_pointer_reads",
                "source_direct_reader_candidate_id": candidate_id,
                "source_observation_ids": observation_ids,
                "reader_sites": [f"0x{x:05X}" for x in reader_sites],
                "reader_site_count": len(reader_sites),
                "observation_count": len(obs_rows),
                "observed_offsets": observed_offsets,
                "element_width_bytes": width,
                "element_signedness_observed": signedness,
                "load_extensions_observed": load_extensions,
                "addressing_modes_observed": access_modes,
                "ram_alias_ids": alias_ids,
                "translation_basis": "explicit_rom_ea_to_file_offset_delta",
                "candidate_byte_length": byte_length,
                "candidate_extent_status": "observed_scalar_load_width_only",
                "complete_object_extent_proven": False,
                "axes_transferred": False,
                "physical_semantics": "UNRESOLVED",
                "semantic_equivalence_asserted": False,
                "is_target_proof": False,
            }
            geometry = {
                "geometry_id": f"0x{base:06X}:DR-SCALAR",
                "helper_kind": "DIRECT_READER_SCALAR",
                "element_type": storage,
                "dim1": 1,
                "dim2": 1,
                "byte_length": byte_length,
                "end_exclusive": end,
                "in_bounds": True,
                "payload_sha256": payload_sha,
                "distinct_byte_values": len(set(payload)),
                "axes": [],
                "call_pcs": [],
                "call_ids": [],
                "geometry_status": "observed_scalar_load_width_only",
                "complete_extent_proven": False,
            }
            span = {
                "start": base,
                "start_hex": f"0x{base:06X}",
                "end_exclusive": end,
                "end_exclusive_hex": f"0x{end:06X}",
                "byte_length": byte_length,
                "count": 1,
                "element_width_bytes": width,
                "element_type": storage,
                "distinct_byte_values": len(set(payload)),
                "sha256": payload_sha,
                "in_bounds": True,
                "status": "observed_scalar_load_width_only",
                "complete_extent_proven": False,
            }
            stable = f"{target_sha[:12]}:{base:06X}:{width}:DIRECT_READER_SCALAR"
            formed.append({
                "candidate_id": f"direct-reader:{stable}",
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
                "helper_kinds": ["DIRECT_READER_SCALAR"],
                "candidate_kind": "direct_reader_candidate",
                "discovery_class": "DIRECT_READER_SCALAR",
                "discovery_evidence": evidence,
                "evidence_class": "target_mapped_reader_candidate",
                "reader_sites": reader_sites,
                "extent_status": "observed_scalar_load_width_only",
                "complete_object_extent_proven": False,
                "physical_semantics": "UNRESOLVED",
                "semantic_equivalence_asserted": False,
                "is_target_proof": False,
            })
            scalar_count += 1
            continue

        if not observed_offsets:
            reject(
                "unresolved_effective_index_or_no_resolved_offsets",
                details={
                    "discovery_class": source.get("discovery_class"),
                    "observation_count": len(obs_rows),
                    "reader_sites": [f"0x{x:05X}" for x in reader_sites],
                },
            )
            continue
        if observed_offsets[0] != 0 or any(offset % width for offset in observed_offsets):
            reject(
                "vector_offsets_not_zero_based_and_element_aligned",
                details={"observed_offsets": observed_offsets, "element_width_bytes": width},
            )
            continue
        if len(observed_offsets) < min_vector_distinct_offsets:
            reject(
                "insufficient_distinct_vector_offsets",
                details={
                    "observed_offsets": observed_offsets,
                    "required_distinct_offsets": min_vector_distinct_offsets,
                    "reader_sites": [f"0x{x:05X}" for x in reader_sites],
                },
            )
            continue
        if len(reader_sites) < min_vector_reader_sites:
            reject(
                "insufficient_independent_vector_reader_sites",
                details={
                    "observed_offsets": observed_offsets,
                    "reader_sites": [f"0x{x:05X}" for x in reader_sites],
                    "required_reader_sites": min_vector_reader_sites,
                },
            )
            continue
        if min_span is None or min_span < width or min_span > max_vector_span_bytes:
            reject(
                "vector_minimum_observed_span_outside_limits",
                details={
                    "minimum_observed_span_bytes": min_span,
                    "max_vector_span_bytes": max_vector_span_bytes,
                },
            )
            continue
        if base + min_span > len(rom):
            reject("vector_minimum_observed_span_out_of_bounds")
            continue
        roots.append({
            "root_id": f"direct-reader-root:{target_sha[:12]}:{base:06X}:{width}",
            "source_direct_reader_candidate_id": candidate_id,
            "base": base,
            "base_hex": f"0x{base:06X}",
            "address": base,
            "address_hex": f"0x{base:06X}",
            "address_space": "file_offset",
            "element_width_bytes": width,
            "element_type_hypothesis": storage,
            "reader_sites": [f"0x{x:05X}" for x in reader_sites],
            "reader_site_count": len(reader_sites),
            "observation_ids": observation_ids,
            "observation_count": len(obs_rows),
            "observed_offsets": observed_offsets,
            "minimum_observed_span_bytes": min_span,
            "root_status": "sparse_reader_root_lower_bound_only",
            "complete_object_extent_proven": False,
            "geometry_synthesized": False,
            "axes_transferred": False,
            "semantic_equivalence_asserted": False,
            "is_target_proof": False,
        })

    formed.sort(key=lambda row: (row["base"], row["candidate_id"]))
    roots.sort(key=lambda row: (row["base"], row["root_id"]))
    return {
        "schema": "sh705x-alias-reader-candidate-discovery-v1",
        "target_rom_sha256": target_sha,
        "configuration": config,
        "summary": {
            "source_reader_candidate_count": len(source_candidates),
            "source_reader_observation_count": len(source_observations),
            "explicit_file_offset_alias_reader_candidate_count": sum(
                row.get("address_space") == "file_offset" and bool(row.get("ram_alias_ids"))
                for row in source_candidates
            ),
            "formed_scalar_candidate_count": scalar_count,
            "formed_vector_root_count": len(roots),
            "formed_candidate_count": len(formed),
            "rejected_reader_candidate_count": len(rejected),
            "ignored_non_file_offset_candidate_count": ignored_non_file_offset,
            "rejection_reason_counts": dict(sorted(reason_counts.items())),
            "known_good_anchor_input": False,
        },
        "candidates": formed,
        "roots": roots,
        "rejected": rejected,
        "is_target_proof": False,
    }


__all__ = ["discover_alias_reader_candidates"]
