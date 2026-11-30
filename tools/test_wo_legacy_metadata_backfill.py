#!/usr/bin/env python3
"""Acceptance tests for the legacy work-order metadata sidecar (WO70063).

Every case builds a synthetic CONTROL corpus, so the tests are offline, deterministic and never
read or write a historical work-order report in the repository.
"""
import json
import pathlib
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import wo_legacy_metadata_backfill as backfill  # noqa: E402

PINS = {
    "lanes": {"legacy": {"min_id": 64828, "max_id": 70038}},
    "banned_owner_tokens": ["unassigned", "coordinator"],
}

EXACT_REPORT = """# WO65001 \u2014 Exact metadata record

**Status:** CLOSED \u2014 BOUNDED COMPLETE
**Priority:** P2
**Owner:** Worker 2
**Created:** 2026-11-01
**Dependencies:** WO65000
**Scope:** `CONTROL/WO65001.md` report only

## Summary

Nothing beyond the stated scope.
"""

TRANSFER_REPORT = """# WO65002 \u2014 Transferred record

**Status:** CLOSED
**Priority:** P1 descriptive priority text
**Owner:** Worker 1
**Transfer (2026-11-22):** User-authorized reassignment from Worker 3 to Worker 2. Original modulo allocation retained.
**Dependencies:** reused evidence only
**Scope note:** report-only

## Notes

Historical transfer retained.
"""

CONFLICT_REPORT = """# WO65003 \u2014 Conflicting status record

- **Status:** CLOSED
- **Status:** IN PROGRESS
- **Priority:** P0 and P3 both named
**Lane allocation:** modulo 3
**Dependencies:** NONE

## Summary

No scope declaration here.
"""


class SidecarTestCase(unittest.TestCase):
    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp(prefix="wo70063_"))
        self.control = self.root / "CONTROL"
        self.control.mkdir()

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def write(self, name, text):
        path = self.control / name
        path.write_text(text, encoding="utf-8")
        return path

    def build(self, **kwargs):
        return backfill.build_sidecar(self.control, self.root, "a" * 40, PINS, **kwargs)

    def record_for(self, records, wo_id):
        matches = [r for r in records if r["record_id"] == wo_id]
        self.assertEqual(len(matches), 1, f"expected exactly one record for {wo_id}")
        return matches[0]


class FieldExtractionTests(SidecarTestCase):
    def test_exact_title_owner_priority_status_and_scope(self):
        self.write("WO65001.md", EXACT_REPORT)
        records, _ = self.build()
        rec = self.record_for(records, "WO65001")
        fields = rec["fields"]
        self.assertEqual(fields["title"]["candidate"], "Exact metadata record")
        self.assertEqual(fields["title"]["disposition"], "EXACT")
        self.assertEqual(fields["owner"]["candidate"], "Worker 2")
        self.assertEqual(fields["owner"]["disposition"], "EXACT")
        self.assertEqual(fields["priority"]["candidate"], "P2")
        self.assertEqual(fields["priority"]["disposition"], "EXACT")
        self.assertEqual(fields["status"]["candidate"], "CLOSED")
        self.assertEqual(fields["status"]["disposition"], "NORMALIZED_WITH_RULE")
        self.assertEqual(fields["dependency"]["candidate"], "WO65000")
        self.assertEqual(fields["dependency"]["disposition"], "NORMALIZED_WITH_RULE")
        self.assertEqual(fields["scope"]["disposition"], "NORMALIZED_WITH_RULE")
        self.assertEqual(fields["timestamp"]["candidate"], "2026-11-01")
        self.assertEqual(rec["family_flags"], [])
        self.assertEqual(rec["unresolved"], [])

    def test_missing_priority_is_missing_not_guessed(self):
        self.write("WO65004.md", "# WO65004 \u2014 No priority\n\n**Owner:** Worker 3\n\nBody only.\n")
        records, _ = self.build()
        fields = self.record_for(records, "WO65004")["fields"]
        self.assertEqual(fields["priority"]["disposition"], "MISSING")
        self.assertIsNone(fields["priority"]["candidate"])
        self.assertEqual(fields["priority"]["confidence"], "NONE")

    def test_descriptive_priority_single_token_is_normalized(self):
        self.write("WO65005.md", "# WO65005 \u2014 Descriptive\n\n**Priority:** high (P1) for the audit\n")
        records, _ = self.build()
        fields = self.record_for(records, "WO65005")["fields"]
        self.assertEqual(fields["priority"]["candidate"], "P1")
        self.assertEqual(fields["priority"]["disposition"], "NORMALIZED_WITH_RULE")

    def test_conflicting_status_keeps_all_provenance(self):
        self.write("WO65003.md", CONFLICT_REPORT)
        records, _ = self.build()
        rec = self.record_for(records, "WO65003")
        status = rec["fields"]["status"]
        self.assertEqual(status["disposition"], "CONFLICTING")
        self.assertIsNone(status["candidate"])
        self.assertEqual(len(status["provenance"]), 2)
        self.assertIn("status:CONFLICTING", rec["unresolved"])
        self.assertEqual(rec["fields"]["priority"]["disposition"], "CONFLICTING")

    def test_conflicting_priority_retains_both_tokens(self):
        self.write("WO65003.md", CONFLICT_REPORT)
        records, _ = self.build()
        priority = self.record_for(records, "WO65003")["fields"]["priority"]
        self.assertEqual(priority["disposition"], "CONFLICTING")
        self.assertIn("P0", priority["raw"][0])
        self.assertIn("P3", priority["raw"][0])

    def test_reused_dependency_is_ambiguous(self):
        self.write("WO65002.md", TRANSFER_REPORT)
        records, _ = self.build()
        dep = self.record_for(records, "WO65002")["fields"]["dependency"]
        self.assertEqual(dep["disposition"], "AMBIGUOUS")
        self.assertIsNone(dep["candidate"])

    def test_explicit_none_dependency_is_exact(self):
        self.write("WO65003.md", CONFLICT_REPORT)
        records, _ = self.build()
        dep = self.record_for(records, "WO65003")["fields"]["dependency"]
        self.assertEqual(dep["candidate"], "NONE")
        self.assertEqual(dep["disposition"], "EXACT")

    def test_mojibake_title_is_normalized_with_raw_heading(self):
        heading = "\ufeff# WO65285 \u00e2\u20ac\u201d A2L pilot"
        self.write("WO65285.md", heading + "\n\n**Status:** CLOSED\n")
        records, _ = self.build()
        title = self.record_for(records, "WO65285")["fields"]["title"]
        self.assertEqual(title["disposition"], "NORMALIZED_WITH_RULE")
        self.assertEqual(title["raw"][0], heading.lstrip(chr(0xFEFF))[2:])
        self.assertEqual(title["candidate"], "A2L pilot")

    def test_bulleted_metadata_keys_are_recognized(self):
        self.write("WO65006.md", "# WO65006 \u2014 Bulleted\n\n- **Status:** CLOSED\n- **Owner:** Worker 1\n")
        records, _ = self.build()
        rec = self.record_for(records, "WO65006")
        self.assertEqual(rec["fields"]["status"]["candidate"], "CLOSED")
        self.assertEqual(rec["fields"]["owner"]["candidate"], "Worker 1")


