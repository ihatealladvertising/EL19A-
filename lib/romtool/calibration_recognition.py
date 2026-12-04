#!/usr/bin/env python3
"""
Generalized calibration concept recognition and evolution analysis.

Extends the existing calibration-lineage matcher from observation-pair similarity
into generalized, explainable calibration-concept recognition and ROM-to-ROM
evolution records. Builds on existing canonical instance identity, full-geometry
observations, family/application metadata and typed evidence graph.
"""
from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence, Optional

from lib.romtool.calibration_lineage import (
    load_full_geometry_objects,
    build_table_candidate_pairs,
    ConstantBytePayloadClassifier,
    SCHEMA as LINEAGE_SCHEMA,
    GEOMETRY_FIELDS,
    PAIR_FIELDS,
    _norm,
    _geometry,
    _row_id,
)

SCHEMA_CONCEPT = "nissan-calibration-concept-recognition-v1"
SCHEMA_EVOLUTION = "nissan-calibration-evolution-v1"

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
    instances: list[str]  # observation IDs
    source_rows: list[Mapping[str, Any]] = field(default_factory=list)


@dataclass
class EvolutionEvent:
    """Evolution event between two concept instances."""
    event_id: str
    concept_id: str
    from_instance: str  # observation ID
    to_instance: str    # observation ID
    from_image: str
    to_image: str
    event_type: str  # payload_only, axis_only, geometry_representation, conversion, address_relocation, reader_query, consumer, code_generation, metadata_only, tune_patch, unresolved
    evidence_vector: dict[str, Any]  # support/contradiction/unavailable/abstain per dimension
    source_attribution: str  # which evidence source(s) support this


@dataclass
class RecognitionEvidence:
    """Feature-level evidence vector for a candidate concept match."""
    dimension: str
    support: float  # 0.0 to 1.0
    contradiction: float  # 0.0 to 1.0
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
    
    # Assign row_ids matching the lineage matcher's logic
    row_id_to_row = {}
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
    """Build stable concept identities from candidate pairs and materialized rows."""
    
    concept_groups: dict[str, list[str]] = defaultdict(list)
    
    for pair in pairs:
        basis = pair.get("match_basis", "")
        if basis in ("exact_payload_and_geometry", "exact_payload_representation_conflict"):
            obs_a = pair.get("table_observation_a", "")
            obs_b = pair.get("table_observation_b", "")
            key = f"concept:{pair.get('pair_id', '')}"
            concept_groups[key].extend([obs_a, obs_b])
    
    concepts = {}
    for key, obs_ids in concept_groups.items():
        if not obs_ids:
            continue
        unique_obs = list(dict.fromkeys(obs_ids))
        first_obs = unique_obs[0]
        first_row = row_id_to_row.get(first_obs, {})
        if not first_row:
            continue
        concepts[key] = ConceptIdentity(
            concept_id=key,
            canonical_geometry=_geometry(first_row),
            canonical_payload_extent=int(first_row.get("extent_bytes", 0) or 0),
            canonical_axis_signature=_axis_signature(first_row),
            instances=unique_obs,
        )
    
    return concepts


