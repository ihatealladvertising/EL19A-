#!/usr/bin/env python3
"""Unit and integration tests for tools/wo_registry.py."""

from __future__ import annotations

from datetime import datetime, timezone
import contextlib
import io
import json
import pathlib
import sys
import tempfile
import unittest

TOOLS_DIR = pathlib.Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import wo_registry as wr


def write_sample_pins(control_dir: pathlib.Path) -> pathlib.Path:
    pins = {
        "schema_version": 4,
        "repository": "ihatealladvertising/EL19A-",
        "authority_branch": "main",
        "current_workbook": "WORKBOOK/V58.xlsx",
        "current_workbook_sheets": 149,
        "current_xml_baseline": "XML_v3.xml",
        "current_xml_fragment": "IGN_frag.xml",
        "discovery_staging": "CALIBRATIONS/discovered_tables_catalog.csv",
        "legacy_cutoff_id": 65163,
        "default_lease_hours": 24,
        "protected_generated_files": [
            "CONTROL/active_work_orders.md",
            "CONTROL/WO_LIVE_INDEX.md",
        ],
        "lanes": {
            "git-1": {"min_id": 65200, "max_id": 69999, "description": "Git 1"},
            "aistudio": {"min_id": 70000, "max_id": 79999, "description": "AI Studio"},
            "git-2": {"min_id": 80000, "max_id": 89999, "description": "Git 2"},
        },
        "banned_owner_tokens": ["current session", "this session", "tbd", "unknown"],
    }
    p = control_dir / "registry_pins.json"
    p.write_text(json.dumps(pins, indent=2), encoding="utf-8")
    return p


