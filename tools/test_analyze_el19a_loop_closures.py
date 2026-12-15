"""Regression tests for EL19A Loops 1-4 Closure, Hardware Boundary, 2x2 Twin Matrix & V22 Raw-Axis Tool."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from analyze_el19a_loop_closures import (  # noqa: E402
    DEFAULT_V22_RS,
    DEFAULT_V22_XML,
    analyze_v22_raw_axis_and_twin_matrix,
    count_peripheral_literals,
    extract_sh7058_contract_anchors,
    load_cohort,
    main as cli_main,
)


class AnalyzeEl19aLoopClosuresTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cohort = load_cohort(ROOT)
        el19a = cls.cohort["EL19A"]["rom"]
        cls.ntc_32b = el19a[0x0F406 : 0x0F406 + 32]
        cls.contracts = {
            rom_id: extract_sh7058_contract_anchors(info["rom"], cls.ntc_32b)
            for rom_id, info in cls.cohort.items()
            if info["cpu_tag"].startswith("SH7058")
        }
        cls.v22_twin = analyze_v22_raw_axis_and_twin_matrix(
            cls.cohort,
            ROOT / DEFAULT_V22_XML,
            ROOT / DEFAULT_V22_RS,
        )

    def test_v22_114_99_84_45_15_exact_census(self) -> None:
        self.assertEqual(self.v22_twin["v22_top_root_count"], 374)
        self.assertEqual(self.v22_twin["v22_114_root_count"], 114)
        self.assertEqual(len(self.v22_twin["v22_15_el13a_diff_roots"]), 15)
        self.assertEqual(self.v22_twin["v22_99_axes_count"], 99)
        self.assertEqual(self.v22_twin["v22_99_axes_mr20_any"], 84)
        self.assertEqual(self.v22_twin["v22_99_axes_mr20_all6"], 45)

    def test_twin_pair_exact_byte_diffs(self) -> None:
        ps = self.v22_twin["pair_byte_stats"]
        self.assertEqual(ps["el19a_vs_el13a_diff_bytes"], 3708)
        self.assertEqual(ps["el19a_vs_el13a_diff_runs"], 952)
        self.assertEqual(ps["el19a_vs_el13a_first_diff"], 0x08200)
        self.assertEqual(ps["el19a_vs_el13a_last_diff"], 0x12E37)

        self.assertEqual(ps["bb13d_vs_9ah3e_diff_bytes"], 19028)
        self.assertEqual(ps["bb13d_vs_9ah3e_diff_runs"], 4069)
        self.assertEqual(ps["bb13d_vs_9ah3e_first_diff"], 0x08200)
        self.assertEqual(ps["bb13d_vs_9ah3e_last_diff"], 0x14691)
        self.assertEqual(ps["bb13d_vs_9ah3e_identical_suffix_start"], 0x14692)

    def test_sh7058_peripheral_parity_and_ee310_boundary(self) -> None:
        sh7058_ids = [rid for rid, info in self.cohort.items() if info["cpu_tag"].startswith("SH7058")]
        self.assertEqual(len(sh7058_ids), 9)
        for rid in sh7058_ids:
            p = count_peripheral_literals(self.cohort[rid]["rom"])
            self.assertEqual(p["ADCR2"], 1, rid)
            self.assertGreaterEqual(p["TCNT7A"], 6, rid)
            self.assertGreaterEqual(p["TCNT11"], 15, rid)
            self.assertGreaterEqual(p["DCNT8A"], 5, rid)
            self.assertGreaterEqual(p["ICR0AH"], 8, rid)

        ee310 = self.cohort["EE310"]
        self.assertEqual(ee310["cpu_tag"], "SH705520N")
        self.assertEqual(ee310["bytes_len"], 524288)
        p_ee = count_peripheral_literals(ee310["rom"])
        self.assertEqual(p_ee["ADCR2"], 0)
        self.assertEqual(p_ee["DCNT8A"], 0)
        self.assertEqual(p_ee["TCNT11"], 0)

    def test_cross_rom_mode01_and_loop_contracts(self) -> None:
        el19a_c = self.contracts["EL19A"]
        self.assertEqual(el19a_c["pid_0d_pc"], 0xB909A)
        self.assertEqual(el19a_c["vss_ram"], 0xFFFF8534)
        self.assertEqual(el19a_c["vss_gate_val"], 0)
        self.assertEqual(el19a_c["spark_zero_addr"], 0x0841D)
        self.assertEqual(el19a_c["spark_zero_val"], 112)
        self.assertEqual(el19a_c["maf_scale_addr"], 0x08438)
        self.assertEqual(el19a_c["maf_scale_val"], 92)
        self.assertEqual(el19a_c["etc_gbr_or_ram"], 0xFFFF33DC)

        # Universal 32B 0x0F406 NTC table across all 9 SH7058 ROMs
        for rid, c in self.contracts.items():
            self.assertIsNotNone(c["ntc_0f406_32b_addr"], rid)
            self.assertIsNotNone(c["etc_gbr_or_ram"], rid)

        self.assertEqual(self.contracts["4ME6B"]["maf_scale_val"], 72)
        self.assertEqual(self.contracts["4ME6B"]["etc_gbr_or_ram"], 0xFFFF3C36)
        self.assertEqual(self.contracts["3HN8A"]["spark_zero_val"], 110)

        bb_consts = dict(self.contracts["BB13D"]["tcnt7a_consts"])
        ah_consts = dict(self.contracts["9AH3E"]["tcnt7a_consts"])
        self.assertEqual(bb_consts.get(0x08E76), 33)
        self.assertEqual(ah_consts.get(0x08E76), 1)
        self.assertEqual(bb_consts.get(0x0863C), 8)
        self.assertEqual(ah_consts.get(0x0863C), 207)

        # Standalone Qashqai SHA-256 and raw 9-byte 1TRKH1HN6 verification
        q = self.cohort["Qashqai"]
        self.assertTrue(q["decoded_sha256"].startswith("6c807348"))
        self.assertEqual(q["fid_raw"], "1TRKH1HN6")
        self.assertEqual(q["rom"][0x06F09 : 0x06F09 + 10], b"1TRKH1HN6\x00")

    def test_cli_writes_all_outputs_into_temp_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            json_out = tmp_dir / "summary.json"
            rc = cli_main(["--out-dir", str(tmp_dir), "--json-out", str(json_out)])
            self.assertEqual(rc, 0)
            summary = json.loads(json_out.read_text(encoding="utf-8"))
            self.assertEqual(summary["v22_114"], 114)
            self.assertEqual(summary["v22_99_axes"], 99)
            for fname in (
                "EL19A_MR18_MR20_LOOP1_TO_LOOP4_CLOSURE_BREAKTHROUGH_V1.md",
                "EL19A_MR18_MR20_OBD_ADC_HARDWARE_MAP_V1.tsv",
                "EL19A_MR18_MR20_TWIN_MATRIX_V22_RAW_AXIS_MR20_V1.tsv",
                "EL19A_MR18_MR20_CROSS_ROM_CONTRACT_COMPARISON_V1.tsv",
            ):
                p = tmp_dir / fname
                self.assertTrue(p.exists(), fname)
                self.assertGreater(p.stat().st_size, 0, fname)


if __name__ == "__main__":
    unittest.main()
