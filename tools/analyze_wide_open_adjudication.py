#!/usr/bin/env python3
"""Estimate wide-open candidate disposition rates from the blinded review frame."""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

DISPOSITIONS = {
    "CONFIRMED_CALIBRATION_STRUCTURE",
    "USEFUL_PARTIAL_STRUCTURE",
    "NON_CALIBRATION_COLLISION",
    "DUPLICATE_OR_REDUNDANT",
    "UNRESOLVED",
}


def stratum_estimate(rows: list[dict[str, Any]], population_n: int, *, full_census: bool) -> dict[str, Any]:
    n = len(rows)
    counts = Counter(row["review_primary_disposition"] for row in rows)
    if n == 0:
        raise ValueError("empty adjudication stratum")
    if full_census and n != population_n:
        raise ValueError("full-census stratum sample size does not equal its population")
    estimated_counts = {
        disposition: float(counts.get(disposition, 0)) if full_census
        else population_n * counts.get(disposition, 0) / n
        for disposition in sorted(DISPOSITIONS)
    }
    variances = {}
    for disposition in sorted(DISPOSITIONS):
        p = counts.get(disposition, 0) / n
        if full_census or n <= 1:
            variances[disposition] = 0.0
        else:
            sample_variance = n / (n - 1) * p * (1 - p)
            variances[disposition] = population_n**2 * (1 - n / population_n) * sample_variance / n
    return {
        "population_n": population_n,
        "reviewed_n": n,
        "full_census": full_census,
        "observed_disposition_counts": {key: counts.get(key, 0) for key in sorted(DISPOSITIONS)},
        "estimated_population_disposition_counts": estimated_counts,
        "estimated_total": float(population_n),
        "total_variance_by_disposition": variances,
    }


def binary_rate(strata: list[dict[str, Any]], total_population: int, predicate) -> dict[str, float]:
    estimated_total = 0.0
    total_variance = 0.0
    for stratum in strata:
        n = stratum["reviewed_n"]
        N = stratum["population_n"]
        rows = stratum["_rows"]
        successes = sum(bool(predicate(row["review_primary_disposition"])) for row in rows)
        p = successes / n
        estimated_total += N * p
        if not stratum["full_census"] and n > 1:
            sample_variance = n / (n - 1) * p * (1 - p)
            total_variance += N**2 * (1 - n / N) * sample_variance / n
    estimate = estimated_total / total_population
    standard_error = math.sqrt(total_variance) / total_population
    return {
        "estimate": estimate,
        "standard_error": standard_error,
        "ci95_low": max(0.0, estimate - 1.96 * standard_error),
        "ci95_high": min(1.0, estimate + 1.96 * standard_error),
    }


def analyze(frame: dict[str, Any]) -> dict[str, Any]:
    sampling = frame["sampling"]
    rows = frame["candidates"]
    seen = set()
    for row in rows:
        candidate_id = row.get("candidate_id")
        if not candidate_id or candidate_id in seen:
            raise ValueError(f"missing or duplicate candidate_id: {candidate_id!r}")
        seen.add(candidate_id)
        disposition = row.get("review_primary_disposition")
        if disposition not in DISPOSITIONS:
            raise ValueError(f"candidate {candidate_id} has no valid disposition: {disposition!r}")
    if any(not row.get("review_rationale") for row in rows):
        raise ValueError("every adjudicated candidate must include a review rationale")

    by_class: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_class[row["discovery_class"]].append(row)

    stratum_meta = {item["discovery_class"]: item for item in sampling["strata"]}
    strata_results = []
    for discovery_class, sample_rows in sorted(by_class.items()):
        meta = stratum_meta[discovery_class]
        full_census = meta["selection_method"] == "FULL_CENSUS"
        result = stratum_estimate(sample_rows, meta["population_n"], full_census=full_census)
        result["discovery_class"] = discovery_class
        result["_rows"] = sample_rows
        strata_results.append(result)

    total_population = sampling["candidate_population_count"]
    rates = {
        "confirmed_calibration_structure_rate": binary_rate(
            strata_results, total_population, lambda x: x == "CONFIRMED_CALIBRATION_STRUCTURE"
        ),
        "useful_partial_structure_rate": binary_rate(
            strata_results, total_population, lambda x: x == "USEFUL_PARTIAL_STRUCTURE"
        ),
        "useful_yield_rate": binary_rate(
            strata_results, total_population,
            lambda x: x in {"CONFIRMED_CALIBRATION_STRUCTURE", "USEFUL_PARTIAL_STRUCTURE"}
        ),
        "non_calibration_collision_rate": binary_rate(
            strata_results, total_population, lambda x: x == "NON_CALIBRATION_COLLISION"
        ),
        "duplicate_or_redundant_rate": binary_rate(
            strata_results, total_population, lambda x: x == "DUPLICATE_OR_REDUNDANT"
        ),
        "operational_trash_rate_collision_plus_redundancy": binary_rate(
            strata_results, total_population,
            lambda x: x in {"NON_CALIBRATION_COLLISION", "DUPLICATE_OR_REDUNDANT"}
        ),
        "unresolved_rate": binary_rate(
            strata_results, total_population, lambda x: x == "UNRESOLVED"
        ),
    }
    for result in strata_results:
        result.pop("_rows", None)
    return {
        "schema": "em43a-wide-open-adjudication-estimate-v1",
        "work_order": "WO90349",
        "source_frame_schema": frame.get("schema"),
        "candidate_population_count": total_population,
        "reviewed_candidate_count": len(rows),
        "sampling": sampling,
        "rates": rates,
        "strata": strata_results,
        "limitations": [
            "Estimates are design-weighted to the finite WIDE-OPEN candidate population.",
            "Confidence intervals cover sampling uncertainty in sampled strata, not reviewer disagreement or taxonomy error.",
            "Overlapping candidate geometries are reviewed as candidate roots; do not count correlated match starts as independent candidates.",
            "A candidate outside the 29 expected placements can still be a valid discovery.",
            "This report does not use expected-anchor labels and does not establish semantic or physical calibration correctness.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frame", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    frame = json.loads(args.frame.read_text(encoding="utf-8"))
    report = analyze(frame)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(args.output),
        "reviewed_candidate_count": report["reviewed_candidate_count"],
        "candidate_population_count": report["candidate_population_count"],
        "rates": report["rates"],
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
