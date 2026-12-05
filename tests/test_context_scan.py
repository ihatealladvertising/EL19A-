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
                "address_hex": "0x09500", "type": "uint8", "count": 4,
                "payload_sha256": "c" * 64, "consumer_tables": [0x09000],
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


if __name__ == "__main__":
    unittest.main()
