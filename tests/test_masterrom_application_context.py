import json
import tempfile
import unittest
from pathlib import Path

from lib.romtool.application_context import (
    attach_application_context,
    attach_jsonl_file,
    attach_observations_to_masterrom,
    build_masterrom_application_context,
    context_graph_source,
    extract_ecm_part_numbers,
    resolve_image_application_context,
)
from lib.romtool.evidence_graph import build_graph_snapshot


class MasterRomApplicationContextTests(unittest.TestCase):
    def setUp(self):
        self.images = [
            {"image_id": "ROMIMG:master", "decoded_rom_sha256": "a" * 64,
             "source_paths": ["EVIDENCE/23710-MST01.bin"], "nissan_fid_values": ["FIDMASTER"]},
            {"image_id": "ROMIMG:variant", "decoded_rom_sha256": "b" * 64,
             "source_paths": ["EVIDENCE/23710VAR01.dat"]},
            {"image_id": "ROMIMG:ambiguous", "decoded_rom_sha256": "c" * 64,
             "source_paths": ["EVIDENCE/23710-AMB01.zip"]},
            {"image_id": "ROMIMG:unmatched", "decoded_rom_sha256": "d" * 64,
             "source_paths": ["EVIDENCE/23710-NOPE1.bin"], "nissan_fid_values": ["FIDUNKNOWN"]},
            {"image_id": "ROMIMG:not-part-number", "decoded_rom_sha256": "e" * 64,
             "source_paths": ["EVIDENCE/firmware_FID12345.bin"]},
        ]
        self.codes = [
            {"ROM_ID_Normalized": "MST01", "ROM_ID_AsListed": "MST01",
             "IsMasterROM": "YES", "MasterROM_ID": "MST01", "Model": "Example",
             "Make": "Nissan", "VehicleYear": "2012", "EngineCode": "MR20DE",
             "Transmission": "MT", "SourceLine": "10"},
            {"ROM_ID_Normalized": "VAR01", "ROM_ID_AsListed": "VAR01",
             "IsMasterROM": "NO", "MasterROM_ID": "MST01", "Model": "Example",
             "Make": "Nissan", "VehicleYear": "2012", "EngineCode": "MR20DE",
             "Transmission": "MT", "SourceLine": "11"},
            {"ROM_ID_Normalized": "AMB01", "ROM_ID_AsListed": "AMB01",
             "IsMasterROM": "NO", "MasterROM_ID": "APP-A", "SourceLine": "12"},
            {"ROM_ID_Normalized": "AMB01", "ROM_ID_AsListed": "AMB01",
             "IsMasterROM": "NO", "MasterROM_ID": "APP-B", "SourceLine": "13"},
            {"ROM_ID_Normalized": "ECU01", "ROM_ID_AsListed": "ECU01",
             "IsMasterROM": "YES", "MasterROM_ID": "ECU01", "SourceLine": "14"},
        ]
        self.groups = [
            {"master_rom_id": "MST01", "model": "Example", "make": "Nissan",
             "vehicle_year": "2012", "engine_code": "MR20DE", "transmission": "MT"},
            {"master_rom_id": "APP-A", "model": "Example A", "make": "Nissan"},
            {"master_rom_id": "APP-B", "model": "Example B", "make": "Nissan"},
            {"master_rom_id": "ECU01", "model": "ECU-linked", "make": "Nissan"},
        ]
        self.vehicle_rows = [
            {"MasterROM_ID": "MST01", "Model": "Example", "Make": "Nissan",
             "VehicleYear": "2012", "EngineCode": "MR20DE", "Transmission": "MT",
             "SourceLine": "20"},
        ]
        self.ecu_rows = [
            {"FID": "FIDMASTER", "ECUID": "ECU01", "Model": "ECU-linked", "SourceLine": "30"},
        ]
        self.identifiers = [
            {"image_id": "ROMIMG:not-part-number", "identifier_namespace": "UPREV_ROM_CODE",
             "identifier": "MST01", "normalized_identifier": "MST01",
             "link_basis": "exact_filename_token", "link_status": "EXACT_CATALOGUE_CODE_MATCH",
             "source_line": "40", "source_paths": "EVIDENCE/ROMCODE_MST01.bin"},
            {"image_id": "ROMIMG:unmatched", "identifier_namespace": "UPREV_ROM_CODE",
             "identifier": "NOPE1", "normalized_identifier": "NOPE1",
             "link_basis": "prefix_candidate_not_identity", "link_status": "PREFIX_CANDIDATE",
             "source_line": "41", "source_paths": "EVIDENCE/23710-NOPE1.bin"},
        ]

    def build(self):
        return build_masterrom_application_context(
            self.images, self.codes, self.groups, self.vehicle_rows, self.ecu_rows,
            input_sources={"family_index": {"sha256": "f" * 64, "path": "family.json"}},
            identifier_rows=self.identifiers,
            relationship_rows=[
                {"image_a": "ROMIMG:master", "image_b": "ROMIMG:variant",
                 "relationship_types": "IDENTICAL_CODE_REGION_HASH;HIGH_STRICT_LAYOUT_OVERLAP",
                 "relationship_score": "0.91"},
                {"image_a": "ROMIMG:unmatched", "image_b": "ROMIMG:variant",
                 "relationship_types": "SHAPE_PROFILE_SIMILARITY_LEAD",
                 "relationship_score": "0.30"},
            ],
        )

    def test_part_number_parser_preserves_namespace_and_exact_token(self):
        found = extract_ecm_part_numbers(
            "EVIDENCE/02altima_23710-8J164.bin.zip and 237103SR9C.dat FID12345"
        )
        self.assertEqual([row["part_number"] for row in found], ["237108J164", "237103SR9C"])
        self.assertEqual(found[0]["part_number_suffix"], "8J164")
        self.assertEqual(found[0]["namespace"], "NISSAN_ECM_PART_NUMBER")
        self.assertNotIn("FID12345", [row["part_number"] for row in found])

    def test_master_and_variant_codes_resolve_through_masterrom_id(self):
        context = self.build()
        by_part = {row["part_number"]: row for row in context["part_numbers"]}
        self.assertEqual(by_part["23710MST01"]["match_disposition"], "EXACT_MASTER_ROM_CODE_MATCH")
        self.assertEqual(by_part["23710VAR01"]["match_disposition"], "EXACT_VARIANT_ROM_CODE_MATCH")
        variant = by_part["23710VAR01"]["matching_rom_code_records"][0]
        self.assertEqual(variant["master_rom_id"], "MST01")
        self.assertFalse(variant["is_master_rom"])
        self.assertEqual(variant["application_id"], "masterrom:MST01")

    def test_duplicate_code_rows_to_multiple_applications_remain_ambiguous(self):
        context = self.build()
        ambiguous = next(row for row in context["part_numbers"] if row["part_number"] == "23710AMB01")
        self.assertEqual(ambiguous["match_disposition"], "EXACT_ROM_CODE_AMBIGUOUS_APPLICATION")
        self.assertEqual(ambiguous["candidate_master_rom_ids"], ["APP-A", "APP-B"])
        image = next(row for row in context["images"] if row["image_id"] == "ROMIMG:ambiguous")
        self.assertEqual(image["application_disposition"], "AMBIGUOUS_MULTIPLE_APPLICATIONS")

    def test_unmatched_part_number_is_retained_not_guessed(self):
        context = self.build()
        unmatched = next(row for row in context["part_numbers"] if row["part_number"] == "23710NOPE1")
        self.assertEqual(unmatched["match_disposition"], "NO_EXACT_UPREV_ROM_CODE_MATCH")
        link = next(row for row in context["part_number_links"] if row["part_number"] == "23710NOPE1")
        self.assertEqual(link["link_status"], "NO_EXACT_UPREV_ROM_CODE_MATCH")
        self.assertEqual(link["application_id"], "")

    def test_fid_to_application_requires_exact_two_step_ecuid_path(self):
        context = self.build()
        link = next(row for row in context["fid_ecuid_application_links"] if row["fid"] == "FIDMASTER")
        self.assertEqual(link["link_status"], "EXACT_FID_ECUID_ROM_CODE_CHAIN")
        self.assertEqual(link["ecuid"], "ECU01")
        self.assertEqual(link["application_id"], "masterrom:ECU01")
        image = next(row for row in context["images"] if row["image_id"] == "ROMIMG:master")
        self.assertEqual(image["candidate_master_rom_ids"], ["ECU01", "MST01"])
        self.assertEqual(image["application_disposition"], "AMBIGUOUS_MULTIPLE_APPLICATIONS")

    def test_fid_without_inventory_match_does_not_become_ecuid_or_rom_code(self):
        context = self.build()
        link = next(row for row in context["fid_ecuid_application_links"] if row["fid"] == "FIDUNKNOWN")
        self.assertEqual(link["link_status"], "NO_EXACT_ECU_FID_INVENTORY_MATCH")
        self.assertEqual(link["ecuid"], "")
        self.assertEqual(link["application_id"], "")

    def test_build_is_deterministic_and_graph_resolves_application_membership(self):
        first = self.build()
        second = self.build()
        self.assertEqual(first["context_sha256"], second["context_sha256"])
        snapshot = build_graph_snapshot([context_graph_source(first)])
        app_nodes = [node for node in snapshot["nodes"] if node["node_type"] == "masterrom_application"]
        part_nodes = [node for node in snapshot["nodes"] if node["node_type"] == "ecm_part_number"]
        self.assertEqual(len(app_nodes), 4)
        self.assertEqual(len(part_nodes), 4)
        self.assertGreater(snapshot["manifest"]["resolved_reference_count"], 0)
        self.assertEqual(snapshot["manifest"]["unmatched_reference_count"], 0)
        application_edges = [
            node for node in snapshot["nodes"]
            if node["node_type"] == "masterrom_application"
        ]
        self.assertEqual(len(application_edges), 4)
        self.assertTrue(any(
            record.get("record_type") == "masterrom_application_relationship"
            for record in first["graph_records"]
        ))

    def test_application_memberships_and_masterrom_relationship_matrix_preserve_ambiguity(self):
        context = self.build()
        master = next(row for row in context["applications"] if row["master_rom_id"] == "MST01")
        self.assertEqual(master["image_count"], 3)
        self.assertEqual(
            {row["image_id"] for row in master["image_memberships"]},
            {"ROMIMG:master", "ROMIMG:variant", "ROMIMG:not-part-number"},
        )
        self.assertEqual(context["summary"]["family_relationship_row_count"], 2)
        self.assertEqual(
            context["summary"]["family_relationships_with_unresolved_application_endpoint"], 1
        )
        self.assertEqual(
            context["summary"]["family_relationships_expanding_ambiguous_application_candidates"], 1
        )
        self.assertEqual(context["summary"]["masterrom_relationship_pair_count"], 2)
        resolved_edge = next(
            row for row in context["family_relationship_context"]
            if row["image_a"] == "ROMIMG:master"
        )
        self.assertEqual(
            resolved_edge["application_relationship_disposition"],
            "AMBIGUOUS_APPLICATION_CANDIDATE_EXPANSION",
        )
        self.assertEqual(
            set(resolved_edge["application_ids_b"]),
            {"masterrom:MST01"},
        )
        self.assertEqual(
            set(resolved_edge["application_ids_a"]),
            {"masterrom:MST01", "masterrom:ECU01"},
        )

    def test_existing_exact_rom_code_links_assign_application_but_prefix_candidates_do_not(self):
        context = self.build()
        image_exact = next(row for row in context["images"] if row["image_id"] == "ROMIMG:not-part-number")
        self.assertEqual(image_exact["candidate_master_rom_ids"], ["MST01"])
        image_candidate = next(row for row in context["images"] if row["image_id"] == "ROMIMG:unmatched")
        self.assertEqual(image_candidate["application_disposition"], "NO_EXACT_APPLICATION_LINK")
        self.assertEqual(context["summary"]["exact_image_rom_code_application_link_row_count"], 1)
        link = next(row for row in context["identifier_application_links"] if row["image_id"] == "ROMIMG:not-part-number")
        self.assertEqual(link["link_status"], "EXACT_UPREV_CODE_TO_MASTERROM_APPLICATION")
        self.assertEqual(link["application_id"], "masterrom:MST01")

    def test_observations_attach_only_by_exact_image_identity(self):
        context = self.build()
        by_id = attach_application_context(
            context, {"image_id": "ROMIMG:master", "tool": "reader_trace", "call_pc": "0x1234"}
        )
        self.assertEqual(
            by_id["masterrom_context"]["candidate_master_rom_ids"],
            ["ECU01", "MST01"],
        )
        by_sha = resolve_image_application_context(context, decoded_rom_sha256="b" * 64)
        self.assertEqual(by_sha["candidate_master_rom_ids"], ["MST01"])
        missing = attach_application_context(
            context, {"source_path": "EVIDENCE/23710-MST01.bin", "tool": "scanner"}
        )
        self.assertEqual(missing["masterrom_context"]["resolution_status"], "IMAGE_IDENTITY_MISSING")
        self.assertEqual(missing["masterrom_context"]["candidate_application_ids"], [])

    def test_conflicting_image_id_and_sha256_never_assigns_an_application(self):
        context = self.build()
        resolved = resolve_image_application_context(
            context, image_id="ROMIMG:master", decoded_rom_sha256="b" * 64
        )
        self.assertEqual(resolved["resolution_status"], "IMAGE_IDENTITY_CONFLICT")
        self.assertEqual(resolved["candidate_application_ids"], [])

    def test_masterrom_observation_filter_requires_unique_identity_by_default(self):
        context = self.build()
        observations = [
            {"image_id": "ROMIMG:variant", "event": "variant-only"},
            {"image_id": "ROMIMG:master", "event": "multi-app"},
            {"image_id": "ROMIMG:unmatched", "event": "no-app"},
        ]
        unique = attach_observations_to_masterrom(context, observations, "MST01")
        self.assertEqual([row["event"] for row in unique], ["variant-only"])
        including_ambiguous = attach_observations_to_masterrom(
            context, observations, "MST01", include_ambiguous=True
        )
        self.assertEqual(
            {row["event"] for row in including_ambiguous},
            {"variant-only", "multi-app"},
        )

    def test_jsonl_attachment_writes_all_records_or_filters_by_masterrom(self):
        context = self.build()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "tool.jsonl"
            output = root / "attached.jsonl"
            source.write_text(
                json.dumps({"image_id": "ROMIMG:variant", "tool": "scanner"}) + "\n" +
                json.dumps({"source_path": "untrusted-filename.bin", "tool": "scanner"}) + "\n",
                encoding="utf-8",
            )
            stats = attach_jsonl_file(context, source, output)
            rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(stats, {
                "input_observation_count": 2,
                "output_observation_count": 2,
                "matched_application_observation_count": 1,
            })
            self.assertEqual(rows[0]["masterrom_context"]["candidate_master_rom_ids"], ["MST01"])
            self.assertEqual(rows[1]["masterrom_context"]["resolution_status"], "IMAGE_IDENTITY_MISSING")

            filtered = root / "mst01.jsonl"
            filtered_stats = attach_jsonl_file(context, source, filtered, master_rom_id="MST01")
            filtered_rows = [json.loads(line) for line in filtered.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(filtered_stats["output_observation_count"], 1)
            self.assertEqual(filtered_rows[0]["image_id"], "ROMIMG:variant")


    def test_summary_counts_unique_identifiers_and_source_path_occurrences(self):
        context = self.build()
        self.assertEqual(context["summary"]["distinct_part_number_count"], 4)
        self.assertEqual(context["summary"]["part_numbers_with_exact_rom_code"], 3)
        self.assertEqual(context["summary"]["part_numbers_with_ambiguous_application"], 1)
        self.assertEqual(context["summary"]["part_numbers_without_exact_rom_code"], 1)
        master = next(row for row in context["part_numbers"] if row["part_number"] == "23710MST01")
        self.assertEqual(len(master["occurrences"]), 1)
        self.assertEqual(master["occurrences"][0]["source_path"], "EVIDENCE/23710-MST01.bin")


if __name__ == "__main__":
    unittest.main()
