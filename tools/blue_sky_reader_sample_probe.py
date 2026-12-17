#!/usr/bin/env python3
"""Diagnostic-only search for exact occurrences of alias-reader-backed byte samples.

This probe never emits scanner candidates, geometry, axes, semantics, or XML. It
uses only normal V3 direct-reader outputs as seeds. Calibration anchors, when
supplied, are joined strictly after the byte search as evaluation labels.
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


def _aligned_occurrences(data: bytes, sample: bytes, alignment: int, cap: int) -> dict:
    """Count exact occurrences across decoded-image offsets, retaining a bounded list."""
    if not sample:
        raise ValueError("sample cannot be empty")
    total = 0
    offsets: list[int] = []
    pos = data.find(sample)
    while pos >= 0:
        if pos % alignment == 0:
            total += 1
            if len(offsets) < cap:
                offsets.append(pos)
        pos = data.find(sample, pos + 1)
    return {
        "total_match_count": total,
        "match_offsets": offsets,
        "match_list_truncated": total > len(offsets),
    }


def _sparse_pattern_occurrences(
    rom: bytes, base: int, offsets: list[int], width: int, cap: int
) -> dict:
    """Find bases matching only the actual observed read words at their relative offsets."""
    segments = []
    for offset in offsets:
        start = base + offset
        end = start + width
        if offset < 0 or end > len(rom):
            return {"status": "invalid_observed_span", "total_match_count": 0,
                    "match_offsets": [], "match_list_truncated": False, "segments": []}
        segments.append({"offset": offset, "bytes": rom[start:end]})
    if not segments:
        return {"status": "no_observed_offsets", "total_match_count": 0,
                "match_offsets": [], "match_list_truncated": False, "segments": []}

    first = segments[0]
    first_bytes = first["bytes"]
    match_bases: list[int] = []
    total = 0
    pos = rom.find(first_bytes)
    while pos >= 0:
        candidate_base = pos - first["offset"]
        if candidate_base >= 0 and candidate_base % width == base % width:
            if all(
                rom[candidate_base + segment["offset"]:
                    candidate_base + segment["offset"] + width] == segment["bytes"]
                for segment in segments
            ):
                total += 1
                if len(match_bases) < cap:
                    match_bases.append(candidate_base)
        pos = rom.find(first_bytes, pos + 1)

    signature = b"".join(
        int(segment["offset"]).to_bytes(4, "big") + segment["bytes"]
        for segment in segments
    )
    return {
        "status": "matched_observed_words_at_relative_offsets",
        "total_match_count": total,
        "match_offsets": match_bases,
        "match_list_truncated": total > len(match_bases),
        "segments": [
            {"offset": segment["offset"], "sample_hex": segment["bytes"].hex()}
            for segment in segments
        ],
        "sample_signature_sha256": _sha256(signature),
    }


def build_reader_sample_report(rom: bytes, hypotheses: dict, *, max_occurrences: int = 256) -> dict:
    if max_occurrences <= 0:
        raise ValueError("max_occurrences must be positive")
    target_sha = _sha256(rom)
    if str(hypotheses.get("target_rom_sha256") or "").lower() != target_sha:
        raise ValueError("hypotheses target_rom_sha256 does not match the supplied ROM")

    direct = hypotheses.get("direct_reader_candidate_discovery") or {}
    config = direct.get("configuration") or {}
    if config.get("enabled") is not True:
        raise ValueError("V3 direct-reader candidate discovery is not enabled in the hypotheses")
    if config.get("eligible_address_space") != "file_offset":
        raise ValueError("V3 direct-reader candidate domain is not file_offset")

    samples: list[dict] = []
    rejected_controls: list[dict] = []
    seen: set[str] = set()

    # Already formed V3 scalar candidates: exact observed load width only.
    for candidate in hypotheses.get("candidates") or []:
        if candidate.get("candidate_kind") != "direct_reader_candidate":
            continue
        if candidate.get("address_space") != "file_offset":
            continue
        evidence = candidate.get("discovery_evidence") or {}
        if evidence.get("basis") != "explicit_ram_alias_translated_resolved_direct_pointer_reads":
            continue
        if evidence.get("candidate_extent_status") != "observed_scalar_load_width_only":
            continue
        address = _number(candidate.get("address"))
        width = _number(evidence.get("candidate_byte_length"))
        if address is None or width not in (1, 2, 4):
            continue
        if address < 0 or address + width > len(rom):
            continue
        sample = rom[address:address + width]
        sample_id = str(candidate.get("candidate_id") or f"scalar:{address:x}")
        if sample_id in seen:
            continue
        seen.add(sample_id)
        occurrences = _aligned_occurrences(rom, sample, width, max_occurrences)
        samples.append({
            "sample_id": sample_id,
            "sample_kind": "direct_reader_scalar_load",
            "seed_address": f"0x{address:06X}",
            "seed_address_space": "file_offset",
            "sample_byte_length": width,
            "sample_hex": sample.hex(),
            "sample_sha256": _sha256(sample),
            "reader_observation_count": evidence.get("observation_count"),
            "reader_site_count": evidence.get("reader_site_count"),
            "reader_sites": evidence.get("reader_sites") or [],
            "extent_status": "observed_scalar_load_width_only",
            "occurrence_search": occurrences,
            "interpretation": "Exact value occurrence only; no new reader at a hit is implied.",
        })

    # Sparse roots: match only words actually observed by the readers. Do not
    # compare or claim the unobserved bytes in the lower-bound window.
    for root in direct.get("roots") or []:
        if root.get("address_space") != "file_offset":
            continue
        if root.get("root_status") != "sparse_reader_root_lower_bound_only":
            continue
        base = _number(root.get("base"))
        width = _number(root.get("element_width_bytes"))
        offsets = sorted({_number(x) for x in (root.get("observed_offsets") or []) if _number(x) is not None})
        if base is None or width not in (1, 2, 4) or not offsets:
            continue
        result = _sparse_pattern_occurrences(rom, base, offsets, width, max_occurrences)
        samples.append({
            "sample_id": str(root.get("root_id") or f"sparse:{base:x}"),
            "sample_kind": "sparse_reader_observed_word_pattern",
            "seed_address": f"0x{base:06X}",
            "seed_address_space": "file_offset",
            "observed_offsets": offsets,
            "element_width_bytes": width,
            "minimum_observed_span_bytes": root.get("minimum_observed_span_bytes"),
            "reader_observation_count": root.get("observation_count"),
            "reader_site_count": root.get("reader_site_count"),
            "reader_sites": root.get("reader_sites") or [],
            "complete_object_extent_proven": False,
            "geometry_synthesized": False,
            "occurrence_search": result,
            "interpretation": (
                "Only observed load words and their relative offsets were matched; "
                "gaps and complete object extent remain unknown."
            ),
        })

    # Keep the rejected one-site alias reader as a low-support comparison control.
    for row in direct.get("rejected") or []:
        if row.get("reason_code") != "insufficient_distinct_vector_offsets":
            continue
        if row.get("address_space") != "file_offset":
            continue
        details = row.get("details") or {}
        base = _number(row.get("object_base"))
        width = _number(row.get("element_width_bytes"))
        offsets = sorted({_number(x) for x in (details.get("observed_offsets") or []) if _number(x) is not None})
        if base is None or width not in (1, 2, 4) or not offsets:
            continue
        result = _sparse_pattern_occurrences(rom, base, offsets, width, max_occurrences)
        rejected_controls.append({
            "control_id": f"low-support-reader:{base:06X}",
            "address": f"0x{base:06X}",
            "address_space": "file_offset",
            "reason_code": row.get("reason_code"),
            "reader_sites": details.get("reader_sites") or [],
            "observed_offsets": offsets,
            "occurrence_search": result,
            "interpretation": "Low-support control only; not promoted to a candidate.",
        })

    return {
        "schema": "sh705x-reader-sample-occurrence-probe-v1",
        "target_rom_sha256": target_sha,
        "input_contract": {
            "seed_source": "V3 normal direct-reader scalar candidates and sparse reader roots only",
            "required_translation_basis": "explicit_ram_alias_translated_resolved_direct_pointer_reads",
            "known_good_anchor_input": False,
            "uprev_crosswalk_input": False,
            "donor_input": False,
        },
        "search_policy": {
            "search_scope": "entire_decoded_image",
            "alignment": "element-width relative to decoded file offset",
            "max_occurrences_per_sample": max_occurrences,
            "samples_are_candidates": False,
            "geometry_inferred": False,
            "axes_inferred": False,
            "semantic_equivalence_asserted": False,
            "xml_written": False,
            "rom_modified": False,
        },
        "summary": {
            "scalar_sample_count": sum(row["sample_kind"] == "direct_reader_scalar_load" for row in samples),
            "sparse_reader_pattern_count": sum(row["sample_kind"] == "sparse_reader_observed_word_pattern" for row in samples),
            "sample_count": len(samples),
            "low_support_control_count": len(rejected_controls),
            "samples_with_occurrences": sum(
                (row["occurrence_search"] or {}).get("total_match_count", 0) > 0
                for row in samples
            ),
            "total_occurrence_hits": sum(
                (row["occurrence_search"] or {}).get("total_match_count", 0)
                for row in samples
            ),
            "candidate_count_added": 0,
            "xml_declarations_added": 0,
        },
        "samples": samples,
        "low_support_controls": rejected_controls,
        "evaluation_after_discovery": None,
    }


def evaluate_occurrences_after_discovery(report: dict, anchors: dict) -> dict:
    """Join evaluation labels to completed sample hits; never changes the probe inputs."""
    labels = list(anchors.get("anchors") or [])
    hits_by_address: dict[int, list[str]] = {}
    for sample in report.get("samples") or []:
        sample_id = str(sample.get("sample_id") or "")
        for address in (sample.get("occurrence_search") or {}).get("match_offsets") or []:
            hits_by_address.setdefault(int(address), []).append(sample_id)

    rows = []
    for anchor in labels:
        anchor_address = _number(anchor.get("address"))
        if anchor_address is None:
            anchor_address = _number(anchor.get("target_file_offset"))
        locations = []
        if anchor_address is not None:
            locations.append(anchor_address)
        provider = anchor.get("provider_expectation") or {}
        for value in provider.get("source_addresses") or []:
            number = _number(value)
            if number is not None:
                locations.append(number)
        unique = sorted(set(locations))
        matched = [
            {"address": f"0x{address:06X}", "sample_ids": sorted(set(hits_by_address[address]))}
            for address in unique if address in hits_by_address
        ]
        rows.append({
            "anchor_id": anchor.get("anchor_id"),
            "anchor_class": anchor.get("anchor_class"),
            "evaluation_locations": [f"0x{x:06X}" for x in unique],
            "matched_locations": matched,
            "status": "sample_occurrence_match" if matched else "no_sample_occurrence_match",
            "is_scanner_detection": False,
            "is_xml_recovery": False,
        })
    return {
        "labels_attached_after_sample_search": True,
        "anchors_used_as_sample_seeds": False,
        "anchor_count": len(rows),
        "anchors_with_sample_occurrence_match": sum(row["status"] == "sample_occurrence_match" for row in rows),
        "anchor_rows": rows,
        "interpretation": (
            "A byte-sample occurrence is a location hypothesis only. It is not a scanner candidate, "
            "complete object extent, reader link, semantic identity, or XML recovery."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--hypotheses", required=True, type=Path)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--evaluation-anchors", type=Path)
    parser.add_argument("--max-occurrences-per-sample", type=int, default=256)
    args = parser.parse_args()

    rom = args.rom.read_bytes()
    observed_sha = _sha256(rom)
    if observed_sha.lower() != args.expected_sha256.lower():
        raise SystemExit(
            f"ROM SHA-256 mismatch: expected {args.expected_sha256.lower()}, observed {observed_sha}"
        )
    hypotheses = json.loads(args.hypotheses.read_text(encoding="utf-8"))
    report = build_reader_sample_report(
        rom, hypotheses, max_occurrences=args.max_occurrences_per_sample
    )
    if args.evaluation_anchors:
        anchors = json.loads(args.evaluation_anchors.read_text(encoding="utf-8"))
        report["evaluation_after_discovery"] = evaluate_occurrences_after_discovery(report, anchors)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    summary = report["summary"]
    print(
        "Reader-sample probe:",
        f"samples={summary['sample_count']}",
        f"hits={summary['total_occurrence_hits']}",
        f"locations-only={summary['candidate_count_added']}",
        f"XML-added={summary['xml_declarations_added']}",
    )
    if report.get("evaluation_after_discovery"):
        evaluation = report["evaluation_after_discovery"]
        print(
            "Post-search anchor-label comparison:",
            evaluation["anchors_with_sample_occurrence_match"],
            "/",
            evaluation["anchor_count"],
            "(not scanner detections or XML recoveries)",
        )


if __name__ == "__main__":
    main()
