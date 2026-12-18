#!/usr/bin/env python3
"""WO70076 synthetic tests for typed optional-evidence providers.

All inputs are synthetic fixtures under tests/fixtures/romtool/evidence/.
No protected ROM, LST, BIN, A2L, XML, donor image or network service is read.
Providers return explicit ``unavailable`` state for missing/mismatched inputs
and never gate generic commands.
"""

from __future__ import annotations

import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for candidate in (str(ROOT), str(ROOT / "lib")):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from lib.romtool.evidence import (  # noqa: E402
    AccessIndexProvider,
    DiagnosticProvider,
    ProviderError,
    ProviderResult,
    ReaderTraceProvider,
    VariantProvider,
    sha256_file,
)
from lib.romtool.evidence.provider import (  # noqa: E402
    Provider,
    AVAILABLE,
    UNAVAILABLE,
    EVIDENCE_CLASS_CROSS_ARCH,
    EVIDENCE_CLASS_DONOR,
    EVIDENCE_CLASS_HEURISTIC,
    EVIDENCE_CLASS_TARGET,
)

FIX = Path(__file__).resolve().parent / "fixtures" / "romtool" / "evidence"


def fixture_path(name: str) -> str:
    return str(FIX / name)


def file_sha256(path: str) -> str:
    return sha256_file(path)