class OwnershipAndTransferTests(SidecarTestCase):
    def test_lane_allocation_modulo_is_never_owner_proof(self):
        self.write("WO65007.md", "# WO65007 \u2014 Modulo lane\n\n**Status:** RESERVED\n**Lane allocation:** modulo 3\n")
        records, _ = self.build()
        rec = self.record_for(records, "WO65007")
        self.assertEqual(rec["fields"]["owner"]["disposition"], "MISSING")
        self.assertIsNone(rec["fields"]["owner"]["candidate"])

    def test_transferred_owner_retains_destination_and_flag(self):
        self.write("WO65002.md", TRANSFER_REPORT)
        records, _ = self.build()
        rec = self.record_for(records, "WO65002")
        owner = rec["fields"]["owner"]
        self.assertIsNone(owner["candidate"])
        self.assertEqual(owner["disposition"], "CONFLICTING")
        self.assertEqual(len(owner["provenance"]), 2)
        self.assertIn("explicit_transfer", rec["family_flags"])
        self.assertIn("owner:CONFLICTING", rec["unresolved"])

    def test_transfer_destination_alone_is_normalized_candidate(self):
        body = chr(10).join([
            "# WO65011 " + chr(0x2014) + " Handoff only",
            "",
            "**Status:** CLAIMED",
            "**Transfer:** User directed transfer to Worker 3.",
            "",
        ])
        self.write("WO65011.md", body)
        records, _ = self.build()
        owner = self.record_for(records, "WO65011")["fields"]["owner"]
        self.assertEqual(owner["candidate"], "Worker 3")
        self.assertEqual(owner["disposition"], "NORMALIZED_WITH_RULE")

    def test_banned_owner_token_is_never_promoted(self):
        self.write("WO65008.md", "# WO65008 \u2014 Placeholder\n\n**Owner:** unassigned\n")
        records, _ = self.build()
        owner = self.record_for(records, "WO65008")["fields"]["owner"]
        self.assertEqual(owner["disposition"], "AMBIGUOUS")
        self.assertIsNone(owner["candidate"])

    def test_agent_line_is_not_owner_proof(self):
        self.write("WO65009.md", "# WO65009 \u2014 Agent only\n\n**Agent:** ChatGPT\n")
        records, _ = self.build()
        owner = self.record_for(records, "WO65009")["fields"]["owner"]
        self.assertEqual(owner["disposition"], "AMBIGUOUS")
        self.assertIsNone(owner["candidate"])


