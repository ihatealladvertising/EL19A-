import json
import unittest

import a2l_native_function_anchors as native


def symbol(symbol_id, name, address, refs, kind="CHARACTERISTIC"):
    return {
        "symbol_id": symbol_id,
        "name": name,
        "desc": name + " description",
        "record_kind": kind,
        "char_type": "VALUE" if kind == "CHARACTERISTIC" else "AXIS_PTS",
        "address": address,
        "address_hex": "0x%05X" % address,
        "function_list": list(refs),
        "source_path": "synthetic.a2l",
        "source_sha256": "a" * 64,
    }


class NativeFunctionAnchorTests(unittest.TestCase):
    def make_parsed(self):
        return {
            "source_path": "synthetic.a2l",
            "source_sha256": "a" * 64,
            "processor_identity": "SYNTHETIC SH7058",
            "functions": {
                "F1": {"name": "F1", "desc": "Function one"},
                "F2": {"name": "F2", "desc": "Function two"},
            },
            "symbols": [
                symbol("s1", "mA", 0x100, ["F1", "F2"]),
                symbol("s2", "mB", 0x110, ["F1"]),
                symbol("s3", "mC", 0x120, ["MISSING"]),
                symbol("s4", "mD", 0x130, [], "AXIS_PTS"),
            ],
        }

    def test_native_memberships_keep_multiple_and_unresolved_links(self):
        anchors, edges = native.build_native_function_anchors(self.make_parsed())
        by_name = {row["function_name"]: row for row in anchors}
        self.assertEqual(len(edges), 4)
        self.assertEqual(by_name["F1"]["membership_edge_count"], 2)
        self.assertEqual(by_name["F1"]["unique_symbol_count"], 2)
        self.assertEqual(by_name["F2"]["membership_edge_count"], 1)
        self.assertFalse(by_name["MISSING"]["function_declared"])
        self.assertEqual(by_name["MISSING"]["membership_edge_count"], 1)
        self.assertEqual(
            [row["function_name"] for row in edges if row["symbol_name"] == "mA"],
            ["F1", "F2"],
        )
        self.assertTrue(all(row["is_target_proof"] is False for row in edges))

    def test_duplicate_function_list_tokens_remain_distinct_edges(self):
        parsed = self.make_parsed()
        parsed["symbols"].append(symbol("s5", "mRepeated", 0x140, ["F1", "F1"]))
        anchors, edges = native.build_native_function_anchors(parsed)
        f1 = next(row for row in anchors if row["function_name"] == "F1")
        repeated_edges = [
            row for row in edges
            if row["symbol_id"] == "s5" and row["function_name"] == "F1"
        ]
        self.assertEqual(len(repeated_edges), 2)
        self.assertEqual([row["function_list_position"] for row in repeated_edges], [1, 2])
        self.assertEqual(f1["membership_edge_count"], 4)
        self.assertEqual(f1["unique_symbol_count"], 3)

    def test_target_crosswalk_deduplicates_pair_but_preserves_sources(self):
        parsed = self.make_parsed()
        rows = [
            {
                "row_id": "r1", "target_address": "0x1000", "donor_symbol": "mA",
                "donor_family": "Juke06", "donor_address": "0x200",
                "semantic_disposition": "DONOR_HYPOTHESIS_ONLY",
                "match_basis": "EXACT_SYMBOL",
            },
            {
                "row_id": "r2", "target_address": "0x01000", "donor_symbol": "mA",
                "donor_family": "Juke08", "donor_address": "0x220",
                "semantic_disposition": "DONOR_HYPOTHESIS_ONLY",
                "match_basis": "EXACT_SYMBOL",
            },
            {
                "row_id": "r3", "target_address": "0x1002", "donor_symbol": "mB",
                "donor_family": "V6", "donor_address": "0x00110",
                "donor_source_class": "TYPED_DONOR_A2L_HEX",
                "semantic_disposition": "DONOR_HYPOTHESIS_ONLY",
                "match_basis": "EXACT_TYPED_V6",
            },
            {
                "row_id": "r4", "target_address": "0x1003", "donor_symbol": "mC",
                "donor_family": "V6", "donor_address": "0x00120",
                "donor_source_class": "TYPED_DONOR_A2L_HEX",
                "semantic_disposition": "FALSE_FRIEND",
                "match_basis": "NEGATIVE_CONTROL",
            },
        ]
        output = native.build_target_candidate_crosswalk(rows, parsed)
        self.assertEqual(len(output), 3)
        juke_pair = next(row for row in output if row["donor_symbol"] == "mA")
        self.assertEqual(juke_pair["source_record_count"], 2)
        self.assertEqual(json.loads(juke_pair["donor_families_json"]), ["Juke06", "Juke08"])
        self.assertEqual(juke_pair["v6_function_link_status"], "NO_V6_DONOR_ROW")

        v6_pair = next(row for row in output if row["donor_symbol"] == "mB")
        self.assertEqual(v6_pair["v6_a2l_match_count"], 1)
        self.assertEqual(v6_pair["v6_function_link_status"], "EXACT_V6_SYMBOL_MATCH_WITH_FUNCTION_LIST")
        self.assertEqual(json.loads(v6_pair["v6_function_list_json"]), ["F1"])
        false_friend = next(row for row in output if row["donor_symbol"] == "mC")
        self.assertEqual(false_friend["semantic_disposition"], "FALSE_FRIEND")
        self.assertEqual(false_friend["v6_function_link_status"], "NO_V6_DONOR_ROW")
        self.assertIs(false_friend["is_target_proof"], False)

    def test_same_symbol_at_wrong_address_does_not_join(self):
        parsed = self.make_parsed()
        row = {
            "row_id": "r1", "target_address": "0x1000", "donor_symbol": "mB",
            "donor_family": "V6", "donor_address": "0x00112",
            "donor_source_class": "TYPED_DONOR_A2L_HEX",
            "semantic_disposition": "DONOR_HYPOTHESIS_ONLY",
            "match_basis": "EXACT_TYPED_V6",
        }
        output = native.build_target_candidate_crosswalk([row], parsed)
        self.assertEqual(output[0]["v6_a2l_match_count"], 0)
        self.assertEqual(output[0]["v6_function_link_status"], "V6_SYMBOL_ADDRESS_NOT_FOUND")

    def test_summary_separates_calibration_declarations_from_measurements(self):
        parsed = self.make_parsed()
        parsed["symbols"].append(
            symbol("measurement-1", "vSensor", 0x300, [], "MEASUREMENT")
        )
        anchors, edges = native.build_native_function_anchors(parsed)
        summary = native.summarize_native_relations(
            parsed, anchors, edges, [], {}, {"processor_identity": "SYNTHETIC SH7058"}
        )
        counts = summary["native_function_list"]
        self.assertEqual(counts["symbol_records"], 4)
        self.assertEqual(counts["characteristic_records"], 3)
        self.assertEqual(counts["axis_pts_records"], 1)
        self.assertEqual(counts["measurement_records_excluded"], 1)
        self.assertEqual(counts["all_parsed_symbol_records"], 5)
    def test_precision_reporting_keeps_heldout_and_target_linked_metrics_separate(self):
        summary = native.summarize_native_relations(
            self.make_parsed(), [], [], [], {}, {"processor_identity": "SYNTHETIC SH7058"}
        )
        self.assertEqual(summary["legacy_v1_1_baseline"]["donor_target_crosswalk_rows"], 108)
        self.assertEqual(summary["legacy_v1_1_baseline"]["crosswalk_positive_symbol_rows"], 52)
        self.assertEqual(summary["legacy_v1_1_baseline"]["crosswalk_false_friend_rows"], 30)
        self.assertEqual(summary["legacy_v1_1_baseline"]["crosswalk_rom_only_rows"], 26)
        precision = summary["precision_separation"]
        self.assertEqual(precision["v1_1_heldout_name_order_mean"], 0.893016)
        self.assertEqual(precision["v1_2_heldout_bracket_status"], "NOT_EVALUATED_NO_NEW_ADDRESS_INTERVAL_PREDICTIONS")
        self.assertIsNone(precision["v1_2_heldout_bracket_precision"])
        self.assertEqual(precision["v1_2_target_linked_function_match_count"], 0)
        self.assertEqual(precision["v1_2_target_linked_function_status"], "NOT_ESTABLISHED_NO_UNIQUE_TARGET_DONOR_CODE_CORRESPONDENCE")

    def test_noncontiguous_and_overlapping_native_memberships_do_not_fill_gaps(self):
        parsed = self.make_parsed()
        parsed["symbols"].extend([
            symbol("adjacent", "mAdjacent", 0x101, ["F1"]),
            symbol("overlap", "mOverlap", 0x101, ["F2"]),
            symbol("gap", "mGap", 0x105, []),
        ])
        anchors, edges = native.build_native_function_anchors(parsed)
        f1 = next(row for row in anchors if row["function_name"] == "F1")
        f2 = next(row for row in anchors if row["function_name"] == "F2")
        self.assertIn("mAdjacent", [row["symbol_name"] for row in f1["member_symbols"]])
        self.assertIn("mOverlap", [row["symbol_name"] for row in f2["member_symbols"]])
        self.assertNotIn(0x105, [row["address_int"] for row in edges])
        self.assertNotIn("mGap", [row["symbol_name"] for row in f1["member_symbols"]])
    def test_identity_validation_requires_pinned_v6_pair(self):
        parsed = {
            "source_sha256": "a" * 64,
            "processor_identity": "SH7058RFCC NO EXTERNAL ROM",
        }
        rows = [{
            "row_id": "v6-%02d" % i,
            "donor_family": "V6",
            "semantic_disposition": "DONOR_HYPOTHESIS_ONLY",
            "donor_symbol": "mA",
            "donor_source_class": "TYPED_DONOR_A2L_HEX",
            "donor_a2l_sha256": "a" * 64,
            "donor_rom_sha256": "b" * 64,
        } for i in range(48)]
        result = native.validate_v6_identity(
            parsed, rows, expected_a2l_sha256="a" * 64,
            expected_rom_sha256="b" * 64, expected_processor_fragment="SH7058RFCC",
        )
        self.assertEqual(result["v6_positive_symbol_rows"], 48)
        with self.assertRaisesRegex(ValueError, "paired-ROM hash mismatch"):
            bad = [dict(row, donor_rom_sha256="c" * 64) for row in rows]
            native.validate_v6_identity(
                parsed, bad, expected_a2l_sha256="a" * 64,
                expected_rom_sha256="b" * 64, expected_processor_fragment="SH7058RFCC",
            )


if __name__ == "__main__":
    unittest.main()
