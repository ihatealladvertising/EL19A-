#!/usr/bin/env python3
"""Focused tests for V4Y713 source-local RECORD_LAYOUT normalization."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from v4y713_a2l_source_local import normalize_record_layouts, record_layout_declarations


SYNTHETIC_A2L = "\\n".join([
    "/begin RECORD_LAYOUT REC_AXIS_UBYTE",
    "  AXIS_PTS_X 1 UBYTE INDEX_INCR DIRECT",
    "/end  RECORD_LAYOUT",
    "/begin RECORD_LAYOUT REC_AXIS_UWORD",
    "  AXIS_PTS_X 1 UWORD INDEX_INCR DIRECT",
    "/end RECORD_LAYOUT",
    "/begin RECORD_LAYOUT REC_UWORD_C",
    "  FNC_VALUES 1 UWORD COLUMN_DIR DIRECT",
    "/end RECORD_LAYOUT",
])


class V4Y713RecordLayoutTests(unittest.TestCase):
    def test_whitespace_tolerant_extractor_retains_all_layouts(self):
        rows = record_layout_declarations(SYNTHETIC_A2L.encode("cp932"))
        self.assertEqual([row["name"] for row in rows], [
            "REC_AXIS_UBYTE", "REC_AXIS_UWORD", "REC_UWORD_C"
        ])

    def test_axis_uword_is_indexed_as_big_endian_word_axis(self):
        rows = record_layout_declarations(SYNTHETIC_A2L.encode("cp932"))
        layouts = normalize_record_layouts(rows)
        self.assertEqual(len(layouts), 3)
        self.assertEqual(layouts["REC_AXIS_UWORD"]["axis_x_datatype"], "UWORD")
        self.assertEqual(layouts["REC_AXIS_UBYTE"]["axis_x_datatype"], "UBYTE")

    def test_function_layout_datatype_and_index_mode_are_preserved(self):
        rows = record_layout_declarations(SYNTHETIC_A2L.encode("cp932"))
        layouts = normalize_record_layouts(rows)
        self.assertEqual(layouts["REC_UWORD_C"]["fnc_datatype"], "UWORD")
        self.assertEqual(layouts["REC_UWORD_C"]["fnc_index_mode"], "COLUMN_DIR")

    def test_raw_declaration_occurrences_remain_separate(self):
        raw = SYNTHETIC_A2L + "\\n" + "/begin RECORD_LAYOUT REC_AXIS_UWORD\\n  AXIS_PTS_X 1 UWORD INDEX_INCR DIRECT\\n/end  RECORD_LAYOUT"
        rows = record_layout_declarations(raw.encode("cp932"))
        layouts = normalize_record_layouts(rows)
        self.assertEqual(len(rows), 4)
        self.assertEqual(len(layouts), 3)
        self.assertEqual(sum(row["name"] == "REC_AXIS_UWORD" for row in rows), 2)


if __name__ == "__main__":
    unittest.main()
