#!/usr/bin/env python3
"""Unit and regression tests for `tools/el19a_release2_triage.py`."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from el19a_release2_triage import (  # noqa: E402
    DEFAULT_LST_ARCHIVE,
    MISSING_15_ADDRESSES,
    _is_constant_step_ramp,
    _pearson,
    _index_crosswalk_by_sha,
    build_stage2_triage,
    decode_raw_values,
    reconstruct_cal_slice_from_lst,
    render_triage_markdown,
    render_triage_tsv,
    scan_lst_data_l_pools,
)
from reader_trace_listing_source import DEFAULT_MEMBER, ListingSourceError  # noqa: E402


class TestEl19aRelease2TriageHelpers(unittest.TestCase):
    def test_reconstruct_lst_and_pool_scanner(self) -> None:
        synthetic_lst = (
            "0000E434  00 04 0F 09 01 00 00 00 DATA .byte h'00, h'04, h'0F, h'09\n"
            "00044B24  00 00 E4 34 DATA .data.l dword_E434\n"
        ).encode("utf-8")
        slice_bytes = reconstruct_cal_slice_from_lst(synthetic_lst, limit=0x10000)
        self.assertEqual(slice_bytes[0x0E434:0x0E43C], bytes.fromhex("00040F0901000000"))
        self.assertEqual(decode_raw_values(slice_bytes[0x0E434:0x0E43C], "uint8"), [0, 4, 15, 9, 1, 0, 0, 0])

        pools = scan_lst_data_l_pools(synthetic_lst, [0x0E434, 0x0F536])
        self.assertEqual(len(pools[0x0E434]), 1)
        self.assertEqual(pools[0x0E434][0]["pool_pc"], "0x44B24")
        self.assertEqual(pools[0x0F536], [])

    def test_constant_step_ramp_and_pearson_guards(self) -> None:
        self.assertTrue(_is_constant_step_ramp([0, 3, 6, 9, 12]))
        self.assertFalse(_is_constant_step_ramp([5, 5, 5, 5]))
        self.assertFalse(_is_constant_step_ramp([0, 1, 5, 12, 21]))
        self.assertAlmostEqual(_pearson([1, 2, 3, 4], [10, 20, 30, 40]), 1.0, places=6)
        self.assertAlmostEqual(_pearson([5, 5, 5, 5], [1, 2, 3, 4]), 0.0, places=6)

    def test_sha_mismatch_fails_closed(self) -> None:
        if not DEFAULT_LST_ARCHIVE.exists():
            self.skipTest("Pinned LST archive absent")
        with tempfile.TemporaryDirectory() as tmp:
            reg_src = json.loads(
                Path(
                    "EVIDENCE/EL19A_CALIBRATION_ADDRESS_REGISTER/EL19A_CALIBRATION_ADDRESS_REGISTER_v1.json"
                ).read_text(encoding="utf-8")
            )
            for rec in reg_src["records"]:
                if rec.get("address") == "0x9B2E":
                    continue
                if rec.get("record_class") == "TARGET_CANDIDATE" and int(rec["address"], 16) == 0x0E434:
                    rec["payload_sha256"] = "0" * 64
                    break
            bad_reg = Path(tmp) / "bad_register.json"
            bad_reg.write_text(json.dumps(reg_src), encoding="utf-8")
            with self.assertRaises(ValueError):
                build_stage2_triage(
                    register_json=bad_reg,
                    ren_zip=None,
                    gtr_ols=None,
                    m4r_a2l=None,
                    m4r_s19=None,
                    stage1_xml_inputs=(),
                )


class TestCompressedCrosswalkReader(unittest.TestCase):
    def test_reads_compressed_xml_payload_crosswalk_by_hash(self) -> None:
        import gzip

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "nissan_xml_table_payload_crosswalk.tsv.gz"
            fields = [
                "crosswalk_id", "payload_sha256", "counterpart_payload_sha256",
                "xml_source_path", "xml_ecuid", "table_name", "storageaddress_hex",
            ]
            with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t", lineterminator="\n")
                writer.writeheader()
                writer.writerow({
                    "crosswalk_id": "XW:1",
                    "payload_sha256": "a" * 64,
                    "counterpart_payload_sha256": "b" * 64,
                    "xml_source_path": "donor.xml",
                    "xml_ecuid": "FID_TEST",
                    "table_name": "Test table",
                    "storageaddress_hex": "0x01000",
                })
            result = _index_crosswalk_by_sha(path)
            self.assertEqual(len(result["a" * 64]), 1)
            self.assertEqual(len(result["b" * 64]), 1)
            self.assertEqual(result["a" * 64][0]["crosswalk_id"], "XW:1")


class TestStage2PinnedRepositoryTriage(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not DEFAULT_LST_ARCHIVE.exists():
            cls.payload = None
            return
        cls.payload = build_stage2_triage(
            # Exercise real Stage-1 XMLs, local donor ROMs, and M4R cross-arch if present
        )

    def setUp(self) -> None:
        if self.payload is None:
            self.skipTest("Pinned LST archive absent")

    def test_all_15_missing_tables_reconciled_and_partitioned(self) -> None:
        counts = self.payload["counts"]
        self.assertEqual(counts["tables_total"], 15)
        self.assertEqual(counts["in_release1_conservative_xml"], 0)
        self.assertEqual(counts["in_wo65325_provisional_tiered_xml"], 1)
        self.assertEqual(counts["direct_pool_literal_count"], 11)
        self.assertEqual(counts["offset_or_indexed_count"], 4)
        self.assertEqual(
            counts["by_triage_bucket"],
            {
                "ACTIVE_CURVE_EXPLICIT_AXIS": 2,
                "ACTIVE_CURVE_IMPLICIT_AXIS": 4,
                "CONSTANT_INDEX_STUB_DEFER": 1,
                "INDEXED_BANK_HOLD_REVIEW": 1,
                "LINKED_RECIPROCAL_PAIR": 2,
                "TWIN_OR_COMPANION_OF_RELEASE1": 5,
            },
        )
        addrs = [int(e["address"], 16) for e in self.payload["tables"]]
        self.assertEqual(tuple(addrs), MISSING_15_ADDRESSES)

    def test_epistemic_separation_preserved(self) -> None:
        for entry in self.payload["tables"]:
            self.assertEqual(entry["target_proof"]["evidence_class"], "target_proof")
            self.assertTrue(entry["target_proof"]["is_target_proof"])
            self.assertEqual(entry["donor"]["evidence_class"], "donor")
            self.assertFalse(entry["donor"]["is_target_proof"])
            self.assertEqual(entry["cross_arch_donor"]["evidence_class"], "cross_arch_donor")
            self.assertFalse(entry["cross_arch_donor"]["sh705x_compatible"])
            self.assertFalse(entry["cross_arch_donor"]["is_target_proof"])

    def test_specific_critical_dispositions(self) -> None:
        by_addr = {e["address"]: e for e in self.payload["tables"]}

        # 0x0DAB6: HOLD bank 0 preceding 0x0DAD6 under GBR=0xFFFF85C4
        t_dab6 = by_addr["0x0DAB6"]
        self.assertEqual(t_dab6["release2_disposition"], "HOLD_STRUCTURAL_CONFLICT_BANK0")
        self.assertEqual(t_dab6["target_proof"]["gbr_base"], "0xFFFF85C4")
        self.assertEqual(t_dab6["target_proof"]["direct_pool_literals"], [])
        self.assertEqual(t_dab6["target_proof"]["base_pool_literals"][0]["pool_pc"], "0x43660")

        # 0x0DE6E: constant-step ramp ambiguity guard
        t_de6e = by_addr["0x0DE6E"]
        self.assertEqual(t_de6e["release2_disposition"], "READY_RELEASE2_LINKED_PAIR")
        if self.payload["pinned_sources"]["local_sh705x_donor_roms"]:
            self.assertEqual(t_de6e["donor"]["ambiguity_flag"], "AMBIGUOUS_CONSTANT_STEP_RAMP")

        # 0x102FC: closes WO65813/WO65825 undocumented-reader gap
        t_102fc = by_addr["0x102FC"]
        self.assertEqual(t_102fc["target_proof"]["caller_function"], "sub_39FC8")
        self.assertEqual(t_102fc["target_proof"]["axis_addr_hex"], "0x112CA")
        self.assertEqual(t_102fc["target_proof"]["call_pcs"], ["0x3A07E", "0x3A090"])

        # 0x10CC2: present in WO65325 provisional tiered XML, paired with 0x10CE2
        t_10cc2 = by_addr["0x10CC2"]
        self.assertTrue(t_10cc2["target_proof"]["local_inventory_presence"]["wo65325_provisional_tiered_xml"])
        self.assertEqual(t_10cc2["target_proof"]["release1_companion_hex"], "0x10CE2")

        # 0x10FFA: constant hardcoded index-0 stub deferred
        t_10ffa = by_addr["0x10FFA"]
        self.assertEqual(t_10ffa["release2_disposition"], "DEFER_CONSTANT_INDEX_STUB")
        self.assertEqual(t_10ffa["target_proof"]["raw_values"], [65535] + [28930] * 7)

    def test_tsv_and_markdown_renderers(self) -> None:
        tsv = render_triage_tsv(self.payload)
        lines = [ln for ln in tsv.splitlines() if ln.strip()]
        self.assertEqual(len(lines), 16)
        md = render_triage_markdown(self.payload)
        self.assertIn("EPistemic boundary".lower(), md.lower())
        self.assertIn("0x102FC", md)
        self.assertIn("DEFER_CONSTANT_INDEX_STUB", md)


if __name__ == "__main__":
    unittest.main()
