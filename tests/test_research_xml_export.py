import csv
import hashlib
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from tools.research_xml_export import (
    build_exploratory_candidate_corpus_matches,
    prepare_exploratory_resolution,
    write_exploratory_preview_bundle,
)
from lib.romtool.nissan_donor_evidence import load_m4r_function_graph_index


def fixture_resolution():
    g1 = {"helper_kind": "2D_U8", "element_type": "uint8", "dim1": 2, "dim2": 1,
          "byte_length": 2, "end_exclusive": 0x12, "in_bounds": True, "distinct_byte_values": 2}
    g2 = {"helper_kind": "2D_U8_ALT", "element_type": "uint8", "dim1": 1, "dim2": 2,
          "byte_length": 2, "end_exclusive": 0x12, "in_bounds": True, "distinct_byte_values": 2}
    return {
        "schema": "sh705x-evidence-resolution-v1",
        "target_rom_sha256": "a" * 64,
        "code_twin_matches": [],
        "resolved_candidates": [
            {
                "candidate_id": "c-10", "address": 0x10, "address_hex": "0x00010",
                "address_space": "rom_ea", "structural_confidence": "conflicting_geometry",
                "crossref_confidence": "donor_conflict", "runtime_confidence": "helper_call_backed",
                "semantic_confidence": "provisional_donor_lead", "export_eligibility": "hold_for_conflict",
                "primary_geometry": g1, "all_geometry_variants": [g1, g2],
                "axes": [{
                    "role": "axis1", "axis_origin": "explicit_rom_axis", "axis_id": "ax-30",
                    "address": 0x30, "address_hex": "0x00030", "axis_type": "uint8",
                    "count": 2, "shared_consumers": 1, "orientation_proven": False,
                    "resolved_axis": {
                        "name": "Engine Speed",
                        "scaling": {"name": "RPM", "units": "rpm", "expression": "x*50",
                                    "to_byte": "x/50", "format": "0", "fineincrement": "50",
                                    "coarseincrement": "250", "storagetype": "uint8", "endian": "big"},
                        "consensus": True,
                    },
                }],
                "target_verified": {"name": "Verified Fuel", "scaling": {"name": "FuelScale"}},
                "sh7058_consensus": {"name": "Consensus Fuel", "is_target_proof": False},
                "provisional_lead": {"name": "Donor Fuel", "is_target_proof": False},
                "exemplar_match": {"name_lead": "Exemplar Fuel", "is_target_proof": False},
                "m4r_quarantined": False,
                "donor_leads": {"conflicts": [{"names": ["Fuel A", "Fuel B"]}],
                                "payload_hits": [{"name": "Fuel A"}]},
            },
            {
                "candidate_id": "c-40", "address": 0x40, "address_hex": "0x00040",
                "address_space": "rom_ea", "structural_confidence": "out_of_bounds",
                "crossref_confidence": "none", "runtime_confidence": "literal_only",
                "semantic_confidence": "unknown_raw_only", "export_eligibility": "excluded_invalid_span",
                "primary_geometry": None,
                "all_geometry_variants": [{
                    "helper_kind": "2D_U8", "element_type": "uint8", "dim1": 16, "dim2": 1,
                    "byte_length": 16, "end_exclusive": 0x50, "in_bounds": False,
                }],
                "axes": [], "donor_leads": {},
            },
        ],
        "resolved_scalars": [{
            "address": 0x20, "address_hex": "0x00020", "usage_class": "scalar_compare",
            "inferred_storage": "uint8",
            "resolved_scalar": {"name": "Verified Scalar", "authority": "target_verified",
                                "scaling": {"name": "ScalarScale", "units": "unit"}},
        }],
    }


def fixture_catalogue():
    return {
        "manifest": {"input": {"decoded_rom_sha256": "a" * 64, "decoded_rom_size_bytes": 64}},
        "target_identity": {"fid": "TEST"},
        "axes": [], "observations": [],
        "scalar_candidates": [{
            "address": 0x20, "address_hex": "0x00020",
            "usage_class": "scalar_compare", "inferred_storage": "uint8",
        }],
    }


