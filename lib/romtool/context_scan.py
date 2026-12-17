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


def _stable_command_line(values: Sequence[Any]) -> list[str]:
    """Normalize only the output-directory argument in a recorded invocation."""
    source = [str(value) for value in values]
    result: list[str] = []
    index = 0
    while index < len(source):
        value = source[index]
        if value == "--out-dir":
            result.append(value)
            if index + 1 < len(source):
                result.append("<OUTPUT_DIR>")
                index += 2
                continue
        elif value.startswith("--out-dir="):
            result.append("--out-dir=<OUTPUT_DIR>")
            index += 1
            continue
        result.append(value)
        index += 1
    return result


def stable_identity_sha256(value: Any) -> str:
    """Hash semantic run content, excluding execution-location metadata."""
    def identity_view(item: Any) -> Any:
        if isinstance(item, Mapping):
            result = {}
            for key, child in item.items():
                key_text = str(key)
                if key_text in {"deterministic_id", "working_directory"}:
                    continue
                if key_text == "command_line" and isinstance(child, (list, tuple)):
                    child = _stable_command_line(child)
                result[key_text] = identity_view(child)
            return result
        if isinstance(item, (list, tuple)):
            return [identity_view(child) for child in item]
        return item

    return sha256_json(identity_view(value))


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



