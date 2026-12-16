from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
for import_path in (str(ROOT), str(ROOT / "tools")):
    if import_path not in sys.path:
        sys.path.insert(0, import_path)

from lib.romtool.nissan_kb import NISSAN_KB_SCHEMA, build_nissan_kb, match_catalogue_against_kb
from lib.romtool.nissan_template_library import (
    LIBRARY_SCHEMA,
    MANIFEST_NAME,
    match_nissan_template_library,
    load_nissan_template_library,
)
import romraider_xml_export as rxml


class NissanTemplateLibraryTests(unittest.TestCase):
    def _fixture(self, *, conflict: bool = False, axis_family_mismatch: bool = False):
        rom = bytearray(b"\xff" * 0x1000)
        rom[0x100:0x104] = bytes([10, 30, 55, 90])
        rom[0x200:0x203] = bytes([0, 1, 2])
        rom_sha = hashlib.sha256(rom).hexdigest()
        payload_sha = hashlib.sha256(rom[0x100:0x104]).hexdigest()
        source = {
            "table_name": "Fuel Map",
            "table_category": "Fuel",
            "source_rom_sha256": "a" * 64,
            "rom_fid": "SH7058-DONOR",
            "cohort": "SH7058_1MiB",
            "processor_profile": "SH7058",
            "address_hex": "0x00400",
            "xml_doc_id": "doc:source",
            "xml_source_sha256": "b" * 64,
            "table_index": "1",
            "payload_sha256": payload_sha,
            "evidence_tier": "EXACT_FID_PLUS_SAME_ADDRESS_PAYLOAD_AND_GEOMETRY",
            "dim1": 4,
            "dim2": 1,
            "element_type": "uint8",
            "byte_length": 4,
        }
        sources = [source]
        if conflict:
            sources.append(dict(source, table_name="Conflicting Fuel Definition", source_rom_sha256="c" * 64))
        sources.append(dict(
            source,
            table_name="Wrong Processor Label",
            source_rom_sha256="d" * 64,
            processor_profile="SH7055",
            cohort="SH7055_512KiB",
        ))
        library = {
            "schema": LIBRARY_SCHEMA,
            "manifest_sha256": "e" * 64,
            "counts": {"table_names": 782},
            "payload_exemplars": sources,
            "family_profiles": {
                "Fuel Map": {
                    "strict_payload_geometry_verified_rom_count": "3",
                    "geometry_variant_count": "1",
                },
                "Conflicting Fuel Definition": {
                    "strict_payload_geometry_verified_rom_count": "1",
                    "geometry_variant_count": "1",
                },
            },
            "geometry_variants": [],
            "cooccurrence_pairs": [{
                "table_name_a": "Fuel Map",
                "table_name_b": "Bosch Fuel Cut Table",
                "shared_sh7058_1mib_rom_count": "4",
                "shared_sh7055_512kib_rom_count": "0",
                "source_xml_doc_count": "3",
            }],
            "axis_templates": [{
                "axis_template_id": "AXT:test",
                "axis_signature_sha256": "f" * 64,
                "axis_role": "X AXIS",
                "axis_value_kind": "NUMERIC",
                "canonical_values": ["0", "1", "2"],
            }],
            "axis_occurrences": [{
                "axis_signature_sha256": "f" * 64,
                "axis_role": "X AXIS",
                "axis_name": "Raw Index",
                "axis_storageaddress": "0x00800",
                "axis_storagetype": "uint8",
                "table_name": "Unrelated Donor Family" if axis_family_mismatch else "Fuel Map",
                "table_category": "Fuel",
                "xml_doc_id": "doc:source",
                "xml_source_sha256": "b" * 64,
                "table_index": "1",
                "is_target_proof": False,
                "source_roms": [{
                    "source_rom_sha256": "a" * 64,
                    "rom_fid": "SH7058-DONOR",
                    "cohort": "SH7058_1MiB",
                    "processor_profile": "SH7058",
                }],
            }],
        }
        catalogue = {
            "manifest": {
                "input": {
                    "decoded_rom_sha256": rom_sha,
                    "processor_profile": "SH7058",
                },
            },
            "target_identity": {"fid_cpu": "SH7058"},
            "candidates": [{
                "candidate_id": "candidate:0x00100",
                "base": 0x100,
                "base_hex": "0x00100",
                "address_space": "rom_ea",
                "call_pcs": [],
                "geometry_conflict": False,
                "geometry_variants": [{
                    "dim1": 4,
                    "dim2": 1,
                    "element_type": "uint8",
                    "in_bounds": True,
                }],
                "axis_links": [{"axis_id": "axis:0x200", "role": "axis1"}],
            }],
            "axes": [{
                "axis_id": "axis:0x200",
                "address": 0x200,
                "address_hex": "0x00200",
                "axis_type": "uint8",
                "count": 3,
                "shared_count": 1,
            }],
            "scalar_candidates": [],
        }
        kb = {
            "schema": NISSAN_KB_SCHEMA,
            "tables": [],
            "axis_vectors": {},
            "exemplar_functions": [],
            "template_library": library,
        }
        return bytes(rom), catalogue, kb

    def test_pinned_library_loads_all_occurrence_tables(self):
        library = load_nissan_template_library(
            ROOT / "EVIDENCE" / "NISSAN_TEMPLATE_LIBRARY_V0_1"
        )
        self.assertEqual(library["schema"], LIBRARY_SCHEMA)
        self.assertEqual(library["counts"]["table_names"], 782)
        self.assertEqual(len(library["payload_exemplars"]), 1410)
        self.assertEqual(len(library["axis_templates"]), 101)
        self.assertEqual(len(library["axis_occurrences"]), 2720)
        self.assertEqual(len(library["family_profiles"]), 782)
        self.assertEqual(len(library["geometry_variants"]), 1231)
        self.assertEqual(len(library["cooccurrence_pairs"]), 2222)
        self.assertTrue(all(not row["is_target_proof"] for row in library["payload_exemplars"]))

    def test_axis_name_requires_same_matched_table_family(self):
        rom, catalogue, kb = self._fixture(axis_family_mismatch=True)
        matched = match_catalogue_against_kb(catalogue, kb, rom_bytes=rom, mode="full")
        report = matched["template_library_match_report"]

        self.assertEqual(report["summary"]["exact_payload_geometry_match_count"], 1)
        self.assertEqual(report["summary"]["exact_axis_vector_match_count"], 0)
        self.assertEqual(report["summary"]["axis_family_context_abstention_count"], 1)
        self.assertEqual(report["axis_matches"], [])
        self.assertNotIn("0X00200", matched["axis_resolutions"])

    def test_axis_name_requires_an_exact_target_table_match(self):
        rom, catalogue, kb = self._fixture()
        changed_rom = bytearray(rom)
        changed_rom[0x100:0x104] = bytes([11, 31, 56, 91])
        matched = match_catalogue_against_kb(
            catalogue, kb, rom_bytes=bytes(changed_rom), mode="full"
        )
        report = matched["template_library_match_report"]

        self.assertEqual(report["summary"]["exact_payload_geometry_match_count"], 0)
        self.assertEqual(report["summary"]["exact_axis_vector_match_count"], 0)
        self.assertEqual(report["summary"]["axis_family_context_abstention_count"], 1)
        self.assertEqual(report["axis_matches"], [])
        self.assertNotIn("0X00200", matched["axis_resolutions"])

    def test_manifest_pin_rejects_modified_library(self):
        source = ROOT / "EVIDENCE" / "NISSAN_TEMPLATE_LIBRARY_V0_1" / "output" / MANIFEST_NAME
        with tempfile.TemporaryDirectory() as tmp:
            copied = Path(tmp) / "output" / MANIFEST_NAME
            copied.parent.mkdir()
            copied.write_bytes(source.read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "manifest pin mismatch"):
                load_nissan_template_library(Path(tmp))

    def test_library_can_be_disabled_without_changing_base_kb(self):
        options = {
            "include_paired_xml_roms": False,
            "include_a2l_pairs": False,
            "include_exemplar_functions": False,
        }
        with_library = build_nissan_kb(ROOT, **options)
        without_library = build_nissan_kb(
            ROOT, include_template_library=False, **options
        )
        self.assertIn("template_library", with_library)
        self.assertNotIn("template_library", without_library)
        for key in ("tables", "axis_vectors", "exemplar_functions", "target_feedback"):
            self.assertEqual(with_library[key], without_library[key], key)

    def test_exact_payload_geometry_yields_name_only_donor_lead(self):
        rom, catalogue, kb = self._fixture()
        matched = match_catalogue_against_kb(catalogue, kb, rom_bytes=rom, mode="full")
        lead = matched["provisional_leads"]["0X00100"]
        report = matched["template_library_match_report"]

        self.assertEqual(lead["name"], "Fuel Map")
        self.assertEqual(lead["basis"], "nissan_template_library_exact_payload_geometry")
        self.assertIsNone(lead["scaling"])
        self.assertEqual(lead["axes"], {})
        self.assertNotIn("0X00100", matched["target_verified_semantics"])
        self.assertNotIn("0X00100", matched["sh7058_consensus"])
        self.assertEqual(
            matched["axis_resolutions"]["0X00200"]["name"],
            "Raw Index [TEMPLATE-LIBRARY-DONOR]",
        )
        self.assertIsNone(matched["axis_resolutions"]["0X00200"]["scaling"])
        self.assertEqual(report["summary"]["exact_payload_geometry_match_count"], 1)
        self.assertEqual(report["summary"]["exact_axis_vector_match_count"], 1)
        self.assertEqual(report["summary"]["provisional_axis_name_count"], 1)

        table_match = report["table_matches"][0]
        self.assertEqual(table_match["distinct_source_rom_count"], 1)
        self.assertEqual(table_match["cooccurrence_context"][0]["table_name"], "Bosch Fuel Cut Table")
        self.assertEqual(table_match["source_occurrences"][0]["processor_profile"], "SH7058")
        self.assertFalse(table_match["semantic_equivalence_asserted"])
        self.assertFalse(table_match["transfer_applied"])
        axis_match = report["axis_matches"][0]
        self.assertEqual(axis_match["target_raw_values"], [0, 1, 2])
        self.assertEqual(axis_match["source_occurrences"][0]["axis_role"], "X AXIS")
        self.assertEqual(axis_match["axis_name_variants"], ["Raw Index"])
        self.assertEqual(axis_match["target_table_name_variants"], ["Fuel Map"])
        self.assertEqual(axis_match["source_table_name_variants"], ["Fuel Map"])
        self.assertEqual(axis_match["matching_table_name_variants"], ["Fuel Map"])
        self.assertTrue(axis_match["provisional_axis_name_added"])
        self.assertFalse(axis_match["transfer_applied"])

        base_kb = dict(kb)
        base_kb.pop("template_library")
        base_match = match_catalogue_against_kb(catalogue, base_kb, rom_bytes=rom, mode="full")
        self.assertNotIn("template_library_match_report", base_match)
        for key in (
            "target_verified_semantics",
            "sh7058_consensus",
            "scalar_resolutions",
        ):
            self.assertEqual(matched[key], base_match[key], key)
        self.assertEqual(base_match["axis_resolutions"], {})
        conservative_match = match_catalogue_against_kb(
            catalogue, kb, rom_bytes=rom, mode="consensus"
        )
        self.assertEqual(conservative_match["axis_resolutions"], {})

        resolution = rxml.resolve_candidate_evidence(
            catalogue,
            target_verified_semantics=matched["target_verified_semantics"],
            sh7058_consensus=matched["sh7058_consensus"],
            provisional_leads=matched["provisional_leads"],
            axis_resolutions=matched["axis_resolutions"],
        )
        xml_text, provenance, validation, _ = rxml.generate_romraider_preview(
            catalogue,
            resolution,
            rom_bytes=rom,
            allow_provisional_donor_names=True,
            allow_provisional_donor_scalings=True,
            include_scalars=False,
        )
        self.assertTrue(validation["valid"], validation["errors"])
        emitted = next(row for row in provenance["emitted_tables"] if row["address_hex"] == "0x00100")
        self.assertIn("Fuel Map [TEMPLATE-LIBRARY-DONOR]", emitted["xml_name"])
        self.assertEqual(emitted["scaling"], "Raw_UBYTE")
        root = ET.fromstring(xml_text)
        table = next(node for node in root.findall("./rom/table") if node.attrib.get("storageaddress") == "0x00100")
        axis = table.find("./table")
        self.assertIsNotNone(axis)
        self.assertEqual(axis.attrib["name"], "Raw Index [TEMPLATE-LIBRARY-DONOR]")

        conservative_xml, conservative_provenance, conservative_validation, _ = (
            rxml.generate_romraider_preview(
                catalogue,
                resolution,
                rom_bytes=rom,
                allow_provisional_donor_names=False,
                allow_provisional_donor_scalings=False,
                include_scalars=False,
            )
        )
        self.assertTrue(conservative_validation["valid"], conservative_validation["errors"])
        conservative_emitted = next(
            row for row in conservative_provenance["emitted_tables"]
            if row["address_hex"] == "0x00100"
        )
        self.assertNotIn("Fuel Map", conservative_emitted["xml_name"])
        self.assertEqual(conservative_emitted["scaling"], "Raw_UBYTE")
        ET.fromstring(conservative_xml)

    def test_conflicting_names_and_nonmatching_geometry_abstain(self):
        rom, catalogue, kb = self._fixture(conflict=True)
        matched = match_catalogue_against_kb(catalogue, kb, rom_bytes=rom, mode="full")
        report = matched["template_library_match_report"]
        self.assertTrue(report["table_matches"][0]["name_conflict"])
        self.assertNotIn("0X00100", matched["provisional_leads"])
        self.assertEqual(report["axis_matches"], [])
        self.assertNotIn("0X00200", matched["axis_resolutions"])

        # Test axis-name conflict independently under a unique, exact table-family match.
        axis_rom, axis_catalogue, axis_kb = self._fixture()
        axis_kb["template_library"]["axis_occurrences"].append(dict(
            axis_kb["template_library"]["axis_occurrences"][0],
            axis_name="Conflicting Axis Name",
        ))
        axis_conflict = match_catalogue_against_kb(
            axis_catalogue, axis_kb, rom_bytes=axis_rom, mode="full"
        )
        axis_match = axis_conflict["template_library_match_report"]["axis_matches"][0]
        self.assertTrue(axis_match["name_conflict"])
        self.assertNotIn("0X00200", axis_conflict["axis_resolutions"])

        kb["template_library"]["payload_exemplars"] = [
            row for row in kb["template_library"]["payload_exemplars"]
            if row["processor_profile"] != "SH7058"
        ]
        unmatched = match_nissan_template_library(
            catalogue,
            kb["template_library"],
            rom_bytes=rom,
            target_profile={"processor_profile": "SH7058"},
        )
        self.assertEqual(unmatched["table_matches"], [])

        catalogue["candidates"][0]["geometry_variants"][0]["dim1"] = 2
        catalogue["candidates"][0]["geometry_variants"][0]["dim2"] = 2
        no_geometry = match_nissan_template_library(
            catalogue,
            self._fixture()[2]["template_library"],
            rom_bytes=rom,
            target_profile={"processor_profile": "SH7058"},
        )
        self.assertEqual(no_geometry["table_matches"], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
