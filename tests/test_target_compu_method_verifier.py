#!/usr/bin/env python3
"""Tests for the two-direction ASAM RAT_FUNC normalisation used by the verifier."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import target_compu_method_verifier as verifier


class RatFuncVerifierDirectionTests(unittest.TestCase):
    def test_coolant_fixed_axis_direction(self):
        normal = verifier.rat_func_normal([0, 1, 40, 0, 0, 20])
        self.assertEqual(normal["direction"], "PHYSICAL_TO_INTERNAL")
        self.assertTrue(normal["affine"])
        self.assertTrue(normal["invertible_affine"])
        self.assertEqual(normal["expression"], "x*(1/20)+(2/1)")
        self.assertEqual(normal["inverse_expression"], "x*(20/1)+(-40/1)")
        self.assertEqual(normal["inverse_scale_num"], 20)
        self.assertEqual(normal["inverse_offset_num"], -40)

    def test_load_axis_declared_and_inverse_factors(self):
        normal = verifier.rat_func_normal([0, 1, 0, 0, 0, "0.78125"])
        self.assertEqual(normal["scale_num"], 32)
        self.assertEqual(normal["scale_den"], 25)
        self.assertEqual(normal["inverse_scale_num"], 25)
        self.assertEqual(normal["inverse_scale_den"], 32)
        self.assertTrue(normal["invertible_affine"])

    def test_zero_slope_has_no_inverse(self):
        normal = verifier.rat_func_normal([0, 0, 4, 0, 0, 2])
        self.assertTrue(normal["affine"])
        self.assertFalse(normal["invertible_affine"])
        self.assertEqual(normal["expression"], "x*(0/1)+(2/1)")
        self.assertEqual(normal["inverse_expression"], "NOT_INVERTIBLE")

    def test_zero_denominator_is_not_affine(self):
        normal = verifier.rat_func_normal([0, 1, 0, 0, 0, 0])
        self.assertEqual(normal["kind"], "INVALID_ZERO_DENOMINATOR")
        self.assertEqual(normal["expression"], "UNDEFINED_ZERO_DENOMINATOR")
        self.assertFalse(normal["affine"])
        self.assertFalse(normal["invertible_affine"])

    def test_variable_denominator_is_not_called_affine(self):
        normal = verifier.rat_func_normal([0, 1, 0, 0, 1, 1])
        self.assertFalse(normal["affine"])
        self.assertFalse(normal["invertible_affine"])


if __name__ == "__main__":
    unittest.main()