def _reader_trace_int(value: Any) -> Optional[int]:
    """Parse an explicit integer/hex address without guessing an address domain."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    text = str(value).strip()
    if not text:
        return None
    try:
        return int(text, 16 if text.lower().startswith("0x") else 10)
    except ValueError:
        return None


def _reader_trace_records(document: Any) -> list[dict[str, Any]]:
    """Normalize supported reader-trace document containers into individual records."""
    if isinstance(document, Mapping):
        if isinstance(document.get("target_object"), Mapping) and isinstance(document.get("call_ref"), Mapping):
            return [dict(document)]
        for key in ("reader_records", "records", "traces", "rows"):
            rows = document.get(key)
            if isinstance(rows, list):
                return [dict(row) for row in rows if isinstance(row, Mapping)]
        return []
    if isinstance(document, list):
        return [dict(row) for row in document if isinstance(row, Mapping)]
    return []


def _reader_trace_reconciliation(
    providers: Sequence[Mapping[str, Any]],
    target_sha256: str,
    candidates: Sequence[Mapping[str, Any]],
) -> Optional[dict[str, Any]]:
    """Reconcile reader records using same-space identity or a bounded object-local crosswalk.

    For rom_ea -> file_offset, a join requires exact target-ROM identity, the same
    caller PC and helper EA observed by the scanner, and an exact object extent +
    payload hash match against one unique target candidate span. This does not
    assert a global EA/file-offset map or physical semantics.
    """
    provider = next(
        (row for row in providers if row.get("provider_id") == "sh705x.reader_trace"),
        None,
    )
    if provider is None or provider.get("availability_state") == "not_requested":
        return None
    source_paths = [str(value) for value in (provider.get("source_paths") or [])]
    if provider.get("availability_state") != "available":
        return {
            "schema": "sh705x-reader-trace-candidate-reconciliation-v1",
            "status": "SOURCE_UNAVAILABLE",
            "reason": str(provider.get("reason") or "reader-trace provider unavailable"),
            "target_rom_sha256": str(target_sha256 or "").lower() or None,
            "row_count": None,
            "matched_record_count": 0,
            "unmatched_record_count": None,
            "available_but_unattached_count": None,
            "summary": {"source_unavailable": 1},
            "records": [],
            "candidate_attachments": {},
            "evidence_policy": {
                "is_target_proof": False,
                "physical_units_or_conversions_promoted": False,
            },
        }

    payload = provider.get("payload") or {}
    raw_records: list[tuple[str, dict[str, Any]]] = []
    if isinstance(payload, Mapping):
        for source_name, document in sorted(payload.items(), key=lambda item: str(item[0])):
            for record in _reader_trace_records(document):
                raw_records.append((str(source_name), record))

    target_sha = str(target_sha256 or "").lower()
    candidate_index: dict[tuple[str, int], list[Mapping[str, Any]]] = {}
    candidate_numeric_index: dict[int, list[tuple[str, Mapping[str, Any]]]] = {}
    for candidate in candidates:
        space = str(candidate.get("address_space") or (candidate.get("identity_key") or {}).get("address_space") or "").strip().lower()
        if not space:
            continue
        if space == "rom_ea":
            address_value = candidate.get("ea")
            if address_value is None:
                address_value = candidate.get("base")
        elif space == "file_offset":
            address_value = candidate.get("file_offset")
            if address_value is None:
                address_value = candidate.get("base")
        else:
            address_value = candidate.get(space)
            if address_value is None:
                address_value = candidate.get("base")
        address = _reader_trace_int(address_value)
        if address is None:
            continue
        candidate_index.setdefault((space, address), []).append(candidate)
        candidate_numeric_index.setdefault(address, []).append((space, candidate))

    attachments: dict[str, list[dict[str, Any]]] = {}
    rows: list[dict[str, Any]] = []
    counts: dict[str, int] = {}
    for source_name, record in raw_records:
        target_object = record.get("target_object")
        target_object = target_object if isinstance(target_object, Mapping) else record
        call_ref = record.get("call_ref")
        call_ref = call_ref if isinstance(call_ref, Mapping) else record
        artifact = record.get("artifact")
        artifact = artifact if isinstance(artifact, Mapping) else {}
        record_sha = str(
            artifact.get("decoded_sha256")
            or record.get("target_rom_sha256")
            or record.get("decoded_rom_sha256")
            or record.get("rom_sha256")
            or ""
        ).lower()
        space = str(
            target_object.get("address_space")
            or record.get("address_space")
            or record.get("address_domain")
            or ""
        ).strip().lower()
        if space == "rom_ea":
            address_value = target_object.get("ea")
            if address_value is None:
                address_value = target_object.get("target_ea")
            if address_value is None:
                address_value = target_object.get("address")
        elif space == "file_offset":
            address_value = target_object.get("file_offset")
            if address_value is None:
                address_value = target_object.get("offset")
            if address_value is None:
                address_value = target_object.get("address")
        else:
            address_value = target_object.get("address")
        address = _reader_trace_int(address_value)
        candidate_ids: list[str] = []
        if not target_sha or not record_sha:
            status = "TARGET_ROM_IDENTITY_MISSING"
        elif record_sha != target_sha:
            status = "TARGET_ROM_HASH_MISMATCH"
        elif not space or address is None:
            status = "ADDRESS_IDENTITY_INCOMPLETE"
        else:
            matched = candidate_index.get((space, address), [])
            call_pc = _reader_trace_int(call_ref.get("call_pc"))
            helper_ea = _reader_trace_int(call_ref.get("helper_ea"))
            byte_extent = _reader_trace_int(target_object.get("byte_extent"))
            payload_sha = str(target_object.get("payload_sha256") or "").lower()
            address_translation = None

            if matched:
                status = "MATCHED_SAME_SPACE_ADDRESS"
                for candidate in matched:
                    candidate_id = str(candidate.get("candidate_id") or "")
                    if candidate_id:
                        candidate_ids.append(candidate_id)
            elif space == "rom_ea":
                # Resolve this object only. Do not assume a global identity map
                # between disassembler EAs and decoded-file offsets.
                crosswalk_matches: list[tuple[Mapping[str, Any], int]] = []
                if call_pc is not None and helper_ea is not None and byte_extent and len(payload_sha) == 64:
                    for candidate in candidates:
                        candidate_space = str(
                            candidate.get("address_space")
                            or (candidate.get("identity_key") or {}).get("address_space")
                            or ""
                        ).strip().lower()
                        identity = candidate.get("identity_key") or {}
                        if (
                            candidate_space != "file_offset"
                            or str(identity.get("decoded_rom_sha256") or "").lower() != target_sha
                            or str(candidate.get("evidence_class") or "") != "target"
                        ):
                            continue

                        candidate_calls = {
                            value for value in (
                                _reader_trace_int(item) for item in (candidate.get("call_pcs") or [])
                            ) if value is not None
                        }
                        candidate_helpers = {
                            value for value in (
                                _reader_trace_int(item) for item in (candidate.get("helper_addresses") or [])
                            ) if value is not None
                        }
                        if call_pc not in candidate_calls or helper_ea not in candidate_helpers:
                            continue

                        file_offset = _reader_trace_int(
                            candidate.get("file_offset")
                            if candidate.get("file_offset") is not None
                            else candidate.get("base")
                        )
                        if file_offset is None:
                            continue
                        for span in candidate.get("spans") or []:
                            if not isinstance(span, Mapping):
                                continue
                            span_start = _reader_trace_int(span.get("start"))
                            span_end = _reader_trace_int(span.get("end_exclusive"))
                            span_extent = _reader_trace_int(span.get("byte_length"))
                            if span_extent is None and span_start is not None and span_end is not None:
                                span_extent = span_end - span_start
                            span_sha = str(span.get("sha256") or span.get("payload_sha256") or "").lower()
                            if (
                                span_start == file_offset
                                and span_extent == byte_extent
                                and span_sha == payload_sha
                                and span_end == file_offset + byte_extent
                            ):
                                crosswalk_matches.append((candidate, file_offset))
                                break

                unique_matches = {
                    (str(candidate.get("candidate_id") or ""), file_offset): (candidate, file_offset)
                    for candidate, file_offset in crosswalk_matches
                }
                if len(unique_matches) == 1:
                    (candidate_id, file_offset), (candidate, _offset) = next(iter(unique_matches.items()))
                    status = "MATCHED_CALLSITE_ANCHORED_CONTENT_CROSSWALK"
                    if candidate_id:
                        candidate_ids.append(candidate_id)
                    address_translation = {
                        "status": "OBJECT_LOCAL_VERIFIED",
                        "source_address_space": "rom_ea",
                        "source_address": address,
                        "target_address_space": "file_offset",
                        "target_address": file_offset,
                        "target_address_hex": "0x{:X}".format(file_offset),
                        "offset_delta": file_offset - address,
                        "numeric_address_equality_observed": file_offset == address,
                        "numeric_address_equality_used_as_join_basis": False,
                        "basis": [
                            "exact decoded-ROM SHA-256 identity",
                            "exact caller-PC match to target scanner observation",
                            "exact helper-EA match to target scanner helper",
                            "exact object byte extent",
                            "exact object payload SHA-256",
                            "unique matching target candidate span after all anchors",
                        ],
                        "scope": "single reader object span only",
                        "global_rom_ea_to_file_offset_map_asserted": False,
                        "physical_semantics_promoted": False,
                    }
                elif len(unique_matches) > 1:
                    status = "AMBIGUOUS_CALLSITE_ANCHORED_CONTENT_CROSSWALK"
                elif candidate_numeric_index.get(address):
                    status = "ADDRESS_SPACE_MISMATCH"
                else:
                    status = "NO_SCANNER_COUNTERPART"
            elif candidate_numeric_index.get(address):
                status = "ADDRESS_SPACE_MISMATCH"
            else:
                status = "NO_SCANNER_COUNTERPART"

            if candidate_ids:
                attachment = {
                    "source_name": source_name,
                    "trace_id": record.get("trace_id"),
                    "address_space": space,
                    "target_address": address,
                    "target_address_hex": "0x{:X}".format(address),
                    "mapped_address_space": address_translation.get("target_address_space") if address_translation else space,
                    "mapped_address": address_translation.get("target_address") if address_translation else address,
                    "address_translation": address_translation,
                    "call_pc": call_pc,
                    "helper_ea": helper_ea,
                    "byte_extent": byte_extent,
                    "payload_sha256": payload_sha or None,
                    "join_status": status,
                    "is_target_proof": False,
                    "physical_units_or_conversions_promoted": False,
                }
                for candidate_id in candidate_ids:
                    attachments.setdefault(candidate_id, []).append(attachment)

        rows.append({
            "source_name": source_name,
            "trace_id": record.get("trace_id"),
            "target_rom_sha256": record_sha or None,
            "address_space": space or None,
            "target_address": address,
            "target_address_hex": "0x{:X}".format(address) if address is not None else None,
            "byte_extent": _reader_trace_int(target_object.get("byte_extent")),
            "payload_sha256": target_object.get("payload_sha256"),
            "call_pc": _reader_trace_int(call_ref.get("call_pc")),
            "helper_ea": _reader_trace_int(call_ref.get("helper_ea")),
            "join_status": status,
            "candidate_ids": sorted(set(candidate_ids)),
            "address_translation": address_translation,
            "evidence_class": str(provider.get("evidence_class") or "heuristic"),
            "is_target_proof": False,
            "physical_units_or_conversions_promoted": False,
        })
        counts[status] = counts.get(status, 0) + 1

    rows.sort(key=lambda row: (
        str(row.get("source_name") or ""),
        str(row.get("trace_id") or ""),
        str(row.get("call_pc") or ""),
    ))
    for values in attachments.values():
        values.sort(key=lambda row: (
            str(row.get("source_name") or ""),
            str(row.get("trace_id") or ""),
            int(row.get("call_pc") or -1),
        ))
    matched_statuses = {
        "MATCHED_SAME_SPACE_ADDRESS",
        "MATCHED_CALLSITE_ANCHORED_CONTENT_CROSSWALK",
    }
    matched_count = sum(count for status, count in counts.items() if status in matched_statuses)
    unmatched_count = len(rows) - matched_count
    return {
        "schema": "sh705x-reader-trace-candidate-reconciliation-v1",
        "status": "AVAILABLE",
        "reason": "",
        "target_rom_sha256": target_sha or None,
        "row_count": len(rows),
        "matched_record_count": matched_count,
        "unmatched_record_count": unmatched_count,
        "available_but_unattached_count": unmatched_count,
        "summary": dict(sorted(counts.items())),
        "records": rows,
        "candidate_attachments": attachments,
        "evidence_policy": {
            "evidence_class": "reader_trace",
            "join_basis": (
                "same-space exact target address, or object-local rom_ea-to-file_offset crosswalk "
                "anchored by target hash, exact call PC/helper, byte extent and payload SHA-256"
            ),
            "address_space_coercion": False,
            "object_local_crosswalk_allowed": True,
            "global_rom_ea_to_file_offset_map_asserted": False,
            "byte_extent_and_payload_hash_required_for_crosswalk": True,
            "is_target_proof": False,
            "physical_units_or_conversions_promoted": False,
        },
    }


def _corpus_lead_join_bundle(
    providers: Sequence[Mapping[str, Any]],
    target_sha256: str,
    candidates: Sequence[Mapping[str, Any]],
    axes: Sequence[Mapping[str, Any]],
) -> Optional[dict[str, Any]]:
    """Join the pinned Nissan corpus lead rows to same-role target objects only.

    Address coincidence across a table root and an axis is never treated as an
    exact match. Exact joins require file_offset identity, matching extent and
    matching payload SHA-256. All donor semantics remain hypotheses.
    """
    provider = next(
        (row for row in providers if row.get("provider_id") == "sh705x.variant_metadata"),
        None,
    )
    if provider is None:
        return None
    source_paths = [str(p) for p in (provider.get("source_paths") or [])]
    corpus_requested = any(
        Path(p).name in {
            "EL19A_V22_541ROM_319XML_TRANSITIVE_LEADS_V1.tsv",
            "NISSAN_RENAULT_CORPUS_AUTO_DEF_SWEEP_V1.manifest.json",
        }
        for p in source_paths
    )
    if provider.get("availability_state") != "available":
        if not corpus_requested:
            return None
        return {
            "schema": "nissan-v22-corpus-lead-reconciliation-v1",
            "status": "SOURCE_UNAVAILABLE",
            "reason": str(provider.get("reason") or "corpus lead provider unavailable"),
            "target_rom_sha256": str(target_sha256 or "").lower(),
            "row_count": 0,
            "summary": {"source_unavailable": 1},
            "rows": [],
            "evidence_policy": {
                "evidence_class": "donor",
                "is_target_proof": False,
                "semantic_equivalence_asserted": False,
            },
        }

    bundle = ((provider.get("payload") or {}).get("corpus_leads"))
    if not isinstance(bundle, Mapping):
        return None
    bundle_sha = str(bundle.get("target_rom_sha256") or "").lower()
    if not target_sha256 or bundle_sha != str(target_sha256).lower():
        return {
            "schema": "nissan-v22-corpus-lead-reconciliation-v1",
            "status": "SOURCE_UNAVAILABLE",
            "reason": "corpus manifest target-ROM SHA-256 does not match the scanned image",
            "target_rom_sha256": str(target_sha256 or "").lower(),
            "manifest_target_sha256": bundle_sha or None,
            "row_count": 0,
            "summary": {"source_unavailable": 1},
            "rows": [],
            "evidence_policy": {
                "evidence_class": "donor",
                "is_target_proof": False,
                "semantic_equivalence_asserted": False,
            },
        }

    candidates_by_address: dict[int, list[Mapping[str, Any]]] = {}
    for candidate in candidates:
        if str(candidate.get("address_space") or "") != "file_offset":
            continue
        address = _int_or_none(candidate.get("base"))
        if address is not None:
            candidates_by_address.setdefault(address, []).append(candidate)

    axes_by_address: dict[int, list[Mapping[str, Any]]] = {}
    for axis in axes:
        if str(axis.get("address_space") or "") != "file_offset":
            continue
        address = _int_or_none(axis.get("address"))
        if address is not None:
            axes_by_address.setdefault(address, []).append(axis)

    rows_out: list[dict[str, Any]] = []
    candidate_attachments: dict[str, list[dict[str, Any]]] = {}
    axis_attachments: dict[int, list[dict[str, Any]]] = {}
    counts = {
        "exact_table_matches": 0,
        "exact_axis_matches": 0,
        "address_only": 0,
        "extent_or_payload_conflict": 0,
        "no_scanner_counterpart": 0,
    }

    for row_index, original in enumerate(bundle.get("rows") or []):
        lead = dict(original)
        address_text = str(lead.get("addr") or "").strip()
        try:
            address = int(address_text, 0)
        except ValueError:
            address = None
        extent = _int_or_none(lead.get("bytes"))
        payload_sha = str(lead.get("payload_sha256") or "").strip().lower()
        role = str(lead.get("role") or "")
        join_targets: list[dict[str, Any]] = []
        attachment_candidate_ids: list[str] = []
        status = "NO_SCANNER_COUNTERPART"

        if address is not None and extent is not None and payload_sha and role == "V22_ROOT":
            same_role = candidates_by_address.get(address, [])
            other_role = axes_by_address.get(address, [])
            exact_candidates = []
            for candidate in same_role:
                variants = candidate.get("geometry_variants") or []
                if any(
                    _int_or_none(variant.get("byte_length")) == extent
                    and str(variant.get("payload_sha256") or "").lower() == payload_sha
                    for variant in variants
                ):
                    exact_candidates.append(candidate)
            if exact_candidates:
                status = "EXACT_TARGET_EXTENT_AND_PAYLOAD_MATCH"
                counts["exact_table_matches"] += 1
                for candidate in exact_candidates:
                    cid = str(candidate.get("candidate_id") or "")
                    join_targets.append({
                        "object_type": "table_candidate",
                        "candidate_id": cid,
                        "address_hex": str(candidate.get("base_hex") or ""),
                    })
                    if cid:
                        attachment_candidate_ids.append(cid)
            elif same_role:
                status = "EXTENT_OR_PAYLOAD_CONFLICT"
                counts["extent_or_payload_conflict"] += 1
                for candidate in same_role:
                    join_targets.append({
                        "object_type": "table_candidate",
                        "candidate_id": candidate.get("candidate_id"),
                        "address_hex": candidate.get("base_hex"),
                    })
                    if candidate.get("candidate_id"):
                        attachment_candidate_ids.append(str(candidate["candidate_id"]))
            elif other_role:
                status = "ADDRESS_ONLY"
                counts["address_only"] += 1
                join_targets.extend({
                    "object_type": "axis",
                    "axis_id": axis.get("axis_id"),
                    "address_hex": axis.get("address_hex"),
                } for axis in other_role)
            else:
                counts["no_scanner_counterpart"] += 1

        elif address is not None and extent is not None and payload_sha and role == "V22_RAW_AXIS":
            same_role = axes_by_address.get(address, [])
            other_role = candidates_by_address.get(address, [])
            exact_axes = []
            for axis in same_role:
                axis_extent = None
                axis_address = _int_or_none(axis.get("address"))
                axis_end = _int_or_none(axis.get("end_exclusive"))
                if axis_address is not None and axis_end is not None:
                    axis_extent = axis_end - axis_address
                axis_sha = str(axis.get("sha256") or axis.get("payload_sha256") or "").lower()
                if axis_extent == extent and axis_sha == payload_sha:
                    exact_axes.append(axis)
            if exact_axes:
                status = "EXACT_TARGET_EXTENT_AND_PAYLOAD_MATCH"
                counts["exact_axis_matches"] += 1
                join_targets.extend({
                    "object_type": "axis",
                    "axis_id": axis.get("axis_id"),
                    "address_hex": axis.get("address_hex"),
                } for axis in exact_axes)
            elif same_role:
                status = "EXTENT_OR_PAYLOAD_CONFLICT"
                counts["extent_or_payload_conflict"] += 1
                join_targets.extend({
                    "object_type": "axis",
                    "axis_id": axis.get("axis_id"),
                    "address_hex": axis.get("address_hex"),
                } for axis in same_role)
            elif other_role:
                status = "ADDRESS_ONLY"
                counts["address_only"] += 1
                for candidate in other_role:
                    join_targets.append({
                        "object_type": "table_candidate",
                        "candidate_id": candidate.get("candidate_id"),
                        "address_hex": candidate.get("base_hex"),
                    })
                    if candidate.get("candidate_id"):
                        attachment_candidate_ids.append(str(candidate["candidate_id"]))
            else:
                counts["no_scanner_counterpart"] += 1
        else:
            counts["no_scanner_counterpart"] += 1

        enriched = {
            **lead,
            "lead_row_index": row_index,
            "address_space": "file_offset",
            "join_status": status,
            "join_targets": join_targets,
            "evidence_class": "donor",
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
            "physical_units_or_conversions_promoted": False,
        }
        rows_out.append(enriched)
        for candidate_id in attachment_candidate_ids:
            candidate_attachments.setdefault(candidate_id, []).append(enriched)
        if address is not None and role == "V22_RAW_AXIS" and status in {
            "EXACT_TARGET_EXTENT_AND_PAYLOAD_MATCH",
            "EXTENT_OR_PAYLOAD_CONFLICT",
        }:
            axis_attachments.setdefault(address, []).append(enriched)

    for values in candidate_attachments.values():
        values.sort(key=lambda row: (str(row.get("addr") or ""), int(row.get("lead_row_index") or 0)))
    for values in axis_attachments.values():
        values.sort(key=lambda row: (str(row.get("addr") or ""), int(row.get("lead_row_index") or 0)))

    return {
        "schema": "nissan-v22-corpus-lead-reconciliation-v1",
        "status": "available",
        "reason": "",
        "target_rom_sha256": bundle_sha,
        "manifest_sha256": bundle.get("manifest_sha256"),
        "lead_tsv_sha256": bundle.get("lead_tsv_sha256"),
        "row_count": len(rows_out),
        "summary": counts,
        "rows": rows_out,
        "candidate_attachments": candidate_attachments,
        "axis_attachments": {str(k): v for k, v in sorted(axis_attachments.items())},
        "evidence_policy": {
            "evidence_class": "donor",
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
            "physical_units_or_conversions_promoted": False,
        },
    }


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
    direct_reader_audit: Optional[Mapping[str, Any]] = None,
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
    providers = [_provider_dict(value) for value in provider_results]
    providers.sort(key=lambda row: str(row.get("provider_id") or ""))
    corpus_leads = _corpus_lead_join_bundle(providers, target_sha, candidates, axes)
    corpus_candidate_attachments = (corpus_leads or {}).get("candidate_attachments") or {}
    corpus_axis_attachments = (corpus_leads or {}).get("axis_attachments") or {}
    reader_trace = _reader_trace_reconciliation(providers, target_sha, candidates)
    reader_trace_candidate_attachments = (reader_trace or {}).get("candidate_attachments") or {}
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
                axis_row = dict(axes_by_id[axis_id])
                axis_wrapper = {
                    "role": link.get("role", ""),
                    "axis": axis_row,
                }
                axis_address = _int_or_none(axis_row.get("address"))
                if axis_address is not None and str(axis_address) in corpus_axis_attachments:
                    axis_wrapper["corpus_lead_evidence"] = corpus_axis_attachments[str(axis_address)]
                linked_axes.append(axis_wrapper)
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
            "reader_trace_evidence": reader_trace_candidate_attachments.get(
                str(candidate.get("candidate_id") or ""), []
            ),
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
        if corpus_candidate_attachments.get(str(candidate.get("candidate_id") or "")):
            record["corpus_lead_evidence"] = corpus_candidate_attachments[
                str(candidate.get("candidate_id") or "")
            ]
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
    if corpus_leads is not None:
        summary["corpus_lead_row_count"] = corpus_leads.get("row_count", 0)
        summary["corpus_lead_join_counts"] = dict(corpus_leads.get("summary") or {})
    if reader_trace is not None:
        summary["reader_trace_status"] = reader_trace.get("status")
        summary["reader_trace_row_count"] = reader_trace.get("row_count")
        summary["reader_trace_matched_record_count"] = reader_trace.get("matched_record_count", 0)
        summary["reader_trace_unmatched_record_count"] = reader_trace.get("unmatched_record_count")
        summary["reader_trace_available_but_unattached_count"] = reader_trace.get("available_but_unattached_count")

    direct_candidates = list(catalogue.get("direct_reader_candidates") or [])
    direct_observations = list(catalogue.get("direct_reader_observations") or [])
    direct_coverage = catalogue.get("direct_reader_coverage")
    direct_reader_inventory = None
    if direct_coverage is not None or direct_candidates or direct_observations:
        summary["direct_reader_candidate_count"] = len(direct_candidates)
        summary["direct_reader_observation_count"] = len(direct_observations)
        direct_reader_inventory = {
            "schema": "sh705x-direct-reader-inventory-v1",
            "status": "AVAILABLE",
            "candidate_count": len(direct_candidates),
            "observation_count": len(direct_observations),
            "coverage": dict(direct_coverage or {}),
            "candidates": direct_candidates,
            "observations": direct_observations,
            "evidence_policy": {
                "candidate_class": "DIRECT_ROM_READ",
                "separate_from_helper_lookup_candidates": True,
                "added_to_calibration_candidate_evidence": False,
                "added_to_axes": False,
                "is_target_proof": False,
                "physical_semantics_promoted": False,
            },
        }

    audit = dict(direct_reader_audit) if direct_reader_audit is not None else None
    if audit is not None:
        summary["direct_reader_audit_status"] = audit.get("status", "unknown")
        summary["direct_reader_audit_object_count"] = len(audit.get("objects") or [])
        summary["direct_reader_audit_path_count"] = len(audit.get("reader_paths") or [])
        summary["direct_reader_audit_regression_example_count"] = len(audit.get("regression_examples") or [])

    pattern_discovery = catalogue.get("pattern_axis_discovery")
    if isinstance(pattern_discovery, Mapping):
        p_sum = pattern_discovery.get("summary") or {}
        a_sum = pattern_discovery.get("association_summary") or {}
        summary["pattern_scan_strategy"] = pattern_discovery.get("scan_strategy")
        summary["pattern_vector_count"] = p_sum.get("total_vectors_emitted", 0)
        summary["pattern_unique_raw_payload_count"] = p_sum.get("unique_raw_payload_count", 0)
        summary["pattern_association_edge_count"] = a_sum.get("edge_count", 0)
        summary["pattern_bound_vector_count"] = a_sum.get("bound_vector_count", 0)
        summary["pattern_unbound_vector_count"] = a_sum.get("unbound_vector_count", 0)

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
    if corpus_leads is not None:
        # Attachment maps are already applied to candidate/axis entries; retain
        # every source row here as the complete denominator and audit trail.
        dossier["corpus_lead_reconciliation"] = {
            key: value for key, value in corpus_leads.items()
            if key not in {"candidate_attachments", "axis_attachments"}
        }
    if reader_trace is not None:
        dossier["reader_trace_reconciliation"] = {
            key: value for key, value in reader_trace.items()
            if key != "candidate_attachments"
        }
    if direct_reader_inventory is not None:
        dossier["direct_reader_inventory"] = direct_reader_inventory
    if audit is not None:
        # Archived listing-derived observations stay separate from live scan candidates.
        dossier["direct_reader_audit"] = audit
    if isinstance(pattern_discovery, Mapping):
        dossier["pattern_axis_discovery"] = dict(pattern_discovery)
    dossier["deterministic_id"] = stable_identity_sha256(dossier)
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
    manifest["deterministic_id"] = stable_identity_sha256(manifest)
    return manifest



SCAN_DIFF_SCHEMA = "context-aware-sh705x-scan-differential-v1"


def _diff_address(value: Any) -> Optional[int]:
    """Parse an explicit numeric address without converting address spaces."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    text = str(value).strip()
    if not text:
        return None
    try:
        return int(text, 16 if text.lower().startswith("0x") else 10)
    except ValueError:
        return None


