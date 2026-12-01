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

import export_reader_trace_batch as batch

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


class ReaderTraceBatchTests(unittest.TestCase):
    def make_call(self, table=0x0E580, pc=0x28990, helper=0x22DF8, q=None, dests=None):
        return {
            "table": table,
            "call_pc": pc,
            "helper": helper,
            "helper_kind": "2D_IMPL",
            "call_form": "indirect_jsr",
            "call_instruction": 0x460B,
            "call_instruction_hex": "0x460B",
            "target_load_pc": 0x2896C,
            "target_register": 6,
            "q_inputs": q or ["r6<-FFFF84B8"],
            "dests": dests or [],
            "resolution_status": "candidate_r4_pointer_inside_inferred_calibration_window_and_extent_in_bounds",
        }

    def test_normalize_address(self):
        self.assertEqual(batch.normalize_address(0x9B2E), "0x09B2E")
        self.assertEqual(batch.normalize_address("0x9b2e"), "0x09B2E")
        self.assertEqual(batch.normalize_address("9B2E"), "0x09B2E")

    def test_per_call_records_preserve_multiplicity(self):
        export_scan = {"calls": [self.make_call(pc=0x28990), self.make_call(pc=0x28992)]}
        target_index = {"0x0E580": {"address": "0x0E580", "candidate_id": "cand-1"}}
        catalog_index = {"0x0E580": {"address": "0x0E580", "evidence_tier": "Query-Traced"}}
        recon_index = {
            "0x00028990": [{"call_pc": "0x28990", "inventory_row_present": "YES", "match_classification": "EXACT_PC_MATCH"}],
            "0x00028992": [{"call_pc": "0x28992", "inventory_row_present": "NO", "match_classification": "EXPORT_PC_ABSENT_FROM_INVENTORY"}],
        }
        records = batch.build_per_call_records(export_scan, target_index, catalog_index, recon_index)
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["target_ea"], "0x0E580")
        self.assertEqual(records[0]["inventory_join_status"], "MATCHED")
        self.assertEqual(records[1]["inventory_join_status"], "INVENTORY_PC_ABSENT")
        self.assertEqual(len({r["call_pc"] for r in records}), 2)

    def test_per_call_record_has_no_target_for_unresolved_call(self):
        export_scan = {"calls": [self.make_call(table=None, pc=0x47386)]}
        records = batch.build_per_call_records(export_scan, {}, {}, {})
        self.assertEqual(len(records), 1)
        self.assertIsNone(records[0]["target_ea"])
        self.assertEqual(records[0]["target_join_status"], "NO_TARGET_CANDIDATE")
        self.assertIn("target candidate missing for table address", records[0]["unresolved_boundary"])

    def test_index_joins_preserve_call_multiplicity(self):
        records = [
            {"record_id": "RTB-000001", "target_ea": "0x0E580", "call_pc": "0x00028990", "helper_ea": "0x00022DF8", "helper_kind": "2D_IMPL", "call_form": "indirect_jsr", "call_instruction": "0x460B", "target_load_pc": "0x0002896C", "target_register": 6, "resolution_status": "x", "index_join_status": "MATCHED", "target_join_status": "MATCHED", "inventory_join_status": "MATCHED"},
            {"record_id": "RTB-000002", "target_ea": "0x0E580", "call_pc": "0x00028992", "helper_ea": "0x00022DF8", "helper_kind": "2D_IMPL", "call_form": "indirect_jsr", "call_instruction": "0x460B", "target_load_pc": "0x0002896C", "target_register": 6, "resolution_status": "x", "index_join_status": "MATCHED", "target_join_status": "MATCHED", "inventory_join_status": "INVENTORY_PC_ABSENT"},
        ]
        target_index = {"0x0E580": {"address": "0x0E580", "candidate_id": "cand-1", "structural_status": "HIGH", "semantic_status": "UNRESOLVED"}}
        catalog_index = {"0x0E580": {"address": "0x0E580", "evidence_tier": "Query-Traced", "catalog_helper_or_reader": "sub_22DF8", "traced_reader_sites": "site", "traced_query_inputs": "q", "traced_dest_ram": "dest", "dest_downstream_read_count": "1"}}
        joins = batch.build_index_joins(records, target_index, catalog_index)
        self.assertEqual(len(joins), 2)
        self.assertEqual(joins[0]["record_id"], "RTB-000001")
        self.assertEqual(joins[1]["record_id"], "RTB-000002")
        self.assertEqual(joins[0]["catalog_row_present"], "YES")
        self.assertEqual(joins[0]["multiplicity_preserved"], "YES")

    def test_denominator_reconciliation_preserves_inventory_multiplicity(self):
        target_rows = [{"address": "0x0E580", "candidate_id": "cand-1"}]
        export_scan = {"calls": [self.make_call(pc=0x28990)]}
        recon_rows = [
            {"call_pc": "0x28990", "export_row_present": "YES", "inventory_row_present": "YES", "match_classification": "EXACT_PC_MATCH", "inventory_base": "0x0E580", "inventory_end_exclusive": "0x0E588", "inventory_extent_bytes": "8", "inventory_storage_type": "uint8", "inventory_payload_sha256": "abc", "inventory_shared_call_pc": "", "inventory_other_dynamic_table_bases_at_call": "", "inventory_instruction": "jsr", "inventory_pointer_relation_class": "exact", "inventory_comparison_helper_ea": "0x22DF8", "export_helper": "0x22DF8", "export_helper_kind": "2D_IMPL", "export_table": "0x0E580", "export_resolution_status": "resolved", "discrepancy_notes": ""},
            {"call_pc": "0x28990", "export_row_present": "YES", "inventory_row_present": "YES", "match_classification": "EXACT_PC_MATCH", "inventory_base": "0x0E588", "inventory_end_exclusive": "0x0E590", "inventory_extent_bytes": "8", "inventory_storage_type": "uint8", "inventory_payload_sha256": "def", "inventory_shared_call_pc": "shared", "inventory_other_dynamic_table_bases_at_call": "0x0E580", "inventory_instruction": "jsr", "inventory_pointer_relation_class": "exact", "inventory_comparison_helper_ea": "0x22DF8", "export_helper": "0x22DF8", "export_helper_kind": "2D_IMPL", "export_table": "0x0E580", "export_resolution_status": "resolved", "discrepancy_notes": "KNOWN_SHARED_PC"},
        ]
        catalog_rows = [{"address": "0x0E580", "evidence_tier": "Query-Traced"}]
        denominator = batch.build_denominator_reconciliation(target_rows, export_scan, recon_rows, catalog_rows)
        self.assertEqual(len(denominator), 2)
        self.assertEqual(denominator[0]["target_candidate_present"], "YES")
        self.assertEqual(denominator[1]["catalog_row_present"], "YES")
        self.assertEqual(denominator[1]["multiplicity_note"], "shared")

    def test_cache_key_deterministic(self):
        self.assertEqual(batch.cache_key("A", "B", "C"), batch.cache_key("A", "B", "C"))
        self.assertNotEqual(batch.cache_key("A", "B", "C"), batch.cache_key("A", "B", "D"))

    def test_cache_analysis_per_rom_function(self):
        class FakeIndex:
            @staticmethod
            def full_rom_analysis(code_lines, rom, catalog_rows, mmio):
                return ([], {"f1": [("0x1", "f1")]}, {"f1": [("0x2", "f1")]}, {"0x0E580": [{"reader_pc": 0x28990, "func": "f1", "helper": "sub_22DF8", "q_inputs": [], "dests": []}]})
        original = batch.build_static_indices
        try:
            batch.build_static_indices = FakeIndex
            cache = batch.cache_analysis_per_rom_function(b"rom", ["line"], [{"address": "0x0E580"}], rom_sha256="a" * 64, listing_sha256="b" * 64, catalogue_sha256="c" * 64)
            self.assertEqual(cache["analysis"]["function_count"], 1)
            self.assertEqual(cache["analysis"]["per_function"]["f1"]["call_count"], 1)
            self.assertEqual(cache["analysis"]["target_count"], 1)
        finally:
            batch.build_static_indices = original

    def test_unresolved_cases_preserved(self):
        records = [
            {"record_id": "RTB-000001", "target_ea": None, "target_join_status": "NO_TARGET_CANDIDATE", "inventory_join_status": "INVENTORY_PC_ABSENT", "call_pc": "0x00047386", "helper_ea": None},
        ]
        cases = batch.build_unresolved_cases(records, [], set(), {})
        self.assertEqual(len(cases), 2)
        self.assertEqual({c["case_id"] for c in cases}, {"EXPORT_CALL_WITHOUT_TARGET_CANDIDATE", "EXPORT_CALL_PC_ABSENT_FROM_84PC_INVENTORY"})
