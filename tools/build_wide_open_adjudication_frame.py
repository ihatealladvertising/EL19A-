#!/usr/bin/env python3
"""Build a deterministic, anchor-blind review frame from a frozen Blue-Sky pool."""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path
from typing import Any


def compact_candidate(candidate: dict[str, Any], source_candidate: dict[str, Any] | None = None) -> dict[str, Any]:
    evidence = candidate.get("discovery_evidence") or {}
    geometries = []
    for geometry in candidate.get("geometry_hypotheses") or []:
        geometries.append({
            "geometry_id": geometry.get("geometry_id"),
            "helper_kind": geometry.get("helper_kind"),
            "byte_length": geometry.get("byte_length"),
            "dim1": geometry.get("dim1"),
            "dim2": geometry.get("dim2"),
            "distinct_byte_values": geometry.get("distinct_byte_values"),
            "payload_sha256": geometry.get("payload_sha256"),
            "geometry_signature_id": geometry.get("geometry_signature_id"),
            "call_pcs": geometry.get("call_pcs") or [],
            "call_ids": geometry.get("call_ids") or [],
            "axis_count": len(geometry.get("axes") or []),
            "exact_payload_match_count": len(geometry.get("exact_payload_matches") or []),
            "rejected_match_count": len(geometry.get("rejected_matches") or []),
        })
    source_candidate = source_candidate or {}
    source_axis_links = source_candidate.get("axis_links") or []
    source_evidence = {
        "catalogue_candidate_present": bool(source_candidate),
        "evidence_class": source_candidate.get("evidence_class"),
        "helper_kinds": source_candidate.get("helper_kinds") or [],
        "call_pc_count": len(source_candidate.get("call_pcs") or []),
        "axis_link_count": len(source_axis_links),
        "axis1_link_count": sum(link.get("role") == "axis1" for link in source_axis_links),
        "axis2_link_count": sum(link.get("role") == "axis2" for link in source_axis_links),
        "axis1_variant_count": len(source_candidate.get("axis1_variants") or []),
        "axis2_variant_count": len(source_candidate.get("axis2_variants") or []),
        "geometry_conflict": source_candidate.get("geometry_conflict"),
        "axis1_conflict": source_candidate.get("axis1_conflict"),
        "axis2_conflict": source_candidate.get("axis2_conflict"),
        "axis_links": source_axis_links,
        "resolution_statuses": source_candidate.get("resolution_statuses") or [],
        "span_count": len(source_candidate.get("spans") or []),
        "spans": source_candidate.get("spans") or [],
    }
    return {
        "candidate_id": candidate.get("candidate_id"),
        "address_hex": candidate.get("address_hex"),
        "address_space": candidate.get("address_space"),
        "discovery_class": candidate.get("discovery_class"),
        "candidate_kind": candidate.get("candidate_kind"),
        "extent_status": candidate.get("extent_status") or evidence.get("extent_status"),
        "complete_object_extent_proven": candidate.get(
            "complete_object_extent_proven", evidence.get("complete_object_extent_proven")
        ),
        "geometry_count": len(candidate.get("geometry_hypotheses") or []),
        "geometry_hypotheses": geometries,
        "evidence_basis": evidence.get("basis"),
        "sample_byte_length": evidence.get("sample_byte_length") or evidence.get("candidate_byte_length"),
        "sample_sha256": evidence.get("sample_sha256"),
        "sample_hex": evidence.get("sample_hex"),
        "reader_observation_count": evidence.get("reader_observation_count") or evidence.get("observation_count"),
        "reader_site_count": evidence.get("reader_site_count"),
        "reader_sites": evidence.get("reader_sites") or [],
        "alignment": evidence.get("alignment"),
        "distinct_source_samples": len(evidence.get("source_samples") or []),
        "match_cluster": evidence.get("match_cluster"),
        "duplicate_ordinal": evidence.get("duplicate_ordinal_for_pattern"),
        "duplicate_source_addresses": evidence.get("source_addresses") or [],
        "duplicate_source_candidate_ids": evidence.get("source_candidate_ids") or [],
        "candidate_conflicts": {
            "geometry": candidate.get("geometry_conflict_in_source_scan"),
            "axis1": candidate.get("axis1_conflict_in_source_scan"),
            "axis2": candidate.get("axis2_conflict_in_source_scan"),
        },
        "source_catalogue_evidence": source_evidence,
        "review_primary_disposition": "",
        "review_secondary_flags": [],
        "review_rationale": "",
        "reviewer": "",
        "reviewed_at_utc": "",
    }


