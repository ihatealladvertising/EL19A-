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
            # WO90366 adds missing target-local root 0x10AA4 only.
            self.assertEqual(rep["added_root_addresses"], ["0X10AA4"])
            self.assertEqual(rep["removed_root_addresses"], [])
            self.assertEqual(len(rep["description_diffs"]), 13)
            self.assertEqual(rep["quarantine_leaks"], [])
            self.assertEqual(rep["v22_baseline"]["sha256"], preview.PINNED_V22_XML_SHA256)

    def test_ignition_raw_quarantine_and_10aa4_geometry(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "run"
            # normalizer dir intentionally absent: builder must emit explicit unavailable marker
            man = preview.build_v23_staging_preview(out_dir=out, normalizer_dir=Path(tmp) / "missing_norm")
            self.assertEqual(man["added_tables"][0]["storageaddress"], "0X10AA4")
            self.assertEqual(man["quarantine_ledger_status"], "UNAVAILABLE_NORMALIZER_BASELINE_MISSING")
            xml = (out / "EL19A_SH7058_tunable_v23.preview.xml").read_text(encoding="utf-8")
            import xml.etree.ElementTree as ET
            root = ET.fromstring(xml)
            rom_el = root.find("./rom")
            for addr in ("0x09B2E", "0x09C2E", "0x09DAE"):
                tbl = [t for t in rom_el.findall('./table') if (t.attrib.get('storageaddress') or '').upper() == addr.upper()][0]
                self.assertEqual(tbl.attrib.get("scaling"), "Raw_UBYTE")
                sc = tbl.find("./scaling")
                self.assertEqual(sc.attrib.get("name"), "Raw_UBYTE")
                self.assertEqual(sc.attrib.get("expression"), "x")
                self.assertEqual(sc.attrib.get("to_byte"), "x")
                self.assertIn("raw", (sc.attrib.get("units") or "").lower())
                self.assertNotIn("x-64", (sc.attrib.get("expression") or ""))
            t10 = [t for t in rom_el.findall('./table') if (t.attrib.get('storageaddress') or '').upper() == '0X10AA4'][0]
            self.assertEqual(t10.attrib.get("storagetype"), "uint16")
            self.assertEqual(t10.attrib.get("endian"), "big")
            self.assertEqual(t10.attrib.get("sizey"), "16")
            self.assertIsNone(t10.attrib.get("sizex"))
            rep = audit.audit_preview(preview_dir=out)
            self.assertEqual(rep["failures"], [])
            self.assertEqual(rep["quarantine_ledger_status"], "UNAVAILABLE_NORMALIZER_BASELINE_MISSING")


if __name__ == "__main__":
    unittest.main()
