import json
import tempfile
import unittest
from pathlib import Path

from lib.romtool.evidence_graph import build_graph_snapshot, write_graph_snapshot


class EvidenceGraphTests(unittest.TestCase):
    def test_deterministic_snapshot_and_duplicate_rows_preserved(self):
        row = {"obj_id": "obj:rom:x#abc", "artifact_id": "rom:x#abc", "byte_extent": 16}
        sources = [{
            "source_id": "catalogue",
            "source_path": "catalogue.jsonl",
            "source_hash": "a" * 64,
            "evidence_class": "target",
            "records": [row, row],
        }]
        first = build_graph_snapshot(sources)
        second = build_graph_snapshot(sources)
        self.assertEqual(first["manifest"]["deterministic_id"], second["manifest"]["deterministic_id"])
        self.assertEqual(first["manifest"]["source_record_count"], 2)
        row_nodes = [n for n in first["nodes"] if n["node_type"] == "source_record"]
        self.assertEqual(len(row_nodes), 2)
        self.assertNotEqual(row_nodes[0]["node_id"], row_nodes[1]["node_id"])
        object_nodes = [n for n in first["nodes"] if n["node_type"] == "calibration_object"]
        self.assertEqual(len(object_nodes), 1)

    def test_many_to_many_concept_instance_references_are_preserved(self):
        snapshot = build_graph_snapshot([
            {
                "source_id": "instances",
                "source_hash": "a" * 64,
                "records": [
                    {"instance_id": "calinst:one"},
                    {"instance_id": "calinst:two"},
                ],
            },
            {
                "source_id": "concepts",
                "source_hash": "b" * 64,
                "records": [
                    {"concept_id": "calcon:one", "instances": ["calinst:one", "calinst:two"]},
                    {"concept_id": "calcon:two", "instances": ["calinst:one", "calinst:two"]},
                ],
            },
        ])
        concept_refs = [
            edge for edge in snapshot["edges"]
            if edge.get("reference_field", "").startswith("instances[")
        ]
        self.assertEqual(len(concept_refs), 4)
        self.assertTrue(all(edge["status"] == "resolved" for edge in concept_refs))
        concept_ids = {node["node_id"] for node in snapshot["nodes"] if node["node_type"] == "calibration_concept"}
        instance_ids = {node["node_id"] for node in snapshot["nodes"] if node["node_type"] == "calibration_instance"}
        self.assertEqual(concept_ids, {"calcon:one", "calcon:two"})
        self.assertEqual(instance_ids, {"calinst:one", "calinst:two"})

    def test_unmatched_references_are_retained(self):
        snapshot = build_graph_snapshot([{
            "source_id": "reader",
            "source_hash": "b" * 64,
            "evidence_class": "heuristic",
            "records": [{"call_id": "call:rom:x#100", "target": "obj:missing"}],
        }])
        self.assertEqual(snapshot["manifest"]["unmatched_reference_count"], 1)
        unmatched = snapshot["unmatched_references"][0]
        self.assertEqual(unmatched["target_id"], "obj:missing")
        self.assertEqual(unmatched["reference_field"], "target")

    def test_git_blob_mismatch_becomes_explicit_unavailable_source(self):
        snapshot = build_graph_snapshot([{
            "source_id": "pinned-input",
            "source_path": "pilot.tsv",
            "source_hash": "a" * 64,
            "expected_git_blob_sha1": "b" * 40,
            "observed_git_blob_sha1": "c" * 40,
            "evidence_class": "derived",
            "records": [{"pair_id": "calpair:one"}],
        }])
        self.assertEqual(snapshot["manifest"]["unavailable_source_count"], 1)
        self.assertEqual(snapshot["manifest"]["source_record_count"], 0)
        self.assertEqual(snapshot["source_summaries"][0]["reason"], "git_blob_sha1_mismatch")
        node = next(n for n in snapshot["nodes"] if n["node_type"] == "source_artifact")
        self.assertEqual(node["expected_git_blob_sha1"], "b" * 40)
        self.assertEqual(node["observed_git_blob_sha1"], "c" * 40)

    def test_calibration_entity_types_and_array_references_are_resolved(self):
        snapshot = build_graph_snapshot([
            {
                "source_id": "instances",
                "source_hash": "1" * 64,
                "records": [{
                    "instance_id": "calinst:a",
                    "source_observation_ids": ["tblobs:a", "tblobs:b"],
                }],
            },
            {
                "source_id": "observations",
                "source_hash": "2" * 64,
                "records": [
                    {"observation_id": "tblobs:a"},
                    {"observation_id": "tblobs:b"},
                ],
            },
            {
                "source_id": "candidates",
                "source_hash": "3" * 64,
                "records": [{
                    "candidate_id": "calrec:a",
                    "instance_a": "calinst:a",
                    "instance_b": "calinst:missing",
                }],
            },
            {
                "source_id": "directional-candidates",
                "source_hash": "6" * 64,
                "records": [{
                    "candidate_id": "calrec:directional",
                    "query_instance": "calinst:a",
                    "donor_instance": "calinst:missing",
                }],
            },
            {
                "source_id": "edges",
                "source_hash": "4" * 64,
                "records": [{
                    "edge_id": "caledge:a",
                    "source": "calinst:a",
                    "target": "calinst:missing",
                }],
            },
            {
                "source_id": "events",
                "source_hash": "5" * 64,
                "records": [{"event_id": "calevent:a", "edge_id": "caledge:a"}],
            },
        ])
        node_types = {n["node_type"] for n in snapshot["nodes"]}
        self.assertIn("recognition_candidate", node_types)
        self.assertIn("calibration_lineage_edge", node_types)
        self.assertIn("calibration_change_event", node_types)
        self.assertGreaterEqual(snapshot["manifest"]["resolved_reference_count"], 5)
        self.assertGreaterEqual(snapshot["manifest"]["unmatched_reference_count"], 3)
        query_refs = [e for e in snapshot["edges"] if e.get("reference_field") == "query_instance"]
        donor_refs = [e for e in snapshot["edges"] if e.get("reference_field") == "donor_instance"]
        self.assertEqual(len(query_refs), 1)
        self.assertEqual(query_refs[0]["status"], "resolved")
        self.assertEqual(len(donor_refs), 1)
        self.assertEqual(donor_refs[0]["status"], "unmatched")

    def test_hash_mismatch_becomes_explicit_unavailable_source(self):
        snapshot = build_graph_snapshot([{
            "source_id": "optional-reader",
            "source_path": "reader.json",
            "expected_hash": "c" * 64,
            "observed_hash": "d" * 64,
            "evidence_class": "heuristic",
            "records": [{"call_id": "call:rom:x#100"}],
        }])
        self.assertEqual(snapshot["manifest"]["unavailable_source_count"], 1)
        self.assertEqual(snapshot["manifest"]["source_record_count"], 0)
        source = snapshot["source_summaries"][0]
        self.assertEqual(source["availability_state"], "unavailable")
        self.assertEqual(source["reason"], "source_hash_mismatch")

    def test_axis_availability_fields_are_preserved_without_fabricating_axis_values(self):
        endpoint = {
            "observation_id": "tblobs:axis-fixture",
            "axis_storage_descriptor_status": "descriptor_present",
            "raw_axis_payload_available": "false",
            "decoded_axis_values_available": "false",
            "axis_placement_or_pointer_available": "false",
        }
        snapshot = build_graph_snapshot([{
            "source_id": "endpoint-axis-fixture",
            "source_hash": "c" * 64,
            "evidence_class": "target_structure",
            "records": [endpoint],
        }])
        row = next(node["raw_record"] for node in snapshot["nodes"] if node["node_type"] == "source_record")
        self.assertEqual(row, endpoint)
        self.assertEqual(row["axis_storage_descriptor_status"], "descriptor_present")
        self.assertEqual(row["raw_axis_payload_available"], "false")
        self.assertEqual(row["decoded_axis_values_available"], "false")
        self.assertEqual(row["axis_placement_or_pointer_available"], "false")

    def test_missing_optional_provider_is_not_empty_success(self):
        snapshot = build_graph_snapshot([{
            "source_id": "optional-a2l",
            "availability_state": "unavailable",
            "reason": "source file absent",
            "evidence_class": "donor",
            "records": [],
        }])
        self.assertEqual(snapshot["manifest"]["available_source_count"], 0)
        self.assertEqual(snapshot["manifest"]["unavailable_source_count"], 1)
        self.assertEqual(snapshot["source_summaries"][0]["reason"], "source file absent")

    def test_serialized_snapshot_is_stable_and_manifest_pins_outputs(self):
        snapshot = build_graph_snapshot([{
            "source_id": "catalogue",
            "source_hash": "f" * 64,
            "evidence_class": "target",
            "records": [{"obj_id": "obj:test", "artifact_id": "rom:test"}],
        }])
        with tempfile.TemporaryDirectory() as first_dir, tempfile.TemporaryDirectory() as second_dir:
            first = write_graph_snapshot(snapshot, first_dir)
            second = write_graph_snapshot(snapshot, second_dir)
            self.assertEqual(first["outputs"], second["outputs"])
            for name, details in first["outputs"].items():
                payload = (Path(first_dir) / name).read_bytes()
                self.assertEqual(len(payload), details["bytes"])
                import hashlib
                self.assertEqual(hashlib.sha256(payload).hexdigest(), details["sha256"])
            manifest = json.loads((Path(first_dir) / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["outputs"], first["outputs"])

    def test_available_source_requires_hash_and_unique_source_id(self):
        with self.assertRaises(ValueError):
            build_graph_snapshot([{"source_id": "no-hash", "records": []}])
        valid = {"source_id": "same", "source_hash": "e" * 64, "records": []}
        with self.assertRaises(ValueError):
            build_graph_snapshot([valid, valid])


if __name__ == "__main__":
    unittest.main()
