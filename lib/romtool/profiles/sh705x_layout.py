"""Per-image SH705x layout evidence.

This module reports independent region and address-map signals. It deliberately
does not choose one calibration range or equate checksum coverage with data objects.
"""
from __future__ import annotations

import re
from typing import Any, List, Mapping, Optional, Sequence


def _runs_of_byte(data: bytes, value: int, min_length: int) -> List[dict]:
    runs: List[dict] = []
    start: Optional[int] = None
    for offset, byte in enumerate(data):
        if byte == value:
            if start is None:
                start = offset
        elif start is not None:
            end = offset
            if end - start >= min_length:
                runs.append({"start": start, "end_exclusive": end,
                             "length_bytes": end - start, "fill_byte": value})
            start = None
    if start is not None:
        end = len(data)
        if end - start >= min_length:
            runs.append({"start": start, "end_exclusive": end,
                         "length_bytes": end - start, "fill_byte": value})
    return runs


def _complement_runs(length: int, erased_runs: Sequence[Mapping[str, int]]) -> List[dict]:
    regions: List[dict] = []
    cursor = 0
    for run in sorted(erased_runs, key=lambda row: int(row["start"])):
        start, end = int(run["start"]), int(run["end_exclusive"])
        if start > cursor:
            regions.append({"start": cursor, "end_exclusive": start,
                            "length_bytes": start - cursor,
                            "basis": "complement_of_observed_long_fill_runs"})
        cursor = max(cursor, end)
    if cursor < length:
        regions.append({"start": cursor, "end_exclusive": length,
                        "length_bytes": length - cursor,
                        "basis": "complement_of_observed_long_fill_runs"})
    return [row for row in regions if row["length_bytes"] > 0]


def _ascii_identifier_candidates(rom: bytes, max_rows: int = 128) -> List[dict]:
    rows: List[dict] = []
    for match in re.finditer(rb"[A-Z0-9]{12,32}", rom):
        rows.append({
            "start": match.start(),
            "end_exclusive": match.end(),
            "value": match.group().decode("ascii", errors="ignore"),
            "kind": "ASCII_ALNUM_RUN_CANDIDATE",
            "role": "UNRESOLVED",
            "is_target_proof": False,
        })
        if len(rows) >= max_rows:
            break
    return rows


def _checksum_coverage(checksums: Optional[Mapping[str, Any]], rom_size: int) -> List[dict]:
    checksums = checksums or {}
    rows: List[dict] = []
    for name in ("cal16", "main16", "ck_alt2", "ck_std"):
        item = checksums.get(name)
        if not isinstance(item, Mapping):
            continue
        row = {
            "checksum_kind": name,
            "status": item.get("status") or "LOCATED_UNVERIFIED",
            "storage_offsets": [],
            "coverage_start": None,
            "coverage_end_exclusive": None,
            "basis": "existing workbench checksum verifier output",
            "is_calibration_object_boundary": False,
        }
        if name in ("cal16", "main16"):
            address = item.get("addr")
            if isinstance(address, int):
                row["storage_offsets"] = [address, address + 2]
                row["coverage_start"] = address + 2
                row["coverage_end_exclusive"] = (
                    item.get("end") if name == "cal16" and isinstance(item.get("end"), int)
                    else rom_size
                )
        elif name == "ck_alt2":
            row["storage_offsets"] = [
                value for value in (item.get("sumt"), item.get("xort"))
                if isinstance(value, int)
            ]
            start, end = item.get("start"), item.get("end")
            if isinstance(start, int) and isinstance(end, int):
                row["coverage_start"] = start
                row["coverage_end_value_raw"] = end
                row["coverage_end_exclusive"] = min(
                    rom_size, end + 1 if end % 4 == 3 else end + 4
                )
        elif name == "ck_std":
            row["storage_offsets"] = [
                value for value in (item.get("sumt"), item.get("xort"))
                if isinstance(value, int)
            ]
            row["coverage_start"] = 0
            row["coverage_end_exclusive"] = rom_size
        rows.append(row)
    return rows


