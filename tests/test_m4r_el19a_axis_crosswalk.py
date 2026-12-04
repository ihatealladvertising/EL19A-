import unittest
from tools.build_m4r_el19a_axis_crosswalk import build_reader_context, classify_pair


def target(values, width=2, dtype="uint16", address="0x01000"):
    return {
        "target_rom_sha256": "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a",
        "record_id": "AX-TEST", "address": address, "count": len(values),
        "raw_values": values, "element_width_bytes": width, "storage_type": dtype,
        "signedness": "unsigned", "byte_order": "big", "payload_sha256": "target-hash",
    }


def donor(values, width=2, dtype="UWORD", address="0xA0001000"):
    return {
        "source_key": "M4R-746", "axis_symbol_id": "M4R-746:AXIS_PTS:0:TEST",
        "axis_name": "TEST_AXIS", "axis_address": address, "datatype": dtype,
        "element_width_bytes": width, "max_points": len(values), "raw_data_status": "OK",
        "raw_values": values, "raw_monotonicity": "STRICT_INCREASING",
    }


class CrosswalkTests(unittest.TestCase):
    def test_exact_raw_vector(self):
        r = classify_pair(target([0, 10, 20, 40]), donor([0, 10, 20, 40]))
        self.assertEqual(r["comparison_class"], "EXACT_RAW_VECTOR_COMPATIBLE_REPRESENTATION")
        self.assertEqual(r["evidence_rank_score"], 100)

    def test_exact_vector_representation_conflict_demoted(self):
        r = classify_pair(target([0, 10, 20], width=2), donor([0, 10, 20], width=1, dtype="UBYTE"))
        self.assertEqual(r["comparison_class"], "EXACT_RAW_VECTOR_REPRESENTATION_CONFLICT")
        self.assertEqual(r["evidence_rank_score"], 88)

    def test_exact_reverse_vector_distinct(self):
        r = classify_pair(target([0, 10, 20, 40]), donor([40, 20, 10, 0]))
        self.assertEqual(r["comparison_class"], "EXACT_REVERSED_RAW_VECTOR")

    def test_affine_equivalent_nonlinear_vector(self):
        r = classify_pair(target([0, 2, 6, 12]), donor([10, 14, 22, 34]))
        self.assertEqual(r["comparison_class"], "AFFINE_NORMALIZED_SHAPE_EXACT_NONLINEAR")

    def test_generic_linear_shape_demoted(self):
        r = classify_pair(target([0, 1, 2, 3, 4]), donor([100, 200, 300, 400, 500]))
        self.assertEqual(r["comparison_class"], "GENERIC_LINEAR_OR_MONOTONIC_SHAPE_ONLY")
        self.assertLess(r["evidence_rank_score"], 25)

    def test_pearson_only_never_becomes_high_rank(self):
        r = classify_pair(target([0, 1, 4, 9, 16]), donor([0, 2, 5, 10, 17]))
        self.assertLess(r["evidence_rank_score"], 75)

    def test_point_count_mismatch_explicit(self):
        r = classify_pair(target([0, 1, 2]), donor([0, 1, 2, 3]))
        self.assertEqual(r["comparison_class"], "POINT_COUNT_MISMATCH")

    def test_missing_donor_values_not_guessed(self):
        d = donor([1, 2, 3])
        d["raw_data_status"], d["raw_values"] = "NO_DECLARED_AXIS_POINT_COUNT", None
        self.assertEqual(classify_pair(target([1, 2, 3]), d)["comparison_class"], "DONOR_RAW_VECTOR_UNAVAILABLE")

    def test_reader_rows_preserved_and_vector_conflict_reported(self):
        axes = [{"record_id": "AX-01000", "address": "0x01000", "raw_values": [1, 2, 3]}]
        queries = [
            {"axis_rom_address": "0x01000", "curve_address": "0x02000",
             "axis_vector_record_id": "AX-01000", "axis_raw_values_or_grid": "1,2,3",
             "row_id": "1", "reader_call_pc": "0x1234"},
            {"axis_rom_address": "0x01000", "curve_address": "0x03000",
             "axis_vector_record_id": "AX-OTHER", "axis_raw_values_or_grid": "1,2,4",
             "row_id": "2", "reader_call_pc": "0x5678"},
        ]
        r = build_reader_context(axes, queries)["0x01000"]
        self.assertEqual(len(r["rows"]), 2)
        self.assertEqual(r["concordance"], "CONFLICT")
        self.assertEqual(len(r["conflicts"]), 1)

    def test_numeric_decoding_allows_different_source_endian(self):
        r = classify_pair(target([100, 200, 400]), donor([100, 200, 400]))
        self.assertEqual(r["comparison_class"], "EXACT_RAW_VECTOR_COMPATIBLE_REPRESENTATION")


if __name__ == "__main__":
    unittest.main()
