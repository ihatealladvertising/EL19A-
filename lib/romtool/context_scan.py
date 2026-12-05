"""Deterministic run-level composition for the context-aware SH705x scanner.

This module consumes already-produced scanner/catalogue and optional evidence
results. It does not load ROMs, scan code, parse A2L/XML, or promote donor
metadata. The command-line adapter owns those execution tasks.
"""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import os
import platform
import tempfile
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional, Sequence

RUN_DOSSIER_SCHEMA = "context-aware-sh705x-run-dossier-v1"
RUN_MANIFEST_SCHEMA = "context-aware-sh705x-run-manifest-v1"


def canonical_json(value: Any) -> str:
    """Return the canonical JSON representation used for deterministic IDs."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_json(value: Any) -> str:
    return sha256_bytes(canonical_json(value).encode("utf-8"))


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def atomic_write_json(path: str | Path, value: Any) -> dict[str, Any]:
    """Atomically write canonical pretty JSON and return its path/hash/size."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    fd, temp_name = tempfile.mkstemp(prefix=target.name + ".", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, target)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise
    return {
        "path": str(target),
        "sha256": sha256_bytes(payload),
        "size_bytes": len(payload),
    }



def atomic_write_gzip_json(path: str | Path, value: Any) -> dict[str, Any]:
    """Atomically write deterministic gzip-compressed pretty JSON.

    Both compressed and canonical uncompressed SHA-256/size are returned so
    the run manifest can verify the published file and its decoded content.
    """
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    buffer = io.BytesIO()
    with gzip.GzipFile(fileobj=buffer, mode="wb", filename="", mtime=0, compresslevel=9) as stream:
        stream.write(payload)
    compressed = buffer.getvalue()
    fd, temp_name = tempfile.mkstemp(prefix=target.name + ".", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(compressed)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, target)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise
    return {
        "path": str(target),
        "sha256": sha256_bytes(compressed),
        "size_bytes": len(compressed),
        "compression": "gzip",
        "uncompressed_sha256": sha256_bytes(payload),
        "uncompressed_size_bytes": len(payload),
    }

def source_record(
    source_id: str,
    path: str | Path,
    *,
    evidence_class: str,
    required: bool = False,
    expected_sha256: str = "",
    availability_state: Optional[str] = None,
    reason: str = "",
) -> dict[str, Any]:
    """Describe an input source, distinguishing missing/stale from available."""
    source_path = Path(path)
    observed = sha256_file(source_path) if source_path.is_file() else ""
    expected = str(expected_sha256 or "").strip().lower()
    if availability_state is not None:
        state = str(availability_state)
    elif not source_path.is_file():
        state = "unavailable"
        reason = reason or ("required_source_missing" if required else "optional_source_not_present")
    elif expected and observed != expected:
        state = "unavailable"
        reason = reason or "source_hash_mismatch"
    else:
        state = "available"
    if state not in {"available", "unavailable", "not_requested"}:
        raise ValueError("availability_state must be available, unavailable, or not_requested")
    if state == "available" and not observed:
        raise ValueError("available source must exist and have an observed SHA-256")
    return {
        "source_id": str(source_id),
        "path": str(source_path),
        "availability_state": state,
        "required": bool(required),
        "evidence_class": str(evidence_class),
        "expected_sha256": expected or None,
        "observed_sha256": observed or None,
        "size_bytes": source_path.stat().st_size if source_path.is_file() else None,
        "reason": str(reason or ""),
    }


def _provider_dict(provider: Any) -> dict[str, Any]:
    if hasattr(provider, "to_dict") and callable(provider.to_dict):
        result = provider.to_dict()
    elif isinstance(provider, Mapping):
        result = dict(provider)
    else:
        raise TypeError("provider result must be a mapping or expose to_dict()")
    state = result.get("availability_state")
    if state not in {"available", "unavailable", "not_requested"}:
        raise ValueError("provider result has invalid availability_state")
    return result