def _diff_row_identity(row: Mapping[str, Any], default_space: str, kind: str) -> Optional[str]:
    identity = row.get("identity_key") if isinstance(row.get("identity_key"), Mapping) else {}
    space = str(row.get("address_space") or identity.get("address_space") or default_space or "unknown").strip().lower()
    address = None
    if kind == "candidate":
        fields = ("base", "file_offset", "ea", "address")
    elif kind == "function":
        fields = ("function_start", "function_start_hex")
    else:
        fields = ("address", "file_offset", "ea", "base")
    for field in fields:
        address = _diff_address(row.get(field))
        if address is not None:
            break
    if address is None:
        for field in ("base_hex", "address_hex"):
            address = _diff_address(row.get(field))
            if address is not None:
                break
    if address is None:
        return None
    return "{}:0x{:X}".format(space, address)


def _diff_index_rows(rows: Any, *, default_space: str, kind: str) -> dict[str, dict[str, Any]]:
    if isinstance(rows, Mapping):
        source_rows = []
        for key, value in rows.items():
            if isinstance(value, Mapping):
                row = dict(value)
                row.setdefault("address_hex", str(key))
                source_rows.append(row)
    elif isinstance(rows, list):
        source_rows = [dict(row) for row in rows if isinstance(row, Mapping)]
    else:
        source_rows = []

    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in source_rows:
        identity = _diff_row_identity(row, default_space, kind)
        if kind == "observation":
            call_pc = _diff_address(row.get("call_pc", row.get("call_pc_hex")))
            helper = None
            for field in ("helper_ea", "helper", "helper_address", "helper_hex"):
                helper = _diff_address(row.get(field))
                if helper is not None:
                    break
            if call_pc is not None:
                form = str(row.get("call_form") or row.get("helper_kind") or "")
                identity = "call:0x{:X}:helper:{}:{}".format(
                    call_pc, "0x{:X}".format(helper) if helper is not None else "?", form
                )
        if identity is None:
            identity = "{}:{}".format(kind, sha256_json(row))
        grouped.setdefault(identity, []).append(row)

    indexed: dict[str, dict[str, Any]] = {}
    for identity, values in grouped.items():
        values.sort(key=canonical_json)
        if len(values) == 1:
            indexed[identity] = values[0]
        else:
            for index, row in enumerate(values):
                indexed["{}#{}".format(identity, index + 1)] = row
    return dict(sorted(indexed.items()))


