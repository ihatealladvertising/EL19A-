import ast
import unittest
from pathlib import Path


class ManualDiffBlockGeometryTests(unittest.TestCase):
    def test_10bae_span_matches_target_direct_index_reader(self):
        source_path = Path(__file__).with_name("analyze_el19a_el13a_diff.py")
        tree = ast.parse(source_path.read_text(encoding="utf-8"))
        matches = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Tuple) or len(node.elts) != 9:
                continue
            try:
                values = ast.literal_eval(node)
            except (ValueError, TypeError):
                continue
            if values[0] == 0x10BAE:
                matches.append(values)

        self.assertEqual(len(matches), 1)
        entry = matches[0]
        self.assertEqual(entry[1], 0x10BBD)
        self.assertEqual(entry[3], "UWORD_BE")
        self.assertEqual(entry[4], "8x1")
        self.assertEqual(entry[6], "sub_5C91A@0x5C93E")
        self.assertIn("U8[FFFF84AE]", entry[7])
        self.assertIn("direct_index", entry[8])

    def test_10bd8_axis_span_matches_eight_point_helper_search(self):
        source_path = Path(__file__).with_name("analyze_el19a_el13a_diff.py")
        tree = ast.parse(source_path.read_text(encoding="utf-8"))
        matches = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Tuple) or len(node.elts) != 9:
                continue
            try:
                values = ast.literal_eval(node)
            except (ValueError, TypeError):
                continue
            if values[0] == 0x10BD8:
                matches.append(values)

        self.assertEqual(len(matches), 1)
        entry = matches[0]
        self.assertEqual(entry[1], 0x10BE7)
        self.assertEqual(entry[2], "uncatalogued_axis")
        self.assertEqual(entry[3], "UWORD_BE")
        self.assertEqual(entry[4], "8x1")
        self.assertIn("sub_22F54@0xC07CA", entry[6])
        self.assertIn("non-monotonic", entry[7])


if __name__ == "__main__":
    unittest.main()
