#!/usr/bin/env python3
"""Focused tests for cross-ROM exemplar indexing and preview-only proposals."""
from __future__ import annotations

import csv
import gzip
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import romraider_xml_export as rxml
from lib.romtool.exemplar_templates import build_exemplar_index, match_exemplars


def _catalogue(rom_sha: str, function_start: int, first_base: int, *, first_dim: int = 2) -> dict:
    observations = []
    for index, (base, dim1) in enumerate(((first_base, first_dim), (first_base + 0x100, 4))):
        observations.append({
            "call_pc": function_start + 0x20 + index * 0x10,
            "base": base,
            "caller_start_candidate": function_start,
            "helper_kind": "2D_AXIS",
            "element_type": "uint16",
            "dim1": dim1,
            "dim2": 1,
            "axis1_type": "uint8",
            "axis2_type": "",
        })
    candidates = []
    for observation in observations:
        candidates.append({
            "candidate_id": "candidate-{:X}".format(observation["base"]),
            "base": observation["base"],
            "geometry_conflict": False,
            "axis1_conflict": False,
            "axis2_conflict": False,
        })
    return {
        "manifest": {
            "processor_profile": "SH7058",
            "input": {"decoded_rom_sha256": rom_sha, "path": "synthetic.bin"},
        },
        "observations": observations,
        "candidates": candidates,
    }


def _crosswalk_row(rom_sha: str, address: int, name: str) -> dict:
    return {
        "identity_link_status": "LINKED_EXACT_FID",
        "extraction_disposition": "EXTRACTED",
        "table_name": name,
        "table_category": "Fuel Delivery",
        "table_type": "2D",
        "element_type": "uint16",
        "sizex": "2",
        "sizey": "1",
        "axis_details_json": '[{"name":"Engine Speed","type":"Static X Axis","sizex":2}]',
        "xml_doc_id": "xml:synthetic",
        "xml_source_path": "synthetic.xml",
        "xml_source_sha256": "e" * 64,
        "xmlid": "SYNTH",
        "crosswalk_id": "xwalk-{}".format(address),
        "linked_fid": "SYNTH1",
        "linked_decoded_rom_sha256": rom_sha,
        "storageaddress_hex": "0x{:05X}".format(address),
    }


