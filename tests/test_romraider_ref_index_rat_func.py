#!/usr/bin/env python3
"""Focused regression tests for ASAP2 RAT_FUNC parsing (WO70118)."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
for candidate in (str(ROOT), str(TOOLS)):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

import romraider_ref_index as ridx
from fractions import Fraction


class RatFuncParsingTests(unittest.TestCase):
    def _parse(self, coeffs):
        a2l = (
            '/begin COMPU_METHOD CM "x" RAT_FUNC "%6.2f" ""\n'
            '  COEFFS ' + " ".join(str(x) for x in coeffs) + '\n'
            '/end COMPU_METHOD\n'
        ).encode("cp932")
        parsed = ridx.parse_a2l_bytes_relational(a2l, source_path="t.a2l")
        return parsed["compu_methods"]["CM"]

    def test_identity(self):
        m = self._parse([0, 1, 0, 0, 0, 1])
        self.assertEqual(m["linear_formula"], "x*1")
        self.assertEqual(m["linear_scale"], 1.0)
        self.assertEqual(m["linear_offset"], 0.0)

    def test_non_unit_slope(self):
        m = self._parse([0, 2, 0, 0, 0, 1])
        self.assertEqual(m["linear_formula"], "x*2")
        self.assertEqual(m["linear_scale"], 2.0)

    def test_nonzero_intercept(self):
        m = self._parse([0, 2, -20, 0, 0, 1])
        self.assertEqual(m["linear_formula"], "x*2-20")
        self.assertEqual(m["linear_offset"], -20.0)

    def test_negative_coefficients(self):
        m = self._parse([0, -3, 5, 0, 0, 2])
        self.assertEqual(m["linear_formula"], "x*-1.5+2.5")
        self.assertAlmostEqual(m["linear_scale"], -1.5)
        self.assertAlmostEqual(m["linear_offset"], 2.5)

    def test_zero_denominator_invalid(self):
        m = self._parse([0, 1, 0, 0, 0, 0])
        self.assertIsNone(m["linear_formula"])
        self.assertFalse(m["linear_affine"])

    def test_quadratic_numerator_non_affine(self):
        m = self._parse([1, 2, 3, 0, 0, 1])
        self.assertIsNone(m["linear_formula"])
        self.assertFalse(m["linear_affine"])

    def test_variable_denominator_non_affine(self):
        m = self._parse([0, 1, 0, 0, 1, 1])
        self.assertIsNone(m["linear_formula"])
        self.assertFalse(m["linear_affine"])

    def test_coefficient_order_and_exact_rational(self):
        # y = (0*x^2 + 1*x + 0)/(0 + 0 + 2) = x/2
        m = self._parse([0, 1, 0, 0, 0, 2])
        self.assertEqual(m["linear_formula"], "x*0.5")
        self.assertEqual(m["linear_scale_num"], 1)
        self.assertEqual(m["linear_scale_den"], 2)

    def test_six_flagged_examples_direction(self):
        # COMP_0008 style: coeffs 0 1 -? Actually test inverse direction corrected:
        # raw->physical uses b/f, not f/b.
        m = self._parse([0, 1, 0, 0, 0, 100])
        self.assertEqual(m["linear_formula"], "x*0.01")
        self.assertEqual(m["linear_scale_num"], 1)
        self.assertEqual(m["linear_scale_den"], 100)

    def test_raw_coeffs_preserved(self):
        m = self._parse([0, 2, -20, 0, 0, 1])
        self.assertIn("COEFFS", m["raw_coeffs"])

    def test_direct_rational_evaluation(self):
        m = self._parse([0, 2, -20, 0, 0, 1])
        # y = 2*x - 20
        x = 15
        y = m["linear_scale"] * x + m["linear_offset"]
        self.assertEqual(y, 10.0)


if __name__ == "__main__":
    unittest.main()