#!/usr/bin/env python3
"""Determinism, quarantine-isolation, and audit parity tests for V23 staging preview (WO90309/WO90310)."""
from __future__ import annotations

import json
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

    def test_wo90358_wo90366_staging_outputs_and_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            norm_dir = tmp_path / "norm"
            out_dir = tmp_path / "wo90358_run"
            norm.run_normalizer(
                out_dir=norm_dir,
                cfg_screen_tsvs=[ROOT / "EVIDENCE/EL19A_CFG_CANDIDATE_SCREENING_V2.tsv"],
                m4r_quarantine_tsvs=[ROOT / "EVIDENCE/EL19A_M4R_V22_ABSENT_QUARANTINE_V1.tsv"],
                wo90366_inputs_tsv=ROOT / "EVIDENCE/WO90366_NEW_CALIBRATION_INPUTS.tsv",
            )
            manifest = preview.build_v23_staging_preview(
                out_dir=out_dir,
                normalizer_dir=norm_dir,
                wo90358_mode=True,
            )
            self.assertTrue(manifest["wo90358_mode"])
            self.assertEqual(manifest["el19a_benchmark_status"], "POSITIVE_BENCHMARK_VERIFIED_PRECISION_OPEN")
            self.assertEqual(manifest["el91a_typo_resolved_to"], "EL19A")
            self.assertEqual(manifest["counts"]["new_tables_added"], 4)
            self.assertEqual(manifest["counts"]["preview_roots"], 378)
            self.assertEqual(manifest["counts"]["preview_axes"], 385)
            validation = json.loads((out_dir / "validation_report.json").read_text(encoding="utf-8"))
            self.assertTrue(validation["passed"], validation["failures"])
            self.assertEqual(validation["checks"]["el19a_benchmark"], "POSITIVE_BENCHMARK_VERIFIED_PRECISION_OPEN")
            self.assertEqual(validation["checks"]["el91a_typo_resolved_to"], "EL19A")
            self.assertEqual(validation["checks"]["xml_audit_error_count"], 0)
            for name in (
                "EL19A_SH7058_tunable_v23.preview.xml", "promotion_delta.tsv",
                "promotion_ledger.tsv", "rejection_quarantine_ledger.tsv",
                "fingerprint_match_report.tsv", "ncfc_coverage_report.json",
                "consumer_object_crosswalk.tsv",
                "EL19A_tool_calibration_report.json", "build_manifest.json",
                "validation_report.json", "WO90358_COMPLETION_REPORT.md",
            ):
                self.assertTrue((out_dir / name).is_file(), name)
            fp_lines = (out_dir / "fingerprint_match_report.tsv").read_text(encoding="utf-8").splitlines()
            self.assertGreater(len(fp_lines), 700)
            ncfc_cov = json.loads((out_dir / "ncfc_coverage_report.json").read_text(encoding="utf-8"))
            self.assertEqual(ncfc_cov["status"], "OK")
            self.assertFalse(ncfc_cov["is_target_proof"])
            self.assertFalse(ncfc_cov["semantic_equivalence_asserted"])
            xml = (out_dir / "EL19A_SH7058_tunable_v23.preview.xml").read_text(encoding="utf-8")
            self.assertIn('storageaddress="0x10AA4"', xml)
            for addr in ("0x87C6", "0x8811", "0x88CE"):
                self.assertIn(f'storageaddress="{addr}"', xml)
            for addr in ("0x09B2E", "0x09C2E", "0x09DAE"):
                self.assertIn(f'scaling="Raw_UBYTE" storageaddress="{addr}"', xml)
            self.assertIn("x-64 IGNITION DEGREE SCALING FLAG", xml)
            self.assertIn("FFFF15C8+2*ch", xml)
            self.assertNotIn("Axis_RPM_x400_P", xml)
            self.assertNotIn("Axis_RPM_x200_plus3200_Static", xml)
            self.assertNotIn("M4R-QUARANTINED", xml)
            self.assertIn("System//Verified Non-Tunable Constants", xml)
            self.assertIn("System//Static or Constant Data (Tunability Unproven)", xml)
            self.assertIn('category="Unknown"', xml)
            self.assertIn("OBD PID 0x10 MAF Reporting Scale Multiplier", xml)
            delta = (out_dir / "promotion_delta.tsv").read_text(encoding="utf-8")
            self.assertIn("0x10AA4", delta)
            self.assertIn("FFFF15C8+2*ch", delta)
            el19a = json.loads((out_dir / "EL19A_tool_calibration_report.json").read_text(encoding="utf-8"))
            self.assertEqual(el19a["status"], "POSITIVE_BENCHMARK_VERIFIED_PRECISION_OPEN")
            self.assertEqual(el19a["positive_reference_count"], 59)
            self.assertFalse(el19a["em43a_substituted"])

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
