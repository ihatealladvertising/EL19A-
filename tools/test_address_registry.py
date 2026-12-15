#!/usr/bin/env python3
"""Synthetic tests for the shared ROM address-registry reader."""
from __future__ import annotations

import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib.romtool.address_registry import (  # noqa: E402
    AddressRegistryError,
    format_address,
    load_address_registry,
    normalize_address,
    query_address,
    validate_address_registry,
    validate_source_crosswalk,
)


TARGET_SHA = "a" * 64
REAL_REGISTRY = ROOT / "EVIDENCE" / "EL19A_CALIBRATION_ADDRESS_REGISTER" / "EL19A_CALIBRATION_ADDRESS_REGISTER_v1.json"
REAL_CROSSWALK = ROOT / "EVIDENCE" / "EL19A_CALIBRATION_ADDRESS_REGISTER" / "EL19A_ADDRESS_SOURCE_CROSSWALK_v1.tsv"
CLI = ROOT / "tools" / "validate_address_registry.py"


def record(
    registry_id="obj:rom:fixture#one",
    address="0x100",
    address_space="rom_ea",
    record_class="TARGET_CANDIDATE",
    payload="b" * 64,
    **extra
):
    value = {
        "registry_id": registry_id,
        "address": address,
        "address_normalized": format_address(address),
        "address_numeric": normalize_address(address),
        "address_space": address_space,
        "registry_record_class": record_class,
        "registry_status": "READY_RAW_PROVISIONAL",
        "target_rom_sha256": TARGET_SHA if record_class in ("TARGET_CANDIDATE", "TARGET_SUPPLEMENTAL_OBJECT") else "",
        "element_type": "uint8",
        "element_width_bytes": 1,
        "dim1": 4,
        "dim2": 1,
        "byte_length": 4,
        "payload_sha256": payload,
        "semantic_status": "UNRESOLVED",
    }
    value.update(extra)
    return value


def registry(records=None):
    records = list(records if records is not None else [record()])
    target_count = sum(
        1 for item in records
        if item.get("registry_record_class") in ("TARGET_CANDIDATE", "TARGET_SUPPLEMENTAL_OBJECT")
    )
    definition_count = sum(1 for item in records if item.get("registry_record_class") == "DEFINITION_ONLY_REFERENCE")
    return {
        "schema": "test-rom-address-registry",
        "schema_version": "1.0.0",
        "target": {"source_sha256": TARGET_SHA, "processor_profile": "TEST_PROFILE", "address_space": "rom_ea"},
        "counts": {
            "total_records": len(records),
            "target_total": target_count,
            "definition_only_reference": definition_count,
        },
        "sources": {},
        "records": records,
    }


class AddressNormalizationTests(unittest.TestCase):
    def test_hex_spellings_normalize_to_same_integer(self):
        self.assertEqual(normalize_address("0x0e678"), normalize_address("0x0E678"))
        self.assertEqual(normalize_address("0x0e678"), 0xE678)
        self.assertEqual(format_address("0xE678"), "0x0000E678")

    def test_rejects_invalid_width_and_boolean(self):
        with self.assertRaises(ValueError):
            normalize_address(True)
        with self.assertRaises(ValueError):
            normalize_address("0x100", width_bits=8)
        with self.assertRaises(ValueError):
            normalize_address("-1")


class RegistryValidationTests(unittest.TestCase):
    def test_minimal_valid_registry(self):
        report = validate_address_registry(registry())
        self.assertTrue(report["valid"], report["errors"])
        self.assertEqual(report["record_count"], 1)

    def test_missing_schema_is_invalid(self):
        data = registry()
        del data["schema"]
        report = validate_address_registry(data)
        self.assertFalse(report["valid"])
        self.assertTrue(any("schema" in error for error in report["errors"]))

    def test_malformed_record_is_invalid(self):
        data = registry([{"registry_record_class": "TARGET_CANDIDATE"}])
        report = validate_address_registry(data)
        self.assertFalse(report["valid"])

    def test_expected_target_hash_is_enforced(self):
        report = validate_address_registry(registry(), expected_target_sha256="c" * 64)
        self.assertFalse(report["valid"])
        self.assertTrue(any("expected_target_sha256" in error for error in report["errors"]))

    def test_payload_hash_validation(self):
        data = registry([record(payload="not-a-sha")])
        report = validate_address_registry(data)
        self.assertFalse(report["valid"])
        self.assertTrue(any("payload_sha256" in error for error in report["errors"]))

    def test_extent_mismatch_is_reported(self):
        data = registry([record(byte_length=7)])
        report = validate_address_registry(data)
        self.assertFalse(report["valid"])
        self.assertTrue(any("byte_length" in error for error in report["errors"]))

    def test_unknown_geometry_is_retained_with_warning(self):
        value = record(dim1="", dim2="", byte_length="", element_width_bytes="")
        data = registry([value])
        report = validate_address_registry(data)
        self.assertTrue(report["valid"], report["errors"])
        self.assertTrue(any("geometry/storage extent is incomplete" in w for w in report["warnings"]))

    def test_target_and_donor_evidence_cannot_be_mixed(self):
        value = record(evidence_class="cross_arch_donor", sh705x_compatible=False, is_target_proof=False)
        report = validate_address_registry(registry([value]))
        self.assertFalse(report["valid"])
        self.assertTrue(any("donor/cross-architecture" in e for e in report["errors"]))


