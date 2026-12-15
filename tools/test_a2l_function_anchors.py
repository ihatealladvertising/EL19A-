import csv
import json
import os
import tempfile
import unittest

import a2l_function_anchors as afa
import romraider_ref_index as rri


class TestA2LFunctionAnchors(unittest.TestCase):
    def make_rows(self):
        return [
            {"donor_rom": "V6", "object_name": "mB", "address": "0x10", "function_group": "FG1", "source_hash": "h1", "object_kind": "VALUE", "byte_extent": "2", "storage_type": "UWORD", "value_conversion": "C1", "value_units": "u", "raw_formula": "x", "axis_1_ref": "AX1", "axis_2_ref": ""},
            {"donor_rom": "V6", "object_name": "mA", "address": "0x08", "function_group": "FG1", "source_hash": "h1", "object_kind": "VALUE", "byte_extent": "2", "storage_type": "UWORD", "value_conversion": "C1", "value_units": "u", "raw_formula": "x", "axis_1_ref": "AX1", "axis_2_ref": ""},
            {"donor_rom": "V6", "object_name": "mC", "address": "0x18", "function_group": "FG1", "source_hash": "h1", "object_kind": "VALUE", "byte_extent": "2", "storage_type": "UWORD", "value_conversion": "C1", "value_units": "u", "raw_formula": "x", "axis_1_ref": "AX1", "axis_2_ref": ""},
            {"donor_rom": "V6", "object_name": "mSolo", "address": "0x20", "function_group": "FG2", "source_hash": "h2", "object_kind": "VALUE", "byte_extent": "1", "storage_type": "UBYTE", "value_conversion": "C2", "value_units": "v", "raw_formula": "y", "axis_1_ref": "", "axis_2_ref": ""},
        ]

    def test_grouping_and_address_sort(self):
        rows = self.make_rows()
        anchors, brackets = afa.build_anchors(rows, ["V6"], [])
        anchors = [a for a in anchors if a["symbol_count"] >= 3]
        brackets = [b for b in brackets if b["function_group"] in {a["function_group"] for a in anchors}]
        self.assertEqual(len(anchors), 1)
        self.assertEqual(anchors[0]["function_group"], "FG1")
        self.assertEqual(anchors[0]["symbol_count"], 3)
        self.assertEqual(anchors[0]["address_min"], "0x8")
        self.assertEqual(anchors[0]["address_max"], "0x18")
        names = [b["symbol_name"] for b in brackets]
        self.assertEqual(names, ["mA", "mB", "mC"])
        self.assertEqual([b["bracket_position"] for b in brackets], [1, 2, 3])

    def test_heldout_and_insertion(self):
        rows = self.make_rows()
        anchors, brackets = afa.build_anchors(rows, ["V6"], [])
        self.assertEqual(anchors[0]["insertion_consistent_count"], 3)
        self.assertAlmostEqual(anchors[0]["name_order_fraction"], 1.0)

    def test_small_group_filter(self):
        rows = self.make_rows()
        anchors, brackets = afa.build_anchors(rows, ["V6"], [])
        anchors = [a for a in anchors if a["symbol_count"] >= 3]
        self.assertEqual(len(anchors), 1)

    def test_crosswalk_filter(self):
        rows = self.make_rows()
        cw = [
            {"target_address": "0x9B2E", "donor_family": "V6", "donor_symbol": "mA", "donor_address": "0x08", "rank_tier": "MEDIUM_TYPED_DONOR", "match_basis": "EXACT", "donor_payload_sha256": "p"},
            {"target_address": "0x9C2E", "donor_family": "CF48D", "donor_symbol": "x", "donor_address": "0x10", "rank_tier": "HIGH", "match_basis": "EXACT", "donor_payload_sha256": "q"},
        ]
        anchors, brackets = afa.build_anchors(rows, ["V6"], cw)
        self.assertEqual(brackets[0]["target_crosswalk_rows"], 1)
        self.assertEqual(sum(b["target_crosswalk_rows"] for b in brackets), 1)

    def test_duplicate_family_arguments_are_normalized(self):
        rows = self.make_rows() + [
            {"donor_rom": "CF48D", "object_name": "Map", "address": "0x30",
             "function_group": "Map", "source_hash": "h3", "object_kind": "TABLE",
             "byte_extent": "", "storage_type": "", "value_conversion": "",
             "value_units": "", "raw_formula": "", "axis_1_ref": "", "axis_2_ref": ""}
        ]
        self.assertEqual(
            afa.normalize_family_args(["V6", "CF48D", "CF48D", "v6"], rows),
            ["V6", "CF48D"],
        )
        with self.assertRaisesRegex(ValueError, "unknown donor family"):
            afa.normalize_family_args(["MISSING"], rows)

    def test_output_determinism(self):
        rows = self.make_rows()
        with tempfile.TemporaryDirectory() as d:
            a1, b1 = afa.build_anchors(rows, ["V6"], [])
            afa.write_outputs(d, "t1", a1, b1, [], {"donor_metadata": "h"})
            first = open(os.path.join(d, "t1_brackets.tsv"), "rb").read()
            a2, b2 = afa.build_anchors(rows, ["V6"], [])
            afa.write_outputs(d, "t2", a2, b2, [], {"donor_metadata": "h"})
            second = open(os.path.join(d, "t2_brackets.tsv"), "rb").read()
            self.assertEqual(first, second)


    def test_native_function_list_relationships_are_preserved_separately(self):
        raw = b"""ASAP2_VERSION 1 71
CPU_TYPE "SYNTHETIC SH7058"
/begin PROJECT Test "test"
/begin MODULE Test "test"
/begin FUNCTION F1 "Function one"
/end FUNCTION
/begin FUNCTION F2 "Function two"
/end FUNCTION
/begin CHARACTERISTIC C1 "Multiple members" VALUE 0x100 NO_COMPU_METHOD 0 0 1
    /begin FUNCTION_LIST F1 F2
    /end FUNCTION_LIST
/end CHARACTERISTIC
/begin CHARACTERISTIC C2 "No membership" VALUE 0x102 NO_COMPU_METHOD 0 0 1
/end CHARACTERISTIC
/begin AXIS_PTS A1 "Axis with one member" 0x200 NO_INPUT_QUANTITY REC_AXIS_UBYTE 0 NO_COMPU_METHOD 2 0 1
    /begin FUNCTION_LIST F2
    /end FUNCTION_LIST
/end AXIS_PTS
/end MODULE
/end PROJECT
"""
        parsed = rri.parse_a2l_bytes_relational(raw, source_path="synthetic-function-list.a2l")
        symbols = {(row["record_kind"], row["name"]): row for row in parsed["symbols"]}

        self.assertEqual(parsed["processor_identity"], "SYNTHETIC SH7058")
        self.assertEqual(symbols[("CHARACTERISTIC", "C1")]["function_list"], ["F1", "F2"])
        self.assertEqual(symbols[("CHARACTERISTIC", "C2")]["function_list"], [])
        self.assertEqual(symbols[("AXIS_PTS", "A1")]["function_list"], ["F2"])
        # FUNCTION_LIST is a separate native relation, not DEF/REF membership.
        self.assertEqual(symbols[("CHARACTERISTIC", "C1")]["functions"], [])
        self.assertEqual(parsed["functions"]["F1"]["def_characteristics"], [])
        self.assertEqual(parsed["functions"]["F1"]["ref_characteristics"], [])

    def test_native_function_list_preserves_unresolved_references(self):
        raw = b"""ASAP2_VERSION 1 71
/begin PROJECT Test "test"
/begin MODULE Test "test"
/begin FUNCTION F1 "Function one"
/end FUNCTION
/begin CHARACTERISTIC C1 "Unresolved member" VALUE 0x100 NO_COMPU_METHOD 0 0 1
    /begin FUNCTION_LIST F1 MISSING_FUNCTION
    /end FUNCTION_LIST
/end CHARACTERISTIC
/end MODULE
/end PROJECT
"""
        parsed = rri.parse_a2l_bytes_relational(raw, source_path="synthetic-unresolved-function-list.a2l")
        symbol = next(row for row in parsed["symbols"] if row["record_kind"] == "CHARACTERISTIC")
        self.assertEqual(symbol["function_list"], ["F1", "MISSING_FUNCTION"])
        self.assertNotIn("MISSING_FUNCTION", parsed["functions"])


if __name__ == "__main__":
    unittest.main()