def build_frame(
    document: dict[str, Any],
    *,
    source_catalogue: dict[str, Any] | None = None,
    seed: int = 90349,
    helper_sample_size: int = 100,
) -> dict[str, Any]:
    candidates = document.get("candidates")
    if not isinstance(candidates, list):
        raise ValueError("hypotheses document must contain a candidates list")
    by_class: dict[str, list[dict[str, Any]]] = {}
    for candidate in candidates:
        by_class.setdefault(str(candidate.get("discovery_class") or "UNKNOWN"), []).append(candidate)

    source_candidates = {
        row.get("candidate_id"): row
        for row in (source_catalogue or {}).get("candidates", [])
        if row.get("candidate_id")
    }
    rng = random.Random(seed)
    selected: list[dict[str, Any]] = []
    strata = []
    for discovery_class, population in sorted(by_class.items()):
        if discovery_class == "HELPER_CALL":
            if helper_sample_size <= 0 or helper_sample_size > len(population):
                raise ValueError("helper sample size must be between 1 and helper population size")
            chosen = rng.sample(population, helper_sample_size)
            method = "SRS_WITHOUT_REPLACEMENT"
            inclusion_probability = helper_sample_size / len(population)
        else:
            chosen = population
            method = "FULL_CENSUS"
            inclusion_probability = 1.0
        selected.extend(chosen)
        strata.append({
            "discovery_class": discovery_class,
            "population_n": len(population),
            "review_sample_n": len(chosen),
            "selection_method": method,
            "inclusion_probability": inclusion_probability,
            "seed": seed if method == "SRS_WITHOUT_REPLACEMENT" else None,
        })

    rows = [
        compact_candidate(candidate, source_candidates.get(candidate.get("candidate_id")))
        for candidate in selected
    ]
    rows.sort(key=lambda row: (
        row["discovery_class"],
        int(str(row["address_hex"]), 16),
        str(row["candidate_id"]),
    ))
    return {
        "schema": "em43a-wide-open-blinded-adjudication-frame-v1",
        "work_order": "WO90349",
        "target_rom_sha256": document.get("target_rom_sha256"),
        "source_hypotheses_sha256": document.get("_source_sha256"),
        "sampling": {
            "design": (
                "Census all non-helper discovery classes; simple random sample without "
                "replacement of HELPER_CALL candidates. Expected-positive anchor labels "
                "and the anchor manifest are not inputs to this builder."
            ),
            "seed": seed,
            "strata": strata,
            "selected_candidate_count": len(rows),
            "candidate_population_count": len(candidates),
            "source_catalogue_sha256": document.get("_source_catalogue_sha256"),
            "source_catalogue_candidate_count": len(source_candidates),
            "matched_source_catalogue_candidate_count": sum(
                candidate.get("candidate_id") in source_candidates for candidate in candidates
            ),
            "helper_candidates_with_axis_links": sum(
                bool(source_candidates.get(candidate.get("candidate_id"), {}).get("axis_links"))
                for candidate in candidates if candidate.get("discovery_class") == "HELPER_CALL"
            ),
            "helper_sample_reason": (
                "Largest stratum. Expand to a census or larger sample if confidence "
                "intervals or observed heterogeneity are inadequate."
            ),
        },
        "taxonomy": [
            "CONFIRMED_CALIBRATION_STRUCTURE",
            "USEFUL_PARTIAL_STRUCTURE",
            "NON_CALIBRATION_COLLISION",
            "DUPLICATE_OR_REDUNDANT",
            "UNRESOLVED",
        ],
        "candidates": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hypotheses", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--source-catalogue", type=Path)
    parser.add_argument("--seed", type=int, default=90349)
    parser.add_argument("--helper-sample-size", type=int, default=100)
    args = parser.parse_args()

    raw = args.hypotheses.read_bytes()
    document = json.loads(raw)
    if not isinstance(document, dict):
        raise ValueError("hypotheses input must be a JSON object")
    document["_source_sha256"] = hashlib.sha256(raw).hexdigest()
    source_catalogue = None
    if args.source_catalogue:
        source_raw = args.source_catalogue.read_bytes()
        source_catalogue = json.loads(source_raw)
        document["_source_catalogue_sha256"] = hashlib.sha256(source_raw).hexdigest()
    frame = build_frame(
        document,
        source_catalogue=source_catalogue,
        seed=args.seed,
        helper_sample_size=args.helper_sample_size,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(frame, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(args.output),
        "candidate_population_count": frame["sampling"]["candidate_population_count"],
        "selected_candidate_count": frame["sampling"]["selected_candidate_count"],
        "source_hypotheses_sha256": frame["source_hypotheses_sha256"],
        "source_catalogue_sha256": frame["sampling"]["source_catalogue_sha256"],
        "matched_source_catalogue_candidate_count": frame["sampling"]["matched_source_catalogue_candidate_count"],
        "helper_candidates_with_axis_links": frame["sampling"]["helper_candidates_with_axis_links"],
        "review_frame_sha256": hashlib.sha256(args.output.read_bytes()).hexdigest(),
        "strata": frame["sampling"]["strata"],
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
