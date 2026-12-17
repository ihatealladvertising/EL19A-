import gzip
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from lib.romtool.context_scan import (
    RUN_DOSSIER_SCHEMA,
    RUN_MANIFEST_SCHEMA,
    atomic_write_json,
    atomic_write_gzip_json,
    build_run_dossier,
    build_run_manifest,
    build_scan_diff,
    sha256_file,
    source_record,
)


class ContextScanCompositionTests(unittest.TestCase):
    def _catalogue(self):
        return {
            "schema": "sh705x-per-address-catalogue-v1",
            "manifest": {"address_space": "file_offset", "processor_profile": "SH7058"},
            "candidates": [{
                "candidate_id": "cand:test#SH7058:file_offset:0x09000",
                "identity_key": {"decoded_rom_sha256": "a" * 64, "address_space": "file_offset"},
                "base": 0x09000,
                "base_hex": "0x09000",
                "address_space": "file_offset",
                "file_offset": 0x09000,
                "ea": None,
                "evidence_class": "target",
                "geometry_variants": [{"element_type": "uint16", "byte_length": 8, "payload_sha256": "b" * 64}],
                "geometry_conflict": False,
                "axis1_variants": [{"address": 0x09500, "type": "uint8", "count": 4}],
                "axis2_variants": [],
                "axis1_conflict": False,
                "axis2_conflict": False,
                "axis_links": [{"role": "axis1", "axis_id": "axis:09500:uint8:4"}],
                "spans": [{"start": 0x09000, "end_exclusive": 0x09008}],
            }],
            "observations": [
                {"base": 0x09000, "base_hex": "0x09000", "call_pc": 0x22010, "call_pc_hex": "0x22010",
                 "resolution_status": "candidate_resolved", "argument_evidence_limits": ["bounded window"]},
                {"base": None, "call_pc": 0x22040, "call_pc_hex": "0x22040",
                 "resolution_status": "unresolved_r4_in_bounded_register_window"},
            ],
            "axes": [{
                "axis_id": "axis:09500:uint8:4", "address": 0x09500,
                "address_hex": "0x09500", "address_space": "file_offset",
                "end_exclusive": 0x09504, "type": "uint8", "axis_type": "uint8", "count": 4,
                "payload_sha256": "c" * 64, "sha256": "c" * 64,
                "consumer_tables": [0x09000],
            }],
        }

    def test_run_dossier_is_deterministic_and_preserves_separate_evidence_classes(self):
        target = {"path": "target.bin", "decoded_rom_sha256": "a" * 64, "container_sha256": "d" * 64}
        catalogue = self._catalogue()
        ref = {
            "schema": "sh705x-crossref-match-v1",
            "target_rom_sha256": "a" * 64,
            "target_fid": "8CMCKRN5",
            "code_twin_matches": [],
            "candidates": {
                "0x09000": {
                    "candidate_id": catalogue["candidates"][0]["candidate_id"],
                    "xml_address_hits": [],
                    "a2l_same_address_hits": [{"name": "mTABLE", "evidence_class": "donor", "is_target_proof": False}],
                    "payload_hits": [],
                    "cross_arch_shape_hits": [],
                    "conflicts": [],
                }
            },
        }
        master = {
            "resolution_status": "EXACT_DECODED_SHA256_MATCH",
            "decoded_rom_sha256": "a" * 64,
            "image_id": "ROMIMG:test",
            "candidate_master_rom_ids": ["CD102"],
            "application_disposition": "RESOLVED_UNIQUE_APPLICATION",
        }
        cross = {
            "pairwise_comparisons": [{
                "rom_a": "target.bin", "rom_b": "sibling.bin",
                "sha256_a": "a" * 64, "sha256_b": "e" * 64,
                "table_pairs": [{"table_a": 0x09000, "table_b": 0x09100, "stratum": "exact_table_relocated_axes_identical"}],
                "axis_matches": [{"address_a_hex": "0x09500", "address_b_hex": "0x09600", "payload_sha256": "c" * 64}],
            }],
            "semantic_equivalence_asserted": False,
            "is_target_proof": False,
        }
        provider = {
            "provider_id": "reader-trace",
            "availability_state": "unavailable",
            "reason": "missing trace file",
            "evidence_class": "heuristic",
            "source_paths": ["reader.json"],
            "source_hashes": {},
            "payload": {},
        }
        kwargs = dict(
            target=target,
            catalogue=catalogue,
            stages={"scan": {"status": "completed"}, "reader_trace": {"status": "unavailable"}},
            sources=[{"source_id": "target", "availability_state": "available", "observed_sha256": "d" * 64}],
            reference_matches=ref,
            masterrom_resolution=master,
            cross_rom_comparison=cross,
            provider_results=[provider],
        )
        first = build_run_dossier(**kwargs)
        second = build_run_dossier(**kwargs)
        self.assertEqual(first, second)
        self.assertEqual(first["schema"], RUN_DOSSIER_SCHEMA)
        candidate = first["candidate_evidence"][0]
        self.assertEqual(candidate["axis_evidence"][0]["axis"]["address"], 0x09500)
        self.assertFalse(candidate["reference_evidence"]["a2l_same_address_hits"][0]["is_target_proof"])
        self.assertEqual(candidate["cross_rom_evidence"]["table_pairs"][0]["table_b"], 0x09100)
        self.assertEqual(candidate["masterrom_context_ref"]["image_id"], "ROMIMG:test")
        self.assertEqual(first["masterrom_image_context"]["resolution_status"], "EXACT_DECODED_SHA256_MATCH")
        self.assertEqual(first["summary"]["unresolved_observation_count"], 1)
        self.assertEqual(first["summary"]["provider_unavailable_count"], 1)
        self.assertFalse(first["cross_rom_comparison"]["semantic_equivalence_asserted"])
        self.assertFalse(first["deterministic_id"] == "")

    def test_cross_rom_rows_require_exact_target_hash_on_endpoint_a(self):
        catalogue = self._catalogue()
        cross = {
            "pairwise_comparisons": [{
                "sha256_a": "not-target", "sha256_b": "a" * 64,
                "table_pairs": [{"table_a": 0x09000, "table_b": 0x09100}],
                "axis_matches": [{"address_a_hex": "0x09500"}],
            }]
        }
        result = build_run_dossier(
            target={"decoded_rom_sha256": "a" * 64},
            catalogue=catalogue, stages={}, cross_rom_comparison=cross,
        )
        self.assertEqual(result["candidate_evidence"][0]["cross_rom_evidence"]["table_pairs"], [])
        self.assertEqual(result["candidate_evidence"][0]["cross_rom_evidence"]["axis_matches"], [])

    def test_candidate_geometry_and_axis_conflicts_remain_explicit(self):
        catalogue = self._catalogue()
        catalogue["candidates"][0]["geometry_conflict"] = True
        catalogue["candidates"][0]["axis2_conflict"] = True
        result = build_run_dossier(target={}, catalogue=catalogue, stages={})
        self.assertEqual(
            {row["conflict_type"] for row in result["conflicts"]},
            {"geometry_conflict", "axis2_conflict"},
        )

    def test_reference_conflicts_do_not_inflate_geometry_axis_conflict_count(self):
        catalogue = self._catalogue()
        reference_matches = {
            "candidates": {
                "0x09000": {
                    "conflicts": [{"conflict_type": "address_geometry", "source": "synthetic"}]
                }
            }
        }
        result = build_run_dossier(
            target={"decoded_rom_sha256": "a" * 64},
            catalogue=catalogue,
            stages={},
            reference_matches=reference_matches,
        )
        self.assertEqual(result["summary"]["geometry_or_axis_conflict_count"], 0)
        self.assertEqual(result["summary"]["reference_conflict_count"], 1)
        self.assertEqual(
            [row["conflict_type"] for row in result["conflicts"]],
            ["reference_index_conflicts"],
        )

    def test_source_hash_mismatch_is_unavailable_not_available(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "source.json"
            path.write_text("{}", encoding="utf-8")
            source = source_record(
                "optional-json", path, evidence_class="heuristic",
                expected_sha256="0" * 64,
            )
            self.assertEqual(source["availability_state"], "unavailable")
            self.assertEqual(source["reason"], "source_hash_mismatch")
            self.assertEqual(source["observed_sha256"], sha256_file(path))

    def test_manifest_pins_artifacts_and_remains_deterministic(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            artifact = root / "catalogue.json"
            artifact_info = atomic_write_json(artifact, {"schema": "test", "count": 1})
            args = dict(
                target={"decoded_rom_sha256": "a" * 64},
                tool_sources=[{"path": "tools/context_aware_scantool.py", "sha256": "b" * 64}],
                sources=[{"source_id": "target", "observed_sha256": "a" * 64}],
                stages={"scan": {"status": "completed"}},
                artifacts=[artifact_info],
                command_line=["context_aware_scantool.py", "--rom", "target.bin"],
                working_directory=".",
                exit_status=0,
                logs={"stdout": "", "stderr": ""},
            )
            first = build_run_manifest(**args)
            second = build_run_manifest(**args)
            self.assertEqual(first, second)
            self.assertEqual(first["schema"], RUN_MANIFEST_SCHEMA)
            self.assertEqual(first["artifacts"][0]["sha256"], sha256_file(artifact))
            self.assertEqual(first["exit_status"], 0)
            self.assertNotIn("created_at", first)


    def test_gzip_json_is_deterministic_and_pins_compressed_and_plain_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            value = {"z": [1, 2], "schema": "gzip-test", "nested": {"x": True}}
            first = atomic_write_gzip_json(root / "first.json.gz", value)
            second = atomic_write_gzip_json(root / "second.json.gz", value)
            self.assertEqual(first["sha256"], second["sha256"])
            self.assertEqual((root / "first.json.gz").read_bytes(), (root / "second.json.gz").read_bytes())
            with gzip.open(root / "first.json.gz", "rt", encoding="utf-8") as stream:
                self.assertEqual(json.load(stream), value)
            self.assertEqual(first["compression"], "gzip")
            self.assertEqual(first["uncompressed_sha256"], second["uncompressed_sha256"])
            self.assertEqual(first["size_bytes"], (root / "first.json.gz").stat().st_size)
            with gzip.open(root / "first.json.gz", "rb") as stream:
                plain = stream.read()
            self.assertEqual(first["uncompressed_size_bytes"], len(plain))
            self.assertEqual(first["uncompressed_sha256"], hashlib.sha256(plain).hexdigest())


    def test_corpus_leads_join_by_role_extent_and_hash_and_remain_donor_only(self):
        catalogue = self._catalogue()
        rows = [
            {
                "role": "V22_ROOT", "addr": "0x09000", "bytes": "8",
                "payload_sha256": "b" * 64, "lock_tier": "LOCKED_MULTI_KEY_HIGH_CONFIDENCE",
                "is_raw_v22": "True", "v22_name": "Raw table", "external_xml_names": "donor name",
            },
            {
                "role": "V22_RAW_AXIS", "addr": "0x09500", "bytes": "4",
                "payload_sha256": "c" * 64, "lock_tier": "SH7058_CONSERVED_UNLABELED",
                "is_raw_v22": "True", "v22_name": "Raw axis", "external_xml_names": "",
            },
            {
                "role": "V22_ROOT", "addr": "0x09000", "bytes": "16",
                "payload_sha256": "d" * 64, "lock_tier": "EL19A_OR_MR20_SPECIFIC_RAW",
                "is_raw_v22": "True", "v22_name": "Conflicting root", "external_xml_names": "",
            },
            {
                "role": "V22_ROOT", "addr": "0x09500", "bytes": "4",
                "payload_sha256": "c" * 64, "lock_tier": "DONOR_HYPOTHESIS_ONLY",
                "is_raw_v22": "True", "v22_name": "Cross-type address", "external_xml_names": "",
            },
            {
                "role": "V22_ROOT", "addr": "0x0A000", "bytes": "8",
                "payload_sha256": "e" * 64, "lock_tier": "EL19A_OR_MR20_SPECIFIC_RAW",
                "is_raw_v22": "True", "v22_name": "No counterpart", "external_xml_names": "",
            },
            {
                "role": "V22_ROOT", "addr": "0x09000", "bytes": "8",
                "payload_sha256": "b" * 64, "lock_tier": "LOCKED_MULTI_KEY_HIGH_CONFIDENCE",
                "is_raw_v22": "True", "v22_name": "Duplicate donor row", "external_xml_names": "another donor name",
            },
        ]
        provider = {
            "provider_id": "sh705x.variant_metadata",
            "availability_state": "available",
            "reason": "payload loaded from hash-validated sources",
            "evidence_class": "cross_arch",
            "source_paths": [
                "EL19A_V22_541ROM_319XML_TRANSITIVE_LEADS_V1.tsv",
                "NISSAN_RENAULT_CORPUS_AUTO_DEF_SWEEP_V1.manifest.json",
            ],
            "source_hashes": {"lead.tsv": "f" * 64, "manifest.json": "1" * 64},
            "payload": {
                "corpus_leads": {
                    "schema": "nissan-v22-corpus-leads-v1",
                    "row_count": len(rows),
                    "rows": rows,
                    "target_rom_sha256": "a" * 64,
                    "manifest_sha256": "1" * 64,
                    "lead_tsv_sha256": "f" * 64,
                    "evidence_class": "donor",
                    "is_target_proof": False,
                    "semantic_equivalence_asserted": False,
                }
            },
        }
        kwargs = dict(
            target={"decoded_rom_sha256": "a" * 64},
            catalogue=catalogue,
            stages={"scan": {"status": "completed"}},
            provider_results=[provider],
        )
        first = build_run_dossier(**kwargs)
        second = build_run_dossier(**kwargs)
        self.assertEqual(first, second)

        reconciliation = first["corpus_lead_reconciliation"]
        self.assertEqual(reconciliation["row_count"], 6)
        self.assertEqual(reconciliation["summary"], {
            "exact_table_matches": 2,
            "exact_axis_matches": 1,
            "address_only": 1,
            "extent_or_payload_conflict": 1,
            "no_scanner_counterpart": 1,
        })
        statuses = [row["join_status"] for row in reconciliation["rows"]]
        self.assertEqual(statuses, [
            "EXACT_TARGET_EXTENT_AND_PAYLOAD_MATCH",
            "EXACT_TARGET_EXTENT_AND_PAYLOAD_MATCH",
            "EXTENT_OR_PAYLOAD_CONFLICT",
            "ADDRESS_ONLY",
            "NO_SCANNER_COUNTERPART",
            "EXACT_TARGET_EXTENT_AND_PAYLOAD_MATCH",
        ])
        for row in reconciliation["rows"]:
            self.assertEqual(row["evidence_class"], "donor")
            self.assertFalse(row["is_target_proof"])
            self.assertFalse(row["semantic_equivalence_asserted"])

        candidate = first["candidate_evidence"][0]
        self.assertEqual(len(candidate["corpus_lead_evidence"]), 3)
        self.assertEqual(
            len(candidate["axis_evidence"][0]["corpus_lead_evidence"]),
            1,
        )
        self.assertEqual(first["summary"]["corpus_lead_row_count"], 6)
        self.assertEqual(first["summary"]["corpus_lead_join_counts"]["no_scanner_counterpart"], 1)

    def test_reader_trace_records_reconcile_with_explicit_address_space_and_target_hash(self):
        catalogue = self._catalogue()
        file_candidate = catalogue["candidates"][0]
        rom_candidate = dict(file_candidate)
        rom_candidate.update({
            "candidate_id": "cand:test#SH7058:rom_ea:0x09000",
            "identity_key": {"decoded_rom_sha256": "a" * 64, "address_space": "rom_ea"},
            "address_space": "rom_ea",
            "ea": 0x09000,
            "file_offset": None,
        })
        catalogue["candidates"].append(rom_candidate)

        def graph(trace_id, address_space="rom_ea", address=0x09000, digest="a" * 64):
            target_object = {"address_space": address_space, "byte_extent": 8, "payload_sha256": "b" * 64}
            target_object["ea" if address_space == "rom_ea" else "file_offset"] = address
            return {
                "schema_version": "sh705x-reader-trace-graph-v0.2",
                "trace_id": trace_id,
                "artifact": {"decoded_sha256": digest},
                "target_object": target_object,
                "call_ref": {"call_pc": 0x22010, "helper_ea": 0x22E10},
            }

        provider = {
            "provider_id": "sh705x.reader_trace",
            "availability_state": "available",
            "reason": "",
            "evidence_class": "heuristic",
            "source_paths": ["one.json", "two.json", "three.json", "four.json", "five.json", "six.json", "seven.json"],
            "source_hashes": {},
            "payload": {
                "01.json": graph("match-rom-ea"),
                "02.json": graph("wrong-target-hash", digest="c" * 64),
                "03.json": graph("no-counterpart", address=0x09999),
                "04.json": graph("match-file-offset", address_space="file_offset"),
                "05.json": graph("second-rom-ea-match"),
                "06.json": graph("incomplete-address", address=None),
                "07.json": {"trace_id": "missing-target-hash", "target_object": {"address_space": "rom_ea", "ea": 0x9000}, "call_ref": {}},
            },
        }
        result = build_run_dossier(
            target={"decoded_rom_sha256": "a" * 64},
            catalogue=catalogue,
            stages={"reader_trace": {"status": "available"}},
            provider_results=[provider],
        )

        reconciliation = result["reader_trace_reconciliation"]
        self.assertEqual(reconciliation["status"], "AVAILABLE")
        self.assertEqual(reconciliation["row_count"], 7)
        self.assertEqual(reconciliation["matched_record_count"], 3)
        self.assertEqual(reconciliation["unmatched_record_count"], 4)
        self.assertEqual(reconciliation["available_but_unattached_count"], 4)
        self.assertEqual(reconciliation["summary"]["TARGET_ROM_HASH_MISMATCH"], 1)
        self.assertEqual(reconciliation["summary"]["NO_SCANNER_COUNTERPART"], 1)
        self.assertEqual(reconciliation["summary"]["ADDRESS_IDENTITY_INCOMPLETE"], 1)
        self.assertEqual(reconciliation["summary"]["TARGET_ROM_IDENTITY_MISSING"], 1)

        candidates = {row["candidate_id"]: row for row in result["candidate_evidence"]}
        self.assertEqual(len(candidates[file_candidate["candidate_id"]]["reader_trace_evidence"]), 1)
        self.assertEqual(len(candidates[rom_candidate["candidate_id"]]["reader_trace_evidence"]), 2)
        self.assertFalse(candidates[rom_candidate["candidate_id"]]["reader_trace_evidence"][0]["is_target_proof"])
        self.assertEqual(result["summary"]["reader_trace_row_count"], 7)
        self.assertEqual(result["summary"]["reader_trace_available_but_unattached_count"], 4)

    def test_reader_trace_rom_ea_crosswalk_uses_callsite_helper_and_exact_span_identity(self):
        catalogue = self._catalogue()
        candidate = catalogue["candidates"][0]
        candidate.update({
            "call_pcs": [0x648D8],
            "helper_addresses": [0x22FAC],
            "spans": [{
                "start": 0x10F8A,
                "end_exclusive": 0x10FCA,
                "byte_length": 64,
                "sha256": "b" * 64,
            }],
            "base": 0x10F8A,
            "file_offset": 0x10F8A,
            "base_hex": "0x10F8A",
            "candidate_id": "cand:target:file_offset:0x10F8A",
        })
        duplicate_payload_decoy = dict(candidate)
        duplicate_payload_decoy.update({
            "candidate_id": "cand:target:file_offset:0x12D58",
            "base": 0x12D58,
            "file_offset": 0x12D58,
            "base_hex": "0x12D58",
            "call_pcs": [0x6810A, 0x68188],
            "helper_addresses": [0x2319C],
            "spans": [{
                "start": 0x12D58,
                "end_exclusive": 0x12D98,
                "byte_length": 64,
                "sha256": "b" * 64,
            }],
        })
        catalogue["candidates"] = [candidate, duplicate_payload_decoy]

        provider = {
            "provider_id": "sh705x.reader_trace",
            "availability_state": "available",
            "evidence_class": "heuristic",
            "source_paths": ["trace.json"],
            "payload": {
                "trace.json": {
                    "schema_version": "sh705x-reader-trace-graph-v0.2",
                    "trace_id": "reader-ea-0x10f8a",
                    "artifact": {"decoded_sha256": "a" * 64},
                    "target_object": {
                        "address_space": "rom_ea",
                        "ea": 0x10F8A,
                        "byte_extent": 64,
                        "payload_sha256": "b" * 64,
                    },
                    "call_ref": {"call_pc": 0x648D8, "helper_ea": 0x22FAC},
                }
            },
        }
        result = build_run_dossier(
            target={"decoded_rom_sha256": "a" * 64},
            catalogue=catalogue,
            stages={},
            provider_results=[provider],
        )
        reconciliation = result["reader_trace_reconciliation"]
        record = reconciliation["records"][0]
        self.assertEqual(record["join_status"], "MATCHED_CALLSITE_ANCHORED_CONTENT_CROSSWALK")
        self.assertEqual(record["candidate_ids"], [candidate["candidate_id"]])
        self.assertEqual(record["address_translation"]["source_address_space"], "rom_ea")
        self.assertEqual(record["address_translation"]["target_address_space"], "file_offset")
        self.assertEqual(record["address_translation"]["target_address"], 0x10F8A)
        self.assertEqual(record["address_translation"]["scope"], "single reader object span only")
        self.assertFalse(record["address_translation"]["global_rom_ea_to_file_offset_map_asserted"])
        self.assertEqual(reconciliation["matched_record_count"], 1)
        self.assertEqual(reconciliation["unmatched_record_count"], 0)

        candidate_rows = {row["candidate_id"]: row for row in result["candidate_evidence"]}
        attached = candidate_rows[candidate["candidate_id"]]["reader_trace_evidence"]
        self.assertEqual(len(attached), 1)
        self.assertEqual(attached[0]["mapped_address_space"], "file_offset")
        self.assertEqual(attached[0]["mapped_address"], 0x10F8A)
        self.assertEqual(candidate_rows[duplicate_payload_decoy["candidate_id"]]["reader_trace_evidence"], [])

    def test_reader_trace_crosswalk_rejects_missing_or_mismatched_code_anchors(self):
        catalogue = self._catalogue()
        candidate = catalogue["candidates"][0]
        candidate.update({
            "call_pcs": [0x648D8],
            "helper_addresses": [0x22FAC],
            "spans": [{"start": 0x09000, "end_exclusive": 0x09008, "byte_length": 8, "sha256": "b" * 64}],
        })
        provider = {
            "provider_id": "sh705x.reader_trace",
            "availability_state": "available",
            "evidence_class": "heuristic",
            "source_paths": ["trace.json"],
            "payload": {
                "trace.json": {
                    "schema_version": "sh705x-reader-trace-graph-v0.2",
                    "trace_id": "missing-helper-anchor",
                    "artifact": {"decoded_sha256": "a" * 64},
                    "target_object": {
                        "address_space": "rom_ea", "ea": 0x09000,
                        "byte_extent": 8, "payload_sha256": "b" * 64,
                    },
                    "call_ref": {"call_pc": 0x648D8},
                }
            },
        }
        result = build_run_dossier(
            target={"decoded_rom_sha256": "a" * 64},
            catalogue=catalogue,
            stages={},
            provider_results=[provider],
        )
        record = result["reader_trace_reconciliation"]["records"][0]
        self.assertEqual(record["join_status"], "ADDRESS_SPACE_MISMATCH")
        self.assertEqual(record["candidate_ids"], [])
        self.assertIsNone(record["address_translation"])

    def test_reader_trace_crosswalk_rejects_ambiguous_anchored_span_matches(self):
        catalogue = self._catalogue()
        first = catalogue["candidates"][0]
        first.update({
            "call_pcs": [0x648D8],
            "helper_addresses": [0x22FAC],
            "spans": [{"start": 0x09000, "end_exclusive": 0x09008, "byte_length": 8, "sha256": "b" * 64}],
        })
        second = dict(first)
        second.update({
            "candidate_id": "cand:test#SH7058:file_offset:0x09100",
            "base": 0x09100,
            "file_offset": 0x09100,
            "base_hex": "0x09100",
            "spans": [{"start": 0x09100, "end_exclusive": 0x09108, "byte_length": 8, "sha256": "b" * 64}],
        })
        catalogue["candidates"] = [first, second]
        provider = {
            "provider_id": "sh705x.reader_trace",
            "availability_state": "available",
            "evidence_class": "heuristic",
            "source_paths": ["trace.json"],
            "payload": {
                "trace.json": {
                    "schema_version": "sh705x-reader-trace-graph-v0.2",
                    "trace_id": "ambiguous-reader-span",
                    "artifact": {"decoded_sha256": "a" * 64},
                    "target_object": {
                        "address_space": "rom_ea", "ea": 0x09000,
                        "byte_extent": 8, "payload_sha256": "b" * 64,
                    },
                    "call_ref": {"call_pc": 0x648D8, "helper_ea": 0x22FAC},
                }
            },
        }
        result = build_run_dossier(
            target={"decoded_rom_sha256": "a" * 64},
            catalogue=catalogue,
            stages={},
            provider_results=[provider],
        )
        record = result["reader_trace_reconciliation"]["records"][0]
        self.assertEqual(record["join_status"], "AMBIGUOUS_CALLSITE_ANCHORED_CONTENT_CROSSWALK")
        self.assertEqual(record["candidate_ids"], [])
        self.assertEqual(result["reader_trace_reconciliation"]["matched_record_count"], 0)
        self.assertEqual(result["reader_trace_reconciliation"]["unmatched_record_count"], 1)

    def test_reader_trace_never_joins_rom_ea_to_same_numeric_file_offset(self):
        provider = {
            "provider_id": "sh705x.reader_trace",
            "availability_state": "available",
            "evidence_class": "heuristic",
            "source_paths": ["trace.json"],
            "payload": {
                "trace.json": {
                    "schema_version": "sh705x-reader-trace-graph-v0.1",
                    "trace_id": "rom-ea-only",
                    "artifact": {"decoded_sha256": "a" * 64},
                    "target_object": {"address_space": "rom_ea", "ea": 0x09000, "byte_extent": 8},
                    "call_ref": {"call_pc": 0x22010},
                }
            },
        }
        result = build_run_dossier(
            target={"decoded_rom_sha256": "a" * 64},
            catalogue=self._catalogue(),
            stages={},
            provider_results=[provider],
        )
        record = result["reader_trace_reconciliation"]["records"][0]
        self.assertEqual(record["join_status"], "ADDRESS_SPACE_MISMATCH")
        self.assertEqual(record["candidate_ids"], [])
        self.assertEqual(result["summary"]["reader_trace_matched_record_count"], 0)
        self.assertEqual(result["candidate_evidence"][0]["reader_trace_evidence"], [])

    def test_corpus_lead_provider_unavailable_is_not_zero_matches(self):
        provider = {
            "provider_id": "sh705x.variant_metadata",
            "availability_state": "unavailable",
            "reason": "manifest target-ROM SHA-256 does not match scanned target",
            "evidence_class": "cross_arch",
            "source_paths": ["EL19A_V22_541ROM_319XML_TRANSITIVE_LEADS_V1.tsv"],
            "source_hashes": {},
            "payload": {},
        }
        result = build_run_dossier(
            target={"decoded_rom_sha256": "a" * 64},
            catalogue=self._catalogue(),
            stages={"variant_metadata": {"status": "unavailable"}},
            provider_results=[provider],
        )
        self.assertEqual(result["corpus_lead_reconciliation"]["status"], "SOURCE_UNAVAILABLE")
        self.assertEqual(result["corpus_lead_reconciliation"]["row_count"], 0)
        self.assertIn("does not match", result["corpus_lead_reconciliation"]["reason"])

    def test_direct_reader_inventory_is_separate_from_calibration_candidates_and_axes(self):
        catalogue = self._catalogue()
        catalogue["direct_reader_candidates"] = [{
            "candidate_id": "direct-read:test:0x09000",
            "object_base": 0x09000,
            "extent_bytes": 4,
            "candidate_kind": "DIRECT_ROM_READ",
            "is_target_proof": False,
        }]
        catalogue["direct_reader_observations"] = [{
            "observation_id": "direct-observation:test",
            "reader_pc": 0x22010,
            "is_target_proof": False,
        }]
        catalogue["direct_reader_coverage"] = {
            "direct_rom_read_candidate_count": 1,
            "direct_rom_read_observation_count": 1,
            "routine_omitted_by_budget": 0,
        }
        result = build_run_dossier(
            target={"decoded_rom_sha256": "a" * 64},
            catalogue=catalogue,
            stages={"direct_reader_scan": {"status": "completed"}},
        )
        inventory = result["direct_reader_inventory"]
        self.assertEqual(inventory["candidate_count"], 1)
        self.assertEqual(inventory["observation_count"], 1)
        self.assertTrue(inventory["evidence_policy"]["separate_from_helper_lookup_candidates"])
        self.assertFalse(inventory["evidence_policy"]["added_to_calibration_candidate_evidence"])
        self.assertFalse(inventory["evidence_policy"]["added_to_axes"])
        self.assertEqual(result["summary"]["direct_reader_candidate_count"], 1)
        self.assertEqual(result["summary"]["candidate_count"], 1)
        self.assertEqual(len(result["candidate_evidence"]), 1)
        self.assertNotEqual(result["candidate_evidence"][0]["candidate_id"], "direct-read:test:0x09000")

    def test_direct_reader_audit_remains_a_separate_dossier_collection(self):
        audit = {
            "schema": "sh705x-audited-direct-reader-evidence-v1",
            "status": "available",
            "object_count": 1,
            "reader_path_count": 1,
            "objects": [{
                "object_id": "WO90280-0x0F316",
                "address_value": 0x0F316,
                "end_exclusive_value": 0x0F31E,
                "byte_extent": 8,
                "is_target_proof": False,
                "raw_rom_bytes_independently_redecoded": False,
            }],
            "reader_paths": [{"path_id": "AP-test", "is_target_proof": False}],
            "regression_examples": [
                {"object_id": "WO90203-0x10BAE", "start": 0x10BAE, "end_exclusive": 0x10BBE},
                {"object_id": "WO90280-0x0F316", "start": 0x0F316, "end_exclusive": 0x0F31E},
            ],
            "promotion_performed": False,
        }
        result = build_run_dossier(
            target={"decoded_rom_sha256": "a" * 64},
            catalogue=self._catalogue(),
            stages={},
            direct_reader_audit=audit,
        )
        self.assertEqual(result["direct_reader_audit"], audit)
        self.assertEqual(result["summary"]["direct_reader_audit_object_count"], 1)
        self.assertEqual(result["summary"]["direct_reader_audit_path_count"], 1)
        self.assertEqual(result["summary"]["direct_reader_audit_regression_example_count"], 2)
        self.assertEqual(result["summary"]["candidate_count"], 1)
        self.assertEqual(result["candidate_evidence"][0]["address"]["base"], 0x09000)
        self.assertFalse(result["direct_reader_audit"]["promotion_performed"])

    def test_corpus_lead_provider_not_requested_preserves_minimal_dossier_shape(self):
        result = build_run_dossier(
            target={"decoded_rom_sha256": "a" * 64},
            catalogue=self._catalogue(),
            stages={},
            provider_results=[{
                "provider_id": "sh705x.variant_metadata",
                "availability_state": "not_requested",
                "reason": "No optional source paths supplied",
                "evidence_class": "cross_arch",
                "source_paths": [],
                "source_hashes": {},
                "payload": {},
            }],
        )
        self.assertNotIn("corpus_lead_reconciliation", result)
        self.assertNotIn("corpus_lead_row_count", result["summary"])


    def test_scan_diff_tracks_candidate_axis_observation_and_anchor_transitions(self):
        target_sha = "a" * 64
        before_catalogue = {
            "schema": "sh705x-per-address-catalogue-v1",
            "manifest": {"address_space": "file_offset"},
            "candidates": [{
                "candidate_id": "before-cand",
                "base": 0x09000, "base_hex": "0x09000", "address_space": "file_offset",
                "geometry_variants": [{"dim1": 16, "dim2": 16}],
                "geometry_conflict": False, "axis1_conflict": False, "axis2_conflict": False,
                "axis_links": [],
            }],
            "axes": [],
            "observations": [{
                "base": 0x09000, "base_hex": "0x09000", "call_pc": 0x22010,
                "call_pc_hex": "0x22010", "helper_ea": 0x22E10,
                "resolution_status": "candidate_resolved",
            }],
            "scalar_candidates": [],
            "implicit_grids": {},
        }
        after_catalogue = {
            "schema": "sh705x-per-address-catalogue-v1",
            "manifest": {"address_space": "file_offset"},
            "candidates": [
                {
                    "candidate_id": "after-cand",
                    "base": 0x09000, "base_hex": "0x09000", "address_space": "file_offset",
                    "geometry_variants": [{"dim1": 16, "dim2": 16}],
                    "geometry_conflict": False, "axis1_conflict": False, "axis2_conflict": False,
                    "axis_links": [{"role": "axis1", "axis_id": "axis:0E1CC"}],
                },
                {
                    "candidate_id": "recovered",
                    "base": 0x09D36, "base_hex": "0x09D36", "address_space": "file_offset",
                    "geometry_variants": [{"dim1": 16, "dim2": 16}],
                    "geometry_conflict": False, "axis1_conflict": False, "axis2_conflict": False,
                    "axis_links": [{"role": "axis1", "axis_id": "axis:0E1CC"}],
                },
            ],
            "axes": [{
                "axis_id": "axis:0E1CC", "address": 0x0E1CC, "address_hex": "0x0E1CC",
                "address_space": "file_offset", "count": 16, "axis_type": "uint8",
                "payload_sha256": "c" * 64,
            }],
            "observations": [
                {
                    "base": 0x09000, "base_hex": "0x09000", "call_pc": 0x22010,
                    "call_pc_hex": "0x22010", "helper_ea": 0x22E10,
                    "resolution_status": "candidate_resolved",
                },
                {
                    "base": 0x09D36, "base_hex": "0x09D36", "call_pc": 0x22120,
                    "call_pc_hex": "0x22120", "helper_ea": 0x22E10,
                    "resolution_status": "candidate_resolved",
                },
            ],
            "scalar_candidates": [],
            "implicit_grids": {},
        }
        before_catalogue["candidates"].append({
            "candidate_id": "uprev-mirror", "base": 0x0C0260, "base_hex": "0x0C0260",
            "address_space": "file_offset", "geometry_variants": [{
                "byte_length": 512, "payload_sha256": "d" * 64,
            }], "geometry_conflict": False, "axis1_conflict": False, "axis2_conflict": False,
            "axis_links": [],
        })
        after_catalogue["candidates"].append({
            "candidate_id": "uprev-mirror", "base": 0x0C0260, "base_hex": "0x0C0260",
            "address_space": "file_offset", "geometry_variants": [{
                "byte_length": 512, "payload_sha256": "d" * 64,
            }], "geometry_conflict": False, "axis1_conflict": False, "axis2_conflict": False,
            "axis_links": [],
        })
        before_manifest = {
            "run_status": "success", "deterministic_id": "before-run",
            "target": {"decoded_rom_sha256": target_sha, "processor_profile": "SH7058", "address_space": "file_offset"},
            "stages": {"scan": {"helper_call_flow_mode": "bounded"}, "address_aliases": {"alias_resolved_arguments": 20}},
            "command_line": ["context_aware_scantool.py", "--helper-call-flow-mode", "bounded"],
            "tool_sources": [{"path": "scanner.py", "observed_sha256": "b" * 64}],
            "sources": [],
        }
        after_manifest = {
            "run_status": "success", "deterministic_id": "after-run",
            "target": {"decoded_rom_sha256": target_sha, "processor_profile": "SH7058", "address_space": "file_offset"},
            "stages": {"scan": {"helper_call_flow_mode": "cfg"}, "address_aliases": {"alias_resolved_arguments": 187}},
            "command_line": ["context_aware_scantool.py", "--helper-call-flow-mode", "cfg"],
            "tool_sources": [{"path": "scanner.py", "observed_sha256": "b" * 64}],
            "sources": [],
        }
        anchors = {
            "schema": "sh705x-scan-calibration-anchor-set-v1",
            "target_decoded_rom_sha256": target_sha,
            "anchors": [
                {"anchor_id": "map-09D36", "address": "0x09D36", "address_space": "file_offset", "expected_role": "map"},
                {"anchor_id": "scalar-09964", "address": "0x09964", "address_space": "file_offset", "expected_role": "scalar"},
                {"anchor_id": "uprev-mirror-0C0260", "address": "0x0C0260", "address_space": "file_offset", "expected_role": "UpRev mirror", "anchor_class": "uprev_mirror_page", "expected_storage": {"byte_length": 512, "payload_sha256": "d" * 64}},
            ],
            "independent_provider_expectations": {
                "provider_id": "uprev_known_good_xml",
                "expected_placement_count": 29,
                "scanner_detection_is_not_implied": True,
            },
        }
        before_scan_export = {
            "summary": {"helper_count": 1, "call_count": 1, "resolved_call_count": 1, "unresolved_call_count": 0},
            "helpers": [{"address": 0x22E10, "address_hex": "0x22E10", "kind": "2D_AXIS"}],
            "calls": [{"call_pc": 0x22010, "helper": 0x22E10, "call_form": "bsr", "table": 0x09000}],
        }
        after_scan_export = {
            "summary": {"helper_count": 1, "call_count": 2, "resolved_call_count": 2, "unresolved_call_count": 0},
            "helpers": [{"address": 0x22E10, "address_hex": "0x22E10", "kind": "2D_AXIS"}],
            "calls": [
                {"call_pc": 0x22010, "helper": 0x22E10, "call_form": "bsr", "table": 0x09000},
                {"call_pc": 0x22120, "helper": 0x22E10, "call_form": "bsr", "table": 0x09D36},
            ],
            "cfg_coverage": {
                "schema": "sh705x-helper-call-cfg-coverage-v1",
                "function_count": 1,
                "function_counts_by_status": {"BOUNDED_COMPLETE": 1},
                "termination_counts": {"normal_return": 1},
                "functions": [{
                    "function_start": 0x22000, "function_start_hex": "0x22000",
                    "coverage_status": "BOUNDED_COMPLETE", "states_explored": 4,
                    "termination_counts": {"normal_return": 1},
                }],
            },
        }
        result = build_scan_diff(
            before_catalogue=before_catalogue, after_catalogue=after_catalogue,
            before_manifest=before_manifest, after_manifest=after_manifest,
            calibration_anchor_manifest=anchors,
            before_scan_export=before_scan_export,
            after_scan_export=after_scan_export,
        )
        self.assertEqual(result["schema"], "context-aware-sh705x-scan-differential-v1")
        self.assertEqual(result["summary"]["candidate_roots_delta"], 1)
        self.assertEqual(result["summary"]["axis_vectors_delta"], 1)
        self.assertEqual(result["summary"]["helper_observations_delta"], 1)
        self.assertEqual(result["summary"]["alias_resolved_arguments_before"], 20)
        self.assertEqual(result["summary"]["alias_resolved_arguments_after"], 187)
        self.assertEqual(result["summary"]["alias_resolved_arguments_delta"], 167)
        anchors_by_id = {row["anchor_id"]: row for row in result["known_positive_anchor_outcomes"]}
        self.assertEqual(anchors_by_id["map-09D36"]["transition"], "recovered")
        self.assertEqual(anchors_by_id["scalar-09964"]["transition"], "still_missing")
        self.assertEqual(anchors_by_id["uprev-mirror-0C0260"]["transition"], "retained")
        self.assertIs(anchors_by_id["uprev-mirror-0C0260"]["after"]["payload_match"], True)
        self.assertEqual(anchors_by_id["uprev-mirror-0C0260"]["after"]["payload_status"], "EXACT_EXTENT_AND_PAYLOAD_MATCH")
        self.assertEqual(result["independent_provider_expectations"]["expected_placement_count"], 29)
        self.assertTrue(result["interpretation_limits"]["scanner_detection_is_distinct_from_xml_provider_inclusion"])
        self.assertTrue(result["interpretation_limits"]["precision_not_estimated_without_adjudicated_negative_set"])
        self.assertEqual(result["candidate_evidence_attribution"]["newly_detected"][0]["associated_call_pcs"], ["0x22120"])
        self.assertEqual(result["scanner_execution"]["helper_inventory"]["unchanged_count"], 1)
        self.assertEqual(result["scanner_execution"]["call_inventory"]["added_count"], 1)
        self.assertEqual(result["scanner_execution"]["after"]["cfg_coverage"]["function_count"], 1)
        self.assertEqual(result["scanner_execution"]["cfg_function_coverage"]["function_count_delta"], None)
        self.assertEqual(result, build_scan_diff(
            before_catalogue=before_catalogue, after_catalogue=after_catalogue,
            before_manifest=before_manifest, after_manifest=after_manifest,
            calibration_anchor_manifest=anchors,
            before_scan_export=before_scan_export,
            after_scan_export=after_scan_export,
        ))

    def test_scan_diff_rejects_different_target_rom_hashes(self):
        before = {"run_status": "success", "target": {"decoded_rom_sha256": "a" * 64}}
        after = {"run_status": "success", "target": {"decoded_rom_sha256": "b" * 64}}
        with self.assertRaisesRegex(ValueError, "same exact decoded ROM"):
            build_scan_diff(
                before_catalogue={}, after_catalogue={},
                before_manifest=before, after_manifest=after,
            )


if __name__ == "__main__":
    unittest.main()
