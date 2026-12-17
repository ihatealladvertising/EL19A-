#!/usr/bin/env python3
"""Anchor-free exact-context discrimination for V3 reader-derived byte samples.

This is a location-only diagnostic. It measures how many exact occurrences remain
when the actual bytes following a scanner-derived sample are included. Window
lengths describe byte fingerprints only; they are not candidate extents.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


def _number(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value, 16) if value.lower().startswith("0x") else int(value)
        except ValueError:
            return None
    return None


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _occurrences(rom: bytes, sample: bytes, alignment: int, seed_alignment: int, cap: int) -> dict:
    total = 0
    offsets: list[int] = []
    pos = rom.find(sample)
    while pos >= 0:
        if pos % alignment == seed_alignment:
            total += 1
            if len(offsets) < cap:
                offsets.append(pos)
        pos = rom.find(sample, pos + 1)
    return {
        "total_match_count": total,
        "match_offsets": offsets,
        "match_list_truncated": total > len(offsets),
    }


def build_context_report(
    rom: bytes,
    sample_report: dict,
    *,
    window_sizes: tuple[int, ...] = (2, 4, 8, 16, 32, 64, 128),
    max_occurrences: int = 512,
) -> dict:
    target_sha = _sha256(rom)
    if str(sample_report.get("target_rom_sha256") or "").lower() != target_sha:
        raise ValueError("sample report target ROM identity does not match supplied ROM")
    if max_occurrences <= 0:
        raise ValueError("max_occurrences must be positive")
    sizes = tuple(sorted(set(int(x) for x in window_sizes)))
    if not sizes or any(x <= 0 for x in sizes):
        raise ValueError("window sizes must be positive")
    if not sample_report.get("input_contract", {}).get("known_good_anchor_input") is False:
        raise ValueError("sample report does not certify anchor-free sample formation")

    contexts: list[dict] = []
    for sample in sample_report.get("samples") or []:
        seed = _number(sample.get("seed_address"))
        alignment = _number(sample.get("element_width_bytes")) or _number(sample.get("sample_byte_length"))
        if alignment not in (1, 2, 4) or seed is None or seed < 0 or seed >= len(rom):
            continue
        seed_kind = str(sample.get("sample_kind") or "unknown")
        for size in sizes:
            if size < alignment or seed + size > len(rom):
                continue
            raw = rom[seed:seed + size]
            occurrences = _occurrences(
                rom, raw, alignment=alignment, seed_alignment=seed % alignment,
                cap=max_occurrences,
            )
            contexts.append({
                "context_id": f"{sample.get('sample_id')}:{size}",
                "source_sample_id": sample.get("sample_id"),
                "sample_kind": seed_kind,
                "seed_address": f"0x{seed:06X}",
                "seed_address_space": sample.get("seed_address_space"),
                "element_alignment_bytes": alignment,
                "context_window_bytes": size,
                "context_sha256": _sha256(raw),
                "context_hex": raw.hex(),
                "distinct_byte_values": len(set(raw)),
                "byte_diversity_class": (
                    "uniform" if len(set(raw)) == 1 else
                    "low_diversity" if len(set(raw)) <= 4 else "mixed"
                ),
                "occurrence_search": occurrences,
                "interpretation": (
                    "Exact byte context from a reader-derived seed; window length is "
                    "a fingerprint size, not a complete object extent."
                ),
            })

    contexts.sort(key=lambda row: (
        row["seed_address"], row["context_window_bytes"], row["context_id"]
    ))
    return {
        "schema": "sh705x-reader-context-discrimination-v1",
        "target_rom_sha256": target_sha,
        "input_contract": {
            "seed_source": "V3 reader-sample probe output only",
            "known_good_anchor_input": False,
            "uprev_crosswalk_input": False,
            "donor_input": False,
        },
        "search_policy": {
            "search_scope": "entire_decoded_image",
            "alignment": "element-width relative to decoded file offset",
            "window_sizes_bytes": list(sizes),
            "maximum_occurrences_per_context": max_occurrences,
            "context_window_is_object_extent": False,
            "candidate_count_added": 0,
            "xml_declarations_added": 0,
            "semantic_equivalence_asserted": False,
            "rom_modified": False,
        },
        "summary": {
            "reader_seed_count": len(sample_report.get("samples") or []),
            "context_fingerprint_count": len(contexts),
            "unique_contexts_with_one_occurrence": sum(
                row["occurrence_search"]["total_match_count"] == 1 for row in contexts
            ),
            "contexts_with_multiple_occurrences": sum(
                row["occurrence_search"]["total_match_count"] > 1 for row in contexts
            ),
            "contexts_without_occurrence": sum(
                row["occurrence_search"]["total_match_count"] == 0 for row in contexts
            ),
            "candidate_count_added": 0,
            "xml_declarations_added": 0,
        },
        "contexts": contexts,
        "evaluation_after_discovery": None,
    }


def evaluate_contexts_after_discovery(report: dict, anchors: dict) -> dict:
    hits_by_address: dict[int, list[str]] = {}
    for row in report.get("contexts") or []:
        context_id = str(row.get("context_id") or "")
        for address in (row.get("occurrence_search") or {}).get("match_offsets") or []:
            hits_by_address.setdefault(int(address), []).append(context_id)

    rows = []
    for anchor in anchors.get("anchors") or []:
        locations: list[int] = []
        address = _number(anchor.get("address"))
        if address is None:
            address = _number(anchor.get("target_file_offset"))
        if address is not None:
            locations.append(address)
        for value in (anchor.get("provider_expectation") or {}).get("source_addresses") or []:
            parsed = _number(value)
            if parsed is not None:
                locations.append(parsed)
        unique = sorted(set(locations))
        matches = [
            {"address": f"0x{address:06X}", "context_ids": sorted(set(hits_by_address[address]))}
            for address in unique if address in hits_by_address
        ]
        rows.append({
            "anchor_id": anchor.get("anchor_id"),
            "anchor_class": anchor.get("anchor_class"),
            "evaluation_locations": [f"0x{x:06X}" for x in unique],
            "matched_locations": matches,
            "status": "context_occurrence_match" if matches else "no_context_occurrence_match",
            "is_scanner_detection": False,
            "is_xml_recovery": False,
        })
    return {
        "labels_attached_after_context_search": True,
        "anchors_used_as_context_seeds": False,
        "anchor_count": len(rows),
        "anchors_with_context_occurrence_match": sum(
            row["status"] == "context_occurrence_match" for row in rows
        ),
        "anchor_rows": rows,
        "interpretation": (
            "Exact byte-context matches help discriminate repeated scalar values from "
            "more distinctive regions. They remain location hypotheses, not scanner "
            "detections, complete extents, reader links, semantic identities, or XML recoveries."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--sample-report", required=True, type=Path)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--evaluation-anchors", type=Path)
    parser.add_argument("--window-sizes", default="2,4,8,16,32,64,128")
    parser.add_argument("--max-occurrences", type=int, default=512)
    args = parser.parse_args()

    rom = args.rom.read_bytes()
    observed = _sha256(rom)
    if observed.lower() != args.expected_sha256.lower():
        raise SystemExit(f"ROM SHA-256 mismatch: expected {args.expected_sha256.lower()}, got {observed}")
    sample_report = json.loads(args.sample_report.read_text(encoding="utf-8"))
    sizes = tuple(int(x.strip(), 0) for x in args.window_sizes.split(",") if x.strip())
    report = build_context_report(rom, sample_report, window_sizes=sizes, max_occurrences=args.max_occurrences)
    if args.evaluation_anchors:
        anchors = json.loads(args.evaluation_anchors.read_text(encoding="utf-8"))
        report["evaluation_after_discovery"] = evaluate_contexts_after_discovery(report, anchors)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        "Reader context probe:",
        f"seeds={report['summary']['reader_seed_count']}",
        f"contexts={report['summary']['context_fingerprint_count']}",
        f"unique={report['summary']['unique_contexts_with_one_occurrence']}",
        "candidate-added=0",
        "xml-added=0",
    )


if __name__ == "__main__":
    main()
