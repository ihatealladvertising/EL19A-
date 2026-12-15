import hashlib
import unittest

from tools.export_m4r_relational_a2l import axis_monotonicity, build_axis_catalogue_rows


def make_axis(name="AxisT", address="0xA0001000", raw_data=None):
    return {
        "symbol_id": f"M4R-746:AXIS_PTS:0:{name}", "record_kind": "AXIS_PTS",
        "name": name, "desc": "Test temperature breakpoints", "address": int(address, 16),
        "address_hex": address, "address_space": "rom_ea", "input_quantity": "Vxx_tco",
        "record_layout": "RL_AXIS", "datatype_hint": "UWORD", "compu_method": "CM_TEMP",
        "unit": "degC", "max_points": 3, "lower_limit": "-30", "upper_limit": "90",
        "function_list": ["FN_TEMP"], "functions": ["FN_TEMP"], "groups": ["GRP_TEMP"],
        "raw_data": raw_data if raw_data is not None else {
            "status": "OK", "address": address, "data_address": "0xA0001002",
            "datatype": "UWORD", "byte_order": "little", "count": 3,
            "header": {"datatype": "UBYTE", "declared_count": 3, "stored_count": 3},
            "raw_bytes_hex": "010002000300", "raw_values": [1, 2, 3],
            "physical_values": [-30, -20, -10],
            "conversion": {"raw_to_physical_formula": "(raw-400)/10", "unit": "degC"},
        },
    }


