#!/usr/bin/env python3
"""Selectable SH705x scan addressing strategies for the auto-definition pipeline."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
from typing import Optional
from tools.nissan_sh705x_address_aliases import apply_address_aliases, validate_address_alias_map

SCAN_TYPES = ("standard", "alias-aware")


def resolve_scan_alias_map(calls: list[dict], rom_bytes: bytes, *,
                           scan_type: str = "standard",
                           address_map_path: Optional[Path | str] = None,
                           repo_root: Path | str = ".") -> tuple[Optional[dict], Optional[dict]]:
    """Resolve RAM pointers before grouping, with strict decoded-image pinning."""
    if scan_type not in SCAN_TYPES:
        raise ValueError("scan_type must be one of: " + ", ".join(SCAN_TYPES))
    if scan_type == "standard":
        if address_map_path is not None:
            raise ValueError("address_map_path requires scan_type='alias-aware'")
        return None, None
    if address_map_path is None:
        raise ValueError("scan_type='alias-aware' requires a hash-pinned address_map_path")
    root = Path(repo_root).resolve()
    map_path = Path(address_map_path)
    if not map_path.is_absolute():
        map_path = root / map_path
    if not map_path.is_file():
        raise ValueError(f"Address alias map not found: {map_path}")
    map_bytes = map_path.read_bytes()
    try:
        raw_map = json.loads(map_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Invalid address alias map JSON: {exc}") from exc
    rom_sha = hashlib.sha256(rom_bytes).hexdigest()
    valid, errors, normalized = validate_address_alias_map(raw_map, rom_sha, len(rom_bytes))
    if not valid or normalized is None:
        raise ValueError("Address alias map validation failed: " + "; ".join(errors))
    stats = apply_address_aliases(calls, normalized, rom_bytes)
    details = {
        "path": str(map_path),
        "file_sha256": hashlib.sha256(map_bytes).hexdigest(),
        "file_size_bytes": len(map_bytes),
        "schema": normalized["schema"],
        "alias_map_id": normalized["alias_id"],
        "target_rom_sha256": normalized["target_rom_sha256"],
        "alias_count": len(normalized["aliases"]),
        "address_space": "decoded_rom_file_offset",
        "semantic_equivalence_asserted": False,
        "is_target_proof": False,
    }
    return details, stats
