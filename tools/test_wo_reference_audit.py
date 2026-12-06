#!/usr/bin/env python3
"""Regression tests for repository-wide work-order inbound-reference auditing."""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest

TOOLS_DIR = pathlib.Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import wo_reference_audit as audit


def write_wo(path: pathlib.Path, wo_id: str, status: str, title: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"# {wo_id} — {title}\n\n"
        "<!-- WO_META_START -->\n"
        + json.dumps({
            "wo_id": wo_id, "title": title, "lane": "standalone",
            "status": status, "priority": "P1",
            "owner": "" if status == "OPEN" else "audit-test",
            "depends_on": [], "branch": "main",
        }, indent=2)
        + "\n<!-- WO_META_END -->\n",
        encoding="utf-8",
    )


class TestWoReferenceAudit(unittest.TestCase):
    def test_counts_inbound_links_and_dependency_mentions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            control = root / "CONTROL"
            write_wo(control / "WO90001.md", "WO90001", "CLOSED", "Closed target")
            write_wo(control / "WO90002.md", "WO90002", "OPEN", "Live dependent")
            (control / "WO90002.md").write_text(
                (control / "WO90002.md").read_text(encoding="utf-8")
                + '\nDepends on: ["WO90001"]\nSee [WO90001](WO90001.md).\n',
                encoding="utf-8",
            )
            (root / "FINDINGS" ).mkdir()
            (root / "FINDINGS" / "INDEX.md").write_text(
                "Historical note: CONTROL/WO90001.md was the source.\n",
                encoding="utf-8",
            )
            result = audit.build_audit(root)
            target = next(x for x in result["work_orders"] if x["wo_id"] == "WO90001")
            self.assertEqual(target["status"], "CLOSED")
            self.assertEqual(target["inbound_reference_count"], 4)
            self.assertEqual(target["inbound_file_count"], 2)
            self.assertEqual(target["migration_class"], "CLOSED_WITH_REFERENCES")

    def test_closed_unreferenced_root_wo_is_candidate_and_archived_wo_is_not_live(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            control = root / "CONTROL"
            write_wo(control / "WO90003.md", "WO90003", "CLOSED", "Unreferenced closed")
            write_wo(control / "ARCHIVE" / "2026-12-05" / "WO90004.md",
                     "WO90004", "CLOSED", "Already archived")
            result = audit.build_audit(root)
            by_id = {x["wo_id"]: x for x in result["work_orders"]}
            self.assertEqual(by_id["WO90003"]["migration_class"], "CLOSED_NO_INBOUND_REFERENCES")
            self.assertTrue(by_id["WO90004"]["archived"])
            self.assertNotIn("WO90004", result["root_migration_candidates"])

    def test_nonclosed_archived_report_is_flagged_and_stays_visible(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            control = root / "CONTROL"
            write_wo(control / "ARCHIVE" / "2026-12-05" / "WO90005.md",
                     "WO90005", "IN_PROGRESS", "Incorrectly archived")
            result = audit.build_audit(root)
            by_id = {x["wo_id"]: x for x in result["work_orders"]}
            self.assertEqual(by_id["WO90005"]["migration_class"], "ARCHIVED_NON_CLOSED")
            self.assertIn("WO90005", result["nonclosed_archived_work_orders"])

    def test_binary_files_are_skipped_without_losing_text_scan(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            control = root / "CONTROL"
            write_wo(control / "WO90006.md", "WO90006", "CLOSED", "Text target")
            (root / "sample.bin").write_bytes(b"\x00WO90006\xff")
            (root / "notes.txt").write_text("WO90006 is referenced here.\n", encoding="utf-8")
            result = audit.build_audit(root)
            target = next(x for x in result["work_orders"] if x["wo_id"] == "WO90006")
            self.assertEqual(target["inbound_reference_count"], 1)
            self.assertGreaterEqual(result["summary"]["skipped_binary_files"], 1)


    def test_status_sidecar_filename_is_not_treated_as_a_work_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            control = root / "CONTROL"
            write_wo(control / "WO90007.md", "WO90007", "CLOSED", "Real work order")
            write_wo(control / "WO90007_STATUS.md", "WO90007_STATUS", "CLOSED",
                     "Status sidecar, not a WO")
            result = audit.build_audit(root)
            ids = [item["wo_id"] for item in result["work_orders"]]
            self.assertEqual(ids, ["WO90007"])


if __name__ == "__main__":
    unittest.main()