def _int_or_none(value: Any) -> Optional[int]:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _cross_rom_rows(
    comparison: Optional[Mapping[str, Any]],
    target_sha256: str,
    address: int,
) -> dict[str, list[dict[str, Any]]]:
    """Select comparison rows where the target ROM is explicitly endpoint A."""
    result = {"table_pairs": [], "axis_matches": []}
    if not isinstance(comparison, Mapping):
        return result
    for pair in comparison.get("pairwise_comparisons", []) or []:
        if str(pair.get("sha256_a") or "").lower() != target_sha256.lower():
            continue
        for row in pair.get("table_pairs", []) or []:
            if _int_or_none(row.get("table_a")) == address:
                result["table_pairs"].append(dict(row))
        for row in pair.get("axis_matches", []) or []:
            addr_a = row.get("address_a")
            if _int_or_none(addr_a) == address or str(row.get("address_a_hex") or "").lower() == f"0x{address:05x}":
                result["axis_matches"].append(dict(row))
    result["table_pairs"].sort(key=lambda row: (
        str(row.get("rom_b") or ""), str(row.get("stratum") or ""),
        _int_or_none(row.get("table_b")) or -1,
    ))
    result["axis_matches"].sort(key=lambda row: (
        str(row.get("rom_b") or ""), str(row.get("address_b_hex") or ""),
        str(row.get("type") or ""), _int_or_none(row.get("count")) or -1,
    ))
    return result


