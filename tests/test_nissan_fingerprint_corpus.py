import hashlib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from lib.romtool.nissan_fingerprint_corpus import (
    _crosswalk_summary,
    _read_tsv,
    discover_corpus_first_exact_payload_occurrences,
    _profile_partition,
    query_geometry,
    query_payload_fingerprint,
    reconcile_catalogue_candidates,
    reconcile_compatible_cohort_expected_geometry,
    reconcile_external_cohort_expected_geometry,
    reconcile_target_candidates,
    reconcile_corpus_first_target_inventory,
)


class NissanFingerprintCorpusTests(unittest.TestCase):
    def test_tsv_reader_is_lazy_and_yields_rows_incrementally(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.tsv"
            path.write_text("name\tvalue\nfirst\t1\nsecond\t2\n", encoding="utf-8")
            rows = _read_tsv(path)
            self.assertIs(iter(rows), rows)
            self.assertEqual(next(rows), {"name": "first", "value": "1"})
            self.assertEqual(next(rows), {"name": "second", "value": "2"})

    def test_corpus_first_payload_scan_finds_target_offsets_without_donor_addresses(self):
        payload = b"ABCDEF0123456789"
        payload_sha = hashlib.sha256(payload).hexdigest()
        key = f"{payload_sha}:{len(payload)}"
        target_sha = "t" * 64
        donor_sha = "d" * 64
        index = {
            "partitions": {
                "frozen": {"payload_index": {key: [{
                    "geometry_key": ["2d_axis", "uint8", 1, "byte", 16, 1, "uint8", None],
                    "observation_count": 3,
                    "rom_sha256_values": [target_sha, donor_sha],
                    "fid_rom_counts": {"8CMCKRN5": 2},
                    "fid_rom_sha256_values": {"8CMCKRN5": [target_sha, donor_sha]},
                }]}},
                "live": {"payload_index": {key: [{
                    "geometry_key": ["2d_impl", "uint8", 1, "byte", 16, 1, None, None],
                    "observation_count": 1,
                    "rom_sha256_values": [donor_sha],
                    "fid_rom_counts": {"8CMCKRN5": 1},
                    "fid_rom_sha256_values": {"8CMCKRN5": [donor_sha]},
                }]}},
                "independent": {"payload_index": {}},
            },
            "xml_crosswalk": {"payload_label_lookup": {key: {
                "candidate_names": ["Candidate A", "Candidate B"],
                "authority": "donor_xml_declaration_hypothesis",
                "is_target_proof": False,
            }}},
        }
        rom = b"\x00" * 5 + payload + b"\xFF" * 7 + payload
        result = discover_corpus_first_exact_payload_occurrences(
            index, rom, target_rom_sha256=target_sha, target_fid="8CMCKRN5"
        )
        self.assertEqual(result["candidate_row_count"], 2)
        self.assertEqual(result["matched_payload_pattern_count"], 1)
        self.assertEqual(result["target_payload_occurrence_count"], 2)
        self.assertEqual(result["same_fid_candidate_count"], 2)
        self.assertEqual(
            [row["target_file_offset"] for row in result["rows"]], [5, 28]
        )
        row = result["rows"][0]
        self.assertEqual(row["address_space"], "file_offset")
        self.assertTrue(row["target_bytes_verified"])
        self.assertFalse(row["target_object_boundary_proven"])
        self.assertFalse(row["target_geometry_verified"])
        self.assertFalse(row["source_addresses_used"])
        self.assertFalse(row["semantic_equivalence_asserted"])
        self.assertEqual(set(row["source_partition_matches"]), {"frozen", "live"})
        frozen = row["source_partition_matches"]["frozen"][0]
        self.assertEqual(frozen["distinct_donor_rom_count"], 1)
        self.assertEqual(frozen["fid_donor_rom_counts"]["8CMCKRN5"], 1)
        self.assertTrue(frozen["target_sha_excluded"])
        self.assertEqual(
            row["xml_label_hypothesis"]["candidate_names"], ["Candidate A", "Candidate B"]
        )

    def test_corpus_first_scan_counts_but_does_not_emit_low_information_windows(self):
        useful = b"ABCDEF0123456789"
        fill = bytes([0xAA]) * 16
        useful_sha = hashlib.sha256(useful).hexdigest()
        fill_sha = hashlib.sha256(fill).hexdigest()
        donor_sha = "d" * 64

        def donor(payload):
            key = f"{hashlib.sha256(payload).hexdigest()}:{len(payload)}"
            return key, [{
                "geometry_key": ["2d_impl", "uint8", 1, "byte", 16, 1, None, None],
                "observation_count": 1,
                "rom_sha256_values": [donor_sha],
                "fid_rom_counts": {"8CMCKRN5": 1},
                "fid_rom_sha256_values": {"8CMCKRN5": [donor_sha]},
            }]

        useful_key, useful_rows = donor(useful)
        fill_key, fill_rows = donor(fill)
        index = {"partitions": {"frozen": {"payload_index": {
            useful_key: useful_rows, fill_key: fill_rows,
        }}}}
        rom = useful + bytes([0]) + fill + bytes([0]) + fill
        result = discover_corpus_first_exact_payload_occurrences(
            index, rom, target_rom_sha256="t" * 64, target_fid="8CMCKRN5"
        )

        self.assertEqual(result["matched_payload_pattern_count"], 2)
        self.assertEqual(result["target_payload_occurrence_count"], 3)
        self.assertEqual(result["low_information_pattern_count"], 1)
        self.assertEqual(result["low_information_occurrence_count"], 2)
        self.assertEqual(result["candidate_occurrence_count"], 1)
        self.assertEqual(result["candidate_row_count"], 1)
        self.assertEqual(result["rows"][0]["payload_sha256"], useful_sha)
        self.assertNotEqual(result["rows"][0]["payload_sha256"], fill_sha)
        self.assertFalse(result["rows"][0]["low_information_pattern"])

    def test_corpus_first_scan_suppresses_long_constant_windows(self):
        useful = bytes(range(128))
        fill = bytes([0xA5]) * 128
        donor_sha = "d" * 64

        def donor(payload):
            key = "{}:{}".format(hashlib.sha256(payload).hexdigest(), len(payload))
            return key, [{
                "geometry_key": ["2d_impl", "uint8", 1, "byte", len(payload), 1, None, None],
                "observation_count": 1,
                "rom_sha256_values": [donor_sha],
                "fid_rom_counts": {"8CMCKRN5": 1},
                "fid_rom_sha256_values": {"8CMCKRN5": [donor_sha]},
            }]

        useful_key, useful_rows = donor(useful)
        fill_key, fill_rows = donor(fill)
        index = {"partitions": {"frozen": {"payload_index": {
            useful_key: useful_rows, fill_key: fill_rows,
        }}}}
        rom = useful + bytes([0]) + fill + bytes([0]) + fill
        result = discover_corpus_first_exact_payload_occurrences(
            index, rom, target_rom_sha256="t" * 64, target_fid="8CMCKRN5"
        )

        self.assertEqual(result["matched_payload_pattern_count"], 2)
        self.assertEqual(result["target_payload_occurrence_count"], 3)
        self.assertEqual(result["low_information_pattern_count"], 1)
        self.assertEqual(result["low_information_occurrence_count"], 2)
        self.assertEqual(result["candidate_occurrence_count"], 1)
        self.assertEqual(result["candidate_row_count"], 1)
        self.assertEqual(result["rows"][0]["payload_sha256"], hashlib.sha256(useful).hexdigest())
        self.assertFalse(result["rows"][0]["low_information_pattern"])

    def test_corpus_first_payload_scan_does_not_seed_from_target_only_payloads(self):
        payload = b"target-only-payload"
        payload_sha = hashlib.sha256(payload).hexdigest()
        key = f"{payload_sha}:{len(payload)}"
        target_sha = "t" * 64
        index = {"partitions": {"frozen": {"payload_index": {key: [{
            "geometry_key": ["2d_impl", "uint8", 1, "byte", len(payload), 1, None, None],
            "observation_count": 1,
            "rom_sha256_values": [target_sha],
            "fid_rom_counts": {"8CMCKRN5": 1},
            "fid_rom_sha256_values": {"8CMCKRN5": [target_sha]},
        }]}}}}
        result = discover_corpus_first_exact_payload_occurrences(
            index, b"prefix" + payload + b"suffix", target_rom_sha256=target_sha,
            target_fid="8CMCKRN5"
        )
        self.assertEqual(result["payload_pattern_count"], 0)
        self.assertEqual(result["candidate_row_count"], 0)
        self.assertEqual(result["target_payload_occurrence_count"], 0)

    def test_partition_prevalence_deduplicates_by_decoded_rom_sha(self):
        rows = [
            {"rom_sha256": "a" * 64, "primary_fid": "8CMCKRN5", "table_kind": "map",
             "element_type": "uint16", "element_width_bytes": "2", "byte_order": "big_endian",
             "dim1": "8", "dim2": "4", "axis1_storage_type": "uint8", "axis2_storage_type": "uint8"},
            {"rom_sha256": "a" * 64, "primary_fid": "8CMCKRN5", "table_kind": "map",
             "element_type": "uint16", "element_width_bytes": "2", "byte_order": "big_endian",
             "dim1": "8", "dim2": "4", "axis1_storage_type": "uint8", "axis2_storage_type": "uint8"},
            {"rom_sha256": "b" * 64, "primary_fid": "2TRKHB4N6", "table_kind": "map",
             "element_type": "uint16", "element_width_bytes": "2", "byte_order": "big_endian",
             "dim1": "8", "dim2": "4", "axis1_storage_type": "uint8", "axis2_storage_type": "uint8"},
        ]
        result = _profile_partition(rows, "fixture")
        self.assertEqual(result["observation_count"], 3)
        self.assertEqual(result["distinct_decoded_rom_count"], 2)
        profile = result["profiles"][0]
        self.assertEqual(profile["observation_count"], 3)
        self.assertEqual(profile["distinct_decoded_rom_count"], 2)
        self.assertEqual(profile["prevalence_fraction"], 1.0)
        self.assertFalse(profile["semantic_equivalence_asserted"])
        self.assertFalse(profile["is_target_proof"])

    def test_crosswalk_declarations_are_not_counted_as_independent_votes(self):
        rows = [
            {"classification": "EXACT_PAYLOAD_AND_GEOMETRY_MATCH", "xml_doc_id": "doc-a",
             "xml_source_sha256": "1" * 64, "payload_sha256": "2" * 64,
             "byte_length": "64", "table_name": "Ignition Base"},
            {"classification": "EXACT_PAYLOAD_AND_GEOMETRY_MATCH", "xml_doc_id": "doc-a",
             "xml_source_sha256": "1" * 64, "payload_sha256": "2" * 64,
             "byte_length": "64", "table_name": "Ignition Base"},
            {"classification": "EXACT_PAYLOAD_GEOMETRY_OR_REPRESENTATION_CONFLICT",
             "xml_doc_id": "doc-b", "xml_source_sha256": "3" * 64,
             "payload_sha256": "2" * 64, "byte_length": "64", "table_name": "Spark Map"},
        ]
        result = _crosswalk_summary(rows)
        self.assertEqual(result["row_count"], 3)
        self.assertEqual(result["xml_document_count"], 2)
        self.assertEqual(result["distinct_xml_source_sha256_count"], 2)
        self.assertEqual(result["payload_label_key_count"], 1)
        label = result["payload_label_lookup"]["" + ("2" * 64) + ":64"]
        self.assertEqual(label["candidate_names"], ["Ignition Base", "Spark Map"])
        self.assertFalse(label["is_target_proof"])

    def test_query_keeps_partitions_separate_and_does_not_join_addresses(self):
        key = ["map", "uint16", 2, "big_endian", 8, 4, "uint8", "uint8"]
        index = {"partitions": {
            "frozen": {"profiles": [{"geometry_key": key, "distinct_decoded_rom_count": 2}]},
            "live": {"profiles": []},
        }}
        target = {"table_kind": "map", "element_type": "uint16",
                  "element_width_bytes": 2, "byte_order": "big_endian",
                  "dim1": 8, "dim2": 4, "axis1_storage_type": "uint8",
                  "axis2_storage_type": "uint8", "address": "0x1234"}
        result = query_geometry(index, target)
        self.assertEqual(len(result["partition_matches"]["frozen"]), 1)
        self.assertEqual(result["partition_matches"]["live"], [])
        self.assertFalse(result["address_join_performed"])

    def test_partial_geometry_query_uses_only_declared_target_fields(self):
        key = ["map", "uint16", 2, "big_endian", 8, 4, "uint8", "uint8"]
        index = {"partitions": {"frozen": {"profiles": [
            {"geometry_key": key, "distinct_decoded_rom_count": 3}
        ]}}}
        target = {"dim1": 8, "dim2": 4, "element_type": "uint16", "byte_length": 64}
        result = query_geometry(index, target)
        match = result["partition_matches"]["frozen"][0]
        self.assertEqual(match["match_specificity"], "partial")
        self.assertEqual(match["matched_geometry_fields"], 4)
        self.assertEqual(match["distinct_decoded_rom_count"], 3)

    def test_catalogue_reconciliation_uses_variants_without_address_join(self):
        key = [None, "uint8", 1, None, 2, 1, None, None]
        index = {"partitions": {
            "frozen": {"profiles": [{"geometry_key": key, "distinct_decoded_rom_count": 4}]},
            "live": {"profiles": []},
        }}
        catalogue = {"candidates": [{
            "candidate_id": "candidate-1", "base_hex": "0x1234",
            "geometry_variants": [{
                "in_bounds": True, "dim1": 2, "dim2": 1,
                "element_type": "uint8", "byte_length": 2,
            }],
        }]}
        result = reconcile_catalogue_candidates(index, catalogue)
        self.assertEqual(result["candidate_geometry_count"], 1)
        self.assertEqual(result["corpus_match_count"], 1)
        row = result["rows"][0]
        self.assertEqual(row["status"], "CORPUS_MATCH")
        self.assertFalse(row["address_join_performed"])
        self.assertFalse(row["is_target_proof"])

    def test_catalogue_expected_set_uses_helper_kind_and_per_call_axis_types(self):
        expected_axis = ["2d_axis", "uint8", 1, "byte", 16, 16, "uint8", "uint8"]
        expected_impl = ["2d_impl", "uint8", 1, "byte", 16, 16, None, None]
        donor_profile = lambda key: {
            "geometry_key": key,
            "fid_rom_counts": {"8CMCKRN5": 1},
            "fid_rom_sha256_values": {"8CMCKRN5": ["donor-sha"]},
        }
        catalogue = {
            "target_identity": {"fid": "8CMCKRN5"},
            "manifest": {"input": {"decoded_rom_sha256": "target-sha"}},
            "candidates": [{
                "candidate_id": "impl-candidate",
                "base": 0x1234,
                "base_hex": "0x01234",
                "address_space": "rom_ea",
                "helper_kinds": ["2D_IMPL"],
                "geometry_variants": [{
                    "helper_kind": "2D_IMPL",
                    "in_bounds": True,
                    "element_type": "uint8",
                    "element_width_bytes": 1,
                    "dim1": 16,
                    "dim2": 16,
                    "byte_length": 256,
                }],
            }],
            "observations": [{
                "base": 0x1234,
                "helper_kind": "2D_IMPL",
                "element_type": "uint8",
                "element_width_bytes": 1,
                "dim1": 16,
                "dim2": 16,
                "axis1_type": None,
                "axis2_type": None,
                "table_span": {"byte_length": 256},
            }],
        }
        index = {"partitions": {"frozen": {"profiles": [
            donor_profile(expected_axis),
            donor_profile(expected_impl),
        ]}}}
        result = reconcile_catalogue_candidates(index, catalogue)
        expected = result["fid_expected_geometry_by_partition"]["frozen"]
        by_kind = {tuple(row["geometry_key"]): row for row in expected["rows"]}
        self.assertEqual(by_kind[tuple(expected_impl)]["status"], "FOUND_BY_SCANNER_GEOMETRY")
        self.assertEqual(by_kind[tuple(expected_axis)]["status"], "NOT_OBSERVED_BY_SCANNER")
        candidate = result["rows"][0]
        self.assertEqual(candidate["target_geometry_key"], expected_impl)
        self.assertEqual(candidate["geometry_enrichment"]["helper_kind"], "2D_IMPL")
        self.assertEqual(candidate["geometry_enrichment"]["byte_order_basis"], "SH7058 element-width convention")
        self.assertFalse(candidate["geometry_enrichment"]["axis_type_conflict"])
        self.assertFalse(candidate["address_join_performed"])
        self.assertFalse(candidate["is_target_proof"])

    def test_catalogue_reconciliation_does_not_slice_rom_ea_as_file_offset(self):
        payload = b"ABCD"
        payload_sha = hashlib.sha256(payload).hexdigest()
        key = ["2d_impl", "uint8", 1, "byte", 4, 1, None, None]
        index = {
            "partitions": {
                "frozen": {
                    "profiles": [{
                        "geometry_key": key,
                        "distinct_decoded_rom_count": 1,
                    }],
                    "payload_index": {
                        f"{payload_sha}:4": [{
                            "geometry_key": key,
                            "rom_sha256_values": ["donor-sha"],
                            "observation_count": 1,
                        }],
                    },
                },
            },
        }
        catalogue = {
            "target_identity": {"fid": "8CMCKRN5"},
            "manifest": {"input": {"decoded_rom_sha256": "target-sha"}},
            "candidates": [{
                "candidate_id": "rom-ea-candidate",
                "base": 0,
                "base_hex": "0x00000",
                "address_space": "rom_ea",
                "geometry_variants": [{
                    "in_bounds": True,
                    "table_kind": "2d_impl",
                    "element_type": "uint8",
                    "element_width_bytes": 1,
                    "byte_order": "byte",
                    "dim1": 4,
                    "dim2": 1,
                    "byte_length": 4,
                }],
            }],
        }
        result = reconcile_catalogue_candidates(
            index, catalogue, rom_bytes=payload
        )
        row = result["rows"][0]
        self.assertIsNone(row["exact_payload_query"])
        self.assertEqual(row["exact_payload_match_count"], 0)
        self.assertEqual(row["status"], "CORPUS_MATCH")
        self.assertEqual(result["exact_payload_candidate_count"], 0)

    def test_target_inventory_reader_crosswalk_abstains_on_truncated_occurrences(self):
        payload = b"\x11\x22\x33\x44"
        rom = b"\x99\x99" + payload + b"\x88"
        target_sha = hashlib.sha256(b"target image with truncated occurrences").hexdigest()
        payload_sha = hashlib.sha256(payload).hexdigest()
        discovery = {
            "candidate_rows_truncated": False,
            "rows": [{
                "candidate_id": "corpus-truncated",
                "address_space": "file_offset",
                "target_file_offset": 2,
                "target_file_offset_hex": "0x000002",
                "byte_length": 4,
                "payload_sha256": payload_sha,
                "target_bytes_verified": True,
                "payload_occurrences_truncated": True,
            }],
        }
        catalogue = {
            "target_identity": {"decoded_rom_sha256": target_sha},
            "manifest": {
                "input": {"decoded_rom_sha256": target_sha},
                "address_space": "rom_ea",
            },
            "candidates": [{
                "candidate_id": "reader-candidate",
                "address_space": "rom_ea",
                "base": 0x1234,
                "call_pcs": [0x0200],
                "helper_addresses": [0x23170],
                "geometry_variants": [{"byte_length": 4}],
            }],
        }
        reader_rows = [{
            "row_id": "C004",
            "target_rom_sha256": target_sha,
            "target_payload_status": "TARGET_ROM_BYTES_READBACK_SHA256_VERIFIED",
            "target_payload_sha256": payload_sha,
            "curve_width": "1",
            "point_count": "4",
            "curve_address": "0x1234",
            "reader_call_pc": "0x0200",
            "helper_entry": "sub_23170",
        }]

        result = reconcile_corpus_first_target_inventory(
            discovery,
            rom,
            target_rom_sha256=target_sha,
            catalogue=catalogue,
            reader_query_rows=reader_rows,
        )

        self.assertEqual(result["reader_object_local_crosswalk_count"], 0)
        self.assertEqual(result["reader_incomplete_occurrence_set_count"], 1)
        crosswalk = result["reader_crosswalks"][0]
        self.assertEqual(
            crosswalk["crosswalk_status"],
            "TARGET_PAYLOAD_OCCURRENCES_TRUNCATED_OR_INCOMPLETE",
        )
        self.assertEqual(crosswalk["observed_target_file_offsets"], [2])
        self.assertEqual(crosswalk["target_file_offsets"], [])
        self.assertIsNone(crosswalk["candidate_file_offset"])
        self.assertEqual(
            result["rows"][0]["classification"],
            "INCOMPLETE_READER_PAYLOAD_OCCURRENCE_SET",
        )
        self.assertFalse(result["rows"][0]["semantic_equivalence_asserted"])

    def test_incomplete_corpus_geometry_is_not_reported_as_a_clean_no_match(self):
        index = {"partitions": {"frozen": {"profiles": [
            {"geometry_key": [None, "uint8", None, None, 2, None, None, None]}
        ]}}}
        target = {"element_type": "uint8", "dim1": 2, "dim2": 1, "byte_length": 2}
        result = query_geometry(index, target)
        self.assertEqual(result["partition_matches"]["frozen"], [])
        self.assertEqual(result["partition_match_counts"]["frozen"]["unresolved_profile_count"], 1)

    def test_under_specified_geometry_abstains_instead_of_matching_everything(self):
        index = {"partitions": {"frozen": {"profiles": [
            {"geometry_key": ["map", "uint8", 1, "big_endian", 8, 1, None, None]}
        ]}}}
        result = query_geometry(index, {"dim1": 8})
        self.assertEqual(result["status"], "INSUFFICIENT_TARGET_GEOMETRY")
        self.assertEqual(result["partition_matches"]["frozen"], [])

    def test_fid_expected_set_excludes_target_and_reports_found_geometry(self):
        key = [None, "uint8", 1, None, 2, 1, None, None]
        index = {"partitions": {"frozen": {"profiles": [{
            "geometry_key": key,
            "fid_rom_counts": {"8CMCKRN5": 2},
            "rom_sha256_values": ["target-sha", "donor-sha"],
            "fid_rom_sha256_values": {"8CMCKRN5": ["target-sha", "donor-sha"]},
        }]}}}
        catalogue = {
            "target_identity": {"fid": "8CMCKRN5"},
            "manifest": {"input": {"decoded_rom_sha256": "target-sha"}},
            "candidates": [{
                "candidate_id": "c1", "base_hex": "0x1000",
                "geometry_variants": [{
                    "in_bounds": True, "dim1": 2, "dim2": 1,
                    "element_type": "uint8", "byte_length": 2,
                }],
            }],
        }
        result = reconcile_catalogue_candidates(index, catalogue)
        expected = result["fid_expected_geometry_by_partition"]["frozen"]
        self.assertEqual(expected["expected_geometry_count"], 1)
        row = expected["rows"][0]
        self.assertEqual(row["distinct_donor_rom_count"], 1)
        self.assertEqual(row["status"], "FOUND_BY_SCANNER_GEOMETRY")
        self.assertEqual(expected["target_sha_excluded"], "target-sha")

    def test_fid_expected_set_marks_multiple_candidate_hits_ambiguous(self):
        key = [None, "uint8", 1, None, 2, 1, None, None]
        index = {"partitions": {"frozen": {"profiles": [{
            "geometry_key": key,
            "fid_rom_counts": {"8CMCKRN5": 1},
            "rom_sha256_values": ["donor-sha"],
            "fid_rom_sha256_values": {"8CMCKRN5": ["donor-sha"]},
        }]}}}
        variant = {"in_bounds": True, "dim1": 2, "dim2": 1,
                   "element_type": "uint8", "byte_length": 2}
        catalogue = {
            "target_identity": {"fid": "8CMCKRN5"},
            "manifest": {"input": {"decoded_rom_sha256": "target-sha"}},
            "candidates": [
                {"candidate_id": "c1", "geometry_variants": [variant]},
                {"candidate_id": "c2", "geometry_variants": [variant]},
            ],
        }
        result = reconcile_catalogue_candidates(index, catalogue)
        row = result["fid_expected_geometry_by_partition"]["frozen"]["rows"][0]
        self.assertEqual(row["status"], "AMBIGUOUS_MULTIPLE_SCANNER_CANDIDATES")

    def test_exact_payload_query_retains_geometry_conflicts_and_xml_name_conflicts(self):
        payload = "a" * 64
        matching_key = ["map", "uint8", 1, "big_endian", 4, 1, None, None]
        conflict_key = ["map", "uint16", 2, "big_endian", 2, 1, None, None]
        index = {
            "partitions": {
                "frozen": {"payload_index": {f"{payload}:4": [
                    {"geometry_key": matching_key, "rom_sha256_values": ["target-sha", "donor-sha"],
                     "observation_count": 2, "fid_rom_counts": {"8CMCKRN5": 2},
                     "fid_rom_sha256_values": {"8CMCKRN5": ["target-sha", "donor-sha"]}},
                    {"geometry_key": conflict_key, "rom_sha256_values": ["other-donor"],
                     "observation_count": 1, "fid_rom_counts": {"8CMCKRN5": 1}},
                ]}},
                "live": {"payload_index": {}},
            },
            "xml_crosswalk": {"payload_label_lookup": {f"{payload}:4": {
                "candidate_names": ["Fuel Base", "Spark Base"],
                "classification_evidence": ["EXACT_PAYLOAD_AND_GEOMETRY_MATCH"],
                "is_target_proof": False,
            }}},
        }
        target = {"table_kind": "map", "element_type": "uint8", "element_width_bytes": 1,
                  "byte_order": "big_endian", "dim1": 4, "dim2": 1, "byte_length": 4}
        result = query_payload_fingerprint(index, payload, 4, target, target_rom_sha256="target-sha")
        matches = result["partition_matches"]["frozen"]
        self.assertEqual(len(matches), 2)
        self.assertEqual(matches[0]["geometry_class"], "EXACT_PAYLOAD_WITH_PARTIAL_GEOMETRY")
        self.assertEqual(matches[0]["distinct_donor_rom_count"], 1)
        self.assertEqual(matches[0]["fid_donor_rom_counts"]["8CMCKRN5"], 1)
        self.assertTrue(matches[1]["geometry_class"] == "EXACT_PAYLOAD_GEOMETRY_CONFLICT")
        self.assertTrue(result["candidate_name_conflict"])
        self.assertFalse(result["semantic_equivalence_asserted"])

    def test_reconciliation_absence_is_not_target_absence(self):
        index = {"partitions": {"frozen": {"profiles": []}}}
        result = reconcile_target_candidates(index, [{"candidate_id": "c1",
            "table_kind": "map", "element_type": "uint16", "element_width_bytes": 2,
            "byte_order": "big_endian", "dim1": 8, "dim2": 4}])
        self.assertEqual(result["rows"][0]["status"], "NOT_FOUND_IN_CORPUS")
        self.assertIn("not proof", result["not_found_interpretation"])
        self.assertFalse(result["rows"][0]["is_target_proof"])



    def test_target_inventory_reconciliation_uses_explicit_offsets_and_reader_crosswalk(self):
        payload = b"\xAA\xBB\xCC\xDD"
        axis = b"\x00\x01"
        rom = axis + payload + b"\x99"
        target_sha = hashlib.sha256(b"target image").hexdigest()
        payload_sha = hashlib.sha256(payload).hexdigest()
        axis_sha = hashlib.sha256(axis).hexdigest()
        discovery = {
            "target_fid": "8CMCKRN5",
            "rows": [{
                "candidate_id": "corpus-row-1",
                "address_space": "file_offset",
                "target_file_offset": 2,
                "target_file_offset_hex": "0x000002",
                "byte_length": 4,
                "payload_sha256": payload_sha,
                "target_bytes_verified": True,
                "same_fid_donor_present": True,
            }],
        }
        catalogue = {
            "target_identity": {"decoded_rom_sha256": target_sha},
            "manifest": {"address_space": "rom_ea"},
            "candidates": [{
                "candidate_id": "scanner-rom-ea-1",
                "address_space": "rom_ea",
                "base": 0x1000,
                "call_pcs": [0x0200],
                "helper_addresses": [0x1234],
                "geometry_variants": [{"byte_length": 4}],
            }],
        }
        map_axis_rows = [{
            "target_rom_sha256": target_sha,
            "map_id": "MAP-1",
            "map_address": "0x1000",
            "map_address_space": "rom_ea",
            "map_file_offset": "2",
            "map_byte_length": "4",
            "map_extent_start": "0x1000",
            "map_extent_end_exclusive": "0x1004",
            "map_payload_sha256_actual": payload_sha,
            "map_target_bytes_readback_verified": "true",
            "map_call_sites": "0x0200",
            "map_helper": "sub_1234",
            "axis": "X",
            "axis_file_offset": "0",
            "axis_storage_width_bytes": "1",
            "axis_element_count": "2",
            "axis_payload_sha256": axis_sha,
            "axis_address_space": "rom_ea",
        }]
        map_axis_rows.append({**map_axis_rows[0], "axis": "Y"})
        reader_rows = [{
            "row_id": "C001",
            "target_rom_sha256": target_sha,
            "target_payload_status": "TARGET_ROM_BYTES_READBACK_SHA256_VERIFIED",
            "target_payload_sha256": payload_sha,
            "curve_width": "1",
            "point_count": "4",
            "curve_address": "0x1000",
            "reader_call_pc": "0x0200",
            "helper_entry": "sub_1234",
        }]

        result = reconcile_corpus_first_target_inventory(
            discovery, rom, target_rom_sha256=target_sha, catalogue=catalogue,
            map_axis_rows=map_axis_rows, reader_query_rows=reader_rows,
        )

        self.assertEqual(result["verified_target_map_count"], 1)
        self.assertEqual(result["verified_target_axis_count"], 1)
        self.assertEqual(
            result["rows"][0]["known_axis_matches"][0]["axis_roles"],
            ["X", "Y"],
        )
        self.assertEqual(result["reader_object_local_crosswalk_count"], 1)
        self.assertEqual(result["scanner_candidates_not_joined_due_to_address_space"], 1)
        row = result["rows"][0]
        self.assertEqual(row["classification"], "KNOWN_MAP_EXACT_PAYLOAD")
        self.assertEqual(row["known_map_matches"][0]["known_extent_relation"], "EXACT_EXTENT_AND_PAYLOAD")
        self.assertEqual(row["reader_crosswalk_matches"][0]["crosswalk_status"], "OBJECT_LOCAL_VERIFIED")
        self.assertEqual(row["reader_crosswalk_matches"][0]["candidate_file_offset"], 2)
        self.assertFalse(row["semantic_equivalence_asserted"])
        self.assertFalse(row["xml_promotion_performed"])

    def test_target_inventory_rechecks_corpus_row_bytes_before_extent_matching(self):
        payload = b"\xAA\xBB\xCC\xDD"
        rom = payload
        target_sha = hashlib.sha256(b"target image byte recheck").hexdigest()
        actual_sha = hashlib.sha256(payload).hexdigest()
        discovery = {
            "rows": [{
                "candidate_id": "stale-corpus-claim",
                "address_space": "file_offset",
                "target_file_offset": 0,
                "target_file_offset_hex": "0x000000",
                "byte_length": 4,
                "payload_sha256": "0" * 64,
                "target_bytes_verified": True,
            }],
        }
        map_axis_rows = [{
            "target_rom_sha256": target_sha,
            "map_id": "MAP-AT-0",
            "map_address": "0x1000",
            "map_address_space": "rom_ea",
            "map_file_offset": "0",
            "map_byte_length": "4",
            "map_extent_start": "0x1000",
            "map_extent_end_exclusive": "0x1004",
            "map_payload_sha256_actual": actual_sha,
            "map_target_bytes_readback_verified": "true",
        }]

        result = reconcile_corpus_first_target_inventory(
            discovery, rom, target_rom_sha256=target_sha,
            map_axis_rows=map_axis_rows,
        )

        self.assertEqual(result["invalid_corpus_candidate_row_count"], 1)
        self.assertEqual(result["verified_target_map_count"], 1)
        self.assertEqual(result["rows"][0]["classification"], "INVALID_OR_UNVERIFIED_CORPUS_WINDOW")
        self.assertFalse(result["rows"][0]["target_bytes_verified"])
        self.assertTrue(result["rows"][0]["source_reported_target_bytes_verified"])
        self.assertEqual(result["rows"][0]["known_map_matches"], [])

    def test_target_inventory_reconciliation_preserves_ambiguous_duplicate_payload_offsets(self):
        payload = b"\x10\x20\x30\x40"
        rom = payload + b"\x99\x99" + payload
        target_sha = hashlib.sha256(b"target image with duplicate payload").hexdigest()
        payload_sha = hashlib.sha256(payload).hexdigest()
        discovery = {
            "rows": [
                {
                    "candidate_id": "corpus-a", "address_space": "file_offset",
                    "target_file_offset": 0, "target_file_offset_hex": "0x000000",
                    "byte_length": 4, "payload_sha256": payload_sha,
                    "target_bytes_verified": True,
                },
                {
                    "candidate_id": "corpus-b", "address_space": "file_offset",
                    "target_file_offset": 6, "target_file_offset_hex": "0x000006",
                    "byte_length": 4, "payload_sha256": payload_sha,
                    "target_bytes_verified": True,
                },
            ],
        }
        catalogue = {
            "target_identity": {"decoded_rom_sha256": target_sha},
            "manifest": {"address_space": "rom_ea"},
            "candidates": [{
                "candidate_id": "scanner-rom-ea-1", "address_space": "rom_ea",
                "base": 0x1200, "call_pcs": [0x0400],
                "helper_addresses": [0x23170],
                "geometry_variants": [{"byte_length": 4}],
            }],
        }
        reader_rows = [{
            "row_id": "C002",
            "target_rom_sha256": target_sha,
            "target_payload_status": "TARGET_ROM_BYTES_READBACK_SHA256_VERIFIED",
            "target_payload_sha256": payload_sha,
            "curve_width": "1", "point_count": "4",
            "curve_address": "0x1200", "reader_call_pc": "0x0400",
            "helper_entry": "sub_23170",
        }]

        result = reconcile_corpus_first_target_inventory(
            discovery, rom, target_rom_sha256=target_sha, catalogue=catalogue,
            reader_query_rows=reader_rows,
        )

        self.assertEqual(result["reader_object_local_crosswalk_count"], 0)
        self.assertEqual(result["reader_ambiguous_target_offset_count"], 1)
        self.assertEqual(result["reader_crosswalks"][0]["crosswalk_status"], "AMBIGUOUS_MULTIPLE_TARGET_FILE_OFFSETS")
        self.assertEqual(result["reader_crosswalks"][0]["target_file_offsets"], [0, 6])
        self.assertTrue(all(
            row["classification"] == "AMBIGUOUS_READER_OBJECT_LOCAL_CROSSWALK"
            for row in result["rows"]
        ))

    def test_target_inventory_reader_crosswalk_does_not_join_rom_ea_to_file_offset_by_number(self):
        payload = b"\x01\x03\x05\x07"
        rom = b"\xFF" * 3 + payload + b"\xEE"
        target_sha = hashlib.sha256(b"target image with mismatched catalogue space").hexdigest()
        payload_sha = hashlib.sha256(payload).hexdigest()
        discovery = {
            "rows": [{
                "candidate_id": "corpus-row", "address_space": "file_offset",
                "target_file_offset": 3, "target_file_offset_hex": "0x000003",
                "byte_length": 4, "payload_sha256": payload_sha,
                "target_bytes_verified": True,
            }],
        }
        catalogue = {
            "target_identity": {"decoded_rom_sha256": target_sha},
            "manifest": {"address_space": "file_offset"},
            "candidates": [{
                "candidate_id": "same-number-but-file-offset", "address_space": "file_offset",
                "base": 0x1000, "call_pcs": [0x0500],
                "helper_addresses": [0x23170],
                "geometry_variants": [{"byte_length": 4}],
            }],
        }
        reader_rows = [{
            "row_id": "C003",
            "target_rom_sha256": target_sha,
            "target_payload_status": "TARGET_ROM_BYTES_READBACK_SHA256_VERIFIED",
            "target_payload_sha256": payload_sha,
            "curve_width": "1", "point_count": "4",
            "curve_address": "0x1000", "reader_call_pc": "0x0500",
            "helper_entry": "sub_23170",
        }]

        result = reconcile_corpus_first_target_inventory(
            discovery, rom, target_rom_sha256=target_sha, catalogue=catalogue,
            reader_query_rows=reader_rows,
        )

        self.assertEqual(result["reader_object_local_crosswalk_count"], 0)
        self.assertEqual(result["reader_crosswalks"][0]["crosswalk_status"], "READER_CALLSITE_NOT_MATCHED_IN_SCANNER_CATALOGUE")
        self.assertEqual(result["rows"][0]["classification"], "NO_MATCH_IN_AVAILABLE_FILE_OFFSET_INVENTORIES")



    def test_canonical_address_register_and_source_crosswalk_are_integrated_without_space_collapse(self):
        payload = b"\xAA\xBB\xCC\xDD"
        axis = b"\x00\x01"
        rom = axis + payload + b"\x99"
        target_sha = hashlib.sha256(rom).hexdigest()
        payload_sha = hashlib.sha256(payload).hexdigest()
        axis_sha = hashlib.sha256(axis).hexdigest()
        discovery = {
            "target_fid": "8CMCKRN5",
            "rows": [{
                "candidate_id": "corpus-row",
                "address_space": "file_offset",
                "target_file_offset": 2,
                "target_file_offset_hex": "0x000002",
                "byte_length": 4,
                "payload_sha256": payload_sha,
                "target_bytes_verified": True,
            }],
        }
        register = [{
            "record_class": "TARGET_CANDIDATE",
            "address": "0x01000",
            "address_normalized": "0x00001000",
            "address_space": "rom_ea",
            "target_rom_sha256": target_sha,
            "byte_length": "4",
            "start_hex": "0x01000",
            "end_exclusive_hex": "0x01004",
            "payload_sha256": payload_sha,
            "target_validation_status": "verified;hash_match=TRUE",
            "registry_id": "rom_ea:0x00001000",
            "registry_status": "READY_RAW_PROVISIONAL",
            "findings_record_ids": "FND-TEST",
        }, {
            "record_class": "DEFINITION_XML_ONLY_NOT_IN_TARGET_EXPORT",
            "address": "0x01000",
            "address_space": "NOT_EXPORTED_IN_PINNED_TARGET_CANDIDATE_SET",
            "target_rom_sha256": target_sha,
            "byte_length": "4",
            "payload_sha256": payload_sha,
            "registry_id": "definition-only:0x01000",
        }]
        source_rows = [{
            "source_id": "scope_r1", "source_path": "scope.csv", "source_git_blob_sha": "a" * 40,
            "source_line": "10", "source_record_id": "10", "source_record_class": "SCOPE_MATRIX_ROW",
            "raw_address": "0x01000", "address_normalized": "", "address_role": "scope_object_or_candidate",
            "object_name": "Target object", "parse_status": "OK",
        }, {
            "source_id": "donor", "source_path": "donor.tsv", "source_git_blob_sha": "b" * 40,
            "source_line": "12", "source_record_id": "12", "source_record_class": "DONOR_PAYLOAD_CORROBORATION_ROW",
            "raw_address": "0x01000", "address_normalized": "0x00001000",
            "donor_address_normalized": "0x00002000", "address_role": "target_address_in_donor_payload_pair",
            "parse_status": "OK",
        }, {
            "source_id": "xml_r1", "source_path": "release1.xml", "source_git_blob_sha": "c" * 40,
            "source_line": "20", "source_record_id": "axis-20", "source_record_class": "XML_NESTED_AXIS_OR_CHILD",
            "raw_address": "0x01000", "address_normalized": "", "address_role": "nested_axis_or_child",
            "object_name": "Y Axis", "parse_status": "OK",
        }, {
            "source_id": "scope_r1", "source_path": "scope.csv", "source_git_blob_sha": "a" * 40,
            "source_line": "71", "source_record_id": "bad-71", "source_record_class": "SCOPE_MATRIX_ROW",
            "raw_address": "0x01000", "address_normalized": "", "address_role": "scope_object_or_candidate",
            "parse_status": "MALFORMED_FIELD_COUNT",
        }, {
            "source_id": "donor", "source_path": "donor.tsv", "source_git_blob_sha": "b" * 40,
            "source_line": "99", "source_record_id": "donor-only", "source_record_class": "DONOR_PAYLOAD_CORROBORATION_ROW",
            "raw_address": "", "address_normalized": "", "donor_address_normalized": "0x00001000",
            "address_role": "target_address_in_donor_payload_pair", "parse_status": "OK",
        }]
        map_rows = [{
            "target_rom_sha256": target_sha, "map_id": "MAP-1", "map_address": "0x01000",
            "map_address_space": "rom_ea", "map_file_offset": "2", "map_byte_length": "4",
            "map_extent_start": "0x01000", "map_extent_end_exclusive": "0x01004",
            "map_payload_sha256_actual": payload_sha, "map_target_bytes_readback_verified": "true",
            "map_call_sites": "0x00200", "map_helper": "sub_1234", "findings": "FND-TEST",
            "axis": "X", "axis_file_offset": "0", "axis_storage_width_bytes": "1",
            "axis_element_count": "2", "axis_payload_sha256": axis_sha,
            "axis_address_space": "rom_ea", "axis_rom_effective_address": "0x00000",
        }]
        reader_rows = [{
            "row_id": "CURVE-1", "target_rom_sha256": target_sha,
            "target_payload_status": "TARGET_ROM_BYTES_READBACK_SHA256_VERIFIED",
            "target_payload_sha256": payload_sha, "curve_width": "1", "point_count": "4",
            "curve_address": "0x01000", "reader_call_pc": "0x00200", "helper_entry": "sub_1234",
        }]
        reader_rows.append({
            "row_id": "CURVE-UNVERIFIED", "target_rom_sha256": target_sha,
            "target_payload_status": "TARGET_CANDIDATE_HASH_VERIFIED",
            "target_payload_sha256": payload_sha, "curve_width": "1", "point_count": "4",
            "curve_address": "0x01000", "reader_call_pc": "0x00200", "helper_entry": "sub_1234",
        })
        catalogue = {
            "target_identity": {"decoded_rom_sha256": target_sha},
            "manifest": {"address_space": "rom_ea"},
            "candidates": [{
                "candidate_id": "scanner-curve",
                "address_space": "rom_ea",
                "base": 0x1000,
                "call_pcs": [0x200],
                "helper_addresses": [0x1234],
                "geometry_variants": [{"byte_length": 4}],
            }],
        }
        result = reconcile_corpus_first_target_inventory(
            discovery, rom, target_rom_sha256=target_sha,
            catalogue=catalogue, map_axis_rows=map_rows, reader_query_rows=reader_rows,
            address_register_rows=register, address_source_crosswalk_rows=source_rows,
        )
        reg = result["address_register"]
        self.assertEqual(reg["target_record_count"], 1)
        self.assertEqual(reg["definition_only_reference_count"], 1)
        self.assertEqual(reg["target_record_structural_integrity_valid_count"], 1)
        self.assertEqual(reg["source_crosswalk"]["row_count"], 5)
        self.assertEqual(reg["source_crosswalk"]["linked_source_row_count"], 3)
        self.assertEqual(reg["source_crosswalk"]["parse_status_counts"]["MALFORMED_FIELD_COUNT"], 1)
        self.assertFalse(reg["source_crosswalk"]["donor_address_columns_used_for_target_join"])
        linked_refs = reg["target_records"][0]["source_references"]
        self.assertEqual({r["source_id"] for r in linked_refs}, {"scope_r1", "donor", "xml_r1"})
        self.assertTrue(all(not r["donor_address_used_for_target_join"] for r in linked_refs))
        self.assertEqual(result["address_register_bridge_counts"]["map_rows_with_exact_registry_extent_payload_and_target_readback"], 1)
        self.assertEqual(result["address_register_bridge_counts"]["reader_rows_with_exact_registry_extent_payload_and_target_readback"], 1)
        self.assertEqual(result["address_register_bridge_counts"]["reader_rows_with_exact_registry_payload_unverified"], 1)
        unverified_reader = next(item for item in result["reader_crosswalks"] if item["reader_record_id"] == "CURVE-UNVERIFIED")
        self.assertEqual(len(unverified_reader["canonical_address_registry_matches"]), 0)
        self.assertEqual(len(unverified_reader["address_registry_same_address_unverified_candidates"]), 1)
        row = result["rows"][0]
        self.assertEqual(row["classification"], "KNOWN_MAP_EXACT_PAYLOAD")
        self.assertEqual(len(row["address_register_content_matches"]), 1)
        self.assertFalse(row["address_register_content_matches"][0]["cross_space_location_linked"])
        self.assertEqual(row["known_map_matches"][0]["canonical_address_registry_matches"][0]["registry_id"], "rom_ea:0x00001000")
        self.assertEqual(row["reader_crosswalk_matches"][0]["canonical_address_registry_matches"][0]["registry_id"], "rom_ea:0x00001000")

    def test_address_register_content_match_never_joins_equal_numeric_rom_ea_and_file_offset(self):
        payload = b"\x11\x22\x33\x44"
        rom = b"\x00\x01" + payload + b"\x99"
        target_sha = hashlib.sha256(rom).hexdigest()
        payload_sha = hashlib.sha256(payload).hexdigest()
        discovery = {"rows": [{
            "candidate_id": "same-number-different-space",
            "address_space": "file_offset",
            "target_file_offset": 2,
            "byte_length": 4,
            "payload_sha256": payload_sha,
        }]}
        # The ROM-EA value is intentionally 2, equal to a different file-offset
        # candidate's number only in the address space; no explicit bridge exists.
        register = [{
            "record_class": "TARGET_CANDIDATE", "address": "0x00002",
            "address_space": "rom_ea", "target_rom_sha256": target_sha,
            "byte_length": "4", "start_hex": "0x00002", "end_exclusive_hex": "0x00006",
            "payload_sha256": payload_sha, "target_validation_status": "verified;hash_match=TRUE",
            "registry_id": "rom_ea:0x2",
        }]
        result = reconcile_corpus_first_target_inventory(
            discovery, rom, target_rom_sha256=target_sha,
            address_register_rows=register,
        )
        match = result["rows"][0]["address_register_content_matches"][0]
        self.assertEqual(result["rows"][0]["target_file_offset"], 2)
        self.assertEqual(match["registry_address"], "0x00002")
        self.assertFalse(match["cross_space_location_linked"])
        self.assertFalse(match["numeric_address_equality_used_as_join_basis"])
        self.assertEqual(match["address_relation_to_corpus_window"], "UNRESOLVED_CONTENT_MATCH_ONLY")
        self.assertEqual(result["address_register_bridge_counts"]["map_rows_with_exact_registry_extent_payload_and_target_readback"], 0)

    def test_address_register_rejects_inconsistent_extents_from_payload_index(self):
        payload = b"\x01\x02\x03\x04"
        rom = payload
        target_sha = hashlib.sha256(rom).hexdigest()
        payload_sha = hashlib.sha256(payload).hexdigest()
        discovery = {"rows": [{
            "candidate_id": "bad-register-extent", "address_space": "file_offset",
            "target_file_offset": 0, "byte_length": 4, "payload_sha256": payload_sha,
        }]}
        register = [{
            "record_class": "TARGET_CANDIDATE", "address": "0x00100",
            "address_space": "rom_ea", "target_rom_sha256": target_sha,
            "byte_length": "4", "start_hex": "0x00100", "end_exclusive_hex": "0x00105",
            "payload_sha256": payload_sha, "target_validation_status": "verified;hash_match=TRUE",
            "registry_id": "rom_ea:0x100",
        }]
        result = reconcile_corpus_first_target_inventory(
            discovery, rom, target_rom_sha256=target_sha,
            address_register_rows=register,
        )
        self.assertEqual(result["address_register"]["target_record_structural_integrity_invalid_count"], 1)
        self.assertEqual(result["rows"][0]["address_register_content_matches"], [])
        self.assertEqual(result["rows"][0]["classification"], "NO_MATCH_IN_AVAILABLE_FILE_OFFSET_INVENTORIES")



    def test_compatible_cohort_expected_set_uses_exact_comparator_hashes_and_location_statuses(self):
        target_sha = "a" * 64
        el13a_sha = "b" * 64
        w83b_sha = "c" * 64
        target_only_sha = "d" * 64
        unrelated_sha = "e" * 64
        partition_sha = "f" * 64
        key_base = ["2d_impl", "uint8", 1, "byte", 16, 1, None, None]
        key_axis = ["2d_impl", "uint8", 1, "byte", 16, 1, "uint16", None]
        key_target_only = ["2d_impl", "uint16", 2, "big_endian", 8, 1, None, None]

        index = {
            "source_pins": [{
                "source_id": "frozen_full_geometry_calibration_snapshot_2026_12_02",
                "sha256": partition_sha,
                "expected_sha256": partition_sha,
                "row_count": 155276,
            }],
            "partitions": {
                "frozen_full_geometry": {
                    "profiles": [
                        {
                            "geometry_key": key_base,
                            "fid_rom_sha256_values": {
                                "8CMCKRN5": [target_sha, el13a_sha],
                                "8CMCDVN3": [w83b_sha],
                            },
                        },
                        {
                            "geometry_key": key_axis,
                            "fid_rom_sha256_values": {
                                "8CMCDVN3": [w83b_sha],
                            },
                        },
                        {
                            "geometry_key": key_target_only,
                            "fid_rom_sha256_values": {
                                "8CMCKRN5": [target_sha],
                            },
                        },
                        {
                            "geometry_key": ["2d_impl", "uint8", 1, "byte", 4, 1, None, None],
                            "fid_rom_sha256_values": {"OTHERFID": [unrelated_sha]},
                        },
                    ],
                },
                # Same geometry in the live export must not be double-counted
                # because the frozen cohort manifest pins the frozen partition.
                "live_full_geometry": {
                    "profiles": [{
                        "geometry_key": ["2d_axis", "uint8", 1, "byte", 16, 1, "uint8", None],
                        "fid_rom_sha256_values": {"8CMCDVN3": [w83b_sha]},
                    }],
                },
            },
        }
        manifest = {
            "schema": "nissan-mr18-table-cohort-report-v1",
            "date": "2026-12-02",
            "source_pins": {
                "full_geometry_objects": {"sha256": partition_sha},
            },
            "cohort": [
                {
                    "label": "EL19A_MR18DE_MT", "role": "reference_target",
                    "decoded_rom_sha256": target_sha, "cpu": "SH705822N",
                    "fid": "8CMCKRN5", "disposition": "included",
                },
                {
                    "label": "EL13A_MR18DE_CVT", "role": "lineage_candidate",
                    "decoded_rom_sha256": el13a_sha, "cpu": "SH705822N",
                    "fid": "8CMCKRN5", "disposition": "included",
                },
                {
                    "label": "8W83B_MR18DE_AT", "role": "lineage_candidate",
                    "decoded_rom_sha256": w83b_sha, "cpu": "SH705822N",
                    "fid": "8CMCDVN3", "disposition": "included",
                },
                {
                    "label": "EE310", "role": "separate_reference",
                    "decoded_rom_sha256": "9" * 64, "cpu": "SH705520N",
                    "fid": "4CMC2LPDA", "disposition": "excluded",
                },
            ],
        }
        candidates = [
            {
                "candidate_id": "candidate-a", "geometry_variant_index": 1,
                "target_address_label": "0x1000", "target_geometry_key": key_base,
                "geometry_enrichment": {"axis_type_conflict": False},
            },
            {
                "candidate_id": "candidate-b", "geometry_variant_index": 1,
                "target_address_label": "0x2000", "target_geometry_key": key_base,
                "geometry_enrichment": {"axis_type_conflict": False},
            },
            {
                "candidate_id": "candidate-partial", "geometry_variant_index": 1,
                "target_address_label": "0x2800",
                "target_geometry_key": [None, "uint8", 1, "byte", 16, 1, None, None],
                "geometry_enrichment": {"axis_type_conflict": False},
            },
            {
                "candidate_id": "candidate-axis", "geometry_variant_index": 1,
                "target_address_label": "0x3000", "target_geometry_key": key_axis,
                "geometry_enrichment": {"axis_type_conflict": False},
            },
            {
                "candidate_id": "candidate-conflict", "geometry_variant_index": 1,
                "target_address_label": "0x4000",
                "target_geometry_key": ["2d_axis", "uint8", 1, "byte", 16, 1, "uint16", None],
                "geometry_enrichment": {"axis_type_conflict": False},
            },
        ]
        result = reconcile_compatible_cohort_expected_geometry(
            index,
            {
                "target_identity": {"decoded_rom_sha256": target_sha, "cpu": "SH705822N"},
            },
            candidates,
            manifest,
            target_rom_sha256=target_sha,
            cohort_manifest_source_info={
                "path": "EVIDENCE/NISSAN_ROM_FAMILY_INDEX/MR18_TABLE_COHORT_2026-12-02.json",
                "pin_status": "VERIFIED",
                "git_blob_sha1": "6ee770fdc908d399c3018073ebf19ab751f8bf7c",
                "sha256": "1" * 64,
            },
        )

        self.assertEqual(result["status"], "AVAILABLE")
        self.assertEqual(result["cohort_source_partition"], "frozen_full_geometry")
        self.assertEqual(result["comparator_image_count"], 2)
        self.assertEqual(
            {row["decoded_rom_sha256"] for row in result["comparator_images"]},
            {el13a_sha, w83b_sha},
        )
        self.assertTrue(result["target_sha_excluded_from_comparator_prevalence"])
        self.assertEqual(result["expected_geometry_count"], 2)
        self.assertEqual(result["strict_geometry_present_count"], 2)
        self.assertEqual(result["partial_compatible_only_count"], 0)
        self.assertEqual(result["not_observed_by_scanner_count"], 0)
        self.assertEqual(result["strict_multiple_scanner_location_count"], 1)
        self.assertEqual(result["strict_unique_scanner_location_count"], 1)
        self.assertEqual(result["candidate_variants_reused_across_expected_geometries"], 4)

        base_row = next(row for row in result["rows"] if row["geometry_key"] == key_base)
        self.assertEqual(base_row["distinct_comparator_rom_count"], 2)
        self.assertEqual(
            base_row["status_before_profile_overlap_check"],
            "STRICT_GEOMETRY_MULTIPLE_SCANNER_LOCATIONS",
        )
        self.assertEqual(base_row["unique_strict_candidate_location_count"], 3)
        axis_row = next(row for row in result["rows"] if row["geometry_key"] == key_axis)
        self.assertEqual(axis_row["distinct_comparator_rom_count"], 1)
        self.assertEqual(
            axis_row["status_before_profile_overlap_check"],
            "STRICT_GEOMETRY_UNIQUE_SCANNER_LOCATION",
        )
        # The candidate with the typed axis is compatible with both profiles,
        # so profile overlap remains explicit instead of creating a false
        # one-candidate/one-object claim.
        self.assertTrue(any(
            hit["cohort_profile_match_is_ambiguous"]
            for row in result["rows"]
            for hit in row["strict_candidate_matches"]
        ))
        self.assertFalse(result["address_join_performed"])
        self.assertFalse(result["semantic_equivalence_asserted"])

    def test_compatible_cohort_expected_set_rejects_a_mismatched_frozen_source_pin(self):
        target_sha = "a" * 64
        result = reconcile_compatible_cohort_expected_geometry(
            {
                "source_pins": [{
                    "source_id": "frozen_full_geometry_calibration_snapshot_2026_12_02",
                    "sha256": "b" * 64,
                    "expected_sha256": "b" * 64,
                }],
                "partitions": {"frozen_full_geometry": {"profiles": []}},
            },
            {"target_identity": {"decoded_rom_sha256": target_sha}},
            [],
            {
                "schema": "nissan-mr18-table-cohort-report-v1",
                "source_pins": {"full_geometry_objects": {"sha256": "c" * 64}},
                "cohort": [],
            },
            target_rom_sha256=target_sha,
            cohort_manifest_source_info={"pin_status": "VERIFIED"},
        )
        self.assertEqual(result["status"], "COHORT_SOURCE_PARTITION_PIN_MISMATCH")
        self.assertFalse(result["target_proof_created"])

    def test_compatible_cohort_expected_set_rejects_target_or_processor_identity_mismatch(self):
        target_sha = "a" * 64
        other_sha = "b" * 64
        partition_sha = "c" * 64
        manifest = {
            "schema": "nissan-mr18-table-cohort-report-v1",
            "source_pins": {"full_geometry_objects": {"sha256": partition_sha}},
            "cohort": [
                {
                    "label": "target", "role": "reference_target",
                    "decoded_rom_sha256": other_sha, "cpu": "SH705822N",
                    "disposition": "included",
                },
                {
                    "label": "donor", "role": "lineage_candidate",
                    "decoded_rom_sha256": "d" * 64, "cpu": "SH705822N",
                    "disposition": "included",
                },
            ],
        }
        index = {
            "source_pins": [{
                "source_id": "frozen_full_geometry_calibration_snapshot_2026_12_02",
                "sha256": partition_sha, "expected_sha256": partition_sha,
            }],
            "partitions": {"frozen_full_geometry": {"profiles": []}},
        }
        mismatch = reconcile_compatible_cohort_expected_geometry(
            index, {"target_identity": {"decoded_rom_sha256": target_sha}}, [],
            manifest, target_rom_sha256=target_sha,
        )
        self.assertEqual(mismatch["status"], "COHORT_TARGET_MEMBER_NOT_UNIQUE")


    def test_external_mr20_cohort_uses_distinct_processor_and_exact_reference_sha_membership(self):
        target_sha = "a" * 64
        bb13d_sha = "b" * 64
        nineah3e_sha = "c" * 64
        disputed_3hn8a_sha = "d" * 64
        partition_sha = "3ae7d3c7414b17ac43953ca7d44e0edfea32bfc8b9bc2c8f60274518c14c6623"

        key_base = ["2d_impl", "uint8", 1, "byte", 16, 1, None, None]
        key_axis = ["2d_impl", "uint8", 1, "byte", 16, 1, "uint8", None]
        key_disputed_only = ["3d_impl", "uint16", 2, "big_endian", 8, 8, None, None]

        index = {
            "source_pins": [{
                "source_id": "frozen_full_geometry_calibration_snapshot_2026_12_02",
                "sha256": partition_sha,
                "expected_sha256": partition_sha,
                "row_count": 155276,
            }],
            "partitions": {
                "frozen_full_geometry": {
                    "profiles": [
                        {
                            "geometry_key": key_base,
                            "fid_rom_sha256_values": {
                                "2TRKHB4N6": [bb13d_sha],
                                "1TRKH1HN6": [nineah3e_sha],
                            },
                        },
                        {
                            "geometry_key": key_axis,
                            "fid_rom_sha256_values": {"2TRKHB4N6": [bb13d_sha]},
                        },
                        {
                            "geometry_key": key_disputed_only,
                            "fid_rom_sha256_values": {"4XH5EYFT3": [disputed_3hn8a_sha]},
                        },
                    ],
                },
                # Do not silently merge same-shaped observations from other partitions.
                "live_full_geometry": {
                    "profiles": [{
                        "geometry_key": ["2d_impl", "uint8", 1, "byte", 8, 1, None, None],
                        "fid_rom_sha256_values": {"2TRKHB4N6": [bb13d_sha]},
                    }],
                },
                "independent_layout": {"profiles": []},
            },
        }
        manifest = {
            "schema": "nissan-mr20-structural-reference-cohort-v1",
            "cohort_id": "MR20DE_SH705828N_STRUCTURAL_REFERENCE_2026-12-21",
            "date": "2026-12-21",
            "reference_engine_family": "MR20DE",
            "reference_processor_profile": "SH705828N",
            "comparison_policy": "cross_generation_structural_only",
            "target_comparison": {
                "decoded_rom_sha256": target_sha,
                "processor_profile": "SH705822N",
            },
            "source_pins": {
                "full_geometry_objects": {"sha256": partition_sha},
            },
            "cohort": [
                {
                    "rom_id": "BB13D", "role": "MR20_MT_PRIMARY_REFERENCE",
                    "decoded_rom_sha256": bb13d_sha, "processor_profile": "SH705828N",
                    "fid": "2TRKHB4N6", "disposition": "included",
                },
                {
                    "rom_id": "9AH3E", "role": "MR20_CVT_PRIMARY_REFERENCE",
                    "decoded_rom_sha256": nineah3e_sha, "processor_profile": "SH705828N",
                    "fid": "2TRKHB4N6", "disposition": "included",
                },
                {
                    "rom_id": "3HN8A", "role": "DISPUTED_APPLICATION_SENSITIVITY_ONLY",
                    "decoded_rom_sha256": disputed_3hn8a_sha, "processor_profile": "SH705828N",
                    "fid": "4XH5EYFT3", "disposition": "excluded",
                    "exclusion_reason": "application identity disputed",
                },
            ],
        }
        candidates = [
            {
                "candidate_id": "candidate-base-a", "geometry_variant_index": 1,
                "target_address_label": "0x1000", "target_geometry_key": key_base,
                "geometry_enrichment": {"axis_type_conflict": False},
            },
            {
                "candidate_id": "candidate-base-b", "geometry_variant_index": 1,
                "target_address_label": "0x2000", "target_geometry_key": key_base,
                "geometry_enrichment": {"axis_type_conflict": False},
            },
            {
                "candidate_id": "candidate-base-partial", "geometry_variant_index": 1,
                "target_address_label": "0x2800",
                "target_geometry_key": [None, "uint8", 1, "byte", 16, 1, None, None],
                "geometry_enrichment": {"axis_type_conflict": False},
            },
            {
                "candidate_id": "candidate-axis", "geometry_variant_index": 1,
                "target_address_label": "0x3000", "target_geometry_key": key_axis,
                "geometry_enrichment": {"axis_type_conflict": False},
            },
        ]
        source_info = {
            "path": "EVIDENCE/NISSAN_ROM_FAMILY_INDEX/MR20_STRUCTURAL_REFERENCE_COHORT_2026-12-21.json",
            "pin_status": "VERIFIED",
            "git_blob_sha1": "5904bbed5ed94f55053095f61743eb41be524c57",
            "sha256": "f" * 64,
        }
        result = reconcile_external_cohort_expected_geometry(
            index,
            {"target_identity": {
                "decoded_rom_sha256": target_sha,
                "cpu": "SH705822N",
            }},
            candidates,
            manifest,
            target_rom_sha256=target_sha,
            cohort_manifest_source_info=source_info,
        )

        self.assertEqual(result["status"], "AVAILABLE_CROSS_GENERATION_STRUCTURAL_ONLY")
        self.assertEqual(result["target_processor_profile"], "sh705822n")
        self.assertEqual(result["reference_processor_profile"], "sh705828n")
        self.assertTrue(result["processor_profiles_differ"])
        self.assertEqual(result["reference_image_count"], 2)
        self.assertTrue(result["target_sha_excluded_from_reference_prevalence"])
        self.assertEqual(result["target_member_count_in_external_cohort"], 0)
        self.assertEqual(result["expected_geometry_count"], 2)
        self.assertEqual(result["profiles_present_in_multiple_reference_images"], 1)
        self.assertEqual(result["strict_geometry_present_count"], 2)
        self.assertEqual(result["partial_reference_only_count"], 0)
        self.assertEqual(result["strict_multiple_scanner_location_count"], 1)
        self.assertEqual(result["strict_unique_scanner_location_count"], 1)
        self.assertFalse(result["address_join_performed"])
        self.assertFalse(result["semantic_equivalence_asserted"])
        self.assertFalse(result["target_object_identity_proven"])
        self.assertFalse(result["target_proof_created"])

        base_row = next(row for row in result["rows"] if row["geometry_key"] == key_base)
        self.assertEqual(base_row["distinct_reference_rom_count"], 2)
        self.assertEqual(
            base_row["status_before_profile_overlap_check"],
            "STRICT_GEOMETRY_MULTIPLE_SCANNER_LOCATIONS",
        )
        self.assertEqual(base_row["unique_strict_candidate_location_count"], 3)
        self.assertTrue(all(
            "3HN8A" not in match.get("rom_ids", [])
            for match in base_row["reference_images"]
        ))
        axis_row = next(row for row in result["rows"] if row["geometry_key"] == key_axis)
        self.assertEqual(axis_row["distinct_reference_rom_count"], 1)
        self.assertEqual(
            axis_row["status_before_profile_overlap_check"],
            "STRICT_GEOMETRY_UNIQUE_SCANNER_LOCATION",
        )
        self.assertTrue(any(
            hit["external_profile_match_is_ambiguous"]
            for row in result["rows"]
            for hit in row["strict_candidate_matches"]
        ))

    def test_external_mr20_cohort_rejects_bad_pin_policy_or_same_processor(self):
        target_sha = "a" * 64
        partition_sha = "b" * 64
        index = {
            "source_pins": [{
                "source_id": "frozen_full_geometry_calibration_snapshot_2026_12_02",
                "sha256": partition_sha, "expected_sha256": partition_sha,
            }],
            "partitions": {"frozen_full_geometry": {"profiles": []}},
        }
        manifest = {
            "schema": "nissan-mr20-structural-reference-cohort-v1",
            "reference_processor_profile": "SH705828N",
            "comparison_policy": "cross_generation_structural_only",
            "target_comparison": {
                "decoded_rom_sha256": target_sha,
                "processor_profile": "SH705822N",
            },
            "source_pins": {"full_geometry_objects": {"sha256": partition_sha}},
            "cohort": [{
                "label": "MR20 donor", "role": "reference",
                "decoded_rom_sha256": "c" * 64, "processor_profile": "SH705828N",
                "disposition": "included",
            }],
        }
        wrong_pin = reconcile_external_cohort_expected_geometry(
            index,
            {"target_identity": {"decoded_rom_sha256": target_sha, "cpu": "SH705822N"}},
            [],
            manifest,
            target_rom_sha256=target_sha,
            cohort_manifest_source_info={"pin_status": "PIN_MISMATCH"},
        )
        self.assertEqual(wrong_pin["status"], "EXTERNAL_COHORT_MANIFEST_PIN_MISMATCH_OR_MISSING")
        wrong_policy = dict(manifest, comparison_policy="unspecified")
        policy_result = reconcile_external_cohort_expected_geometry(
            index,
            {"target_identity": {"decoded_rom_sha256": target_sha, "cpu": "SH705822N"}},
            [],
            wrong_policy,
            target_rom_sha256=target_sha,
            cohort_manifest_source_info={"pin_status": "VERIFIED"},
        )
        self.assertEqual(policy_result["status"], "EXTERNAL_COHORT_COMPARISON_POLICY_NOT_EXPLICIT")
        same_processor_manifest = dict(
            manifest,
            target_comparison={
                "decoded_rom_sha256": target_sha,
                "processor_profile": "SH705828N",
            },
        )
        same_processor = reconcile_external_cohort_expected_geometry(
            index,
            {"target_identity": {"decoded_rom_sha256": target_sha, "cpu": "SH705828N"}},
            [],
            same_processor_manifest,
            target_rom_sha256=target_sha,
            cohort_manifest_source_info={"pin_status": "VERIFIED"},
        )
        self.assertEqual(
            same_processor["status"],
            "CROSS_GENERATION_PROCESSOR_PROFILES_NOT_DISTINCT_OR_UNRESOLVED",
        )
        missing_pin = reconcile_external_cohort_expected_geometry(
            index,
            {"target_identity": {"decoded_rom_sha256": target_sha, "cpu": "SH705822N"}},
            [],
            manifest,
            target_rom_sha256=target_sha,
        )
        self.assertEqual(
            missing_pin["status"],
            "EXTERNAL_COHORT_MANIFEST_PIN_MISMATCH_OR_MISSING",
        )
        wrong_target_manifest = dict(
            manifest,
            target_comparison={
                "decoded_rom_sha256": "e" * 64,
                "processor_profile": "SH705822N",
            },
        )
        target_mismatch = reconcile_external_cohort_expected_geometry(
            index,
            {"target_identity": {"decoded_rom_sha256": target_sha, "cpu": "SH705822N"}},
            [],
            wrong_target_manifest,
            target_rom_sha256=target_sha,
            cohort_manifest_source_info={"pin_status": "VERIFIED"},
        )
        self.assertEqual(
            target_mismatch["status"],
            "EXTERNAL_COHORT_TARGET_MANIFEST_MISMATCH",
        )

    def test_external_mr20_profile_with_fewer_than_three_fields_is_not_strict(self):
        target_sha = "a" * 64
        donor_sha = "b" * 64
        partition_sha = "3ae7d3c7414b17ac43953ca7d44e0edfea32bfc8b9bc2c8f60274518c14c6623"
        sparse_key = ["2d_impl", "uint8", None, None, None, None, None, None]
        index = {
            "source_pins": [{
                "source_id": "frozen_full_geometry_calibration_snapshot_2026_12_02",
                "sha256": partition_sha,
                "expected_sha256": partition_sha,
            }],
            "partitions": {
                "frozen_full_geometry": {
                    "profiles": [{
                        "geometry_key": sparse_key,
                        "fid_rom_sha256_values": {"2TRKHB4N6": [donor_sha]},
                    }],
                },
            },
        }
        manifest = {
            "schema": "nissan-mr20-structural-reference-cohort-v1",
            "reference_processor_profile": "SH705828N",
            "comparison_policy": "cross_generation_structural_only",
            "target_comparison": {
                "decoded_rom_sha256": target_sha,
                "processor_profile": "SH705822N",
            },
            "source_pins": {
                "full_geometry_objects": {"sha256": partition_sha},
            },
            "cohort": [{
                "rom_id": "BB13D",
                "label": "BB13D",
                "decoded_rom_sha256": donor_sha,
                "processor_profile": "SH705828N",
                "disposition": "included",
            }],
        }
        candidate = {
            "candidate_id": "sparse-candidate",
            "geometry_variant_index": 1,
            "target_address_label": "0x1000",
            "target_geometry_key": sparse_key,
            "geometry_enrichment": {"axis_type_conflict": False},
        }
        result = reconcile_external_cohort_expected_geometry(
            index,
            {"target_identity": {
                "decoded_rom_sha256": target_sha,
                "cpu": "SH705822N",
            }},
            [candidate],
            manifest,
            target_rom_sha256=target_sha,
            cohort_manifest_source_info={"pin_status": "VERIFIED"},
        )
        self.assertEqual(result["expected_geometry_count"], 1)
        self.assertEqual(result["strict_geometry_present_count"], 0)
        self.assertEqual(result["partial_reference_only_count"], 0)
        self.assertEqual(result["insufficient_expected_geometry_profile_count"], 1)
        self.assertEqual(result["insufficient_scanner_geometry_count"], 0)
        self.assertEqual(
            result["rows"][0]["status_before_profile_overlap_check"],
            "INSUFFICIENT_EXPECTED_GEOMETRY_FIELDS",
        )
        self.assertEqual(result["rows"][0]["strict_candidate_match_count"], 0)
        self.assertEqual(result["rows"][0]["candidate_geometry_comparison_count"], 0)
        self.assertFalse(result["target_object_identity_proven"])
        self.assertFalse(result["semantic_equivalence_asserted"])

    def test_external_mr20_cohort_is_wired_through_catalogue_reconciliation(self):
        target_rom = bytes(range(16))
        target_sha = hashlib.sha256(target_rom).hexdigest()
        donor_sha = "b" * 64
        partition_sha = "3ae7d3c7414b17ac43953ca7d44e0edfea32bfc8b9bc2c8f60274518c14c6623"
        geometry_key = ["2d_impl", "uint8", 1, "byte", 4, 4, None, None]
        index = {
            "source_pins": [{
                "source_id": "frozen_full_geometry_calibration_snapshot_2026_12_02",
                "sha256": partition_sha,
                "expected_sha256": partition_sha,
                "row_count": 155276,
            }],
            "partitions": {
                "frozen_full_geometry": {
                    "profiles": [{
                        "geometry_key": geometry_key,
                        "fid_rom_sha256_values": {"2TRKHB4N6": [donor_sha]},
                    }],
                    "payload_index": {},
                },
                "live_full_geometry": {"profiles": [], "payload_index": {}},
                "independent_layout": {"profiles": [], "payload_index": {}},
            },
            "xml_crosswalk": {},
        }
        catalogue = {
            "target_identity": {
                "decoded_rom_sha256": target_sha,
                "fid_cpu": "SH705822N",
                "fid": "8CMCKRN5",
            },
            "manifest": {
                "input": {"decoded_rom_sha256": target_sha},
            },
            "observations": [],
            "axes": [],
            "candidates": [{
                "candidate_id": "target-fast-path-candidate",
                "address_space": "rom_ea",
                "base": 0,
                "base_hex": "0x00000",
                "geometry_variants": [{
                    "in_bounds": True,
                    "helper_kind": "2D_IMPL",
                    "element_type": "uint8",
                    "element_width_bytes": 1,
                    "dim1": 4,
                    "dim2": 4,
                    "byte_length": 16,
                }],
            }],
        }
        manifest = {
            "schema": "nissan-mr20-structural-reference-cohort-v1",
            "cohort_id": "MR20-test",
            "reference_processor_profile": "SH705828N",
            "comparison_policy": "cross_generation_structural_only",
            "target_comparison": {
                "decoded_rom_sha256": target_sha,
                "processor_profile": "SH705822N",
            },
            "source_pins": {
                "full_geometry_objects": {"sha256": partition_sha},
            },
            "cohort": [{
                "rom_id": "BB13D",
                "label": "BB13D MR20 MT",
                "role": "MR20_MT_PRIMARY_REFERENCE",
                "decoded_rom_sha256": donor_sha,
                "processor_profile": "SH705828N",
                "fid": "2TRKHB4N6",
                "disposition": "included",
            }],
        }
        result = reconcile_catalogue_candidates(
            index,
            catalogue,
            rom_bytes=target_rom,
            external_reference_cohort_manifest=manifest,
            external_reference_cohort_source_info={
                "path": "MR20_STRUCTURAL_REFERENCE_COHORT_2026-12-21.json",
                "pin_status": "VERIFIED",
                "git_blob_sha1": "5904bbed5ed94f55053095f61743eb41be524c57",
            },
        )
        external = result["external_reference_cohort_expected_geometry"]
        self.assertEqual(external["status"], "AVAILABLE_CROSS_GENERATION_STRUCTURAL_ONLY")
        self.assertEqual(external["target_processor_profile"], "sh705822n")
        self.assertEqual(external["reference_processor_profile"], "sh705828n")
        self.assertEqual(external["expected_geometry_count"], 1)
        self.assertEqual(external["strict_geometry_present_count"], 1)
        self.assertEqual(result["candidate_geometry_count"], 1)
        self.assertFalse(external["address_join_performed"])


if __name__ == "__main__":
    unittest.main()
