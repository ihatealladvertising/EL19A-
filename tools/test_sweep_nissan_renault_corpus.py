"""Regression tests for Unified Nissan 541-ROM/320-XML, 12-SH7058 Contract, and Renault RD89C000 Sweep."""
from __future__ import annotations

import csv
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from sweep_nissan_renault_corpus import (  # noqa: E402
    SCHEMA,
    main as cli_main,
)


class SweepNissanRenaultCorpusTest(unittest.TestCase):
    _tmp: tempfile.TemporaryDirectory[str]
    tmp_dir: Path
    summary: dict

    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.TemporaryDirectory()
        cls.tmp_dir = Path(cls._tmp.name)
        json_out = cls.tmp_dir / "summary.json"
        rc = cli_main(["--out-dir", str(cls.tmp_dir), "--json-out", str(json_out)])
        if rc != 0:
            raise RuntimeError(f"CLI sweep failed with rc={rc}")
        cls.summary = json.loads(json_out.read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmp.cleanup()

    def test_outputs_written_and_schema(self) -> None:
        self.assertEqual(self.summary["schema"], SCHEMA)
        expected_outputs = (
            "NISSAN_RENAULT_CORPUS_AUTO_DEF_SWEEP_V1.md",
            "EL19A_V22_541ROM_319XML_TRANSITIVE_LEADS_V1.tsv",
            "SH7058_EXTENDED_MODE01_HW_CONTRACT_V1.tsv",
            "RENAULT_RD89C000_KANGOO_EMS3110_EL19A_LEADS_V1.tsv",
            "NISSAN_RENAULT_CORPUS_AUTO_DEF_SWEEP_V1.manifest.json",
        )
        for fname in expected_outputs:
            p = self.tmp_dir / fname
            self.assertTrue(p.exists(), fname)
            self.assertGreater(p.stat().st_size, 0, fname)

        md_text = (self.tmp_dir / "NISSAN_RENAULT_CORPUS_AUTO_DEF_SWEEP_V1.md").read_text(encoding="utf-8")
        self.assertIn("DONOR_HYPOTHESIS_ONLY", md_text)
        self.assertIn("12/12", md_text)
        self.assertIn(f"{self.summary['meta_541']['total_xml_docs_scanned']} XMLs", md_text)

        manifest = json.loads((self.tmp_dir / expected_outputs[-1]).read_text(encoding="utf-8"))
        self.assertEqual(manifest["schema"], "nissan-corpus-auto-def-sweep-manifest-v1")
        self.assertEqual(manifest["target"]["decoded_rom_sha256"], self.summary["target_rom_sha256"])
        self.assertEqual(manifest["evidence_policy"]["target_proof"], False)
        self.assertEqual(manifest["evidence_policy"]["semantic_equivalence_asserted"], False)
        output_by_name = {Path(row["path"]).name: row for row in manifest["outputs"]}
        lead_name = "EL19A_V22_541ROM_319XML_TRANSITIVE_LEADS_V1.tsv"
        lead_path = self.tmp_dir / lead_name
        self.assertEqual(
            output_by_name[lead_name]["sha256"],
            hashlib.sha256(lead_path.read_bytes()).hexdigest(),
        )
    def test_541rom_baseline_plus_q1ja93a_320xml_and_1tv1b_transitive_joins(self) -> None:
        m = self.summary["meta_541"]
        # Pin the current repository corpus sweep total. The expanded linked
        # XML corpus now contributes 156,169 541-profile rows across 322 docs.
        self.assertEqual(m["total_541_rows"], 156169)
        self.assertEqual(m["external_fids_541"], 116)
        self.assertEqual(m["external_sh7058_fids_541"], 52)
        self.assertGreaterEqual(m["total_xml_docs_scanned"], 320)
        self.assertEqual(m["linked_external_xml_docs"], 75)
        self.assertEqual(m["external_xml_labeled_hash_keys"], 206)

        v = self.summary["v22_summary"]
        self.assertEqual(v["nontrivial_items_tested"], 292)
        self.assertEqual(v["nontrivial_raw_items"], 213)
        self.assertEqual(v["nontrivial_raw_with_541_hits"], 118)
        self.assertEqual(v["nontrivial_raw_with_ext_xml_names"], 6)
        self.assertEqual(v["nontrivial_raw_with_1tv1b_exact"], 32)
        self.assertEqual(v["tier_counts"]["LOCKED_MULTI_KEY_HIGH_CONFIDENCE"], 6)

        rows_by_addr: dict[str, dict[str, str]] = {}
        with (self.tmp_dir / "EL19A_V22_541ROM_319XML_TRANSITIVE_LEADS_V1.tsv").open("r", encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                rows_by_addr[r["addr"]] = r

        self.assertIn("Unburned Gas Density Table", rows_by_addr["0x0DFFA"]["external_xml_names"])
        self.assertIn("Dwell Battery Table", rows_by_addr["0x0E708"]["external_xml_names"])
        self.assertIn("mTDWLVB", rows_by_addr["0x0E708"]["v6_or_cf48d_or_m4r"])
        self.assertIn("High Coolant Temperature Increase Compensation Table", rows_by_addr["0x0EA90"]["external_xml_names"])
        self.assertIn("Throttle Flow Potential Table (High Flow-Quantity)", rows_by_addr["0x12C7E"]["external_xml_names"])
        self.assertIn("mTTQH0STH", rows_by_addr["0x12C7E"]["juke_1tv1b_exact"])
        self.assertIn("Throttle Flow Potential Table 2", rows_by_addr["0x12CBE"]["external_xml_names"])
        self.assertIn("mTTQH0ST", rows_by_addr["0x12CBE"]["juke_1tv1b_exact"])
        self.assertIn("Target Throttle Valve Opening Table (Trustful)", rows_by_addr["0x12D58"]["external_xml_names"])
        self.assertIn("mTTGTVO", rows_by_addr["0x12D58"]["v6_or_cf48d_or_m4r"])
        self.assertIn("mMTFDD.X_AXIS", rows_by_addr["0x129AE"]["juke_1tv1b_exact"])

    def test_extended_12_sh7058_contracts_and_ee310_boundary(self) -> None:
        self.assertEqual(self.summary["sh7058_count"], 12)
        self.assertEqual(self.summary["sh7058_ntc_count"], 12)

        with (self.tmp_dir / "SH7058_EXTENDED_MODE01_HW_CONTRACT_V1.tsv").open("r", encoding="utf-8") as f:
            by_id = {r["rom_id"]: r for r in csv.DictReader(f, delimiter="\t")}

        self.assertEqual(len(by_id), 13)
        sh7058_rows = [r for r in by_id.values() if r["cpu_tag"].startswith("SH7058")]
        self.assertEqual(len(sh7058_rows), 12)
        for r in sh7058_rows:
            self.assertEqual(r["adcr2_hits"], "1", r["rom_id"])
            self.assertTrue(r["ntc_0f406_32b_addr"].startswith("0x"), r["rom_id"])

        self.assertEqual(by_id["EE310"]["adcr2_hits"], "0")
        self.assertEqual(by_id["EE310"]["ntc_0f406_32b_addr"], "")

        self.assertEqual(by_id["EM43A"]["pid_0d_pc"], "0x35E80")
        self.assertEqual(by_id["EM43A"]["ntc_0f406_32b_addr"], "0x0F0A6")
        self.assertEqual(by_id["EM43A"]["spark_zero_val"], "112")
        self.assertEqual(by_id["EM43A"]["maf_scale_val"], "92")

        self.assertEqual(by_id["1JF51A"]["ntc_0f406_32b_addr"], "0x0F438")
        self.assertEqual(by_id["1JF51A"]["spark_zero_val"], "110")
        self.assertEqual(by_id["1JF51A"]["maf_scale_val"], "105")
        self.assertEqual(by_id["1JF51A"]["pid_4c_gbr"], "0xFFFF3EA0")

        self.assertEqual(by_id["1TV1B"]["ntc_0f406_32b_addr"], "0x12A52")
        self.assertEqual(by_id["1TV1B"]["spark_zero_val"], "110")
        self.assertEqual(by_id["1TV1B"]["maf_scale_val"], "94")
        self.assertEqual(by_id["1TV1B"]["pid_4c_gbr"], "0xFFFF3A80")

    def test_renault_rd89c000_kangoo_extraction_and_nonlinear_leads(self) -> None:
        st = self.summary["rd89_stats"]
        self.assertEqual(st["kangoo_header_id"], "CARD89C0RD89C00010208859")
        self.assertEqual(st["rd89_total_symbols"], 15009)
        self.assertEqual(st["rd89_functions"], 783)
        self.assertEqual(st["rd89_extracted_ok"], 5969)
        self.assertEqual(st["rd89_nonlinear_curves"], 315)
        self.assertEqual(st["leads_r_ge_0995"], 63)
        self.assertEqual(st["leads_raw_v22"], 62)
        self.assertEqual(st["leads_also_in_m4r"], 59)
        self.assertEqual(st["unique_el19a_raw_addrs_matched"], 31)
        self.assertEqual(st["megane_valeo_ols_bytes"], 5909929)

        with (self.tmp_dir / "RENAULT_RD89C000_KANGOO_EMS3110_EL19A_LEADS_V1.tsv").open("r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f, delimiter="\t"))

        self.assertEqual(len(rows), 63)
        self.assertEqual(rows[0]["el19a_addr"], "0x0E8B0")
        self.assertEqual(rows[0]["rd89_symbol"], "Ctp_tco_pinj_fim")
        self.assertEqual(rows[0]["in_m4r_rd96c000"], "True")
        for r in rows:
            self.assertEqual(r["disposition"], "DONOR_HYPOTHESIS_ONLY")
            self.assertGreaterEqual(float(r["pearson_r"]), 0.995)


if __name__ == "__main__":
    unittest.main()