class AddressQueryTests(unittest.TestCase):
    def test_same_numeric_value_in_rom_and_ram_domains_is_not_conflated(self):
        rom = record(registry_id="rom", address="0x100", address_space="rom_ea")
        ram = record(registry_id="ram", address="0x100", address_space="ram_ea")
        data = registry([rom, ram])
        self.assertEqual(len(query_address(data, "0x100")), 2)
        self.assertEqual(len(query_address(data, 0x100, address_space="rom_ea")), 1)
        self.assertEqual(len(query_address(data, 0x100, address_space="ram_ea")), 1)

    def test_duplicate_declarations_are_not_collapsed(self):
        first = record(registry_id="first", address="0x100")
        second = record(registry_id="second", address="0x0100")
        data = registry([first, second])
        report = validate_address_registry(data)
        self.assertTrue(report["valid"], report["errors"])
        self.assertEqual(len(report["duplicate_address_groups"]), 1)
        self.assertEqual(len(query_address(data, "0x100")), 2)

    def test_record_class_filter(self):
        target = record(registry_id="target")
        reference = record(
            registry_id="reference",
            record_class="DEFINITION_ONLY_REFERENCE",
            target_rom_sha256="",
            payload_sha256="",
        )
        data = registry([target, reference])
        self.assertEqual(len(query_address(data, "0x100", record_class="TARGET_CANDIDATE")), 1)
        self.assertEqual(len(query_address(data, "0x100", record_class="DEFINITION_ONLY_REFERENCE")), 1)


class CrosswalkValidationTests(unittest.TestCase):
    def _write_crosswalk(self, root, rows):
        path = root / "crosswalk.tsv"
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
            writer.writerow([
                "source_id", "source_path", "source_git_blob_sha", "source_record_class",
                "raw_address", "address_normalized", "address_role", "parse_status", "raw_record",
            ])
            writer.writerows(rows)
        return path

    def test_crosswalk_row_width_and_declared_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self._write_crosswalk(root, [
                ["scope", "scope.csv", "c" * 40, "SCOPE_MATRIX_ROW", "0x10", "0x00000010", "scope", "OK", "raw"],
            ])
            data = registry()
            data["companion_outputs"] = {
                "source_crosswalk": {"data_rows": 1, "source_record_counts": {"scope": 1}}
            }
            report = validate_source_crosswalk(path, data)
            self.assertTrue(report["valid"], report["errors"])
            self.assertEqual(report["row_count"], 1)

    def test_malformed_source_row_is_warned_but_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self._write_crosswalk(root, [
                ["scope", "scope.csv", "c" * 40, "SCOPE_MATRIX_ROW", "0x10", "0x00000010", "scope", "MALFORMED_FIELD_COUNT", "raw original line"],
            ])
            report = validate_source_crosswalk(path)
            self.assertTrue(report["valid"], report["errors"])
            self.assertEqual(len(report["preserved_parse_warnings"]), 1)


class RealFixtureAndCliTests(unittest.TestCase):
    def test_committed_el19a_register_and_crosswalk(self):
        data = load_address_registry(REAL_REGISTRY, expected_target_sha256="bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a")
        report = validate_address_registry(data)
        self.assertTrue(report["valid"], report["errors"])
        self.assertEqual(report["record_count"], 473)
        self.assertEqual(report["target_record_count"], 295)
        result = validate_source_crosswalk(REAL_CROSSWALK, data)
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(result["row_count"], 3044)
        self.assertEqual(len(result["preserved_parse_warnings"]), 1)
        self.assertEqual(query_address(data, "0x0FEE0")[0]["byte_length"], "128")
        self.assertEqual(query_address(data, "0x0D8D6")[0]["registry_status"], "HOLD_STRUCTURAL_CONFLICT")
        self.assertEqual(query_address(data, "0x0848A")[0]["pending_work_order"], "WO70050")

    def test_cli_validate_and_query(self):
        validate = subprocess.run(
            [sys.executable, str(CLI), "validate", "--registry", str(REAL_REGISTRY), "--crosswalk", str(REAL_CROSSWALK)],
            cwd=str(ROOT), capture_output=True, text=True, check=False,
        )
        self.assertEqual(validate.returncode, 0, validate.stderr + validate.stdout)
        report = json.loads(validate.stdout)
        self.assertTrue(report["valid"])

        query = subprocess.run(
            [sys.executable, str(CLI), "query", "--registry", str(REAL_REGISTRY), "--address", "0x0FEE0"],
            cwd=str(ROOT), capture_output=True, text=True, check=False,
        )
        self.assertEqual(query.returncode, 0, query.stderr + query.stdout)
        self.assertEqual(json.loads(query.stdout)["match_count"], 1)


if __name__ == "__main__":
    unittest.main()