def _helper_reference_summary(helper_scan: Optional[Mapping[str, Any]]) -> dict:
    if not helper_scan:
        return {"status": "NOT_SUPPLIED", "helper_count": 0, "call_count": 0,
                "table_reference_count": 0, "axis_reference_count": 0,
                "helper_band": None, "table_spans": [], "axis_spans": []}
    helpers = list(helper_scan.get("helpers") or [])
    calls = list(helper_scan.get("calls") or [])
    tables = list(helper_scan.get("tables") or [])
    helper_addrs = sorted({
        item.get("address") for item in helpers
        if isinstance(item.get("address"), int)
    })
    table_spans: List[dict] = []
    axis_spans: List[dict] = []
    for table in tables:
        base = table.get("table")
        for geometry in table.get("geometry_variants") or []:
            if isinstance(base, int):
                table_spans.append({
                    "start": base,
                    "end_exclusive": geometry.get("end_exclusive"),
                    "byte_length": geometry.get("byte_length"),
                    "payload_sha256": geometry.get("payload_sha256"),
                    "extent_status": "IN_BOUNDS" if geometry.get("in_bounds") is True else "UNVERIFIED",
                    "call_pcs": list(table.get("call_pcs") or []),
                    "basis": "helper-call geometry and decoded image span",
                })
        for role in ("axis1_variants", "axis2_variants"):
            for axis in table.get(role) or []:
                if isinstance(axis.get("address"), int):
                    axis_spans.append({
                        "start": axis.get("address"),
                        "end_exclusive": axis.get("end_exclusive"),
                        "count": axis.get("count"),
                        "axis_type": axis.get("type"),
                        "payload_sha256": axis.get("sha256"),
                        "basis": "helper-call axis argument and decoded image span",
                    })
    return {
        "status": "AVAILABLE",
        "helper_count": len(helpers),
        "call_count": len(calls),
        "table_reference_count": len(table_spans),
        "axis_reference_count": len(axis_spans),
        "helper_band": {
            "start": min(helper_addrs) if helper_addrs else None,
            "end_exclusive": max(helper_addrs) + 1 if helper_addrs else None,
            "basis": "observed helper stub addresses; not a code/calibration boundary",
        },
        "table_spans": sorted(table_spans, key=lambda row: (row["start"], row.get("end_exclusive") or -1)),
        "axis_spans": sorted(axis_spans, key=lambda row: (row["start"], row.get("end_exclusive") or -1)),
    }


def _direct_reference_summary(direct_reader: Optional[Mapping[str, Any]]) -> dict:
    if not direct_reader:
        return {"status": "NOT_SUPPLIED", "candidate_count": 0,
                "observation_count": 0, "unresolved_observation_count": 0,
                "candidate_window": None, "candidate_references": [], "coverage": {}}
    candidates = list(direct_reader.get("candidates") or [])
    observations = list(direct_reader.get("observations") or [])
    refs: List[dict] = []
    for candidate in candidates:
        base = candidate.get("object_base")
        if not isinstance(base, int):
            continue
        refs.append({
            "start": base,
            "end_exclusive": base + candidate["extent_bytes"]
                if isinstance(candidate.get("extent_bytes"), int) and candidate["extent_bytes"] > 0
                else None,
            "width_bytes": candidate.get("element_width_bytes"),
            "discovery_class": candidate.get("discovery_class"),
            "reader_sites": list(candidate.get("reader_sites") or []),
            "extent_status": candidate.get("extent_status") or "NOT_PROVEN",
            "basis": "direct-reader pointer observation; extent only when separately proven",
        })
    return {
        "status": "AVAILABLE",
        "candidate_count": len(candidates),
        "observation_count": sum(1 for row in observations if row.get("discovery_class") != "DIRECT_ROM_READ_UNRESOLVED"),
        "unresolved_observation_count": sum(1 for row in observations if row.get("discovery_class") == "DIRECT_ROM_READ_UNRESOLVED"),
        "candidate_window": dict(direct_reader.get("candidate_data_window") or {}),
        "candidate_references": sorted(refs, key=lambda row: (row["start"], row.get("width_bytes") or 0)),
        "coverage": dict(direct_reader.get("coverage") or {}),
    }


