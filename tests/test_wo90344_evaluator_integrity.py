"""Regression tests for WO90344 evaluator cache and binding semantics."""

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.evaluate_wo90344_pattern_axis import (
    _cache_slice_is_reusable,
    _expected_scan_tool_pins,
    _manifest_tool_sources_match_files,
    _slice_integrity_matches,
    _summarize_binding_decisions,
)


class Wo90344EvaluatorIntegrityTests(unittest.TestCase):
    def _base_slice(self):
        expected_pins = _expected_scan_tool_pins()
        source_paths = {
            "context_scan": ROOT / "lib" / "romtool" / "context_scan.py",
            "context_aware_scantool": ROOT / "tools" / "context_aware_scantool.py",
        }
        tool_sources = [
            {
                "source_id": "tool:" + path.name,
                "path": str(path),
                "availability_state": "available",
                "required": True,
                "observed_sha256": expected_pins[name],
            }
            for name, path in source_paths.items()
        ]
        return {
            "cache_identity_sha256": "expected-cache-id",
            "run_status": "success",
            "exit_status": 0,
            "artifact_hashes": {
                "run_manifest_sha256": "1" * 64,
                "catalogue_sha256": "2" * 64,
                "evidence_dossier_sha256": "3" * 64,
                "scan_export_sha256": "4" * 64,
            },
            "manifest": {
                "stages": {"scan": {"scan_strategy": "helper-first"}},
                "tool_sources": tool_sources,
            },
            "scan_time_tool_pins": {
                "context_scan": expected_pins["context_scan"],
                "context_aware_scantool": expected_pins["context_aware_scantool"],
            },
        }

    def test_all_required_manifest_tool_sources_are_rechecked_on_reuse(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "scanner_helper.py"
            source.write_text("VALUE = 1\n", encoding="utf-8")
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            manifest = {
                "tool_sources": [{
                    "path": str(source),
                    "availability_state": "available",
                    "required": True,
                    "observed_sha256": digest,
                }]
            }
            self.assertTrue(_manifest_tool_sources_match_files(manifest))
            source.write_text("VALUE = 2\n", encoding="utf-8")
            self.assertFalse(_manifest_tool_sources_match_files(manifest))

    def test_cached_slice_requires_matching_identity_and_scan_time_tool_pins(self):
        expected_pins = _expected_scan_tool_pins()
        payload = self._base_slice()
        self.assertTrue(
            _cache_slice_is_reusable(
                payload, "expected-cache-id", expected_pins, {"context_scan", "context_aware_scantool"}
            )
        )
        self.assertFalse(
            _cache_slice_is_reusable(
                payload, "different-cache-id", expected_pins, set(expected_pins)
            )
        )

        stale_tool_payload = self._base_slice()
        stale_tool_payload["scan_time_tool_pins"]["context_aware_scantool"] = "old-hash"
        self.assertFalse(
            _cache_slice_is_reusable(
                stale_tool_payload, "expected-cache-id", expected_pins, {"context_scan", "context_aware_scantool"}
            )
        )

    def test_pattern_first_slice_requires_pattern_and_decision_artifact_hashes(self):
        expected_pins = _expected_scan_tool_pins()
        payload = self._base_slice()
        pattern_path = ROOT / "lib" / "romtool" / "pattern_axis_discovery.py"
        payload["manifest"]["tool_sources"].append({
            "source_id": "tool:" + pattern_path.name,
            "path": str(pattern_path),
            "availability_state": "available",
            "required": True,
            "observed_sha256": expected_pins["pattern_axis_discovery"],
        })
        payload["manifest"]["stages"]["scan"]["scan_strategy"] = "pattern-first"
        payload["scan_time_tool_pins"]["pattern_axis_discovery"] = expected_pins["pattern_axis_discovery"]
        self.assertFalse(
            _cache_slice_is_reusable(
                payload, "expected-cache-id", expected_pins, {"context_scan", "context_aware_scantool"}
            )
        )

        payload["artifact_hashes"]["pattern_axis_discovery_sha256"] = "5" * 64
        payload["artifact_hashes"]["table_binding_decisions_sha256"] = "6" * 64
        self.assertTrue(
            _cache_slice_is_reusable(
                payload, "expected-cache-id", expected_pins, {"context_scan", "context_aware_scantool"}
            )
        )

    def test_slice_integrity_sidecar_detects_partial_or_modified_cache(self):
        with tempfile.TemporaryDirectory() as directory:
            slice_path = Path(directory) / "test.slice.json"
            slice_path.write_text('{"value":1}', encoding="utf-8")
            sidecar = Path(str(slice_path) + ".sha256")
            self.assertFalse(_slice_integrity_matches(slice_path))

            digest = hashlib.sha256(slice_path.read_bytes()).hexdigest()
            sidecar.write_text(digest + "\n", encoding="utf-8")
            self.assertTrue(_slice_integrity_matches(slice_path))

            slice_path.write_text('{"value":2}', encoding="utf-8")
            self.assertFalse(_slice_integrity_matches(slice_path))

    def test_final_binding_decisions_are_not_collapsed_to_edge_presence(self):
        summary = _summarize_binding_decisions([
            {"disposition": "accepted"},
            {"disposition": "ambiguous"},
            {"disposition": "provisional"},
            {"disposition": "rejected"},
        ])
        self.assertEqual(summary["decision_row_count"], 4)
        self.assertEqual(summary["disposition_row_counts"]["accepted"], 1)
        self.assertEqual(summary["disposition_row_counts"]["provisional"], 1)
        self.assertEqual(summary["disposition_row_counts"]["ambiguous"], 1)
        self.assertEqual(summary["disposition_row_counts"]["rejected"], 1)
        self.assertTrue(summary["has_accepted_decision"])
        self.assertTrue(summary["has_provisional_decision"])
        self.assertTrue(summary["has_ambiguous_decision"])
        self.assertTrue(summary["has_rejected_decision"])

    def test_no_final_decisions_is_distinct_from_no_edge_claim(self):
        summary = _summarize_binding_decisions([])
        self.assertEqual(summary["decision_row_count"], 0)
        self.assertFalse(summary["has_accepted_decision"])
        self.assertFalse(summary["has_provisional_decision"])
        self.assertFalse(summary["has_ambiguous_decision"])


if __name__ == "__main__":
    unittest.main()
