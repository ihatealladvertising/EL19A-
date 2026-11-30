#!/usr/bin/env python3
"""Synthetic tests for the additive SH705x reader-trace graph contract."""
from __future__ import annotations

from pathlib import Path

import copy
import json
import pathlib
import sys
import tempfile
import unittest

TOOLS_DIR = pathlib.Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from reader_trace_graph import (
    CFG_SCHEMA_VERSION,
    SCHEMA_VERSION,
    SCHEMA_VERSION_V0_2,
    TraceValidationError,
    build_run_metadata,
    canonical_json,
    compute_deterministic_id,
    migrate_trace_graph_v01_to_v02,
    trace_sha256,
    validate_trace_graph,
    write_trace_graph,
)

REPO_ROOT = TOOLS_DIR.parent
REPO_FIXTURE = REPO_ROOT / "EVIDENCE" / "READER_TRACE_V0_1" / "EL19A_F501_0F10E.reader_trace.json"
LOCAL_FIXTURE = pathlib.Path(__file__).parent / "fixtures" / "el19a_0f10e.reader_trace.json"
FIXTURE = REPO_FIXTURE if REPO_FIXTURE.exists() else LOCAL_FIXTURE


def load_fixture():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


class ReaderTraceGraphTests(unittest.TestCase):
    def test_32_point_uword_golden_case_is_structurally_valid(self):
        fixture = (
            Path(__file__).resolve().parents[1]
            / "EVIDENCE" / "READER_TRACE_V0_1"
            / "EL19A_F501_10F8A_32PT_UWORD.reader_trace.json"
        )
        graph = json.loads(fixture.read_text(encoding="utf-8"))
        warnings = validate_trace_graph(graph)
        self.assertEqual(graph["target_object"]["dimensions"], [32, 1])
        self.assertEqual(graph["target_object"]["storage_type"], "uint16")
        self.assertEqual(graph["target_object"]["byte_extent"], 64)
        self.assertEqual(graph["call_ref"]["call_pc"], 0x648D8)
        self.assertEqual(graph["lookup_contract"]["axis_model"]["axis_ea"], 0x0F712)
        self.assertFalse(graph["coverage"]["independent_redecode_performed"])
        self.assertIsNone(graph["coverage"]["source_listing_sha256"])
        self.assertEqual(graph["semantic_disposition"]["physical_identity"], "unresolved")
        self.assertEqual(warnings, [])

    def test_32_point_uword_query_and_consumer_boundaries_are_explicit(self):
        fixture = (
            Path(__file__).resolve().parents[1]
            / "EVIDENCE" / "READER_TRACE_V0_1"
            / "EL19A_F501_10F8A_32PT_UWORD.reader_trace.json"
        )
        graph = json.loads(fixture.read_text(encoding="utf-8"))
        node_ids = {node["node_id"] for node in graph["nodes"]}
        self.assertIn("branch-87c8", node_ids)
        self.assertIn("ram-ffff1064", node_ids)
        self.assertIn("ram-ffff1066", node_ids)
        self.assertIn("ram-ffff10a0", node_ids)
        self.assertIn("ram-ffff10e2", node_ids)
        self.assertIn("ram-ffff170c", node_ids)
        self.assertIn("ram-ffff170a", node_ids)
        self.assertTrue(any(b["boundary_id"] == "forward-query-operand-identity" for b in graph["unresolved_boundaries"]))

    def test_two_axis_map_golden_case_is_structurally_valid(self):
        fixture = (
            Path(__file__).resolve().parents[1]
            / "EVIDENCE" / "READER_TRACE_V0_1"
            / "EL19A_F501_0AFF2_2AXIS.reader_trace.json"
        )
        graph = json.loads(fixture.read_text(encoding="utf-8"))
        warnings = validate_trace_graph(graph)
        self.assertEqual(graph["target_object"]["dimensions"], [4, 4])
        self.assertEqual(graph["target_object"]["storage_type"], "uint8")
        self.assertEqual(graph["target_object"]["byte_extent"], 16)
        self.assertEqual(graph["call_ref"]["call_pc"], 0x5B3C0)
        self.assertEqual(graph["coverage"]["source_listing_sha256"], "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549")
        self.assertFalse(graph["coverage"]["independent_redecode_performed"])
        self.assertEqual(len(graph["lookup_contract"]["axis_model"]["axes"]), 2)
        self.assertEqual(warnings, [])

    def test_two_axis_map_preserves_axis_roles_and_same_query(self):
        fixture = (
            Path(__file__).resolve().parents[1]
            / "EVIDENCE" / "READER_TRACE_V0_1"
            / "EL19A_F501_0AFF2_2AXIS.reader_trace.json"
        )
        graph = json.loads(fixture.read_text(encoding="utf-8"))
        axes = graph["lookup_contract"]["axis_model"]["axes"]
        self.assertEqual([(a["role"], a["ea"], a["values"]) for a in axes], [
            ("axis1", 0x0E5CC, [14, 40, 96, 136]),
            ("axis2", 0x0E5C8, [0, 1, 2, 3]),
        ])
        self.assertTrue(graph["lookup_contract"]["query_type"]["same_query_used_for_both_axes"])
        self.assertTrue(any(b["boundary_id"] == "map-physical-meaning" for b in graph["unresolved_boundaries"]))


    def test_golden_trace_fixture_is_structurally_valid(self):
        graph = load_fixture()
        warnings = validate_trace_graph(graph)
        self.assertEqual(len(graph["nodes"]), 23)
        self.assertEqual(len(graph["edges"]), 24)
        self.assertEqual(len(graph["evidence"]), 4)
        self.assertEqual(len(graph["unresolved_boundaries"]), 5)
        self.assertEqual(len(warnings), 1)

    def test_all_edge_endpoints_exist(self):
        graph = load_fixture()
        node_ids = {node["node_id"] for node in graph["nodes"]}
        for edge in graph["edges"]:
            self.assertIn(edge["from_node"], node_ids)
            self.assertIn(edge["to_node"], node_ids)

    def test_unknown_edge_endpoint_is_rejected(self):
        graph = load_fixture()
        graph["edges"][0]["to_node"] = "absent-node"
        with self.assertRaises(TraceValidationError):
            validate_trace_graph(graph)

    def test_asserted_edge_requires_evidence(self):
        graph = load_fixture()
        graph["edges"][0]["evidence_refs"] = []
        with self.assertRaises(TraceValidationError):
            validate_trace_graph(graph)

    def test_duplicate_node_ids_are_rejected(self):
        graph = load_fixture()
        graph["nodes"].append(copy.deepcopy(graph["nodes"][0]))
        with self.assertRaises(TraceValidationError):
            validate_trace_graph(graph)

    def test_duplicate_evidence_ids_are_rejected(self):
        graph = load_fixture()
        graph["evidence"].append(copy.deepcopy(graph["evidence"][0]))
        with self.assertRaises(TraceValidationError):
            validate_trace_graph(graph)

    def test_hash_algorithm_is_explicit_and_length_checked(self):
        graph = load_fixture()
        graph["evidence"][1]["hash_algorithm"] = "sha256"
        with self.assertRaises(TraceValidationError):
            validate_trace_graph(graph)

    def test_object_byte_extent_must_match_shape_and_storage(self):
        graph = load_fixture()
        graph["target_object"]["byte_extent"] = 15
        with self.assertRaises(TraceValidationError):
            validate_trace_graph(graph)

    def test_payload_hex_must_match_payload_hash(self):
        graph = load_fixture()
        graph["target_object"]["payload_hex"] = "00 " * 16
        with self.assertRaises(TraceValidationError):
            validate_trace_graph(graph)

    def test_missing_call_reference_is_rejected(self):
        graph = load_fixture()
        del graph["call_ref"]
        with self.assertRaises(TraceValidationError):
            validate_trace_graph(graph)

    def test_missing_semantic_disposition_is_rejected(self):
        graph = load_fixture()
        del graph["semantic_disposition"]
        with self.assertRaises(TraceValidationError):
            validate_trace_graph(graph)

    def test_reported_observations_stay_distinct_from_direct_observations(self):
        graph = load_fixture()
        self.assertEqual({edge["basis"] for edge in graph["edges"]}, {"reported_observation"})
        self.assertFalse(graph["coverage"]["independent_redecode_performed"])

    def test_grid_endpoint_conflict_is_warning_not_silent_resolution(self):
        warnings = validate_trace_graph(load_fixture())
        self.assertTrue(any("derived 240" in warning for warning in warnings))

    def test_unresolved_boundaries_and_semantic_stop_are_preserved(self):
        graph = load_fixture()
        self.assertEqual(len(graph["unresolved_boundaries"]), 5)
        self.assertEqual(graph["semantic_disposition"]["physical_identity"], "unresolved")
        self.assertEqual(graph["semantic_disposition"]["promotion"], "not_supported")

    def test_serialization_is_deterministic(self):
        graph = load_fixture()
        self.assertEqual(canonical_json(graph), canonical_json(graph))
        self.assertEqual(trace_sha256(graph), trace_sha256(graph))

    def test_atomic_writer_writes_valid_json_and_returns_digest(self):
        graph = load_fixture()
        with tempfile.TemporaryDirectory() as temp_dir:
            output = pathlib.Path(temp_dir) / "subdir" / "trace.json"
            digest = write_trace_graph(output, graph)
            reread = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(digest, trace_sha256(reread))
            self.assertEqual(reread["trace_id"], graph["trace_id"])

    def test_v02_additive_migration_and_unknown_minor_fields_ignored(self):
        v01 = load_fixture()
        before = copy.deepcopy(v01)
        v02 = migrate_trace_graph_v01_to_v02(
            v01,
            additive_members={
                "future_minor_extension": {"note": "ignored cleanly"},
            },
            run_id="test-v02-mig",
            argv=["python3", "test_reader_trace_graph.py"],
        )
        self.assertEqual(v01, before)
        self.assertEqual(v02["schema_version"], SCHEMA_VERSION_V0_2)
        self.assertEqual(v02["migration"]["from_schema"], SCHEMA_VERSION)
        self.assertEqual(v02["migration"]["to_schema"], SCHEMA_VERSION_V0_2)
        self.assertEqual(v02["migration"]["dropped_members"], [])
        self.assertTrue(v02["migration"]["golden_immutable"])
        self.assertEqual(
            v02["run_metadata"]["deterministic_id"],
            compute_deterministic_id("test-v02-mig", v02),
        )
        warnings = validate_trace_graph(v02)
        self.assertEqual(len(warnings), 1)

    def test_v02_rejects_wall_clock_metadata_and_identity_mismatches(self):
        v01 = load_fixture()
        v02 = migrate_trace_graph_v01_to_v02(v01, run_id="test-v02-reject", argv=[])
        bad_time = copy.deepcopy(v02)
        bad_time["run_metadata"]["created_at"] = "2026-11-30T00:00:00Z"
        with self.assertRaises(TraceValidationError):
            validate_trace_graph(bad_time)

        bad_cfg = copy.deepcopy(v02)
        bad_cfg["cfg"] = {
            "schema": CFG_SCHEMA_VERSION,
            "entry_target_ea": 0xDEAD,
            "entry_call_pc": v01["call_ref"]["call_pc"],
            "helper_ea": v01["call_ref"]["helper_ea"],
            "blocks": [],
            "edges": [],
            "merges": [],
            "unknown_transitions": [],
            "unsupported_transitions": [],
        }
        with self.assertRaises(TraceValidationError):
            validate_trace_graph(bad_cfg)

        meta = build_run_metadata(v02, run_id="test-meta", argv=["cmd"])
        self.assertNotIn("timestamp", meta)


if __name__ == "__main__":
    unittest.main()
