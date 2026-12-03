#!/usr/bin/env python3
"""Synthetic tests for caller-entry CFG batch state and memory-event retention."""
from __future__ import annotations
import pathlib
import sys
import unittest

TOOLS_DIR = pathlib.Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from export_reader_trace_batch import attach_caller_entry_cfg_states, build_function_entry_index
from reader_trace_static_flow_adapter import _build_cfg_state_alternatives


class CallerEntryBatchTests(unittest.TestCase):
    def setUp(self):
        self.code_lines = [
            (0x100, b"\x00\x09", "nop", "", "sub_100", "sub_100"),
            (0x102, b"\x00\x09", "nop", "", "sub_100", ""),
            (0x108, b"\x4E\x0B", "jsr @r0", "", "sub_100", ""),
            (0x10A, b"\x00\x09", "nop", "", "sub_100", ""),
            (0x200, b"\x00\x09", "nop", "", "sub_200", "sub_200"),
            (0x208, b"\x4E\x0B", "jsr @r0", "", "sub_200", ""),
        ]

    def state(self, pc):
        event = {"pc": pc - 4, "access": "read", "ea": "FFFF84B8", "width": 2}
        return {
            "path_variant_id": "path-%05X" % pc, "state_id": "state-%05X" % pc,
            "caller_entry_pc": 0x100, "block_id": "blk-%05X" % pc, "call_pc": pc,
            "predecessor_block_id": "blk-%05X" % (pc - 8), "incoming_edge_id": None,
            "branch_condition_node": None, "is_back_edge": False,
            "path_status": "bounded_path_observation", "path_basis": "derived",
            "path_confidence": "high", "merge_id": None, "merge_at_pc": None,
            "merge_resolution_status": "not_a_merge", "merge_confidence": "not_applicable",
            "helper_ea": 0x40, "helper_resolution_status": "resolved",
            "helper_entry_status": "modeled_after_delay_slot",
            "pre_delay_slot_registers": {"R4": 0x1234},
            "pre_delay_slot_origins": {"R4": "literal_pool@0x80"},
            "helper_entry_registers": {"R4": 0x1234},
            "helper_entry_origins": {"R4": "literal_pool@0x80"},
            "delay_slot_written_registers": [], "delay_slot": {"pc": pc + 2, "status": "present"},
            "pre_call_memory_events": [event], "delay_slot_memory_events": [],
            "memory_events": [event], "evidence_refs": ["ev:cfg-backend-decode"],
        }

    def test_function_entry_index(self):
        functions, entries = build_function_entry_index(self.code_lines)
        self.assertEqual(functions[0x108], "sub_100")
        self.assertEqual(entries["sub_100"], 0x100)
        self.assertEqual(entries["sub_200"], 0x200)

    def test_cfg_starts_at_entry_and_filters_exact_call_pc(self):
        seen = []
        def fake_builder(rom, entry, **kwargs):
            seen.append(entry)
            return {"call_site_states": [self.state(0x108), self.state(0x10A)]}
        rows = [{"call_pc": "0x00108"}, {"call_pc": "0x00108"}]
        summary = attach_caller_entry_cfg_states(b"\x00" * 0x300, rows, self.code_lines, cfg_builder=fake_builder)
        self.assertEqual(seen, [0x100])
        self.assertEqual(rows[0]["caller_function"], "sub_100")
        self.assertEqual(rows[0]["caller_entry_pc"], "0x00100")
        self.assertEqual(len(rows[0]["cfg_state_alternatives"]), 1)
        self.assertEqual(rows[0]["cfg_state_alternatives"][0]["caller_entry_pc"], 0x100)
        self.assertEqual(summary["exact_call_sites_resolved"], 2)

    def test_unmapped_call_is_unavailable(self):
        rows = [{"call_pc": "0x00099"}]
        summary = attach_caller_entry_cfg_states(
            b"\x00" * 0x300, rows, self.code_lines,
            cfg_builder=lambda *args, **kwargs: self.fail("CFG should not run without caller mapping"),
        )
        self.assertEqual(rows[0]["cfg_call_site_state_status"], "caller_function_unavailable")
        self.assertEqual(rows[0]["path_state_status"], "UNAVAILABLE_CFG_PATH_SPECIFIC_STATE")
        self.assertEqual(summary["exact_call_sites_resolved"], 0)

    def test_adapter_retains_memory_event_payloads(self):
        alternative = _build_cfg_state_alternatives([self.state(0x108)])[0]
        self.assertEqual(alternative["memory_event_count"], 1)
        self.assertEqual(alternative["pre_call_memory_events"][0]["access"], "read")
        self.assertEqual(alternative["delay_slot_memory_events"], [])
        self.assertEqual(alternative["memory_events"][0]["ea"], "FFFF84B8")


if __name__ == "__main__":
    unittest.main()
