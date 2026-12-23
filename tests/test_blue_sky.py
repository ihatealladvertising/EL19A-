from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from lib.romtool.blue_sky import (
    BLUE_SKY_CATEGORY,
    EM43A_UPREV_PAGE_BASE,
    EM43A_UPREV_TARGET_ROM_SHA256,
    append_raw_definition_backdrop,
    build_em43a_uprev_calibration_anchors,
    build_blue_sky_calibration_trace,
    build_blue_sky_hypothesis_report,
    generate_blue_sky_xml,
    write_blue_sky_bundle,
)
from lib.romtool.nissan_kb import _normalize_curve_16
from tools.romraider_xml_export import RAW_SCALINGS, validate_romraider_xml
from tools.uprev_live_sci_port import EM43A_BUILTIN_SLOT_SPECS


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class BlueSkyHypothesisTests(unittest.TestCase):
    def test_full_definition_raw_backdrop_adds_missing_scalars_without_semantic_transfer(self):
        rom = bytes([0xFF]) * 0x4000
        blue_xml = """<?xml version="1.0" encoding="UTF-8"?>
<roms><rom><romid><ecuid>TEST</ecuid></romid></rom></roms>"""
        full_xml = """<?xml version="1.0" encoding="UTF-8"?>
<roms><rom><romid><ecuid>TEST</ecuid></romid>
<table name="RAW_0x01010_1D_scalar_bitmask_uint16" category="Raw Discovered Scalars"
 type="1D" scaling="Raw_UWORD" storageaddress="0x01010" storagetype="uint16"
 endian="big" sizex="1" sizey="1">
 <scaling name="Raw_UWORD" units="raw" expression="x" to_byte="x" format="0"
 fineincrement="1" coarseincrement="5" storagetype="uint16" endian="big"/>
</table></rom></roms>"""
        merged, validation, additions = append_raw_definition_backdrop(blue_xml, full_xml, rom)
        root = ET.fromstring(merged)
        tables = root.findall("./rom/table")
        self.assertTrue(validation["valid"], validation["errors"])
        self.assertEqual(len(additions), 1)
        self.assertEqual(additions[0]["storageaddress"], "0X01010")
        self.assertFalse(additions[0]["source_semantics_copied"])
        self.assertTrue(additions[0]["raw_identity_scaling"])
        self.assertEqual(len(tables), 1)
        table = tables[0]
        self.assertEqual(table.attrib["category"], BLUE_SKY_CATEGORY)
        self.assertTrue(table.attrib["name"].startswith("BSKY 0X01010 supplemental raw scalar"))
        self.assertNotIn("scalar_bitmask", table.attrib["name"])
        self.assertEqual(table.attrib["scaling"], "Raw_UWORD")
        inline = table.find("./scaling")
        self.assertEqual(inline.attrib["expression"], "x")
        self.assertEqual(inline.attrib["units"], "raw")

    def test_full_definition_raw_backdrop_skips_addresses_already_represented(self):
        rom = bytes([0xFF]) * 0x4000
        blue_xml = """<?xml version="1.0" encoding="UTF-8"?>
<roms><rom><romid><ecuid>TEST</ecuid></romid>
<table name="BSKY_EXISTING" category="BLUE-SKY EXPERIMENTAL // NOT FOR ECU TUNING"
 type="1D" scaling="Raw_UWORD" storageaddress="0x01010" storagetype="uint16"
 endian="big" sizex="1" sizey="1">
 <scaling name="Raw_UWORD" units="raw" expression="x" to_byte="x" format="0"
 fineincrement="1" coarseincrement="5" storagetype="uint16" endian="big"/>
</table></rom></roms>"""
        full_xml = """<?xml version="1.0" encoding="UTF-8"?>
<roms><rom><romid><ecuid>TEST</ecuid></romid>
<table name="RAW_0x01010_1D_scalar_uint16" category="Raw Discovered Scalars"
 type="1D" scaling="Raw_UWORD" storageaddress="0x01010" storagetype="uint16"
 endian="big" sizex="1" sizey="1">
 <scaling name="Raw_UWORD" units="raw" expression="x" to_byte="x" format="0"
 fineincrement="1" coarseincrement="5" storagetype="uint16" endian="big"/>
</table></rom></roms>"""
        merged, validation, additions = append_raw_definition_backdrop(blue_xml, full_xml, rom)
        self.assertTrue(validation["valid"], validation["errors"])
        self.assertEqual(additions, [])
        self.assertEqual(merged.count('storageaddress="0x01010"'), 1)

    def _fixture(self):
        rom = bytearray([0xFF] * 0x4000)
        table = bytes([12, 24, 36, 48, 60, 72, 84, 96, 108, 120, 132, 144])
        rom[0x1000:0x100C] = table
        rom[0x2000:0x2003] = bytes([10, 20, 30])
        rom[0x2100:0x2104] = bytes([1, 2, 3, 4])
        rom[0x2200:0x2203] = bytes([10, 20, 31])
        payload_sha = sha(table)
        axis_sha = sha(bytes([10, 20, 30]))
        donor_a = {
            "source_id": "donor_a",
            "source_rom_sha256": "a" * 64,
            "fid": "DONORA",
            "processor_profile": "SH7058",
            "authority": "paired_donor",
            "excluded_juke": False,
            "aspiration_class": "na",
            "name": "Fuel Curve Alpha",
            "category": "Fuel",
            "element_type": "uint8",
            "dim1": 3,
            "dim2": 4,
            "payload_sha256": payload_sha,
            "scaling": {"name": "Donor_Physical", "units": "g/s", "expression": "x*2"},
        }
        donor_b = dict(donor_a, source_id="donor_b", source_rom_sha256="b" * 64, name="Fuel Curve Beta")
        low_payload = bytes([0, 0, 0, 0])
        rom[0x1100:0x1104] = low_payload
        low_donor = {
            "source_id": "donor_c",
            "source_rom_sha256": "c" * 64,
            "fid": "DONORC",
            "processor_profile": "SH7058",
            "authority": "paired_donor",
            "excluded_juke": False,
            "aspiration_class": "na",
            "name": "Flat Low-Variation Map",
            "category": "Fuel",
            "element_type": "uint8",
            "dim1": 4,
            "dim2": 1,
            "payload_sha256": sha(low_payload),
            "scaling": {"name": "Donor_Percent", "units": "%", "expression": "x*0.5"},
        }
        kb = {
            "version": "test",
            "deterministic_id": "test-kb",
            "tables": [donor_a, donor_b, low_donor],
            "exemplar_source_profiles": [
                {"source_id": "donor_a", "processor_profile": "SH7058"},
                {"source_id": "donor_b", "processor_profile": "SH7058"},
                {"source_id": "donor_c", "processor_profile": "SH7058"},
            ],
            "axis_vectors": {
                f"{axis_sha}:uint8:3": {
                    "key": f"{axis_sha}:uint8:3",
                    "name": "Candidate Engine Speed Axis",
                    "scaling": {"name": "Donor_RPM", "units": "RPM", "expression": "x*50"},
                    "sources": ["donor_a"],
                    "distinct_rom_count": 1,
                    "consensus": False,
                    "conflict": False,
                    "fi_only": False,
                }
            },
        }
        candidate = {
            "candidate_id": "candidate:0x01000",
            "base": 0x1000,
            "base_hex": "0x01000",
            "address_space": "rom_ea",
            "call_pcs": [0x100, 0x200],
            "geometry_conflict": True,
            "axis1_conflict": True,
            "axis2_conflict": False,
            "geometry_variants": [
                {"helper_kind": "3D_U8", "element_type": "uint8", "dim1": 3, "dim2": 4,
                 "byte_length": 12, "end_exclusive": 0x100C, "in_bounds": True},
                {"helper_kind": "3D_U8", "element_type": "uint8", "dim1": 2, "dim2": 6,
                 "byte_length": 12, "end_exclusive": 0x100C, "in_bounds": True},
            ],
        }
        low_candidate = {
            "candidate_id": "candidate:0x01100",
            "base": 0x1100,
            "base_hex": "0x01100",
            "address_space": "rom_ea",
            "call_pcs": [0x300],
            "geometry_conflict": False,
            "axis1_conflict": False,
            "axis2_conflict": False,
            "geometry_variants": [
                {"helper_kind": "2D_U8", "element_type": "uint8", "dim1": 4, "dim2": 1,
                 "byte_length": 4, "end_exclusive": 0x1104, "in_bounds": True},
            ],
        }
        invalid_candidate = {
            "candidate_id": "candidate:0x3FFC",
            "base": 0x3FFC,
            "base_hex": "0x03FFC",
            "address_space": "rom_ea",
            "call_pcs": [0x400],
            "geometry_conflict": False,
            "axis1_conflict": False,
            "axis2_conflict": False,
            "geometry_variants": [
                {"helper_kind": "2D_U16", "element_type": "uint16", "dim1": 4, "dim2": 1,
                 "byte_length": 8, "end_exclusive": 0x4004, "in_bounds": False},
            ],
        }
        obs = [
            {
                "base": 0x1000, "call_pc": 0x100, "call_id": "call-a", "cfg_function_start": 0x500,
                "helper_kind": "3D_U8", "element_type": "uint8", "dim1": 3, "dim2": 4,
                "axis1": 0x2000, "axis2": 0x2100, "axis1_type": "uint8", "axis2_type": "uint8",
                "table_span": {"byte_length": 12, "end_exclusive": 0x100C, "in_bounds": True,
                               "sha256": payload_sha, "distinct_byte_values": 12},
                "axis1_span": {"count": 3, "in_bounds": True},
                "axis2_span": {"count": 4, "in_bounds": True},
            },
            {
                "base": 0x1000, "call_pc": 0x200, "call_id": "call-b", "cfg_function_start": 0x500,
                "helper_kind": "3D_U8", "element_type": "uint8", "dim1": 2, "dim2": 6,
                "axis1": 0x2200, "axis2": 0x2100, "axis1_type": "uint8", "axis2_type": "uint8",
                "table_span": {"byte_length": 12, "end_exclusive": 0x100C, "in_bounds": True,
                               "sha256": payload_sha, "distinct_byte_values": 12},
                "axis1_span": {"count": 2, "in_bounds": True},
                "axis2_span": {"count": 6, "in_bounds": True},
            },
            {
                "base": 0x1100, "call_pc": 0x300, "call_id": "call-low", "cfg_function_start": 0x700,
                "helper_kind": "2D_U8", "element_type": "uint8", "dim1": 4, "dim2": 1,
                "table_span": {"byte_length": 4, "end_exclusive": 0x1104, "in_bounds": True,
                               "sha256": sha(low_payload), "distinct_byte_values": 1},
            },
        ]
        catalogue = {
            "manifest": {"input": {"decoded_rom_sha256": sha(bytes(rom)), "decoded_rom_size_bytes": len(rom)}},
            "target_identity": {"fid_cpu": "SH705822N"},
            "candidates": [candidate, low_candidate, invalid_candidate],
            "observations": obs,
        }
        matches = {
            "target_aspiration": "na",
            "target_verified_semantics": {},
            "sh7058_consensus": {},
            "provisional_leads": {
                "0X01000": {
                    "name": "Full Mode Single-Answer Label",
                    "basis": "kb_single_donor_exact_payload",
                    "scaling": {"name": "Donor_Physical", "units": "g/s", "expression": "x*2"},
                }
            },
            "template_library_match_report": {"table_matches": [], "axis_matches": []},
        }
        return bytes(rom), kb, catalogue, matches

    def test_preserves_conflicting_geometry_and_donor_name_alternatives(self):
        rom, kb, catalogue, matches = self._fixture()
        report = build_blue_sky_hypothesis_report(catalogue, kb, rom, matches)
        target = next(row for row in report["candidates"] if row["address_hex"] == "0x01000")
        self.assertEqual(len(target["geometry_hypotheses"]), 2)
        first = target["geometry_hypotheses"][0]
        names = {row["name"] for row in first["table_name_hypotheses"]}
        self.assertIn("Fuel Curve Alpha", names)
        self.assertIn("Fuel Curve Beta", names)
        self.assertIn("Full Mode Single-Answer Label", names)
        self.assertGreaterEqual(len(first["exact_payload_matches"]), 2)
        self.assertTrue(all(row["scaling_transfer_applied"] is False for row in first["exact_payload_matches"]))
        self.assertTrue(all(row["semantic_equivalence_asserted"] is False for row in first["exact_payload_matches"]))

    def test_exemplar_lookup_is_case_insensitive_and_ids_are_stable(self):
        rom, kb, catalogue, matches = self._fixture()
        exemplar = {
            "candidates": {
                "0x01000": {
                    "name_lead": "Function Role Alternative",
                    "name_conflict": False,
                    "basis": "exact_signature",
                    "function_matches": [{
                        "match_method": "exact_signature",
                        "geometry_status": "exact_slot_geometry",
                        "source_definitions": [{
                            "name": "Function Role Alternative",
                            "category": "Control",
                            "scaling_spec": {"name": "Donor_Physical", "units": "g/s"},
                            "source": {"source_rom_sha256": "d" * 64},
                        }],
                    }],
                }
            }
        }
        report_a = build_blue_sky_hypothesis_report(
            catalogue, kb, rom, matches, exemplar_matches=exemplar
        )
        report_b = build_blue_sky_hypothesis_report(
            catalogue, kb, rom, matches, exemplar_matches=exemplar
        )
        target_a = next(row for row in report_a["candidates"] if row["address_hex"] == "0x01000")
        target_b = next(row for row in report_b["candidates"] if row["address_hex"] == "0x01000")
        names_a = target_a["geometry_hypotheses"][0]["table_name_hypotheses"]
        names_b = target_b["geometry_hypotheses"][0]["table_name_hypotheses"]
        self.assertIn("Function Role Alternative", {row["name"] for row in names_a})
        ids_a = {row["hypothesis_id"] for row in names_a}
        ids_b = {row["hypothesis_id"] for row in names_b}
        self.assertEqual(ids_a, ids_b)
        self.assertTrue(all(row["is_target_proof"] is False for row in names_a))
        self.assertTrue(all(row["pattern_id"] for row in names_a))

    def test_near_geometry_function_role_is_retained_as_weak_hypothesis(self):
        rom, kb, catalogue, matches = self._fixture()
        features = [
            ["3d_u8", "uint8", "uint8", "uint8"],
            ["3d_u8", "uint8", "uint8", "uint8"],
        ]
        signature = hashlib.sha256(
            json.dumps(features, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
        ).hexdigest()
        kb["exemplar_functions"] = [{
            "source_id": "donor_function",
            "rom_sha256": "d" * 64,
            "processor_profile": "SH7058",
            "aspiration_class": "na",
            "function_start": 0x900,
            "signature_sha256": signature,
            "slots": [
                {
                    "slot": 0,
                    "feature": features[0],
                    "base": 0x3100,
                    "dim1": 5,
                    "dim2": 4,
                    "element_type": "uint8",
                    "axis1_type": "uint8",
                    "axis2_type": "uint8",
                    "definition": {
                        "authority": "paired_donor",
                        "name": "Near Geometry Function Map",
                        "symbol": "",
                        "category": "Fuel",
                        "aspiration_class": "na",
                        "scaling": {"name": "Donor_Physical", "units": "g/s", "expression": "x*2"},
                        "axes": [],
                    },
                },
                {
                    "slot": 1,
                    "feature": features[1],
                    "base": 0x3200,
                    "dim1": 2,
                    "dim2": 6,
                    "element_type": "uint8",
                    "axis1_type": "uint8",
                    "axis2_type": "uint8",
                },
            ],
        }]
        report = build_blue_sky_hypothesis_report(catalogue, kb, rom, matches)
        target = next(row for row in report["candidates"] if row["address_hex"] == "0x01000")
        first_geometry = target["geometry_hypotheses"][0]
        near_hits = [
            row for row in first_geometry["function_role_hypotheses"]
            if row["name"] == "Near Geometry Function Map"
        ]
        self.assertTrue(near_hits)
        self.assertTrue(near_hits[0]["geometry_status"].startswith("near_geometry:"))
        self.assertIn("dimension_mismatch", near_hits[0]["geometry_differences"])
        self.assertFalse(near_hits[0]["scaling_transfer_applied"])
        self.assertFalse(near_hits[0]["axis_transfer_applied"])
        self.assertFalse(near_hits[0]["is_target_proof"])
        label = next(
            row for row in first_geometry["table_name_hypotheses"]
            if row.get("name") == "Near Geometry Function Map"
        )
        self.assertEqual(label["evidence_tier"], "function_role_near_geometry")
        self.assertFalse(label["scaling_transfer_applied"])
        self.assertFalse(label["is_target_proof"])

    def test_target_verified_source_authority_is_not_promoted_as_blue_sky_proof(self):
        rom, kb, catalogue, matches = self._fixture()
        matches["target_verified_semantics"] = {
            "0X01000": {
                "name": "Known Target Function",
                "category": "Control",
                "basis": "pinned_target_trace",
            }
        }
        report = build_blue_sky_hypothesis_report(catalogue, kb, rom, matches)
        target = next(row for row in report["candidates"] if row["address_hex"] == "0x01000")
        rows = target["geometry_hypotheses"][0]["table_name_hypotheses"]
        target_row = next(row for row in rows if row["name"] == "Known Target Function")
        self.assertEqual(target_row["source_authority"], "target_pinned")
        self.assertTrue(target_row["source_claimed_target_verified"])
        self.assertFalse(target_row["is_target_proof"])
        self.assertFalse(target_row["semantic_equivalence_asserted"])

    def test_low_variation_exact_payload_is_kept_but_not_promoted_as_xml_name(self):
        rom, kb, catalogue, matches = self._fixture()
        report = build_blue_sky_hypothesis_report(catalogue, kb, rom, matches)
        target = next(row for row in report["candidates"] if row["address_hex"] == "0x01100")
        geom = target["geometry_hypotheses"][0]
        self.assertEqual(geom["distinct_byte_values"], 1)
        self.assertEqual(geom["exact_payload_matches"][0]["evidence_tier"],
                         "low_variation_exact_payload_requires_independent_corroboration")
        xml_text, emitted = generate_blue_sky_xml(
            report, rom_bytes=rom, metadata={"fid": "TEST", "fid_cpu": "SH7058"},
            include_scalars=False,
        )
        low_rows = [row for row in emitted if row["address_hex"] == "0x01100"]
        self.assertTrue(low_rows)
        self.assertTrue(all("Flat Low-Variation Map" not in row["proposed_name"] for row in low_rows))
        self.assertIn("NOT FOR ECU TUNING", xml_text)

    def test_axis_vector_is_retained_without_relaxing_table_family_gate(self):
        rom, kb, catalogue, matches = self._fixture()
        report = build_blue_sky_hypothesis_report(catalogue, kb, rom, matches)
        target = next(row for row in report["candidates"] if row["address_hex"] == "0x01000")
        axes = target["geometry_hypotheses"][0]["axes"]
        self.assertTrue(any(row["basis"] == "exact_axis_vector_only_table_family_unproven" for row in axes))
        candidate = next(row for row in axes if row["basis"] == "exact_axis_vector_only_table_family_unproven")
        self.assertFalse(candidate["family_gate_satisfied"])
        self.assertFalse(candidate["scaling_transfer_applied"])

    def test_xml_is_raw_scaled_and_structurally_valid_with_alternative_geometries(self):
        rom, kb, catalogue, matches = self._fixture()
        report = build_blue_sky_hypothesis_report(catalogue, kb, rom, matches)
        xml_text, emitted = generate_blue_sky_xml(
            report, rom_bytes=rom, metadata={"fid": "TEST", "fid_cpu": "SH7058"},
            include_scalars=False,
        )
        root = ET.fromstring(xml_text)
        tables = root.findall("./rom/table")
        target_tables = [row for row in tables if row.attrib.get("storageaddress") == "0x01000"]
        self.assertGreaterEqual(len(target_tables), 2)
        for table in tables:
            self.assertEqual(table.attrib["category"], BLUE_SKY_CATEGORY)
            self.assertEqual(table.attrib["scaling"], RAW_SCALINGS[table.attrib["storagetype"]]["name"])
            for axis in table.findall("./table"):
                self.assertEqual(axis.attrib["scaling"], RAW_SCALINGS[axis.attrib["storagetype"]]["name"])
        validation = validate_romraider_xml(
            xml_text, rom_size=len(rom), rom_bytes=rom,
            require_complete_axes=True, require_inline_scaling=True,
        )
        self.assertTrue(validation["valid"], validation["errors"])
        self.assertFalse(any(row.get("scaling") == "Donor_Physical" for row in emitted))


    def test_auto_define_exposes_blue_sky_as_separate_mode(self):
        import sys
        tools_dir = Path(__file__).resolve().parents[1] / "tools"
        if str(tools_dir) not in sys.path:
            sys.path.insert(0, str(tools_dir))
        from auto_define_rom import auto_define_rom

        with tempfile.TemporaryDirectory() as tmp:
            rom_path = Path(tmp) / "empty_ff.bin"
            rom_path.write_bytes(b"\xFF" * (128 * 1024))
            kb = {
                "schema": "nissan-sh705x-kb-v1",
                "version": "1.5.0",
                "tables": [],
                "axis_vectors": {},
                "exemplar_functions": [],
                "exemplar_source_profiles": [],
            }
            result = auto_define_rom(
                rom_path,
                out_dir=Path(tmp) / "blue_sky",
                kb=kb,
                include_scalars=False,
                flow_mode="bounded",
                mode="blue-sky",
            )
            self.assertEqual(result["mode"], "full")
            self.assertEqual(result["requested_mode"], "blue-sky")
            self.assertEqual(result["output_type"], "exploratory")
            self.assertFalse(result["tuning_allowed"])
            self.assertFalse(result["flash_eligible"])
            self.assertEqual(result["scan_type"], "standard")
            self.assertTrue(result["validation"]["valid"])
            self.assertTrue(Path(result["outputs"]["xml_path"]).is_file())
            self.assertTrue(Path(result["outputs"]["hypotheses_path"]).is_file())
            self.assertTrue(Path(result["outputs"]["manifest_path"]).is_file())
            self.assertTrue(Path(result["outputs"]["feedback_template_path"]).is_file())

    def test_invalid_geometry_is_rejected_and_bundle_is_hash_manifested(self):
        rom, kb, catalogue, matches = self._fixture()
        with tempfile.TemporaryDirectory() as tmp:
            result = write_blue_sky_bundle(
                Path(tmp), "EL19A_blue_sky", catalogue, kb, rom,
                {"fid": "TEST", "fid_cpu": "SH7058"}, matches,
                include_scalars=False,
            )
            self.assertTrue(result["validation"]["valid"], result["validation"]["errors"])
            self.assertTrue(Path(result["xml_path"]).is_file())
            self.assertTrue(Path(result["hypotheses_path"]).is_file())
            self.assertTrue(Path(result["feedback_template_path"]).is_file())
            feedback = json.loads(Path(result["feedback_template_path"]).read_text(encoding="utf-8"))
            self.assertEqual(feedback["schema"], "nissan-sh705x-blue-sky-feedback-v1")
            self.assertGreater(len(feedback["hypothesis_results"]), 0)
            self.assertTrue(all(row["status"] == "not_tested" for row in feedback["hypothesis_results"]))

            report = json.loads(Path(result["hypotheses_path"]).read_text(encoding="utf-8"))
            self.assertGreaterEqual(report["summary"]["rejected_geometry_hypothesis_count"], 1)
            self.assertTrue(report["policy"]["all_table_scalings_raw"])
            self.assertTrue(report["policy"]["all_axis_scalings_raw"])


    def test_exact_payload_duplicate_scan_expands_blue_sky_candidates_without_anchor_inputs(self):
        rom = bytearray([0xFF]) * 0x4000
        payload = bytes((index * 23 + 9) & 0xFF for index in range(64))
        source, relocated = 0x1000, 0x2800
        rom[source:source + len(payload)] = payload
        rom[relocated:relocated + len(payload)] = payload
        payload_sha = hashlib.sha256(payload).hexdigest()
        candidate = {
            "candidate_id": "helper-root-source",
            "base": source,
            "base_hex": f"0x{source:06X}",
            "address": source,
            "address_hex": f"0x{source:06X}",
            "address_space": "file_offset",
            "call_pcs": [0x200],
            "helper_kinds": ["3D_AXIS"],
            "geometry_variants": [{
                "helper_kind": "3D_AXIS",
                "element_type": "uint8",
                "dim1": 8,
                "dim2": 8,
                "byte_length": 64,
                "end_exclusive": source + 64,
                "in_bounds": True,
                "payload_sha256": payload_sha,
                "distinct_byte_values": len(set(payload)),
            }],
            "spans": [{
                "start": source,
                "end_exclusive": source + 64,
                "byte_length": 64,
                "count": 64,
                "element_type": "uint8",
                "sha256": payload_sha,
                "in_bounds": True,
            }],
            "axis_links": [],
            "axis1_variants": [],
            "axis2_variants": [],
        }
        catalogue = {
            "manifest": {"input": {"decoded_rom_sha256": hashlib.sha256(rom).hexdigest()}},
            "target_identity": {"fid_cpu": "SH705822N"},
            "candidates": [candidate],
            "observations": [],
            "axes": [],
            "scalar_candidates": [],
            "direct_reader_candidates": [],
            "direct_reader_observations": [],
        }
        kb = {
            "schema": "nissan-sh705x-kb-v1",
            "version": "1.5.0",
            "tables": [],
            "axis_vectors": {},
            "exemplar_functions": [],
            "exemplar_source_profiles": [],
        }
        with tempfile.TemporaryDirectory() as tmp:
            result = write_blue_sky_bundle(
                Path(tmp), "duplicate_scan", catalogue, kb, bytes(rom),
                {"fid": "TEST", "fid_cpu": "SH705822N"},
                include_scalars=False,
            )
            report = json.loads(Path(result["hypotheses_path"]).read_text(encoding="utf-8"))
            self.assertEqual(report["payload_duplicate_discovery"]["summary"]["exact_payload_duplicate_candidate_count"], 1)
            duplicate = next(
                row for row in report["candidates"]
                if row["candidate_kind"] == "exact_payload_duplicate"
            )
            self.assertEqual(duplicate["address_hex"], f"0x{relocated:06X}")
            self.assertFalse(duplicate["discovery_evidence"]["semantic_equivalence_asserted"])
            self.assertFalse(duplicate["discovery_evidence"]["axis_evidence_transferred"])

            xml_text = Path(result["xml_path"]).read_text(encoding="utf-8")
            xml_rows = ET.fromstring(xml_text).findall("./rom/table")
            addresses = {row.attrib["storageaddress"].upper() for row in xml_rows}
            self.assertIn(f"0X{source:06X}", addresses)
            self.assertIn(f"0X{relocated:06X}", addresses)
            emitted_duplicate = next(
                row for row in report["xml_emitted"]
                if row.get("candidate_kind") == "exact_payload_duplicate"
            )
            self.assertEqual(emitted_duplicate["address_hex"], f"0x{relocated:06X}")
            self.assertTrue(result["validation"]["valid"], result["validation"]["errors"])



    def test_calibration_alias_trace_uses_only_explicit_rom_ea_to_file_offset_delta(self):
        rom = bytes([0xA5]) * 0x4000
        xml_text = """<?xml version="1.0" encoding="UTF-8"?>
<roms><rom><romid><ecuid>TEST</ecuid></romid></rom></roms>"""
        trace = build_blue_sky_calibration_trace(
            anchors=[{
                "anchor_id": "alias-delta-test",
                "address_space": "file_offset",
                "address": "0x02100",
                "byte_length": 16,
                "expected_source_payload_sha256": sha(rom[0x2100:0x2110]),
            }],
            catalogue={"candidates": [], "observations": [], "axes": []},
            hypotheses={"candidates": []},
            emitted=[],
            xml_text=xml_text,
            rom_bytes=rom,
            metadata={"fid": "TEST", "fid_cpu": "SH705822N"},
            context={
                "expected_target_rom_sha256": sha(rom),
                "address_alias_map": {
                    "alias_map_id": "test-map",
                    "aliases": [{
                        "id": "test-rom-ea-window",
                        "backing_space": "ROM_EA",
                        "backing_start": "0x02000",
                        "length": "0x100",
                        "rom_ea_to_file_offset_delta": 0x100,
                        "rom_ea_to_file_offset_delta_explicit": True,
                    }],
                },
            },
        )
        alias_stage = trace["anchors"][0]["stages"][1]
        self.assertEqual(alias_stage["outcome"], "observed")
        match = alias_stage["details"]["matching_backing_ranges"][0]
        self.assertEqual(match["translation_basis"], "explicit_rom_ea_to_file_offset_delta")
        self.assertEqual(match["anchor_space_start"], "0x002100")
        self.assertEqual(match["backing_start"], "0x002000")
        self.assertEqual(alias_stage["details"]["incomparable_alias_ranges"], [])



    def test_calibration_trace_joins_direct_reader_only_with_explicit_file_offset_domain(self):
        rom = bytes([0xA5]) * 0x4000
        xml_text = """<?xml version="1.0" encoding="UTF-8"?>
<roms><rom><romid><ecuid>TEST</ecuid></romid></rom></roms>"""
        trace = build_blue_sky_calibration_trace(
            anchors=[{
                "anchor_id": "direct-reader-domain-test",
                "address_space": "file_offset",
                "address": "0x02100",
                "byte_length": 16,
            }],
            catalogue={
                "candidates": [], "observations": [], "axes": [],
                "direct_reader_candidates": [
                    {
                        "object_base": 0x2100,
                        "address_space": "file_offset",
                        "ram_alias_ids": ["test-alias"],
                    },
                    {
                        "object_base": 0x2100,
                        "address_space": "rom_ea_candidate",
                    },
                ],
                "direct_reader_observations": [
                    {
                        "effective_ea": 0x2104,
                        "element_width_bytes": 2,
                        "address_space": "file_offset",
                        "reader_pc": 0x300,
                        "ram_alias_id": "test-alias",
                    },
                    {
                        "effective_ea": 0x2104,
                        "element_width_bytes": 2,
                        "address_space": "rom_ea_candidate",
                        "reader_pc": 0x304,
                    },
                ],
            },
            hypotheses={"candidates": []},
            emitted=[],
            xml_text=xml_text,
            rom_bytes=rom,
            metadata={"fid": "TEST", "fid_cpu": "SH705822N"},
            context={
                "expected_target_rom_sha256": sha(rom),
                "direct_reader_inventory": {
                    "candidate_count": 2,
                    "observation_count": 2,
                    "file_offset_join_basis": "explicit_ram_alias_translation_only",
                },
            },
        )
        row = trace["anchors"][0]
        direct_stage = next(stage for stage in row["stages"] if stage["stage"] == "direct_reader_inventory")
        self.assertEqual(direct_stage["outcome"], "observed")
        self.assertEqual(direct_stage["details"]["mapped_file_offset_candidate_base_hits"], 1)
        self.assertEqual(direct_stage["details"]["mapped_file_offset_effective_read_hits"], 1)
        self.assertEqual(direct_stage["details"]["unjoined_numeric_coincidences"], 2)
        self.assertTrue(direct_stage["details"]["numeric_address_coincidence_is_not_translation"])



    def test_alias_mapped_reader_candidates_flow_through_blue_sky_without_anchor_seeding(self):
        rom = bytes((index * 13 + 7) & 0xFF for index in range(0x100000))
        reader_candidates = []
        reader_observations = []
        anchors = []

        def add_reader_candidate(
            base, width, offsets, reader_pcs, candidate_id,
            discovery_class="DIRECT_INDEXED_READ", signedness="unsigned",
            unresolved=False,
        ):
            observation_ids = []
            for index, offset in enumerate(offsets):
                obs_id = f"{candidate_id}-obs-{index}"
                observation_ids.append(obs_id)
                effective = None if unresolved else base + offset
                reader_observations.append({
                    "observation_id": obs_id,
                    "object_base": base,
                    "effective_ea": effective,
                    "byte_offset_from_base": None if unresolved else offset,
                    "element_width_bytes": width,
                    "addressing_mode": "register_indirect" if discovery_class == "DIRECT_POINTER_READ" else "indexed",
                    "discovery_class": discovery_class,
                    "reader_pc": reader_pcs[index % len(reader_pcs)],
                    "element_signedness": signedness,
                    "load_extension": "zero_extend" if signedness == "unsigned" else "sign_extend",
                    "address_space": "file_offset",
                    "ram_alias_id": "TEST_RAM_ALIAS",
                    "ram_alias_translation_basis": "explicit_rom_ea_to_file_offset_delta",
                    "is_target_proof": False,
                })
            reader_candidates.append({
                "candidate_id": candidate_id,
                "object_base": base,
                "object_base_hex": f"0x{base:06X}",
                "element_width_bytes": width,
                "address_space": "file_offset",
                "ram_alias_ids": ["TEST_RAM_ALIAS"],
                "discovery_class": discovery_class,
                "reader_sites": reader_pcs,
                "observations": observation_ids,
                "extent_bytes": None,
                "extent_status": "NOT_PROVEN",
                "is_target_proof": False,
            })

        def add_anchor(base, length, label):
            payload = rom[base:base + length]
            anchors.append({
                "label": label,
                "placement_kind": "mirror_page",
                "target_file_offset": base,
                "address_space": "file_offset",
                "byte_length": length,
                "expected_source_payload_sha256": sha(payload),
                "target_payload_sha256": sha(payload),
                "payload_comparison_status": "exact_payload_match",
                "is_target_proof": False,
            })

        add_reader_candidate(0x0C0000, 2, [0, 6, 8, 14], [0x20000, 0x20020], "vector-16b")
        add_reader_candidate(0x0C0010, 2, [0, 2, 8, 10, 12], [0x20040, 0x20060], "vector-14b")
        for base, site in (
            (0x0C0760, 0x20100),
            (0x0C0762, 0x20120),
            (0x0C0764, 0x20140),
            (0x0C0766, 0x20160),
        ):
            add_reader_candidate(
                base, 2, [0, 0], [site], f"scalar-{base:06X}",
                discovery_class="DIRECT_POINTER_READ",
            )
            add_anchor(base, 2, f"expected-{base:06X}")
        add_anchor(0x0C0000, 16, "expected-vector-16b")
        add_anchor(0x0C0010, 14, "expected-vector-14b")

        # The extra control has only three distinct offsets and one instruction site.
        add_reader_candidate(0x0C0440, 2, [0, 2, 4], [0x20200], "extra-control")
        # The indexed seed has no resolved effective address and is not read-confirmed.
        add_reader_candidate(0x0C0768, 1, [0], [0x20220], "unresolved-index", unresolved=True)

        catalogue = {
            "manifest": {"input": {"decoded_rom_sha256": sha(rom)}},
            "target_identity": {"fid_cpu": "SH705822N"},
            "candidates": [{"candidate_id": "helper-throttle", "base": 0x0C0260, "base_hex": "0x0C0260"}],
            "observations": [],
            "axes": [],
            "scalar_candidates": [],
            "direct_reader_candidates": reader_candidates,
            "direct_reader_observations": reader_observations,
        }
        kb = {
            "schema": "nissan-sh705x-kb-v1",
            "version": "test-empty",
            "tables": [],
            "axis_vectors": {},
            "exemplar_functions": [],
            "exemplar_source_profiles": [],
        }
        with tempfile.TemporaryDirectory() as tmp:
            result = write_blue_sky_bundle(
                Path(tmp), "direct_reader_candidate_test", catalogue, kb, rom,
                {"fid": "TEST", "fid_cpu": "SH705822N"},
                calibration_anchors=anchors,
                calibration_context={"expected_target_rom_sha256": sha(rom)},
                direct_reader_candidate_options={
                    "enabled": True,
                    "min_scalar_reader_sites": 1,
                    "min_scalar_observations": 2,
                    "min_vector_reader_sites": 2,
                    "min_vector_distinct_offsets": 4,
                    "max_vector_span_bytes": 256,
                },
                payload_duplicate_options={"enabled": False},
                include_scalars=False,
            )
            report = json.loads(Path(result["hypotheses_path"]).read_text(encoding="utf-8"))
            reader_summary = report["direct_reader_candidate_discovery"]["summary"]
            self.assertEqual(reader_summary["formed_scalar_candidate_count"], 4)
            self.assertEqual(reader_summary["formed_vector_root_count"], 2)
            self.assertEqual(reader_summary["formed_candidate_count"], 4)

            formed = {
                row["address_hex"]: row
                for row in report["candidates"]
                if row.get("candidate_kind") == "direct_reader_candidate"
            }
            self.assertEqual(set(formed), {
                "0x0C0760", "0x0C0762", "0x0C0764", "0x0C0766",
            })
            for row in formed.values():
                self.assertFalse(row["is_target_proof"])
                self.assertFalse(row["semantic_equivalence_asserted"])
                self.assertFalse(row["discovery_evidence"]["complete_object_extent_proven"])
                self.assertEqual(row["discovery_evidence"]["translation_basis"], "explicit_rom_ea_to_file_offset_delta")
            self.assertEqual(formed["0x0C0760"]["geometry_hypotheses"][0]["byte_length"], 2)

            roots = {row["address_hex"]: row for row in report["direct_reader_candidate_discovery"]["roots"]}
            self.assertEqual(set(roots), {"0x0C0000", "0x0C0010"})
            self.assertEqual(roots["0x0C0000"]["minimum_observed_span_bytes"], 16)
            self.assertEqual(roots["0x0C0010"]["minimum_observed_span_bytes"], 14)
            self.assertFalse(roots["0x0C0000"]["geometry_synthesized"])
            self.assertFalse(roots["0x0C0010"]["geometry_synthesized"])
            self.assertNotIn("geometry_variants", roots["0x0C0000"])

            rejected = {
                row["source_candidate_id"]: row["reason_code"]
                for row in report["direct_reader_candidate_discovery"]["rejected"]
            }
            self.assertEqual(rejected["extra-control"], "insufficient_distinct_vector_offsets")
            self.assertEqual(
                rejected["unresolved-index"],
                "no_resolved_effective_address_in_explicit_alias_domain",
            )

            emitted = {
                row["address_hex"]: row
                for row in report["xml_emitted"]
                if row.get("candidate_kind") == "direct_reader_candidate"
            }
            self.assertEqual(set(emitted), set(formed))
            self.assertTrue(result["validation"]["valid"], result["validation"]["errors"])
            xml_root = ET.fromstring(Path(result["xml_path"]).read_text(encoding="utf-8"))
            xml_addresses = {
                row.attrib["storageaddress"].upper()
                for row in xml_root.findall("./rom/table")
            }
            self.assertTrue({address.upper() for address in formed}.issubset(xml_addresses))
            self.assertNotIn("0X0C0000", xml_addresses)
            self.assertNotIn("0X0C0010", xml_addresses)
            self.assertNotIn("0X0C0440", xml_addresses)
            self.assertNotIn("0X0C0768", xml_addresses)

            trace = json.loads(Path(result["calibration_trace_path"]).read_text(encoding="utf-8"))
            trace_rows = {row["address"].upper(): row for row in trace["anchors"]}
            for address in formed:
                trace_row = trace_rows[address.upper()]
                stage = next(
                    item for item in trace_row["stages"]
                    if item["stage"] == "direct_reader_candidate_formation"
                )
                self.assertEqual(stage["outcome"], "observed")
                self.assertEqual(stage["details"]["formed_candidate_count"], 1)
                recovered = trace_row["recovered_after_first_absence"]
                self.assertEqual(
                    recovered["discovery_routes"],
                    [{"stage": "direct_reader_candidate_formation", "candidate_count": 1}],
                )
                self.assertTrue(recovered["xml_emitted"])
                self.assertEqual(recovered["xml_stage"], "xml_serialization_emission_validation")
                root_stage = next(
                    item for item in trace_row["stages"]
                    if item["stage"] == "candidate_root_geometry"
                )
                self.assertEqual(
                    root_stage["reason_code"],
                    "blue_sky_candidate_created_by_direct_reader_formation",
                )
                semantic_stage = next(
                    item for item in trace_row["stages"]
                    if item["stage"] == "semantic_kb_exemplar_donor_context"
                )
                self.assertEqual(semantic_stage["outcome"], "missing")
                self.assertEqual(
                    semantic_stage["reason_code"],
                    "no_kb_exemplar_or_donor_hypothesis_at_candidate",
                )
                selection_stage = next(
                    item for item in trace_row["stages"]
                    if item["stage"] == "blue_sky_selection"
                )
                self.assertEqual(
                    selection_stage["reason_code"],
                    "direct_reader_candidate_selected_for_xml",
                )
                xml_stage = next(
                    item for item in trace_row["stages"]
                    if item["stage"] == "xml_serialization_emission_validation"
                )
                self.assertTrue(xml_stage["details"]["direct_reader_candidate_serialized"])
            for address in ("0x0C0000", "0x0C0010"):
                stage = next(
                    item for item in trace_rows[address.upper()]["stages"]
                    if item["stage"] == "direct_reader_candidate_formation"
                )
                self.assertEqual(stage["outcome"], "observed")
                self.assertEqual(stage["details"]["root_only_count"], 1)
                self.assertFalse(stage["details"]["root_only_geometry_synthesized"])
                root_stage = next(
                    item for item in trace_rows[address.upper()]["stages"]
                    if item["stage"] == "candidate_root_geometry"
                )
                self.assertEqual(root_stage["outcome"], "missing")
                semantic_stage = next(
                    item for item in trace_rows[address.upper()]["stages"]
                    if item["stage"] == "semantic_kb_exemplar_donor_context"
                )
                self.assertEqual(semantic_stage["outcome"], "missing")
                self.assertFalse(trace_rows[address.upper()]["stages"][-1]["outcome"] == "emitted")
                self.assertIsNone(trace_rows[address.upper()].get("recovered_after_first_absence"))
                self.assertEqual(
                    trace_rows[address.upper()]["root_only_evidence_after_first_absence"]["root_only_count"],
                    1,
                )
            self.assertEqual(trace["summary"]["recovered_after_initial_absence_count"], 4)
            self.assertEqual(trace["summary"]["root_only_evidence_after_initial_absence_count"], 2)
            self.assertEqual(
                trace["summary"]["recovered_by_alternative_discovery_stage_counts"],
                {"payload_duplicate_scan": 0, "direct_reader_candidate_formation": 4, "reader_sample_occurrence_discovery": 0, "reader_index_window_occurrence_discovery": 0},
            )
            self.assertTrue(trace["calibration_context"]["anchors_joined_after_discovery_only"])


class Em43aUpRevXmlDyeTests(unittest.TestCase):
    def _synthetic_target(self):
        rom = bytearray([0xFF]) * 0x100000
        for index in range(0x800):
            rom[EM43A_UPREV_PAGE_BASE + index] = (index * 37 + (index >> 3) + 11) & 0xFF
        return bytes(rom)

    def test_uprev_positives_are_diagnostic_anchors_not_candidate_or_xml_inputs(self):
        rom = self._synthetic_target()
        anchors = build_em43a_uprev_calibration_anchors(rom, EM43A_BUILTIN_SLOT_SPECS)

        self.assertEqual(len(EM43A_BUILTIN_SLOT_SPECS), 15)
        self.assertEqual(len(anchors), 29)
        source_rows = [row for row in anchors if row["placement_kind"] == "oem_source"]
        mirror_rows = [row for row in anchors if row["placement_kind"] == "mirror_page"]
        self.assertEqual(len(source_rows), 15)
        self.assertEqual(len(mirror_rows), 14)
        self.assertEqual(sum(row["source_placement_count"] for row in anchors), 15)
        self.assertTrue(all(row["xml_policy"] == "diagnostic_only_never_injected" for row in anchors))
        self.assertTrue(all(row["is_target_proof"] is False for row in anchors))

        throttle = next(row for row in mirror_rows if row["bank_offset"] == 0x260)
        self.assertEqual(throttle["source_placement_count"], 0)
        self.assertEqual(throttle["source_origin_count"], 2)
        self.assertEqual(throttle["source_addresses"], ["0x00CA9E", "0x011BC4"])
        self.assertTrue(throttle["shared_page_slot"])

        # The empty normal-discovery result must remain empty even when all 29 labels
        # are available to the caller. The XML API accepts no anchor/provider argument.
        hypotheses = {"target_rom_sha256": sha(rom), "candidates": []}
        xml_text, emitted = generate_blue_sky_xml(
            hypotheses,
            rom_bytes=rom,
            metadata={"fid": "6CMCAZNP2", "fid_cpu": "SH705822N"},
            include_scalars=False,
        )
        validation = validate_romraider_xml(
            xml_text, rom_size=len(rom), rom_bytes=rom,
            require_complete_axes=True, require_inline_scaling=True,
        )
        self.assertTrue(validation["valid"], validation["errors"])
        self.assertEqual(emitted, [])
        root = ET.fromstring(xml_text)
        self.assertEqual(root.findall("./rom/table"), [])
        self.assertNotIn("UPREV KNOWN GOOD", xml_text)

    def test_normal_scanner_candidate_at_uprev_address_is_serialized_without_anchor_precedence(self):
        rom = self._synthetic_target()
        slot = next(row for row in EM43A_BUILTIN_SLOT_SPECS if row["label"] == "engine_op_map_16x16_u16")
        address = EM43A_UPREV_PAGE_BASE + int(slot["bank_offset"])
        hypotheses = {
            "target_rom_sha256": sha(rom),
            "candidates": [{
                "candidate_id": "scanner:candidate:fixture",
                "address": address,
                "address_hex": f"0x{address:06X}",
                "geometry_hypotheses": [{
                    "geometry_id": f"0x{address:06X}:G01",
                    "element_type": "uint16",
                    "dim1": 16,
                    "dim2": 16,
                    "byte_length": 512,
                    "helper_kind": "3D_AXIS",
                    "axes": [],
                    "table_name_hypotheses": [],
                }],
            }],
        }
        xml_text, emitted = generate_blue_sky_xml(
            hypotheses, rom_bytes=rom,
            metadata={"fid": "6CMCAZNP2", "fid_cpu": "SH705822N"},
            include_scalars=False,
        )
        rows = ET.fromstring(xml_text).findall("./rom/table")
        self.assertEqual(len(emitted), 1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].attrib["storageaddress"], f"0x{address:06X}")
        self.assertTrue(rows[0].attrib["name"].startswith("BSKY "))
        self.assertNotIn("UPREV KNOWN GOOD", rows[0].attrib["name"])
        self.assertEqual(emitted[0]["geometry_id"], f"0x{address:06X}:G01")

    def test_anchor_builder_preserves_uniform_payload_as_evaluation_metadata_only(self):
        rom = bytearray(self._synthetic_target())
        neutral = next(row for row in EM43A_BUILTIN_SLOT_SPECS if row["label"] == "engine_op_map_8x8_u16")
        start = EM43A_UPREV_PAGE_BASE + int(neutral["bank_offset"])
        rom[start:start + int(neutral["byte_length"])] = b"\x7F\xFF" * 64
        anchors = build_em43a_uprev_calibration_anchors(bytes(rom), EM43A_BUILTIN_SLOT_SPECS)
        row = next(item for item in anchors if item["bank_offset"] == int(neutral["bank_offset"]) and item["placement_kind"] == "mirror_page")
        self.assertTrue(row["uniform_payload"])
        self.assertEqual(row["payload_comparison_status"], "payload_differs")

        xml_text, emitted = generate_blue_sky_xml(
            {"target_rom_sha256": sha(bytes(rom)), "candidates": []},
            rom_bytes=bytes(rom),
            metadata={"fid": "6CMCAZNP2", "fid_cpu": "SH705822N"},
            include_scalars=False,
        )
        self.assertEqual(emitted, [])
        self.assertNotIn(row["address_hex"], xml_text)

    def test_pinned_em43a_fixture_retains_all_29_labels_but_injects_zero_xml_rows(self):
        target_path = Path(__file__).resolve().parents[1] / "EVIDENCE" / "osiris" / "EM43A.OsirisROM.romdata.bin"
        if not target_path.is_file():
            self.skipTest("Pinned EM43A Osiris ROMData fixture is not present in this checkout")
        rom = target_path.read_bytes()
        self.assertEqual(sha(rom), EM43A_UPREV_TARGET_ROM_SHA256)
        anchors = build_em43a_uprev_calibration_anchors(rom, EM43A_BUILTIN_SLOT_SPECS)
        self.assertEqual(len(anchors), 29)
        self.assertEqual(sum(row["placement_kind"] == "mirror_page" for row in anchors), 14)
        self.assertEqual(sum(row["source_placement_count"] for row in anchors), 15)
        self.assertTrue(all(row["payload_comparison_status"] == "exact_payload_match" for row in anchors))

        xml_text, emitted = generate_blue_sky_xml(
            {"target_rom_sha256": sha(rom), "candidates": []},
            rom_bytes=rom,
            metadata={"fid": "6CMCAZNP2", "fid_cpu": "SH705822N"},
            include_scalars=False,
        )
        self.assertEqual(emitted, [])
        self.assertEqual(ET.fromstring(xml_text).findall("./rom/table"), [])

    def test_anchor_builder_rejects_out_of_bounds_or_inconsistent_extents(self):
        rom = self._synthetic_target()
        bad_bounds = [dict(EM43A_BUILTIN_SLOT_SPECS[0], bank_offset=0x200000)]
        with self.assertRaisesRegex(ValueError, "outside decoded ROM"):
            build_em43a_uprev_calibration_anchors(rom, bad_bounds)

        bad_extent = [dict(EM43A_BUILTIN_SLOT_SPECS[0], byte_length=15)]
        with self.assertRaisesRegex(ValueError, "inconsistent declared extent/layout"):
            build_em43a_uprev_calibration_anchors(rom, bad_extent)

    def test_calibration_trace_is_a_separate_hash_manifested_sidecar(self):
        rom = self._synthetic_target()
        anchors = build_em43a_uprev_calibration_anchors(rom, EM43A_BUILTIN_SLOT_SPECS)
        kb = {
            "schema": "nissan-sh705x-kb-v1", "version": "1.5.0",
            "tables": [], "axis_vectors": {}, "exemplar_functions": [],
            "exemplar_source_profiles": [],
        }
        empty_catalogue = {
            "manifest": {"input": {"decoded_rom_sha256": sha(rom)}},
            "candidates": [], "observations": [], "axes": [],
            "scalar_candidates": [], "direct_reader_candidates": [],
            "direct_reader_observations": [],
        }
        with tempfile.TemporaryDirectory() as tmp:
            result = write_blue_sky_bundle(
                Path(tmp), "em43a_calibration", empty_catalogue, kb, rom,
                {"fid": "6CMCAZNP2", "fid_cpu": "SH705822N"},
                calibration_anchors=anchors,
                calibration_context={"expected_target_rom_sha256": sha(rom)},
                include_scalars=False,
            )
            self.assertEqual(result["summary"]["xml_table_count"], 0)
            self.assertTrue(Path(result["calibration_trace_path"]).is_file())
            trace = json.loads(Path(result["calibration_trace_path"]).read_text(encoding="utf-8"))
            self.assertEqual(trace["schema"], "sh705x-blue-sky-calibration-trace-v1")
            self.assertEqual(trace["summary"]["anchor_placement_count"], 29)
            self.assertEqual(len({row["anchor_id"] for row in trace["anchors"]}), 29)
            self.assertEqual(trace["summary"]["normal_xml_placement_count"], 0)
            # The synthetic ROM does not contain the independently expected UpRev
            # payloads. The ledger must not compare each anchor against its own
            # just-read target hash and report a trivial success.
            self.assertEqual(trace["summary"]["exact_payload_match_count"], 0)
            self.assertTrue(all(row["payload_match"] is False for row in trace["anchors"]))
            self.assertTrue(all(
                row["expected_uprev_payload_sha256"] != row["observed_target_payload_sha256"]
                for row in trace["anchors"]
            ))
            self.assertTrue(trace["calibration_context"]["anchors_joined_after_discovery_only"])
            manifest = json.loads(Path(result["manifest_path"]).read_text(encoding="utf-8"))
            trace_name = Path(result["calibration_trace_path"]).name
            self.assertIn(trace_name, manifest["files"])
            self.assertEqual(manifest["files"][trace_name]["sha256"], sha(Path(result["calibration_trace_path"]).read_bytes()))

    def test_target_axes_emit_explicit_storage_addresses_and_ncfc_discovery(self):
        from lib.romtool.ncfc_corpus import NCFC_SCHEMA

        rom = bytearray([0xFF]) * 0x10000
        # 4x4 uint8 table at 0x09000 with explicit uint8 X axis at 0x09040 and Y axis at 0x09050
        rom[0x09000:0x09010] = bytes(range(16))
        rom[0x09040:0x09044] = bytes([10, 20, 30, 40])
        rom[0x09050:0x09054] = bytes([5, 15, 25, 35])
        # Unhelpered array at 0x09200 discovered via NCFC index
        arr_bytes = bytes([2, 4, 6, 8, 10, 12, 14, 16])
        rom[0x09200:0x09208] = arr_bytes
        arr_sha = sha(arr_bytes)

        catalogue = {
            "manifest": {"input": {"decoded_rom_sha256": sha(bytes(rom))}},
            "target_identity": {"fid_cpu": "SH705822N"},
            "candidates": [{
                "candidate_id": "root-9000",
                "base": 0x09000,
                "base_hex": "0x09000",
                "address_space": "file_offset",
                "call_pcs": [0x20000],
                "helper_kinds": ["3D_AXIS"],
                "axis_links": [
                    {"role": "axis1", "axis_id": "ax-x", "address": 0x09040, "axis_type": "uint8", "count": 4},
                    {"role": "axis2", "axis_id": "ax-y", "address": 0x09050, "axis_type": "uint8", "count": 4},
                ],
                "geometry_variants": [{
                    "helper_kind": "3D_AXIS",
                    "element_type": "uint8",
                    "dim1": 4,
                    "dim2": 4,
                    "byte_length": 16,
                    "end_exclusive": 0x09010,
                    "in_bounds": True,
                }],
            }],
            "observations": [{
                "base": 0x09000,
                "call_pc": 0x20000,
                "call_id": "call-9000",
                "helper_kind": "3D_AXIS",
                "element_type": "uint8",
                "dim1": 4,
                "dim2": 4,
                "axis1": 0x09040,
                "axis2": 0x09050,
                "axis1_type": "uint8",
                "axis2_type": "uint8",
                "table_span": {
                    "byte_length": 16,
                    "end_exclusive": 0x09010,
                    "in_bounds": True,
                    "sha256": sha(bytes(range(16))),
                    "distinct_byte_values": 16,
                },
                "axis1_span": {"count": 4, "in_bounds": True},
                "axis2_span": {"count": 4, "in_bounds": True},
            }],
            "axes": [
                {"axis_id": "ax-x", "address": 0x09040, "address_hex": "0x09040", "axis_type": "uint8", "count": 4},
                {"axis_id": "ax-y", "address": 0x09050, "address_hex": "0x09050", "axis_type": "uint8", "count": 4},
            ],
            "scalar_candidates": [
                {"address": 0x09200, "address_hex": "0x09200", "usage_class": "scalar_compare", "deref_widths": ["uint8"], "ref_pcs": [0x20010]},
            ],
            "direct_reader_candidates": [],
            "direct_reader_observations": [],
        }
        kb = {
            "schema": "nissan-sh705x-kb-v1", "version": "1.5.0",
            "tables": [], "axis_vectors": {}, "exemplar_functions": [], "exemplar_source_profiles": [],
        }
        ncfc_idx = {
            "schema": NCFC_SCHEMA,
            "deterministic_id": "test_bsky_ncfc",
            "partitions": {
                "template_library": {
                    "by_payload_sha": {arr_sha: [{"family_key": "UnhelperedTest", "dim1": 8, "dim2": 1, "element_type": "uint8", "source_rom_shas": ["11" * 32]}]},
                    "by_geometry": {}, "expected_families_by_cohort": {}, "family_profile_count": 0,
                },
                "full_geometry": {"by_payload_sha": {}, "by_geometry": {}},
                "axis_templates": {"by_payload_sha": {}},
                "value_motifs": {"by_geom_elem": {}},
                "mr_cfg_context": {"by_callee_pc_rom": {}},
                "el19a_leads": {"by_address": {}},
                "xml_crosswalk": {"by_payload_sha": {}, "by_addr": {}},
            },
        }
        with tempfile.TemporaryDirectory() as tmp:
            res = write_blue_sky_bundle(
                Path(tmp), "axis_and_ncfc", catalogue, kb, bytes(rom),
                {"fid": "TEST", "fid_cpu": "SH705822N"},
                scalar_candidates=catalogue["scalar_candidates"],
                ncfc_index=ncfc_idx,
                include_scalars=False,
            )
            self.assertTrue(res["validation"]["valid"], res["validation"]["errors"])
            self.assertEqual(res["summary"]["ncfc_corpus_placement_candidate_count"], 1)
            xml_root = ET.fromstring(Path(res["xml_path"]).read_text(encoding="utf-8"))
            tbl_map = {t.attrib["storageaddress"].upper(): t for t in xml_root.findall("./rom/table")}
            self.assertIn("0X09000", tbl_map)
            self.assertIn("0X09200", tbl_map)
            axis_addrs = {ax.attrib.get("storageaddress", "").upper() for ax in tbl_map["0X09000"].findall("./table")}
            self.assertEqual(axis_addrs, {"0X09040", "0X09050"})


if __name__ == "__main__":
    unittest.main()
