import builtins
import hashlib
import importlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from lib.romtool.context_scan import atomic_write_gzip_json, atomic_write_json, build_run_manifest, sha256_file
from tools import context_aware_scantool as cli


class ContextAwareScanCliTests(unittest.TestCase):
    def _mock_pipeline(self, decoded):
        scan_doc = {
            "schema": "sh7058-cross-rom-scan-v1",
            "input": {"decoded_rom_sha256": hashlib.sha256(decoded).hexdigest()},
            "tool": {"name": "synthetic", "source_sha256": "a" * 64},
            "layout": {"inference_method": "synthetic"},
            "summary": {
                "helper_count": 1, "call_count": 1,
                "resolved_call_count": 1, "unresolved_call_count": 0,
                "unique_resolved_table_bases": 1,
            },
            "helpers": [],
            "calls": [{"call_pc": 0x22000, "table": 0x9000}],
            "tables": [],
        }
        catalogue = {
            "schema": "sh705x-per-address-catalogue-v1",
            "manifest": {"address_space": "file_offset", "processor_profile": "SH7058"},
            "candidates": [{
                "candidate_id": "cand:synthetic#file_offset:0x09000",
                "identity_key": {"decoded_rom_sha256": hashlib.sha256(decoded).hexdigest()},
                "base": 0x9000, "base_hex": "0x09000",
                "address_space": "file_offset", "ea": None, "file_offset": 0x9000,
                "evidence_class": "target",
                "geometry_variants": [], "geometry_conflict": False,
                "axis1_variants": [], "axis2_variants": [],
                "axis1_conflict": False, "axis2_conflict": False,
                "axis_links": [], "spans": [],
            }],
            "observations": [{
                "base": 0x9000, "base_hex": "0x09000",
                "call_pc": 0x22000, "call_pc_hex": "0x22000",
                "resolution_status": "candidate_resolved",
            }],
            "axes": [],
        }
        return scan_doc, catalogue

    def test_run_manifest_identity_ignores_output_and_working_directory_locations(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            out_a = root / "run-a"
            out_b = root / "run-b"
            out_a.mkdir()
            out_b.mkdir()
            artifact = {"sha256": "a" * 64, "size_bytes": 123}
            rows_a = cli._portable_artifact_rows(
                [{**artifact, "path": str(out_a / "scan_export.json")}], out_a
            )
            rows_b = cli._portable_artifact_rows(
                [{**artifact, "path": str(out_b / "scan_export.json")}], out_b
            )
            common = {
                "target": {"decoded_rom_sha256": "b" * 64},
                "tool_sources": [{"path": "tools/scanner.py", "sha256": "c" * 64}],
                "sources": [{"source_id": "target", "sha256": "b" * 64}],
                "stages": {"scan": {"status": "completed"}},
                "exit_status": 0,
            }
            first = build_run_manifest(
                **common,
                artifacts=rows_a,
                command_line=["context_aware_scantool.py", "--rom", "target.bin", "--out-dir", str(out_a)],
                working_directory=str(root / "cwd-a"),
            )
            second = build_run_manifest(
                **common,
                artifacts=rows_b,
                command_line=["context_aware_scantool.py", "--rom", "target.bin", "--out-dir", str(out_b)],
                working_directory=str(root / "cwd-b"),
            )
            self.assertEqual(rows_a, rows_b)
            self.assertEqual(first["deterministic_id"], second["deterministic_id"])
            self.assertNotEqual(first["command_line"], second["command_line"])
            self.assertNotEqual(first["working_directory"], second["working_directory"])

    def test_parser_uses_unknown_profile_and_file_offset_defaults(self):
        args = cli._parser().parse_args(["--rom", "target.bin", "--out-dir", "out"])
        self.assertEqual(args.profile, "UNKNOWN")
        self.assertEqual(args.address_space, "file_offset")
        self.assertEqual(args.helper_call_flow_mode, "bounded")
        self.assertEqual(args.scan_strategy, "helper-first")
        self.assertEqual(args.pattern_min_points, 6)
        self.assertEqual(args.pattern_min_distinct, 4)
        self.assertFalse(args.pattern_include_32bit)
        self.assertEqual(args.pattern_max_controls, 64)
        self.assertIsNone(args.address_map)
        self.assertEqual(args.compare_address_map, [])
        alias_args = cli._parser().parse_args([
            "--rom", "target.bin", "--out-dir", "out",
            "--address-map", "aliases.json", "--compare-rom", "sibling.bin",
            "--compare-address-map", "sibling-aliases.json",
        ])
        self.assertEqual(alias_args.address_map, "aliases.json")
        self.assertEqual(alias_args.compare_address_map, ["sibling-aliases.json"])
        self.assertFalse(args.include_pinned_direct_reader_audit)
        self.assertFalse(args.direct_reader_scan)
        self.assertIsNone(args.direct_reader_code_start)
        cfg_args = cli._parser().parse_args(["--rom", "target.bin", "--out-dir", "out", "--helper-call-flow-mode", "cfg"])
        self.assertEqual(cfg_args.helper_call_flow_mode, "cfg")
        pat_args = cli._parser().parse_args(["--rom", "target.bin", "--out-dir", "out", "--scan-strategy", "pattern-first", "--pattern-include-32bit"])
        self.assertEqual(pat_args.scan_strategy, "pattern-first")
        self.assertTrue(pat_args.pattern_include_32bit)
        hyb_args = cli._parser().parse_args(["--rom", "target.bin", "--out-dir", "out", "--scan-strategy", "hybrid"])
        self.assertEqual(hyb_args.scan_strategy, "hybrid")
        with self.assertRaises(SystemExit):
            cli._parser().parse_args(["--rom", "target.bin", "--out-dir", "out", "--address-space", "rom_ea"])


    def test_masterrom_gzip_context_uses_exact_decoded_sha256(self):
        decoded = b"synthetic target with exact MasterROM image"
        decoded_sha = hashlib.sha256(decoded).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rom_path = root / "target.bin"
            rom_path.write_bytes(b"container bytes")
            context_path = root / "masterrom_context.json.gz"
            context = {
                "schema": "nissan-masterrom-application-context-v1",
                "context_sha256": "synthetic-context-hash",
                "images": [{
                    "image_id": "ROMIMG:synthetic",
                    "decoded_rom_sha256": decoded_sha,
                    "candidate_application_ids": ["masterrom:CD003"],
                    "candidate_master_rom_ids": ["CD003"],
                    "application_disposition": "RESOLVED_UNIQUE_APPLICATION",
                    "application_memberships": [],
                }],
            }
            atomic_write_gzip_json(context_path, context)
            context_sha = sha256_file(context_path)
            out_dir = root / "masterrom-run"
            scan_doc, catalogue = self._mock_pipeline(decoded)
            output = io.StringIO()
            with (
                mock.patch.object(cli, "load_any_rom", return_value=decoded),
                mock.patch.object(cli, "parse_nissan_metadata", return_value={"fid": None, "fid_cpu": None}),
                mock.patch.object(cli, "discover_helpers", return_value={}),
                mock.patch.object(cli, "extract_calls", return_value=[]),
                mock.patch.object(cli, "build_scan_export", return_value=scan_doc),
                mock.patch.object(cli, "to_per_address_catalogue", return_value=catalogue),
                mock.patch.object(cli, "extract_implicit_grids", return_value={}),
                redirect_stdout(output),
            ):
                rc = cli.main([
                    "--rom", str(rom_path), "--out-dir", str(out_dir), "--root", str(root),
                    "--masterrom-context", str(context_path),
                    "--expected-masterrom-sha256", context_sha,
                ])
            self.assertEqual(rc, 0, output.getvalue())
            dossier = json.loads((out_dir / "evidence_dossier.json").read_text(encoding="utf-8"))
            manifest = json.loads((out_dir / "run_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(dossier["masterrom_image_context"]["resolution_status"], "EXACT_DECODED_SHA256_MATCH")
            self.assertEqual(dossier["masterrom_image_context"]["image_id"], "ROMIMG:synthetic")
            self.assertEqual(dossier["candidate_evidence"][0]["masterrom_context_ref"]["candidate_master_rom_ids"], ["CD003"])
            source = next(row for row in manifest["sources"] if row["source_id"] == "masterrom-application-context")
            self.assertEqual(source["expected_sha256"], context_sha)
            self.assertEqual(source["observed_sha256"], context_sha)

    def test_masterrom_context_without_expected_hash_is_unavailable(self):
        decoded = b"target image without a MasterROM pin"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rom_path = root / "target.bin"
            rom_path.write_bytes(b"container bytes")
            context_path = root / "masterrom_context.json"
            context_path.write_text(json.dumps({"images": []}), encoding="utf-8")
            out_dir = root / "un-pinned-masterrom-run"
            scan_doc, catalogue = self._mock_pipeline(decoded)
            output = io.StringIO()
            with (
                mock.patch.object(cli, "load_any_rom", return_value=decoded),
                mock.patch.object(cli, "parse_nissan_metadata", return_value={"fid": None, "fid_cpu": None}),
                mock.patch.object(cli, "discover_helpers", return_value={}),
                mock.patch.object(cli, "extract_calls", return_value=[]),
                mock.patch.object(cli, "build_scan_export", return_value=scan_doc),
                mock.patch.object(cli, "to_per_address_catalogue", return_value=catalogue),
                mock.patch.object(cli, "extract_implicit_grids", return_value={}),
                redirect_stdout(output),
            ):
                rc = cli.main([
                    "--rom", str(rom_path), "--out-dir", str(out_dir), "--root", str(root),
                    "--masterrom-context", str(context_path),
                ])
            self.assertEqual(rc, 0, output.getvalue())
            dossier = json.loads((out_dir / "evidence_dossier.json").read_text(encoding="utf-8"))
            self.assertEqual(dossier["stages"]["masterrom"]["status"], "unavailable")
            self.assertEqual(dossier["masterrom_image_context"]["reason"], "expected_masterrom_sha256_required")
            self.assertNotIn("masterrom_load", dossier["stages"])
            source = next(row for row in dossier["sources"] if row["source_id"] == "masterrom-application-context")
            self.assertEqual(source["availability_state"], "unavailable")
            self.assertEqual(source["reason"], "expected_masterrom_sha256_required")
            self.assertTrue(any("expected_masterrom_sha256_required" in w for w in dossier["warnings"]))

    def test_direct_reader_scan_is_opt_in_bounded_and_separate(self):
        decoded = b"synthetic target for optional direct-reader scan"
        decoded_sha = hashlib.sha256(decoded).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rom_path = root / "target.bin"
            rom_path.write_bytes(b"container bytes")
            out_dir = root / "direct-reader-scan-run"
            scan_doc, catalogue = self._mock_pipeline(decoded)
            discovery = {
                "schema": "sh705x-direct-rom-read-discovery-v1",
                "decoded_rom_sha256": decoded_sha,
                "candidate_data_window": {"start": 0x8000, "end_exclusive": 0x9000},
                "coverage": {"direct_rom_read_candidate_count": 1, "direct_rom_read_observation_count": 1},
                "candidates": [{
                    "candidate_id": "direct-read:synthetic:0x08000",
                    "object_base": 0x8000,
                    "extent_bytes": 4,
                    "is_target_proof": False,
                }],
                "observations": [{"observation_id": "direct-observation:synthetic", "reader_pc": 0x22010}],
            }

            def catalogue_with_direct(scan_document, **kwargs):
                output_catalogue = json.loads(json.dumps(catalogue))
                direct = kwargs.get("direct_reader_discovery")
                if direct is not None:
                    output_catalogue["direct_reader_candidates"] = direct["candidates"]
                    output_catalogue["direct_reader_observations"] = direct["observations"]
                    output_catalogue["direct_reader_coverage"] = direct["coverage"]
                return output_catalogue

            output = io.StringIO()
            with (
                mock.patch.object(cli, "load_any_rom", return_value=decoded),
                mock.patch.object(cli, "parse_nissan_metadata", return_value={"fid": None, "fid_cpu": None}),
                mock.patch.object(cli, "discover_helpers", return_value={0x20000: object()}),
                mock.patch.object(cli, "extract_calls", return_value=[]),
                mock.patch.object(cli, "build_scan_export", return_value=scan_doc),
                mock.patch.object(cli, "to_per_address_catalogue", side_effect=catalogue_with_direct),
                mock.patch.object(cli, "extract_implicit_grids", return_value={}),
                mock.patch.object(cli, "discover_direct_rom_reads", return_value=discovery) as direct_scan,
                redirect_stdout(output),
            ):
                rc = cli.main([
                    "--rom", str(rom_path), "--out-dir", str(out_dir), "--root", str(root),
                    "--direct-reader-scan",
                    "--direct-reader-code-start", "0x100",
                    "--direct-reader-data-low", "0x8000",
                    "--direct-reader-data-high", "0x9000",
                ])
            self.assertEqual(rc, 0, output.getvalue())
            self.assertTrue((out_dir / "direct_reader_discovery.json").is_file())
            kwargs = direct_scan.call_args.kwargs
            self.assertEqual(kwargs["code_start"], 0x100)
            self.assertEqual(kwargs["data_low"], 0x8000)
            self.assertEqual(kwargs["data_high"], 0x9000)
            self.assertEqual(set(kwargs["helper_addresses"]), {0x20000})
            built_catalogue = json.loads((out_dir / "catalogue.json").read_text(encoding="utf-8"))
            dossier = json.loads((out_dir / "evidence_dossier.json").read_text(encoding="utf-8"))
            self.assertEqual(len(built_catalogue["direct_reader_candidates"]), 1)
            self.assertEqual(dossier["direct_reader_inventory"]["candidate_count"], 1)
            self.assertEqual(len(dossier["candidate_evidence"]), 1)
            self.assertEqual(dossier["candidate_evidence"][0]["candidate_id"], catalogue["candidates"][0]["candidate_id"])
            self.assertEqual(dossier["summary"]["direct_reader_candidate_count"], 1)
            self.assertEqual(dossier["stages"]["direct_reader_scan"]["status"], "completed")

    def test_direct_reader_live_scan_is_blocked_for_pinned_el19a_target(self):
        decoded = b"synthetic stand-in for the pinned EL19A decoded image"
        decoded_sha = hashlib.sha256(decoded).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rom_path = root / "target.bin"
            rom_path.write_bytes(b"container bytes")
            out_dir = root / "blocked-direct-reader-scan"
            scan_doc, catalogue = self._mock_pipeline(decoded)
            output = io.StringIO()
            with (
                mock.patch.object(cli, "DIRECT_READER_TARGET_ROM_SHA256", decoded_sha),
                mock.patch.object(cli, "load_any_rom", return_value=decoded),
                mock.patch.object(cli, "parse_nissan_metadata", return_value={"fid": None, "fid_cpu": None}),
                mock.patch.object(cli, "discover_helpers", return_value={}),
                mock.patch.object(cli, "extract_calls", return_value=[]),
                mock.patch.object(cli, "build_scan_export", return_value=scan_doc),
                mock.patch.object(cli, "to_per_address_catalogue", return_value=catalogue),
                mock.patch.object(cli, "extract_implicit_grids", return_value={}),
                mock.patch.object(cli, "discover_direct_rom_reads") as direct_scan,
                redirect_stdout(output),
            ):
                rc = cli.main([
                    "--rom", str(rom_path), "--out-dir", str(out_dir), "--root", str(root),
                    "--direct-reader-scan",
                    "--direct-reader-code-start", "0x100",
                    "--direct-reader-data-low", "0x8000",
                    "--direct-reader-data-high", "0x9000",
                ])
            self.assertEqual(rc, 0, output.getvalue())
            direct_scan.assert_not_called()
            dossier = json.loads((out_dir / "evidence_dossier.json").read_text(encoding="utf-8"))
            self.assertEqual(dossier["stages"]["direct_reader_scan"]["status"], "unavailable")
            self.assertIn("WO90258", dossier["stages"]["direct_reader_scan"]["reason"])
            self.assertNotIn("direct_reader_inventory", dossier)
            self.assertEqual(len(dossier["candidate_evidence"]), 1)

    def test_pinned_direct_reader_audit_is_explicit_and_not_injected_as_candidates(self):
        decoded = b"synthetic target for explicit archived direct-reader import"
        decoded_sha = hashlib.sha256(decoded).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rom_path = root / "target.bin"
            rom_path.write_bytes(b"container bytes")
            audit_root = root / "EVIDENCE" / "EL19A_DIRECT_INDEX_STRUCTURES"
            audit_root.mkdir(parents=True)
            object_register = audit_root / "direct_index_object_register_v1.tsv"
            access_paths = audit_root / "direct_index_access_paths_v1.tsv"
            object_register.write_text("synthetic object register", encoding="utf-8")
            access_paths.write_text("synthetic access paths", encoding="utf-8")
            out_dir = root / "direct-reader-run"
            scan_doc, catalogue = self._mock_pipeline(decoded)
            audit = {
                "schema": "sh705x-audited-direct-reader-evidence-v1",
                "status": "available",
                "object_count": 1,
                "reader_path_count": 1,
                "objects": [{"object_id": "WO90280-0x0F316", "address_value": 0x0F316,
                             "end_exclusive_value": 0x0F31E, "byte_extent": 8,
                             "is_target_proof": False}],
                "reader_paths": [{"path_id": "AP-test", "is_target_proof": False}],
                "regression_examples": [
                    {"object_id": "WO90203-0x10BAE", "start": 0x10BAE, "end_exclusive": 0x10BBE},
                    {"object_id": "WO90280-0x0F316", "start": 0x0F316, "end_exclusive": 0x0F31E},
                ],
                "promotion_performed": False,
            }
            output = io.StringIO()
            with (
                mock.patch.object(cli, "load_any_rom", return_value=decoded),
                mock.patch.object(cli, "parse_nissan_metadata", return_value={"fid": None, "fid_cpu": None}),
                mock.patch.object(cli, "discover_helpers", return_value={}),
                mock.patch.object(cli, "extract_calls", return_value=[]),
                mock.patch.object(cli, "build_scan_export", return_value=scan_doc),
                mock.patch.object(cli, "to_per_address_catalogue", return_value=catalogue),
                mock.patch.object(cli, "extract_implicit_grids", return_value={}),
                mock.patch.object(cli, "load_direct_reader_audit", return_value=audit) as load_audit,
                redirect_stdout(output),
            ):
                rc = cli.main([
                    "--rom", str(rom_path), "--out-dir", str(out_dir), "--root", str(root),
                    "--include-pinned-direct-reader-audit",
                ])
            self.assertEqual(rc, 0, output.getvalue())
            load_audit.assert_called_once()
            kwargs = load_audit.call_args.kwargs
            self.assertEqual(kwargs["expected_object_blob_sha1"], "1b14867232f4479c3318b7f923ed117eed1513de")
            self.assertEqual(kwargs["expected_paths_blob_sha1"], "b1ccf6e2cb6b2f2fe0ac746bae00678474777cd8")
            self.assertEqual(kwargs["expected_target_decoded_rom_sha256"], decoded_sha)
            dossier = json.loads((out_dir / "evidence_dossier.json").read_text(encoding="utf-8"))
            self.assertEqual(dossier["stages"]["direct_reader_audit"]["status"], "available")
            self.assertEqual(dossier["direct_reader_audit"]["object_count"], 1)
            self.assertEqual(dossier["summary"]["direct_reader_audit_object_count"], 1)
            self.assertEqual(dossier["candidate_evidence"][0]["candidate_id"], catalogue["candidates"][0]["candidate_id"])
            self.assertEqual(dossier["candidate_evidence"][0]["address"]["base"], 0x9000)
            self.assertEqual(len(dossier["candidate_evidence"]), 1)
            self.assertEqual(len(dossier["candidate_evidence"][0]["axis_evidence"]), 0)
            self.assertIn("direct-reader-audit:object-register", [row["source_id"] for row in dossier["sources"]])

    def test_access_index_provider_is_explicit_and_hash_validated(self):
        import csv

        decoded = bytes(range(128)) * 4
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rom_path = root / "target.bin"
            rom_path.write_bytes(decoded)
            listing = root / "target.lst"
            listing.write_text("synthetic listing", encoding="utf-8")
            index_dir = root / "INDEX"
            index_dir.mkdir()
            index_files = (
                "wo65115_validation.tsv", "function_gbr_map.tsv",
                "catalog_179_consumer_summary.tsv",
            )
            for name in index_files:
                with (index_dir / name).open("w", encoding="utf-8", newline="") as stream:
                    writer = csv.writer(stream, delimiter="\t")
                    writer.writerow(["field_a", "field_b"])
                    writer.writerow(["value_a", "value_b"])
            listing_sha = hashlib.sha256(listing.read_bytes()).hexdigest()
            rom_md5 = hashlib.md5(rom_path.read_bytes()).hexdigest()
            out_dir = root / "access-index-run"
            scan_doc, catalogue = self._mock_pipeline(decoded)
            output = io.StringIO()
            with (
                mock.patch.object(cli, "load_any_rom", return_value=decoded),
                mock.patch.object(cli, "parse_nissan_metadata", return_value={"fid": None, "fid_cpu": None}),
                mock.patch.object(cli, "discover_helpers", return_value={}),
                mock.patch.object(cli, "extract_calls", return_value=[]),
                mock.patch.object(cli, "build_scan_export", return_value=scan_doc),
                mock.patch.object(cli, "to_per_address_catalogue", return_value=catalogue),
                mock.patch.object(cli, "extract_implicit_grids", return_value={}),
                redirect_stdout(output),
            ):
                rc = cli.main([
                    "--rom", str(rom_path), "--out-dir", str(out_dir), "--root", str(root),
                    "--access-index-dir", str(index_dir), "--index-listing", str(listing),
                    "--expected-index-rom-md5", rom_md5,
                    "--expected-index-listing-sha256", listing_sha,
                ])
            self.assertEqual(rc, 0, output.getvalue())
            dossier = json.loads((out_dir / "evidence_dossier.json").read_text(encoding="utf-8"))
            result = next(row for row in dossier["providers"] if row["provider_id"] == "sh705x.access_index")
            self.assertEqual(result["availability_state"], "available")
            self.assertEqual(result["payload"]["wo65115_validation.tsv"]["row_count"], 1)
            self.assertEqual(dossier["stages"]["access_index"]["status"], "available")

    def test_access_index_provider_without_hash_pins_is_unavailable(self):
        decoded = b"target image with no static index pins"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rom_path = root / "target.bin"
            rom_path.write_bytes(decoded)
            index_dir = root / "INDEX"
            index_dir.mkdir()
            out_dir = root / "un-pinned-index-run"
            scan_doc, catalogue = self._mock_pipeline(decoded)
            output = io.StringIO()
            with (
                mock.patch.object(cli, "load_any_rom", return_value=decoded),
                mock.patch.object(cli, "parse_nissan_metadata", return_value={"fid": None, "fid_cpu": None}),
                mock.patch.object(cli, "discover_helpers", return_value={}),
                mock.patch.object(cli, "extract_calls", return_value=[]),
                mock.patch.object(cli, "build_scan_export", return_value=scan_doc),
                mock.patch.object(cli, "to_per_address_catalogue", return_value=catalogue),
                mock.patch.object(cli, "extract_implicit_grids", return_value={}),
                redirect_stdout(output),
            ):
                rc = cli.main([
                    "--rom", str(rom_path), "--out-dir", str(out_dir), "--root", str(root),
                    "--access-index-dir", str(index_dir),
                ])
            self.assertEqual(rc, 0, output.getvalue())
            dossier = json.loads((out_dir / "evidence_dossier.json").read_text(encoding="utf-8"))
            result = next(row for row in dossier["providers"] if row["provider_id"] == "sh705x.access_index")
            self.assertEqual(result["availability_state"], "unavailable")
            self.assertIn("--index-listing", result["reason"])
            self.assertIn("--expected-index-rom-md5", result["reason"])

    def test_missing_required_tool_source_marks_run_as_failure(self):
        decoded = b"synthetic image with missing provenance source"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rom_path = root / "target.bin"
            rom_path.write_bytes(b"container bytes")
            out_dir = root / "missing-tool-source-run"
            scan_doc, catalogue = self._mock_pipeline(decoded)
            output = io.StringIO()
            with (
                mock.patch.object(cli, "ROOT", root),
                mock.patch.object(cli, "TOOLS", root / "missing-tools"),
                mock.patch.object(cli, "load_any_rom", return_value=decoded),
                mock.patch.object(cli, "parse_nissan_metadata", return_value={"fid": None, "fid_cpu": None}),
                mock.patch.object(cli, "discover_helpers", return_value={}),
                mock.patch.object(cli, "extract_calls", return_value=[]),
                mock.patch.object(cli, "build_scan_export", return_value=scan_doc),
                mock.patch.object(cli, "to_per_address_catalogue", return_value=catalogue),
                mock.patch.object(cli, "extract_implicit_grids", return_value={}),
                redirect_stdout(output),
            ):
                rc = cli.main([
                    "--rom", str(rom_path), "--out-dir", str(out_dir), "--root", str(root),
                ])
            self.assertEqual(rc, 1, output.getvalue())
            manifest = json.loads((out_dir / "run_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["run_status"], "failure")
            self.assertEqual(manifest["stages"]["tool_source_integrity"]["status"], "failed")
            self.assertGreater(manifest["stages"]["tool_source_integrity"]["unavailable_count"], 0)
            self.assertTrue(any("required tool source integrity failure" in e for e in manifest["errors"]))

    def test_module_import_failure_is_captured_in_failure_manifest(self):
        real_import = builtins.__import__

        def fail_scanner_import(name, globals=None, locals=None, fromlist=(), level=0):
            if name == "sh7058_cross_rom_scanner":
                raise ModuleNotFoundError("No module named 'osiris_rom_inspector'")
            return real_import(name, globals, locals, fromlist, level)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rom_path = root / "target.bin"
            rom_path.write_bytes(b"container bytes")
            out_dir = root / "import-failure-run"
            output = io.StringIO()
            try:
                with mock.patch("builtins.__import__", side_effect=fail_scanner_import):
                    importlib.reload(cli)
                self.assertIsNotNone(cli._DEPENDENCY_IMPORT_ERROR)
                with redirect_stdout(output):
                    rc = cli.main([
                        "--rom", str(rom_path), "--out-dir", str(out_dir), "--root", str(root),
                    ])
                self.assertEqual(rc, 1, output.getvalue())
                manifest = json.loads((out_dir / "run_manifest.json").read_text(encoding="utf-8"))
                self.assertEqual(manifest["run_status"], "failure")
                self.assertEqual(manifest["exit_status"], 1)
                self.assertEqual(manifest["stages"]["tool_source_integrity"]["status"], "completed")
                self.assertEqual(manifest["stages"]["dependency_import"]["status"], "failed")
                self.assertTrue(any("osiris_rom_inspector" in e for e in manifest["errors"]))
                self.assertTrue((out_dir / "run_logs.json").is_file())
            finally:
                importlib.reload(cli)

    def test_minimal_run_writes_catalogue_dossier_and_manifest(self):
        decoded = bytes(range(256)) * 4
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rom_path = root / "target.bin"
            rom_path.write_bytes(b"container bytes")
            out_dir = root / "run"
            scan_doc, catalogue = self._mock_pipeline(decoded)
            output = io.StringIO()
            with (
                mock.patch.object(cli, "load_any_rom", return_value=decoded),
                mock.patch.object(cli, "parse_nissan_metadata", return_value={
                    "fid": "TESTFID", "fid_cpu": "SH7058", "loader": None,
                    "loader_addr": None, "fid_addr": 0x100,
                }),
                mock.patch.object(cli, "discover_helpers", return_value={0x20000: object()}),
                mock.patch.object(cli, "extract_calls", return_value=[{"call_pc": 0x22000}]),
                mock.patch.object(cli, "build_scan_export", return_value=scan_doc),
                mock.patch.object(cli, "to_per_address_catalogue", return_value=catalogue),
                mock.patch.object(cli, "extract_implicit_grids", return_value={}),
                redirect_stdout(output),
            ):
                rc = cli.main([
                    "--rom", str(rom_path), "--out-dir", str(out_dir),
                    "--root", str(root), "--profile", "SH7058",
                ])
            self.assertEqual(rc, 0, output.getvalue())
            self.assertTrue((out_dir / "scan_export.json").is_file())
            self.assertTrue((out_dir / "catalogue.json").is_file())
            self.assertTrue((out_dir / "evidence_dossier.json").is_file())
            self.assertTrue((out_dir / "run_manifest.json").is_file())
            dossier = json.loads((out_dir / "evidence_dossier.json").read_text(encoding="utf-8"))
            manifest = json.loads((out_dir / "run_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(dossier["summary"]["candidate_count"], 1)
            self.assertEqual(dossier["summary"]["observation_count"], 1)
            self.assertEqual(dossier["reference_index_summary"]["candidate_count"], 0)
            self.assertEqual(dossier["reference_index_summary"]["schema"], None)
            self.assertEqual(dossier["masterrom_image_context"]["resolution_status"], "NOT_REQUESTED")
            self.assertEqual(dossier["cross_rom_comparison"]["status"], "not_requested")
            self.assertEqual(manifest["run_status"], "success")
            self.assertEqual(manifest["target"]["decoded_rom_sha256"], hashlib.sha256(decoded).hexdigest())
            self.assertIn("catalogue.json", [Path(row["path"]).name for row in manifest["artifacts"]])
            self.assertIn("run_logs.json", [Path(row["path"]).name for row in manifest["artifacts"]])

    def test_required_scan_failure_still_writes_failure_manifest(self):
        decoded = b"synthetic image"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rom_path = root / "target.bin"
            rom_path.write_bytes(b"container bytes")
            out_dir = root / "failed-run"
            output = io.StringIO()
            with (
                mock.patch.object(cli, "load_any_rom", return_value=decoded),
                mock.patch.object(cli, "parse_nissan_metadata", return_value={"fid": None, "fid_cpu": None}),
                mock.patch.object(cli, "discover_helpers", side_effect=RuntimeError("synthetic scanner failure")),
                redirect_stdout(output),
            ):
                rc = cli.main([
                    "--rom", str(rom_path), "--out-dir", str(out_dir), "--root", str(root),
                ])
            self.assertEqual(rc, 1, output.getvalue())
            self.assertTrue((out_dir / "evidence_dossier.json").is_file())
            self.assertTrue((out_dir / "run_manifest.json").is_file())
            manifest = json.loads((out_dir / "run_manifest.json").read_text(encoding="utf-8"))
            logs = json.loads((out_dir / "run_logs.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["run_status"], "failure")
            self.assertEqual(manifest["stages"]["scan"]["status"], "failed")
            self.assertIn("synthetic scanner failure", manifest["errors"][0])
            self.assertTrue(any("Traceback" in value for key, value in logs.items() if key.endswith(".stderr")))


    def test_prebuilt_reference_without_expected_hash_is_unavailable(self):
        decoded = b"target image without a reference hash pin"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rom_path = root / "target.bin"
            rom_path.write_bytes(b"container bytes")
            ref_path = root / "reference.json"
            ref_path.write_text(json.dumps({"schema": "reference"}), encoding="utf-8")
            out_dir = root / "missing-pin-run"
            scan_doc, catalogue = self._mock_pipeline(decoded)
            output = io.StringIO()
            with (
                mock.patch.object(cli, "load_any_rom", return_value=decoded),
                mock.patch.object(cli, "parse_nissan_metadata", return_value={"fid": None, "fid_cpu": None}),
                mock.patch.object(cli, "discover_helpers", return_value={}),
                mock.patch.object(cli, "extract_calls", return_value=[]),
                mock.patch.object(cli, "build_scan_export", return_value=scan_doc),
                mock.patch.object(cli, "to_per_address_catalogue", return_value=catalogue),
                mock.patch.object(cli, "extract_implicit_grids", return_value={}),
                redirect_stdout(output),
            ):
                rc = cli.main([
                    "--rom", str(rom_path), "--out-dir", str(out_dir), "--root", str(root),
                    "--reference-index", str(ref_path),
                ])
            self.assertEqual(rc, 0, output.getvalue())
            dossier = json.loads((out_dir / "evidence_dossier.json").read_text(encoding="utf-8"))
            self.assertEqual(dossier["stages"]["reference_index"]["status"], "unavailable")
            self.assertEqual(dossier["stages"]["reference_index"]["reason"], "expected_reference_sha256_required")
            self.assertEqual(dossier["reference_index_summary"]["candidate_count"], 0)

    def test_stale_prebuilt_reference_is_unavailable_not_empty_success(self):
        decoded = b"target image for stale reference"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rom_path = root / "target.bin"
            rom_path.write_bytes(b"container bytes")
            ref_path = root / "reference.json"
            ref_path.write_text(json.dumps({"schema": "reference"}), encoding="utf-8")
            out_dir = root / "stale-ref-run"
            scan_doc, catalogue = self._mock_pipeline(decoded)
            output = io.StringIO()
            with (
                mock.patch.object(cli, "load_any_rom", return_value=decoded),
                mock.patch.object(cli, "parse_nissan_metadata", return_value={"fid": None, "fid_cpu": None}),
                mock.patch.object(cli, "discover_helpers", return_value={}),
                mock.patch.object(cli, "extract_calls", return_value=[]),
                mock.patch.object(cli, "build_scan_export", return_value=scan_doc),
                mock.patch.object(cli, "to_per_address_catalogue", return_value=catalogue),
                mock.patch.object(cli, "extract_implicit_grids", return_value={}),
                redirect_stdout(output),
            ):
                rc = cli.main([
                    "--rom", str(rom_path), "--out-dir", str(out_dir), "--root", str(root),
                    "--reference-index", str(ref_path), "--expected-reference-sha256", "0" * 64,
                ])
            self.assertEqual(rc, 0, output.getvalue())
            dossier = json.loads((out_dir / "evidence_dossier.json").read_text(encoding="utf-8"))
            self.assertEqual(dossier["stages"]["reference_index"]["status"], "unavailable")
            self.assertIn("source_hash_mismatch", dossier["stages"]["reference_index"]["reason"])
            self.assertEqual(dossier["reference_index_summary"]["candidate_count"], 0)
            self.assertTrue(any("reference_index:" in warning for warning in dossier["warnings"]))


    def test_cli_writes_first_class_differential_manifest_against_pinned_baseline_run(self):
        decoded = b"same exact target for bounded and CFG comparison"
        decoded_sha = hashlib.sha256(decoded).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rom_path = root / "target.bin"
            rom_path.write_bytes(b"container bytes")
            baseline_dir = root / "baseline"
            baseline_dir.mkdir()
            output_dir = root / "cfg"
            before_scan_doc, before_catalogue = self._mock_pipeline(decoded)
            before_catalogue["candidates"].append({
                "candidate_id": "baseline-only",
                "base": 0x09100, "base_hex": "0x09100",
                "address_space": "file_offset", "ea": None, "file_offset": 0x09100,
                "evidence_class": "target", "geometry_variants": [],
                "geometry_conflict": False, "axis1_conflict": False, "axis2_conflict": False,
                "axis_links": [], "spans": [],
            })
            catalogue_info = atomic_write_json(baseline_dir / "catalogue.json", before_catalogue)
            scan_export_info = atomic_write_json(baseline_dir / "scan_export.json", before_scan_doc)
            before_manifest = build_run_manifest(
                target={"decoded_rom_sha256": decoded_sha, "processor_profile": "SH7058", "address_space": "file_offset"},
                tool_sources=[{"path": "tools/context_aware_scantool.py", "observed_sha256": "a" * 64}],
                sources=[],
                stages={"scan": {"status": "completed", "helper_call_flow_mode": "bounded"}},
                artifacts=[catalogue_info, scan_export_info],
                command_line=["context_aware_scantool.py", "--rom", "target.bin", "--helper-call-flow-mode", "bounded"],
                working_directory=".",
                exit_status=0,
            )
            atomic_write_json(baseline_dir / "run_manifest.json", before_manifest)

            scan_doc, catalogue = self._mock_pipeline(decoded)
            output = io.StringIO()
            with (
                mock.patch.object(cli, "load_any_rom", return_value=decoded),
                mock.patch.object(cli, "parse_nissan_metadata", return_value={"fid": None, "fid_cpu": None}),
                mock.patch.object(cli, "discover_helpers", return_value={}),
                mock.patch.object(cli, "extract_calls", return_value=[]),
                mock.patch.object(cli, "build_scan_export", return_value=scan_doc),
                mock.patch.object(cli, "to_per_address_catalogue", return_value=catalogue),
                mock.patch.object(cli, "extract_implicit_grids", return_value={}),
                redirect_stdout(output),
            ):
                rc = cli.main([
                    "--rom", str(rom_path), "--out-dir", str(output_dir), "--root", str(root),
                    "--profile", "SH7058", "--helper-call-flow-mode", "cfg",
                    "--compare-run-dir", str(baseline_dir),
                ])
            self.assertEqual(rc, 0, output.getvalue())
            differential = json.loads((output_dir / "scan_diff.json").read_text(encoding="utf-8"))
            manifest = json.loads((output_dir / "run_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(differential["comparison"]["target_decoded_rom_sha256"], decoded_sha)
            self.assertEqual(differential["scanner_configuration"]["before"]["helper_call_flow_mode"], "bounded")
            self.assertEqual(differential["scanner_configuration"]["after"]["helper_call_flow_mode"], "cfg")
            self.assertEqual(differential["collections"]["candidate_roots"]["removed_count"], 1)
            self.assertTrue(any(Path(row["path"]).name == "scan_diff.json" for row in manifest["artifacts"]))
            self.assertEqual(manifest["stages"]["differential_comparison"]["status"], "completed")


if __name__ == "__main__":
    unittest.main()
