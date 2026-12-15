#!/usr/bin/env python3
"""Unit & integration tests for `tools/build_joint_rail_pack.py`."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_joint_rail_pack as builder


class TestBuildJointRailPack(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.rows, cls.lis, cls.stats = builder.build_joint_rail_pack()
        cls.by_ea = {r["el19a_ea"]: r for r in cls.rows}

    def test_lis_monotonic_and_covers_main_rail(self) -> None:
        self.assertGreaterEqual(len(self.lis), 38)
        for a, b in zip(self.lis, self.lis[1:]):
            self.assertLess(a["el_ea"], b["el_ea"])
            self.assertLess(a["juke_ea"], b["juke_ea"])

    def test_double_confirmed_intersections_and_loop_classification(self) -> None:
        self.assertEqual(self.by_ea["0x0F0AA"]["intersection_1tv1b_v6"], "mTSATMP")
        self.assertEqual(self.by_ea["0x0F3A6"]["intersection_1tv1b_v6"], "mTTWISC")
        self.assertEqual(self.by_ea["0x10AF4"]["intersection_1tv1b_v6"], "mTQHOS;mTQHOS2;mTQZIKI")
        self.assertEqual(self.by_ea["0x0F3A6"]["loop_lane"], "WO90275_ETC_TORQUE_AIRFLOW_IVT")
        self.assertEqual(self.by_ea["0x0F0AA"]["loop_lane"], "WO90273_FUEL")
        self.assertEqual(self.by_ea["0x0AC62"]["evidence_tier"], "DONOR_HYPOTHESIS_ONLY")

    def test_includes_uncovered_1tv1b_cal_targets(self) -> None:
        self.assertIn("0x10AA4", self.by_ea)
        self.assertEqual(self.by_ea["0x10AA4"]["direct_1tv1b_symbol"], "mTQH0L")


if __name__ == "__main__":
    unittest.main()