class TestWoRegistry(unittest.TestCase):
    def test_scope_normalization_and_overlap(self) -> None:
        a = wr.normalize_scope_token("0xE904")
        b = wr.normalize_scope_token("0x0000e904")
        c = wr.normalize_scope_token("0x0E900-0x0E910")
        d = wr.normalize_scope_token("0x0E920-0x0E930")
        self.assertEqual(a.canonical, "0x0000E904")
        self.assertEqual(b.canonical, "0x0000E904")
        self.assertTrue(wr.scopes_overlap(a, b))
        self.assertTrue(wr.scopes_overlap(a, c))
        self.assertFalse(wr.scopes_overlap(a, d))
        self.assertFalse(
            wr.scopes_overlap(wr.normalize_scope_token("docs-only"), wr.normalize_scope_token("docs-only"))
        )

    def test_rejects_ambiguous_owner_and_unknown_lane(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = pathlib.Path(tmp) / "CONTROL"
            cdir.mkdir()
            pins = wr.load_pins(write_sample_pins(cdir))

            (cdir / "WO70001.md").write_text(
                wr.render_init_wo(
                    wo_id="WO70001",
                    title="Bad owner and lane",
                    lane="unknown-lane",
                    owner="current session",
                    priority="P1",
                    scope=["0x0E904"],
                    depends_on=[],
                    branch="b1",
                    claimed_at="2026-11-21T19:00:00Z",
                    status="RESERVED",
                ),
                encoding="utf-8",
            )
            errs = wr.validate_repo(cdir, pins)
            joined = "\n".join(errs)
            self.assertIn("unknown `lane`", joined)
            self.assertIn("banned placeholder `owner`", joined)

    def test_overlapping_target_scopes_do_not_create_execution_locks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = pathlib.Path(tmp) / "CONTROL"
            cdir.mkdir()
            pins = wr.load_pins(write_sample_pins(cdir))
            (cdir / "WO70001.md").write_text(
                wr.render_init_wo(
                    wo_id="WO70001", title="Trace E904", lane="aistudio",
                    owner="aistudio-s1", priority="P1", scope=["0xE904"],
                    depends_on=[], branch="main", claimed_at="", status="RESERVED",
                ), encoding="utf-8")
            (cdir / "WO80001.md").write_text(
                wr.render_init_wo(
                    wo_id="WO80001", title="Related E904 trace", lane="git-2",
                    owner="git-kilo-2", priority="P1", scope=["0x0000E904"],
                    depends_on=[], branch="main", claimed_at="", status="RESERVED",
                ), encoding="utf-8")
            self.assertEqual(wr.validate_repo(cdir, pins), [])

    def test_forbids_worker_register_edit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = pathlib.Path(tmp) / "CONTROL"
            cdir.mkdir()
            pins = wr.load_pins(write_sample_pins(cdir))
            errs = wr.validate_repo(
                cdir,
                pins,
                changed_files=["CONTROL/active_work_orders.md"],
                forbid_register_edit=True,
            )
            self.assertEqual(len(errs), 1)
            self.assertIn("protected auto-generated file", errs[0])

    def test_retired_dashboard_does_not_generate_or_inject_readiness_controls(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = pathlib.Path(tmp) / "CONTROL"
            cdir.mkdir()
            pins = wr.load_pins(write_sample_pins(cdir))
            dash = wr.build_dashboard_markdown(cdir, pins)
            self.assertIn("Retired Work-Order Readiness Dashboard", dash)
            self.assertNotIn("WAITING_DEPS", dash)
            self.assertNotIn("STALE", dash)
            reg = cdir / "active_work_orders.md"
            original = "# Header\n\nIntro\n\n## FIFO\nKeep the queue.\n"
            reg.write_text(original, encoding="utf-8")
            self.assertEqual(wr.inject_dashboard_into_register(reg, dash), original)

    def test_migration_cutoff_grandfathers_only_existing_unstructured_work_orders(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = pathlib.Path(tmp) / "CONTROL"
            cdir.mkdir()
            pins = wr.load_pins(write_sample_pins(cdir))
            pins["legacy_cutoff_id"] = 70038

            historical = cdir / "WO70038.md"
            historical.write_text(
                "# WO70038 — Historical report\\n\\n"
                "**Status:** CLOSED\\n**Priority:** P1\\n**Owner:** legacy-owner\\n",
                encoding="utf-8",
            )
            new_unstructured = cdir / "WO70039.md"
            new_unstructured.write_text(
                "# WO70039 — New report missing metadata\\n\\n"
                "**Status:** CLOSED\\n**Priority:** P1\\n**Owner:** new-owner\\n",
                encoding="utf-8",
            )

            errs = wr.validate_repo(cdir, pins)
            self.assertFalse(any("WO70038.md" in e for e in errs), msg="Existing baseline WO should remain legacy")
            self.assertTrue(
                any("WO70039.md: missing required" in e for e in errs),
                msg=f"New unstructured WO must fail strict validation: {errs}",
            )

            forced = wr.validate_repo(cdir, pins, changed_files=["WO70038.md"])
            self.assertTrue(
                any("WO70038.md: missing required" in e for e in forced),
                msg="Editing a grandfathered legacy WO must force v4 metadata validation",
            )

    def test_transferred_and_standalone_work_orders_validate_without_lane_id_coupling(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = pathlib.Path(tmp) / "CONTROL"
            cdir.mkdir()
            pins = wr.load_pins(write_sample_pins(cdir))
            pins["lanes"]["reserve"] = {
                "min_id": 90000, "max_id": 90033, "description": "Historical reserve"
            }
            pins["lanes"]["standalone"] = {
                "min_id": 90034, "max_id": 99999, "description": "Standalone coordinator work"
            }

            # WO90024 retains its AI Studio owner lane but was assigned a reserve ID.
            (cdir / "WO90024.md").write_text(wr.render_init_wo(
                wo_id="WO90024", title="Transferred coordinator work",
                lane="aistudio", owner="aistudio-sh705x-worker1",
                priority="P1", depends_on=[], branch="main", status="CLOSED",
            ), encoding="utf-8")

            # WO90037 is active coordinator work and is deliberately outside worker FIFOs.
            (cdir / "WO90037.md").write_text(wr.render_init_wo(
                wo_id="WO90037", title="Standalone target investigation",
                lane="standalone", owner="chatgpt-coordinator",
                priority="P1", depends_on=[], branch="main", status="IN_PROGRESS",
            ), encoding="utf-8")

            queue = {"schema": "wo-queue-v1", "queues": []}
            (cdir / "active_work_orders.md").write_text(
                "# Active register\n\n"
                "<!-- WO_QUEUE_DATA_START -->\n"
                + json.dumps(queue, indent=2)
                + "\n<!-- WO_QUEUE_DATA_END -->\n",
                encoding="utf-8",
            )

            errors = wr.validate_repo(cdir, pins)
            self.assertEqual(errors, [], msg=f"Unexpected validation errors: {errors}")

            records = wr.load_all_wos(cdir, pins)
            by_id = {record.wo_id: record for record in records}
            self.assertEqual(wr.effective_queue_state(by_id["WO90037"], by_id), ("ACTIVE", []))
            self.assertEqual(wr.compute_next_id(cdir, pins, "standalone"), 90038)

    def test_closed_historical_metadata_preserves_high_worker_slot_and_unknowns(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = pathlib.Path(tmp) / "CONTROL"
            cdir.mkdir()
            pins = wr.load_pins(write_sample_pins(cdir))

            # Preserve the exact source-authored HIGH priority and Worker 1 slot.
            (cdir / "WO70132.md").write_text(wr.render_init_wo(
                wo_id="WO70132", title="Historical Worker 1 administrative record",
                lane="worker1", owner="Worker 1", priority="HIGH",
                depends_on=[], branch="main", status="CLOSED",
            ), encoding="utf-8")

            # No priority or execution lane was stated: preserve both as unknown,
            # rather than fabricating a P-level or a worker environment.
            rendered = wr.render_init_wo(
                wo_id="WO70135", title="Historical bounded technical report",
                lane="legacy", owner="Worker 1", priority="P1",
                depends_on=[], branch="main", status="CLOSED",
            )
            match = wr.META_RE.search(rendered)
            metadata = json.loads(match.group(1))
            metadata["priority"] = None
            rendered = rendered[:match.start(1)] + json.dumps(metadata, indent=2) + rendered[match.end(1):]
            (cdir / "WO70135.md").write_text(rendered, encoding="utf-8")

            errors = wr.validate_repo(cdir, pins)
            self.assertEqual(errors, [], msg=f"Unexpected validation errors: {errors}")
            records = {r.wo_id: r for r in wr.load_all_wos(cdir, pins)}
            self.assertEqual(records["WO70132"].priority, "HIGH")
            self.assertEqual(records["WO70132"].lane, "worker1")
            self.assertEqual(records["WO70135"].priority, "")
            self.assertEqual(records["WO70135"].lane, "legacy")

    def test_discover_open_includes_unqueued_standalone_and_legacy_candidates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = pathlib.Path(tmp) / "CONTROL"
            cdir.mkdir()
            pins = wr.load_pins(write_sample_pins(cdir))
            pins["lanes"]["standalone"] = {
                "min_id": 90000, "max_id": 99999, "description": "Standalone"
            }

            (cdir / "WO90037.md").write_text(wr.render_init_wo(
                wo_id="WO90037", title="Standalone coordinator investigation",
                lane="standalone", owner="chatgpt-coordinator", priority="P1",
                depends_on=[], branch="main", status="IN_PROGRESS",
            ), encoding="utf-8")
            (cdir / "WO90036.md").write_text(wr.render_init_wo(
                wo_id="WO90036", title="Completed coordinator investigation",
                lane="standalone", owner="chatgpt-coordinator", priority="P1",
                depends_on=[], branch="main", status="CLOSED",
            ), encoding="utf-8")
            (cdir / "WO70038.md").write_text(
                "# WO70038 — Legacy blocked report\n\n"
                "**Status:** BLOCKED\n**Owner:** Worker 2\n",
                encoding="utf-8",
            )

            discovered = wr.discover_nonclosed_work_orders(cdir, pins)
            self.assertEqual([r.wo_id for r in discovered], ["WO70038", "WO90037"])
            report = wr.render_nonclosed_work_orders(cdir, pins)
            self.assertIn("## Structured non-closed work orders", report)
            self.assertIn("## Legacy/unstructured non-closed records", report)
            self.assertIn("WO90037", report)
            self.assertIn("IN_PROGRESS", report)
            self.assertIn("WO70038", report)
            self.assertLess(report.index("WO90037"), report.index("WO70038"))
            self.assertIn("Historical text-derived states are not assumed", report)
            self.assertNotIn("WO90036", report)
            self.assertIn("not a second queue", report)
            self.assertIn("\n| Work order |", report)
            self.assertTrue(report.endswith("\n"))

    def test_discover_open_cli_command(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = pathlib.Path(tmp) / "CONTROL"
            cdir.mkdir()
            pins_path = write_sample_pins(cdir)
            pins = wr.load_pins(pins_path)
            pins["lanes"]["standalone"] = {
                "min_id": 90000, "max_id": 99999, "description": "Standalone"
            }
            pins_path.write_text(json.dumps(pins, indent=2), encoding="utf-8")
            (cdir / "WO90037.md").write_text(wr.render_init_wo(
                wo_id="WO90037", title="Standalone coordinator investigation",
                lane="standalone", owner="chatgpt-coordinator", priority="P1",
                depends_on=[], branch="main", status="IN_PROGRESS",
            ), encoding="utf-8")

            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                result = wr.main([
                    "--control-dir", str(cdir),
                    "--pins", str(pins_path),
                    "discover-open",
                ])
            self.assertEqual(result, 0)
            self.assertIn("WO90037", output.getvalue())
            self.assertIn("\n| Work order |", output.getvalue())
            self.assertTrue(output.getvalue().endswith("\n"))

    def test_real_repository_wos_parse_and_validate_cleanly(self) -> None:
        real_control = wr.DEFAULT_CONTROL_DIR
        real_pins = wr.load_pins(wr.DEFAULT_PINS_PATH)
        errs = wr.validate_repo(real_control, real_pins)
        self.assertEqual(errs, [], msg=f"Unexpected validation errors: {errs}")
        d1 = wr.build_dashboard_markdown(real_control, real_pins)
        d2 = wr.build_dashboard_markdown(real_control, real_pins)
        self.assertEqual(d1, d2)



    def _write_live_queue(self, control_dir: pathlib.Path, work_orders: list[str]) -> None:
        queue = {
            "schema": "wo-queue-v1",
            "queues": [{
                "slot": "Worker 3",
                "owner": "aistudio-worker-3",
                "lane": "aistudio",
                "work_orders": work_orders,
            }],
        }
        (control_dir / "active_work_orders.md").write_text(
            "# Active register\n\n<!-- WO_QUEUE_DATA_START -->\n"
            + json.dumps(queue, indent=2)
            + "\n<!-- WO_QUEUE_DATA_END -->\n",
            encoding="utf-8",
        )

    def test_fifo_validates_assignment_without_dependency_readiness(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = pathlib.Path(tmp) / "CONTROL"
            cdir.mkdir()
            pins = wr.load_pins(write_sample_pins(cdir))
            (cdir / "WO65163.md").write_text(
                "# WO65163 — Legacy prerequisite\n\n**Status:** CLOSED\n**Priority:** P1\n**Owner:** legacy-owner\n",
                encoding="utf-8",
            )
            (cdir / "WO70039.md").write_text(wr.render_init_wo(
                wo_id="WO70039", title="First FIFO task", lane="aistudio",
                owner="aistudio-worker-3", priority="P1", scope=["docs-only"],
                depends_on=["WO65163"], branch="main", claimed_at="", status="RESERVED",
            ), encoding="utf-8")
            (cdir / "WO70040.md").write_text(wr.render_init_wo(
                wo_id="WO70040", title="Dependent FIFO task", lane="aistudio",
                owner="aistudio-worker-3", priority="P1", scope=["non-locking"],
                depends_on=["WO70039"], branch="main", claimed_at="", status="RESERVED",
            ), encoding="utf-8")
            self._write_live_queue(cdir, ["WO70039", "WO70040"])
            self.assertEqual(wr.validate_repo(cdir, pins), [])
            dash = wr.build_dashboard_markdown(cdir, pins)
            self.assertIn("Retired Work-Order Readiness Dashboard", dash)
            self.assertNotIn("WAITING_DEPS", dash)

    def test_missing_dependency_reference_is_reported_without_readiness_dashboard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = pathlib.Path(tmp) / "CONTROL"
            cdir.mkdir()
            pins = wr.load_pins(write_sample_pins(cdir))
            (cdir / "WO70039.md").write_text(wr.render_init_wo(
                wo_id="WO70039", title="Missing dependency task", lane="aistudio",
                owner="aistudio-worker-3", priority="P1", scope=["docs-only"],
                depends_on=["WO79999"], branch="main", claimed_at="", status="RESERVED",
            ), encoding="utf-8")
            self._write_live_queue(cdir, ["WO70039"])
            errors = wr.validate_repo(cdir, pins)
            self.assertTrue(any("WO70039.md: missing dependency WO79999" in error for error in errors), msg=errors)
            dash = wr.build_dashboard_markdown(cdir, pins)
            self.assertNotIn("MISSING_DEPS", dash)

    def test_fifo_rejects_duplicate_and_misowned_work_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = pathlib.Path(tmp) / "CONTROL"
            cdir.mkdir()
            pins = wr.load_pins(write_sample_pins(cdir))
            (cdir / "WO70039.md").write_text(wr.render_init_wo(
                wo_id="WO70039", title="Misowned task", lane="aistudio",
                owner="aistudio-worker-1", priority="P1", scope=["docs-only"],
                depends_on=[], branch="main", claimed_at="", status="RESERVED",
            ), encoding="utf-8")
            queue = {
                "schema": "wo-queue-v1",
                "queues": [
                    {"slot": "Worker 3", "owner": "aistudio-worker-3", "lane": "aistudio", "work_orders": ["WO70039"]},
                    {"slot": "Worker 2", "owner": "aistudio-worker-2", "lane": "aistudio", "work_orders": ["WO70039"]},
                ],
            }
            (cdir / "active_work_orders.md").write_text(
                "<!-- WO_QUEUE_DATA_START -->\n" + json.dumps(queue) + "\n<!-- WO_QUEUE_DATA_END -->\n",
                encoding="utf-8",
            )
            # The retired FIFO helper can still describe legacy inconsistencies,
            # but the protected file is not an assignment/claim gate.
            legacy_diagnostics = wr.validate_live_queues(cdir, pins, wr.load_all_wos(cdir, pins))
            joined = "\n".join(legacy_diagnostics)
            self.assertIn("owner mismatch", joined)
            self.assertIn("already assigned", joined)
            self.assertEqual(wr.validate_repo(cdir, pins), [])

    def test_claimed_work_order_is_not_blocked_by_dependency_readiness_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = pathlib.Path(tmp) / "CONTROL"
            cdir.mkdir()
            pins = wr.load_pins(write_sample_pins(cdir))
            (cdir / "WO70039.md").write_text(wr.render_init_wo(
                wo_id="WO70039", title="Claimed task", lane="aistudio",
                owner="aistudio-worker-3", priority="P1", scope=["docs-only"],
                depends_on=["WO70040"], branch="main",
                claimed_at="2026-11-21T00:00:00Z", status="CLAIMED",
            ), encoding="utf-8")
            (cdir / "WO70040.md").write_text(wr.render_init_wo(
                wo_id="WO70040", title="Open prerequisite", lane="aistudio",
                owner="aistudio-worker-3", priority="P1", scope=["non-locking"],
                depends_on=[], branch="main", claimed_at="", status="RESERVED",
            ), encoding="utf-8")
            self._write_live_queue(cdir, ["WO70039"])
            self.assertEqual(wr.validate_repo(cdir, pins), [])

    def test_worker_can_self_clear_resolved_blocker_without_manager_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = pathlib.Path(tmp) / "CONTROL"
            cdir.mkdir()
            pins = wr.load_pins(write_sample_pins(cdir))
            (cdir / "WO65200.md").write_text(
                wr.render_init_wo(
                    wo_id="WO65200", title="Closed prerequisite", lane="git-1",
                    owner="git-worker-1", priority="P1", scope=["docs-only"],
                    depends_on=[], branch="main", claimed_at="2026-11-21T00:00:00Z",
                    status="CLOSED",
                ), encoding="utf-8")
            (cdir / "WO70039.md").write_text(wr.render_init_wo(
                wo_id="WO70039", title="Resolved blocker", lane="aistudio",
                owner="aistudio-worker-3", priority="P1", scope=["docs-only"],
                depends_on=["WO65200"], branch="main", claimed_at="", status="BLOCKED",
            ) + "\n\n## Exception resolution\n\n- Resolution: prerequisite verified; stop cleared.\n",
                encoding="utf-8")
            self._write_live_queue(cdir, ["WO70039"])
            records = wr.load_all_wos(cdir, pins)
            by_id = {r.wo_id: r for r in records}
            self.assertEqual(wr.effective_queue_state(by_id["WO70039"], by_id)[0], "BLOCKED")
            (cdir / "WO70039.md").write_text(wr.render_init_wo(
                wo_id="WO70039", title="Resolved blocker", lane="aistudio",
                owner="aistudio-worker-3", priority="P1", scope=["docs-only"],
                depends_on=["WO65200"], branch="main", claimed_at="", status="RESERVED",
            ), encoding="utf-8")
            records = wr.load_all_wos(cdir, pins)
            by_id = {r.wo_id: r for r in records}
            self.assertEqual(wr.effective_queue_state(by_id["WO70039"], by_id)[0], "READY")

    def test_new_work_order_template_uses_only_simple_metadata(self) -> None:
        rendered = wr.render_init_wo(
            wo_id="WO70001",
            title="Simple open task",
            lane="aistudio",
            owner="",
            priority="P1",
            depends_on=["WO70000"],
            branch="feature/ignored",
            claimed_at="2026-11-21T19:00:00Z",
            scope=["0xE904"],
        )
        meta_text = rendered.split("<!-- WO_META_START -->", 1)[1].split("<!-- WO_META_END -->", 1)[0]
        meta = json.loads(meta_text)
        self.assertEqual(meta["status"], "OPEN")
        self.assertEqual(meta["owner"], "")
        self.assertNotIn("RESERVED", wr.NEW_WO_STATUSES)
        self.assertNotIn("CLAIMED", wr.NEW_WO_STATUSES)
        self.assertEqual(meta["depends_on"], ["WO70000"])
        self.assertEqual(meta["branch"], "main")
        self.assertNotIn("claimed_at", meta)
        self.assertNotIn("lease_hours", meta)
        self.assertNotIn("target_scope", meta)
        self.assertNotIn("Claimed:", rendered)
        self.assertNotIn("Target Scope:", rendered)
    def test_open_work_order_is_ownerless_and_discoverable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = pathlib.Path(tmp) / "CONTROL"
            cdir.mkdir()
            pins = wr.load_pins(write_sample_pins(cdir))
            (cdir / "WO90048.md").write_text(wr.render_init_wo(
                wo_id="WO90048", title="Open claimable task", lane="aistudio",
                owner="", priority="P1", depends_on=[], branch="main",
            ), encoding="utf-8")
            self.assertEqual(wr.validate_repo(cdir, pins), [])
            found = wr.discover_nonclosed_work_orders(cdir, pins)
            self.assertEqual([(r.wo_id, r.status, r.owner) for r in found],
                             [("WO90048", "OPEN", "")])
            report = wr.render_nonclosed_work_orders(cdir, pins)
            self.assertIn("OPEN and legacy RESERVED records are claimable", report)
            self.assertIn("WO90048", report)

    def test_open_work_order_rejects_a_preassigned_owner(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = pathlib.Path(tmp) / "CONTROL"
            cdir.mkdir()
            pins = wr.load_pins(write_sample_pins(cdir))
            (cdir / "WO90048.md").write_text(wr.render_init_wo(
                wo_id="WO90048", title="Incorrectly preclaimed task", lane="aistudio",
                owner="worker-a", priority="P1", depends_on=[], branch="main",
            ), encoding="utf-8")
            errors = wr.validate_repo(cdir, pins)
            self.assertTrue(any("OPEN work orders must have an empty owner" in e for e in errors),
                            msg=errors)

    def test_tier_a_record_only_open_work_order_may_keep_local_executor_owner(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = pathlib.Path(tmp) / "CONTROL"
            cdir.mkdir()
            pins = wr.load_pins(write_sample_pins(cdir))
            (cdir / "WO90150.md").write_text(wr.render_init_wo(
                wo_id="WO90150", title="Tier-A trace", lane="aistudio",
                owner="worker-a-record-only", priority="P2", depends_on=[], status="OPEN",
            ), encoding="utf-8")
            self.assertEqual(wr.validate_repo(cdir, pins), [])

    def test_tier_b_open_work_order_still_requires_empty_owner(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = pathlib.Path(tmp) / "CONTROL"
            cdir.mkdir()
            pins = wr.load_pins(write_sample_pins(cdir))
            (cdir / "WO90221.md").write_text(wr.render_init_wo(
                wo_id="WO90221", title="Tier-B task", lane="standalone",
                owner="worker-a", priority="P0", depends_on=[], status="OPEN",
            ), encoding="utf-8")
            errors = wr.validate_repo(cdir, pins)
            self.assertTrue(any("OPEN work orders must have an empty owner" in e for e in errors),
                            msg=errors)

    def test_in_progress_claim_requires_a_concrete_owner(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = pathlib.Path(tmp) / "CONTROL"
            cdir.mkdir()
            pins = wr.load_pins(write_sample_pins(cdir))
            (cdir / "WO90048.md").write_text(wr.render_init_wo(
                wo_id="WO90048", title="Claim must identify executor", lane="aistudio",
                owner="", priority="P1", depends_on=[], branch="main", status="IN_PROGRESS",
            ), encoding="utf-8")
            errors = wr.validate_repo(cdir, pins)
            self.assertTrue(any("ambiguous or missing" in e and "owner" in e for e in errors), msg=errors)


    def test_stale_legacy_fifo_does_not_gate_open_claims(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = pathlib.Path(tmp) / "CONTROL"
            cdir.mkdir()
            pins = wr.load_pins(write_sample_pins(cdir))
            (cdir / "WO90054.md").write_text(wr.render_init_wo(
                wo_id="WO90054", title="Open task", lane="aistudio",
                owner="", priority="P1", depends_on=[], status="OPEN",
            ), encoding="utf-8")
            stale = {
                "schema": "wo-queue-v1",
                "queues": [
                    {"slot": "Old Worker", "owner": "former-worker", "lane": "git-1",
                     "work_orders": ["WO90054"]},
                ],
            }
            (cdir / "active_work_orders.md").write_text(
                "<!-- WO_QUEUE_DATA_START -->\n" + json.dumps(stale)
                + "\n<!-- WO_QUEUE_DATA_END -->\n",
                encoding="utf-8",
            )
            self.assertEqual(wr.validate_repo(cdir, pins), [])


    def test_archived_closed_work_order_resolves_live_dependency_without_becoming_live_candidate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = pathlib.Path(tmp) / "CONTROL"
            archive = cdir / "ARCHIVE" / "2026-12-05" / "closed"
            archive.mkdir(parents=True)
            pins = wr.load_pins(write_sample_pins(cdir))
            (archive / "WO70001.md").write_text(wr.render_init_wo(
                wo_id="WO70001", title="Archived prerequisite", lane="aistudio",
                owner="worker-archive", priority="P1", depends_on=[], status="CLOSED",
            ), encoding="utf-8")
            (cdir / "WO70002.md").write_text(wr.render_init_wo(
                wo_id="WO70002", title="Live dependent", lane="aistudio",
                owner="", priority="P1", depends_on=["WO70001"], status="OPEN",
            ), encoding="utf-8")
            records = wr.load_all_wos(cdir, pins)
            by_id = {record.wo_id: record for record in records}
            self.assertIn("WO70001", by_id)
            self.assertEqual(wr.effective_queue_state(by_id["WO70002"], by_id), ("OPEN", []))
            self.assertEqual([record.wo_id for record in wr.discover_nonclosed_work_orders(cdir, pins)],
                             ["WO70002"])
            self.assertEqual(wr.validate_repo(cdir, pins), [])

    def test_nonclosed_archived_work_order_stays_discoverable_and_fails_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = pathlib.Path(tmp) / "CONTROL"
            archive = cdir / "ARCHIVE" / "2026-12-05" / "closed"
            archive.mkdir(parents=True)
            pins = wr.load_pins(write_sample_pins(cdir))
            (archive / "WO70003.md").write_text(wr.render_init_wo(
                wo_id="WO70003", title="Incorrectly archived active report",
                lane="aistudio", owner="worker-active", priority="P1",
                depends_on=[], status="IN_PROGRESS",
            ), encoding="utf-8")
            candidates = wr.discover_nonclosed_work_orders(cdir, pins)
            self.assertEqual([record.wo_id for record in candidates], ["WO70003"])
            errors = wr.validate_repo(cdir, pins)
            self.assertTrue(any("archived work-order reports must be CLOSED" in error
                                for error in errors), msg=errors)

    def test_archived_work_order_id_is_not_reused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = pathlib.Path(tmp) / "CONTROL"
            archive = cdir / "ARCHIVE" / "2026-12-05"
            archive.mkdir(parents=True)
            pins = wr.load_pins(write_sample_pins(cdir))
            (archive / "WO80001.md").write_text(wr.render_init_wo(
                wo_id="WO80001", title="Archived historical ID", lane="git-2",
                owner="worker-archive", priority="P1", depends_on=[], status="CLOSED",
            ), encoding="utf-8")
            self.assertEqual(wr.compute_next_id(cdir, pins, "git-2"), 80002)

    def test_duplicate_work_order_id_across_live_and_archive_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cdir = pathlib.Path(tmp) / "CONTROL"
            archive = cdir / "ARCHIVE" / "2026-12-05"
            archive.mkdir(parents=True)
            pins = wr.load_pins(write_sample_pins(cdir))
            for path, status, owner in [
                (cdir / "WO70004.md", "OPEN", ""),
                (archive / "WO70004.md", "CLOSED", "worker-archive"),
            ]:
                path.write_text(wr.render_init_wo(
                    wo_id="WO70004", title="Duplicate identity", lane="aistudio",
                    owner=owner, priority="P1", depends_on=[], status=status,
                ), encoding="utf-8")
            errors = wr.validate_repo(cdir, pins)
            self.assertTrue(any("Duplicate WO ID WO70004" in error for error in errors),
                            msg=errors)


if __name__ == "__main__":
    unittest.main()
