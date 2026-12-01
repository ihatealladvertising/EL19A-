#!/usr/bin/env python3
"""Regression tests for WO70099 static-flow batch exporter."""
from __future__ import annotations

import hashlib
import json
import pathlib
import shutil
import sys
import tempfile
import unittest

TESTS_DIR = pathlib.Path(__file__).resolve().parent
TOOLS_DIR = TESTS_DIR.parent / "tools"
REPO_ROOT = TOOLS_DIR.parent
for _d in (str(TOOLS_DIR), str(REPO_ROOT), str(REPO_ROOT / "lib")):
    if _d not in sys.path:
        sys.path.insert(0, _d)

from export_reader_trace_static_flow import (
    ProductionExportError,
    run_export,
)

ROM_PATH = REPO_ROOT / "VERSA f501.bin"
LISTING_ARCHIVE = (
    REPO_ROOT
    / "EVIDENCE"
    / "EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip"
)
CATALOGUE_PATH = REPO_ROOT / "CALIBRATIONS" / "discovered_tables_catalog.csv"

ROM_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"
LISTING_SHA256 = "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549"


class StaticFlowBatchTests(unittest.TestCase):
    """End-to-end exporter regression tests using pinned EL19A inputs."""

    def setUp(self):
        self.temp_dir = pathlib.Path(tempfile.mkdtemp(prefix="reader-trace-batch-test-"))

    def _run_10f8a_no_golden_graph(self):
        return run_export(
            rom_path=ROM_PATH,
            archive_path=LISTING_ARCHIVE,
            catalogue_path=CATALOGUE_PATH,
            output_dir=self.temp_dir,
            target_ea=0x10F8A,
            required_call_pc=0x648D8,
            required_helper="sub_22FAC",
            required_query_origin=None,
            expected_call_bytes=bytes.fromhex("42 0B"),
            base_graph_name=None,
            output_prefix="EL19A_F501_10F8A",
            work_order_id="WO70099",
            record_call_site_validation=True,
            no_golden_graph=True,
        )

    def _run_0f10e_with_golden_graph(self):
        golden_src = (
            REPO_ROOT
            / "EVIDENCE"
            / "READER_TRACE_V0_1"
            / "EL19A_F501_0F10E.reader_trace.json"
        )
        golden_dst = self.temp_dir / golden_src.name
        shutil.copy2(golden_src, golden_dst)
        return run_export(
            rom_path=ROM_PATH,
            archive_path=LISTING_ARCHIVE,
            catalogue_path=CATALOGUE_PATH,
            output_dir=self.temp_dir,
            target_ea=0x0F10E,
            required_call_pc=0x85B2E,
            required_helper="sub_22E10",
            required_query_origin="r5<-FFFF84B8",
            expected_call_bytes=bytes.fromhex("42 0B"),
            base_graph_name=golden_src.name,
            output_prefix="EL19A_F501_0F10E",
            work_order_id="WO70099",
            record_call_site_validation=True,
            no_golden_graph=False,
        )

    def test_10f8a_extraction_without_golden_graph_passes(self):
        result = self._run_10f8a_no_golden_graph()
        manifest = result["manifest"]
        self.assertEqual(manifest["status"], "PASS")
        self.assertEqual(result["target_per_call_row_count"], 5)
        selected = result["selected_call"]
        self.assertEqual(selected["reader_pc"], "0x648D8")
        self.assertEqual(selected["helper"], "sub_22FAC")
        self.assertEqual(selected["q_inputs"], [])
        self.assertEqual(len(selected["dests"]), 1)
        dest = selected["dests"][0]
        self.assertEqual(dest["ram_ea"], "0xFFFF170C")
        self.assertTrue(dest["is_tainted"])

        calls_path = pathlib.Path(result["per_call_json_path"])
        manifest_path = pathlib.Path(result["manifest_path"])
        self.assertTrue(calls_path.is_file())
        self.assertTrue(manifest_path.is_file())
        enriched = pathlib.Path(result["production_enriched_graph_path"])
        self.assertFalse(enriched.is_file())

        manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertTrue(manifest_data["graph_validation"]["no_golden_graph"])
        self.assertFalse(manifest_data["graph_validation"]["base_fixture_preserved"])
        self.assertIsNone(manifest_data["output"]["production_enriched_graph_sha256"])

    def test_0f10e_extraction_with_golden_graph_passes(self):
        result = self._run_0f10e_with_golden_graph()
        manifest = result["manifest"]
        self.assertEqual(manifest["status"], "PASS")
        self.assertEqual(result["target_per_call_row_count"], 1)
        selected = result["selected_call"]
        self.assertEqual(selected["reader_pc"], "0x85B2E")
        self.assertEqual(selected["helper"], "sub_22E10")
        self.assertEqual(selected["q_inputs"], ["r5<-FFFF84B8"])

        enriched = pathlib.Path(result["production_enriched_graph_path"])
        self.assertTrue(enriched.is_file())
        self.assertIsNotNone(result["production_enriched_graph_sha256"])

        manifest_data = json.loads(pathlib.Path(result["manifest_path"]).read_text(encoding="utf-8"))
        self.assertTrue(manifest_data["graph_validation"]["base_fixture_preserved"])
        self.assertFalse(manifest_data["graph_validation"]["no_golden_graph"])

    def test_10f8a_q_inputs_empty_is_valid(self):
        result = self._run_10f8a_no_golden_graph()
        manifest = result["manifest"]
        self.assertEqual(manifest["status"], "PASS")
        self.assertEqual(result["selected_call"]["q_inputs"], [])

    def test_zero_row_target_raises_extraction_failure(self):
        with self.assertRaises(ProductionExportError) as ctx:
            run_export(
                rom_path=ROM_PATH,
                archive_path=LISTING_ARCHIVE,
                catalogue_path=CATALOGUE_PATH,
                output_dir=self.temp_dir,
                target_ea=0xDEADBEEF,
                required_call_pc=0x1234,
                required_helper="sub_DEAD",
                required_query_origin=None,
                expected_call_bytes=bytes.fromhex("42 0B"),
                base_graph_name=None,
                output_prefix="EL19A_F501_DEADBEEF",
                work_order_id="WO70099",
                record_call_site_validation=False,
                no_golden_graph=True,
            )
        err = str(ctx.exception).lower()
        self.assertTrue(
            "indirect jsr" in err or "code record" in err,
            f"unexpected error: {ctx.exception}",
        )

    def test_wrong_call_pc_raises_extraction_failure(self):
        with self.assertRaises(ProductionExportError) as ctx:
            run_export(
                rom_path=ROM_PATH,
                archive_path=LISTING_ARCHIVE,
                catalogue_path=CATALOGUE_PATH,
                output_dir=self.temp_dir,
                target_ea=0x10F8A,
                required_call_pc=0x85B2E,
                required_helper="sub_22FAC",
                required_query_origin=None,
                expected_call_bytes=bytes.fromhex("42 0B"),
                base_graph_name=None,
                output_prefix="EL19A_F501_10F8A",
                work_order_id="WO70099",
                record_call_site_validation=False,
                no_golden_graph=True,
            )
        self.assertIn("tracker row", str(ctx.exception).lower())

    def test_wrong_helper_raises_extraction_failure(self):
        with self.assertRaises(ProductionExportError) as ctx:
            run_export(
                rom_path=ROM_PATH,
                archive_path=LISTING_ARCHIVE,
                catalogue_path=CATALOGUE_PATH,
                output_dir=self.temp_dir,
                target_ea=0x10F8A,
                required_call_pc=0x648D8,
                required_helper="sub_22E10",
                required_query_origin=None,
                expected_call_bytes=bytes.fromhex("42 0B"),
                base_graph_name=None,
                output_prefix="EL19A_F501_10F8A",
                work_order_id="WO70099",
                record_call_site_validation=False,
                no_golden_graph=True,
            )
        self.assertIn("helper mismatch", str(ctx.exception).lower())

    def test_call_site_bytes_validation(self):
        with self.assertRaises(ProductionExportError) as ctx:
            run_export(
                rom_path=ROM_PATH,
                archive_path=LISTING_ARCHIVE,
                catalogue_path=CATALOGUE_PATH,
                output_dir=self.temp_dir,
                target_ea=0x10F8A,
                required_call_pc=0x648D8,
                required_helper="sub_22FAC",
                required_query_origin=None,
                expected_call_bytes=bytes.fromhex("00 00"),
                base_graph_name=None,
                output_prefix="EL19A_F501_10F8A",
                work_order_id="WO70099",
                record_call_site_validation=False,
                no_golden_graph=True,
            )
        self.assertIn("call-site byte mismatch", str(ctx.exception).lower())

    def test_manifest_deterministic_fields(self):
        result = self._run_10f8a_no_golden_graph()
        manifest = result["manifest"]
        self.assertEqual(manifest["rom"]["sha256"], ROM_SHA256)
        self.assertEqual(manifest["listing"]["member_sha256"], LISTING_SHA256)
        self.assertEqual(
            manifest["catalogue"]["sha256"],
            hashlib.sha256(CATALOGUE_PATH.read_bytes()).hexdigest(),
        )
        self.assertEqual(
            manifest["schema"],
            "reader-trace-static-flow-production-manifest-v0.1",
        )

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
