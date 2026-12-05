#!/usr/bin/env python3
"""Synthetic tests for the WO70103 evidence-gated 1D XML preview.

Proves that a one-dimensional candidate is emitted only when every required
target-side check (address, storage_type, count, extent, axis_lookup_convention,
reader_mechanics, consumer) is PROVEN, that donor/structural evidence can never
override a missing target reader/consumer proof, that a 1D array is emitted as a
RomRaider 2D table with a single Static Y Axis (never type 1D), and that the
released EL19A 1.2 XML is never mutated. Stdlib only; zero real ROMs.
"""

import hashlib
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import romraider_xml_export as rxml  # noqa: E402


def _proven_gate(*, address="0x10F8A", dim1=32, dim2=1, etype="uint16", count=32,
                 is_scalar=False, axis_kind="explicit_axis"):
    checks = {
        "address": {"status": "PROVEN"},
        "storage_type": {"status": "PROVEN"},
        "count": {"status": "PROVEN"},
        "extent": {"status": "PROVEN"},
        "axis_lookup_convention": {
            "status": "PROVEN",
            "axis_model": {"kind": axis_kind, "point_count": count, "strictly_increasing": True,
                           "reconciliation_status": "PROVEN",
                           "points": list(range(count)) if axis_kind == "explicit_axis" else None,
                           "start": 0, "step": 1},
            "interpolation": {"method": "fixed_point"},
        },
        "reader_mechanics": {"status": "PROVEN"},
        "consumer": {"status": "PROVEN"},
    }
    return {
        "address": int(address, 16),
        "address_hex": address,
        "geometry": f"{dim1}x{dim2}",
        "helper_kinds": "2D_AXIS",
        "evidence_dimensions": {
            "one_d_gate_input": {
                "is_one_dimensional": True,
                "is_scalar": is_scalar,
                "element_type": etype,
                "dim1": dim1,
                "dim2": dim2,
                "count": count,
                "checks": checks,
            }
        },
        "integrated_confidence": {"hold_status": "PREVIEW_ELIGIBLE_1D", "preview_eligible_1d": True},
        "is_target_proof": False,
    }


def _report(records, baseline=None):
    return {
        "target": {"decoded_rom_sha256": "a" * 64},
        "records": records,
        "evidence_integration": {"pinned_baseline": baseline or {}},
    }


class EvidenceGated1DPreviewTests(unittest.TestCase):
    def test_1d_array_emitted_as_2d_with_static_y_axis(self):
        result = rxml.generate_evidence_gated_1d_preview(_report([_proven_gate()]))
        self.assertEqual(len(result["emitted"]), 1)
        self.assertEqual(result["emitted"][0]["table_type"], "2D")
        root = ET.fromstring(result["xml_text"])
        tbl = root.find(".//table[@storageaddress='0x10F8A']")
        self.assertIsNotNone(tbl)
        self.assertEqual(tbl.get("type"), "2D")
        self.assertEqual(tbl.get("sizey"), "32")
        ax = tbl.find("table[@type='Static Y Axis']")
        self.assertIsNotNone(ax)
        self.assertEqual(len(ax.findall("data")), 32)
        self.assertTrue(result["validation"]["valid"])

    def test_scalar_emitted_as_1d(self):
        gate = _proven_gate(address="0x082E0", dim1=1, dim2=1, etype="uint8", count=1, is_scalar=True)
        result = rxml.generate_evidence_gated_1d_preview(_report([gate]))
        self.assertEqual(result["emitted"][0]["table_type"], "1D")
        root = ET.fromstring(result["xml_text"])
        tbl = root.find(".//table[@storageaddress='0x082E0']")
        self.assertEqual(tbl.get("type"), "1D")

    def test_missing_reader_and_consumer_hold_candidate(self):
        gate = _proven_gate()
        gate["evidence_dimensions"]["one_d_gate_input"]["checks"]["reader_mechanics"] = {"status": "PARTIAL"}
        gate["evidence_dimensions"]["one_d_gate_input"]["checks"]["consumer"] = {"status": "UNAVAILABLE"}
        gate["integrated_confidence"] = {"hold_status": "HOLD_MISSING_READER_MECHANICS", "preview_eligible_1d": False}
        result = rxml.generate_evidence_gated_1d_preview(_report([gate]))
        self.assertEqual(result["emitted"], [])
        self.assertEqual(len(result["held"]), 1)
        self.assertIn("reader_mechanics", result["held"][0]["failed_checks"])
        self.assertIn("consumer", result["held"][0]["failed_checks"])

    def test_donor_identity_field_cannot_override_missing_target_proof(self):
        # A record that carries a PROVEN donor identity but no target reader/consumer
        # proof must still be held; donor semantics are never promoted.
        gate = _proven_gate()
        gate["evidence_dimensions"]["exact_donor_identity"] = {
            "status": "PROVEN", "is_target_proof": False,
            "donor_identities": [{"donor_family": "V6", "donor_symbol": "mLNKRAT"}],
        }
        gate["evidence_dimensions"]["one_d_gate_input"]["checks"]["consumer"] = {"status": "UNAVAILABLE"}
        gate["integrated_confidence"] = {"hold_status": "HOLD_MISSING_CONSUMER", "preview_eligible_1d": False}
        result = rxml.generate_evidence_gated_1d_preview(_report([gate]))
        self.assertEqual(result["emitted"], [])
        self.assertEqual(result["held"][0]["address_hex"], "0x10F8A")
        # raw naming only, no donor symbol in output
        self.assertNotIn("mLNKRAT", result["xml_text"])

    def test_write_bundle_leaves_released_xml_byte_identical(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            released = base / "EL19A_1.2.xml"
            released.write_bytes(b"<roms><!-- released baseline --></roms>\n")
            manifest = base / "EL19A_1.2_manifest.md"
            manifest.write_bytes(b"# released manifest\n")
            before_xml = hashlib.sha256(released.read_bytes()).hexdigest()
            before_man = hashlib.sha256(manifest.read_bytes()).hexdigest()

            result = rxml.generate_evidence_gated_1d_preview(_report([_proven_gate()]))
            out = base / "preview"
            paths = rxml.write_evidence_gated_1d_bundle(result, out_dir=out)

            self.assertEqual(hashlib.sha256(released.read_bytes()).hexdigest(), before_xml)
            self.assertEqual(hashlib.sha256(manifest.read_bytes()).hexdigest(), before_man)
            for key in ("xml", "manifest", "validation", "coverage_audit", "held", "report"):
                self.assertTrue(Path(paths[key]).is_file(), key)
            # preview xml is deterministic
            again = rxml.generate_evidence_gated_1d_preview(_report([_proven_gate()]))
            self.assertEqual(again["xml_text"], result["xml_text"])


if __name__ == "__main__":
    unittest.main()