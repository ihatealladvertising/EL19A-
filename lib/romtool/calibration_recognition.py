#!/usr/bin/env python3
"""
Generalized calibration concept recognition and evolution analysis.

Extends the existing calibration-lineage matcher from observation-pair similarity
into generalized, explainable calibration-concept recognition and ROM-to-ROM
evolution records. Builds on existing canonical instance identity, full-geometry
observations, family/application metadata and typed evidence graph.

Corrections in v2 (WO90057):

* concept identity is derived from the observation graph across every candidate
  pair, not from one pair at a time;
* event identity includes the pair, both endpoints, both images, the event class
  and the evidence version, so equal payload transitions on different pairs stay
  distinct;
* evolution is reported feature by feature, so a relocation never hides a
  co-occurring payload/geometry/axis change;
* ``metadata_only`` is only emitted when an explicit metadata source says the
  metadata changed; structural equality alone yields ``no_observed_change``;
* the caller's ``--expected-sha256`` pin is enforced when loading the
  full-geometry source and is recorded with the observed hash.
"""
from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Optional, Sequence

from lib.romtool.calibration_lineage import (
    DEFAULT_OBJECTS_SHA256,
    DEFAULT_OBJECTS_PATH,
    build_from_files,
    build_table_candidate_pairs,
    load_full_geometry_objects,
    ConstantBytePayloadClassifier,
    GEOMETRY_FIELDS,
    _geometry,
    _norm,
    _row_id,
)

SCHEMA_CONCEPT = "nissan-calibration-concept-recognition-v2"
SCHEMA_EVOLUTION = "nissan-calibration-evolution-v2"
EVIDENCE_VERSION = "nissan-calibration-recognition-evidence-v2"

# Candidate pair bases that justify linking two observations into one concept.
CONCEPT_LINK_BASES = frozenset({
    "exact_payload_and_geometry",
    "exact_payload_representation_conflict",
})

EVENT_PAYLOAD = "payload_changed"
EVENT_GEOMETRY = "geometry_representation_changed"
EVENT_AXIS = "axis_changed"
EVENT_RELOCATION = "address_relocation"
EVENT_METADATA = "metadata_only"
EVENT_NONE = "no_observed_change"

EVIDENCE_DIMENSIONS = (
    "geometry_representation",
    "payload",
    "axis",
    "address_relocation",
    "function_neighbourhood",
    "reader_query",
    "ram_consumer",
    "a2l_xml_independence",
    "application_context",
)


@dataclass
class ConceptIdentity:
    """Stable concept identity independent of address and display name."""

    concept_id: str
    canonical_geometry: tuple
    canonical_payload_extent: int
    canonical_axis_signature: tuple
    instances: list[str]  # observation IDs, sorted
    source_rows: list[Mapping[str, Any]] = field(default_factory=list)
    pair_ids: list[str] = field(default_factory=list)


@dataclass
class EvolutionEvent:
    """One independently supported evolution change between two observations."""

    event_id: str
    concept_id: str
    from_instance: str
    to_instance: str
    from_image: str
    to_image: str
    pair_id: str
    event_type: str
    evidence_vector: dict[str, Any]
    source_attribution: str


