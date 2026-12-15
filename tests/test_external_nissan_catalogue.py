import unittest

from lib.romtool.application_context import build_masterrom_application_context
from lib.romtool.external_nissan_catalogue import (
    build_external_catalogue_context, normalize_part_number, post_2000_disposition,
)


class ExternalNissanCatalogueTests(unittest.TestCase):
    def test_post_2000_filter_requires_explicit_dated_application(self):
        self.assertEqual(post_2000_disposition({"catalogue_period_from": "01.2007", "catalogue_period_to": "12.2010"}), "INCLUDED_POST_2000")
        self.assertEqual(post_2000_disposition({"model_year_from": "1998", "model_year_to": "1999"}), "EXCLUDED_PRE_2000")
        self.assertEqual(post_2000_disposition({"model": "Unknown"}), "EXCLUDED_NO_EXPLICIT_YEAR_OR_PERIOD")
        self.assertEqual(normalize_part_number("23710-ZV92B"), "23710ZV92B")

    def test_exact_part_number_links_application_without_masterrom_promotion(self):
        rows = [{
            "source_record_id": "tiida-sc11x-23710zv92b", "source_type": "PARTSOUQ_EPC",
            "relation_type": "EPC_LISTED_IN_APPLICATION", "part_namespace": "NISSAN_ECM_PART_NUMBER",
            "part_number": "23710ZV92B", "model": "TIIDA SEDAN", "model_code": "SC11X",
            "engine_code": "MR18DE", "market": "General/Asia (LHD)", "body": "SEDAN",
            "grade": "BASE", "transmission": "AT", "catalogue_period_from": "01.2007",
            "year_basis": "SOURCE_CATALOGUE_MODEL_YEAR_PERIOD", "source_url": "https://example.invalid/tiida",
        }]
        images = [{"image_id": "ROMIMG:abc", "decoded_rom_sha256": "a" * 64, "source_paths": ["23710-ZV92B.dat"]}]
        result = build_external_catalogue_context(rows, images)
        self.assertEqual(result["summary"]["included_post_2000_claim_count"], 1)
        self.assertEqual(result["summary"]["distinct_images_with_catalogue_links"], 1)
        link = result["image_part_number_catalogue_links"][0]
        self.assertEqual(link["image_id"], "ROMIMG:abc")
        self.assertEqual(link["vehicle_application_id"], result["claims"][0]["vehicle_application_id"])
        self.assertNotIn("master_rom_id", link)
        self.assertEqual(link["link_basis"], "EXACT_FULL_PART_NUMBER_TOKEN_IN_IMAGE_SOURCE_PATH")

    def test_rom_data_and_blank_ecm_use_separate_namespaces(self):
        rows = [
            {"source_record_id": "romdata", "source_type": "PARTSOUQ_EPC", "relation_type": "ROM_DATA_ID_LISTED_IN_APPLICATION",
             "part_namespace": "NISSAN_ROM_DATA_ID", "part_number": "237018W94B", "model": "TIIDA", "model_code": "SC11X",
             "engine_code": "MR18DE", "catalogue_period_from": "01.2007"},
            {"source_record_id": "blank", "source_type": "PARTSOUQ_EPC", "relation_type": "BLANK_ECM_LISTED_IN_APPLICATION",
             "part_namespace": "NISSAN_BLANK_ECM_PART_NUMBER", "part_number": "23703EM60A", "model": "TIIDA",
             "model_code": "SC11X", "engine_code": "MR18DE", "catalogue_period_from": "01.2007"},
        ]
        result = build_external_catalogue_context(rows, [])
        self.assertEqual({row["part_namespace"] for row in result["claims"]},
                         {"NISSAN_ROM_DATA_ID", "NISSAN_BLANK_ECM_PART_NUMBER"})
        self.assertNotEqual(result["claims"][0]["part_number_id"], result["claims"][1]["part_number_id"])

    def test_replacements_are_directed_supersedes_not_fitment_equivalence(self):
        rows = [{
            "source_record_id": "murano-1al2a", "source_type": "NISSANPARTSDEAL", "relation_type": "DIRECT_FITMENT",
            "part_namespace": "NISSAN_ECM_PART_NUMBER", "part_number": "23710-1AL2A",
            "replaces_part_numbers": "23710-1AL2D;23710-1AL2C;23710-1AL2B",
            "model": "MURANO", "engine_code": "VQ35DE", "model_year_from": "2008", "model_year_to": "2010",
        }]
        result = build_external_catalogue_context(rows, [])
        self.assertEqual(len(result["supersession_links"]), 3)
        self.assertTrue(all(row["relation_type"] == "SUPERSEDES" for row in result["supersession_links"]))
        self.assertEqual({row["superseded_part_number_normalized"] for row in result["supersession_links"]},
                         {"237101AL2D", "237101AL2C", "237101AL2B"})

    def test_duplicate_source_claims_survive_and_cross_boundary_is_excluded(self):
        base = {
            "source_type": "PARTSOUQ_EPC",
            "relation_type": "EPC_LISTED_IN_APPLICATION",
            "part_namespace": "NISSAN_ECM_PART_NUMBER",
            "part_number": "23710ZV92B",
            "model": "TIIDA",
            "model_code": "SC11X",
            "engine_code": "MR18DE",
            "catalogue_period_from": "01.2007",
        }
        rows = [
            dict(base, source_record_id="diagram-section-a"),
            dict(base, source_record_id="diagram-section-b"),
            dict(base, source_record_id="cross-boundary", catalogue_period_from="12.1999",
                 catalogue_period_to="01.2001"),
        ]
        result = build_external_catalogue_context(rows, [{
            "image_id": "ROMIMG:duplicate-test",
            "source_paths": ["23710ZV92B.dat"],
        }])
        self.assertEqual(result["summary"]["included_post_2000_claim_count"], 2)
        self.assertEqual(result["summary"]["excluded_cross_2000_period_record_count"], 1)
        self.assertEqual(len(result["claims"]), 2)
        self.assertEqual(result["summary"]["image_part_number_link_count"], 2)

    def test_explicit_emission_standard_separates_vehicle_applications(self):
        base = {
            "source_type": "PARTSOUQ_EPC", "relation_type": "EPC_LISTED_IN_APPLICATION",
            "part_namespace": "NISSAN_ECM_PART_NUMBER", "model": "QASHQAI",
            "model_code": "J10E", "engine_code": "HR16DE",
            "market": "Europe (RHD)", "catalogue_period_from": "01.2010",
            "catalogue_period_to": "12.2013", "year_basis": "SOURCE_CATALOGUE_MODEL_YEAR_PERIOD",
        }
        rows = [
            dict(base, source_record_id="euro4", part_number="23710BR03C", emission_standard="EURO4"),
            dict(base, source_record_id="euro5", part_number="23710BR03D", emission_standard="EURO5"),
        ]
        result = build_external_catalogue_context(rows, [])
        self.assertEqual(len(result["applications"]), 2)
        self.assertNotEqual(
            result["claims"][0]["vehicle_application_id"],
            result["claims"][1]["vehicle_application_id"],
        )

    def test_bulletin_drivetrain_variants_remain_separate_applications(self):
        base = {
            "source_type": "NISSAN_NA_SERVICE_BULLETIN",
            "relation_type": "SERVICE_BULLETIN_APPLICABILITY",
            "part_namespace": "NISSAN_ECM_PART_NUMBER",
            "model": "TITAN", "model_code": "A61", "engine_code": "VK56VD",
            "market": "North America", "model_year_from": "2017", "model_year_to": "2017",
            "year_basis": "EXPLICIT_MODEL_YEAR_IN_NISSAN_SERVICE_BULLETIN",
        }
        rows = [
            dict(base, source_record_id="titan-2wd", part_number="23710EZ10A", drive_type="2WD"),
            dict(base, source_record_id="titan-4wd", part_number="23710EZ13A", drive_type="4WD"),
        ]
        result = build_external_catalogue_context(rows, [])
        self.assertEqual(len(result["applications"]), 2)
        self.assertEqual(
            {row["vehicle_application_identity"]["drive_type"] for row in result["claims"]},
            {"2WD", "4WD"},
        )

    def test_infiniti_q50_q60_bulletin_claims_remain_condition_scoped(self):
        base = {
            "source_type": "INFINITI_NA_SERVICE_BULLETIN",
            "relation_type": "SERVICE_BULLETIN_APPLICABILITY",
            "part_namespace": "NISSAN_ECM_PART_NUMBER",
            "engine_code": "VR30DDTT",
            "market": "North America",
            "year_basis": "EXPLICIT_MODEL_YEAR_IN_INFINITI_SERVICE_BULLETIN",
            "source_detail": "Applies only when bulletin condition checks are satisfied.",
        }
        rows = [
            dict(base, source_record_id="q50-2016", part_number="237105CF1A",
                 model="Q50", model_code="V37", model_year_from="2016", model_year_to="2016"),
            dict(base, source_record_id="q60-2017", part_number="237105CC0C",
                 model="Q60", model_code="CV37", model_year_from="2017", model_year_to="2017"),
        ]
        result = build_external_catalogue_context(rows, [])
        self.assertEqual(len(result["applications"]), 2)
        self.assertTrue(all(x["relation_type"] == "SERVICE_BULLETIN_APPLICABILITY" for x in result["claims"]))
        self.assertNotEqual(result["claims"][0]["vehicle_application_id"],
                            result["claims"][1]["vehicle_application_id"])

    def test_existing_context_includes_external_claims_additively(self):
        rows = [{
            "source_record_id": "tiida-exact-image", "source_type": "PARTSOUQ_EPC",
            "relation_type": "EPC_LISTED_IN_APPLICATION", "part_namespace": "NISSAN_ECM_PART_NUMBER",
            "part_number": "237108W94B", "model": "TIIDA SEDAN", "model_code": "SC11X",
            "engine_code": "MR18DE", "catalogue_period_from": "01.2007",
        }]
        context = build_masterrom_application_context(
            [{"image_id": "ROMIMG:known", "decoded_rom_sha256": "b" * 64, "source_paths": ["237108W94B.dat"]}],
            [], [], external_catalogue_rows=rows,
        )
        self.assertEqual(context["summary"]["external_catalogue"]["distinct_images_with_catalogue_links"], 1)
        self.assertEqual(context["images"][0]["application_disposition"], "NO_EXACT_APPLICATION_LINK")
        self.assertEqual(len(context["external_catalogue"]["claims"]), 1)


    def test_superseded_rom_filename_does_not_inherit_new_part_fitment(self):
        rows = [{
            "source_record_id": "pathfinder-zl93a-replaces-zl97a",
            "source_type": "NISSANPARTSDEAL",
            "relation_type": "DIRECT_FITMENT",
            "part_namespace": "NISSAN_ECM_PART_NUMBER",
            "part_number": "23710-ZL93A",
            "replaces_part_numbers": "23710-ZL97A;23710-ZL93C",
            "model": "PATHFINDER",
            "engine_code": "VQ40DE",
            "model_year_from": "2009",
            "model_year_to": "2011",
        }]
        images = [{
            "image_id": "ROMIMG:superseded-part",
            "decoded_rom_sha256": "c" * 64,
            "source_paths": ["23710-ZL97A.bin"],
        }]

        result = build_external_catalogue_context(rows, images)

        self.assertEqual(len(result["claims"]), 1)
        self.assertEqual(result["claims"][0]["part_number_normalized"], "23710ZL93A")
        self.assertEqual(len(result["supersession_links"]), 2)
        self.assertEqual(
            {row["superseded_part_number_normalized"] for row in result["supersession_links"]},
            {"23710ZL97A", "23710ZL93C"},
        )
        self.assertEqual(result["image_part_number_catalogue_links"], [])
        self.assertEqual(result["summary"]["distinct_images_with_catalogue_links"], 0)


if __name__ == "__main__":
    unittest.main()