def build_run_dossier(
    *,
    target: Mapping[str, Any],
    catalogue: Mapping[str, Any],
    stages: Mapping[str, Any],
    sources: Iterable[Mapping[str, Any]] = (),
    reference_matches: Optional[Mapping[str, Any]] = None,
    masterrom_resolution: Optional[Mapping[str, Any]] = None,
    cross_rom_comparison: Optional[Mapping[str, Any]] = None,
    provider_results: Iterable[Any] = (),
    artifacts: Iterable[Mapping[str, Any]] = (),
    warnings: Iterable[str] = (),
    errors: Iterable[str] = (),
) -> dict[str, Any]:
    """Build a whole-run, per-candidate evidence dossier without semantic scoring.

    Candidate structural fields and every per-call observation remain separate.
    Donor, catalogue, heuristic and cross-ROM evidence are retained in their
    own typed sections and are never turned into target proof.
    """
    candidates = list(catalogue.get("candidates") or [])
    axes = list(catalogue.get("axes") or [])
    observations = list(catalogue.get("observations") or [])
    axes_by_id = {str(row.get("axis_id")): row for row in axes if row.get("axis_id")}
    observations_by_base: dict[int, list[dict[str, Any]]] = {}
    for observation in observations:
        base = _int_or_none(observation.get("base"))
        if base is not None:
            observations_by_base.setdefault(base, []).append(dict(observation))

    ref_candidates = {}
    if isinstance(reference_matches, Mapping):
        ref_candidates = dict(reference_matches.get("candidates") or {})

    target_sha = str(target.get("decoded_rom_sha256") or "").lower()
    candidate_records: list[dict[str, Any]] = []
    unresolved_observations: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []

    for observation in observations:
        if _int_or_none(observation.get("base")) is None:
            unresolved_observations.append(dict(observation))

    for candidate in sorted(candidates, key=lambda row: (
        str(row.get("address_space") or ""),
        _int_or_none(row.get("base")) if _int_or_none(row.get("base")) is not None else -1,
        str(row.get("candidate_id") or ""),
    )):
        base = _int_or_none(candidate.get("base"))
        base_hex = str(candidate.get("base_hex") or "")
        linked_axes = []
        seen_axis_ids = set()
        for link in candidate.get("axis_links") or []:
            axis_id = str(link.get("axis_id") or "")
            if axis_id and axis_id in axes_by_id and axis_id not in seen_axis_ids:
                linked_axes.append({
                    "role": link.get("role", ""),
                    "axis": dict(axes_by_id[axis_id]),
                })
                seen_axis_ids.add(axis_id)

        reference = dict(ref_candidates.get(base_hex) or {})
        cross_rom = _cross_rom_rows(cross_rom_comparison, target_sha, base) if base is not None else {
            "table_pairs": [], "axis_matches": [],
        }
        record = {
            "candidate_id": candidate.get("candidate_id", ""),
            "identity_key": candidate.get("identity_key"),
            "address": {
                "base": base,
                "base_hex": base_hex,
                "address_space": candidate.get("address_space", ""),
                "ea": candidate.get("ea"),
                "file_offset": candidate.get("file_offset"),
            },
            "target_structure": dict(candidate),
            "target_observations": sorted(
                observations_by_base.get(base, []),
                key=lambda row: (
                    str(row.get("call_pc_hex") or ""),
                    str(row.get("call_form") or ""),
                ),
            ) if base is not None else [],
            "axis_evidence": linked_axes,
            "reference_evidence": reference,
            "masterrom_context_ref": {
                "resolution_status": (masterrom_resolution or {}).get("resolution_status", "NOT_REQUESTED"),
                "image_id": (masterrom_resolution or {}).get("image_id"),
                "decoded_rom_sha256": (masterrom_resolution or {}).get("decoded_rom_sha256"),
                "candidate_application_ids": list((masterrom_resolution or {}).get("candidate_application_ids") or []),
                "candidate_master_rom_ids": list((masterrom_resolution or {}).get("candidate_master_rom_ids") or []),
                "application_disposition": (masterrom_resolution or {}).get("application_disposition"),
                "context_sha256": (masterrom_resolution or {}).get("context_sha256"),
            },
            "cross_rom_evidence": cross_rom,
            "evidence_boundary": {
                "structural_candidate_class": candidate.get("evidence_class", "target"),
                "donor_matches_are_target_proof": False,
                "cross_rom_semantic_equivalence_asserted": False,
                "physical_units_or_conversions_promoted": False,
            },
        }
        candidate_records.append(record)

        for field in ("geometry_conflict", "axis1_conflict", "axis2_conflict"):
            if candidate.get(field):
                conflicts.append({
                    "candidate_id": candidate.get("candidate_id", ""),
                    "address_hex": base_hex,
                    "conflict_type": field,
                    "variants": candidate.get({
                        "geometry_conflict": "geometry_variants",
                        "axis1_conflict": "axis1_variants",
                        "axis2_conflict": "axis2_variants",
                    }[field], []),
                })
        if reference.get("conflicts"):
            conflicts.append({
                "candidate_id": candidate.get("candidate_id", ""),
                "address_hex": base_hex,
                "conflict_type": "reference_index_conflicts",
                "variants": list(reference["conflicts"]),
            })

    providers = [_provider_dict(value) for value in provider_results]
    providers.sort(key=lambda row: str(row.get("provider_id") or ""))
    source_rows = [dict(row) for row in sources]
    source_rows.sort(key=lambda row: str(row.get("source_id") or ""))
    stage_rows = {str(k): dict(v) if isinstance(v, Mapping) else {"status": str(v)}
                  for k, v in sorted(stages.items())}
    artifact_rows = [dict(row) for row in artifacts]
    artifact_rows.sort(key=lambda row: str(row.get("path") or ""))
    warning_rows = sorted({str(value) for value in warnings})
    error_rows = sorted({str(value) for value in errors})

    summary = {
        "candidate_count": len(candidate_records),
        "axis_count": len(axes),
        "observation_count": len(observations),
        "resolved_observation_count": len(observations) - len(unresolved_observations),
        "unresolved_observation_count": len(unresolved_observations),
        "geometry_or_axis_conflict_count": sum(1 for row in conflicts if row.get("conflict_type") in {"geometry_conflict", "axis1_conflict", "axis2_conflict"}),
        "reference_conflict_count": sum(1 for row in conflicts if row.get("conflict_type") == "reference_index_conflicts"),
        "reference_candidate_count": len(ref_candidates),
        "reference_candidate_hit_count": sum(
            1 for row in ref_candidates.values()
            if any(row.get(key) for key in (
                "xml_address_hits", "a2l_same_address_hits", "payload_hits", "cross_arch_shape_hits"
            ))
        ),
        "provider_count": len(providers),
        "provider_unavailable_count": sum(
            1 for row in providers if row.get("availability_state") == "unavailable"
        ),
        "stage_count": len(stage_rows),
        "stage_failed_count": sum(1 for row in stage_rows.values() if row.get("status") == "failed"),
    }

    dossier = {
        "schema": RUN_DOSSIER_SCHEMA,
        "output_schema_version": "1.0.0",
        "target": dict(target),
        "summary": summary,
        "stages": stage_rows,
        "sources": source_rows,
        "candidate_evidence": candidate_records,
        "unresolved_observations": sorted(unresolved_observations, key=lambda row: (
            str(row.get("call_pc_hex") or ""), str(row.get("resolution_status") or "")
        )),
        "conflicts": sorted(conflicts, key=lambda row: (
            str(row.get("address_hex") or ""), str(row.get("candidate_id") or ""),
            str(row.get("conflict_type") or ""),
        )),
        "reference_index_summary": {
            "schema": (reference_matches or {}).get("schema") if reference_matches else None,
            "target_rom_sha256": (reference_matches or {}).get("target_rom_sha256") if reference_matches else None,
            "target_fid": (reference_matches or {}).get("target_fid") if reference_matches else None,
            "code_twin_match_count": len((reference_matches or {}).get("code_twin_matches") or []),
            "candidate_count": len(ref_candidates),
            "evidence_class": "donor",
            "is_target_proof": False,
        },
        "masterrom_image_context": dict(masterrom_resolution or {
            "resolution_status": "NOT_REQUESTED",
            "reason": "No hash-validated MasterROM application-context JSON was supplied",
            "evidence_class": "catalogue",
        }),
        "cross_rom_comparison": dict(cross_rom_comparison or {
            "status": "not_requested",
            "reason": "No explicit --compare-rom inputs were supplied",
            "semantic_equivalence_asserted": False,
            "is_target_proof": False,
        }),
        "providers": providers,
        "artifacts": artifact_rows,
        "warnings": warning_rows,
        "errors": error_rows,
        "evidence_policy": {
            "candidate_structure_source": "target ROM scan",
            "donor_and_a2l_xml_matches": "hypotheses only; is_target_proof=False",
            "masterrom_context": "exact decoded-ROM image identity; catalogue application metadata only",
            "cross_rom_comparison": "comparison evidence only; semantic_equivalence_asserted=False",
            "missing_optional_inputs": "explicit unavailable or not-requested state, never treated as zero matches",
            "aggregate_confidence_score": "not produced",
        },
    }
    dossier["deterministic_id"] = sha256_json(dossier)
    return dossier


