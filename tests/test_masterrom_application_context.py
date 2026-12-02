import unittest

from lib.romtool.application_context import (
    build_masterrom_application_context,
    context_graph_source,
    extract_ecm_part_numbers,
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

    def build(self):
        return build_masterrom_application_context(
            self.images, self.codes, self.groups, self.vehicle_rows, self.ecu_rows,
            input_sources={"family_index": {"sha256": "f" * 64, "path": "family.json"}},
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
