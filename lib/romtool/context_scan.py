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


__all__ = [
    "RUN_DOSSIER_SCHEMA",
    "RUN_MANIFEST_SCHEMA",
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