def _axis_signature(row: Mapping[str, Any]) -> tuple[str, ...]:
    return (
        _norm(row.get("axis1_storage_type")),
        _norm(row.get("axis2_storage_type")),
        _norm(row.get("dim1")),
        _norm(row.get("dim2")),
    )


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
    
    # 5. Function/Neighbourhood
    evidence.append(RecognitionEvidence(
        dimension="function_neighbourhood",
        support=0.0,
        contradiction=0.0,
        unavailable=True,
        abstention_reason="CFG context not available in calibration lineage",
        details={},
    ))
    
    # 6. Reader/Query
    evidence.append(RecognitionEvidence(
        dimension="reader_query",
        support=0.0,
        contradiction=0.0,
        unavailable=True,
        abstention_reason="reader trace not available in calibration lineage",
        details={},
    ))
    
    # 7. RAM/Consumer
    evidence.append(RecognitionEvidence(
        dimension="ram_consumer",
        support=0.0,
        contradiction=0.0,
        unavailable=True,
        abstention_reason="RAM consumer analysis not available in calibration lineage",
        details={},
    ))
    
    # 8. A2L/XML Source Independence
    evidence.append(RecognitionEvidence(
        dimension="a2l_xml_independence",
        support=0.0,
        contradiction=0.0,
        unavailable=True,
        abstention_reason="A2L/XML source tracking not in calibration lineage",
        details={},
    ))
    
    # 9. Application Context
    evidence.append(RecognitionEvidence(
        dimension="application_context",
        support=0.0,
        contradiction=0.0,
        unavailable=True,
        abstention_reason="MasterROM/application context not in calibration lineage",
        details={},
    ))
    
    return evidence


def classify_evolution_event(
    evidence: list[RecognitionEvidence],
    obs_a: Mapping[str, Any],
    obs_b: Mapping[str, Any],
) -> EvolutionEvent:
    """Classify the evolution event type based on evidence vector."""
    
    ev_by_dim = {e.dimension: e for e in evidence}
    
    payload_match = ev_by_dim["payload"].support >= 1.0
    geometry_match = ev_by_dim["geometry_representation"].support >= 1.0
    axis_match = ev_by_dim["axis"].support >= 1.0
    addr_relocated = ev_by_dim["address_relocation"].details.get("relocated", False)
    
    if payload_match and geometry_match and axis_match and not addr_relocated:
        event_type = "metadata_only"
    elif not payload_match and geometry_match and axis_match and not addr_relocated:
        event_type = "payload_only"
    elif payload_match and not geometry_match and axis_match and not addr_relocated:
        event_type = "geometry_representation"
    elif payload_match and geometry_match and not axis_match and not addr_relocated:
        event_type = "axis_only"
    elif addr_relocated and payload_match and geometry_match and axis_match:
        event_type = "address_relocation"
    elif addr_relocated:
        event_type = "address_relocation"
    else:
        event_type = "unresolved"
    
    event_id = "evo:" + sha256_json([
        ev_by_dim["payload"].details.get("payload_sha256_a", ""),
        ev_by_dim["payload"].details.get("payload_sha256_b", ""),
        event_type,
    ])
    
    return EvolutionEvent(
        event_id=event_id,
        concept_id="",
        from_instance=_norm(obs_a.get("table_observation_a", "")),
        to_instance=_norm(obs_b.get("table_observation_b", "")),
        from_image=_norm(obs_a.get("image_a", "")),
        to_image=_norm(obs_b.get("image_b", "")),
        event_type=event_type,
        evidence_vector={e.dimension: {
            "support": e.support,
            "contradiction": e.contradiction,
            "unavailable": e.unavailable,
            "abstention_reason": e.abstention_reason,
        } for e in evidence},
        source_attribution="calibration_lineage",
    )