class ExemplarTemplateTests(unittest.TestCase):
    def test_build_and_match_uses_function_role_not_address(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source_shas = ["a" * 64, "b" * 64]
            catalogue_paths = []
            crosswalk_rows = []
            for index, rom_sha in enumerate(source_shas):
                catalogue_path = root / "source-{}.catalogue.json".format(index)
                catalogue_path.write_text(
                    json.dumps(_catalogue(rom_sha, 0x800 + index * 0x100, 0x2000 + index * 0x1000)),
                    encoding="utf-8",
                )
                catalogue_paths.append(catalogue_path)
                crosswalk_rows.append(
                    _crosswalk_row(rom_sha, 0x2000 + index * 0x1000, "Fuel Cut Limit")
                )

            crosswalk_path = root / "crosswalk.tsv.gz"
            with gzip.open(crosswalk_path, "wt", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(
                    stream,
                    fieldnames=list(crosswalk_rows[0]),
                    delimiter="\t",
                )
                writer.writeheader()
                writer.writerows(crosswalk_rows)

            index = build_exemplar_index(catalogue_paths, crosswalk_path)
            target = _catalogue("c" * 64, 0x500, 0x1000)
            matches = match_exemplars(target, index)
            lead = matches["candidates"]["0x01000"]

            self.assertEqual(matches["summary"]["matched_candidate_count"], 2)
            self.assertEqual(matches["summary"]["name_consensus_count"], 1)
            self.assertEqual(lead["name_consensus"], "Fuel Cut Limit")
            self.assertEqual(lead["function_matches"][0]["geometry_status"], "exact_slot_geometry")
            self.assertEqual(lead["function_matches"][0]["source_rom_count"], 2)
            self.assertFalse(lead["transfer_applied"])
            self.assertFalse(lead["target_proof"])
            self.assertFalse(lead["axis_hints"][0]["applied_to_target"])

    def test_geometry_exception_abstains_from_definition_transfer(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            rom_sha = "a" * 64
            catalogue_path = root / "source.catalogue.json"
            catalogue_path.write_text(
                json.dumps(_catalogue(rom_sha, 0x800, 0x2000)), encoding="utf-8"
            )
            crosswalk_path = root / "crosswalk.tsv.gz"
            row = _crosswalk_row(rom_sha, 0x2000, "Fuel Cut Limit")
            with gzip.open(crosswalk_path, "wt", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(row), delimiter="\t")
                writer.writeheader()
                writer.writerow(row)

            index = build_exemplar_index([catalogue_path], crosswalk_path)
            target = _catalogue("c" * 64, 0x500, 0x1000, first_dim=3)
            matches = match_exemplars(target, index)
            lead = matches["candidates"]["0x01000"]

            self.assertEqual(lead["function_matches"][0]["geometry_status"], "no_exact_definition_geometry")
            self.assertIsNone(lead["name_consensus"])
            self.assertIsNone(lead["name_lead"])

    def test_known_family_context_limits_consensus_to_same_component(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source_shas = ["a" * 64, "b" * 64]
            catalogue_paths = []
            crosswalk_rows = []
            for index, rom_sha in enumerate(source_shas):
                catalogue_path = root / "source-{}.catalogue.json".format(index)
                base = 0x2000 + index * 0x1000
                catalogue_path.write_text(
                    json.dumps(_catalogue(rom_sha, 0x800 + index * 0x100, base)),
                    encoding="utf-8",
                )
                catalogue_paths.append(catalogue_path)
                crosswalk_rows.append(_crosswalk_row(rom_sha, base, "Fuel Cut Limit"))

            crosswalk_path = root / "crosswalk.tsv.gz"
            with gzip.open(crosswalk_path, "wt", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(crosswalk_rows[0]), delimiter="\t")
                writer.writeheader()
                writer.writerows(crosswalk_rows)
            family_path = root / "family.json"
            family_path.write_text(json.dumps({
                "images": [
                    {"decoded_rom_sha256": "a" * 64, "candidate_component_id": "family-a"},
                    {"decoded_rom_sha256": "b" * 64, "candidate_component_id": "family-b"},
                    {"decoded_rom_sha256": "c" * 64, "candidate_component_id": "family-a"},
                ]
            }), encoding="utf-8")

            index = build_exemplar_index(catalogue_paths, crosswalk_path, family_path)
            matches = match_exemplars(_catalogue("c" * 64, 0x500, 0x1000), index)
            lead = matches["candidates"]["0x01000"]
            function_match = lead["function_matches"][0]

            self.assertEqual(function_match["family_context_basis"], "same_candidate_component")
            self.assertEqual(function_match["source_rom_count"], 1)
            self.assertEqual(lead["name_lead"], "Fuel Cut Limit")
            self.assertIsNone(lead["name_consensus"])

    def test_exporter_keeps_exemplar_names_opt_in_and_scaling_raw(self):
        target_sha = "d" * 64
        catalogue = {
            "manifest": {"input": {"decoded_rom_sha256": target_sha, "decoded_rom_size_bytes": 0x3000}},
            "axes": [],
            "observations": [],
            "candidates": [{
                "candidate_id": "candidate-1000",
                "base": 0x1000,
                "base_hex": "0x01000",
                "address_space": "file_offset",
                "call_pcs": [0x200],
                "helper_addresses": [],
                "geometry_conflict": False,
                "axis1_conflict": False,
                "axis2_conflict": False,
                "axis_links": [],
                "geometry_variants": [{
                    "helper_kind": "2D_AXIS",
                    "element_type": "uint16",
                    "dim1": 2,
                    "dim2": 1,
                    "byte_length": 4,
                    "end_exclusive": 0x1004,
                    "in_bounds": True,
                    "distinct_byte_values": 4,
                }],
            }],
        }
        exemplar_matches = {
            "target_rom_sha256": target_sha,
            "candidates": {
                "0x01000": {
                    "name_consensus": "Fuel Cut Limit",
                    "name_lead": "Fuel Cut Limit",
                    "name_conflict": False,
                    "function_matches": [{"geometry_status": "exact_slot_geometry"}],
                }
            },
        }
        resolution = rxml.resolve_candidate_evidence(
            catalogue, exemplar_matches=exemplar_matches
        )
        _, default_provenance, _, _ = rxml.generate_romraider_preview(catalogue, resolution)
        default_table = default_provenance["emitted_tables"][0]
        self.assertEqual(default_table["name_source"], "raw_placeholder")
        self.assertEqual(default_table["scaling"], "Raw_UWORD")

        _, preview_provenance, validation, _ = rxml.generate_romraider_preview(
            catalogue, resolution, allow_provisional_donor_names=True
        )
        preview_table = preview_provenance["emitted_tables"][0]
        self.assertTrue(validation["valid"])
        self.assertEqual(preview_table["xml_name"], "Fuel Cut Limit [PROVISIONAL 0x01000]")
        self.assertEqual(preview_table["name_source"], "provisional_exemplar_name_with_raw_scaling")
        self.assertEqual(preview_table["scaling"], "Raw_UWORD")


if __name__ == "__main__":
    unittest.main()