def build_run_manifest(
    *,
    target: Mapping[str, Any],
    tool_sources: Iterable[Mapping[str, Any]],
    sources: Iterable[Mapping[str, Any]],
    stages: Mapping[str, Any],
    artifacts: Iterable[Mapping[str, Any]],
    command_line: Sequence[str],
    working_directory: str,
    exit_status: int,
    logs: Optional[Mapping[str, str]] = None,
    warnings: Iterable[str] = (),
    errors: Iterable[str] = (),
) -> dict[str, Any]:
    """Build a deterministic execution manifest for successful or failed runs."""
    manifest = {
        "schema": RUN_MANIFEST_SCHEMA,
        "python_version": platform.python_version(),
        "working_directory": str(working_directory),
        "command_line": [str(value) for value in command_line],
        "exit_status": int(exit_status),
        "run_status": "success" if int(exit_status) == 0 else "failure",
        "target": dict(target),
        "tool_sources": sorted(
            [dict(row) for row in tool_sources],
            key=lambda row: str(row.get("path") or ""),
        ),
        "sources": sorted(
            [dict(row) for row in sources],
            key=lambda row: str(row.get("source_id") or ""),
        ),
        "stages": {
            str(key): dict(value) if isinstance(value, Mapping) else {"status": str(value)}
            for key, value in sorted(stages.items())
        },
        "artifacts": sorted(
            [dict(row) for row in artifacts],
            key=lambda row: str(row.get("path") or ""),
        ),
        "logs": {str(k): str(v) for k, v in sorted((logs or {}).items())},
        "warnings": sorted({str(value) for value in warnings}),
        "errors": sorted({str(value) for value in errors}),
        "manifest_policy": {
            "deterministic": True,
            "timestamps_included": False,
            "manifest_self_hash": "omitted to avoid recursive hashing",
            "all_artifacts_except_this_manifest_are_hash_pinned": True,
        },
    }
    manifest["deterministic_id"] = sha256_json(manifest)
    return manifest


__all__ = [
    "RUN_DOSSIER_SCHEMA",
    "RUN_MANIFEST_SCHEMA",
    "canonical_json",
    "sha256_bytes",
    "sha256_json",
    "sha256_file",
    "atomic_write_json",
    "atomic_write_gzip_json",
    "source_record",
    "build_run_dossier",
    "build_run_manifest",
]