def _diff_changed_fields(before: Mapping[str, Any], after: Mapping[str, Any]) -> list[str]:
    return [
        key for key in sorted(set(before) | set(after))
        if canonical_json(before.get(key)) != canonical_json(after.get(key))
    ]


def _diff_collection(before_rows: Mapping[str, Mapping[str, Any]], after_rows: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    before_keys, after_keys = set(before_rows), set(after_rows)
    added_keys, removed_keys = sorted(after_keys - before_keys), sorted(before_keys - after_keys)
    changed, unchanged = [], 0
    for key in sorted(before_keys & after_keys):
        fields = _diff_changed_fields(before_rows[key], after_rows[key])
        if fields:
            changed.append({
                "identity": key,
                "changed_fields": fields,
                "before": dict(before_rows[key]),
                "after": dict(after_rows[key]),
            })
        else:
            unchanged += 1
    added = [{"identity": key, "record": dict(after_rows[key])} for key in added_keys]
    removed = [{"identity": key, "record": dict(before_rows[key])} for key in removed_keys]
    return {
        "before_count": len(before_rows), "after_count": len(after_rows),
        "delta": len(after_rows) - len(before_rows),
        "added_count": len(added), "removed_count": len(removed),
        "changed_count": len(changed), "unchanged_count": unchanged,
        "added": added, "removed": removed, "changed": changed,
    }


def _diff_run_configuration(run: Mapping[str, Any]) -> dict[str, Any]:
    target = run.get("target") if isinstance(run.get("target"), Mapping) else {}
    stages = run.get("stages") if isinstance(run.get("stages"), Mapping) else {}
    scan_stage = stages.get("scan") if isinstance(stages.get("scan"), Mapping) else {}
    alias_stage = stages.get("address_aliases") if isinstance(stages.get("address_aliases"), Mapping) else {}
    alias_map = target.get("address_alias_map") or alias_stage
    flow_mode = scan_stage.get("helper_call_flow_mode")
    command = [str(value) for value in (run.get("command_line") or [])]
    if not flow_mode:
        for index, value in enumerate(command):
            if value == "--helper-call-flow-mode" and index + 1 < len(command):
                flow_mode = command[index + 1]
            elif value.startswith("--helper-call-flow-mode="):
                flow_mode = value.split("=", 1)[1]
    if not flow_mode:
        flow_mode = "bounded"

    tool_rows = []
    for row in run.get("tool_sources") or []:
        if isinstance(row, Mapping):
            tool_rows.append({
                "path": str(row.get("path") or ""),
                "sha256": str(row.get("observed_sha256") or row.get("sha256") or ""),
                "availability_state": row.get("availability_state", "unknown"),
            })
    tool_rows.sort(key=lambda row: row["path"])
    source_rows = []
    for row in run.get("sources") or []:
        if isinstance(row, Mapping) and str(row.get("source_id") or "") not in {
            "comparison-baseline-catalogue", "comparison-baseline-run-manifest",
            "calibration-anchor-manifest",
        }:
            source_rows.append({
                "source_id": str(row.get("source_id") or ""),
                "path": str(row.get("path") or ""),
                "evidence_class": row.get("evidence_class"),
                "availability_state": row.get("availability_state", "unknown"),
                "observed_sha256": row.get("observed_sha256") or row.get("decoded_sha256"),
                "expected_sha256": row.get("expected_sha256"),
            })
    source_rows.sort(key=lambda row: (row["source_id"], row["path"]))
    scan_strategy = scan_stage.get("scan_strategy")
    if not scan_strategy:
        for index, value in enumerate(command):
            if value == "--scan-strategy" and index + 1 < len(command):
                scan_strategy = command[index + 1]
            elif value.startswith("--scan-strategy="):
                scan_strategy = value.split("=", 1)[1]
    config_row = {
        "processor_profile": target.get("processor_profile"),
        "address_space": target.get("address_space"),
        "helper_call_flow_mode": str(flow_mode),
        "scan_type": "alias-aware" if alias_map else "standard",
        "address_alias_map": dict(alias_map) if isinstance(alias_map, Mapping) else None,
        "address_alias_stage": dict(alias_stage) if alias_stage else None,
        "tool_sources": tool_rows,
        "input_sources": source_rows,
    }
    if scan_strategy and str(scan_strategy) != "helper-first":
        config_row["scan_strategy"] = str(scan_strategy)
    return config_row


def _diff_target_identity(run: Mapping[str, Any]) -> dict[str, Any]:
    target = run.get("target") if isinstance(run.get("target"), Mapping) else {}
    return {
        "decoded_rom_sha256": str(target.get("decoded_rom_sha256") or "").lower(),
        "decoded_rom_size_bytes": target.get("decoded_rom_size_bytes"),
        "fid": target.get("fid"),
        "fid_cpu": target.get("fid_cpu"),
        "processor_profile": target.get("processor_profile"),
        "address_space": target.get("address_space"),
    }


def _diff_resolution_counts(rows: Any) -> dict[str, int]:
    counts: dict[str, int] = {}
    if isinstance(rows, list):
        for row in rows:
            if isinstance(row, Mapping):
                status = str(row.get("resolution_status") or "unspecified")
                counts[status] = counts.get(status, 0) + 1
    return dict(sorted(counts.items()))


def _diff_anchor_state(catalogue: Mapping[str, Any], anchor: Mapping[str, Any]) -> dict[str, Any]:
    default_space = str(
        anchor.get("address_space") or (catalogue.get("manifest") or {}).get("address_space") or "unknown"
    ).lower()
    address = _diff_address(anchor.get("address", anchor.get("address_hex")))
    if address is None:
        raise ValueError("calibration anchor is missing a valid address")
    target_key = "{}:0x{:X}".format(default_space, address)
    roles = []
    matched_records: list[tuple[str, dict[str, Any]]] = []
    for collection_name, row_kind, role_name in (
        ("candidates", "candidate", "candidate"),
        ("axes", "axis", "axis"),
        ("scalar_candidates", "scalar", "scalar"),
        ("direct_reader_candidates", "candidate", "direct_reader_candidate"),
    ):
        rows = _diff_index_rows(catalogue.get(collection_name), default_space=default_space, kind=row_kind)
        for key, row in rows.items():
            if key == target_key or key.startswith(target_key + "#"):
                roles.append(role_name)
                matched_records.append((role_name, row))

    expected_storage = anchor.get("expected_storage")
    expected_storage = dict(expected_storage) if isinstance(expected_storage, Mapping) else {}
    expected_length = _diff_address(expected_storage.get("byte_length"))
    expected_sha = str(expected_storage.get("payload_sha256") or "").strip().lower()
    observed_payloads = []
    for role_name, row in matched_records:
        payload_rows = [row]
        for field in ("geometry_variants", "spans", "payload_variants"):
            values = row.get(field)
            if isinstance(values, list):
                payload_rows.extend(value for value in values if isinstance(value, Mapping))
        for payload_row in payload_rows:
            length = _diff_address(
                payload_row.get("byte_length", payload_row.get("length_bytes"))
            )
            digest = str(
                payload_row.get("payload_sha256")
                or payload_row.get("sha256")
                or payload_row.get("data_sha256")
                or ""
            ).strip().lower()
            if length is not None or digest:
                observed_payloads.append({
                    "role": role_name,
                    "byte_length": length,
                    "payload_sha256": digest or None,
                })
    expected_payload_configured = expected_length is not None or bool(expected_sha)
    payload_match = None
    if expected_payload_configured and observed_payloads:
        payload_match = any(
            (expected_length is None or row["byte_length"] == expected_length)
            and (not expected_sha or row["payload_sha256"] == expected_sha)
            for row in observed_payloads
        )
    payload_status = (
        "NOT_CONFIGURED" if not expected_payload_configured
        else "ADDRESS_NOT_DETECTED" if not matched_records
        else "EXACT_EXTENT_AND_PAYLOAD_MATCH" if payload_match is True
        else "ADDRESS_PRESENT_PAYLOAD_MISMATCH_OR_UNVERIFIED"
    )
    observed_payloads.sort(key=canonical_json)
    return {
        "detected": bool(roles),
        "detected_roles": sorted(set(roles)),
        "address_identity": target_key,
        "expected_storage": expected_storage or None,
        "payload_match": payload_match,
        "payload_status": payload_status,
        "observed_payload_evidence": observed_payloads,
    }


def _diff_candidate_attribution(
    candidate_rows: Sequence[Mapping[str, Any]],
    observations: Mapping[str, Mapping[str, Any]],
    axes: Mapping[str, Mapping[str, Any]],
) -> list[dict[str, Any]]:
    output = []
    for candidate in candidate_rows:
        base = _diff_address(candidate.get("base", candidate.get("base_hex")))
        space = str(candidate.get("address_space") or "unknown").lower()
        observation_keys, call_pcs, helper_addresses = [], set(), set()
        for key, observation in observations.items():
            obs_base = _diff_address(observation.get("base", observation.get("base_hex")))
            if obs_base != base:
                continue
            observation_keys.append(key)
            pc = _diff_address(observation.get("call_pc", observation.get("call_pc_hex")))
            if pc is not None:
                call_pcs.add("0x{:X}".format(pc))
            for field in ("helper_ea", "helper", "helper_address", "helper_hex"):
                helper = _diff_address(observation.get(field))
                if helper is not None:
                    helper_addresses.add("0x{:X}".format(helper))
                    break
        linked_axis_ids = {
            str(link.get("axis_id"))
            for link in (candidate.get("axis_links") or [])
            if isinstance(link, Mapping) and link.get("axis_id")
        }
        linked_axis_addresses = []
        for axis in axes.values():
            if str(axis.get("axis_id") or "") in linked_axis_ids:
                value = _diff_address(axis.get("address", axis.get("address_hex")))
                if value is not None:
                    linked_axis_addresses.append("0x{:X}".format(value))
        output.append({
            "candidate_identity": "{}:0x{:X}".format(space, base) if base is not None else None,
            "candidate_id": candidate.get("candidate_id"),
            "associated_observation_keys": sorted(observation_keys),
            "associated_call_pcs": sorted(call_pcs),
            "associated_helper_addresses": sorted(helper_addresses),
            "linked_axis_addresses": sorted(set(linked_axis_addresses)),
            "association_basis": "same candidate base plus explicit axis_links",
            "causality_limit": "association identifies relevant evidence; it does not prove one observation alone caused candidate discovery",
        })
    return output


def build_scan_diff(
    *,
    before_catalogue: Mapping[str, Any],
    after_catalogue: Mapping[str, Any],
    before_manifest: Mapping[str, Any],
    after_manifest: Mapping[str, Any],
    calibration_anchor_manifest: Optional[Mapping[str, Any]] = None,
    before_manifest_sha256: Optional[str] = None,
    before_catalogue_sha256: Optional[str] = None,
    after_catalogue_sha256: Optional[str] = None,
    before_scan_export: Optional[Mapping[str, Any]] = None,
    after_scan_export: Optional[Mapping[str, Any]] = None,
    before_scan_export_sha256: Optional[str] = None,
    after_scan_export_sha256: Optional[str] = None,
) -> dict[str, Any]:
    """Build a deterministic, evidence-level before/after scan comparison.

    Both runs must target the exact same decoded ROM. Scanner structures remain
    separate from provider output: XML inclusion is never counted as discovery.
    """
    before_target, after_target = _diff_target_identity(before_manifest), _diff_target_identity(after_manifest)
    before_sha, after_sha = before_target["decoded_rom_sha256"], after_target["decoded_rom_sha256"]
    if len(before_sha) != 64 or before_sha != after_sha:
        raise ValueError("scan differential requires the same exact decoded ROM SHA-256")
    if before_manifest.get("run_status") not in (None, "success"):
        raise ValueError("baseline scan run must have run_status='success'")
    if after_manifest.get("run_status") not in (None, "success"):
        raise ValueError("after scan run must have run_status='success'")

    target_sha = before_sha
    anchor_manifest = dict(calibration_anchor_manifest or {})
    if anchor_manifest:
        anchor_sha = str(anchor_manifest.get("target_decoded_rom_sha256") or "").lower()
        if anchor_sha and anchor_sha != target_sha:
            raise ValueError("calibration anchor manifest target SHA-256 does not match scan target")
        if anchor_manifest.get("schema") not in ("sh705x-scan-calibration-anchor-set-v1", None):
            raise ValueError("unsupported calibration anchor manifest schema")

    before_space = str((before_catalogue.get("manifest") or {}).get("address_space") or before_target.get("address_space") or "unknown")
    after_space = str((after_catalogue.get("manifest") or {}).get("address_space") or after_target.get("address_space") or "unknown")
    indexes = {}
    for label, catalogue, default_space in (
        ("before", before_catalogue, before_space), ("after", after_catalogue, after_space)
    ):
        indexes[label] = {
            "candidate_roots": _diff_index_rows(catalogue.get("candidates"), default_space=default_space, kind="candidate"),
            "axis_vectors": _diff_index_rows(catalogue.get("axes"), default_space=default_space, kind="axis"),
            "helper_observations": _diff_index_rows(catalogue.get("observations"), default_space=default_space, kind="observation"),
            "scalar_candidates": _diff_index_rows(catalogue.get("scalar_candidates"), default_space=default_space, kind="scalar"),
            "implicit_grids": _diff_index_rows(catalogue.get("implicit_grids"), default_space=default_space, kind="axis"),
            "direct_reader_candidates": _diff_index_rows(catalogue.get("direct_reader_candidates"), default_space=default_space, kind="candidate"),
            "direct_reader_observations": _diff_index_rows(catalogue.get("direct_reader_observations"), default_space=default_space, kind="observation"),
        }
    collections = {
        key: _diff_collection(indexes["before"][key], indexes["after"][key])
        for key in indexes["before"]
    }

    before_config, after_config = _diff_run_configuration(before_manifest), _diff_run_configuration(after_manifest)
    configuration_changes = [
        {"field": key, "before": before_config.get(key), "after": after_config.get(key)}
        for key in sorted(set(before_config) | set(after_config))
        if canonical_json(before_config.get(key)) != canonical_json(after_config.get(key))
    ]

    added_observations = {row["identity"]: row["record"] for row in collections["helper_observations"]["added"]}
    changed_observations = {row["identity"]: row["after"] for row in collections["helper_observations"]["changed"]}
    evidence_observations = {**added_observations, **changed_observations}
    after_axes = indexes["after"]["axis_vectors"]
    candidate_attribution = {
        "newly_detected": _diff_candidate_attribution(
            [row["record"] for row in collections["candidate_roots"]["added"]],
            evidence_observations, after_axes,
        ),
        "changed": _diff_candidate_attribution(
            [row["after"] for row in collections["candidate_roots"]["changed"]],
            evidence_observations, after_axes,
        ),
    }

    anchor_results = []
    for anchor in anchor_manifest.get("anchors") or []:
        if not isinstance(anchor, Mapping):
            continue
        before_state, after_state = _diff_anchor_state(before_catalogue, anchor), _diff_anchor_state(after_catalogue, anchor)
        if before_state["detected"] and after_state["detected"]:
            transition = "retained"
        elif not before_state["detected"] and after_state["detected"]:
            transition = "recovered"
        elif before_state["detected"] and not after_state["detected"]:
            transition = "regressed"
        else:
            transition = "still_missing"
        anchor_results.append({
            "anchor_id": str(anchor.get("anchor_id") or anchor.get("id") or before_state["address_identity"]),
            "address_identity": before_state["address_identity"],
            "expected_role": anchor.get("expected_role"),
            "anchor_class": anchor.get("anchor_class"),
            "before": before_state, "after": after_state,
            "transition": transition,
            "provider_expectation": dict(anchor.get("provider_expectation") or {}),
        })
    anchor_results.sort(key=lambda row: (row["address_identity"], row["anchor_id"]))

    after_candidates = list(indexes["after"]["candidate_roots"].values())
    conflict_count = sum(
        1 for row in after_candidates
        if row.get("geometry_conflict") or row.get("axis1_conflict") or row.get("axis2_conflict")
    )
    no_axis_link_count = sum(1 for row in after_candidates if not (row.get("axis_links") or []))
    before_resolution = _diff_resolution_counts(before_catalogue.get("observations"))
    after_resolution = _diff_resolution_counts(after_catalogue.get("observations"))
    before_total = len(before_catalogue.get("observations") or [])
    after_total = len(after_catalogue.get("observations") or [])
    before_unresolved = sum(count for status, count in before_resolution.items() if "unresolved" in status)
    after_unresolved = sum(count for status, count in after_resolution.items() if "unresolved" in status)

    def _scan_export_snapshot(document: Optional[Mapping[str, Any]]) -> dict[str, Any]:
        if not isinstance(document, Mapping):
            return {
                "availability_state": "not_available",
                "summary": {},
                "helper_count": 0,
                "call_count": 0,
                "helper_inventory": {},
                "call_inventory": {},
                "cfg_coverage": {"availability_state": "not_available"},
            }
        summary = dict(document.get("summary") or {})
        helpers = _diff_index_rows(
            document.get("helpers"), default_space="helper_code_ea", kind="axis"
        )
        calls = _diff_index_rows(
            document.get("calls"), default_space="helper_code_ea", kind="observation"
        )
        cfg = document.get("cfg_coverage")
        if isinstance(cfg, Mapping):
            functions = _diff_index_rows(
                cfg.get("functions"), default_space="helper_code_ea", kind="function"
            )
            cfg_snapshot = {
                "availability_state": "available",
                "schema": cfg.get("schema"),
                "function_count": cfg.get("function_count", len(functions)),
                "function_counts_by_status": dict(cfg.get("function_counts_by_status") or {}),
                "termination_counts": dict(cfg.get("termination_counts") or {}),
                "functions": functions,
            }
        else:
            functions = {}
            cfg_snapshot = {"availability_state": "not_enabled"}
        return {
            "availability_state": "available",
            "summary": summary,
            "helper_count": len(helpers),
            "call_count": len(calls),
            "helper_inventory": helpers,
            "call_inventory": calls,
            "cfg_coverage": cfg_snapshot,
        }

    before_scan = _scan_export_snapshot(before_scan_export)
    after_scan = _scan_export_snapshot(after_scan_export)
    cfg_before = before_scan["cfg_coverage"]
    cfg_after = after_scan["cfg_coverage"]
    cfg_function_diff = _diff_collection(
        cfg_before.get("functions") or {},
        cfg_after.get("functions") or {},
    )
    cfg_status_keys = set(cfg_before.get("function_counts_by_status") or {}) | set(
        cfg_after.get("function_counts_by_status") or {}
    )
    cfg_status_delta = {
        key: (cfg_after.get("function_counts_by_status") or {}).get(key, 0)
             - (cfg_before.get("function_counts_by_status") or {}).get(key, 0)
        for key in sorted(cfg_status_keys)
    }
    cfg_termination_keys = set(cfg_before.get("termination_counts") or {}) | set(
        cfg_after.get("termination_counts") or {}
    )
    cfg_termination_delta = {
        key: (cfg_after.get("termination_counts") or {}).get(key, 0)
             - (cfg_before.get("termination_counts") or {}).get(key, 0)
        for key in sorted(cfg_termination_keys)
    }
    scanner_execution = {
        "before": {
            "availability_state": before_scan["availability_state"],
            "summary": before_scan["summary"],
            "helper_count": before_scan["helper_count"],
            "call_count": before_scan["call_count"],
            "cfg_coverage": {key: value for key, value in cfg_before.items() if key != "functions"},
        },
        "after": {
            "availability_state": after_scan["availability_state"],
            "summary": after_scan["summary"],
            "helper_count": after_scan["helper_count"],
            "call_count": after_scan["call_count"],
            "cfg_coverage": {key: value for key, value in cfg_after.items() if key != "functions"},
        },
        "helper_inventory": _diff_collection(before_scan["helper_inventory"], after_scan["helper_inventory"]),
        "call_inventory": _diff_collection(before_scan["call_inventory"], after_scan["call_inventory"]),
        "cfg_function_coverage": {
            "function_records": cfg_function_diff,
            "function_count_delta": (
                int(cfg_after.get("function_count", 0)) - int(cfg_before.get("function_count", 0))
                if cfg_before.get("availability_state") == "available"
                   and cfg_after.get("availability_state") == "available"
                else None
            ),
            "function_status_count_delta": cfg_status_delta,
            "termination_count_delta": cfg_termination_delta,
            "before_functions_available": cfg_before.get("availability_state") == "available",
            "after_functions_available": cfg_after.get("availability_state") == "available",
        },
    }

    before_run_id = str(before_manifest.get("deterministic_id") or stable_identity_sha256(before_manifest))
    after_scan_context_id = stable_identity_sha256(after_manifest)

    result = {
        "schema": SCAN_DIFF_SCHEMA,
        "output_schema_version": "1.0.0",
        "comparison": {
            "before_run_id": before_run_id,
            "after_scan_context_id": after_scan_context_id,
            "target_decoded_rom_sha256": target_sha,
            "same_target_image": True,
            "before_run_manifest_sha256": str(before_manifest_sha256 or "") or None,
            "before_catalogue_sha256": str(before_catalogue_sha256 or "") or None,
            "after_catalogue_sha256": str(after_catalogue_sha256 or "") or None,
            "before_scan_export_sha256": str(before_scan_export_sha256 or "") or None,
            "after_scan_export_sha256": str(after_scan_export_sha256 or "") or None,
            "after_run_manifest_sha256": None,
            "after_run_manifest_note": "The final run manifest pins this differential artifact; its own hash is omitted here to avoid a circular dependency. after_scan_context_id identifies the pre-manifest scan context, not the final manifest.",
        },
        "target_identity": {"before": before_target, "after": after_target, "unchanged": before_target == after_target},
        "scanner_configuration": {"before": before_config, "after": after_config, "changes": configuration_changes},
        "summary": {
            "candidate_roots_before": collections["candidate_roots"]["before_count"],
            "candidate_roots_after": collections["candidate_roots"]["after_count"],
            "candidate_roots_delta": collections["candidate_roots"]["delta"],
            "axis_vectors_before": collections["axis_vectors"]["before_count"],
            "axis_vectors_after": collections["axis_vectors"]["after_count"],
            "axis_vectors_delta": collections["axis_vectors"]["delta"],
            "helper_observations_before": collections["helper_observations"]["before_count"],
            "helper_observations_after": collections["helper_observations"]["after_count"],
            "helper_observations_delta": collections["helper_observations"]["delta"],
            "alias_resolved_arguments_before": (before_config.get("address_alias_stage") or {}).get("alias_resolved_arguments"),
            "alias_resolved_arguments_after": (after_config.get("address_alias_stage") or {}).get("alias_resolved_arguments"),
            "alias_resolved_arguments_delta": (
                (after_config.get("address_alias_stage") or {}).get("alias_resolved_arguments", 0)
                - (before_config.get("address_alias_stage") or {}).get("alias_resolved_arguments", 0)
            ) if (
                (after_config.get("address_alias_stage") or {}).get("alias_resolved_arguments") is not None
                and (before_config.get("address_alias_stage") or {}).get("alias_resolved_arguments") is not None
            ) else None,
            "resolved_observations_before": int(before_scan["summary"].get("resolved_call_count", before_total - before_unresolved)),
            "resolved_observations_after": int(after_scan["summary"].get("resolved_call_count", after_total - after_unresolved)),
            "unresolved_observations_before": int(before_scan["summary"].get("unresolved_call_count", before_unresolved)),
            "unresolved_observations_after": int(after_scan["summary"].get("unresolved_call_count", after_unresolved)),
            "known_positive_anchor_count": len(anchor_results),
            "known_positive_anchor_recovered_count": sum(1 for row in anchor_results if row["transition"] == "recovered"),
            "known_positive_anchor_still_missing_count": sum(1 for row in anchor_results if row["transition"] == "still_missing"),
            "uprev_anchor_addresses_detected_after": sum(1 for row in anchor_results if str(row.get("anchor_class") or "").startswith("uprev_") and row["after"]["detected"]),
            "uprev_anchor_exact_payload_matches_after": sum(1 for row in anchor_results if str(row.get("anchor_class") or "").startswith("uprev_") and row["after"]["payload_match"] is True),
            "uprev_anchor_payload_unverified_or_mismatched_after": sum(1 for row in anchor_results if str(row.get("anchor_class") or "").startswith("uprev_") and row["after"]["detected"] and row["after"]["payload_match"] is not True),
            "helper_inventory_before": scanner_execution["helper_inventory"]["before_count"],
            "helper_inventory_after": scanner_execution["helper_inventory"]["after_count"],
            "scanner_call_inventory_before": scanner_execution["call_inventory"]["before_count"],
            "scanner_call_inventory_after": scanner_execution["call_inventory"]["after_count"],
            "cfg_function_count_before": cfg_before.get("function_count"),
            "cfg_function_count_after": cfg_after.get("function_count"),
        },
        "collections": collections,
        "scanner_execution": scanner_execution,
        "observation_resolution_status_counts": {"before": before_resolution, "after": after_resolution},
        "candidate_evidence_attribution": candidate_attribution,
        "known_positive_anchor_outcomes": anchor_results,
        "independent_provider_expectations": dict(anchor_manifest.get("independent_provider_expectations") or {}),
        "review_load_proxy": {
            "new_candidate_roots": collections["candidate_roots"]["added_count"],
            "changed_candidate_roots": collections["candidate_roots"]["changed_count"],
            "after_candidates_with_geometry_or_axis_conflicts": conflict_count,
            "after_candidates_without_explicit_axis_links": no_axis_link_count,
            "interpretation": "Structural review-load indicators only; not measured human time/cost and not a precision estimate.",
        },
        "interpretation_limits": {
            "scanner_detection_is_distinct_from_xml_provider_inclusion": True,
            "provider_expectations_are_not_counted_as_scanner_hits": True,
            "same_target_hash_required": True,
            "donor_and_cross_rom_evidence_are_not_target_semantic_proof": True,
            "precision_not_estimated_without_adjudicated_negative_set": True,
            "causal_attribution_is_associative_not_instruction_level_proof": True,
            "physical_units_or_control_strategy_inferred": False,
            "is_target_proof": False,
        },
    }
    before_pat = before_catalogue.get("pattern_axis_discovery")
    after_pat = after_catalogue.get("pattern_axis_discovery")
    if isinstance(before_pat, Mapping) or isinstance(after_pat, Mapping):
        b_sum = dict((before_pat or {}).get("summary") or {}) if isinstance(before_pat, Mapping) else {}
        a_sum = dict((after_pat or {}).get("summary") or {}) if isinstance(after_pat, Mapping) else {}
        b_asum = dict((before_pat or {}).get("association_summary") or {}) if isinstance(before_pat, Mapping) else {}
        a_asum = dict((after_pat or {}).get("association_summary") or {}) if isinstance(after_pat, Mapping) else {}
        b_vec = int(b_sum.get("total_vectors_emitted", 0))
        a_vec = int(a_sum.get("total_vectors_emitted", 0))
        b_edge = int(b_asum.get("edge_count", 0))
        a_edge = int(a_asum.get("edge_count", 0))
        result["pattern_axis_discovery_comparison"] = {
            "before_enabled": isinstance(before_pat, Mapping),
            "after_enabled": isinstance(after_pat, Mapping),
            "before_strategy": (before_pat or {}).get("scan_strategy") if isinstance(before_pat, Mapping) else None,
            "after_strategy": (after_pat or {}).get("scan_strategy") if isinstance(after_pat, Mapping) else None,
            "pattern_vectors_before": b_vec,
            "pattern_vectors_after": a_vec,
            "pattern_vectors_delta": a_vec - b_vec,
            "unique_raw_payloads_before": int(b_sum.get("unique_raw_payload_count", 0)),
            "unique_raw_payloads_after": int(a_sum.get("unique_raw_payload_count", 0)),
            "association_edges_before": b_edge,
            "association_edges_after": a_edge,
            "association_edges_delta": a_edge - b_edge,
            "unbound_vectors_before": int(b_asum.get("unbound_vector_count", 0)),
            "unbound_vectors_after": int(a_asum.get("unbound_vector_count", 0)),
            "dimension_ambiguities_after": int(a_asum.get("dimension_ambiguity_count", 0)),
            "edge_conflicts_after": int(a_asum.get("edge_conflict_count", 0)),
        }
    result["deterministic_id"] = stable_identity_sha256(result)
    return result


__all__ = [
    "RUN_DOSSIER_SCHEMA",
    "RUN_MANIFEST_SCHEMA",
    "SCAN_DIFF_SCHEMA",
    "build_scan_diff",
    "canonical_json",
    "sha256_bytes",
    "sha256_json",
    "stable_identity_sha256",
    "sha256_file",
    "atomic_write_json",
    "atomic_write_gzip_json",
    "source_record",
    "build_run_dossier",
    "build_run_manifest",
]
