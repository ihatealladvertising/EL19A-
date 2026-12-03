import unittest
from reconcile_profiled_donor_versa_qa import build_corrected_json, rebuild_cohorts

class DonorCohortQATests(unittest.TestCase):
    def fixture(self):
        a, b = "a" * 64, "b" * 64
        rows = [
            {"donor_decoded_sha256": a, "target_address_hex": "0x1000", "match_category": "exact_table_and_axes", "code_shape_match": "True"},
            {"donor_decoded_sha256": a, "target_address_hex": "0x1004", "match_category": "exact_table_incomplete_axes", "code_shape_match": "False"},
            {"donor_decoded_sha256": b, "target_address_hex": "0x1000", "match_category": "exact_table_and_axes", "code_shape_match": "False"},
        ]
        source = {
            "target_rows_in_tsv": 3, "profiled_donors": 2,
            "match_category_counts": {"exact_table_and_axes": 2, "exact_table_incomplete_axes": 1,
                "geometry_or_representation_conflict": 0, "no_match": 0},
            "donor_ranking": [
                {"donor_decoded_sha256": a, "exact_table_and_axes_count": 1, "exact_table_incomplete_axes_count": 1,
                 "geometry_or_representation_conflict_count": 0, "code_shape_match_count": 1, "distinct_unmapped_targets_covered": 2},
                {"donor_decoded_sha256": b, "exact_table_and_axes_count": 1, "exact_table_incomplete_axes_count": 0,
                 "geometry_or_representation_conflict_count": 0, "code_shape_match_count": 0, "distinct_unmapped_targets_covered": 1},
            ],
            "cohort_evaluation": {"cohorts": [{"cohort": "two-member", "members": [
                {"decoded_sha256": a[:16]}, {"decoded_sha256": b[:16]}
            ]}]}
        }
        return source, rows

    def test_member_counts(self):
        source, rows = self.fixture()
        result = rebuild_cohorts(source, rows)[0]
        self.assertEqual(result["aggregate"]["exact_table_and_axes"], 2)
        self.assertEqual(result["aggregate"]["row_count"], 3)

    def test_target_union_not_sum(self):
        source, rows = self.fixture()
        result = rebuild_cohorts(source, rows)[0]
        self.assertEqual(result["aggregate"]["distinct_unmapped_targets"], 2)
        self.assertEqual(sum(m["distinct_unmapped_targets"] for m in result["members"]), 3)

    def test_prefix_requires_unique_identity(self):
        source, rows = self.fixture()
        source["cohort_evaluation"]["cohorts"][0]["members"][0]["decoded_sha256"] = "c" * 16
        with self.assertRaises(ValueError):
            rebuild_cohorts(source, rows)

    def test_global_denominator_is_enforced(self):
        source, rows = self.fixture()
        rows.pop()
        with self.assertRaises(ValueError):
            build_corrected_json(source, rows, "json", "tsv")

if __name__ == "__main__":
    unittest.main()
