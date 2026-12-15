"""Strict address-space-aware reconciliation for direct-read candidate records."""
from __future__ import annotations


def _candidate_address(candidate: dict) -> int | None:
    # Producer fields: candidates carry base/base_hex and address/address_hex.
    # Do not accept the obsolete consumer-only target_hex field.
    for key in ("address", "base"):
        value = candidate.get(key)
        if isinstance(value, int) and not isinstance(value, bool):
            return value
    for key in ("address_hex", "base_hex"):
        value = candidate.get(key)
        if isinstance(value, str) and value.strip():
            try:
                return int(value, 16)
            except ValueError:
                return None
    return None


def classify_candidate(candidate: dict, inventory: list[dict]) -> str:
    address = _candidate_address(candidate)
    space = candidate.get("address_space")
    if address is None or not isinstance(space, str) or not space:
        return "UNJOINABLE_SCHEMA_OR_ADDRESS_SPACE"

    roots = {
        int(row["address_numeric"])
        for row in inventory
        if row.get("role") == "ROOT"
        and row.get("address_numeric")
        and row.get("address_space") == space
    }
    axes = {
        int(row["address_numeric"])
        for row in inventory
        if row.get("role") == "AXIS"
        and row.get("address_numeric")
        and row.get("address_space") == space
    }
    # If the numeric address exists in another space, never silently join it.
    all_addresses = {
        int(row["address_numeric"])
        for row in inventory
        if row.get("address_numeric")
    }
    if address in roots:
        return "ROOT_MATCH"
    if address in axes:
        return "AXIS_MATCH"
    if address in all_addresses:
        return "UNJOINABLE_SCHEMA_OR_ADDRESS_SPACE"
    return "ABSENT_FROM_V22"
