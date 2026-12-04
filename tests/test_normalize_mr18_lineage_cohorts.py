"""Tests for the deterministic MR18 lineage cohort normalizer."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from lib.romtool import lineage_cohort as lc
from tools import normalize_mr18_lineage_cohorts as cli

SHA_A = "a" * 64
SHA_B = "b" * 64
SHA_C = "c" * 64


def _write(path: Path, payload: dict) -> Path:
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _cohort_doc(*rows: dict, excluded: tuple = ()) -> dict:
    return {
        "schema": lc.COHORT_SCHEMA,
        "cohort": list(rows),
        "excluded_or_separate": list(excluded),
    }


def _lineage_doc(*rows: dict) -> dict:
    return {"schema": lc.LINEAGE_SCHEMA, "images": list(rows)}


class NormalizedCohortTests(unittest.TestCase):
    def _docs(self):
        cohort = _cohort_doc(
            {"label": "TARGET", "role": "reference_target", "decoded_rom_sha256": SHA_A,
             "image_id": "ROMIMG:" + SHA_A[:16], "disposition": "included"},
            {"label": "CAND", "role": "lineage_candidate", "decoded_rom_sha256": SHA_B,
             "image_id": "ROMIMG:" + SHA_B[:16], "disposition": "included"},
            excluded=(
                {"label": "SECONDARY", "decoded_rom_sha256": SHA_C,
                 "image_id": "ROMIMG:" + SHA_C[:16], "disposition": "excluded_secondary_architecture"},
            ),
        )
        lineage = _lineage_doc(
            {"path": "target.bin", "role": "reference_target", "cohort_label": "TARGET", "expected_sha256": SHA_A},
            {"path": "cand.bin", "role": "lineage_candidate", "cohort_label": "CAND", "expected_sha256": SHA_B},
            {"path": "older.bin", "role": "lineage_candidate", "cohort_label": "OLDER", "expected_sha256": SHA_C},
            {"path": "neg.bin", "role": "negative_control", "cohort_label": "NEG", "expected_sha256": "d" * 64},
        )
        return cohort, lineage

    def _normalize(self, cohort: dict, lineage: dict) -> dict:
        return lc.build_normalized(
            cohort,
            lineage,
            cohort_path="cohort.json",
            cohort_sha256="1" * 64,
            lineage_path="lineage.json",
            lineage_sha256="2" * 64,
        )

    def test_union_membership_and_provenance(self):
        cohort, lineage = self._docs()
        doc = self._normalize(cohort, lineage)
        self.assertEqual(doc["schema"], lc.SCHEMA)
        # SHA_C is explicit-cohort-excluded, so its lineage_candidate role does not admit it.
        self.assertEqual(doc["image_ids"], sorted("ROMIMG:" + s[:16] for s in (SHA_A, SHA_B)))
        by_id = {row["image_id"]: row for row in doc["provenance"]}
        self.assertEqual(len(by_id), 4)
        self.assertTrue(by_id["ROMIMG:" + SHA_A[:16]]["include"])
        self.assertEqual(by_id["ROMIMG:" + SHA_A[:16]]["sources"], ["cohort", "lineage"])
        self.assertEqual(by_id["ROMIMG:" + SHA_A[:16]]["include_rationale"],
                         "cohort disposition=included; lineage role=reference_target")
        self.assertFalse(by_id["ROMIMG:" + ("d" * 64)[:16]]["include"])
        self.assertEqual(by_id["ROMIMG:" + ("d" * 64)[:16]]["sources"], ["lineage"])
        self.assertEqual(by_id["ROMIMG:" + ("d" * 64)[:16]]["include_rationale"],
                         "lineage only; role=negative_control")
        self.assertEqual(doc["conflicts"], [])
        self.assertEqual(doc["duplicates"], [])

    def test_cohort_exclusion_overrides_lineage_candidate(self):
        cohort, lineage = self._docs()
        doc = self._normalize(cohort, lineage)
        secondary = next(row for row in doc["provenance"] if row["image_id"] == "ROMIMG:" + SHA_C[:16])
        self.assertFalse(secondary["include"])
        self.assertEqual(secondary["cohort_role"], "excluded_or_separate")
        self.assertEqual(secondary["include_rationale"],
                         "cohort disposition=excluded_secondary_architecture; lineage role=lineage_candidate")
        self.assertNotIn("ROMIMG:" + SHA_C[:16], doc["image_ids"])

    def test_duplicate_sha_with_two_image_ids_is_recorded_not_silently_merged(self):
        cohort = _cohort_doc(
            {"label": "ONE", "decoded_rom_sha256": SHA_A, "image_id": "ROMIMG:one", "disposition": "included"},
            {"label": "TWO", "decoded_rom_sha256": SHA_A, "image_id": "ROMIMG:two", "disposition": "included"},
        )
        doc = self._normalize(cohort, _lineage_doc())
        self.assertEqual(doc["duplicates"], [{"decoded_rom_sha256": SHA_A, "image_ids": ["ROMIMG:one", "ROMIMG:two"]}])
        self.assertEqual(doc["image_ids"], [])

    def test_conflicting_hashes_for_one_image_id_are_recorded(self):
        cohort = _cohort_doc(
            {"label": "ONE", "decoded_rom_sha256": SHA_A, "image_id": "ROMIMG:shared", "disposition": "included"},
        )
        lineage = _lineage_doc({"role": "lineage_candidate", "expected_sha256": SHA_B, "image_id": "ROMIMG:shared"})
        doc = self._normalize(cohort, lineage)
        self.assertEqual(doc["conflicts"], [{"image_id": "ROMIMG:shared", "decoded_rom_sha256s": sorted([SHA_A, SHA_B])}])
        self.assertEqual(doc["image_ids"], [])

    def test_absent_and_empty_arrays(self):
        doc = self._normalize({}, {})
        self.assertEqual(doc["image_ids"], [])
        self.assertEqual(doc["provenance"], [])
        self.assertEqual(doc["conflicts"], [])
        self.assertEqual(doc["duplicates"], [])
        self.assertEqual(doc["source_pins"]["cohort_report"]["schema"], "")

    def test_serialization_is_crlf_without_trailing_newline(self):
        cohort, lineage = self._docs()
        payload = lc.dump_document(self._normalize(cohort, lineage))
        self.assertTrue(payload.endswith(b"}"))
        self.assertIn(b"\r\n", payload)
        self.assertNotIn(b"\n", payload.replace(b"\r\n", b""))

    def test_generation_is_byte_deterministic_and_pins_raw_sources(self):
        cohort, lineage = self._docs()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cohort_path = _write(root / "cohort.json", cohort)
            lineage_path = _write(root / "lineage.json", lineage)
            first = lc.generate(cohort_path, lineage_path, root=root,
                                out_file=root / "out" / "normalized.json",
                                manifest_file=root / "out" / "manifest.json")
            second = lc.generate(cohort_path, lineage_path, root=root,
                                 out_file=root / "out" / "normalized.json",
                                 manifest_file=root / "out" / "manifest.json")
            self.assertEqual(first["normalized_bytes"], second["normalized_bytes"])
            self.assertEqual(first["manifest_bytes"], second["manifest_bytes"])
            pins = first["normalized"]["source_pins"]
            self.assertEqual(pins["cohort_report"]["sha256"], hashlib.sha256(cohort_path.read_bytes()).hexdigest())
            self.assertEqual(pins["function_lineage_inputs"]["sha256"],
                             hashlib.sha256(lineage_path.read_bytes()).hexdigest())
            self.assertEqual(pins["cohort_report"]["path"], "cohort.json")
            manifest = first["manifest"]
            self.assertEqual(manifest["output_files"]["normalized_json"]["sha256"],
                             hashlib.sha256(first["normalized_bytes"]).hexdigest())
            self.assertEqual(manifest["statistics"]["unified_entries"], 4)
            self.assertEqual(manifest["statistics"]["included_images"], 2)
            self.assertEqual(manifest["statistics"]["excluded_images"], 2)

    def test_cli_check_mode_matches_then_detects_tampering(self):
        cohort, lineage = self._docs()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cohort_path = _write(root / "cohort.json", cohort)
            lineage_path = _write(root / "lineage.json", lineage)
            out_path = root / "normalized.json"
            manifest_path = root / "manifest.json"
            args = ["--cohort", str(cohort_path), "--lineage-inputs", str(lineage_path),
                    "--out", str(out_path), "--manifest", str(manifest_path), "--root", str(root)]
            with redirect_stdout(StringIO()):
                self.assertEqual(cli.main(args), 0)
            check_args = args + ["--check"]
            with redirect_stdout(StringIO()):
                self.assertEqual(cli.main(check_args), 0)
            out_path.write_bytes(out_path.read_bytes().replace(b'"include": true', b'"include": false', 1))
            with redirect_stdout(StringIO()):
                self.assertEqual(cli.main(check_args), 1)

    def test_archived_normalization_is_reproducible_when_inputs_are_present(self):
        cohort_path = lc.ROOT / "EVIDENCE/NISSAN_ROM_FAMILY_INDEX/MR18_TABLE_COHORT_2026-12-02.json"
        lineage_path = lc.ROOT / "EVIDENCE/NISSAN_ROM_FAMILY_INDEX/mr18_function_lineage_inputs.json"
        if not cohort_path.is_file() or not lineage_path.is_file():
            self.skipTest("pinned MR18 normalization inputs are not present in this checkout")
        result = lc.generate(cohort_path, lineage_path)
        report = lc.check_against(result, out_file=lc.DEFAULT_OUT, manifest_file=lc.DEFAULT_MANIFEST)
        self.assertEqual(report["status"], "match", report)
        self.assertEqual(len(result["normalized"]["image_ids"]), 4)
        self.assertEqual(len(result["normalized"]["provenance"]), 7)


if __name__ == "__main__":
    unittest.main()
