#!/usr/bin/env python3
"""WO70067 deterministic stdlib regression suite for canonical SH705x data contracts.

All inputs are synthetic fixtures under tests/fixtures/romtool. No protected ROM,
LST, BIN, A2L, XML, IDA database, donor image or network service is read.
"""
import hashlib
import json
import shutil
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
for candidate in (str(ROOT), str(TOOLS)):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from lib.romtool import address_registry  # noqa: E402
from sh7058_cross_rom_scanner import _element_width, _export_span  # noqa: E402
import sh705x_discovery_v2 as discovery  # noqa: E402
from sh705x_rom_loader import (  # noqa: E402
    _check_nonflat_container,
    load_any_rom,
    load_dat_bytes,
    load_hex_bytes,
    load_s19_bytes,
    read_container_bytes,
)

FIX = Path(__file__).resolve().parent / "fixtures" / "romtool"
INPUTS = json.loads((FIX / "synthetic_inputs.json").read_text(encoding="utf-8"))
DISPOSITIONS = json.loads((FIX / "dispositions.json").read_text(encoding="utf-8"))["dispositions"]
FIXTURE_MANIFEST = json.loads((FIX / "FIXTURE_MANIFEST.json").read_text(encoding="utf-8"))["fixtures"]


def canonical(obj):
    return json.dumps(obj, indent=2, sort_keys=True).encode("utf-8")


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Wo70067SyntheticRegressionTests(unittest.TestCase):
    maxDiff = None

    def test_F01_loader_acceptance_s19_hex_zip_member(self):
        self.assertEqual(DISPOSITIONS["F01"], "REGRESSION_LOCK")
        expected = bytes.fromhex("A1B2C3D4")
        image = load_s19_bytes((FIX / "synthetic_s19.s19").read_bytes())
        self.assertEqual(image[0x4000:0x4004], expected)
        self.assertEqual(image[0x4004:0x4006], bytes.fromhex("AA55"))
        self.assertEqual(image[0x4006], 0xFF)
        self.assertEqual(len(image), 0x100000)

        hex_image = load_hex_bytes((FIX / "synthetic_hex.hex").read_bytes())
        self.assertEqual(hex_image[0x10010:0x10014], expected)
        self.assertEqual(hex_image[0x0010], 0xFF)
        self.assertEqual(len(hex_image), 0x100000)

        zip_path = FIX / "synthetic_zip_member.zip"
        self.assertEqual(load_any_rom(zip_path), b"ZIPMEMBER-DEADBEEF")
        raw, member_name = read_container_bytes(f"{zip_path}!synthetic_rom.bin")
        self.assertEqual(raw, b"ZIPMEMBER-DEADBEEF")
        self.assertEqual(member_name, "synthetic_rom.bin")

    def test_F02_loader_acceptance_consult_percent6_dat(self):
        self.assertEqual(DISPOSITIONS["F02"], "REGRESSION_LOCK")
        raw = (FIX / "synthetic_dat_percent6.dat").read_bytes()
        image = load_dat_bytes(raw)
        self.assertEqual(image[0x00:0x08], bytes.fromhex("DEADBEEF01020304"))
        self.assertEqual(image[0x20:0x28], bytes.fromhex("CAFEBABE11223344"))
        self.assertEqual(image[0x08], 0xFF)

    def test_F03_loader_rejects_nonflat_containers(self):
        self.assertEqual(DISPOSITIONS["F03"], "REGRESSION_LOCK")
        cases = {
            "nonflat_osiris.bin": "UpRev Osiris encrypted container",
            "nonflat_winols.ols": "WinOLS project container",
            "nonflat.png": "PNG image",
            "nonflat.pdf": "PDF document",
            "nonflat.jpg": "JPEG image",
        }
        for name, diagnostic in cases.items():
            with self.subTest(name=name):
                raw = (FIX / name).read_bytes()
                with self.assertRaises(ValueError) as ctx:
                    _check_nonflat_container(raw, name)
                self.assertIn(diagnostic, str(ctx.exception))
                with self.assertRaises(ValueError):
                    load_any_rom(FIX / name)

    def test_F04_domain_identity_remains_explicit(self):
        self.assertEqual(DISPOSITIONS["F04"], "REGRESSION_LOCK")
        data = INPUTS["registries"]["domains"]
        report = address_registry.validate_address_registry(data, expected_target_sha256=INPUTS["rom_sha_a"])
        self.assertTrue(report["valid"])
        self.assertEqual(report["errors"], [])
        self.assertEqual(report["address_domain_counts"],
                         {"file_offset": 1, "ram_ea": 1, "rom_ea": 1})
        self.assertEqual(report["unique_domain_address_count"], 3)
        self.assertEqual(len(address_registry.query_address(data, 0x8550)), 3)
        for domain in ("file_offset", "rom_ea", "ram_ea"):
            with self.subTest(domain=domain):
                matches = address_registry.query_address(data, 0x8550, address_space=domain)
                self.assertEqual(len(matches), 1)
                self.assertEqual(matches[0]["registry_id"], f"{domain.replace('_', '-')}-8550")
                self.assertIsNone(matches[0]["translation_provenance"])
        for domain in ("file_offset", "rom_ea"):
            cat = discovery.to_per_address_catalogue(INPUTS["scans"]["identity_a"], address_space=domain)
            cand = cat["candidates"][0]
            self.assertEqual(cand["address_space"], domain)
            self.assertEqual(cand["ea"], 0x40 if domain == "rom_ea" else None)
            self.assertEqual(cand["file_offset"], 0x40 if domain == "file_offset" else None)

    def test_F05_half_open_spans_and_truncated_extent(self):
        self.assertEqual(DISPOSITIONS["F05"], "REGRESSION_LOCK")
        rom = (FIX / "span_image.bin").read_bytes()
        good = _export_span(rom, 0x40, 4, "uint16")
        bad = _export_span(rom, 0x40, 5, "uint16")
        self.assertEqual(good["end_exclusive"], 0x48)
        self.assertEqual(good["byte_length"], 8)
        self.assertTrue(good["in_bounds"])
        self.assertEqual(good["sha256"], hashlib.sha256(bytes.fromhex("1011121314151617")).hexdigest())
        self.assertEqual(bad["status"], "out_of_bounds")
        self.assertIsNone(bad["sha256"])
        self.assertEqual(bad["end_exclusive"], 0x4A)

        cat = discovery.to_per_address_catalogue(INPUTS["scans"]["span"])
        self.assertEqual(len(cat["candidates"]), 1)
        span = cat["candidates"][0]["spans"][0]
        self.assertEqual(span["end_exclusive"], 0x4A)
        self.assertEqual(span["status"], "out_of_bounds")
        self.assertIsNone(span["sha256"])

    def test_F06_overlapping_non_identical_spans_are_retained(self):
        self.assertEqual(DISPOSITIONS["F06"], "REGRESSION_LOCK")
        cat = discovery.to_per_address_catalogue(INPUTS["scans"]["overlap"])
        spans = cat["candidates"][0]["spans"]
        self.assertEqual(len(spans), 2)
        self.assertEqual([s["start"] for s in spans], [0x10, 0x10])
        self.assertEqual(sorted(s["end_exclusive"] for s in spans), [0x12, 0x14])
        self.assertEqual(len({s["sha256"] for s in spans}), 2)

    def test_F07_conflicting_geometry_keeps_invalid_variant(self):
        self.assertEqual(DISPOSITIONS["F07"], "REGRESSION_LOCK")
        cat = discovery.to_per_address_catalogue(INPUTS["scans"]["conflict"])
        cand = cat["candidates"][0]
        self.assertTrue(cand["geometry_conflict"])
        self.assertEqual(len(cand["geometry_variants"]), 2)
        bad = [v for v in cand["geometry_variants"] if not v["in_bounds"]]
        self.assertEqual(len(bad), 1)
        self.assertIsNone(bad[0]["payload_sha256"])
        self.assertEqual(bad[0]["end_exclusive"], 0x120)
        self.assertNotIn("element_type", cand)
        self.assertNotIn("dim1", cand)

    def test_F08_unresolved_call_and_null_fields_survive(self):
        self.assertEqual(DISPOSITIONS["F08"], "REGRESSION_LOCK")
        cat = discovery.to_per_address_catalogue(INPUTS["scans"]["unresolved"])
        self.assertEqual(len(cat["observations"]), 2)
        unresolved = [o for o in cat["observations"] if o["base"] is None][0]
        self.assertEqual(unresolved["resolution_status"], "unresolved_r4_in_bounded_register_window")
        self.assertIsNone(unresolved["axis1"])
        self.assertIsNone(unresolved["axis2"])
        self.assertIsNone(unresolved["table_span"])
        self.assertEqual(len(unresolved["argument_evidence_limits"]), 4)
        self.assertEqual(len(cat["candidates"]), 1)
        self.assertIsNone(cat["candidates"][0]["spans"][0]["sha256"])

    def test_F09_optional_index_states_are_explicit(self):
        self.assertEqual(DISPOSITIONS["F09"], "AMBIGUOUS_DEFERRED")
        normalized = discovery._normalize_optional_index_state(INPUTS["optional_indices"])
        self.assertEqual(set(normalized), {"absent", "mismatch", "stale"})
        for name in ("absent", "stale"):
            with self.subTest(name=name):
                self.assertEqual(normalized[name]["status"], "unavailable")
                self.assertIn("reason", normalized[name])
                self.assertIn("expected_hash", normalized[name])
                self.assertIn("observed_hash", normalized[name])
        self.assertEqual(normalized["stale"]["reason"], "index_generation_older_than_rom")
        # The named implementation does not normalize a "present" state whose expected and
        # observed hashes disagree; that invariant is explicitly deferred, not silently waived.
        self.assertEqual(normalized["mismatch"]["status"], "present")
        self.assertEqual(normalized["mismatch"]["expected_hash"], "f" * 64)
        self.assertEqual(normalized["mismatch"]["observed_hash"], "0" * 64)
        cat = discovery.to_per_address_catalogue(
            INPUTS["scans"]["evidence"], optional_indices=INPUTS["optional_indices"]
        )
        self.assertEqual(cat["manifest"]["optional_indices"], normalized)

    def test_F10_supported_widths_and_endian_ambiguity(self):
        self.assertEqual(DISPOSITIONS["F10"], "AMBIGUOUS_DEFERRED")
        self.assertEqual({name: _element_width(name) for name in ("uint8", "int8", "uint16", "int16")},
                         {"uint8": 1, "int8": 1, "uint16": 2, "int16": 2})
        self.assertIsNone(_element_width("uint32"))
        rom = (FIX / "span_image.bin").read_bytes()
        unsupported = _export_span(rom, 0x40, 2, "uint32")
        self.assertEqual(unsupported["status"], "unknown_element_width")
        self.assertIsNone(unsupported["element_width_bytes"])
        self.assertIsNone(unsupported["sha256"])
        self.assertEqual(struct.unpack(">I", bytes.fromhex("01020304"))[0], 0x01020304)

    def test_F11_donor_lead_cannot_become_target_proof(self):
        self.assertEqual(DISPOSITIONS["F11"], "REGRESSION_LOCK")
        scan = INPUTS["scans"]["donor"]
        cat = discovery.to_per_address_catalogue(scan, donor_leads=scan["donor_leads"])
        lead = cat["leads"][0]
        self.assertEqual(lead["evidence_class"], "donor")
        self.assertFalse(lead["is_target_proof"])
        self.assertEqual(lead["symbol_name"], "mEMS_SparkAdvanceTarget")
        self.assertEqual(cat["candidates"][0]["donor_hypotheses_count"], 1)
        self.assertNotIn("symbol_name", cat["candidates"][0])
        data = INPUTS["registries"]["donor"]
        report = address_registry.validate_address_registry(data, expected_target_sha256=INPUTS["rom_sha_a"])
        self.assertTrue(report["valid"])
        self.assertEqual(len(address_registry.query_address(data, 0x200, address_space="rom_ea",
                                                            record_class="TARGET_CANDIDATE")), 1)
        self.assertEqual(len(address_registry.query_address(data, 0x200, address_space="rom_ea",
                                                            record_class="CROSS_ARCH_DONOR")), 1)

    def test_F12_duplicate_address_groups_are_retained(self):
        self.assertEqual(DISPOSITIONS["F12"], "REGRESSION_LOCK")
        data = INPUTS["registries"]["duplicates"]
        report = address_registry.validate_address_registry(data, expected_target_sha256=INPUTS["rom_sha_a"])
        self.assertTrue(report["valid"])
        self.assertEqual(len(report["duplicate_address_groups"]), 1)
        group = report["duplicate_address_groups"][0]
        self.assertEqual(group["address_space"], "rom_ea")
        self.assertEqual(group["address_normalized"], "0x00000200")
        self.assertEqual(group["record_count"], 2)
        self.assertTrue(any("duplicate address group retained" in w for w in report["warnings"]))
        self.assertEqual(len(address_registry.query_address(data, 0x200, address_space="rom_ea")), 2)
        self.assertEqual(len(address_registry.query_address(data, 0x200, address_space="ram_ea")), 1)

    def test_F13_unsorted_input_replays_byte_identically(self):
        self.assertEqual(DISPOSITIONS["F13"], "REGRESSION_LOCK")
        a = discovery.to_per_address_catalogue(INPUTS["scans"]["deterministic_a"])
        b = discovery.to_per_address_catalogue(INPUTS["scans"]["deterministic_b"])
        self.assertEqual(canonical(a), canonical(b))
        self.assertEqual(a["deterministic_id"], b["deterministic_id"])
        self.assertEqual([c["base"] for c in a["candidates"]], [0x40, 0x60])
        self.assertEqual([o["call_pc"] for o in a["observations"]], [0x1000, 0x1002])

    def test_F14_observation_evidence_boundary_is_explicit(self):
        self.assertEqual(DISPOSITIONS["F14"], "AMBIGUOUS_DEFERRED")
        cat = discovery.to_per_address_catalogue(INPUTS["scans"]["evidence"])
        obs = cat["observations"][0]
        self.assertEqual(obs["argument_evidence_method"],
                         "bounded_linear_register_window_56_bytes_plus_call_delay_slot")
        self.assertEqual(len(obs["argument_evidence_limits"]), 4)
        candidate = cat["candidates"][0]
        self.assertNotIn("argument_evidence_method", candidate)
        self.assertNotIn("argument_evidence_limits", candidate)

    def test_F15_success_manifest_fields_and_determinism(self):
        self.assertEqual(DISPOSITIONS["F15"], "REGRESSION_LOCK")
        argv = list(INPUTS["manifest"]["argv"])
        logs = list(INPUTS["manifest"]["logs"])
        tool = FIX / "manifest_tool.py"
        container = FIX / "manifest_container.bin"
        decoded = (FIX / "manifest_decoded.bin").read_bytes()
        out_b = FIX / "manifest_output_b.json"
        out_a = FIX / "manifest_output_a.json"
        manifest = discovery.build_run_manifest(
            tool, input_path=container, decoded_rom=decoded, command_args=argv,
            exit_status=0, output_paths=[out_b, out_a], logs=logs,
        )
        self.assertEqual(manifest["schema"], "sh705x-run-manifest-v1")
        self.assertEqual(manifest["output_schema_version"], discovery.DATA_MODEL_VERSION)
        self.assertEqual(manifest["tool"]["source_sha256"], sha256_file(tool))
        self.assertEqual(manifest["input"]["container_size_bytes"], container.stat().st_size)
        self.assertEqual(manifest["input"]["container_sha256"], sha256_file(container))
        self.assertEqual(manifest["input"]["decoded_rom_size_bytes"], len(decoded))
        self.assertEqual(manifest["input"]["decoded_rom_sha256"], hashlib.sha256(decoded).hexdigest())
        self.assertEqual(manifest["command_line"], argv)
        self.assertEqual(manifest["exit_status"], 0)
        self.assertEqual(manifest["logs"], logs)
        self.assertEqual([o["path"] for o in manifest["outputs"]], [str(out_a), str(out_b)])
        self.assertTrue(all(o["exists"] and o["size_bytes"] is not None and o["sha256"] for o in manifest["outputs"]))
        repeat = discovery.build_run_manifest(
            tool, input_path=container, decoded_rom=decoded, command_args=argv,
            exit_status=0, output_paths=[out_b, out_a], logs=logs,
        )
        self.assertEqual(canonical(manifest), canonical(repeat))

    def test_F16_failure_manifest_support_vs_producer_gap(self):
        self.assertEqual(DISPOSITIONS["F16"], "AMBIGUOUS_DEFERRED")
        tool = FIX / "manifest_tool.py"
        logs = ["stdout before failure\n", "stderr after failure\n"]
        manifest = discovery.build_run_manifest(
            tool, command_args=["synthetic", "--fail"], exit_status=2, logs=logs,
        )
        self.assertEqual(manifest["exit_status"], 2)
        self.assertEqual(manifest["logs"], logs)
        self.assertIsNone(manifest["input"]["decoded_rom_sha256"])
        self.assertEqual(manifest["outputs"], [])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest_path = root / "failure_manifest.json"
            with self.assertRaises(Exception):
                discovery.main([
                    str(root / "missing_rom.bin"), "--out", str(root / "catalogue.json"),
                    "--manifest", str(manifest_path),
                ])
            self.assertFalse(manifest_path.exists())

    def test_F17_input_and_output_hash_drift_is_detected(self):
        self.assertEqual(DISPOSITIONS["F17"], "AMBIGUOUS_DEFERRED")
        tool = FIX / "manifest_tool.py"
        container = FIX / "manifest_container.bin"
        decoded = (FIX / "manifest_decoded.bin").read_bytes()
        argv = list(INPUTS["manifest"]["argv"])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out_a = root / "output_a.json"
            out_b = root / "output_b.json"
            out_a.write_bytes((FIX / "manifest_output_a.json").read_bytes())
            out_b.write_bytes((FIX / "manifest_output_b.json").read_bytes())
            before = discovery.build_run_manifest(
                tool, input_path=container, decoded_rom=decoded, command_args=argv,
                output_paths=[out_a, out_b],
            )
            mutated = bytearray(decoded)
            mutated[0] ^= 0xFF
            out_b.write_bytes(out_b.read_bytes() + b"drift\n")
            after = discovery.build_run_manifest(
                tool, input_path=container, decoded_rom=bytes(mutated), command_args=argv,
                output_paths=[out_a, out_b],
            )
        before_b = next(o for o in before["outputs"] if o["path"] == str(out_b))
        after_b = next(o for o in after["outputs"] if o["path"] == str(out_b))
        self.assertNotEqual(before["input"]["decoded_rom_sha256"], after["input"]["decoded_rom_sha256"])
        self.assertNotEqual(before_b["sha256"], after_b["sha256"])
        self.assertEqual(before["tool"]["source_sha256"], after["tool"]["source_sha256"])
        self.assertFalse(self._manifest_matches_current_state(before, after))

    @staticmethod
    def _manifest_matches_current_state(stale, observed):
        return (
            stale["input"]["decoded_rom_sha256"] == observed["input"]["decoded_rom_sha256"]
            and {o["path"]: o["sha256"] for o in stale["outputs"]}
            == {o["path"]: o["sha256"] for o in observed["outputs"]}
        )

    def test_F18_identity_depends_on_source_hash(self):
        self.assertEqual(DISPOSITIONS["F18"], "REGRESSION_LOCK")
        a = discovery.to_per_address_catalogue(INPUTS["scans"]["identity_a"])
        b = discovery.to_per_address_catalogue(INPUTS["scans"]["identity_b"])
        self.assertEqual(a["candidates"][0]["base"], b["candidates"][0]["base"])
        self.assertNotEqual(a["candidates"][0]["artifact_id"], b["candidates"][0]["artifact_id"])
        self.assertNotEqual(a["candidates"][0]["candidate_id"], b["candidates"][0]["candidate_id"])
        self.assertNotEqual(a["deterministic_id"], b["deterministic_id"])
        self.assertEqual(a["candidates"][0]["identity_key"]["decoded_rom_sha256"], INPUTS["rom_sha_a"])
        self.assertEqual(b["candidates"][0]["identity_key"]["decoded_rom_sha256"], INPUTS["rom_sha_b"])

    def test_F19_axis_dedup_key_boundary_is_recorded(self):
        self.assertEqual(DISPOSITIONS["F19"], "AMBIGUOUS_DEFERRED")
        a = discovery.to_per_address_catalogue(INPUTS["scans"]["axis"], address_space="rom_ea")
        b = discovery.to_per_address_catalogue(INPUTS["scans"]["axis"], address_space="ram_ea")
        self.assertEqual(len(a["axes"]), 2)
        self.assertEqual(len(b["axes"]), 2)
        for axis_a in a["axes"]:
            matches = [
                axis_b for axis_b in b["axes"]
                if all(axis_a[field] == axis_b[field]
                       for field in ("address", "axis_type", "count", "end_exclusive", "sha256"))
            ]
            self.assertEqual(len(matches), 1)
            axis_b = matches[0]
            self.assertNotEqual(axis_a["axis_id"], axis_b["axis_id"])
            self.assertEqual(axis_a["address_space"], "rom_ea")
            self.assertEqual(axis_b["address_space"], "ram_ea")

    def test_F20_truncated_frames_have_explicit_disposition(self):
        self.assertEqual(DISPOSITIONS["F20"], "AMBIGUOUS_DEFERRED")
        with self.assertRaises(ValueError) as ctx:
            load_dat_bytes((FIX / "truncated_dat_percent6.dat").read_bytes())
        self.assertIn("Truncated Consult .dat %6 frame", str(ctx.exception))
        s19_image = load_s19_bytes((FIX / "truncated_s19.s19").read_bytes())
        self.assertEqual(s19_image[0x4000:0x4002], bytes.fromhex("A1B2"))
        self.assertEqual(s19_image[0x4002], 0xFF)
        hex_image = load_hex_bytes((FIX / "truncated_hex.hex").read_bytes())
        self.assertEqual(hex_image[0x0000:0x0002], bytes.fromhex("A1B2"))
        self.assertEqual(hex_image[0x0002], 0xFF)

    def test_fixture_manifest_matches_on_disk_bytes(self):
        listed = {item["path"]: item for item in FIXTURE_MANIFEST}
        self.assertEqual(set(listed) | {"FIXTURE_MANIFEST.json"},
                         {p.name for p in FIX.iterdir() if p.is_file()})
        for name, item in listed.items():
            with self.subTest(name=name):
                data = (FIX / name).read_bytes()
                self.assertEqual(len(data), item["bytes"])
                self.assertEqual(hashlib.sha256(data).hexdigest(), item["sha256"])


if __name__ == "__main__":
    unittest.main()
