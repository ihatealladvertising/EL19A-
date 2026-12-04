#!/usr/bin/env python3
"""
WO90052 — Focused synthetic tests for calibration concept recognition and evolution.
Tests: relocation with preserved lineage, changed payload with same concept candidate,
incompatible geometry, copied donor metadata, duplicate observations, ambiguous matches, abstention.
"""
import csv
import hashlib
import json
import tempfile
from pathlib import Path
import sys
from typing import Any

sys.path.insert(0, str(Path("C:/EL19A-repo")))

from lib.romtool.calibration_recognition import (
    build_materialized_rows,
    build_concept_identities,
    compute_recognition_evidence,
    classify_evolution_event,
    ConstantBytePayloadClassifier,
    _geometry,
    _axis_signature,
    _norm,
)

def sha256_json(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()

def _norm(value: Any) -> str:
    return str(value or "").strip().lower()

def make_row(**kwargs) -> dict:
    """Create a minimal geometry row."""
    defaults = {
        "image_id": "ROMIMG:aaaaaaaaaaaaaaaa",
        "rom_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "address": "0x10000",
        "extent_bytes": "16",
        "table_kind": "2D_AXIS",
        "element_type": "uint16",
        "element_width_bytes": "2",
        "byte_order": "big",
        "dim1": "8",
        "dim2": "0",
        "payload_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "axis1_storage_type": "uint8",
        "axis2_storage_type": "none",
        "geometry_conflict": "",
        "axis_conflict": "",
        "source_class": "structural",
        "candidate_component_id": "",
    }
    defaults.update(kwargs)
    return defaults

# ── Test 1: Relocation with preserved lineage ─────────────────────────────
print("Test 1: Relocation with preserved lineage...")
payload_classifier = ConstantBytePayloadClassifier()
row_a = make_row(address="0x10000", payload_sha256="a" * 64)
row_b = make_row(address="0x20000", payload_sha256="a" * 64)  # Same payload, different address
# Add required fields for _row_id
row_a["_lineage_row_number"] = 1
row_b["_lineage_row_number"] = 2

evidence = compute_recognition_evidence(row_a, row_b, payload_classifier)
ev_by_dim = {e.dimension: e for e in evidence}

assert ev_by_dim["payload"].support == 1.0, "Payload should match"
assert ev_by_dim["geometry_representation"].support == 1.0, "Geometry should match"
assert ev_by_dim["axis"].support == 1.0, "Axis should match"
assert ev_by_dim["address_relocation"].details["relocated"] == True, "Should detect relocation"
assert ev_by_dim["address_relocation"].support == 0.5, "Relocation should have partial support"

# Classify evolution
pair_mock = {"table_observation_a": "obs_a", "table_observation_b": "obs_b", "image_a": "img_a", "image_b": "img_b"}
event = classify_evolution_event(evidence, pair_mock, pair_mock)
assert event.event_type == "address_relocation", f"Expected address_relocation, got {event.event_type}"
print("  PASS: Relocation with preserved lineage correctly classified")

# ── Test 2: Changed payload with same concept candidate ────────────────────
print("Test 2: Changed payload with same concept candidate...")
row_a = make_row(payload_sha256="a" * 64)
row_b = make_row(payload_sha256="b" * 64)  # Different payload, same geometry
row_a["_lineage_row_number"] = 1
row_b["_lineage_row_number"] = 2

evidence = compute_recognition_evidence(row_a, row_b, payload_classifier)
ev_by_dim = {e.dimension: e for e in evidence}

assert ev_by_dim["payload"].support == 0.0, "Payload should not match"
assert ev_by_dim["geometry_representation"].support == 1.0, "Geometry should match"
assert ev_by_dim["axis"].support == 1.0, "Axis should match"

event = classify_evolution_event(evidence, pair_mock, pair_mock)
assert event.event_type == "payload_only", f"Expected payload_only, got {event.event_type}"
print("  PASS: Changed payload with same geometry correctly classified")

# ── Test 3: Incompatible geometry ─────────────────────────────────────────
print("Test 3: Incompatible geometry...")
row_a = make_row(table_kind="2D_AXIS", dim1="8", extent_bytes="16")
row_b = make_row(table_kind="3D_AXIS", dim1="8", dim2="8", extent_bytes="64")  # Different geometry
row_a["_lineage_row_number"] = 1
row_b["_lineage_row_number"] = 2

evidence = compute_recognition_evidence(row_a, row_b, payload_classifier)
ev_by_dim = {e.dimension: e for e in evidence}

assert ev_by_dim["geometry_representation"].support == 0.0, "Geometry should not match"
assert ev_by_dim["geometry_representation"].contradiction == 1.0, "Geometry should contradict"
print("  PASS: Incompatible geometry correctly detected")

# ── Test 4: Copied donor metadata (same geometry/payload but flagged as donor) ────
print("Test 4: Copied donor metadata...")
row_a = make_row(source_class="structural")
row_b = make_row(source_class="donor_xml")  # Same geometry/payload but donor source
row_a["_lineage_row_number"] = 1
row_b["_lineage_row_number"] = 2

evidence = compute_recognition_evidence(row_a, row_b, payload_classifier)
ev_by_dim = {e.dimension: e for e in evidence}

# Should match on geometry/payload but donor metadata is not in evidence dimensions
assert ev_by_dim["geometry_representation"].support == 1.0
assert ev_by_dim["payload"].support == 1.0
# A2L/XML independence dimension should be unavailable
assert ev_by_dim["a2l_xml_independence"].unavailable == True
print("  PASS: Copied donor metadata correctly shows unavailable A2L/XML independence")

# ── Test 5: Duplicate observations ──────────────────────────────────────────
print("Test 5: Duplicate observations...")
row_a = make_row()
row_b = make_row()  # Identical row
row_a["_lineage_row_number"] = 1
row_b["_lineage_row_number"] = 2

evidence = compute_recognition_evidence(row_a, row_b, payload_classifier)
ev_by_dim = {e.dimension: e for e in evidence}

# All dimensions should match
for dim in ["geometry_representation", "payload", "axis", "address_relocation"]:
    assert ev_by_dim[dim].support == 1.0, f"{dim} should match for duplicates"
print("  PASS: Duplicate observations correctly match on all dimensions")

# ── Test 6: Ambiguous matches (same payload, different geometry) ────────────
print("Test 6: Ambiguous matches (same payload, different geometry)...")
row_a = make_row(payload_sha256="a" * 64, table_kind="2D_AXIS", dim1="8", extent_bytes="16")
row_b = make_row(payload_sha256="a" * 64, table_kind="3D_AXIS", dim1="8", dim2="8", extent_bytes="16")  # Same extent
row_a["_lineage_row_number"] = 1
row_b["_lineage_row_number"] = 2

evidence = compute_recognition_evidence(row_a, row_b, payload_classifier)
ev_by_dim = {e.dimension: e for e in evidence}

assert ev_by_dim["payload"].support == 1.0, "Payload should match"
assert ev_by_dim["geometry_representation"].support == 0.0, "Geometry should not match"
print("  PASS: Ambiguous match correctly shows payload match but geometry conflict")

# ── Test 7: Abstention (unavailable dimensions) ────────────────────────────
print("Test 7: Abstention (unavailable dimensions)...")
row_a = make_row()
row_b = make_row()
row_a["_lineage_row_number"] = 1
row_b["_lineage_row_number"] = 2

evidence = compute_recognition_evidence(row_a, row_b, payload_classifier)
ev_by_dim = {e.dimension: e for e in evidence}

unavailable_dims = [e.dimension for e in evidence if e.unavailable]
expected_unavailable = {"function_neighbourhood", "reader_query", "ram_consumer", "a2l_xml_independence", "application_context"}
assert set(unavailable_dims) == expected_unavailable, f"Unexpected unavailable: {unavailable_dims}"
print("  PASS: Unavailable dimensions correctly reported as abstentions")

# ── Test 8: Stable ordering / determinism ──────────────────────────────────
print("Test 8: Stable ordering / determinism...")
row_a = make_row(address="0x10000")
row_b = make_row(address="0x20000")
row_a["_lineage_row_number"] = 1
row_b["_lineage_row_number"] = 2

evidence1 = compute_recognition_evidence(row_a, row_b, payload_classifier)
evidence2 = compute_recognition_evidence(row_a, row_b, payload_classifier)

# Results should be identical
for e1, e2 in zip(evidence1, evidence2):
    assert e1.support == e2.support
    assert e1.contradiction == e2.contradiction
    assert e1.unavailable == e2.unavailable
    assert e1.abstention_reason == e2.abstention_reason
print("  PASS: Recognition evidence is deterministic")

# ── Test 9: Concept identity building ──────────────────────────────────────
print("Test 9: Concept identity building...")
# Create mock pairs
pairs = [
    {
        "pair_id": "pair1",
        "match_basis": "exact_payload_and_geometry",
        "table_observation_a": "tblobs:obs1",
        "table_observation_b": "tblobs:obs2",
    },
    {
        "pair_id": "pair2",
        "match_basis": "exact_payload_representation_conflict",
        "table_observation_a": "tblobs:obs2",
        "table_observation_b": "tblobs:obs3",
    },
]

row_id_to_row = {
    "tblobs:obs1": make_row(address="0x10000"),
    "tblobs:obs2": make_row(address="0x20000"),
    "tblobs:obs3": make_row(address="0x30000"),
}
for k, v in row_id_to_row.items():
    v["_lineage_row_number"] = 1

concepts = build_concept_identities(pairs, row_id_to_row)
assert len(concepts) == 2, f"Expected 2 concepts, got {len(concepts)}"
assert "concept:pair1" in concepts
assert "concept:pair2" in concepts
print("  PASS: Concept identities built correctly")

# ── Test 10: Materialized rows replicate lineage matcher ───────────────────
print("Test 10: Materialized rows replicate lineage matcher...")
geometry_rows = [make_row(image_id=f"ROMIMG:img{i}", address=f"0x{10000+i*100:X}") for i in range(3)]
for i, r in enumerate(geometry_rows):
    r["extent_bytes"] = "16"
    r["payload_sha256"] = hashlib.sha256(str(i).encode()).hexdigest()

image_ids = ["ROMIMG:img0", "ROMIMG:img2"]
materialized, row_id_to_row = build_materialized_rows(geometry_rows, image_ids)

assert len(materialized) == 2, f"Expected 2 materialized rows, got {len(materialized)}"
assert materialized[0]["image_id"] == "ROMIMG:img0"
assert materialized[1]["image_id"] == "ROMIMG:img2"
assert len(row_id_to_row) == 2
print("  PASS: Materialized rows correctly filter and sort")

print("\n=== ALL TESTS PASSED ===")
