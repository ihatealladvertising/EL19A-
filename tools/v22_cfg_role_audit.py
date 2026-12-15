#!/usr/bin/env python3
"""Audit CFG observation roles and V22 reconciliation arithmetic."""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


def _truth(value: str) -> bool:
    return str(value).strip().lower() == "true"


def audit(sweep_rows: list[dict[str, str]], reconciliation_rows: list[dict[str, str]]) -> dict:
    role_addresses: dict[str, set[int]] = {
        "table": set(), "axis1": set(), "axis2": set()
    }
    address_roles: dict[int, set[str]] = defaultdict(set)
    for row in sweep_rows:
        role = row.get("addr_type", "")
        if role not in role_addresses:
            raise ValueError(f"unexpected CFG observation role: {role!r}")
        address = int(row["address"])
        role_addresses[role].add(address)
        address_roles[address].add(role)

    table = role_addresses["table"]
    axis1 = role_addresses["axis1"]
    axis2 = role_addresses["axis2"]
    axis_union = axis1 | axis2
    combined = table | axis_union
    multiple_role_patterns = Counter(
        "+".join(sorted(roles))
        for roles in address_roles.values()
        if len(roles) > 1
    )

    recon_by_address: dict[int, dict[str, str]] = {}
    for row in reconciliation_rows:
        address = int(row["address"])
        if address in recon_by_address:
            raise ValueError(f"duplicate CFG reconciliation address: {row.get('address_hex')}")
        recon_by_address[address] = row
    if set(recon_by_address) != combined:
        missing = sorted(combined - set(recon_by_address))
        extra = sorted(set(recon_by_address) - combined)
        raise ValueError(f"CFG reconciliation address-set mismatch; missing={missing}, extra={extra}")

    class_counts = Counter(row["classification"] for row in reconciliation_rows)
    if sum(class_counts.values()) != len(combined):
        raise ValueError("reconciliation classification counts do not sum to unique address count")

    top_level = sum(_truth(row.get("is_top_level", "")) for row in reconciliation_rows)
    axis_only = sum(_truth(row.get("is_axis_only", "")) for row in reconciliation_rows)
    if top_level + axis_only != len(combined):
        raise ValueError("top-level and axis-only CFG roles are not a disjoint partition")

    v22_root = sum(_truth(row.get("in_v22_root", "")) for row in reconciliation_rows)
    v22_axis = sum(_truth(row.get("in_v22_axis", "")) for row in reconciliation_rows)
    v22_both = sum(
        _truth(row.get("in_v22_root", "")) and _truth(row.get("in_v22_axis", ""))
        for row in reconciliation_rows
    )
    v22_union = v22_root + v22_axis - v22_both
    if v22_union != sum(
        _truth(row.get("in_v22_root", "")) or _truth(row.get("in_v22_axis", ""))
        for row in reconciliation_rows
    ):
        raise ValueError("V22 root/axis overlap arithmetic mismatch")

    return {
        "observation_rows": len(sweep_rows),
        "unique_table_addresses": len(table),
        "unique_axis1_addresses": len(axis1),
        "unique_axis2_addresses": len(axis2),
        "unique_axis_union_addresses": len(axis_union),
        "unique_combined_addresses": len(combined),
        "unique_axis_only_addresses": len(axis_union - table),
        "unique_addresses_with_multiple_observation_roles": sum(multiple_role_patterns.values()),
        "multiple_role_patterns": dict(sorted(multiple_role_patterns.items())),
        "cfg_role_partition": {
            "top_level_addresses": top_level,
            "axis_only_addresses": axis_only,
            "sum": top_level + axis_only,
        },
        "reconciliation_classifications": dict(sorted(class_counts.items())),
        "reconciliation_classification_sum": sum(class_counts.values()),
        "v22_membership": {
            "root_matches_including_dual_role": v22_root,
            "axis_matches_including_dual_role": v22_axis,
            "both_root_and_axis": v22_both,
            "represented_union": v22_union,
            "not_represented_or_hold": len(combined) - v22_union,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sweep", type=Path, required=True)
    parser.add_argument("--reconciliation", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    with args.sweep.open("r", encoding="utf-8", newline="") as handle:
        sweep = list(csv.DictReader(handle, delimiter="\t"))
    with args.reconciliation.open("r", encoding="utf-8", newline="") as handle:
        recon = list(csv.DictReader(handle, delimiter="\t"))
    result = audit(sweep, recon)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
