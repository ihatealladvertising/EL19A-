#!/usr/bin/env python3
"""Tests for caller-entry CFG diagnostics and exact linear-flow evidence joins."""
from __future__ import annotations

import pathlib
import sys
import unittest

TOOLS_DIR = pathlib.Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from diagnose_reader_trace_caller_entry import (
    diagnose_cfg,
    join_linear_calls,
    serialize_linear_calls,
)


class CallerEntryDiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.code_lines = [
            (0x100, b"\x00\x09", "nop", "", "sub_100", "sub_100"),
            (0x102, b"\x4E\x0B", "jsr @r0", "", "sub_100", ""),
            (0x104, b"\x00\x09", "nop", "", "sub_100", ""),
        ]

    def test_cfg_diagnostic_starts_at_function_entry(self):
        seen = []
        def builder(rom, entry, **kwargs):
            seen.append(entry)
            return {
                "blocks": [{"instructions": [{"pc": 0x100}, {"pc": 0x102}]}],
                "call_site_states": [{"call_pc": 0x102}],
                "unknown_transitions": [],
                "unsupported_transitions": [],
                "boundaries": [],
                "merges": [],
            }
        rows = [{"call_pc": "0x00102"}]
        counts, functions = diagnose_cfg(b"\x00" * 0x200, rows, self.code_lines, cfg_builder=builder)
        self.assertEqual(seen, [0x100])
        self.assertEqual(rows[0]["caller_entry_pc"], "0x00100")
        self.assertEqual(rows[0]["caller_cfg_diagnostic"]["status"], "EXACT_CALL_SITE_STATE_REACHED")
        self.assertEqual(counts["exact_call_site_states"], 1)
        self.assertEqual(functions[0]["cfg_record_count"], 1)

    def test_cfg_diagnostic_recovers_post_rts_subroutine_without_inflating_primary(self):
        # Simulate one IDA symbol containing primary routine @ 0x100 (ends rts @ 0x102)
        # followed by a separate post-RTS stack-prologue subroutine @ 0x110 -> call @ 0x114.
        code_lines = [
            (0x100, b"\x4F\x22", "sts.l pr,@-r15", "", "sub_100", "sub_100"),
            (0x102, b"\x00\x0B", "rts", "", "sub_100", ""),
            (0x104, b"\x00\x09", "nop", "", "sub_100", ""),
            # 0x106..0x10E: pool gap or non-decoded gap before second prologue
            (0x110, b"\x2F\xC6", "mov.l r12,@-r15", "", "sub_100", "loc_110"),
            (0x112, b"\x4F\x22", "sts.l pr,@-r15", "", "sub_100", ""),
            (0x114, b"\x4E\x0B", "jsr @r0", "", "sub_100", ""),
            (0x116, b"\x00\x09", "nop", "", "sub_100", ""),
        ]
        entries_built = []

        def builder(rom, entry, **kwargs):
            entries_built.append(entry)
            if entry == 0x100:
                return {
                    "blocks": [{"instructions": [{"pc": 0x100}, {"pc": 0x102}, {"pc": 0x104}]}],
                    "call_site_states": [],
                    "unknown_transitions": [],
                    "unsupported_transitions": [],
                    "boundaries": [],
                    "merges": [],
                }
            if entry == 0x110:
                return {
                    "blocks": [{"instructions": [{"pc": 0x110}, {"pc": 0x112}, {"pc": 0x114}]}],
                    "call_site_states": [{"call_pc": 0x114}],
                    "unknown_transitions": [],
                    "unsupported_transitions": [],
                    "boundaries": [],
                    "merges": [],
                }
            raise AssertionError(f"unexpected CFG entry 0x{entry:X}")

        rows = [{"call_pc": "0x00114"}]
        counts, functions = diagnose_cfg(b"\x00" * 0x200, rows, code_lines, cfg_builder=builder)
        self.assertEqual(entries_built, [0x100, 0x110])
        self.assertEqual(rows[0]["caller_entry_pc"], "0x00100")
        self.assertEqual(rows[0]["entry_basis"], "post_rts_subroutine_entry")
        self.assertEqual(rows[0]["caller_subroutine_entry_pc"], "0x00110")
        self.assertEqual(rows[0]["caller_cfg_diagnostic"]["status"], "POST_RTS_SUBROUTINE_STATE_REACHED")
        self.assertEqual(rows[0]["caller_cfg_diagnostic"]["post_rts_entry_kind"], "post_rts_stack_prologue")
        # Strictly separated from primary function-entry reachability counts!
        self.assertEqual(counts["exact_call_site_states"], 0)
        self.assertEqual(counts["call_site_states_reached_from_entry"], 0)
        self.assertEqual(counts["post_rts_subroutine_exact_call_site_states"], 1)
        self.assertEqual(counts["post_rts_subroutine_reached_from_entry"], 1)
        self.assertEqual(functions[0]["post_rts_subroutine_exact_states"], 1)


    def test_cfg_diagnostic_uses_explicit_embedded_entry_override(self):
        seen = []

        def builder(rom, entry, **kwargs):
            seen.append(entry)
            return {
                "blocks": [{"instructions": [{"pc": 0x110}, {"pc": 0x114}]}],
                "call_site_states": [{"call_pc": 0x114}],
                "unknown_transitions": [],
                "unsupported_transitions": [],
                "boundaries": [],
                "merges": [],
            }

        rows = [{"call_pc": "0x00114"}]
        counts, functions = diagnose_cfg(
            b"\x00" * 0x200,
            rows,
            self.code_lines,
            cfg_builder=builder,
            caller_entry_overrides={0x114: ("loc_110", 0x110)},
        )
        self.assertEqual(seen, [0x110])
        self.assertEqual(rows[0]["caller_function"], "loc_110")
        self.assertEqual(rows[0]["caller_listing_function"], "")
        self.assertEqual(rows[0]["caller_entry_pc"], "0x00110")
        self.assertEqual(rows[0]["entry_basis"], "explicit_embedded_entry")
        self.assertEqual(rows[0]["caller_cfg_diagnostic"]["status"], "EXPLICIT_EMBEDDED_ENTRY_STATE_REACHED")
        self.assertEqual(counts["explicit_embedded_entry_reached"], 1)
        self.assertEqual(counts["explicit_embedded_entry_exact_call_site_states"], 1)
        self.assertEqual(counts["exact_call_site_states"], 0)
        self.assertEqual(functions[0]["explicit_embedded_entry_exact_states"], 1)

    def test_cfg_diagnostic_applies_entry_specific_block_budget_and_keeps_all_unknowns(self):
        seen = {}

        def builder(rom, entry, **kwargs):
            seen["entry"] = entry
            seen["max_blocks"] = kwargs["max_blocks"]
            return {
                "blocks": [{"instructions": [{"pc": 0x100}, {"pc": 0x102}]}],
                "call_site_states": [{"call_pc": 0x102}],
                "unknown_transitions": [
                    {"at_pc": 0x100, "reason": "unknown-a"},
                    {"at_pc": 0x102, "reason": "unknown-b"},
                    {"at_pc": 0x104, "reason": "unknown-c"},
                    {"at_pc": 0x106, "reason": "unknown-d"},
                ],
                "unsupported_transitions": [],
                "boundaries": [],
                "merges": [],
            }

        rows = [{"call_pc": "0x00102"}]
        diagnose_cfg(
            b"\x00" * 0x200,
            rows,
            self.code_lines,
            cfg_builder=builder,
            max_blocks=512,
            max_blocks_by_entry={0x100: 900},
        )
        self.assertEqual(seen, {"entry": 0x100, "max_blocks": 900})
        diag = rows[0]["caller_cfg_diagnostic"]
        self.assertEqual(len(diag["first_unknown_transitions"]), 3)
        self.assertEqual(len(diag["all_unknown_transitions"]), 4)
        self.assertEqual(diag["max_blocks"], 900)
        self.assertFalse(diag["at_block_cap"])

    def test_cfg_diagnostic_labels_unresolved_callee_return_as_candidate(self):
        def builder(rom, entry, **kwargs):
            self.assertTrue(kwargs["continue_after_unknown_callee"])
            return {
                "blocks": [{"instructions": [{"pc": 0x100}, {"pc": 0x102}]}],
                "call_site_states": [{
                    "call_pc": 0x102,
                    "path_status": "unresolved_callee_return_path",
                    "path_confidence": "unknown",
                    "path_basis": "unresolved",
                    "unresolved_callee_ancestry": True,
                }],
                "unknown_transitions": [],
                "unsupported_transitions": [],
                "boundaries": [],
                "merges": [],
            }
        rows = [{"call_pc": "0x00102"}]
        counts, _ = diagnose_cfg(
            b"\x00" * 0x200, rows, self.code_lines,
            cfg_builder=builder, continue_after_unknown_callee=True,
        )
        self.assertEqual(rows[0]["caller_cfg_diagnostic"]["status"],
                         "CALL_SITE_STATE_REACHED_WITH_UNRESOLVED_CALLEE_RETURN")
        self.assertEqual(counts["exact_call_site_states"], 0)
        self.assertEqual(counts["call_site_states_reached_from_entry"], 1)
        self.assertEqual(counts["candidate_call_site_states_after_unresolved_callee_return"], 1)

    def test_cfg_diagnostic_passes_pinned_indirect_call_targets(self):
        seen = {}
        target_map = {
            0x102: {
                "target_ea": 0x22E7C,
                "caller_function": "sub_100",
                "evidence_refs": ["ev:lst-stage16"],
            },
        }
        def builder(rom, entry, **kwargs):
            seen.update(kwargs.get("indirect_call_targets_by_pc") or {})
            return {
                "blocks": [{"instructions": [{"pc": 0x100}, {"pc": 0x102}]}],
                "call_site_states": [{"call_pc": 0x102}],
                "unknown_transitions": [],
                "unsupported_transitions": [],
                "boundaries": [],
                "merges": [],
            }
        rows = [{"call_pc": "0x00102"}]
        diagnose_cfg(
            b"\x00" * 0x200, rows, self.code_lines,
            cfg_builder=builder, indirect_call_targets=target_map,
        )
        self.assertEqual(seen, target_map)

    def test_linear_serialization_preserves_query_and_downstream_readers(self):
        readers = {
            int("FFFF84B8", 16): [(0x2F0, "sub_2F0")],
            int("FFFF84BC", 16): [(0x300, "sub_300")],
        }
        calls = {
            0x0A000: [{
                "reader_pc": 0x102,
                "func": "sub_100",
                "helper": "sub_22CB8",
                "q_inputs": ["r5<-FFFF84B8"],
                "dests": [(int("FFFF84BC", 16), "w", 0x120, "mov.w r0,@r1", True)],
            }]
        }
        rows = serialize_linear_calls(calls, readers)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["query_inputs"][0]["ram_sources"][0]["reader_sites"][0]["read_pc"], "0x002F0")
        self.assertEqual(rows[0]["destinations"][0]["downstream_reader_sites"][0]["read_pc"], "0x00300")
        self.assertEqual(rows[0]["destinations"][0]["width"], "w")
        self.assertFalse(rows[0]["path_sensitive"])
        self.assertFalse(rows[0]["is_target_proof"])

    def test_linear_join_is_exact_and_preserves_duplicate_rows(self):
        match = {
            "target_ea": "0x0A000", "call_pc": "0x00102",
            "caller_function": "sub_100", "helper": "sub_22CB8",
            "query_inputs": [{"expression": "r5<-FFFF84B8"}],
            "destinations": [{"ram_ea": "FFFF84BC", "tainted": True}],
            "evidence_class": "linear_static_flow_corroboration",
            "path_sensitive": False, "is_target_proof": False,
        }
        records = [
            {"target_ea": "0x0A000", "call_pc": "0x00000102"},
            {"target_ea": "0x0A000", "call_pc": "0x00000104"},
        ]
        counts = join_linear_calls(records, [match, match])
        self.assertEqual(counts["records_with_exact_linear_match"], 1)
        self.assertEqual(counts["exact_linear_match_rows"], 2)
        self.assertEqual(counts["query_input_rows"], 2)
        self.assertEqual(counts["tainted_destination_rows"], 2)
        self.assertEqual(len(records[0]["linear_static_flow_matches"]), 2)
        self.assertEqual(records[1]["linear_static_flow_status"], "NO_EXACT_LINEAR_TRACE_MATCH")


if __name__ == "__main__":
    unittest.main()
