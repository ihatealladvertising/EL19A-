#!/usr/bin/env python3
"""Explicit, decoded-image-hash-pinned SH705x address aliases.

This is an ECU/image evidence adapter, not processor instruction semantics.
Mappings are opt-in and fail closed on identity, range, or extent errors.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, List, Mapping, Optional, Tuple

ADDRESS_ALIAS_SCHEMA = "sh705x-address-alias-map-v1"


def _hex_int(value: Any) -> Optional[int]:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        if text.startswith(("0x", "0X")):
            text = text[2:]
        try:
            return int(text, 16)
        except ValueError:
            return None
    return None


def validate_address_alias_map(alias_map: dict, rom_sha256: str, rom_size: int) -> Tuple[bool, List[str], Optional[dict]]:
    """Validate and normalize an alias map against decoded ROM identity/size."""
    errors: List[str] = []
    if not isinstance(alias_map, dict):
        return False, ["alias map must be a JSON object"], None
    if alias_map.get("schema") != ADDRESS_ALIAS_SCHEMA:
        errors.append("unsupported or missing schema: {!r} (expected {})".format(alias_map.get("schema"), ADDRESS_ALIAS_SCHEMA))
    alias_id = alias_map.get("alias_id")
    if not isinstance(alias_id, str) or not alias_id.strip():
        errors.append("alias_id must be a non-empty string")
    target_sha = alias_map.get("target_rom_sha256")
    if not isinstance(target_sha, str) or len(target_sha.strip()) != 64:
        errors.append("target_rom_sha256 must be a 64-character SHA-256")
    elif any(ch not in "0123456789abcdefABCDEF" for ch in target_sha.strip()):
        errors.append("target_rom_sha256 must be hexadecimal")
    elif target_sha.strip().lower() != (rom_sha256 or "").strip().lower():
        errors.append("target ROM SHA-256 mismatch: map={} observed={}".format(target_sha, rom_sha256))
    if isinstance(rom_size, bool) or not isinstance(rom_size, int) or rom_size <= 0:
        errors.append("decoded ROM size must be a positive integer")

    aliases = alias_map.get("aliases")
    if not isinstance(aliases, list) or not aliases:
        errors.append("aliases must be a non-empty array")
        aliases = []
    normalized: List[dict] = []
    seen_ids = set()
    seen_ranges: List[Tuple[str, int, int]] = []
    for index, raw in enumerate(aliases):
        if not isinstance(raw, dict):
            errors.append("aliases[{}] must be an object".format(index))
            continue
        aid = raw.get("id")
        if not isinstance(aid, str) or not aid.strip():
            errors.append("aliases[{}].id must be a non-empty string".format(index))
            continue
        aid = aid.strip()
        if aid in seen_ids:
            errors.append("aliases[{}] ({}) duplicates an alias id".format(index, aid))
            continue
        seen_ids.add(aid)
        source_space = raw.get("source_space", "RAM_EA")
        backing_space = raw.get("backing_space", "ROM_EA")
        if not isinstance(source_space, str) or not source_space.strip():
            errors.append("aliases[{}] ({}): source_space must be a non-empty string".format(index, aid))
            continue
        if not isinstance(backing_space, str) or not backing_space.strip():
            errors.append("aliases[{}] ({}): backing_space must be a non-empty string".format(index, aid))
            continue
        source_start = _hex_int(raw.get("source_start"))
        source_end = _hex_int(raw.get("source_end_exclusive"))
        backing_start = _hex_int(raw.get("backing_start"))
        length = _hex_int(raw.get("length"))
        delta = _hex_int(raw.get("rom_ea_to_file_offset_delta", 0))
        if delta is None:
            errors.append("aliases[{}] ({}): invalid rom_ea_to_file_offset_delta".format(index, aid))
            continue
        if None in (source_start, source_end, backing_start, length):
            errors.append("aliases[{}] ({}): source_start/source_end_exclusive/backing_start/length must be integers".format(index, aid))
            continue
        if source_start < 0 or source_end <= source_start:
            errors.append("aliases[{}] ({}): source range must be non-empty and nonnegative".format(index, aid))
            continue
        if backing_start < 0 or length <= 0 or length != source_end - source_start:
            errors.append("aliases[{}] ({}): length must equal source range size and be positive".format(index, aid))
            continue
        file_start = backing_start + delta
        if file_start < 0 or file_start + length > max(rom_size, 0):
            errors.append("aliases[{}] ({}): backing range exceeds ROM size after ROM-EA/file-offset translation".format(index, aid))
            continue
        source_space, backing_space = source_space.strip(), backing_space.strip()
        if any(space == source_space and not (source_end <= old_start or source_start >= old_end)
               for space, old_start, old_end in seen_ranges):
            errors.append("aliases[{}] ({}): source range overlaps another alias".format(index, aid))
            continue
        seen_ranges.append((source_space, source_start, source_end))
        normalized.append({
            "id": aid, "source_space": source_space, "source_start": source_start,
            "source_end_exclusive": source_end, "backing_space": backing_space,
            "backing_start": backing_start, "length": length,
            "rom_ea_to_file_offset_delta": delta,
            "rom_ea_to_file_offset_delta_explicit": "rom_ea_to_file_offset_delta" in raw,
            "provenance": raw.get("provenance"),
        })

    crosswalk = alias_map.get("object_crosswalk")
    if crosswalk is not None and not isinstance(crosswalk, list):
        errors.append("object_crosswalk must be an array when supplied")
        crosswalk = None
    if isinstance(crosswalk, list):
        for index, row in enumerate(crosswalk):
            if not isinstance(row, dict):
                errors.append("object_crosswalk[{}] must be an object".format(index))
                continue
            ram_ea, mirror_ea, extent = (_hex_int(row.get("ram_ea")),
                                          _hex_int(row.get("mirror_rom_ea")),
                                          _hex_int(row.get("extent_bytes")))
            origins = row.get("origin_oem_rom_ea")
            if ram_ea is None or mirror_ea is None or extent is None or extent <= 0:
                errors.append("object_crosswalk[{}] has invalid RAM/ROM address or extent".format(index))
                continue
            if not isinstance(origins, list) or not origins or any(_hex_int(x) is None for x in origins):
                errors.append("object_crosswalk[{}].origin_oem_rom_ea must be a non-empty array of addresses".format(index))
                continue
            covering = [a for a in normalized if a["source_start"] <= ram_ea < a["source_end_exclusive"]]
            if len(covering) != 1:
                errors.append("object_crosswalk[{}] RAM address is not uniquely covered by an alias".format(index))
                continue
            alias = covering[0]
            offset = ram_ea - alias["source_start"]
            if mirror_ea != alias["backing_start"] + offset:
                errors.append("object_crosswalk[{}] mirror_rom_ea conflicts with the page alias".format(index))
            if offset + extent > alias["length"]:
                errors.append("object_crosswalk[{}] extent crosses the alias boundary".format(index))

    if errors:
        return False, errors, None
    return True, [], {
        "schema": ADDRESS_ALIAS_SCHEMA,
        "alias_id": alias_id.strip(),
        "target_rom_sha256": target_sha.strip().lower(),
        "aliases": normalized,
        "object_crosswalk": crosswalk,
    }


def load_address_alias_map(path, expected_rom_sha256=None, rom_size=None):
    """Load and validate a map; callers must provide decoded SHA-256 and size."""
    map_path = Path(path)
    if not map_path.is_file():
        raise ValueError("alias map not found: {}".format(map_path))
    try:
        raw = json.loads(map_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("invalid alias map JSON: {}".format(exc)) from exc
    if expected_rom_sha256 is None or rom_size is None:
        raise ValueError("expected decoded ROM SHA-256 and rom_size are required")
    ok, errors, normalized = validate_address_alias_map(raw, expected_rom_sha256, rom_size)
    if not ok:
        raise ValueError("; ".join(errors))
    return normalized


def resolve_alias_address(address, alias_map, rom_size, extent_bytes=0):
    """Return (decoded file offset, alias id, byte offset, backing ROM EA), or None."""
    if isinstance(address, bool) or not isinstance(address, int) or not alias_map:
        return None
    extent = max(int(extent_bytes or 0), 1)
    for alias in alias_map.get("aliases", []):
        start, end = alias["source_start"], alias["source_end_exclusive"]
        if start <= address < end:
            offset = address - start
            if offset + extent > alias["length"]:
                return None
            resolved_rom_ea = alias["backing_start"] + offset
            file_offset = resolved_rom_ea + alias["rom_ea_to_file_offset_delta"]
            if file_offset < 0 or file_offset + extent > rom_size:
                return None
            return (file_offset, alias["id"], offset, resolved_rom_ea)
    return None


def _element_width(element_type: Any) -> Optional[int]:
    normalized = str(element_type or "").lower()
    if normalized in ("uint8", "int8", "ubyte", "byte", "sbyte"):
        return 1
    if normalized in ("uint16", "int16", "uword", "word", "sword"):
        return 2
    if normalized in ("uint32", "int32", "ulong", "slong"):
        return 4
    return None


def _extent_for_call(call: Mapping[str, Any], register: int) -> int:
    if register == 4:
        width = _element_width(call.get("elem_type"))
        count = (call.get("dim1") or 0) * (call.get("dim2") or 0)
    elif register == 5:
        width = _element_width(call.get("axis1_type"))
        count = call.get("dim1") or 0
    else:
        width = _element_width(call.get("axis2_type"))
        count = call.get("dim2") or 0
    return max(int(count) * int(width or 1), 1)


def _crosswalk_matches(raw_address: int, extent_bytes: int, alias_map: Mapping[str, Any]) -> List[dict]:
    matches = []
    for row in alias_map.get("object_crosswalk") or []:
        ram_ea = _hex_int(row.get("ram_ea"))
        if ram_ea != raw_address:
            continue
        matches.append({
            "origin_oem_rom_ea": [_hex_int(x) for x in row.get("origin_oem_rom_ea") or []],
            "ram_ea": ram_ea,
            "mirror_rom_ea": _hex_int(row.get("mirror_rom_ea")),
            "extent_bytes": _hex_int(row.get("extent_bytes")),
            "extent_match": _hex_int(row.get("extent_bytes")) == extent_bytes,
            "supplied_status": row.get("supplied_status"),
        })
    return matches


def apply_address_aliases(calls, alias_map, rom):
    """Resolve eligible R4/R5/R6 arguments; preserve raw registers and full provenance."""
    rom_size = len(rom)
    resolved_count = unresolved_count = extent_rejected = 0
    by_reason = {}
    by_register = {"r4": 0, "r5": 0, "r6": 0}
    unresolved_observations = []
    for call in calls:
        call.setdefault("address_aliases", {})
        for register, field in ((4, "table"), (5, "axis1"), (6, "axis2")):
            raw = call.get("raw_r{}".format(register))
            if raw is None:
                continue
            if field == "axis1" and call.get("kind") not in ("2D_AXIS", "3D_AXIS"):
                continue
            if field == "axis2" and call.get("kind") != "3D_AXIS":
                continue
            extent = _extent_for_call(call, register)
            key = "r{}".format(register)
            if call.get(field) is not None:
                call["address_aliases"][key] = {
                    "raw_address": raw, "source_address_space": "pre_resolved_rom_pointer",
                    "source_address": raw, "resolved": call.get(field),
                    "resolved_file_offset": call.get(field), "alias_id": None,
                    "byte_offset": None, "extent_bytes": extent,
                    "extent_validation": {"status": "not_required_pre_resolved"},
                    "status": "already_resolved_rom_cal",
                }
                continue

            alias = next((a for a in alias_map.get("aliases", [])
                          if isinstance(raw, int) and not isinstance(raw, bool)
                          and a["source_start"] <= raw < a["source_end_exclusive"]), None)
            if alias is None:
                unresolved_count += 1
                status = "unresolved_unmapped_pointer"
                by_reason[status] = by_reason.get(status, 0) + 1
                unresolved_observations.append({
                    "call_pc": call.get("call_pc"), "register": key, "raw_address": raw,
                    "extent_bytes": extent, "status": status,
                })
                call["address_aliases"][key] = {
                    "raw_address": raw, "source_address_space": "unmapped_source_address",
                    "source_address": raw, "resolved": None, "resolved_file_offset": None,
                    "resolved_rom_ea": None, "alias_map_id": alias_map.get("alias_id"),
                    "alias_id": None, "byte_offset": None, "offset": None,
                    "extent_bytes": extent,
                    "extent_validation": {"status": "not_attempted_unmapped"},
                    "origin_crosswalk_matches": [],
                    "origin_crosswalk_status": "no_supplied_origin_crosswalk_match",
                    "status": status,
                }
                continue

            offset = raw - alias["source_start"]
            resolved_rom_ea = alias["backing_start"] + offset
            resolved_file_offset = resolved_rom_ea + alias["rom_ea_to_file_offset_delta"]
            fits_alias = offset + extent <= alias["length"]
            fits_file = resolved_file_offset >= 0 and resolved_file_offset + extent <= rom_size
            crosswalk = _crosswalk_matches(raw, extent, alias_map)
            if not (fits_alias and fits_file):
                extent_rejected += 1
                status = "extent_crosses_alias_end_or_oob"
                by_reason[status] = by_reason.get(status, 0) + 1
                call["address_aliases"][key] = {
                    "raw_address": raw, "source_address_space": alias["source_space"],
                    "source_address": raw, "resolved": None, "resolved_file_offset": None,
                    "resolved_rom_ea": resolved_rom_ea, "alias_map_id": alias_map.get("alias_id"),
                    "alias_id": alias["id"], "byte_offset": offset, "offset": offset,
                    "extent_bytes": extent,
                    "extent_validation": {
                        "status": "failed", "fits_alias_range": fits_alias,
                        "fits_decoded_file": fits_file, "requested_bytes": extent,
                        "remaining_alias_bytes": alias["length"] - offset,
                    },
                    "origin_crosswalk_matches": crosswalk,
                    "origin_crosswalk_status": "supplied_crosswalk_match" if crosswalk else "unverified_origin_not_in_supplied_crosswalk",
                    "status": status,
                }
                continue

            call[field] = resolved_file_offset
            resolved_count += 1
            by_register[key] += 1
            call["address_aliases"][key] = {
                "raw_address": raw, "source_address_space": alias["source_space"],
                "source_address": raw, "resolved": resolved_file_offset,
                "resolved_file_offset": resolved_file_offset,
                "resolved_rom_ea": resolved_rom_ea, "backing_address_space": alias["backing_space"],
                "alias_map_id": alias_map.get("alias_id"), "alias_id": alias["id"],
                "byte_offset": offset, "offset": offset, "extent_bytes": extent,
                "extent_validation": {
                    "status": "passed", "fits_alias_range": True, "fits_decoded_file": True,
                    "requested_bytes": extent, "remaining_alias_bytes": alias["length"] - offset,
                },
                "origin_crosswalk_matches": crosswalk,
                "origin_crosswalk_status": "supplied_crosswalk_match" if crosswalk else "unverified_origin_not_in_supplied_crosswalk",
                "status": "alias_resolved",
            }
    return {
        "alias_resolved_arguments": resolved_count, "resolved_by_register": by_register,
        "unresolved_ram_pointers": unresolved_count, "extent_rejected": extent_rejected,
        "by_reason": by_reason, "unresolved_observations": unresolved_observations,
    }
