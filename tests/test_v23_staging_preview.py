#!/usr/bin/env python3
"""Determinism, quarantine-isolation, and audit parity tests for V23 staging preview (WO90309/WO90310)."""
from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import v23_candidate_normalizer as norm
import v23_preview_audit as audit
import v23_staging_preview as preview


class TestV23StagingPreview(unittest.TestCase):
    def test_calibrations_dir_blocked(self) -> None:
        with self.assertRaisesRegex(ValueError, "CALIBRATIONS"):
            preview.build_v23_staging_preview(
                out_dir=ROOT / "CALIBRATIONS" / "should_fail",
                normalizer_dir=ROOT / "out/v23_staging/el19a_repro_v1",
            )

    def test_wo90358_wo90366_staging_outputs_and_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            norm_dir = tmp_path / "norm"
            out_dir = tmp_path / "wo90358_run"
            norm.run_normalizer(
                out_dir=norm_dir,
                cfg_screen_tsvs=[ROOT / "EVIDENCE/EL19A_CFG_CANDIDATE_SCREENING_V2.tsv"],
                m4r_quarantine_tsvs=[ROOT / "EVIDENCE/EL19A_M4R_V22_ABSENT_QUARANTINE_V1.tsv"],
                wo90366_inputs_tsv=ROOT / "EVIDENCE/WO90366_NEW_CALIBRATION_INPUTS.tsv",
            )
            ncfc_report_path = tmp_path / "cross_rom_fingerprints.json"
            ncfc_report_path.write_text(json.dumps({
                "schema": "nissan-sh705x-exploratory-corpus-matches-v1",
                "target_rom_sha256": norm.PINNED_TARGET_ROM_SHA256,
                "donor_source_registry": {
                    "schema": "nissan-donor-source-coverage-v1", "status": "VERIFIED",
                    "mr20_structural_reference": {
                        "status": "VERIFIED", "included_reference_count": 7,
                        "sensitivity_only_reference_count": 0,
                        "included_references": [
                            {"rom_id": "BB13D", "fid": "2TRKHB4N6"},
                            {"rom_id": "9AH3E", "fid": "2TRKHB4N6"},
                            {"rom_id": "Qashqai", "fid": "1TRKH1HN6"},
                            {"rom_id": "4ME6B", "fid": "2XHK1Q4DP"},
                            {"rom_id": "9SA1A", "fid": "5X11MUNN0"},
                            {"rom_id": "14ME6B_20180703", "fid": "2XHK1Q4DP"},
                            {"rom_id": "14ME6B_20180802", "fid": "2XHK1Q4DP"},
                        ],
                        "sensitivity_only_references": [],
                    },
                    "m4r_ems3110_relational": {
                        "status": "VERIFIED", "source_count": 2,
                        "source_keys": ["M4R-746", "M4R-712"],
                        "sources": [{"source_key": "M4R-746"}, {"source_key": "M4R-712"}],
                        "counts": {
                            "relational_records": 36797, "characteristics": 12405,
                            "measurements": 19084, "axis_pts": 574, "functions": 1476,
                        },
                        "target_join": {"rows": 11207, "target_addresses_joined": 280},
                        "axis_crosswalk": {"pair_rows": 33866, "target_axes_with_reader_context": 59},
                        "function_graph": {
                            "status": "VERIFIED", "edge_count": 35950,
                            "function_definition_edge_count": 12979,
                            "function_reference_edge_count": 8,
                        },
                        "source_inputs_verified": True,
                        "kb_loader_inputs_present": True,
                        "kb_loader_calibration_inputs": {
                            "M4R-746": {
                                "status": "SAME_PINNED_CONTAINER",
                                "kb_loader_calibration": {
                                    "path": "EVIDENCE/renault new/m4r/D9A0201653_DOSMOT.S19",
                                    "status": "PRESENT_UNPINNED",
                                },
                                "relational_calibration_path": "EVIDENCE/renault new/m4r/D9A0201653_DOSMOT.S19",
                                "same_container_path": True,
                                "calibration_container_equivalence_asserted": False,
                            },
                            "M4R-712": {
                                "status": "DIFFERENT_CALIBRATION_CONTAINER_UNRESOLVED",
                                "kb_loader_calibration": {
                                    "path": "EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_2.S19",
                                    "status": "PRESENT_UNPINNED",
                                },
                                "relational_calibration_path": "EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_BMS.ULP",
                                "same_container_path": False,
                                "calibration_container_equivalence_asserted": False,
                            },
                        },
                    },
                    "nissan_five_a2l_strata": {
                        "status": "VERIFIED", "logical_source_count": 5,
                        "sources": [
                            {"source_key": "M4R-746", "compatibility_partition": "CROSS_ARCH_DONOR"},
                            {"source_key": "M4R-712", "compatibility_partition": "CROSS_ARCH_DONOR"},
                            {"source_key": "JUKE-RFCC", "compatibility_partition": "SH7058RFCC"},
                            {"source_key": "V6-RFCC", "compatibility_partition": "SH7058RFCC"},
                            {"source_key": "V4Y713-FCC", "compatibility_partition": "SH7058FCC"},
                        ],
                    },
                },
                "ncfc_near_match_layer": {
                    "schema": "nissan-ncfc-bounded-near-match-layer-v1",
                    "target_rom_sha256": norm.PINNED_TARGET_ROM_SHA256,
                    "status": "AVAILABLE",
                    "cell_motif_geometry_query_count": 1,
                    "cell_motif_no_donor_match_candidate_count": 0,
                    "cell_motif_constant_target_count": 1,
                    "cell_motif_unavailable_due_to_coarse_donor_profile_count": 2,
                },
                "scalar_value_status_counts": {
                    "EXACT_RAW_SCALAR_VALUE_HYPOTHESIS": 1,
                    "ADJACENT_RAW_VALUE_ONLY": 1,
                    "NO_DONOR_VALUE_MATCH": 1,
                    "UNSUPPORTED_SCALAR_ADDRESS_SPACE": 1,
                },
                "ncfc_candidate_queries": [{
                    "target_candidate_id": "candidate-test",
                    "target_address_hex": "0x10100",
                    "target_address_space": None,
                    "geometry_hypothesis_id": "0x10100:G1",
                    "ncfc_federated_support": {
                        "geometry_support": {
                            "partition_match_counts": {
                                "frozen_full_geometry": {"match_count_before_cap": 2, "matches_truncated": False},
                                "live_full_geometry": {"match_count_before_cap": 1, "matches_truncated": False},
                                "independent_layout": {"match_count_before_cap": 0, "matches_truncated": False},
                            },
                            "partition_matches": {
                                "frozen_full_geometry": [{"geometry_key": ["2d_impl", "uint8", 1, "big", 4, 4, None, None]}],
                                "live_full_geometry": [{"geometry_key": ["2d_impl", "uint8", 1, "big", 4, 4, None, None]}],
                                "independent_layout": [],
                            },
                        },
                        "exact_payload_support": {
                            "xml_label_hypothesis": {
                                "candidate_names": ["Donor XML Label"],
                                "authority": "donor_xml_declaration_hypothesis",
                                "is_target_proof": False,
                            },
                        },
                    },
                }],
                "federated_structural_corpus": {
                    "external_reference_cohort_expected_geometry": {
                        "schema": "nissan-external-cohort-expected-geometry-v1",
                        "status": "AVAILABLE_CROSS_GENERATION_STRUCTURAL_ONLY",
                        "comparison_policy": "cross_generation_structural_only",
                        "target_processor_profile": "sh705822n",
                        "reference_processor_profile": "sh705828n",
                        "reference_image_count": 7,
                        "expected_geometry_count": 1,
                        "strict_geometry_present_count": 1,
                        "partial_reference_only_count": 0,
                        "not_observed_by_scanner_count": 0,
                        "insufficient_scanner_geometry_count": 0,
                        "insufficient_expected_geometry_profile_count": 1,
                        "rows": [{
                            "geometry_key": ["2d_impl", "uint8", 1, "byte", 4, 4, None, None],
                            "distinct_reference_rom_count": 2,
                            "reference_images": [{"labels": ["BB13D"]}, {"labels": ["9AH3E"]}],
                            "status_before_profile_overlap_check": "STRICT_GEOMETRY_MULTIPLE_SCANNER_LOCATIONS",
                            "strict_candidate_matches": [{
                                "candidate_id": "mr20-ref-candidate",
                                "geometry_variant_index": 1,
                                "target_address_label": "0x10300",
                                "also_matches_external_profile_count": 2,
                                "external_profile_match_is_ambiguous": True,
                            }],
                            "partial_candidate_matches": [],
                            "strict_candidate_profile_overlap_match_count": 1,
                        }],
                    },
                },
                "cell_motif_matches": [{
                    "target_candidate_id": "candidate-cell",
                    "target_address_hex": "0x10400",
                    "geometry_hypothesis_id": "0x10400:G1",
                    "match_basis": "dimension_preserving_16_cell_neighbour_motif",
                    "matches": [{
                        "cell_motif_score": 0.992,
                        "pattern_classification": "strong_cell_motif_hypothesis",
                        "source": {
                            "name": "MR20 4x4 donor",
                            "source_id": "BB13D",
                            "source_rom_sha256": "b" * 64,
                        },
                    }],
                }],
                "scalar_value_matches": [{
                    "target_address_hex": "0x10500",
                    "target_address_space": "rom_ea",
                    "target_usage_class": "scalar_compare",
                    "target_storage": "uint8",
                    "target_raw_value": 17,
                    "target_value_preview_field": "u8_preview",
                    "status": "EXACT_RAW_SCALAR_VALUE_HYPOTHESIS",
                    "exact_value_match_count_before_cap": 1,
                    "adjacent_value_match_count_before_cap": 1,
                    "exact_matches": [{
                        "name": "Donor scalar exact",
                        "source_id": "BB13D",
                        "raw_value_delta": 0,
                    }],
                    "adjacent_value_matches": [{
                        "name": "Donor scalar adjacent",
                        "source_id": "9AH3E",
                        "raw_value_delta": 1,
                    }],
                }],
                "shape_only_matches": [{
                    "target_address_hex": "0x10200",
                    "geometry_hypothesis_id": "0x10200:G1",
                    "matches": [{
                        "pearson_r": 0.9812,
                        "slope_sign_agreement": 0.9,
                        "pattern_classification": "near_shape_pattern",
                        "source": {"name": "Donor Shape Label", "source_id": "SH7058-DONOR"},
                    }],
                }],
            }, sort_keys=True), encoding="utf-8")
            manifest = preview.build_v23_staging_preview(
                out_dir=out_dir,
                normalizer_dir=norm_dir,
                wo90358_mode=True,
                ncfc_candidate_match_report_path=ncfc_report_path,
            )
            self.assertTrue(manifest["wo90358_mode"])
            self.assertEqual(manifest["el91a_status"], "DEFERRED_MISSING_EL91A_PACKAGE")
            self.assertEqual(manifest["ncfc_candidate_report_status"], "ATTACHED_READ_ONLY")
            self.assertEqual(manifest["ncfc_candidate_query_count"], 1)
            self.assertEqual(manifest["ncfc_cell_motif_match_candidate_count"], 1)
            self.assertEqual(manifest["ncfc_cell_motif_geometry_query_count"], 1)
            self.assertEqual(manifest["ncfc_cell_motif_constant_target_count"], 1)
            self.assertEqual(manifest["ncfc_cell_motif_unavailable_due_to_coarse_donor_profile_count"], 2)
            self.assertEqual(manifest["ncfc_scalar_candidate_count"], 1)
            self.assertEqual(manifest["ncfc_scalar_value_status_counts"]["NO_DONOR_VALUE_MATCH"], 1)
            self.assertEqual(manifest["ncfc_donor_source_registry_status"], "VERIFIED")
            self.assertEqual(manifest["ncfc_mr20_included_reference_count"], 7)
            self.assertEqual(manifest["ncfc_mr20_sensitivity_only_reference_count"], 0)
            self.assertEqual(manifest["ncfc_m4r_source_count"], 2)
            self.assertEqual(manifest["ncfc_m4r_characteristic_count"], 12405)
            self.assertEqual(manifest["ncfc_m4r_function_graph_status"], "VERIFIED")
            self.assertEqual(manifest["ncfc_m4r_function_definition_edge_count"], 12979)
            self.assertTrue(manifest["ncfc_m4r_source_inputs_verified"])
            self.assertTrue(manifest["ncfc_m4r_kb_loader_inputs_present"])
            self.assertEqual(
                set(manifest["ncfc_m4r_kb_loader_file_statuses"].values()),
                {"PRESENT_UNPINNED"},
            )
            self.assertEqual(
                manifest["ncfc_m4r_kb_loader_calibration_statuses"]["M4R-712"],
                "DIFFERENT_CALIBRATION_CONTAINER_UNRESOLVED",
            )
            self.assertIn(
                "D96C002553_B_ED_BMS.ULP",
                manifest["ncfc_m4r_kb_loader_calibration_paths"]["M4R-712"]["relational_path"],
            )
            self.assertIn("ncfc_candidate_match_report", manifest["inputs"])
            self.assertEqual(manifest["counts"]["new_tables_added"], 4)
            self.assertEqual(manifest["counts"]["preview_roots"], 378)
            self.assertEqual(manifest["counts"]["preview_axes"], 385)
            validation = json.loads((out_dir / "validation_report.json").read_text(encoding="utf-8"))
            self.assertTrue(validation["passed"], validation["failures"])
            with (out_dir / "fingerprint_match_report.tsv").open("r", encoding="utf-8", newline="") as fh:
                fingerprint_rows = list(csv.DictReader(fh, delimiter=chr(9)))
            ncfc_rows = [row for row in fingerprint_rows if row.get("fingerprint_id", "").startswith(("NCFC-", "TEMPLATE-", "MR20-", "M4R-", "NISSAN-", "CELL-MOTIF-", "SCALAR-"))]
            self.assertGreaterEqual(len(ncfc_rows), 4)
            self.assertTrue(all(row.get("object_address") == "" for row in ncfc_rows))
            mr20_population = next(row for row in ncfc_rows if row.get("fingerprint_id") == "MR20-REFERENCE-POPULATION")
            self.assertEqual(mr20_population["status"], "VERIFIED")
            self.assertIn("included_rom_ids=BB13D,9AH3E,Qashqai,4ME6B,9SA1A,14ME6B_20180703,14ME6B_20180802", mr20_population["note"])
            self.assertIn("sensitivity_only_count=0", mr20_population["note"])
            self.assertIn("3HN8A is HR12DE and outside the MR20 cohort", mr20_population["note"])
            m4r_coverage = next(row for row in ncfc_rows if row.get("fingerprint_id") == "M4R-RELATIONAL-EVIDENCE-COVERAGE")
            self.assertEqual(m4r_coverage["status"], "VERIFIED")
            self.assertIn("relational_records=36797", m4r_coverage["note"])
            self.assertIn("function_def_edges=12979", m4r_coverage["note"])
            self.assertIn("M4R-712:DIFFERENT_CALIBRATION_CONTAINER_UNRESOLVED:file=PRESENT_UNPINNED", m4r_coverage["note"])
            self.assertIn("D96C002553_B_ED_BMS.ULP", m4r_coverage["note"])
            self.assertIn("D96C002553_B_ED_2.S19", m4r_coverage["note"])
            five_a2l = next(row for row in ncfc_rows if row.get("fingerprint_id") == "NISSAN-FIVE-A2L-STRATA")
            self.assertEqual(five_a2l["status"], "VERIFIED")
            self.assertIn("V4Y713-FCC:SH7058FCC", five_a2l["note"])
            self.assertTrue(any(row.get("status") == "UNMAPPED_CANDIDATE_NOT_V23_OBJECT" for row in ncfc_rows))
            self.assertTrue(any(row.get("status") == "DONOR_LABEL_ONLY_NOT_TARGET_NAME" for row in ncfc_rows))
            self.assertTrue(any(row.get("status") == "DONOR_SHAPE_HYPOTHESIS_ONLY" for row in ncfc_rows))
            self.assertTrue(any(row.get("fingerprint_id") == "MR20-EXTERNAL-REFERENCE-COHORT" and row.get("status") == "AVAILABLE_CROSS_GENERATION_STRUCTURAL_ONLY" for row in ncfc_rows))
            mr20_row = next(row for row in ncfc_rows if row.get("fingerprint_id") == "MR20-EXPECTED-GEOMETRY")
            self.assertEqual(mr20_row["status"], "STRICT_GEOMETRY_MULTIPLE_SCANNER_LOCATIONS")
            self.assertEqual(mr20_row["object_address"], "")
            self.assertIn("sh705822n", mr20_row["note"])
            self.assertIn("sh705828n", mr20_row["note"])
            self.assertIn('"comparison_policy":"cross_generation_structural_only"', mr20_row["note"])
            self.assertIn('"semantic_equivalence_asserted":false', mr20_row["note"])
            self.assertIn('"target_object_identity_proven":false', mr20_row["note"])
            self.assertIn("BB13D", mr20_row["note"])
            self.assertIn("9AH3E", mr20_row["note"])
            self.assertIn("insufficient_expected_profiles=1", next(
                row for row in ncfc_rows if row.get("fingerprint_id") == "MR20-EXTERNAL-REFERENCE-COHORT"
            )["note"])
            cell_summary = next(row for row in ncfc_rows if row.get("fingerprint_id") == "CELL-MOTIF-ACCOUNTING")
            self.assertEqual(cell_summary["status"], "CELL_MOTIF_ACCOUNTING_RECORDED")
            self.assertIn("larger_2d_candidates_not_comparable=2", cell_summary["note"])
            scalar_summary = next(row for row in ncfc_rows if row.get("fingerprint_id") == "SCALAR-VALUE-ACCOUNTING")
            self.assertEqual(scalar_summary["status"], "SCALAR_VALUE_ACCOUNTING_RECORDED")
            self.assertIn("NO_DONOR_VALUE_MATCH", scalar_summary["note"])
            cell_row = next(row for row in ncfc_rows if row.get("fingerprint_id") == "CELL-MOTIF-16")
            self.assertEqual(cell_row["status"], "DONOR_CELL_MOTIF_HYPOTHESIS_ONLY")
            self.assertEqual(cell_row["object_address"], "")
            self.assertIn("MR20 4x4 donor", cell_row["note"])
            scalar_row = next(row for row in ncfc_rows if row.get("fingerprint_id") == "SCALAR-RAW-VALUE")
            self.assertEqual(scalar_row["status"], "EXACT_RAW_SCALAR_VALUE_HYPOTHESIS")
            self.assertEqual(scalar_row["object_address"], "")
            self.assertIn("Donor scalar exact", scalar_row["note"])
            self.assertIn("Donor scalar adjacent:1", scalar_row["note"])
            delta_text = (out_dir / "promotion_delta.tsv").read_text(encoding="utf-8")
            self.assertIn("NCFC_SIDECAR_ATTACHED_READ_ONLY_NO_OBJECT_BINDING", delta_text)
            self.assertEqual(validation["checks"]["el91a_benchmark"], "DEFERRED_MISSING_EL91A_PACKAGE")
            self.assertEqual(validation["checks"]["xml_audit_error_count"], 0)
            for name in (
                "EL19A_SH7058_tunable_v23.preview.xml", "promotion_delta.tsv",
                "promotion_ledger.tsv", "rejection_quarantine_ledger.tsv",
                "fingerprint_match_report.tsv", "consumer_object_crosswalk.tsv",
                "EL91A_tool_calibration_report.json", "build_manifest.json",
                "validation_report.json", "WO90358_COMPLETION_REPORT.md",
            ):
                self.assertTrue((out_dir / name).is_file(), name)
            xml = (out_dir / "EL19A_SH7058_tunable_v23.preview.xml").read_text(encoding="utf-8")
            self.assertIn('storageaddress="0x10AA4"', xml)
            for addr in ("0x87C6", "0x8811", "0x88CE"):
                self.assertIn(f'storageaddress="{addr}"', xml)
            for addr in ("0x09B2E", "0x09C2E", "0x09DAE"):
                self.assertIn(f'scaling="Raw_UBYTE" storageaddress="{addr}"', xml)
            self.assertIn("x-64 IGNITION DEGREE SCALING FLAG", xml)
            self.assertIn("FFFF15C8+2*ch", xml)
            delta = (out_dir / "promotion_delta.tsv").read_text(encoding="utf-8")
            self.assertIn("0x10AA4", delta)
            self.assertIn("FFFF15C8+2*ch", delta)
            el91a = json.loads((out_dir / "EL91A_tool_calibration_report.json").read_text(encoding="utf-8"))
            self.assertEqual(el91a["status"], "DEFERRED_MISSING_EL91A_PACKAGE")
            self.assertFalse(el91a["em43a_substituted"])

    def test_ncfc_candidate_report_rejects_a_different_target_rom(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            report_path = Path(tmp) / "cross_rom_fingerprints.json"
            report_path.write_text(json.dumps({
                "schema": "nissan-sh705x-exploratory-corpus-matches-v1",
                "target_rom_sha256": "0" * 64,
                "ncfc_near_match_layer": {
                    "schema": "nissan-ncfc-bounded-near-match-layer-v1",
                    "target_rom_sha256": "0" * 64,
                },
                "ncfc_candidate_queries": [],
            }), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "target ROM SHA-256 does not match"):
                preview._load_ncfc_candidate_match_report(
                    report_path,
                    target_rom_sha256=norm.PINNED_TARGET_ROM_SHA256,
                )

    def test_deterministic_rebuild_and_independent_audit_pass(self) -> None:
        norm_dir = ROOT / "out/v23_staging/el19a_repro_v1"
        if not (norm_dir / "build_manifest.json").is_file():
            self.skipTest("Full normalizer staging directory out/v23_staging/el19a_repro_v1 not present")
        with tempfile.TemporaryDirectory() as tmp:
            out_a = Path(tmp) / "run_a"
            out_b = Path(tmp) / "run_b"
            man_a = preview.build_v23_staging_preview(out_dir=out_a, normalizer_dir=norm_dir)
            man_b = preview.build_v23_staging_preview(out_dir=out_b, normalizer_dir=norm_dir)

            self.assertEqual(man_a["deterministic_run_id"], man_b["deterministic_run_id"])
            self.assertFalse(man_a["calibrations_modified"])
            self.assertTrue(man_a["v22_baseline_byte_identical"])
            for key in ("baseline_xml_copy", "preview_xml", "promotion_ledger_tsv", "rejection_quarantine_ledger_tsv", "preview_xml_audit_json", "change_summary_md"):
                self.assertEqual(man_a["outputs"][key]["sha256"], man_b["outputs"][key]["sha256"])

            rep = audit.audit_preview(preview_dir=out_a)
            self.assertEqual(rep["recommendation"], "READY_FOR_HUMAN_RELEASE_REVIEW")
            self.assertEqual(rep["failures"], [])
            self.assertEqual(rep["added_root_addresses"], [])
            self.assertEqual(rep["removed_root_addresses"], [])
            self.assertEqual(len(rep["description_diffs"]), 9)
            self.assertEqual(rep["quarantine_leaks"], [])
            self.assertEqual(rep["v22_baseline"]["sha256"], preview.PINNED_V22_XML_SHA256)


if __name__ == "__main__":
    unittest.main()
