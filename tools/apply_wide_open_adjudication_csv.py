#!/usr/bin/env python3
"""Merge a reviewed candidate CSV back into its immutable adjudication JSON frame."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

ALLOWED = {
    "CONFIRMED_CALIBRATION_STRUCTURE",
    "USEFUL_PARTIAL_STRUCTURE",
    "NON_CALIBRATION_COLLISION",
    "DUPLICATE_OR_REDUNDANT",
    "UNRESOLVED",
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frame", required=True, type=Path)
    parser.add_argument("--review-csv", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    frame = json.loads(args.frame.read_text(encoding="utf-8"))
    rows = {row["candidate_id"]: row for row in frame["candidates"]}
    if len(rows) != len(frame["candidates"]):
        raise ValueError("input frame has duplicate candidate IDs")

    seen = set()
    with args.review_csv.open(newline="", encoding="utf-8") as stream:
        for review in csv.DictReader(stream):
            candidate_id = review.get("candidate_id", "")
            if candidate_id not in rows:
                raise ValueError(f"review CSV contains unknown candidate ID: {candidate_id!r}")
            if candidate_id in seen:
                raise ValueError(f"review CSV contains duplicate candidate ID: {candidate_id!r}")
            seen.add(candidate_id)
            disposition = (review.get("review_primary_disposition") or "").strip()
            rationale = (review.get("review_rationale") or "").strip()
            if not disposition:
                continue
            if disposition not in ALLOWED:
                raise ValueError(f"invalid disposition for {candidate_id}: {disposition!r}")
            if not rationale:
                raise ValueError(f"missing rationale for adjudicated candidate {candidate_id}")
            row = rows[candidate_id]
            row["review_primary_disposition"] = disposition
            row["review_secondary_flags"] = [
                value.strip() for value in (review.get("review_secondary_flags") or "").split(";")
                if value.strip()
            ]
            row["review_rationale"] = rationale
            row["reviewer"] = (review.get("reviewer") or "").strip()
            row["reviewed_at_utc"] = (review.get("reviewed_at_utc") or "").strip()

    if seen != set(rows):
        missing = sorted(set(rows) - seen)
        raise ValueError(f"review CSV candidate set mismatch; missing {len(missing)} IDs")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(frame, indent=2) + "\n", encoding="utf-8")
    completed = sum(bool(row.get("review_primary_disposition")) for row in frame["candidates"])
    print(json.dumps({
        "output": str(args.output),
        "candidate_count": len(frame["candidates"]),
        "adjudicated_count": completed,
        "pending_count": len(frame["candidates"]) - completed,
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