class ExploratoryXmlExportTests(unittest.TestCase):
    def test_conflicted_but_bounded_candidate_is_admitted_and_hypotheses_preserved(self):
        original = fixture_resolution()
        display, hypotheses = prepare_exploratory_resolution(original, rom_size=64)
        row = display["resolved_candidates"][0]
        self.assertEqual(row["export_eligibility"], "eligible_research_raw")
        self.assertEqual(row["semantic_confidence"], "research_hypothesis_only")
        self.assertIsNone(row["target_verified"])
        self.assertIsNone(row["sh7058_consensus"])
        self.assertIsNone(row["provisional_lead"])
        self.assertNotIn("resolved_axis", row["axes"][0])
        geom = hypotheses["candidates"][0]["geometry_hypotheses"]
        self.assertEqual(len(geom), 2)
        self.assertEqual(sum(x["selected_for_xml_display"] for x in geom), 1)
        self.assertEqual(
            hypotheses["candidates"][0]["semantic_hypotheses"]["target_verified"]["name"],
            "Verified Fuel",
        )

    def test_unbounded_candidate_is_not_emitted_but_is_retained(self):
        display, hypotheses = prepare_exploratory_resolution(fixture_resolution(), rom_size=64)
        self.assertEqual(display["resolved_candidates"][1]["export_eligibility"], "excluded_no_bounded_geometry")
        self.assertEqual(hypotheses["candidates"][1]["xml_status"], "not_emitted")

    def test_xml_is_research_only_raw_and_semantic_hypotheses_stay_in_sidecar(self):
        rom = bytearray(64)
        rom[0x10:0x12] = b"\x01\x02"
        rom[0x30:0x32] = b"\x05\x06"
        with tempfile.TemporaryDirectory() as td:
            bundle = write_exploratory_preview_bundle(
                td, "sample", fixture_catalogue(), fixture_resolution(),
                rom_bytes=bytes(rom), include_scalars=True,
            )
            xml_path = Path(bundle["xml_path"])
            xml_text = xml_path.read_text(encoding="utf-8")
            self.assertTrue(xml_path.name.endswith(".exploratory.xml"))
            self.assertIn("RESEARCH ONLY", xml_text)
            self.assertIn("RESEARCH_ONLY_", xml_text)
            for semantic in ("Verified Fuel", "Consensus Fuel", "Donor Fuel", "Engine Speed", "Verified Scalar"):
                self.assertNotIn(semantic, xml_text)
            root = ET.fromstring(xml_text)
            table = root.find("./rom/table")
            self.assertEqual(table.get("category"), "RESEARCH ONLY - NON-TUNABLE - DO NOT USE FOR CALIBRATION")
            self.assertEqual(table.get("scaling"), "Raw_UBYTE")
            self.assertTrue(bundle["validation"]["valid"], bundle["validation"].get("errors"))
            summary = bundle["validation"]["summary"]
            self.assertEqual(summary["emitted_root_table_count"], 2)
            self.assertEqual(summary["emitted_candidate_table_count"], 1)
            self.assertEqual(summary["emitted_raw_scalar_count"], 1)
            self.assertFalse(bundle["tuning_allowed"])
            self.assertFalse(bundle["flash_eligible"])
            self.assertTrue(Path(bundle["hypotheses_path"]).is_file())

    def test_corpus_sidecar_keeps_conflicting_cross_arch_and_fi_donor_hypotheses(self):
        rom = bytearray(64)
        rom[0x10:0x12] = b"\x01\x02"
        rom[0x30:0x32] = b"\x05\x06"
        payload_sha = hashlib.sha256(bytes(rom[0x10:0x12])).hexdigest()
        axis_sha = hashlib.sha256(bytes(rom[0x30:0x32])).hexdigest()
        catalogue = fixture_catalogue()
        catalogue["target_identity"] = {"processor_profile": "SH7058"}
        catalogue["candidates"] = [{
            "base": 0x10,
            "base_hex": "0x00010",
            "axis_links": [{"role": "axis1", "axis_id": "ax-30"}],
            "geometry_variants": [{
                "in_bounds": True, "dim1": 2, "dim2": 1,
                "element_type": "uint8", "byte_length": 2,
            }],
        }]
        catalogue["axes"] = [{
            "axis_id": "ax-30", "address": 0x30, "address_hex": "0x00030",
            "count": 2, "axis_type": "uint8",
        }]
        kb = {
            "tables": [
                {
                    "name": "NA Donor Fuel", "source_id": "EE310",
                    "source_rom_sha256": "b" * 64, "processor_profile": "SH7058",
                    "aspiration_class": "na", "dim1": 2, "dim2": 1,
                    "element_type": "uint8", "payload_sha256": payload_sha,
                },
                {
                    "name": "FI Donor Pump", "source_id": "Juke-FI",
                    "source_rom_sha256": "c" * 64, "processor_profile": "EMS3110",
                    "aspiration_class": "fi", "excluded_juke": True,
                    "dim1": 1, "dim2": 2, "element_type": "uint8",
                    "payload_sha256": payload_sha,
                },
            ],
            "axis_vectors": {
                f"{axis_sha}:uint8:2": {
                    "name": "Conflicted Donor Axis",
                    "conflict": True,
                    "fi_only": True,
                    "sources": ["Juke-FI", "M4R"],
                },
            },
        }
        payload_key = f"{payload_sha}:2"
        fingerprint_index = {
            "schema": "nissan-federated-calibration-fingerprint-index-v4",
            "partitions": {
                "frozen_full_geometry": {
                    "profiles": [{
                        "geometry_key": [None, "uint8", 1, None, 2, 1, "uint8", None],
                        "observation_count": 2,
                        "distinct_decoded_rom_count": 2,
                        "prevalence_basis": "distinct_decoded_rom_sha256_within_partition",
                    }],
                    "payload_index": {},
                },
                "live_full_geometry": {"profiles": [], "payload_index": {}},
                "independent_layout": {"profiles": [], "payload_index": {}},
            },
            "xml_crosswalk": {
                "payload_label_lookup": {
                    payload_key: {
                        "candidate_names": ["XML Crosswalk Fuel"],
                        "authority": "donor_xml_declaration_hypothesis",
                        "is_target_proof": False,
                    },
                },
            },
        }
        result = build_exploratory_candidate_corpus_matches(
            catalogue, kb, bytes(rom), fingerprint_index=fingerprint_index
        )
        exact = result["exact_payload_geometry_matches"]
        self.assertEqual(len(exact), 1)
        self.assertTrue(exact[0]["name_conflict"])
        self.assertEqual(
            exact[0]["ncfc_federated_support"]["exact_payload_support"]["xml_label_hypothesis"]["candidate_names"],
            ["XML Crosswalk Fuel"],
        )
        self.assertTrue(exact[0]["ncfc_federated_support"]["partition_denominators_remain_separate"])
        self.assertEqual(
            {row["name"] for row in exact[0]["source_occurrences"]},
            {"NA Donor Fuel", "FI Donor Pump"},
        )
        self.assertIn(
            "FI Donor Pump",
            {row.get("name") for row in exact[0]["source_occurrences"]},
        )
        self.assertFalse(result["processor_and_aspiration_filters_applied"])
        self.assertEqual(len(result["axis_vector_matches"]), 1)
        self.assertTrue(result["axis_vector_matches"][0]["conflict_retained"])
        self.assertTrue(result["axis_vector_matches"][0]["fi_only_retained"])

    def test_ncfc_candidate_queries_survive_without_template_kb_matches(self):
        rom = bytearray(64)
        rom[0x10:0x20] = bytes(range(16))
        catalogue = {
            "manifest": {"input": {"decoded_rom_sha256": "a" * 64}},
            "target_identity": {"processor_profile": "SH7058"},
            "axes": [],
            "candidates": [{
                "base": 0x10,
                "base_hex": "0x00010",
                "geometry_variants": [{
                    "in_bounds": True,
                    "dim1": 4,
                    "dim2": 4,
                    "element_type": "uint8",
                    "byte_length": 16,
                }],
            }],
        }
        profile = {
            "geometry_key": [None, "uint8", 1, None, 4, 4, None, None],
            "observation_count": 3,
            "distinct_decoded_rom_count": 2,
            "prevalence_basis": "distinct_decoded_rom_sha256_within_partition",
            "semantic_equivalence_asserted": False,
            "is_target_proof": False,
        }
        fingerprint_index = {
            "schema": "nissan-federated-calibration-fingerprint-index-v4",
            "partitions": {
                "frozen_full_geometry": {
                    "profiles": [profile],
                    "payload_index": {},
                },
                "live_full_geometry": {"profiles": [], "payload_index": {}},
                "independent_layout": {"profiles": [], "payload_index": {}},
            },
            "xml_crosswalk": {"payload_label_lookup": {}},
        }
        result = build_exploratory_candidate_corpus_matches(
            catalogue, None, bytes(rom), fingerprint_index=fingerprint_index
        )
        self.assertEqual(result["status"], "KB_UNAVAILABLE")
        self.assertFalse(result["kb_available"])
        self.assertEqual(result["ncfc_near_match_layer"]["status"], "AVAILABLE")
        self.assertEqual(result["ncfc_near_match_layer"]["candidate_geometry_query_count"], 1)
        self.assertEqual(len(result["ncfc_candidate_queries"]), 1)
        query = result["ncfc_candidate_queries"][0]
        self.assertEqual(query["target_address_hex"], "0x00010")
        counts = query["ncfc_federated_support"]["geometry_support"]["partition_match_counts"]
        self.assertEqual(counts["frozen_full_geometry"]["match_count_before_cap"], 1)
        self.assertEqual(counts["live_full_geometry"]["match_count_before_cap"], 0)
        self.assertEqual(counts["independent_layout"]["match_count_before_cap"], 0)
        self.assertFalse(query["target_proof_created"])
        self.assertFalse(query["semantic_equivalence_asserted"])

    def test_value_pattern_match_uses_derivatives_linked_axes_and_distinct_rom_prevalence(self):
        from lib.romtool.nissan_kb import _normalize_curve_16

        rom = bytearray(128)
        target_values = list(range(16))
        rom[0x10:0x20] = bytes(target_values)
        rom[0x40:0x44] = bytes([0, 20, 40, 60])
        catalogue = {
            "manifest": {"input": {"decoded_rom_sha256": "a" * 64}},
            "target_identity": {"processor_profile": "SH7058"},
            "axes": [{
                "axis_id": "axis-x", "address": 0x40,
                "count": 4, "axis_type": "uint8",
            }],
            "candidates": [{
                "base": 0x10, "base_hex": "0x00010",
                "axis_links": [{"role": "axis1", "axis_id": "axis-x"}],
                "geometry_variants": [{
                    "in_bounds": True, "dim1": 4, "dim2": 4,
                    "element_type": "uint8", "byte_length": 16,
                }],
            }],
        }
        donor = {
            "name": "Donor map hypothesis", "source_id": "donor-a",
            "source_rom_sha256": "b" * 64, "processor_profile": "SH7058",
            "dim1": 4, "dim2": 4, "element_type": "uint8",
            "curve_norm16": _normalize_curve_16([100 + value * 3 for value in target_values]),
            "axes": [{
                "role": "axis1", "name": "Donor RPM axis",
                "storagetype": "uint8", "count": 4,
                "raw_values": [10, 20, 30, 40],
            }],
        }
        duplicate_occurrence = dict(donor, source_id="donor-a-duplicate")
        second_rom_occurrence = dict(donor, source_id="donor-b", source_rom_sha256="c" * 64)
        profile = {
            "geometry_key": [None, "uint8", 1, None, 4, 4, "uint8", None],
            "observation_count": 2,
            "distinct_decoded_rom_count": 2,
            "prevalence_basis": "distinct_decoded_rom_sha256_within_partition",
            "semantic_equivalence_asserted": False,
            "is_target_proof": False,
        }
        fingerprint_index = {
            "schema": "nissan-federated-calibration-fingerprint-index-v4",
            "partitions": {
                "frozen_full_geometry": {
                    "profiles": [dict(profile)],
                    "payload_index": {},
                },
                "live_full_geometry": {
                    "profiles": [dict(profile, distinct_decoded_rom_count=1)],
                    "payload_index": {},
                },
                "independent_layout": {"profiles": [], "payload_index": {}},
            },
            "xml_crosswalk": {"payload_label_lookup": {}},
        }
        result = build_exploratory_candidate_corpus_matches(
            catalogue,
            {"tables": [donor, duplicate_occurrence, second_rom_occurrence], "axis_vectors": {}},
            bytes(rom),
            fingerprint_index=fingerprint_index,
        )
        self.assertEqual(len(result["shape_only_matches"]), 1)
        match = result["shape_only_matches"][0]
        self.assertEqual(match["match_basis"], "normalized_value_shape_plus_derivative_and_axis_fingerprints")
        self.assertEqual(match["distinct_source_rom_count"], 2)
        self.assertEqual(match["prevalence_basis"], "distinct_source_rom_sha256_within_matched_occurrences")
        self.assertFalse(match["prevalence_is_independent_cohort_proof"])
        self.assertGreaterEqual(match["near_shape_pattern_occurrence_count"], 1)
        ncfc = match["ncfc_federated_support"]
        partition_counts = ncfc["geometry_support"]["partition_match_counts"]
        self.assertEqual(partition_counts["frozen_full_geometry"]["match_count_before_cap"], 1)
        self.assertEqual(partition_counts["live_full_geometry"]["match_count_before_cap"], 1)
        self.assertEqual(partition_counts["independent_layout"]["match_count_before_cap"], 0)
        self.assertIsNone(ncfc["exact_payload_support"]["xml_label_hypothesis"])
        self.assertFalse(result["ncfc_near_match_layer"]["target_near_match_sweep_performed"])
        self.assertEqual(result["ncfc_near_match_layer"]["candidate_geometry_query_count"], 1)
        best = match["matches"][0]
        self.assertEqual(best["pattern_classification"], "near_shape_with_axis_support")
        self.assertEqual(best["axis_support"]["matched_axis_count"], 1)
        self.assertFalse(best["axis_support"]["semantic_equivalence_asserted"])
        self.assertFalse(best["source"]["is_target_proof"])

    def test_axis_fingerprint_refuses_implicit_storage_defaults(self):
        from lib.romtool.nissan_kb import _normalize_curve_16

        rom = bytearray(64)
        rom[0x10:0x20] = bytes(range(16))
        rom[0x30:0x34] = bytes([0, 10, 20, 30])
        catalogue = {
            "manifest": {"input": {"decoded_rom_sha256": "a" * 64}},
            "axes": [{
                "axis_id": "axis-unknown", "address": 0x30,
                "count": 4, "axis_type": "not-a-storage-type",
            }],
            "candidates": [{
                "base": 0x10, "base_hex": "0x00010",
                "axis_links": [{"role": "axis1", "axis_id": "axis-unknown"}],
                "geometry_variants": [{
                    "in_bounds": True, "dim1": 4, "dim2": 4,
                    "element_type": "uint8", "byte_length": 16,
                }],
            }],
        }
        donor = {
            "name": "Unknown-axis donor", "source_rom_sha256": "b" * 64,
            "dim1": 4, "dim2": 4, "element_type": "uint8",
            "curve_norm16": _normalize_curve_16(list(range(16))),
            "axes": [{
                "role": "axis1", "count": 4,
                "raw_values": [0, 10, 20, 30],
            }],
        }
        result = build_exploratory_candidate_corpus_matches(
            catalogue, {"tables": [donor], "axis_vectors": {}}, bytes(rom)
        )
        self.assertEqual(len(result["shape_only_matches"]), 1)
        axis_support = result["shape_only_matches"][0]["matches"][0]["axis_support"]
        self.assertEqual(axis_support["target_linked_axis_count"], 0)
        self.assertEqual(axis_support["matched_axis_count"], 0)

    def test_low_information_exact_payload_matches_are_retained_and_downranked_only(self):
        rom = bytearray(128)
        rom[0x10:0x20] = bytes(16)
        rom[0x30:0x40] = bytes(range(16))
        zero_sha = hashlib.sha256(bytes(rom[0x10:0x20])).hexdigest()
        varied_sha = hashlib.sha256(bytes(rom[0x30:0x40])).hexdigest()
        catalogue = {
            "manifest": {"input": {"decoded_rom_sha256": "a" * 64}},
            "target_identity": {"processor_profile": "SH7058"},
            "axes": [],
            "candidates": [
                {"base": 0x10, "base_hex": "0x00010", "geometry_variants": [{
                    "in_bounds": True, "dim1": 16, "dim2": 1, "element_type": "uint8",
                }]},
                {"base": 0x30, "base_hex": "0x00030", "geometry_variants": [{
                    "in_bounds": True, "dim1": 16, "dim2": 1, "element_type": "uint8",
                }]},
            ],
        }
        kb = {"tables": [
            {"name": "Zero donor", "source_id": "donor_zero", "dim1": 16, "dim2": 1,
             "element_type": "uint8", "payload_sha256": zero_sha},
            {"name": "Varied donor", "source_id": "donor_varied", "dim1": 16, "dim2": 1,
             "element_type": "uint8", "payload_sha256": varied_sha},
        ], "axis_vectors": {}}
        result = build_exploratory_candidate_corpus_matches(catalogue, kb, bytes(rom))
        exact = result["exact_payload_geometry_matches"]
        self.assertEqual(len(exact), 2, "information ranking must never filter candidate matches")
        by_address = {item["target_address_hex"]: item for item in exact}
        zero = by_address["0x00010"]["target_payload_information"]
        varied = by_address["0x00030"]["target_payload_information"]
        self.assertEqual(zero["information_class"], "all_zero")
        self.assertEqual(zero["distinct_byte_values"], 1)
        self.assertTrue(zero["low_information_payload"])
        self.assertEqual(zero["ranking_annotation"], "LOW_INFORMATION_DOWNRANK_ONLY")
        self.assertEqual(zero["candidate_retention_effect"], "NONE")
        self.assertEqual(varied["information_class"], "varied")
        self.assertFalse(varied["low_information_payload"])
        self.assertEqual(result["summary"]["low_information_exact_payload_hypotheses"], 1)
        self.assertTrue(result["summary"]["information_ranking_is_annotation_only"])
        self.assertFalse(result["summary"]["candidate_exclusion_by_information_content"])

    def test_m4r_legacy_quarantine_labels_remain_source_local_hypotheses(self):
        rom = bytearray(16)
        rom[0:16] = bytes(range(16))
        payload_sha = hashlib.sha256(bytes(rom)).hexdigest()
        catalogue = {
            "manifest": {"input": {"decoded_rom_sha256": "a" * 64}},
            "target_identity": {"processor_profile": "SH7058"},
            "axes": [],
            "candidates": [{"base": 0, "base_hex": "0x00000", "geometry_variants": [{
                "in_bounds": True, "dim1": 16, "dim2": 1, "element_type": "uint8",
            }]}],
        }
        kb = {"tables": [{
            "name": "Imported raw M4R lead",
            "raw_name": "RAW_M4R-QUARANTINED:Ctp_example",
            "category": "M4R Cross-Arch Quarantined Leads (Raw Only)",
            "source_id": "el19a_v22_xml",
            "source_rom_sha256": "a" * 64,
            "dim1": 16, "dim2": 1, "element_type": "uint8",
            "payload_sha256": payload_sha,
        }], "axis_vectors": {}}
        result = build_exploratory_candidate_corpus_matches(catalogue, kb, bytes(rom))
        source = result["exact_payload_geometry_matches"][0]["source_occurrences"][0]
        self.assertFalse(source["quarantined_m4r"])
        self.assertFalse(source["sh705x_compatible"])
        self.assertFalse(source["architecture_transfer_allowed"])
        self.assertTrue(source["semantic_hypotheses_usable"])
        self.assertFalse(source["is_target_proof"])
        self.assertFalse(source["semantic_equivalence_asserted"])

    def test_m4r_function_graph_is_joined_by_exact_source_and_characteristic_symbol(self):
        with tempfile.TemporaryDirectory() as tmp:
            graph_path = Path(tmp) / "EVIDENCE" / "EMS3110_M4R_CALIBRATION_SIGNAL_GRAPH_V1.tsv"
            graph_path.parent.mkdir(parents=True)
            columns = [
                "edge_id", "source_key", "source_a2l", "from_node", "relation", "to_node",
                "symbol_id", "source_record_type", "evidence_class", "is_target_proof",
                "semantic_equivalence_asserted", "note",
            ]
            rows = [
                ["E000001", "M4R-746", "RD9A0200_INV.A2L",
                 "a2l:M4R-746:FUNCTION:Fun_idle", "FUNCTION_DEF_CHARACTERISTIC",
                 "a2l:RD9A0200_INV.A2L#abc:CHARACTERISTIC:10:Ctp_example",
                 "a2l:RD9A0200_INV.A2L#abc:CHARACTERISTIC:10:Ctp_example",
                 "function", "DIRECT_A2L_DECLARATION", "False", "False", ""],
                ["E000002", "M4R-712", "RD96C000_INV.A2L",
                 "a2l:M4R-712:FUNCTION:Fun_thermal", "FUNCTION_REF_CHARACTERISTIC",
                 "a2l:RD96C000_INV.A2L#def:CHARACTERISTIC:20:Ctp_example",
                 "a2l:RD96C000_INV.A2L#def:CHARACTERISTIC:20:Ctp_example",
                 "function", "DIRECT_A2L_DECLARATION", "False", "False", ""],
                ["E000003", "M4R-712+M4R-746", "paired", "A2L:M4R-712",
                 "CORRELATED_VARIANT_PAIR", "A2L:M4R-746", "",
                 "source_pair", "SOURCE_PAIRING", "False", "False",
                 "Correlated M4R variants, not independent votes."],
            ]
            with graph_path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream, delimiter=chr(9), lineterminator=chr(10))
                writer.writerow(columns)
                writer.writerows(rows)
            graph = load_m4r_function_graph_index(tmp, verify_pin=False)
            self.assertEqual(graph["status"], "VERIFIED")
            self.assertEqual(graph["summary"]["edge_count"], 3)
            self.assertEqual(graph["summary"]["source_pairing_relation_count"], 1)
            self.assertEqual(graph["by_source_symbol"][("M4R-746", "Ctp_example")][0]["function_name"], "Fun_idle")
            self.assertEqual(graph["by_source_symbol"][("M4R-712", "Ctp_example")][0]["function_name"], "Fun_thermal")

            rom = bytes([0x12, 0x34, 0, 0])
            payload_sha = hashlib.sha256(rom[:2]).hexdigest()
            catalogue = {
                "manifest": {"input": {"decoded_rom_sha256": "a" * 64}},
                "target_identity": {"processor_profile": "SH7058"},
                "axes": [],
                "candidates": [{
                    "base": 0, "base_hex": "0x00000", "address_space": "rom_ea",
                    "geometry_variants": [{
                        "in_bounds": True, "dim1": 2, "dim2": 1,
                        "element_type": "uint8", "byte_length": 2,
                    }],
                }],
            }
            donor_axes = [{
                "role": "axis1", "name": "donor-only-axis", "storagetype": "uint8",
                "count": 2, "raw_values": [1, 2],
                "scaling": {"name": "donor conversion", "units": "donor units"},
            }]
            kb = {"tables": [
                {
                    "name": "M4R 746 donor record", "symbol": "Ctp_example",
                    "source_id": "m4r_ems3110_rd9a", "source_rom_sha256": "b" * 64,
                    "processor_profile": "EMS3110", "table_type": "2D",
                    "dim1": 2, "dim2": 1, "element_type": "uint8",
                    "payload_sha256": payload_sha, "axes": donor_axes,
                },
                {
                    "name": "M4R 712 donor record", "symbol": "Ctp_example",
                    "source_id": "m4r_ems3110_rd96", "source_rom_sha256": "c" * 64,
                    "processor_profile": "EMS3110", "table_type": "2D",
                    "dim1": 2, "dim2": 1, "element_type": "uint8",
                    "payload_sha256": payload_sha, "axes": donor_axes,
                },
            ]}
            result = build_exploratory_candidate_corpus_matches(
                catalogue, kb, rom, m4r_graph_index=graph,
            )
            sources = result["exact_payload_geometry_matches"][0]["source_occurrences"]
            by_key = {row["m4r_a2l_source_key"]: row for row in sources}
            self.assertEqual(set(by_key), {"M4R-746", "M4R-712"})
            self.assertEqual(by_key["M4R-746"]["m4r_function_relationships"][0]["function_name"], "Fun_idle")
            self.assertEqual(by_key["M4R-712"]["m4r_function_relationships"][0]["function_name"], "Fun_thermal")
            self.assertEqual(by_key["M4R-746"]["declared_axes"][0]["name"], "donor-only-axis")
            for row in sources:
                self.assertFalse(row["is_target_proof"])
                self.assertFalse(row["semantic_equivalence_asserted"])
                self.assertFalse(row["architecture_transfer_allowed"])
                self.assertEqual(row["evidence_class"], "cross_arch_donor")
            context = result["m4r_function_relationship_context"]
            self.assertEqual(context["candidate_source_symbol_count"], 2)
            self.assertEqual(context["candidate_source_symbols_with_function_edges"], 2)
            self.assertEqual(context["function_edge_occurrence_count_for_candidate_source_symbols"], 2)
            self.assertFalse(context["runtime_call_graph_asserted"])

    def test_protected_calibrations_directory_remains_blocked(self):
        with self.assertRaisesRegex(ValueError, "CALIBRATIONS"):
            write_exploratory_preview_bundle(
                Path("CALIBRATIONS") / "research", "sample",
                fixture_catalogue(), fixture_resolution(), rom_bytes=bytes(64),
            )


    def test_16_cell_motifs_and_scalar_value_hypotheses_are_separate_and_bounded(self):
        from lib.romtool.nissan_kb import _normalize_curve_16

        rom = bytearray(160)
        cell_values = [
            0, 2, 5, 9,
            1, 4, 8, 13,
            3, 7, 12, 18,
            6, 11, 17, 24,
        ]
        rom[0x10:0x20] = bytes(cell_values)
        large_values = list(range(32))
        rom[0x40:0x60] = bytes(large_values)
        rom[0x70] = 17
        rom[0x71] = 18
        target_sha = hashlib.sha256(bytes(rom)).hexdigest()

        catalogue = {
            "manifest": {"input": {
                "decoded_rom_sha256": target_sha,
                "decoded_rom_size_bytes": len(rom),
            }},
            "target_identity": {"processor_profile": "SH7058"},
            "axes": [],
            "candidates": [
                {
                    "candidate_id": "surface-4x4",
                    "base": 0x10,
                    "base_hex": "0x00010",
                    "address_space": "rom_ea",
                    "geometry_variants": [{
                        "in_bounds": True,
                        "dim1": 4,
                        "dim2": 4,
                        "element_type": "uint8",
                        "byte_length": 16,
                    }],
                },
                {
                    "candidate_id": "surface-flat-4x4",
                    "base": 0x20,
                    "base_hex": "0x00020",
                    "address_space": "rom_ea",
                    "geometry_variants": [{
                        "in_bounds": True,
                        "dim1": 4,
                        "dim2": 4,
                        "element_type": "uint8",
                        "byte_length": 16,
                    }],
                },
                {
                    "candidate_id": "surface-4x8",
                    "base": 0x40,
                    "base_hex": "0x00040",
                    "address_space": "rom_ea",
                    "geometry_variants": [{
                        "in_bounds": True,
                        "dim1": 4,
                        "dim2": 8,
                        "element_type": "uint8",
                        "byte_length": 32,
                    }],
                },
            ],
            "scalar_candidates": [
                {
                    "address": 0x70,
                    "address_hex": "0x00070",
                    "address_space": "rom_ea",
                    "usage_class": "scalar_compare",
                    "inferred_storage": "uint8",
                    "u8_preview": 17,
                    "provider": "discover_cal_scalars_v1",
                },
                {
                    "address": 0x71,
                    "address_hex": "0x00071",
                    "address_space": "file_offset",
                    "usage_class": "scalar_compare",
                    "inferred_storage": "uint8",
                    "u8_preview": 18,
                },
                {
                    "address": 0x72,
                    "address_hex": "0x00072",
                    "address_space": "rom_ea",
                    "usage_class": "scalar_compare",
                    "inferred_storage": "uint16",
                    "u16_preview": 99,
                },
            ],
        }
        matrix_donor = {
            "name": "MR20 4x4 donor family",
            "source_id": "MR20-4X4-A",
            "source_rom_sha256": "b" * 64,
            "processor_profile": "SH7058",
            "table_type": "3D",
            "dim1": 4,
            "dim2": 4,
            "element_type": "uint8",
            "curve_norm16": _normalize_curve_16([100 + value * 2 for value in cell_values]),
        }
        matrix_donor_other_rom = dict(
            matrix_donor,
            name="MR20 4x4 donor revision",
            source_id="MR20-4X4-B",
            source_rom_sha256="c" * 64,
        )
        large_donor = {
            "name": "MR20 4x8 flattened donor",
            "source_id": "MR20-4X8",
            "source_rom_sha256": "d" * 64,
            "table_type": "3D",
            "dim1": 4,
            "dim2": 8,
            "element_type": "uint8",
            "curve_norm16": _normalize_curve_16([100 + value * 2 for value in large_values]),
        }
        exact_scalar = {
            "name": "MR20 scalar exact raw value",
            "source_id": "MR20-SCALAR-EXACT",
            "source_rom_sha256": "e" * 64,
            "table_type": "1D",
            "dim1": 1,
            "dim2": 1,
            "element_type": "uint8",
            "raw_scalar_val": 17,
        }
        adjacent_scalar = {
            "name": "MR20 scalar adjacent raw value",
            "source_id": "MR20-SCALAR-NEAR",
            "source_rom_sha256": "f" * 64,
            "table_type": "1D",
            "dim1": 1,
            "dim2": 1,
            "element_type": "uint8",
            "raw_scalar_val": 18,
        }
        result = build_exploratory_candidate_corpus_matches(
            catalogue,
            {
                "tables": [
                    matrix_donor,
                    matrix_donor_other_rom,
                    large_donor,
                    exact_scalar,
                    adjacent_scalar,
                ],
                "axis_vectors": {},
            },
            bytes(rom),
        )

        self.assertEqual(len(result["cell_motif_matches"]), 1)
        motif = result["cell_motif_matches"][0]
        self.assertEqual(motif["target_address_hex"], "0x00010")
        self.assertEqual(motif["match_basis"], "dimension_preserving_16_cell_neighbour_motif")
        self.assertEqual(motif["distinct_source_rom_count"], 2)
        self.assertEqual(motif["matches"][0]["pattern_classification"], "strong_cell_motif_hypothesis")
        self.assertFalse(motif["axis_orientation_inferred"])
        self.assertFalse(motif["semantic_equivalence_asserted"])
        self.assertFalse(motif["matches"][0]["source"]["is_target_proof"])
        self.assertEqual(result["ncfc_near_match_layer"]["cell_motif_geometry_query_count"], 1)
        self.assertEqual(result["ncfc_near_match_layer"]["cell_motif_constant_target_count"], 1)
        self.assertEqual(
            result["ncfc_near_match_layer"]["cell_motif_unavailable_due_to_coarse_donor_profile_count"],
            1,
        )

        self.assertEqual(len(result["scalar_value_matches"]), 3)
        scalar_by_address = {
            item["target_address_hex"]: item
            for item in result["scalar_value_matches"]
        }
        exact = scalar_by_address["0x00070"]
        self.assertEqual(exact["status"], "EXACT_RAW_SCALAR_VALUE_HYPOTHESIS")
        self.assertEqual(exact["target_raw_value"], 17)
        self.assertEqual(exact["exact_matches"][0]["name"], "MR20 scalar exact raw value")
        self.assertEqual(exact["exact_matches"][0]["raw_value_delta"], 0)
        self.assertEqual(exact["adjacent_value_matches"][0]["name"], "MR20 scalar adjacent raw value")
        self.assertEqual(exact["adjacent_value_matches"][0]["raw_value_delta"], 1)
        self.assertFalse(exact["donor_address_join_performed"])
        self.assertFalse(exact["semantic_equivalence_asserted"])
        self.assertEqual(
            scalar_by_address["0x00071"]["status"],
            "UNSUPPORTED_SCALAR_ADDRESS_SPACE",
        )
        self.assertEqual(
            scalar_by_address["0x00072"]["status"],
            "NO_DONOR_VALUE_MATCH",
        )
        self.assertEqual(result["summary"]["scalar_exact_value_match_candidate_count"], 1)
        self.assertEqual(result["summary"]["scalar_no_donor_value_match_candidate_count"], 1)
        self.assertEqual(result["summary"]["scalar_unsupported_candidate_count"], 1)

if __name__ == "__main__":
    unittest.main()
