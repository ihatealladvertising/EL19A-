#!/usr/bin/env python3
"""Determinism, quarantine-isolation, and audit parity tests for V23 staging preview (WO90309/WO90310)."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import v23_candidate_normalizer as norm
import v23_preview_audit as audit
import v23_staging_preview as preview


class TestV23StagingPreview(unittest.TestCase):
    def test_calibrations_dir_blocked(self) -> None:
        with self.assertRaisesRegex(ValueError, "CALIBRATIONS"):
            preview.build_v23_staging_preview(
                out_dir=ROOT / "CALIBRATIONS" / "should_fail",
                normalizer_dir=ROOT / "out/v23_staging/el19a_repro_v1",
            )

    def test_deterministic_rebuild_and_independent_audit_pass(self) -> None:
        norm_dir = ROOT / "out/v23_staging/el19a_repro_v1"
        if not (norm_dir / "build_manifest.json").is_file():
            self.skipTest("Full normalizer staging directory out/v23_staging/el19a_repro_v1 not present")
        with tempfile.TemporaryDirectory() as tmp:
            out_a = Path(tmp) / "run_a"
            out_b = Path(tmp) / "run_b"
            man_a = preview.build_v23_staging_preview(out_dir=out_a, normalizer_dir=norm_dir)
            man_b = preview.build_v23_staging_preview(out_dir=out_b, normalizer_dir=norm_dir)

            self.assertEqual(man_a["deterministic_run_id"], man_b["deterministic_run_id"])
            self.assertFalse(man_a["calibrations_modified"])
            self.assertTrue(man_a["v22_baseline_byte_identical"])
            for key in ("baseline_xml_copy", "preview_xml", "promotion_ledger_tsv", "rejection_quarantine_ledger_tsv", "preview_xml_audit_json", "change_summary_md"):
                self.assertEqual(man_a["outputs"][key]["sha256"], man_b["outputs"][key]["sha256"])

            rep = audit.audit_preview(preview_dir=out_a)
            self.assertEqual(rep["recommendation"], "READY_FOR_HUMAN_RELEASE_REVIEW")
            self.assertEqual(rep["failures"], [])
            self.assertEqual(rep["added_root_addresses"], [])
            self.assertEqual(rep["removed_root_addresses"], [])
            self.assertEqual(len(rep["description_diffs"]), 9)
            self.assertEqual(rep["quarantine_leaks"], [])
            self.assertEqual(rep["v22_baseline"]["sha256"], preview.PINNED_V22_XML_SHA256)


if __name__ == "__main__":
    unittest.main()
