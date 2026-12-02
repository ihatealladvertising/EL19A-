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

    def test_unmatched_references_are_retained(self):
        snapshot = build_graph_snapshot([{
            "source_id": "reader",
            "source_hash": "b" * 64,
            "evidence_class": "heuristic",
            "records": [{"call_id": "call:rom:x#100", "obj_id": "obj:missing"}],
        }])
        self.assertEqual(snapshot["manifest"]["unmatched_reference_count"], 1)
        unmatched = snapshot["unmatched_references"][0]
        self.assertEqual(unmatched["target_id"], "obj:missing")
        self.assertEqual(unmatched["reference_field"], "obj_id")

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
