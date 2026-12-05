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



class InlineScalingValidationTests(unittest.TestCase):
    def _nested_scale_xml(self):
        return """<?xml version="1.0" encoding="UTF-8"?>
<roms>
  <rom>
    <romid><ecuid>EL19A</ecuid></romid>
    <table name="RPM Test Map" type="2D" scaling="Raw_UBYTE"
           storageaddress="0x08000" storagetype="uint8" endian="big" sizey="2">
      <scaling name="Raw_UBYTE" units="raw" expression="x" to_byte="x"
               format="0" fineincrement="1" coarseincrement="5"
               storagetype="uint8" endian="big" />
      <table name="Engine Speed (RPM)" type="Y Axis" scaling="Axis_RPM_x50"
             storageaddress="0x08020" storagetype="uint8" endian="big" sizey="2">
        <scaling name="Axis_RPM_x50" units="RPM" expression="x*50" to_byte="x/50"
                 format="0" fineincrement="50" coarseincrement="200"
                 storagetype="uint8" endian="big" />
      </table>
    </table>
  </rom>
</roms>
"""

    def test_strict_inline_scaling_accepts_table_and_rpm_axis_scales(self):
        report = rxml.validate_romraider_xml(
            self._nested_scale_xml(),
            rom_size=1048576,
            require_complete_axes=True,
            require_inline_scaling=True,
        )
        self.assertTrue(report["valid"], report["errors"])

    def test_strict_inline_scaling_rejects_root_only_definitions(self):
        xml_text = self._nested_scale_xml()
        xml_text = xml_text.replace(
            '      <scaling name="Raw_UBYTE" units="raw" expression="x" to_byte="x"\n'
            '               format="0" fineincrement="1" coarseincrement="5"\n'
            '               storagetype="uint8" endian="big" />\n',
            '',
        )
        xml_text = xml_text.replace(
            '        <scaling name="Axis_RPM_x50" units="RPM" expression="x*50" to_byte="x/50"\n'
            '                 format="0" fineincrement="50" coarseincrement="200"\n'
            '                 storagetype="uint8" endian="big" />\n',
            '',
        )
        xml_text = xml_text.replace(
            '    <romid><ecuid>EL19A</ecuid></romid>\n',
            '    <romid><ecuid>EL19A</ecuid></romid>\n'
            '    <scaling name="Raw_UBYTE" units="raw" expression="x" to_byte="x" '
            'format="0" fineincrement="1" coarseincrement="5" storagetype="uint8" endian="big" />\n'
            '    <scaling name="Axis_RPM_x50" units="RPM" expression="x*50" to_byte="x/50" '
            'format="0" fineincrement="50" coarseincrement="200" storagetype="uint8" endian="big" />\n',
        )
        report = rxml.validate_romraider_xml(xml_text, require_inline_scaling=True)
        codes = [item["code"] for item in report["errors"]]
        self.assertIn("root_level_scalings_not_supported", codes)
        self.assertEqual(codes.count("missing_inline_scaling"), 2)

    def test_strict_inline_scaling_rejects_mismatched_and_duplicate_children(self):
        wrong = self._nested_scale_xml().replace(
            '<scaling name="Axis_RPM_x50"',
            '<scaling name="RPM_x25"',
        )
        wrong_report = rxml.validate_romraider_xml(wrong, require_inline_scaling=True)
        self.assertIn(
            "inline_scaling_name_mismatch",
            [item["code"] for item in wrong_report["errors"]],
        )

        duplicate = self._nested_scale_xml().replace(
            '      </table>\n    </table>',
            '        <scaling name="Axis_RPM_x50" units="RPM" expression="x*50" '
            'to_byte="x/50" format="0" fineincrement="50" coarseincrement="200" '
            'storagetype="uint8" endian="big" />\n      </table>\n    </table>',
        )
        duplicate_report = rxml.validate_romraider_xml(duplicate, require_inline_scaling=True)
        self.assertIn(
            "duplicate_inline_scaling",
            [item["code"] for item in duplicate_report["errors"]],
        )

    def test_tunable_v2_has_inline_scales_and_all_existing_rpm_axes(self):
        v2_path = REPO_ROOT / "CALIBRATIONS" / "EL19A_SH7058_tunable_v2.xml"
        self.assertTrue(v2_path.is_file(), "tunable v2 must be present alongside this regression")
        xml_text = v2_path.read_text(encoding="utf-8")
        root = ET.fromstring(xml_text)
        rom = root.find("./rom")
        self.assertIsNotNone(rom)
        self.assertEqual(rom.findall("./scaling"), [])
        tables = rom.findall("./table")
        self.assertEqual(len(tables), 313)
        axis_tables = [axis for table in tables for axis in table.findall("./table")]
        self.assertEqual(len(axis_tables), 336)

        report = rxml.validate_romraider_xml(
            xml_text,
            rom_size=1048576,
            require_complete_axes=True,
            require_inline_scaling=True,
        )
        self.assertTrue(report["valid"], report["errors"])
        # The ordinary workbench XML audit (without strict mode) must also accept
        # inline definitions, because it is the established read-only validation path.
        legacy_audit = rxml.validate_romraider_xml(
            xml_text,
            rom_size=1048576,
            require_complete_axes=True,
        )
        self.assertTrue(legacy_audit["valid"], legacy_audit["errors"])

        rpm_scalings = {"Axis_RPM_x50", "Axis_RPM_x12p5", "Axis_RPM_x3p125"}
        rpm_axes = [axis for axis in axis_tables if axis.attrib.get("scaling") in rpm_scalings]
        self.assertEqual(len(rpm_axes), 13)
        for axis in rpm_axes:
            inline = axis.findall("./scaling")
            self.assertEqual(len(inline), 1)
            self.assertEqual(inline[0].attrib.get("name"), axis.attrib.get("scaling"))
            self.assertEqual(inline[0].attrib.get("units"), "RPM")
        factors = {}
        for axis in rpm_axes:
            factors[axis.attrib["scaling"]] = factors.get(axis.attrib["scaling"], 0) + 1
        self.assertEqual(
            factors,
            {"Axis_RPM_x50": 10, "Axis_RPM_x12p5": 2, "Axis_RPM_x3p125": 1},
        )

if __name__ == "__main__":
    unittest.main()