class Wo70076EvidenceProviderTests(unittest.TestCase):
    maxDiff = None

    def setUp(self) -> None:
        self.rom = fixture_path("valid_rom.bin")
        self.listing = fixture_path("valid_listing.lst")
        self.valid_tsv = fixture_path("valid_index.tsv")
        self.malformed_tsv = fixture_path("malformed_index.tsv")
        self.rom_md5 = hashlib.md5(Path(self.rom).read_bytes()).hexdigest()
        self.listing_sha256 = hashlib.sha256(Path(self.listing).read_bytes()).hexdigest()
        self.valid_tsv_hash = file_sha256(self.valid_tsv)
        self.wo65115_hash = file_sha256(fixture_path("wo65115_validation.tsv"))
        self.gbr_hash = file_sha256(fixture_path("function_gbr_map.tsv"))
        self.catalog_hash = file_sha256(fixture_path("catalog_179_consumer_summary.tsv"))

    # --- AccessIndexProvider ---

    def test_access_index_available_with_valid_inputs(self):
        provider = AccessIndexProvider(
            rom_path=self.rom,
            listing_path=self.listing,
            index_dir=str(FIX),
            expected_rom_md5=self.rom_md5,
            expected_listing_sha256=self.listing_sha256,
        )
        result = provider.fetch()
        self.assertEqual(result.availability_state, AVAILABLE)
        self.assertEqual(result.provider_id, "sh705x.access_index")
        self.assertEqual(result.evidence_class, EVIDENCE_CLASS_HEURISTIC)
        self.assertTrue(result.is_available())
        self.assertIn("wo65115_validation.tsv", result.payload)
        self.assertIsNotNone(result.payload_reference)

    def test_access_index_probe_available(self):
        provider = AccessIndexProvider(
            rom_path=self.rom,
            listing_path=self.listing,
            index_dir=str(FIX),
            expected_rom_md5=self.rom_md5,
            expected_listing_sha256=self.listing_sha256,
        )
        result = provider.probe()
        self.assertEqual(result.availability_state, AVAILABLE)
        self.assertEqual(result.reason, "all source inputs present and hash-validated")
        self.assertEqual(result.payload, {})
        self.assertIsNone(result.payload_reference)

    def test_access_index_unavailable_missing_rom(self):
        provider = AccessIndexProvider(
            rom_path=str(FIX / "does_not_exist.bin"),
            listing_path=self.listing,
            index_dir=str(FIX),
        )
        result = provider.fetch()
        self.assertEqual(result.availability_state, UNAVAILABLE)
        self.assertFalse(result.is_available())
        self.assertIn("missing source files", result.reason)
        self.assertEqual(result.payload, {})

    def test_access_index_unavailable_missing_listing(self):
        provider = AccessIndexProvider(
            rom_path=self.rom,
            listing_path=str(FIX / "does_not_exist.lst"),
            index_dir=str(FIX),
        )
        result = provider.fetch()
        self.assertEqual(result.availability_state, UNAVAILABLE)
        self.assertIn("missing source files", result.reason)

    def test_access_index_unavailable_missing_index(self):
        provider = AccessIndexProvider(
            rom_path=self.rom,
            listing_path=self.listing,
            index_dir=str(FIX / "nonexistent_dir"),
        )
        result = provider.fetch()
        self.assertEqual(result.availability_state, UNAVAILABLE)
        self.assertIn("missing source files", result.reason)

    # --- DiagnosticProvider ---

    def test_diagnostic_available_with_valid_inputs(self):
        provider = DiagnosticProvider(
            rom_path=self.rom,
            listing_path=self.listing,
            index_dir=str(FIX),
            expected_rom_md5=self.rom_md5,
            expected_listing_sha256=self.listing_sha256,
        )
        result = provider.fetch()
        self.assertEqual(result.availability_state, AVAILABLE)
        self.assertEqual(result.provider_id, "sh705x.diagnostic_index")
        self.assertEqual(result.evidence_class, EVIDENCE_CLASS_HEURISTIC)
        self.assertTrue(result.is_available())
        for name in (
            "obd_mode01_pid_map.tsv",
            "consult_mode22_pid_map.tsv",
            "dtc_198_and_writers.tsv",
            "sh7058_mmio_census.tsv",
        ):
            self.assertIn("rows", result.payload[name])
            self.assertEqual(result.payload[name]["row_count"], len(result.payload[name]["rows"]))
            self.assertFalse(result.payload[name]["truncated"])
        self.assertEqual(result.payload["dtc_records"]["availability_state"], "unavailable")

    def _synthetic_dtc_crosswalk(self, path: Path, corrupt_slot=None):
        columns = (
            "slot_idx", "pcode", "dtc_u16_hex", "ram_slot_base",
            "ram_slot_end", "rec_rom_addr", "dword_13780_ptr",
            "flag_byte_at_ptr",
        )
        lines = ["\t".join(columns)]
        for slot in range(198):
            record_ea = 0x12E38 + slot * 12
            if corrupt_slot == slot:
                record_ea += 4
            pcode = "P0500" if slot in (0, 1) else "P{:04d}".format(slot)
            lines.append("\t".join((
                str(slot), pcode, "0x0500",
                "{:08X}".format(0xFFFFA074 + slot * 3),
                "{:08X}".format(0xFFFFA076 + slot * 3),
                "0x{:X}".format(record_ea), "0x116D4", "0x02",
            )))
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def test_diagnostic_typed_dtc_rows_preserve_duplicate_codes_and_namespaces(self):
        import tempfile
        from lib.romtool.evidence.diagnostic_provider import DiagnosticProvider

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "dtc_198_crosswalk.tsv"
            self._synthetic_dtc_crosswalk(path)
            provider = DiagnosticProvider(self.rom, self.listing, str(FIX))
            payload = provider._load_dtc_crosswalk(path, Path(self.rom).read_bytes())
            self.assertEqual(payload["row_count"], 198)
            self.assertEqual(len(payload["runtime_status_slots"]), 198)
            self.assertEqual(len(payload["descriptor_pointer_entries"]), 198)
            self.assertEqual(payload["runtime_status_slots"][0]["kind"], "runtime_status_slot")
            self.assertEqual(
                payload["descriptor_pointer_entries"][0]["kind"],
                "descriptor_pointer_entry",
            )
            self.assertEqual(payload["rows"][0]["slot"], 0)
            self.assertEqual(payload["rows"][0]["record_rom_ea"], 0x12E38)
            self.assertEqual(payload["rows"][1]["pcode"], "P0500")
            self.assertEqual(payload["rows"][197]["record_rom_ea"], 0x13774)
            self.assertEqual(payload["record_extent"]["end_exclusive"], 0x13780)
            self.assertEqual(payload["pointer_extent"]["start"], 0x13780)
            self.assertEqual(payload["runtime_status_extent"]["start"], 0xFFFFA074)
            self.assertEqual(
                payload["rows"][0]["descriptor_pointer_entry"]["association"],
                "ordinal_navigation_only_semantics_unproven",
            )
            self.assertEqual(
                payload["rows"][0]["descriptor_pointer_entry"]["candidate_target_rom_ea"],
                0x116D4,
            )
            self.assertIsNone(
                payload["rows"][0]["descriptor_pointer_entry"]["resolved_target_rom_ea"]
            )
            self.assertFalse(payload["rows"][0]["is_target_proof"])

    def test_diagnostic_typed_dtc_rejects_bad_record_address_formula(self):
        import tempfile
        from lib.romtool.evidence.diagnostic_provider import DiagnosticProvider

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "dtc_198_crosswalk.tsv"
            self._synthetic_dtc_crosswalk(path, corrupt_slot=161)
            provider = DiagnosticProvider(self.rom, self.listing, str(FIX))
            with self.assertRaisesRegex(ProviderError, "record address mismatch"):
                provider._load_dtc_crosswalk(path, Path(self.rom).read_bytes())

    def test_diagnostic_typed_dtc_verifies_record_pointer_and_descriptor_bytes(self):
        import tempfile
        from lib.romtool.evidence.diagnostic_provider import DiagnosticProvider

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "dtc_198_crosswalk.tsv"
            self._synthetic_dtc_crosswalk(path)
            rom = bytearray(0x13B00)
            for slot in range(198):
                record_ea = 0x12E38 + slot * 12
                rom[record_ea + 6:record_ea + 8] = b"\x05\x00"
                pointer_ea = 0x13780 + slot * 4
                rom[pointer_ea:pointer_ea + 4] = (0x116D4).to_bytes(4, "big")
            rom[0x116D4:0x116D8] = b"\x02\x11\x22\x33"
            provider = DiagnosticProvider(self.rom, self.listing, str(FIX))
            payload = provider._load_dtc_crosswalk(path, bytes(rom))
            self.assertEqual(payload["rom_byte_verification"], "verified")
            self.assertTrue(payload["rows"][0]["is_target_proof"])
            self.assertEqual(payload["rows"][0]["record_bytes_hex"], "000000000000050000000000")
            pointer = payload["rows"][0]["descriptor_pointer_entry"]
            self.assertEqual(pointer["pointer_bytes_hex"], "000116D4")
            self.assertEqual(pointer["resolved_target_rom_ea"], 0x116D4)
            self.assertEqual(pointer["target_first_word_hex"], "02112233")

            rom[0x116D4] = 0x03
            with self.assertRaisesRegex(ProviderError, "descriptor target/flag mismatch"):
                provider._load_dtc_crosswalk(path, bytes(rom))

    def test_diagnostic_unavailable_missing_rom(self):
        provider = DiagnosticProvider(
            rom_path=str(FIX / "does_not_exist.bin"),
            listing_path=self.listing,
            index_dir=str(FIX),
        )
        result = provider.fetch()
        self.assertEqual(result.availability_state, UNAVAILABLE)
        self.assertFalse(result.is_available())

    def test_diagnostic_index_hash_pin_rejects_stale_index(self):
        provider = DiagnosticProvider(
            rom_path=self.rom,
            listing_path=self.listing,
            index_dir=str(FIX),
            expected_rom_md5=self.rom_md5,
            expected_listing_sha256=self.listing_sha256,
            expected_index_hashes={"dtc_198_and_writers.tsv": "0" * 64},
        )
        result = provider.fetch()
        self.assertEqual(result.availability_state, UNAVAILABLE)
        self.assertIn("hash mismatch", result.reason)

    def test_diagnostic_index_hash_pin_accepts_matching_index(self):
        provider = DiagnosticProvider(
            rom_path=self.rom,
            listing_path=self.listing,
            index_dir=str(FIX),
            expected_rom_md5=self.rom_md5,
            expected_listing_sha256=self.listing_sha256,
            expected_index_hashes={
                "dtc_198_and_writers.tsv": file_sha256(
                    fixture_path("dtc_198_and_writers.tsv")
                )
            },
        )
        result = provider.fetch()
        self.assertEqual(result.availability_state, AVAILABLE, result.reason)

    # --- VariantProvider ---

    def test_variant_available_with_valid_sources(self):
        provider = VariantProvider(
            source_paths=[self.valid_tsv],
            expected_hashes={"valid_index.tsv": self.valid_tsv_hash},
        )
        result = provider.fetch()
        self.assertEqual(result.availability_state, AVAILABLE)
        self.assertEqual(result.provider_id, "sh705x.variant_metadata")
        self.assertEqual(result.evidence_class, EVIDENCE_CLASS_CROSS_ARCH)
        self.assertTrue(result.is_available())
        self.assertIn("valid_index.tsv", result.payload)

    def test_variant_provider_preserves_every_generic_tsv_row(self):
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "variant_rows.tsv"
            path.write_text(
                "address\trole\n"
                "0x9000\troot\n"
                "0x9010\taxis\n",
                encoding="utf-8",
            )
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            result = VariantProvider(
                source_paths=[path],
                expected_hashes={path.name: digest},
            ).fetch()
            self.assertEqual(result.availability_state, AVAILABLE)
            payload = result.payload[path.name]
            self.assertEqual(payload["row_count"], 2)
            self.assertEqual(payload["rows"], [
                {"address": "0x9000", "role": "root"},
                {"address": "0x9010", "role": "axis"},
            ])

    def test_variant_unavailable_missing_source(self):
        provider = VariantProvider(
            source_paths=[str(FIX / "does_not_exist.tsv")],
            expected_hashes={"does_not_exist.tsv": "0" * 64},
        )
        result = provider.fetch()
        self.assertEqual(result.availability_state, UNAVAILABLE)
        self.assertFalse(result.is_available())
        self.assertIn("missing source files", result.reason)

    def test_variant_unavailable_hash_mismatch(self):
        provider = VariantProvider(
            source_paths=[self.valid_tsv],
            expected_hashes={"valid_index.tsv": "0" * 64},
        )
        result = provider.fetch()
        self.assertEqual(result.availability_state, UNAVAILABLE)
        self.assertFalse(result.is_available())
        self.assertIn("hash mismatch", result.reason)

    def test_variant_probe_unavailable_hash_mismatch(self):
        provider = VariantProvider(
            source_paths=[self.valid_tsv],
            expected_hashes={"valid_index.tsv": "0" * 64},
        )
        result = provider.probe()
        self.assertEqual(result.availability_state, UNAVAILABLE)
        self.assertIn("hash mismatch", result.reason)

    def test_variant_json_serialization(self):
        provider = VariantProvider(
            source_paths=[self.valid_tsv],
            expected_hashes={"valid_index.tsv": self.valid_tsv_hash},
        )
        result = provider.fetch()
        data = result.to_dict()
        self.assertEqual(data["provider_id"], "sh705x.variant_metadata")
        self.assertEqual(data["availability_state"], AVAILABLE)
        self.assertEqual(data["evidence_class"], EVIDENCE_CLASS_CROSS_ARCH)
        json_text = result.to_json()
        self.assertIn("sh705x.variant_metadata", json_text)
        self.assertIn("available", json_text)

    def _write_corpus_provider_inputs(self, directory: Path) -> tuple[Path, Path, dict[str, str], str]:
        target_sha = "a" * 64
        lead_path = directory / "EL19A_V22_541ROM_319XML_TRANSITIVE_LEADS_V1.tsv"
        lead_path.write_text(
            "role\taddr\tbytes\tpayload_sha256\tlock_tier\tis_raw_v22\tv22_name\texternal_xml_names\n"
            "V22_ROOT\t0x09000\t8\t" + "b" * 64 + "\tLOCKED_MULTI_KEY_HIGH_CONFIDENCE\tTrue\tRaw table\tExternal name\n",
            encoding="utf-8",
        )
        manifest_path = directory / "NISSAN_RENAULT_CORPUS_AUTO_DEF_SWEEP_V1.manifest.json"
        manifest = {
            "schema": "nissan-corpus-auto-def-sweep-manifest-v1",
            "target": {"decoded_rom_sha256": target_sha},
            "outputs": [{
                "path": lead_path.name,
                "sha256": hashlib.sha256(lead_path.read_bytes()).hexdigest(),
            }],
            "evidence_policy": {
                "target_proof": False,
                "semantic_equivalence_asserted": False,
            },
        }
        manifest_path.write_text(json.dumps(manifest, sort_keys=True), encoding="utf-8")
        pins = {
            lead_path.name: file_sha256(str(lead_path)),
            manifest_path.name: file_sha256(str(manifest_path)),
        }
        return lead_path, manifest_path, pins, target_sha

    def test_variant_provider_loads_all_hash_pinned_corpus_rows(self):
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            lead, manifest, pins, target_sha = self._write_corpus_provider_inputs(Path(directory))
            provider = VariantProvider(
                source_paths=[lead, manifest],
                expected_hashes=pins,
                target_sha256=target_sha,
            )
            result = provider.fetch()
            self.assertEqual(result.availability_state, AVAILABLE, result.reason)
            bundle = result.payload["corpus_leads"]
            self.assertEqual(bundle["row_count"], 1)
            self.assertEqual(bundle["rows"][0]["addr"], "0x09000")
            self.assertEqual(bundle["target_rom_sha256"], target_sha)
            self.assertFalse(bundle["is_target_proof"])
            self.assertFalse(bundle["semantic_equivalence_asserted"])

    def test_variant_provider_rejects_corpus_manifest_for_other_target(self):
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            lead, manifest, pins, target_sha = self._write_corpus_provider_inputs(Path(directory))
            provider = VariantProvider(
                source_paths=[lead, manifest],
                expected_hashes=pins,
                target_sha256="c" * 64,
            )
            result = provider.fetch()
            self.assertEqual(result.availability_state, UNAVAILABLE)
            self.assertIn("does not match scanned target", result.reason)

    def test_variant_provider_requires_corpus_manifest_and_source_pins(self):
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            lead, manifest, pins, target_sha = self._write_corpus_provider_inputs(Path(directory))
            no_manifest = VariantProvider(
                source_paths=[lead],
                expected_hashes={lead.name: pins[lead.name]},
                target_sha256=target_sha,
            ).fetch()
            self.assertEqual(no_manifest.availability_state, UNAVAILABLE)
            self.assertIn("requires its sweep provenance manifest", no_manifest.reason)

            no_manifest_pin = VariantProvider(
                source_paths=[lead, manifest],
                expected_hashes={lead.name: pins[lead.name]},
                target_sha256=target_sha,
            ).fetch()
            self.assertEqual(no_manifest_pin.availability_state, UNAVAILABLE)
            self.assertIn("both require --expected-variant-hash pins", no_manifest_pin.reason)

    # --- ReaderTraceProvider ---

    def test_reader_trace_available_with_valid_sources(self):
        provider = ReaderTraceProvider(
            source_paths=[self.valid_tsv],
            expected_hashes={"valid_index.tsv": self.valid_tsv_hash},
        )
        result = provider.fetch()
        self.assertEqual(result.availability_state, AVAILABLE)
        self.assertEqual(result.provider_id, "sh705x.reader_trace")
        self.assertEqual(result.evidence_class, EVIDENCE_CLASS_HEURISTIC)
        self.assertTrue(result.is_available())

    def test_reader_trace_preserves_every_tsv_row(self):
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "reader_rows.tsv"
            path.write_text(
                "call_pc\ttarget\n"
                "0x1000\t0x9000\n"
                "0x1002\t0x9004\n"
                "0x1004\t0x9008\n"
                "0x1006\t0x900C\n",
                encoding="utf-8",
            )
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            result = ReaderTraceProvider(
                source_paths=[path],
                expected_hashes={path.name: digest},
            ).fetch()
            self.assertEqual(result.availability_state, AVAILABLE)
            payload = result.payload[path.name]
            self.assertEqual(payload["row_count"], 4)
            self.assertEqual(len(payload["rows"]), 4)
            self.assertEqual(payload["rows"][3]["target"], "0x900C")

    def test_reader_trace_unavailable_hash_mismatch(self):
        provider = ReaderTraceProvider(
            source_paths=[self.valid_tsv],
            expected_hashes={"valid_index.tsv": "0" * 64},
        )
        result = provider.fetch()
        self.assertEqual(result.availability_state, UNAVAILABLE)
        self.assertFalse(result.is_available())

    def test_reader_trace_tsv_preserves_all_rows_and_matches_json(self):
        import tempfile

        records = [
            {"reader_pc": "0x1000", "object_base": "0x9000", "path": "A"},
            {"reader_pc": "0x1010", "object_base": "0x9010", "path": "B"},
            {"reader_pc": "0x1020", "object_base": "0x9020", "path": "C"},
            {"reader_pc": "0x1030", "object_base": "0x9030", "path": "D"},
            {"reader_pc": "0x1040", "object_base": "0x9040", "path": "E"},
        ]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tsv_path = root / "trace.tsv"
            json_path = root / "trace.json"
            tsv_path.write_text(
                "reader_pc\tobject_base\tpath\n" +
                "".join(
                    "{}\t{}\t{}\n".format(
                        row["reader_pc"], row["object_base"], row["path"]
                    ) for row in records
                ),
                encoding="utf-8",
            )
            json_path.write_text(json.dumps({"rows": records}), encoding="utf-8")
            tsv_result = ReaderTraceProvider([tsv_path]).fetch()
            json_result = ReaderTraceProvider([json_path]).fetch()

            self.assertEqual(tsv_result.availability_state, AVAILABLE, tsv_result.reason)
            self.assertEqual(json_result.availability_state, AVAILABLE, json_result.reason)
            tsv_payload = tsv_result.payload["trace.tsv"]
            self.assertEqual(tsv_payload["row_count"], 5)
            self.assertEqual(tsv_payload["rows"], json_result.payload["trace.json"]["rows"])
            self.assertFalse(tsv_payload["truncated"])

    def test_reader_trace_header_only_tsv_is_unavailable(self):
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "empty_trace.tsv"
            path.write_text("reader_pc\tobject_base\n", encoding="utf-8")
            result = ReaderTraceProvider([path]).fetch()
            self.assertEqual(result.availability_state, UNAVAILABLE)
            self.assertIn("no data rows", result.reason)

    def test_provider_rejects_an_empty_success_payload(self):
        class EmptyProvider(Provider):
            provider_id = "test.empty"

            def _load_payload(self):
                return {}, None

        result = EmptyProvider().fetch()
        self.assertEqual(result.availability_state, UNAVAILABLE)
        self.assertIn("empty payload", result.reason)

    def test_header_only_access_and_diagnostic_indexes_are_unavailable(self):
        import tempfile

        access_names = [
            "wo65115_validation.tsv",
            "function_gbr_map.tsv",
            "catalog_179_consumer_summary.tsv",
        ]
        diagnostic_names = [
            "obd_mode01_pid_map.tsv",
            "consult_mode22_pid_map.tsv",
            "dtc_198_and_writers.tsv",
            "sh7058_mmio_census.tsv",
        ]
        with tempfile.TemporaryDirectory() as directory:
            index_dir = Path(directory)
            for name in access_names + diagnostic_names:
                (index_dir / name).write_text("field_a\tfield_b\n", encoding="utf-8")
            common = {
                "rom_path": self.rom,
                "listing_path": self.listing,
                "index_dir": str(index_dir),
                "expected_rom_md5": self.rom_md5,
                "expected_listing_sha256": self.listing_sha256,
            }
            access_result = AccessIndexProvider(**common).fetch()
            diagnostic_result = DiagnosticProvider(**common).fetch()
            self.assertEqual(access_result.availability_state, UNAVAILABLE)
            self.assertIn("no data rows", access_result.reason)
            self.assertEqual(diagnostic_result.availability_state, UNAVAILABLE)
            self.assertIn("no data rows", diagnostic_result.reason)

    # --- ProviderResult validation ---

    def test_provider_result_rejects_invalid_availability_state(self):
        with self.assertRaises(ProviderError):
            ProviderResult(
                provider_id="test",
                schema_version="1.0.0",
                availability_state="unknown",
                reason="test",
                evidence_class=EVIDENCE_CLASS_TARGET,
            )

    def test_provider_result_rejects_invalid_evidence_class(self):
        with self.assertRaises(ProviderError):
            ProviderResult(
                provider_id="test",
                schema_version="1.0.0",
                availability_state=AVAILABLE,
                reason="test",
                evidence_class="unknown_class",
            )

    def test_provider_result_unavailable_has_no_payload(self):
        result = ProviderResult(
            provider_id="test",
            schema_version="1.0.0",
            availability_state=UNAVAILABLE,
            reason="missing input",
            evidence_class=EVIDENCE_CLASS_DONOR,
        )
        self.assertFalse(result.is_available())
        self.assertEqual(result.payload, {})
        self.assertIsNone(result.payload_reference)

    # --- Evidence class constants ---

    def test_evidence_class_constants(self):
        self.assertEqual(EVIDENCE_CLASS_TARGET, "target")
        self.assertEqual(EVIDENCE_CLASS_DONOR, "donor")
        self.assertEqual(EVIDENCE_CLASS_CROSS_ARCH, "cross_arch")
        self.assertEqual(EVIDENCE_CLASS_HEURISTIC, "heuristic")

    # --- Generic commands do not require providers ---

    def test_evidence_package_imports_without_provider_side_effects(self):
        import lib.romtool.evidence  # noqa: F401

        self.assertTrue(hasattr(lib.romtool.evidence, "AccessIndexProvider"))
        self.assertTrue(hasattr(lib.romtool.evidence, "DiagnosticProvider"))
        self.assertTrue(hasattr(lib.romtool.evidence, "VariantProvider"))
        self.assertTrue(hasattr(lib.romtool.evidence, "ReaderTraceProvider"))

    def test_provider_is_optional_additive_only(self):
        result = ProviderResult(
            provider_id="sh705x.access_index",
            schema_version="sh705x-evidence-provider-v1",
            availability_state=UNAVAILABLE,
            reason="ROM MD5 mismatch",
            evidence_class=EVIDENCE_CLASS_HEURISTIC,
        )
        self.assertFalse(result.is_available())
        self.assertEqual(result.payload, {})
        self.assertEqual(result.payload_reference, None)


if __name__ == "__main__":
    unittest.main()