def run_bounded_comparison(
    objects_path: Path,
    image_ids: Sequence[str],
    out_dir: Path,
) -> dict[str, Any]:
    """Run bounded G35/MR18 comparison using existing lineage outputs."""
    
    # Load existing lineage outputs
    pairs_path = out_dir / "table_candidate_pairs.tsv"
    summary_path = out_dir / "run_manifest.json"
    
    if not pairs_path.exists() or not summary_path.exists():
        from lib.romtool.calibration_lineage import build_from_files
        build_from_files(objects_path, out_dir, image_ids)
    
    pairs, summary = load_calibration_lineage_output(pairs_path, summary_path)
    
    # Load and materialize geometry rows (replicating lineage matcher's logic)
    geometry_rows, _ = load_full_geometry_objects(objects_path)
    materialized, row_id_to_row = build_materialized_rows(geometry_rows, image_ids)
    
    # Build concept identities
    concepts = build_concept_identities(pairs, row_id_to_row)
    
    # Compute recognition evidence and evolution events for each pair
    payload_classifier = ConstantBytePayloadClassifier()
    evolution_events = []
    recognition_reports = []
    
    for pair in pairs:
        obs_a_id = pair.get("table_observation_a", "")
        obs_b_id = pair.get("table_observation_b", "")
        
        row_a = row_id_to_row.get(obs_a_id)
        row_b = row_id_to_row.get(obs_b_id)
        
        if not row_a or not row_b:
            continue
        
        evidence = compute_recognition_evidence(row_a, row_b, payload_classifier)
        event = classify_evolution_event(evidence, pair, pair)
        
        # Assign concept ID
        for cid, concept in concepts.items():
            if obs_a_id in concept.instances or obs_b_id in concept.instances:
                event.concept_id = cid
                break
        
        evolution_events.append(event)
        recognition_reports.append({
            "pair_id": pair.get("pair_id", ""),
            "image_a": pair.get("image_a", ""),
            "image_b": pair.get("image_b", ""),
            "evidence": [{
                "dimension": e.dimension,
                "support": e.support,
                "contradiction": e.contradiction,
                "unavailable": e.unavailable,
                "abstention_reason": e.abstention_reason,
                "details": e.details,
            } for e in evidence],
        })
    
    # Build output
    output = {
        "schema": SCHEMA_CONCEPT,
        "concepts": [{
            "concept_id": cid,
            "canonical_geometry": concept.canonical_geometry,
            "canonical_payload_extent": concept.canonical_payload_extent,
            "canonical_axis_signature": concept.canonical_axis_signature,
            "instance_count": len(concept.instances),
            "instances": concept.instances,
        } for cid, concept in concepts.items()],
        "recognition_reports": recognition_reports,
        "evolution_events": [{
            "event_id": e.event_id,
            "concept_id": e.concept_id,
            "from_instance": e.from_instance,
            "to_instance": e.to_instance,
            "from_image": e.from_image,
            "to_image": e.to_image,
            "event_type": e.event_type,
            "evidence_vector": e.evidence_vector,
            "source_attribution": e.source_attribution,
        } for e in evolution_events],
        "statistics": {
            "concepts": len(concepts),
            "recognition_reports": len(recognition_reports),
            "evolution_events": len(evolution_events),
            "event_types": dict(Counter(e.event_type for e in evolution_events)),
        },
    }
    
    return output


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Generalized calibration concept recognition and evolution")
    parser.add_argument("--objects", required=True, help="Full-geometry TSV or TSV.GZ")
    parser.add_argument("--cohort-json", required=True, help="JSON with image_ids array")
    parser.add_argument("--out-dir", required=True, help="Output directory")
    parser.add_argument("--expected-sha256", default="3ae7d3c7414b17ac43953ca7d44e0edfea32bfc8b9bc2c8f60274518c14c6623")
    args = parser.parse_args()
    
    cohort = json.loads(Path(args.cohort_json).read_text(encoding="utf-8"))
    image_ids = cohort.get("image_ids", [])
    if not isinstance(image_ids, list) or not image_ids:
        parser.error("cohort JSON must contain a non-empty image_ids array")
    
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    
    result = run_bounded_comparison(Path(args.objects), image_ids, out_dir)
    
    # Write outputs
    (out_dir / "concept_recognition.json").write_text(
        json.dumps(result, indent=2, sort_keys=True), encoding="utf-8"
    )
    
    # Write TSV summary of evolution events
    with (out_dir / "evolution_events.tsv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "event_id", "concept_id", "from_instance", "to_instance",
            "from_image", "to_image", "event_type", "source_attribution",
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
                "event_type": e["event_type"],
                "source_attribution": e["source_attribution"],
            })
    
    print(json.dumps(result["statistics"], indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
