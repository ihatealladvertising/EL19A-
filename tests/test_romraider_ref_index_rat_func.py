#!/usr/bin/env python3
"""Regression tests for both ASAP2 RAT_FUNC conversion directions."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
for candidate in (str(TOOLS), str(ROOT)):
    if candidate not in sys.path:
        sys.path.append(candidate)

import romraider_ref_index as ridx


class RatFuncParsingTests(unittest.TestCase):
    def _parse(self, coeffs):
        a2l = (
            '/begin COMPU_METHOD CM "x" RAT_FUNC "%6.2f" ""\n'
            '  COEFFS ' + " ".join(str(x) for x in coeffs) + '\n'
            '/end COMPU_METHOD\n'
        ).encode("cp932")
        parsed = ridx.parse_a2l_bytes_relational(a2l, source_path="t.a2l")
        return parsed["compu_methods"]["CM"]

    def test_identity_both_directions(self):
        m = self._parse([0, 1, 0, 0, 0, 1])
        self.assertEqual(m["conversion_direction"], "PHYSICAL_TO_INTERNAL")
        self.assertEqual(m["linear_formula_direction"], None) if "linear_formula_direction" in m else None
        self.assertEqual(m["linear_formula"], "x*1")
        self.assertEqual(m["linear_scale"], 1.0)
        self.assertEqual(m["linear_offset"], 0.0)
        self.assertEqual(m["rat_func_physical_to_internal_formula"], "x*1")
        self.assertEqual(m["rat_func_physical_to_internal_scale"], 1.0)
        self.assertEqual(m["rat_func_physical_to_internal_offset"], 0.0)

    def test_non_unit_slope_is_inverted_for_internal_to_physical(self):
        m = self._parse([0, 2, 0, 0, 0, 1])
        # INT = 2*PHYS; therefore PHYS = INT/2.
        self.assertEqual(m["rat_func_physical_to_internal_formula"], "x*2")
        self.assertEqual(m["linear_formula"], "x*0.5")
        self.assertEqual(m["linear_scale"], 0.5)
        self.assertEqual(m["linear_scale_num"], 1)
        self.assertEqual(m["linear_scale_den"], 2)

    def test_nonzero_intercept_both_directions(self):
        m = self._parse([0, 2, -20, 0, 0, 1])
        # INT = 2*PHYS - 20; PHYS = 0.5*INT + 10.
        self.assertEqual(m["rat_func_physical_to_internal_formula"], "x*2-20")
        self.assertEqual(m["linear_formula"], "x*0.5+10")
        self.assertEqual(m["linear_offset"], 10.0)

    def test_negative_coefficients_both_directions(self):
        m = self._parse([0, -3, 5, 0, 0, 2])
        # INT = -1.5*PHYS + 2.5; PHYS = -2/3*INT + 5/3.
        self.assertAlmostEqual(m["rat_func_physical_to_internal_scale"], -1.5)
        self.assertAlmostEqual(m["rat_func_physical_to_internal_offset"], 2.5)
        self.assertAlmostEqual(m["linear_scale"], -2.0 / 3.0)
        self.assertAlmostEqual(m["linear_offset"], 5.0 / 3.0)

    def test_zero_denominator_invalid(self):
        m = self._parse([0, 1, 0, 0, 0, 0])
        self.assertIsNone(m["linear_formula"])
        self.assertFalse(m["linear_affine"])
        self.assertIsNone(m["rat_func_physical_to_internal_formula"])
        self.assertFalse(m["rat_func_physical_to_internal_affine"])

    def test_quadratic_numerator_non_affine(self):
        m = self._parse([1, 2, 3, 0, 0, 1])
        self.assertIsNone(m["linear_formula"])
        self.assertFalse(m["linear_affine"])
        self.assertIsNone(m["rat_func_physical_to_internal_formula"])
        self.assertFalse(m["rat_func_physical_to_internal_affine"])

    def test_variable_denominator_non_affine(self):
        m = self._parse([0, 1, 0, 0, 1, 1])
        self.assertIsNone(m["linear_formula"])
        self.assertFalse(m["linear_affine"])
        self.assertIsNone(m["rat_func_physical_to_internal_formula"])
        self.assertFalse(m["rat_func_physical_to_internal_affine"])

    def test_zero_numerator_slope_is_forward_affine_but_not_invertible(self):
        m = self._parse([0, 0, 4, 0, 0, 2])
        self.assertTrue(m["rat_func_physical_to_internal_affine"])
        self.assertEqual(m["rat_func_physical_to_internal_formula"], "x*0+2")
        self.assertFalse(m["rat_func_internal_to_physical_invertible"])
        self.assertIsNone(m["linear_formula"])
        self.assertFalse(m["linear_affine"])

    def test_coefficient_order_and_exact_rational(self):
        # INT = PHYS/2, so PHYS = 2*INT.
        m = self._parse([0, 1, 0, 0, 0, 2])
        self.assertEqual(m["rat_func_physical_to_internal_scale_num"], 1)
        self.assertEqual(m["rat_func_physical_to_internal_scale_den"], 2)
        self.assertEqual(m["linear_scale_num"], 2)
        self.assertEqual(m["linear_scale_den"], 1)
        self.assertEqual(m["linear_formula"], "x*2")

    def test_compu_0008_style_conversion_direction(self):
        # COMP_0008 coefficients: INT = PHYS/100, hence PHYS = INT*100.
        m = self._parse([0, 1, 0, 0, 0, 100])
        self.assertEqual(m["rat_func_physical_to_internal_formula"], "x*0.01")
        self.assertEqual(m["linear_formula"], "x*100")
        self.assertEqual(m["linear_scale_num"], 100)
        self.assertEqual(m["linear_scale_den"], 1)

    def test_percent_axis_compu_0009(self):
        # INT = PHYS/0.78125, therefore PHYS = INT*0.78125.
        m = self._parse([0, 1, 0, 0, 0, 0.78125])
        self.assertEqual(m["rat_func_physical_to_internal_formula"], "x*1.28")
        self.assertEqual(m["linear_formula"], "x*0.78125")
        self.assertEqual(m["linear_scale_num"], 25)
        self.assertEqual(m["linear_scale_den"], 32)

    def test_raw_coeffs_preserved(self):
        m = self._parse([0, 2, -20, 0, 0, 1])
        self.assertIn("COEFFS 0 2 -20 0 0 1", m["raw_coeffs"])

    def test_direct_rational_and_inverse_evaluation(self):
        m = self._parse([0, 2, -20, 0, 0, 1])
        physical = 15
        internal = m["rat_func_physical_to_internal_scale"] * physical + m["rat_func_physical_to_internal_offset"]
        reconstructed = m["linear_scale"] * internal + m["linear_offset"]
        self.assertEqual(internal, 10.0)
        self.assertEqual(reconstructed, physical)


if __name__ == "__main__":
    unittest.main()