class ProvenanceAndDeterminismTests(SidecarTestCase):
    def test_provenance_resolves_against_the_pinned_blob(self):
        self.write("WO65001.md", EXACT_REPORT)
        self.write("WO65002.md", TRANSFER_REPORT)
        records, _ = self.build()
        for record in records:
            data = (self.root / record["report_path"]).read_bytes()
            self.assertEqual(record["report_blob"], backfill._git_blob_sha1(data))
            self.assertEqual(record["report_raw_sha256"], backfill._sha256_hex(data))
            source = data.decode("utf-8").splitlines()
            for name, field in record["fields"].items():
                for entry in field["provenance"]:
                    self.assertEqual(entry["blob"], record["report_blob"])
                    self.assertEqual(entry["path"], record["report_path"])
                    self.assertTrue(1 <= entry["line"] <= len(source))
                    self.assertIn(entry["quote"], source[entry["line"] - 1])

    def test_repeated_generation_is_byte_identical(self):
        self.write("WO65001.md", EXACT_REPORT)
        self.write("WO65002.md", TRANSFER_REPORT)
        self.write("WO65003.md", CONFLICT_REPORT)
        first_records, first_manifest = self.build()
        second_records, second_manifest = self.build()
        self.assertEqual(backfill.render_jsonl(first_records), backfill.render_jsonl(second_records))
        self.assertEqual(backfill.render_tsv(first_records), backfill.render_tsv(second_records))
        self.assertEqual(json.dumps(first_manifest, sort_keys=True), json.dumps(second_manifest, sort_keys=True))
        self.assertEqual(first_manifest["records_sha256"],
                         backfill._sha256_hex(backfill.render_jsonl(first_records).encode("utf-8")))

    def test_records_are_sorted_by_numeric_wo_id(self):
        for wo_id in ("WO65010", "WO65002", "WO65007"):
            self.write(f"{wo_id}.md", f"# {wo_id} \u2014 Sorted\n\n**Status:** CLOSED\n")
        records, _ = self.build()
        self.assertEqual([r["record_id"] for r in records], ["WO65002", "WO65007", "WO65010"])

    def test_manifest_reconciles_corpus_counts(self):
        self.write("WO65001.md", EXACT_REPORT)
        self.write("WO65002.md", TRANSFER_REPORT)
        structured = "# WO70099 \u2014 Structured\n\n<!-- WO_META_START -->\n{}\n<!-- WO_META_END -->\n"
        self.write("WO70099.md", structured)
        _, manifest = self.build()
        corpus = manifest["corpus"]
        self.assertEqual(corpus["legacy_in_scope"], 2)
        self.assertFalse(corpus["matches_contract_baseline"])
        self.assertEqual(corpus["legacy_id_min"], "WO65001")
        self.assertEqual(corpus["legacy_id_max"], "WO65002")
        self.assertEqual(manifest["record_count"], 2)
        self.assertEqual(manifest["family_flag_counts"].get("explicit_transfer"), 1)

    def test_tsv_has_one_row_per_record_plus_header(self):
        self.write("WO65001.md", EXACT_REPORT)
        self.write("WO65002.md", TRANSFER_REPORT)
        records, _ = self.build()
        rows = backfill.render_tsv(records).strip().split("\n")
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0].split("\t"), backfill.TSV_COLUMNS)
        self.assertEqual(len(rows[1].split("\t")), len(backfill.TSV_COLUMNS))


class CliTests(SidecarTestCase):
    def test_dry_run_is_default_and_writes_nothing(self):
        self.write("WO65001.md", EXACT_REPORT)
        out_jsonl = self.root / "EVIDENCE" / "out.jsonl"
        code = backfill.main([
            "--root", str(self.root), "--control-dir", str(self.control),
            "--out-jsonl", out_jsonl.as_posix(),
            "--out-tsv", (self.root / "EVIDENCE" / "out.tsv").as_posix(),
            "--out-manifest", (self.root / "CONTROL" / "manifest.json").as_posix(),
        ])
        self.assertEqual(code, 0)
        self.assertFalse(out_jsonl.exists())
        self.assertFalse((self.root / "EVIDENCE").exists())

    def test_write_emits_jsonl_tsv_and_manifest(self):
        self.write("WO65001.md", EXACT_REPORT)
        self.write("WO65002.md", TRANSFER_REPORT)
        code = backfill.main(["--root", str(self.root), "--control-dir", str(self.control), "--write"])
        self.assertEqual(code, 0)
        jsonl = self.root / backfill.DEFAULT_JSONL
        tsv = self.root / backfill.DEFAULT_TSV
        manifest_path = self.root / backfill.DEFAULT_MANIFEST
        self.assertTrue(jsonl.exists() and tsv.exists() and manifest_path.exists())
        payload = [json.loads(line) for line in jsonl.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(payload), 2)
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["record_count"], 2)
        self.assertEqual(manifest["spec"], backfill.CONTRACT_SPEC)
        self.assertTrue(manifest["read_only"])
        self.assertEqual(manifest["outputs"]["jsonl"], backfill.DEFAULT_JSONL)
        for path in (jsonl, tsv, manifest_path):
            raw = path.read_bytes()
            self.assertFalse(raw.startswith(b"\xef\xbb\xbf"), f"{path.name} must be UTF-8 without BOM")
            self.assertNotIn(b"\r\n", raw)


if __name__ == "__main__":
    unittest.main(verbosity=2)
