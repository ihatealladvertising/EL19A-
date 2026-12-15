#!/usr/bin/env python3
"""Reconcile the preserved 100-row triage slice to the actual V22 membership TSV."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path


def merge_rows(
    source_rows: list[dict[str, str]],
    membership_rows: list[dict[str, str]],
) -> list[dict[str, str]]:
    membership_by_address: dict[str, dict[str, str]] = {}
    for row in membership_rows:
        address = row.get("address_hex", "")
        if not address or address in membership_by_address:
            raise ValueError(f"missing or duplicate V22 membership address: {address!r}")
        membership_by_address[address] = row

    source_addresses = [row.get("address_hex", "") for row in source_rows]
    if len(set(source_addresses)) != len(source_addresses):
        raise ValueError("duplicate source candidate address")
    if set(source_addresses) != set(membership_by_address):
        raise ValueError("source and V22 membership address sets differ")

    results = []
    for source in source_rows:
        address = source["address_hex"]
        member = membership_by_address[address]
        root = member.get("in_v22_root", "").strip().lower() == "true"
        axis = member.get("in_v22_axis", "").strip().lower() == "true"
        alias = member.get("alias_overlap", "").strip().lower() == "true"
        if root:
            status = "ROOT_MATCH"
        elif axis:
            status = "AXIS_MATCH"
        elif alias:
            status = "ALIAS_OVERLAP"
        else:
            status = "NOT_REPRESENTED"
        updated = dict(source)
        updated["v22_status"] = status
        if status == "NOT_REPRESENTED":
            updated["v22_note"] = (
                "No root, axis, or alias/extent match in actual V22; "
                "calibration relevance remains unresolved."
            )
        else:
            updated["v22_note"] = f"Actual V22 membership: {status}."
        results.append(updated)
    return results


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--membership", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    with args.source.open("r", encoding="utf-8", newline="") as handle:
        source_rows = list(csv.DictReader(handle, delimiter="\t"))
        fields = list(source_rows[0].keys()) if source_rows else []
    with args.membership.open("r", encoding="utf-8", newline="") as handle:
        membership_rows = list(csv.DictReader(handle, delimiter="\t"))
    results = merge_rows(source_rows, membership_rows)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    print(f"wrote {len(results)} triage rows to {args.out}")


if __name__ == "__main__":
    main()