def detect_sh705x_layout_evidence(
    rom: bytes,
    *,
    source_identity: Optional[Mapping[str, Any]] = None,
    metadata: Optional[Mapping[str, Any]] = None,
    fingerprint: Optional[Mapping[str, Any]] = None,
    helper_scan: Optional[Mapping[str, Any]] = None,
    direct_reader: Optional[Mapping[str, Any]] = None,
    audited_direct_reader: Optional[Mapping[str, Any]] = None,
    profile_layout_heuristic: Optional[Mapping[str, Any]] = None,
    user_supplied_boundaries: Optional[Sequence[Mapping[str, Any]]] = None,
    fill_byte: int = 0xFF,
    min_fill_run_bytes: int = 0x100,
    occupancy_block_bytes: int = 0x1000,
) -> dict:
    """Return evidence layers and candidate address mappings for one decoded image."""
    import hashlib

    decoded_sha = hashlib.sha256(rom).hexdigest()
    fingerprint = dict(fingerprint or {})
    metadata = dict(metadata or fingerprint.get("nissan_meta") or {})
    source_identity = dict(source_identity or {})
    checksums = fingerprint.get("checksums") or {}

    erased_runs = _runs_of_byte(rom, fill_byte, min_fill_run_bytes)
    active_regions = _complement_runs(len(rom), erased_runs)
    occupancy = []
    for start in range(0, len(rom), occupancy_block_bytes):
        chunk = rom[start:start + occupancy_block_bytes]
        if chunk and any(value != fill_byte for value in chunk):
            occupancy.append({
                "start": start,
                "end_exclusive": start + len(chunk),
                "non_fill_byte_count": sum(1 for value in chunk if value != fill_byte),
            })

    anchors: List[dict] = []
    loader, loader_addr = metadata.get("loader"), metadata.get("loader_addr")
    fid, fid_addr = metadata.get("fid"), metadata.get("fid_addr")
    if isinstance(loader_addr, int):
        anchors.append({"kind": "LOADER_ID", "value": loader, "start": loader_addr,
                        "end_exclusive": loader_addr + len(str(loader or "")),
                        "basis": "parse_nissan_metadata signature", "status": "OBSERVED"})
    if isinstance(fid_addr, int):
        anchors.append({"kind": "APPLICATION_FID", "value": fid, "start": fid_addr,
                        "end_exclusive": fid_addr + len(str(fid or "")),
                        "cpu": metadata.get("fid_cpu"),
                        "basis": "parse_nissan_metadata signature", "status": "OBSERVED"})

    checksum_rows = _checksum_coverage(checksums, len(rom))
    helper_refs = _helper_reference_summary(helper_scan)
    direct_refs = _direct_reference_summary(direct_reader)
    audited_direct_reader = dict(audited_direct_reader or {})
    audited_objects = list(audited_direct_reader.get("objects") or [])
    audited_reader_refs = []
    for item in audited_objects:
        start = item.get("address_value")
        end = item.get("end_exclusive_value")
        if not isinstance(start, int):
            continue
        audited_reader_refs.append({
            "object_id": item.get("object_id"),
            "start": start,
            "end_exclusive": end if isinstance(end, int) and end > start else None,
            "byte_extent": item.get("byte_extent"),
            "storage": item.get("storage"),
            "dimensions": item.get("dimensions"),
            "software_disposition": item.get("software_disposition"),
            "basis": "pinned prior EL19A audit; listing-derived evidence, not re-decoded in this run",
        })

    address_maps = []
    if source_identity.get("container_format") == "ZIP":
        address_maps.append({
            "from_space": "archive_container_offset",
            "to_space": "archive_member_offset",
            "start": None,
            "end_exclusive": None,
            "status": "UNRESOLVED_CONTAINER_TO_MEMBER_MAPPING",
            "basis": "ZIP central-directory/member extraction recorded; compressed container offsets are not decoded-member offsets",
            "global_mapping": False,
        })
    member_sha = source_identity.get("selected_member_sha256")
    member_size = source_identity.get("selected_member_size_bytes")
    if isinstance(member_sha, str) and member_sha == decoded_sha and member_size == len(rom):
        address_maps.append({
            "from_space": source_identity.get("selected_member_offset_space", "archive_member_offset"),
            "to_space": "decoded_rom_offset",
            "start": 0, "end_exclusive": len(rom),
            "status": "IDENTITY_PROVEN_MEMBER_BYTES_EQUAL_DECODED_IMAGE",
            "basis": "selected member SHA-256 and size exactly equal decoded-image SHA-256 and size",
            "global_mapping": True,
        })
    else:
        address_maps.append({
            "from_space": "archive_container_offset", "to_space": "decoded_rom_offset",
            "start": None, "end_exclusive": None, "status": "UNRESOLVED",
            "basis": "container compression, records or transforms prevent direct byte-offset equivalence",
            "global_mapping": False,
        })

    rom_ea_points = []
    for span in helper_refs["table_spans"] + helper_refs["axis_spans"]:
        start = span.get("start")
        if isinstance(start, int) and 0 <= start < len(rom):
            rom_ea_points.append({"rom_ea_candidate": start, "decoded_rom_offset": start,
                                  "basis": span.get("basis"), "global_mapping": False})
    for ref in direct_refs["candidate_references"] + audited_reader_refs:
        start = ref.get("start")
        if isinstance(start, int) and 0 <= start < len(rom):
            rom_ea_points.append({"rom_ea_candidate": start, "decoded_rom_offset": start,
                                  "basis": ref.get("basis"), "global_mapping": False})
    address_maps.append({
        "from_space": "rom_ea_candidate", "to_space": "decoded_rom_offset",
        "status": "OBSERVED_REFERENCE_POINTS_ONLY" if rom_ea_points else "UNRESOLVED",
        "points": sorted(rom_ea_points, key=lambda row: (row["rom_ea_candidate"], row["basis"])),
        "global_mapping": False,
        "basis": "target helper/direct-reader pointer values within the decoded image",
    })

    checksum_intervals = [
        {"start": row.get("coverage_start"), "end_exclusive": row.get("coverage_end_exclusive"),
         "checksum_kind": row.get("checksum_kind"), "status": row.get("status"),
         "interpretation": "CHECKSUM_COVERAGE_NOT_CALIBRATION_OBJECT_BOUNDARY"}
        for row in checksum_rows
        if isinstance(row.get("coverage_start"), int) and isinstance(row.get("coverage_end_exclusive"), int)
    ]

    return {
        "schema": "sh705x-per-rom-layout-evidence-v1",
        "source_identity": source_identity,
        "decoded_image": {"size_bytes": len(rom), "sha256": decoded_sha,
                          "address_interval": [0, len(rom)],
                          "active_end_hint": fingerprint.get("active_end")},
        "processor_and_metadata": {
            "processor": metadata.get("fid_cpu"), "fid": fid, "fid_offset": fid_addr,
            "loader": loader, "loader_offset": loader_addr,
            "bootblock_ff": metadata.get("bootblock_ff"),
            "ramf_pointer_count": metadata.get("ramf_ptrs"),
            "ivt_unique_handler_count": metadata.get("ivt_unique"),
            "reset_pc": fingerprint.get("reset_pc"), "reset_sp": fingerprint.get("reset_sp"),
        },
        "identifier_anchors": anchors,
        "ascii_identifier_candidates": _ascii_identifier_candidates(rom),
        "byte_regions": {
            "fill_byte": fill_byte, "minimum_reported_fill_run_bytes": min_fill_run_bytes,
            "erased_fill_runs": erased_runs,
            "active_regions_complement_of_reported_fill": active_regions,
            "occupancy_block_bytes": occupancy_block_bytes, "occupied_blocks": occupancy,
        },
        "checksum_coverage": checksum_rows,
        "checksum_intervals": checksum_intervals,
        "helper_reference_evidence": helper_refs,
        "direct_reader_reference_evidence": direct_refs,
        "audited_direct_reader_reference_evidence": {
            "status": audited_direct_reader.get("status") or "NOT_SUPPLIED",
            "target_identity": dict(audited_direct_reader.get("target_identity") or {}),
            "source_pins": dict(audited_direct_reader.get("sources") or {}),
            "object_count": len(audited_objects),
            "objects": audited_reader_refs,
            "promotion_performed": False,
        },
        "legacy_profile_layout_heuristic": {
            **dict(profile_layout_heuristic or {}),
            "status": "HEURISTIC_COMPARISON_ONLY" if profile_layout_heuristic else "NOT_SUPPLIED",
            "authoritative_boundary": False,
        },
        "user_supplied_boundaries": [
            {**dict(row), "basis": row.get("basis") or "user_supplied_not_independently_rederived",
             "status": "USER_SUPPLIED_REFERENCE_ONLY", "is_target_proof": False}
            for row in (user_supplied_boundaries or [])
        ],
        "address_maps": address_maps,
        "boundary_resolution": {
            "single_calibration_boundary_selected": False,
            "multiple_regions_preserved": True,
            "checksum_end_is_calibration_end": False,
            "helper_inferred_bounds_are_authoritative": False,
            "conflicts_require_review": True,
        },
    }