class AxisCatalogueTests(unittest.TestCase):
    def setUp(self):
        self.source = {
            "a2l_path": "m4r.a2l", "a2l_sha256": "a" * 64, "calibration_path": "m4r.s19",
            "calibration_container_sha256": "b" * 64, "decoded_calibration_sha256": "c" * 64,
            "processor_identity": "MPC555", "byte_order": "MSB_LAST",
        }
        self.symbols = [
            make_axis(),
            {
                "symbol_id": "M4R-746:MEASUREMENT:0:Vxx_tco", "record_kind": "MEASUREMENT",
                "name": "Vxx_tco", "desc": "Engine coolant temperature", "address_hex": "0xD0004308",
                "datatype_hint": "UBYTE", "compu_method": "CM_TEMP", "unit": "degC",
                "linear_formula": "(raw-400)/10", "linear_scale": 0.1, "linear_offset": -40,
                "functions": ["FN_TEMP"],
            },
            {
                "symbol_id": "M4R-746:CHARACTERISTIC:0:Ctp_sta_off_ofs",
                "record_kind": "CHARACTERISTIC", "name": "Ctp_sta_off_ofs",
                "desc": "Idle start offset", "char_type": "CURVE", "address_hex": "0xA0002000",
                "record_layout": "RL_CURVE",
                "axes": [{
                    "axis_index": 0, "attribute": "COM_AXIS", "input_quantity": "Vxx_tco",
                    "compu_method": "CM_TEMP", "unit": "degC", "max_points": 3,
                    "lower_limit": "-30", "upper_limit": "90", "axis_pts_ref": "AxisT",
                    "fix_axis_par": None,
                }],
                "functions": ["FN_IDLE"], "groups": ["GRP_IDLE"],
            },
        ]
        self.parsed = {
            "compu_methods": {
                "CM_TEMP": {
                    "name": "CM_TEMP", "desc": "Coolant temperature", "conversion_type": "RAT_FUNC",
                    "unit": "degC", "coeffs": [0, 10, 400, 0, 0, 1],
                    "linear_formula": "(raw-400)/10", "linear_scale": 0.1, "linear_offset": -40,
                    "compu_tab_ref": None,
                }
            },
            "compu_tabs": {},
            "record_layouts": {"RL_AXIS": {"name": "RL_AXIS", "axis_x_datatype": "UWORD", "raw_block": "AXIS_PTS_X 1 UWORD INDEX_INCR DIRECT"}},
            "functions": {"FN_TEMP": {"desc": "Temperature acquisition"}, "FN_IDLE": {"desc": "Idle control"}},
            "groups": {"GRP_TEMP": {"desc": "Temperature group"}, "GRP_IDLE": {"desc": "Idle group"}},
            "duplicate_addresses": {},
        }

    def test_exact_measurement_and_characteristic_reference_edges(self):
        row = build_axis_catalogue_rows("M4R-746", self.source, self.symbols, self.parsed)[0]
        self.assertEqual(row["input_measurement_match_status"], "ONE_EXACT_MEASUREMENT_MATCH")
        self.assertEqual(row["input_measurement_matches"][0]["name"], "Vxx_tco")
        self.assertEqual(row["characteristic_reference_count"], 1)
        self.assertEqual(row["characteristic_references"][0]["characteristic_name"], "Ctp_sta_off_ofs")
        self.assertEqual(row["raw_payload_sha256"], hashlib.sha256(bytes.fromhex("010002000300")).hexdigest())
        self.assertEqual(row["raw_monotonicity"], "STRICT_INCREASING")
        self.assertEqual(row["physical_monotonicity"], "STRICT_INCREASING")
        self.assertEqual(row["conversion_disposition"], "RAT_FUNC_INVERTIBLE_AFFINE")
        self.assertEqual(row["axis_function_list_descriptions"]["FN_TEMP"], "Temperature acquisition")
        self.assertFalse(row["is_target_proof"])

    def test_multiple_exact_measurements_remain_ambiguous(self):
        duplicate = dict(self.symbols[1])
        duplicate["symbol_id"] = "M4R-746:MEASUREMENT:1:Vxx_tco"
        self.symbols.append(duplicate)
        row = build_axis_catalogue_rows("M4R-746", self.source, self.symbols, self.parsed)[0]
        self.assertEqual(row["input_measurement_match_status"], "MULTIPLE_EXACT_MEASUREMENT_MATCHES")
        self.assertEqual(len(row["input_measurement_matches"]), 2)

    def test_conversion_table_is_retained_not_silently_applied(self):
        self.parsed["compu_methods"]["CM_TEMP"] = {
            "name": "CM_TEMP", "conversion_type": "TAB_VERB", "unit": "gear",
            "coeffs": None, "compu_tab_ref": "TAB_GEARS",
        }
        self.parsed["compu_tabs"]["TAB_GEARS"] = {
            "kind": "COMPU_VTAB", "name": "TAB_GEARS", "entries": [{"in": "0", "out": "N"}],
        }
        row = build_axis_catalogue_rows("M4R-746", self.source, self.symbols, self.parsed)[0]
        self.assertEqual(row["conversion_disposition"], "CONVERSION_TABLE_RETAINED_NOT_APPLIED")
        self.assertEqual(row["conversion_table"]["name"], "TAB_GEARS")

    def test_missing_raw_data_and_measurement_are_explicit(self):
        self.symbols[0]["raw_data"] = None
        self.symbols[0]["input_quantity"] = "MissingMeasurement"
        row = build_axis_catalogue_rows("M4R-746", self.source, self.symbols, self.parsed)[0]
        self.assertEqual(row["raw_data_status"], "RAW_DATA_NOT_AVAILABLE")
        self.assertEqual(row["input_measurement_match_status"], "NO_EXACT_MEASUREMENT_MATCH")
        self.assertIn("RAW_DATA:RAW_DATA_NOT_AVAILABLE", row["unresolved_reasons"])

    def test_duplicate_axis_declarations_are_not_collapsed(self):
        duplicate = make_axis()
        duplicate["symbol_id"] = "M4R-746:AXIS_PTS:1:AxisT"
        self.symbols.append(duplicate)
        rows = build_axis_catalogue_rows("M4R-746", self.source, self.symbols, self.parsed)
        self.assertEqual(len(rows), 2)
        self.assertEqual({r["same_name_axis_declaration_count"] for r in rows}, {2})
        self.assertEqual({r["same_address_axis_declaration_count"] for r in rows}, {2})

    def test_axis_monotonicity_classification(self):
        self.assertEqual(axis_monotonicity([1, 2, 3]), "STRICT_INCREASING")
        self.assertEqual(axis_monotonicity([3, 2, 1]), "STRICT_DECREASING")
        self.assertEqual(axis_monotonicity([1, 1, 2]), "NONDECREASING_WITH_DUPLICATES")
        self.assertEqual(axis_monotonicity([2, 1, 2]), "NON_MONOTONIC")
        self.assertEqual(axis_monotonicity([2, 2]), "CONSTANT")
        self.assertEqual(axis_monotonicity([1]), "INSUFFICIENT_POINTS")


if __name__ == "__main__":
    unittest.main()