@dataclass
class RecognitionEvidence:
    """Feature-level evidence vector for a candidate concept match."""

    dimension: str
    support: float
    contradiction: float
    unavailable: bool
    abstention_reason: Optional[str]
    details: dict[str, Any]


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha256_json(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def _axis_signature(row: Mapping[str, Any]) -> tuple[str, ...]:
    """Extract axis signature from a table observation."""
    return (
        _norm(row.get("axis1_storage_type")),
        _norm(row.get("axis2_storage_type")),
        _norm(row.get("dim1")),
        _norm(row.get("dim2")),
    )


def _payload_key(row: Mapping[str, Any]) -> tuple[str, str]:
    return (_norm(row.get("payload_sha256")), _norm(row.get("extent_bytes")))


def build_materialized_rows(
    geometry_rows: list[Mapping[str, Any]],
    image_ids: Sequence[str],
) -> tuple[list[Mapping[str, Any]], dict[str, Mapping[str, Any]]]:
    """Replicate the lineage matcher's row materialization: filter, sort, assign row_ids."""
    requested = sorted(set(str(x) for x in image_ids))
    selected = set(requested)
    materialized = [dict(row) for row in geometry_rows if str(row.get("image_id", "")) in selected]
    materialized.sort(key=lambda r: (
        str(r.get("image_id", "")),
        str(r.get("address", "")),
        str(r.get("extent_bytes", "")),
        _norm(r.get("table_kind")),
        _norm(r.get("element_type")),
        _norm(r.get("payload_sha256")),
    ))

    row_id_to_row: dict[str, Mapping[str, Any]] = {}
    for index, row in enumerate(materialized, start=1):
        obs_id = _row_id(row, index)
        row["_lineage_row_number"] = index
        row["_lineage_obs_id"] = obs_id
        row_id_to_row[obs_id] = row

    return materialized, row_id_to_row


def load_calibration_lineage_output(
    pairs_path: Path,
    summary_path: Path,
) -> tuple[list[Mapping[str, Any]], dict[str, Any]]:
    """Load existing calibration lineage pair output."""
    pairs = []
    with pairs_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            pairs.append(dict(row))
    with summary_path.open("r", encoding="utf-8") as f:
        summary = json.load(f)
    return pairs, summary


def build_concept_identities(
    pairs: list[Mapping[str, Any]],
    row_id_to_row: dict[str, Mapping[str, Any]],
) -> dict[str, ConceptIdentity]:
    """Group observations into concepts across the whole candidate-pair graph.

    Only the explicit structural pair bases in ``CONCEPT_LINK_BASES`` justify a
    link. Observations that appear in no such pair remain ungrouped (abstention)
    rather than being forced into a concept.
    """
    parent: dict[str, str] = {}

    def find(node: str) -> str:
        parent.setdefault(node, node)
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    def union(left: str, right: str) -> None:
        root_left, root_right = find(left), find(right)
        if root_left != root_right:
            # Deterministic root choice keeps grouping independent of pair order.
            first, second = sorted((root_left, root_right))
            parent[second] = first

    pair_ids_by_root: dict[str, set[str]] = defaultdict(set)
    for pair in pairs:
        if str(pair.get("match_basis", "")) not in CONCEPT_LINK_BASES:
            continue
        obs_a = str(pair.get("table_observation_a", "") or "")
        obs_b = str(pair.get("table_observation_b", "") or "")
        if not obs_a or not obs_b:
            continue
        if obs_a not in row_id_to_row or obs_b not in row_id_to_row:
            continue
        union(obs_a, obs_b)
        root = find(obs_a)
        pair_id = str(pair.get("pair_id", "") or "")
        if pair_id:
            pair_ids_by_root[root].add(pair_id)

    groups: dict[str, list[str]] = defaultdict(list)
    for obs in parent:
        groups[find(obs)].append(obs)

    concepts: dict[str, ConceptIdentity] = {}
    for root, members in groups.items():
        instances = sorted(set(members))
        if not instances:
            continue
        first_row = row_id_to_row[instances[0]]
        concept_id = "concept:" + sha256_json({"instances": instances})[:32]
        concepts[concept_id] = ConceptIdentity(
            concept_id=concept_id,
            canonical_geometry=_geometry(first_row),
            canonical_payload_extent=int(first_row.get("extent_bytes", 0) or 0),
            canonical_axis_signature=_axis_signature(first_row),
            instances=instances,
            pair_ids=sorted(pair_ids_by_root.get(root, set())),
        )

    return concepts


def compute_recognition_evidence(
    obs_a: Mapping[str, Any],
    obs_b: Mapping[str, Any],
    payload_classifier: ConstantBytePayloadClassifier,
) -> list[RecognitionEvidence]:
    """Compute feature-level evidence vector for a pair of observations."""
    evidence = []

    # 1. Geometry/Representation
    geom_a = _geometry(obs_a)
    geom_b = _geometry(obs_b)
    geom_match = geom_a == geom_b
    evidence.append(RecognitionEvidence(
        dimension="geometry_representation",
        support=1.0 if geom_match else 0.0,
        contradiction=0.0 if geom_match else 1.0,
        unavailable=False,
        abstention_reason=None if geom_match else "geometry fields differ",
        details={"geometry_a": geom_a, "geometry_b": geom_b},
    ))

    # 2. Payload
    payload_a = _norm(obs_a.get("payload_sha256"))
    payload_b = _norm(obs_b.get("payload_sha256"))
    extent_a = _norm(obs_a.get("extent_bytes"))
    extent_b = _norm(obs_b.get("extent_bytes"))
    payload_match = payload_a == payload_b and extent_a == extent_b
    uniform_a, byte_a, checked_a = payload_classifier.classify(
        obs_a.get("extent_bytes"), obs_a.get("payload_sha256")
    )
    uniform_b, byte_b, checked_b = payload_classifier.classify(
        obs_b.get("extent_bytes"), obs_b.get("payload_sha256")
    )
    evidence.append(RecognitionEvidence(
        dimension="payload",
        support=1.0 if payload_match else 0.0,
        contradiction=0.0 if payload_match else 1.0,
        unavailable=not (checked_a and checked_b),
        abstention_reason=None if payload_match or (checked_a and checked_b) else "payload uniformity unchecked",
        details={
            "payload_sha256_a": payload_a,
            "payload_sha256_b": payload_b,
            "extent_bytes_a": extent_a,
            "extent_bytes_b": extent_b,
            "uniform_a": uniform_a,
            "uniform_b": uniform_b,
            "byte_a": format(byte_a, "02x") if byte_a is not None else None,
            "byte_b": format(byte_b, "02x") if byte_b is not None else None,
        },
    ))

    # 3. Axis
    axis_a = _axis_signature(obs_a)
    axis_b = _axis_signature(obs_b)
    axis_match = axis_a == axis_b
    evidence.append(RecognitionEvidence(
        dimension="axis",
        support=1.0 if axis_match else 0.0,
        contradiction=0.0 if axis_match else 1.0,
        unavailable=False,
        abstention_reason=None if axis_match else "axis storage types or dimensions differ",
        details={"axis_a": axis_a, "axis_b": axis_b},
    ))

    # 4. Address Relocation
    addr_a = _norm(obs_a.get("address"))
    addr_b = _norm(obs_b.get("address"))
    addr_match = addr_a == addr_b
    evidence.append(RecognitionEvidence(
        dimension="address_relocation",
        support=1.0 if addr_match else 0.5,
        contradiction=0.0,
        unavailable=False,
        abstention_reason="verified relocation" if not addr_match else None,
        details={"address_a": addr_a, "address_b": addr_b, "relocated": not addr_match},
    ))

    # 5-9. Dimensions this evidence source cannot observe.
    for dimension, reason in (
        ("function_neighbourhood", "CFG context not available in calibration lineage"),
        ("reader_query", "reader trace not available in calibration lineage"),
        ("ram_consumer", "RAM consumer analysis not available in calibration lineage"),
        ("a2l_xml_independence", "A2L/XML source tracking not in calibration lineage"),
        ("application_context", "MasterROM/application context not in calibration lineage"),
    ):
        evidence.append(RecognitionEvidence(
            dimension=dimension,
            support=0.0,
            contradiction=0.0,
            unavailable=True,
            abstention_reason=reason,
            details={},
        ))

    return evidence


def classify_evolution_events(
    evidence: list[RecognitionEvidence],
    pair: Mapping[str, Any],
    *,
    metadata_changed: Optional[bool] = None,
) -> list[EvolutionEvent]:
    """Return one event per independently supported change dimension.

    ``metadata_changed`` must come from an explicit metadata source. When it is
    ``None`` (no such source), structural equality yields ``no_observed_change``
    rather than a metadata claim.
    """
    ev_by_dim = {e.dimension: e for e in evidence}
    payload_match = ev_by_dim["payload"].support >= 1.0
    geometry_match = ev_by_dim["geometry_representation"].support >= 1.0
    axis_match = ev_by_dim["axis"].support >= 1.0
    relocated = bool(ev_by_dim["address_relocation"].details.get("relocated", False))

    event_types: list[str] = []
    if not payload_match:
        event_types.append(EVENT_PAYLOAD)
    if not geometry_match:
        event_types.append(EVENT_GEOMETRY)
    if not axis_match:
        event_types.append(EVENT_AXIS)
    if relocated:
        event_types.append(EVENT_RELOCATION)
    if not event_types:
        if metadata_changed is True:
            event_types.append(EVENT_METADATA)
        else:
            event_types.append(EVENT_NONE)

    pair_id = str(pair.get("pair_id", "") or "")
    obs_a = str(pair.get("table_observation_a", "") or "")
    obs_b = str(pair.get("table_observation_b", "") or "")
    image_a = str(pair.get("image_a", "") or "")
    image_b = str(pair.get("image_b", "") or "")
    evidence_vector = {
        e.dimension: {
            "support": e.support,
            "contradiction": e.contradiction,
            "unavailable": e.unavailable,
            "abstention_reason": e.abstention_reason,
        }
        for e in evidence
    }

    events: list[EvolutionEvent] = []
    for event_type in event_types:
        event_id = "evo:" + sha256_json({
            "evidence_version": EVIDENCE_VERSION,
            "pair_id": pair_id,
            "from_instance": obs_a,
            "to_instance": obs_b,
            "from_image": image_a,
            "to_image": image_b,
            "event_type": event_type,
        })
        events.append(EvolutionEvent(
            event_id=event_id,
            concept_id="",
            from_instance=obs_a,
            to_instance=obs_b,
            from_image=image_a,
            to_image=image_b,
            pair_id=pair_id,
            event_type=event_type,
            evidence_vector=evidence_vector,
            source_attribution="calibration_lineage",
        ))
    return events


def _concept_instances(concept: ConceptIdentity, row_id_to_row: Mapping[str, Mapping[str, Any]]) -> list[dict[str, Any]]:
    instances = []
    for obs_id in concept.instances:
        row = row_id_to_row.get(obs_id) or {}
        instances.append({
            "instance_id": obs_id,
            "image_id": _norm(row.get("image_id")),
            "address": _norm(row.get("address")),
            "extent_bytes": _norm(row.get("extent_bytes")),
            "payload_sha256": _norm(row.get("payload_sha256")),
        })
    return instances


def run_bounded_comparison(
    objects_path: Path,
    image_ids: Sequence[str],
    out_dir: Path,
    expected_sha256: Optional[str] = None,
    metadata_source: Optional[Mapping[str, Any]] = None,
) -> dict[str, Any]:
    """Run a bounded comparison using existing lineage pair outputs."""
    out_dir = Path(out_dir)
    pairs_path = out_dir / "table_candidate_pairs.tsv"
    summary_path = out_dir / "run_manifest.json"

    if not pairs_path.exists() or not summary_path.exists():
        build_from_files(objects_path, out_dir, image_ids, expected_sha256)

    pairs, summary = load_calibration_lineage_output(pairs_path, summary_path)

    pin = expected_sha256 or (summary.get("input") or {}).get("expected_sha256")
    pin = pin or DEFAULT_OBJECTS_SHA256
    geometry_rows, observed_hash = load_full_geometry_objects(objects_path, pin)
    materialized, row_id_to_row = build_materialized_rows(geometry_rows, image_ids)

    concepts = build_concept_identities(pairs, row_id_to_row)
    concept_by_observation: dict[str, str] = {}
    for concept in concepts.values():
        for obs_id in concept.instances:
            concept_by_observation[obs_id] = concept.concept_id

    # A metadata source, when supplied, is explicit per pair. Absent it, no
    # metadata-only change can be asserted.
    metadata_by_pair: dict[str, bool] = {}
    if isinstance(metadata_source, Mapping):
        for pair_id, changed in (metadata_source.get("changed_pairs") or {}).items():
            metadata_by_pair[str(pair_id)] = bool(changed)

    payload_classifier = ConstantBytePayloadClassifier()
    evolution_events: list[EvolutionEvent] = []
    recognition_reports = []

    for pair in pairs:
        obs_a_id = str(pair.get("table_observation_a", "") or "")
        obs_b_id = str(pair.get("table_observation_b", "") or "")
        row_a = row_id_to_row.get(obs_a_id)
        row_b = row_id_to_row.get(obs_b_id)
        if not row_a or not row_b:
            continue

        evidence = compute_recognition_evidence(row_a, row_b, payload_classifier)
        pair_id = str(pair.get("pair_id", "") or "")
        events = classify_evolution_events(
            evidence,
            pair,
            metadata_changed=metadata_by_pair.get(pair_id),
        )
        concept_id = concept_by_observation.get(obs_a_id) or concept_by_observation.get(obs_b_id, "")
        for event in events:
            event.concept_id = concept_id
        evolution_events.extend(events)

        recognition_reports.append({
            "pair_id": pair_id,
            "concept_id": concept_id,
            "image_a": str(pair.get("image_a", "") or ""),
            "image_b": str(pair.get("image_b", "") or ""),
            "evidence": [{
                "dimension": e.dimension,
                "support": e.support,
                "contradiction": e.contradiction,
                "unavailable": e.unavailable,
                "abstention_reason": e.abstention_reason,
                "details": e.details,
            } for e in evidence],
        })

    event_ids = [event.event_id for event in evolution_events]
    if len(event_ids) != len(set(event_ids)):
        raise RuntimeError("evolution event IDs are not unique")

    output = {
        "schema": SCHEMA_CONCEPT,
        "evidence_version": EVIDENCE_VERSION,
        "source": {
            "path": str(objects_path),
            "expected_sha256": (pin or "").lower() or None,
            "observed_sha256": observed_hash,
            "pair_source": str(pairs_path),
            "candidate_pair_rows": len(pairs),
            "requested_image_ids": sorted(str(x) for x in image_ids),
            "materialized_rows": len(materialized),
        },
        "concepts": [{
            "concept_id": concept.concept_id,
            "canonical_geometry": concept.canonical_geometry,
            "canonical_payload_extent": concept.canonical_payload_extent,
            "canonical_axis_signature": concept.canonical_axis_signature,
            "instance_count": len(concept.instances),
            "instances": _concept_instances(concept, row_id_to_row),
            "pair_ids": concept.pair_ids,
        } for concept in concepts.values()],
        "recognition_reports": recognition_reports,
        "evolution_events": [{
            "event_id": e.event_id,
            "concept_id": e.concept_id,
            "from_instance": e.from_instance,
            "to_instance": e.to_instance,
            "from_image": e.from_image,
            "to_image": e.to_image,
            "pair_id": e.pair_id,
            "event_type": e.event_type,
            "evidence_vector": e.evidence_vector,
            "source_attribution": e.source_attribution,
        } for e in evolution_events],
        "statistics": {
            "concepts": len(concepts),
            "concepts_with_multiple_instances": len([c for c in concepts.values() if len(c.instances) > 1]),
            "recognition_reports": len(recognition_reports),
            "evolution_events": len(evolution_events),
            "events_per_pair": sorted({len({e.pair_id for e in evolution_events})}),
            "event_types": dict(Counter(e.event_type for e in evolution_events)),
        },
    }

    return output


def write_outputs(result: Mapping[str, Any], out_dir: Path) -> None:
    out_dir = Path(out_dir)
    (out_dir / "concept_recognition.json").write_text(
        json.dumps(result, indent=2, sort_keys=True), encoding="utf-8"
    )
    with (out_dir / "evolution_events.tsv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "event_id", "concept_id", "from_instance", "to_instance",
            "from_image", "to_image", "pair_id", "event_type", "source_attribution",
        ], delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for e in result["evolution_events"]:
            writer.writerow({
                "event_id": e["event_id"],
                "concept_id": e["concept_id"],
                "from_instance": e["from_instance"],
                "to_instance": e["to_instance"],
                "from_image": e["from_image"],
                "to_image": e["to_image"],
                "pair_id": e["pair_id"],
                "event_type": e["event_type"],
                "source_attribution": e["source_attribution"],
            })


def main(argv: Optional[Sequence[str]] = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Generalized calibration concept recognition and evolution")
    parser.add_argument(
        "--objects", default=str(DEFAULT_OBJECTS_PATH),
        help="Full-geometry TSV or TSV.GZ (defaults to the immutable 2026-12-02 calibration snapshot)",
    )
    parser.add_argument("--cohort-json", required=True, help="JSON with image_ids array")
    parser.add_argument("--out-dir", required=True, help="Output directory")
    parser.add_argument("--expected-sha256", default=DEFAULT_OBJECTS_SHA256)
    args = parser.parse_args(argv)

    cohort = json.loads(Path(args.cohort_json).read_text(encoding="utf-8"))
    image_ids = cohort.get("image_ids", [])
    if not isinstance(image_ids, list) or not image_ids:
        parser.error("cohort JSON must contain a non-empty image_ids array")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    result = run_bounded_comparison(
        Path(args.objects), image_ids, out_dir, expected_sha256=args.expected_sha256
    )
    write_outputs(result, out_dir)
    print(json.dumps(result["statistics"], indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
