#!/usr/bin/env python3
"""Tests for tools/reorg_archive_sweep.py and tools/packet_slicer.py."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import packet_slicer, reorg_archive_sweep  # noqa: E402


class TestReorgAndPacketSlicer(unittest.TestCase):
    def test_reorg_keeps_referenced_and_active_wos_at_root(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            ctrl = tmp / "CONTROL"
            ev = tmp / "EVIDENCE"
            tools_d = tmp / "tools"
            ctrl.mkdir()
            ev.mkdir()
            tools_d.mkdir()

            (ctrl / "registry_pins.json").write_text('{"lanes":{}}', encoding="utf-8")
            (ctrl / "WO10001.md").write_text("# WO10001 — Old closed\n**Status:** CLOSED\n", encoding="utf-8")
            (ctrl / "WO10002.md").write_text("# WO10002 — Ref closed\n**Status:** CLOSED\n", encoding="utf-8")
            (ctrl / "WO90271.md").write_text("# WO90271 — Active\n**Status:** IN_PROGRESS\n", encoding="utf-8")
            (tools_d / "ref.py").write_text('REF = "CONTROL/WO10002.md"; EV = "EVIDENCE/keep_me.md"\n', encoding="utf-8")

            (ev / "old_unref.md").write_text("unused\n", encoding="utf-8")
            (ev / "keep_me.md").write_text("referenced\n", encoding="utf-8")
            (ev / "EL19A_MR18_MR20_KEEP.md").write_text("active prefix\n", encoding="utf-8")
            (ev / "pinned.bin").write_bytes(b"\x00\x01")

            plan = reorg_archive_sweep.plan_reorg(tmp, date_tag="2026-12-13")
            moved_ctrl = {src for src, _dst in plan["control_moves"]}
            moved_ev = {src for src, _dst in plan["evidence_moves"]}
            self.assertEqual(moved_ctrl, {"CONTROL/WO10001.md"})
            self.assertEqual(moved_ev, {"EVIDENCE/old_unref.md"})

            res = reorg_archive_sweep.apply_reorg(tmp, plan)
            self.assertEqual(res["moved_control"], 1)
            self.assertEqual(res["moved_evidence"], 1)
            self.assertTrue((ctrl / "ARCHIVE/2026-12-13/WO10001.md").exists())
            self.assertTrue((ev / "ARCHIVE/2026-12-13/old_unref.md").exists())
            self.assertTrue((ctrl / "WO10002.md").exists())
            self.assertTrue((ev / "keep_me.md").exists())

    def test_packet_slicer_stays_under_8kb_limit(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            res = packet_slicer.build_packets(out_dir=out, max_bytes=7800)
            self.assertGreater(res["total_packets"], 0)
            self.assertLessEqual(res["max_packet_bytes"], 7800)
            self.assertTrue((out / "INDEX.md").exists())

    def test_packet_slicer_rejects_unrecognized_custom_v22_join_schema(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            bad_tsv = tmp / "wrong_v22_join.tsv"
            bad_tsv.write_text("table_addr\ttable_hex\tquery_resolved_flag\n0x0A0F2\t0x0A0F2\tTrue\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                packet_slicer.build_packets(v22_join_path=bad_tsv, out_dir=tmp / "packets")


if __name__ == "__main__":
    unittest.main()
