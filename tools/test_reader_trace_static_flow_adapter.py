#!/usr/bin/env python3
"""Synthetic tests for exact per-call static-flow graph enrichment."""
from __future__ import annotations

import copy
import hashlib
import json
import pathlib
import sys
import tempfile
import unittest

TOOLS_DIR = pathlib.Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from reader_trace_graph import validate_trace_graph
from reader_trace_static_flow_adapter import (
    StaticFlowAdapterError,
    build_static_flow_call_document,
    canonical_static_flow_json,
    merge_per_call_static_flow,
    static_flow_document_sha256,
    write_static_flow_call_document,
    proven_helper_effects_for_rom,
    proven_indirect_call_targets_for_rom,
    proven_indirect_jump_targets_for_rom,
    resolve_helper_effect,
)

REPO_ROOT = TOOLS_DIR.parent
FIXTURE = REPO_ROOT / "EVIDENCE" / "READER_TRACE_V0_1" / "EL19A_F501_0F10E.reader_trace.json"
ROM_SHA = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"
LISTING_SHA = "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549"
LISTING_PATH = (
    "EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip"
    "#EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst"
)


def load_graph(name="EL19A_F501_0F10E.reader_trace.json"):
    return json.loads((FIXTURE.parent / name).read_text(encoding="utf-8"))


def raw_calls(*, first_tainted=True, second_call=True, first_helper="sub_22E10"):
    calls = [{
        "reader_pc": 0x85B2E,
        "func": "sub_85AF4",
        "helper": first_helper,
        "q_inputs": ["r5<-FFFF84B8", "r6<-FFFF84B8"],
        "dests": [
            (0xFFFF29F6, "b", 0x85B34, "mov.b r0,@r9", first_tainted),
            (0xFFFF37AE, "b", 0x85B38, "mov.b r0,@r9", first_tainted),
        ],
    }]
    if second_call:
        calls.append({
            "reader_pc": 0x86000,
            "func": "sub_85F00",
            "helper": "sub_22E10",
            "q_inputs": ["r6<-FFFF84BA"],
            "dests": [(0xFFFF2910, "b", 0x86008, "mov.b r0,@r8", True)],
        })
    return {0x0F10E: calls}


def make_document(**kwargs):
    return build_static_flow_call_document(
        raw_calls(**kwargs),
        artifact_sha256=ROM_SHA,
        source_listing_sha256=LISTING_SHA,
        source_listing_path=LISTING_PATH,
    )


def add_document_evidence(graph, document, *, evidence_ref="ev:static-flow-calls", digest=None):
    actual = static_flow_document_sha256(document)
    graph["evidence"].append({
        "evidence_id": evidence_ref,
        "source_path": "EVIDENCE/READER_TRACE_V0_1/synthetic_static_flow_calls.json",
        "hash_algorithm": "sha256",
        "source_hash": digest or actual,
        "anchor": (
            "Exact per-call raw cat_calls record for target 0x%X and reader PC 0x%X"
            % (document["calls"][0]["target_ea"], document["calls"][0]["reader_pc"])
        ),
        "evidence_class": "per_call_static_reader_flow",
        "extraction_method": "Synthetic test document built from full_rom_analysis cat_calls shape",
        "status": "synthetic_test_input",
    })
    return evidence_ref


class StaticFlowAdapterTests(unittest.TestCase):
    def merge(self, *, graph=None, document=None, evidence_ref="ev:static-flow-calls"):
        graph = graph or load_graph()
        document = document or make_document()
        add_document_evidence(graph, document, evidence_ref=evidence_ref)
        return merge_per_call_static_flow(graph, document, static_flow_evidence_ref=evidence_ref)

    def test_sub_22df8_has_exact_rom_pinned_register_effect_summary(self):
        entry = resolve_helper_effect("SH7058", ROM_SHA, 0x22DF8)
        self.assertIsNotNone(entry)
        self.assertEqual(entry["status"], "proven")
        self.assertTrue(entry["register_effects_proven"])
        self.assertEqual(entry["register_effects"]["clobbered_registers"], [0, 1, 2, 3, 4, 5, 6])
        self.assertEqual(entry["register_effects"]["preserves_gbr"], True)
        self.assertEqual(entry["register_effects"]["return_register"], 0)
        self.assertEqual(
            entry["source_listing_sha256"],
            LISTING_SHA,
        )
        effects = proven_helper_effects_for_rom("SH7058", ROM_SHA)
        self.assertEqual(effects[0x22DF8]["clobbered_registers"], tuple(range(7)))
        self.assertTrue(effects[0x22DF8]["preserves_gbr"])
        self.assertEqual(effects[0x22DF8]["return_register"], 0)
        self.assertEqual(effects[0x22DF8]["effect_id"], "HE-22DF8")
        self.assertIn("ev:lst-stage16", effects[0x22DF8]["evidence_refs"])

    def test_sub_22fac_and_sub_22b44_register_effects(self):
        eff_22fac = resolve_helper_effect("SH7058", ROM_SHA, 0x22FAC)
        self.assertTrue(eff_22fac["register_effects_proven"])
        self.assertEqual(eff_22fac["register_effects"]["clobbered_registers"], list(range(8)))
        self.assertEqual(eff_22fac["memory_effects_status"], "proven_no_persistent_writes")

        eff_22b44 = resolve_helper_effect("SH7058", ROM_SHA, 0x22B44)
        self.assertTrue(eff_22b44["register_effects_proven"])
        self.assertEqual(eff_22b44["register_effects"]["clobbered_registers"], [0, 1, 2, 3, 4, 5, 7])
        self.assertEqual(eff_22b44["register_effects"]["preserved_registers"], [6, 8, 9, 10, 11, 12, 13, 14, 15])
        self.assertTrue(eff_22b44["register_effects"]["preserves_gbr"])
        self.assertEqual(eff_22b44["memory_effects_status"], "proven_no_persistent_writes")

    def test_sub_22e44_composes_c000_threshold_and_loc_234e4_interpolation(self):
        entry = resolve_helper_effect("SH7058", ROM_SHA, 0x22E44)
        self.assertEqual(entry["effect_id"], "HE-22E44")
        self.assertEqual(entry["status"], "proven")
        self.assertTrue(entry["register_effects_proven"])
        self.assertEqual(entry["register_effects"]["clobbered_registers"], list(range(7)))
        self.assertEqual(entry["register_effects"]["preserved_registers"], list(range(7, 16)))
        self.assertTrue(entry["register_effects"]["preserves_gbr"])
        self.assertTrue(entry["register_effects"]["preserves_pr"])
        self.assertTrue(entry["register_effects"]["preserves_macl"])
        self.assertTrue(entry["register_effects"]["preserves_mach"])
        self.assertTrue(entry["register_effects"]["stack_balanced"])
        self.assertEqual(entry["register_effects"]["return_register"], 0)
        self.assertEqual(entry["memory_effects_status"], "proven_no_persistent_writes")
        self.assertEqual(entry["memory_effects"]["writes"], [])
        self.assertIn("0xC000", entry["memory_effects"]["reads"][0])
        self.assertIn("U16[R4+0x06]", entry["memory_effects"]["reads"][1])
        self.assertIn("loc_234E4", entry["called_entry_points"])
        self.assertIn("sub_231C8", entry["called_entry_points"])
        self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
        effects = proven_helper_effects_for_rom("SH7058", ROM_SHA)
        self.assertEqual(effects[0x22E44]["effect_id"], "HE-22E44")
        self.assertEqual(effects[0x22E44]["clobbered_registers"], tuple(range(7)))
        self.assertIsNone(resolve_helper_effect("SH7058", "0" * 64, 0x22E44))
        self.assertIsNone(resolve_helper_effect("SH7055", ROM_SHA, 0x22E44))

    def test_implicit_axis_lookup_wrappers_preserve_high_registers(self):
        for ea, entry_point in ((0x22E60, "loc_234E8"), (0x22E7C, "loc_234EC")):
            entry = resolve_helper_effect("SH7058", ROM_SHA, ea)
            self.assertTrue(entry["register_effects_proven"])
            self.assertEqual(entry["register_effects"]["clobbered_registers"], list(range(7)))
            self.assertEqual(entry["register_effects"]["preserved_registers"], list(range(7, 16)))
            self.assertTrue(entry["register_effects"]["preserves_gbr"])
            self.assertEqual(entry["memory_effects_status"], "proven_no_persistent_writes")
            self.assertIn(entry_point, entry["called_entry_points"])

    def test_explicit_axis_lookup_wrappers_share_bounded_register_effects(self):
        for ea, effect_id in (
            (0x22F28, "HE-22F28"),
            (0x22F54, "HE-22F54"),
            (0x22F80, "HE-22F80"),
        ):
            entry = resolve_helper_effect("SH7058", ROM_SHA, ea)
            self.assertEqual(entry["effect_id"], effect_id)
            self.assertTrue(entry["register_effects_proven"])
            self.assertEqual(entry["register_effects"]["clobbered_registers"], list(range(8)))
            self.assertEqual(entry["register_effects"]["preserved_registers"], list(range(8, 16)))
            self.assertTrue(entry["register_effects"]["preserves_gbr"])
            self.assertEqual(entry["memory_effects_status"], "proven_no_persistent_writes")

    def test_sub_23700_and_sub_22efc_have_proven_effect_summaries(self):
        div = resolve_helper_effect("SH7058", ROM_SHA, 0x23700)
        self.assertEqual(div["effect_id"], "HE-23700")
        self.assertTrue(div["register_effects_proven"])
        self.assertEqual(div["register_effects"]["clobbered_registers"], [0, 1])
        self.assertEqual(div["memory_effects_status"], "proven_no_persistent_writes")

        lookup = resolve_helper_effect("SH7058", ROM_SHA, 0x22EFC)
        self.assertEqual(lookup["effect_id"], "HE-22EFC")
        self.assertTrue(lookup["register_effects_proven"])
        self.assertEqual(lookup["register_effects"]["clobbered_registers"], list(range(8)))
        self.assertEqual(lookup["register_effects"]["preserved_registers"], list(range(8, 16)))
        self.assertTrue(lookup["register_effects"]["preserves_gbr"])
        self.assertEqual(lookup["memory_effects_status"], "proven_no_persistent_writes")
        self.assertIn("sub_23700", lookup["called_entry_points"])

    def test_sub_21be4_has_exact_rom_pinned_division_effects(self):
        entry = resolve_helper_effect("SH7058", ROM_SHA, 0x21BE4)
        self.assertIsNotNone(entry)
        self.assertEqual(entry["effect_id"], "HE-21BE4")
        self.assertEqual(entry["status"], "proven")
        self.assertTrue(entry["register_effects_proven"])
        self.assertEqual(entry["register_effects"]["clobbered_registers"], [0, 1])
        self.assertEqual(entry["register_effects"]["preserved_registers"], list(range(2, 16)))
        self.assertTrue(entry["register_effects"]["preserves_gbr"])
        self.assertEqual(entry["memory_effects_status"], "partial_known_conditional_write")
        self.assertEqual(entry["memory_effects"]["writes"][0]["condition"], "R0 == 0")
        self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
        effects = proven_helper_effects_for_rom("SH7058", ROM_SHA)
        self.assertIn(0x21BE4, effects)
        self.assertEqual(effects[0x21BE4]["effect_id"], "HE-21BE4")
        self.assertIn("ev:wo65087", entry["source_evidence_refs"])

    def test_sub_21ac0_has_register_effects_and_explicit_conditional_memory_effect(self):
        entry = resolve_helper_effect("SH7058", ROM_SHA, 0x21AC0)
        self.assertIsNotNone(entry)
        self.assertEqual(entry["effect_id"], "HE-21AC0")
        self.assertEqual(entry["status"], "proven")
        self.assertTrue(entry["register_effects_proven"])
        self.assertEqual(entry["register_effects"]["clobbered_registers"], [0, 1])
        self.assertEqual(entry["register_effects"]["preserved_registers"], list(range(2, 16)))
        self.assertTrue(entry["register_effects"]["preserves_gbr"])
        self.assertEqual(entry["register_effects"]["return_register"], 0)
        self.assertEqual(entry["memory_effects_status"], "partial_known_conditional_write")
        self.assertEqual(entry["memory_effects"]["writes"][0]["address"], "0xFFFF983C")
        self.assertEqual(entry["memory_effects"]["writes"][0]["condition"], "R0 == 0")
        self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
        effects = proven_helper_effects_for_rom("SH7058", ROM_SHA)
        self.assertEqual(
            set(effects),
            {0x21AC0, 0x21BE4, 0x22E10, 0x22DF8, 0x22EFC, 0x23700, 0x22F28, 0x22F54, 0x22F80, 0x22E60, 0x22E7C, 0x22FAC, 0x22B44, 0x223FC, 0x223FE, 0x228F0, 0x224EC, 0x22C00, 0x22E28, 0x23798, 0x23580, 0x2360C, 0x2319C, 0x22494, 0x22448, 0x231C8, 0x2340C, 0x23494, 0x232D0, 0x22D68, 0x64522, 0x23504, 0x22DE0, 0x2304C, 0x644FE, 0x690C6, 0x21CD4, 0x644B2, 0x2245C, 0x224D8, 0x22E44, 0x22918, 0x803EC, 0x2251A, 0x22DA8, 0x79320},
        )
        self.assertIn("ev:lst-stage16", effects[0x21AC0]["evidence_refs"])

    def test_proven_indirect_jump_target_for_sub_77608_is_exact_rom_pinned(self):
        targets = proven_indirect_jump_targets_for_rom("SH7058", ROM_SHA)
        self.assertEqual(set(targets), {0x7762C})
        entry = targets[0x7762C]
        self.assertEqual(entry["target_ea"], 0x792FC)
        self.assertEqual(entry["caller_function"], "sub_77608")
        self.assertEqual(entry["transfer_register"], 3)
        self.assertEqual(entry["literal_pool_ea"], 0x778A0)
        self.assertEqual(entry["literal_value"], 0x792FC)
        self.assertEqual(entry["function_region"], (0x77608, 0x79312))
        self.assertEqual(entry["evidence_class"], "exact_rom")
        self.assertIn("WO70130_V33_sub77608_jump_listing_windows.json", entry["evidence_source"])
        self.assertEqual(entry["evidence_refs"], ["ev:lst-stage16"])
        self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
        self.assertEqual(proven_indirect_jump_targets_for_rom("SH7058", "0" * 64), {})
        self.assertEqual(proven_indirect_jump_targets_for_rom("SH7055", ROM_SHA), {})

    def test_proven_indirect_call_target_for_sub_76736_is_exact_rom_pinned(self):
        targets = proven_indirect_call_targets_for_rom("SH7058", ROM_SHA)
        self.assertIn(0x7682E, targets)
        entry = targets[0x7682E]
        self.assertEqual(entry["target_ea"], 0x22E7C)
        self.assertEqual(entry["caller_function"], "sub_76736")
        self.assertIn("var_54", entry["target_basis"])
        self.assertEqual(entry["evidence_refs"], ["ev:lst-stage16"])
        self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
        self.assertEqual(proven_indirect_call_targets_for_rom("SH7058", "0" * 64), {})
        self.assertEqual(proven_indirect_call_targets_for_rom("SH7055", ROM_SHA), {})



    def test_sub_5fa70_stack_slot_indirect_targets_are_exact_rom_proven(self):
        targets = proven_indirect_call_targets_for_rom("SH7058", ROM_SHA)
        sub21ac0 = (0x6216C, 0x6241E, 0x62798, 0x62A0E, 0x62DA0, 0x62E54, 0x62E6A)
        sub21be4 = (0x622AA, 0x62390, 0x625DC, 0x625FA, 0x62622, 0x62778, 0x627D0, 0x62822)
        for pc in sub21ac0:
            self.assertIn(pc, targets)
            self.assertEqual(targets[pc]["target_ea"], 0x21AC0)
            self.assertEqual(targets[pc]["caller_function"], "sub_5FA70")
            self.assertIn("var_", targets[pc]["target_basis"])
            self.assertEqual(targets[pc]["evidence_refs"], ["ev:lst-stage16"])
            self.assertEqual(targets[pc]["source_listing_sha256"], LISTING_SHA)
        for pc in sub21be4:
            self.assertIn(pc, targets)
            self.assertEqual(targets[pc]["target_ea"], 0x21BE4)
            self.assertEqual(targets[pc]["caller_function"], "sub_5FA70")
            self.assertIn("var_", targets[pc]["target_basis"])
            self.assertEqual(targets[pc]["evidence_refs"], ["ev:lst-stage16"])
            self.assertEqual(targets[pc]["source_listing_sha256"], LISTING_SHA)
        self.assertEqual(proven_indirect_call_targets_for_rom("SH7058", "0" * 64), {})




    def test_sub_803ec_is_exact_rom_read_only_status_helper(self):
        entry = resolve_helper_effect("SH7058", ROM_SHA, 0x803EC)
        self.assertEqual(entry["effect_id"], "HE-803EC")
        self.assertEqual(entry["register_effects"]["clobbered_registers"], [0, 2, 5, 6])
        self.assertEqual(entry["register_effects"]["preserved_registers"], [1, 3, 4, 7, 8, 9, 10, 11, 12, 13, 14, 15])
        self.assertEqual(entry["register_effects"]["return_register"], 0)
        self.assertTrue(entry["register_effects"]["preserves_gbr"])
        self.assertTrue(entry["register_effects"]["preserves_pr"])
        self.assertEqual(entry["memory_effects_status"], "proven_no_persistent_writes")
        self.assertEqual(entry["memory_effects"]["writes"], [])
        self.assertEqual(entry["called_entry_points"], [])
        self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
        self.assertEqual(proven_helper_effects_for_rom("SH7058", ROM_SHA)[0x803EC]["effect_id"], "HE-803EC")
        self.assertIsNone(resolve_helper_effect("SH7058", "0" * 64, 0x803EC))

    def test_sub_22918_composes_exact_rom_sub_228f0_checks(self):
        entry = resolve_helper_effect("SH7058", ROM_SHA, 0x22918)
        self.assertEqual(entry["effect_id"], "HE-22918")
        self.assertEqual(entry["register_effects"]["clobbered_registers"], [0, 1, 2, 4, 6])
        self.assertEqual(entry["register_effects"]["preserved_registers"], [3, 5, 7, 8, 9, 10, 11, 12, 13, 14, 15])
        self.assertEqual(entry["register_effects"]["return_register"], 0)
        self.assertTrue(entry["register_effects"]["preserves_pr"])
        self.assertTrue(entry["register_effects"]["stack_balanced"])
        self.assertEqual(entry["memory_effects_status"], "proven_no_persistent_writes")
        self.assertEqual(entry["called_entry_points"], ["sub_228F0"])
        self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
        self.assertEqual(proven_helper_effects_for_rom("SH7058", ROM_SHA)[0x22918]["effect_id"], "HE-22918")
        self.assertIsNone(resolve_helper_effect("SH7058", "0" * 64, 0x22918))

    def test_sub_2245c_is_exact_rom_pinned_bounded_byte_copy_helper(self):
        entry = resolve_helper_effect("SH7058", ROM_SHA, 0x2245C)
        self.assertEqual(entry["effect_id"], "HE-2245C")
        self.assertTrue(entry["register_effects_proven"])
        self.assertEqual(entry["register_effects"]["clobbered_registers"], [0, 1])
        self.assertEqual(entry["register_effects"]["preserved_registers"], list(range(2, 16)))
        self.assertTrue(entry["register_effects"]["preserves_gbr"])
        self.assertTrue(entry["register_effects"]["preserves_pr"])
        self.assertTrue(entry["register_effects"]["preserves_macl"])
        self.assertTrue(entry["register_effects"]["preserves_mach"])
        self.assertTrue(entry["register_effects"]["stack_balanced"])
        self.assertIsNone(entry["register_effects"]["return_register"])
        self.assertEqual(entry["memory_effects_status"], "partial_known_argument_relative_writes")
        write = entry["memory_effects"]["writes"][0]
        self.assertEqual(write["address"], "R1 + byte_index")
        self.assertEqual(write["width_bytes"], 1)
        self.assertEqual(write["value"], "U8[R2 + byte_index]")
        self.assertEqual(write["write_pcs"], ["0x2246C", "0x22474", "0x2247C", "0x22484"])
        self.assertEqual(entry["memory_effects"]["reads"][0]["read_pcs"], ["0x2246A", "0x22472", "0x2247A", "0x22482"])
        self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
        self.assertEqual(proven_helper_effects_for_rom("SH7058", ROM_SHA)[0x2245C]["effect_id"], "HE-2245C")
        self.assertIsNone(resolve_helper_effect("SH7058", "0" * 64, 0x2245C))
        self.assertIsNone(resolve_helper_effect("SH7055", ROM_SHA, 0x2245C))

    def test_sub_2251a_predicate_probe_helper_register_effects(self):
        entry = resolve_helper_effect("SH7058", ROM_SHA, 0x2251A)
        self.assertIsNotNone(entry)
        self.assertEqual(entry["effect_id"], "HE-2251A")
        self.assertTrue(entry["register_effects_proven"])
        self.assertEqual(entry["register_effects"]["clobbered_registers"], [0, 1, 2, 4, 5, 7])
        self.assertEqual(
            entry["register_effects"]["preserved_registers"],
            [3, 6, 8, 9, 10, 11, 12, 13, 14, 15],
        )
        self.assertEqual(entry["register_effects"]["return_register"], 0)
        for flag in ("preserves_gbr", "preserves_pr", "preserves_macl", "preserves_mach", "stack_balanced"):
            self.assertTrue(entry["register_effects"][flag], flag)
        self.assertEqual(entry["memory_effects_status"], "proven_no_persistent_writes")
        self.assertEqual(entry["memory_effects"]["writes"], [])
        self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
        self.assertEqual(proven_helper_effects_for_rom("SH7058", ROM_SHA)[0x2251A]["effect_id"], "HE-2251A")
        self.assertIsNone(resolve_helper_effect("SH7058", "0" * 64, 0x2251A))
        self.assertIsNone(resolve_helper_effect("SH7055", ROM_SHA, 0x2251A))

    def test_sub_22da8_tail_jump_map_reader_register_effects(self):
        entry = resolve_helper_effect("SH7058", ROM_SHA, 0x22DA8)
        self.assertIsNotNone(entry)
        self.assertEqual(entry["effect_id"], "HE-22DA8")
        self.assertTrue(entry["register_effects_proven"])
        self.assertEqual(entry["register_effects"]["clobbered_registers"], [0, 1, 2, 3, 5, 6, 7])
        self.assertEqual(
            entry["register_effects"]["preserved_registers"],
            [4, 8, 9, 10, 11, 12, 13, 14, 15],
        )
        self.assertEqual(entry["register_effects"]["return_register"], 0)
        self.assertTrue(entry["register_effects"]["preserves_pr"])
        self.assertEqual(entry["memory_effects_status"], "proven_no_persistent_writes")
        self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
        self.assertEqual(proven_helper_effects_for_rom("SH7058", ROM_SHA)[0x22DA8]["effect_id"], "HE-22DA8")
        self.assertIsNone(resolve_helper_effect("SH7058", "0" * 64, 0x22DA8))

    def test_sub_79320_exact_rom_helper_register_and_memory_effects(self):
        entry = resolve_helper_effect("SH7058", ROM_SHA, 0x79320)
        self.assertIsNotNone(entry)
        self.assertEqual(entry["effect_id"], "HE-79320")
        self.assertTrue(entry["register_effects_proven"])
        self.assertEqual(entry["register_effects"]["clobbered_registers"], [0, 1, 2, 4, 5, 6])
        self.assertEqual(
            entry["register_effects"]["preserved_registers"],
            [3, 7, 8, 9, 10, 11, 12, 13, 14, 15],
        )
        self.assertEqual(entry["register_effects"]["return_register"], 0)
        for flag in ("preserves_gbr", "preserves_pr", "preserves_macl", "preserves_mach", "stack_balanced"):
            self.assertTrue(entry["register_effects"][flag], flag)
        self.assertEqual(entry["memory_effects_status"], "proven_no_persistent_writes")
        self.assertEqual(entry["memory_effects"]["writes"], [])
        reads = " ".join(entry["memory_effects"]["reads"])
        self.assertIn("FFFF349E", reads)
        self.assertNotIn("FFFF347A", reads)
        nested = entry["nested_call_proof"]
        self.assertEqual(nested["helper_effect_id"], "HE-21AC0")
        self.assertEqual([row["call_pc"] for row in nested["call_sites"]], [0x79380, 0x7939E])
        self.assertTrue(all(row["r0_at_callee_entry"] == 0x0A for row in nested["call_sites"]))
        self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
        effects = proven_helper_effects_for_rom("SH7058", ROM_SHA)
        self.assertEqual(effects[0x79320]["effect_id"], "HE-79320")
        self.assertEqual(effects[0x79320]["clobbered_registers"], (0, 1, 2, 4, 5, 6))
        self.assertIsNone(resolve_helper_effect("SH7058", "0" * 64, 0x79320))
        self.assertIsNone(resolve_helper_effect("SH7055", ROM_SHA, 0x79320))

    def test_sub_224d8_byte_compare_helper_register_effects(self):
        entry = resolve_helper_effect("SH7058", ROM_SHA, 0x224D8)
        self.assertEqual(entry["effect_id"], "HE-224D8")
        self.assertEqual(entry["register_effects"]["clobbered_registers"], [0, 2, 7])
        self.assertEqual(entry["register_effects"]["preserved_registers"], [1, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14, 15])
        self.assertEqual(entry["register_effects"]["return_register"], 0)
        self.assertEqual(entry["memory_effects_status"], "proven_no_persistent_writes")
        self.assertEqual(entry["memory_effects"]["writes"], [])
        self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
        self.assertEqual(proven_helper_effects_for_rom("SH7058", ROM_SHA)[0x224D8]["effect_id"], "HE-224D8")
        self.assertIsNone(resolve_helper_effect("SH7058", "0" * 64, 0x224D8))

    def test_sub_21cd4_division_and_conditional_global_write(self):
        entry = resolve_helper_effect("SH7058", ROM_SHA, 0x21CD4)
        self.assertEqual(entry["effect_id"], "HE-21CD4")
        self.assertEqual(entry["register_effects"]["clobbered_registers"], [0, 1])
        self.assertEqual(entry["register_effects"]["preserved_registers"], list(range(2, 16)))
        self.assertEqual(entry["register_effects"]["return_register"], 0)
        self.assertEqual(entry["memory_effects_status"], "partial_known_conditional_write")
        self.assertEqual(entry["memory_effects"]["writes"][0]["address"], "0xFFFF983C")
        self.assertEqual(entry["memory_effects"]["writes"][0]["condition"], "U16(R0) == 0")
        self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
        self.assertEqual(proven_helper_effects_for_rom("SH7058", ROM_SHA)[0x21CD4]["effect_id"], "HE-21CD4")

    def test_sub_644b2_preserves_r7_and_records_structure_side_effects(self):
        entry = resolve_helper_effect("SH7058", ROM_SHA, 0x644B2)
        self.assertEqual(entry["effect_id"], "HE-644B2")
        self.assertEqual(entry["register_effects"]["clobbered_registers"], [0, 2, 5, 6])
        self.assertEqual(entry["register_effects"]["preserved_registers"], [1, 3, 4, 7, 8, 9, 10, 11, 12, 13, 14, 15])
        self.assertEqual(entry["register_effects"]["return_register"], 0)
        self.assertTrue(entry["register_effects"]["preserves_macl"])
        self.assertEqual(entry["memory_effects_status"], "partial_known_argument_relative_writes")
        self.assertEqual([w["address"] for w in entry["memory_effects"]["writes"]], ["R7+0x06", "R7+0x08", "R7+0x05", "R7+0x02"])
        self.assertEqual(entry["memory_effects"]["writes"][0]["value"], "U16[R7+0x02]")
        self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
        self.assertEqual(proven_helper_effects_for_rom("SH7058", ROM_SHA)[0x644B2]["effect_id"], "HE-644B2")

    def test_sub_5fa70_r13_indirect_calls_are_exact_rom_proven(self):
        targets = proven_indirect_call_targets_for_rom("SH7058", ROM_SHA)
        for pc in (0x614C6, 0x6151E):
            self.assertIn(pc, targets)
            self.assertEqual(targets[pc]["target_ea"], 0x21AC0)
            self.assertEqual(targets[pc]["caller_function"], "sub_5FA70")
            self.assertIn("R13", targets[pc]["target_basis"])
            self.assertEqual(targets[pc]["evidence_refs"], ["ev:lst-stage16"])
            self.assertEqual(targets[pc]["source_listing_sha256"], LISTING_SHA)

    def test_sub_64522_clamps_and_updates_three_r6_structure_words(self):
        entry = resolve_helper_effect("SH7058", ROM_SHA, 0x64522)
        self.assertIsNotNone(entry)
        self.assertEqual(entry["effect_id"], "HE-64522")
        self.assertTrue(entry["register_effects_proven"])
        self.assertEqual(entry["register_effects"]["clobbered_registers"], [0, 2, 3, 4, 5])
        self.assertEqual(entry["register_effects"]["preserved_registers"], [1, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15])
        self.assertEqual(entry["register_effects"]["return_register"], 0)
        self.assertTrue(entry["register_effects"]["preserves_gbr"])
        self.assertTrue(entry["register_effects"]["preserves_pr"])
        self.assertTrue(entry["register_effects"]["preserves_macl"])
        self.assertTrue(entry["register_effects"]["preserves_mach"])
        self.assertEqual(entry["memory_effects_status"], "partial_known_conditional_write")
        writes = entry["memory_effects"]["writes"]
        self.assertEqual([w["address"] for w in writes], ["R6+0x4", "R6+0xA", "R6+0x2"])
        self.assertEqual([w["width_bytes"] for w in writes], [2, 2, 2])
        self.assertTrue(all(w["evidence_ref"] == "ev:lst-stage16" for w in writes))
        self.assertEqual(entry["memory_effects"]["stack_effect"], "none")
        self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
        self.assertEqual(entry.get("called_entry_points", []), [])
        effects = proven_helper_effects_for_rom("SH7058", ROM_SHA)
        self.assertEqual(effects[0x64522]["effect_id"], "HE-64522")
        self.assertIn("ev:lst-stage16", effects[0x64522]["evidence_refs"])


    def test_sub_2304c_saturating_add_helper_register_effects(self):
        entry = resolve_helper_effect("SH7058", ROM_SHA, 0x2304C)
        self.assertEqual(entry["effect_id"], "HE-2304C")
        self.assertEqual(entry["register_effects"]["clobbered_registers"], [0, 4, 5])
        self.assertEqual(entry["register_effects"]["preserved_registers"], [1, 2, 3, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15])
        self.assertEqual(entry["register_effects"]["return_register"], 0)
        self.assertEqual(entry["memory_effects_status"], "proven_no_persistent_writes")
        self.assertEqual(proven_helper_effects_for_rom("SH7058", ROM_SHA)[0x2304C]["effect_id"], "HE-2304C")

    def test_sub_644fe_preserves_pointer_and_records_argument_relative_writes(self):
        entry = resolve_helper_effect("SH7058", ROM_SHA, 0x644FE)
        self.assertEqual(entry["effect_id"], "HE-644FE")
        self.assertEqual(entry["register_effects"]["clobbered_registers"], [0, 2, 3])
        self.assertEqual(entry["register_effects"]["preserved_registers"], [1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15])
        self.assertEqual(entry["memory_effects_status"], "partial_known_argument_relative_writes")
        self.assertEqual([w["address"] for w in entry["memory_effects"]["writes"]], ["R4+0x03", "R4+0x04", "R4+0x01"])
        self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
        effects = proven_helper_effects_for_rom("SH7058", ROM_SHA)
        self.assertEqual(effects[0x644FE]["effect_id"], "HE-644FE")

    def test_sub_690c6_composes_registered_nested_helpers_and_keeps_memory_writes_explicit(self):
        entry = resolve_helper_effect("SH7058", ROM_SHA, 0x690C6)
        self.assertEqual(entry["effect_id"], "HE-690C6")
        self.assertEqual(entry["register_effects"]["clobbered_registers"], list(range(8)))
        self.assertEqual(entry["register_effects"]["preserved_registers"], list(range(8, 16)))
        self.assertIsNone(entry["register_effects"]["return_register"])
        self.assertEqual(entry["called_entry_points"], ["sub_22F80", "sub_21AC0"])
        self.assertEqual(entry["memory_effects_status"], "partial_known_persistent_writes")
        self.assertEqual(
            [w["address"] for w in entry["memory_effects"]["writes"]],
            ["0xFFFF1614", "0xFFFF161A", "0xFFFF983C"],
        )
        self.assertEqual(proven_helper_effects_for_rom("SH7058", ROM_SHA)[0x690C6]["effect_id"], "HE-690C6")


    def test_sub_22448_shift_carry_helper_preserves_r1_through_r15(self):
        entry = resolve_helper_effect("SH7058", ROM_SHA, 0x22448)
        self.assertIsNotNone(entry)
        self.assertEqual(entry["effect_id"], "HE-22448")
        self.assertTrue(entry["register_effects_proven"])
        self.assertEqual(entry["register_effects"]["clobbered_registers"], [0])
        self.assertEqual(entry["register_effects"]["preserved_registers"], list(range(1, 16)))
        self.assertEqual(entry["register_effects"]["return_register"], 0)
        self.assertTrue(entry["register_effects"]["preserves_gbr"])
        self.assertTrue(entry["register_effects"]["preserves_pr"])
        self.assertTrue(entry["register_effects"]["preserves_macl"])
        self.assertTrue(entry["register_effects"]["preserves_mach"])
        self.assertEqual(entry["memory_effects_status"], "proven_no_persistent_writes")
        self.assertEqual(entry["memory_effects"]["stack_effect"], "balanced temporary save/restore of R1")
        self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
        effects = proven_helper_effects_for_rom("SH7058", ROM_SHA)
        self.assertEqual(effects[0x22448]["effect_id"], "HE-22448")
        self.assertEqual(effects[0x22448]["clobbered_registers"], (0,))

    def test_sub_22de0_threshold_and_bit_unpacked_interpolation_effects(self):
        effects = proven_helper_effects_for_rom("SH7058", ROM_SHA)
        for ea, effect_id in ((0x23504, "HE-23504"), (0x22DE0, "HE-22DE0")):
            entry = resolve_helper_effect("SH7058", ROM_SHA, ea)
            self.assertIsNotNone(entry)
            self.assertEqual(entry["effect_id"], effect_id)
            self.assertTrue(entry["register_effects_proven"])
            self.assertEqual(entry["register_effects"]["clobbered_registers"], list(range(7)))
            self.assertEqual(entry["register_effects"]["preserved_registers"], list(range(7, 16)))
            self.assertTrue(entry["register_effects"]["preserves_gbr"])
            self.assertTrue(entry["register_effects"]["preserves_pr"])
            self.assertTrue(entry["register_effects"]["preserves_macl"])
            self.assertTrue(entry["register_effects"]["preserves_mach"])
            self.assertEqual(entry["memory_effects_status"], "proven_no_persistent_writes")
            self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
            self.assertIn("ev:lst-stage16", effects[ea]["evidence_refs"])
        self.assertEqual(
            resolve_helper_effect("SH7058", ROM_SHA, 0x22DE0)["called_entry_points"],
            ["loc_23504", "sub_231C8"],
        )

    def test_sub_22d68_composed_two_axis_lookup_and_2d_interpolation_effects(self):
        expected = {
            0x231C8: ("HE-231C8", [0, 1, 2], list(range(3, 16))),
            0x2340C: ("HE-2340C", [0, 1, 2, 3, 4, 5], [6, 7, 8, 9, 10, 11, 12, 13, 14, 15]),
            0x23494: ("HE-23494", [0, 1, 2, 3, 4, 5], [6, 7, 8, 9, 10, 11, 12, 13, 14, 15]),
            0x232D0: ("HE-232D0", [0, 1, 2, 3, 4, 5, 7], [6, 8, 9, 10, 11, 12, 13, 14, 15]),
            0x22D68: ("HE-22D68", [0, 1, 2, 3, 4, 5, 7], [6, 8, 9, 10, 11, 12, 13, 14, 15]),
        }
        for ea, (effect_id, clobbers, preserves) in expected.items():
            entry = resolve_helper_effect("SH7058", ROM_SHA, ea)
            self.assertIsNotNone(entry, hex(ea))
            self.assertEqual(entry["effect_id"], effect_id)
            self.assertTrue(entry["register_effects_proven"])
            self.assertEqual(entry["register_effects"]["clobbered_registers"], clobbers)
            self.assertEqual(entry["register_effects"]["preserved_registers"], preserves)
            self.assertTrue(entry["register_effects"]["preserves_gbr"])
            self.assertTrue(entry["register_effects"]["preserves_pr"])
            self.assertTrue(entry["register_effects"]["preserves_macl"])
            self.assertTrue(entry["register_effects"]["preserves_mach"])
            self.assertEqual(entry["memory_effects_status"], "proven_no_persistent_writes")
            self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
            effects = proven_helper_effects_for_rom("SH7058", ROM_SHA)
            self.assertEqual(effects[ea]["effect_id"], effect_id)
            self.assertIn("ev:lst-stage16", effects[ea]["evidence_refs"])
        self.assertEqual(resolve_helper_effect("SH7058", ROM_SHA, 0x2340C)["register_effects"]["return_register"], 5)
        self.assertEqual(resolve_helper_effect("SH7058", ROM_SHA, 0x23494)["register_effects"]["return_register"], 5)
        self.assertEqual(
            resolve_helper_effect("SH7058", ROM_SHA, 0x22D68)["called_entry_points"],
            ["sub_23494", "sub_2340C", "loc_232D0", "sub_231C8", "sub_23700"],
        )

    def test_sub_22494_proves_absolute_value_register_effect(self):
        entry = resolve_helper_effect("SH7058", ROM_SHA, 0x22494)
        self.assertIsNotNone(entry)
        self.assertEqual(entry["effect_id"], "HE-22494")
        self.assertTrue(entry["register_effects_proven"])
        self.assertEqual(entry["register_effects"]["clobbered_registers"], [0, 4])
        self.assertEqual(entry["register_effects"]["preserved_registers"], [1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15])
        self.assertEqual(entry["register_effects"]["return_register"], 0)
        self.assertTrue(entry["register_effects"]["preserves_gbr"])
        self.assertEqual(entry["memory_effects_status"], "proven_no_persistent_writes")
        self.assertEqual(entry["memory_effects"], {"writes": [], "reads": [], "stack_effect": "none"})
        self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
        effects = proven_helper_effects_for_rom("SH7058", ROM_SHA)
        self.assertEqual(effects[0x22494]["effect_id"], "HE-22494")
        self.assertIn("ev:lst-stage16", effects[0x22494]["evidence_refs"])

    def test_sub_2319c_nested_search_divide_and_interpolation_effects(self):
        div = resolve_helper_effect("SH7058", ROM_SHA, 0x23798)
        self.assertIsNotNone(div)
        self.assertEqual(div["effect_id"], "HE-23798")
        self.assertTrue(div["register_effects_proven"])
        self.assertEqual(div["register_effects"]["clobbered_registers"], [0, 1])
        self.assertEqual(div["register_effects"]["preserved_registers"], list(range(2, 16)))
        self.assertTrue(div["register_effects"]["preserves_gbr"])
        self.assertTrue(div["register_effects"]["preserves_macl"])
        self.assertTrue(div["register_effects"]["preserves_mach"])
        self.assertEqual(div["memory_effects_status"], "proven_no_persistent_writes")

        interp = resolve_helper_effect("SH7058", ROM_SHA, 0x23580)
        self.assertIsNotNone(interp)
        self.assertEqual(interp["effect_id"], "HE-23580")
        self.assertEqual(interp["register_effects"]["clobbered_registers"], [0, 1, 2])
        self.assertEqual(interp["register_effects"]["preserved_registers"], list(range(3, 16)))
        self.assertTrue(interp["register_effects"]["preserves_macl"])
        self.assertEqual(interp["memory_effects_status"], "proven_no_persistent_writes")

        search = resolve_helper_effect("SH7058", ROM_SHA, 0x2360C)
        self.assertIsNotNone(search)
        self.assertEqual(search["effect_id"], "HE-2360C")
        self.assertEqual(search["register_effects"]["clobbered_registers"], [0, 1, 2, 3, 4, 5])
        self.assertEqual(search["register_effects"]["preserved_registers"], [6, 7, 8, 9, 10, 11, 12, 13, 14, 15])
        self.assertEqual(search["register_effects"]["return_register"], 5)
        self.assertIn("sub_23798", search["called_entry_points"])

        caller = resolve_helper_effect("SH7058", ROM_SHA, 0x2319C)
        self.assertIsNotNone(caller)
        self.assertEqual(caller["effect_id"], "HE-2319C")
        self.assertTrue(caller["register_effects_proven"])
        self.assertEqual(caller["register_effects"]["clobbered_registers"], list(range(8)))
        self.assertEqual(caller["register_effects"]["preserved_registers"], list(range(8, 16)))
        self.assertTrue(caller["register_effects"]["preserves_gbr"])
        self.assertTrue(caller["register_effects"]["preserves_pr"])
        self.assertTrue(caller["register_effects"]["preserves_macl"])
        self.assertTrue(caller["register_effects"]["preserves_mach"])
        self.assertEqual(caller["memory_effects_status"], "proven_no_persistent_writes")
        self.assertEqual(
            caller["called_entry_points"],
            ["loc_2360C", "sub_23798", "loc_23580"],
        )
        self.assertEqual(caller["source_listing_sha256"], LISTING_SHA)

    def test_sub_22e28_has_threshold_and_tail_interpolation_effects(self):
        entry = resolve_helper_effect("SH7058", ROM_SHA, 0x22E28)
        self.assertIsNotNone(entry)
        self.assertEqual(entry["effect_id"], "HE-22E28")
        self.assertTrue(entry["register_effects_proven"])
        self.assertEqual(entry["register_effects"]["clobbered_registers"], list(range(7)))
        self.assertEqual(entry["register_effects"]["preserved_registers"], list(range(7, 16)))
        self.assertTrue(entry["register_effects"]["preserves_gbr"])
        self.assertEqual(entry["register_effects"]["return_register"], 0)
        self.assertTrue(entry["register_effects"]["preserves_pr"])
        self.assertTrue(entry["register_effects"]["preserves_macl"])
        self.assertTrue(entry["register_effects"]["preserves_mach"])
        self.assertEqual(entry["memory_effects_status"], "proven_no_persistent_writes")
        self.assertEqual(entry["memory_effects"]["writes"], [])
        self.assertIn("loc_23510", entry["called_entry_points"])
        self.assertIn("sub_231C8", entry["called_entry_points"])
        self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
        effects = proven_helper_effects_for_rom("SH7058", ROM_SHA)
        self.assertEqual(effects[0x22E28]["effect_id"], "HE-22E28")
        self.assertEqual(effects[0x22E28]["clobbered_registers"], tuple(range(7)))
        self.assertIn("ev:lst-stage16", effects[0x22E28]["evidence_refs"])

    def test_sub_223fc_and_223fe_have_exact_shift_effects(self):
        for ea, eid, shifts in ((0x223FC, "HE-223FC", 7), (0x223FE, "HE-223FE", 6)):
            entry = resolve_helper_effect("SH7058", ROM_SHA, ea)
            self.assertIsNotNone(entry)
            self.assertEqual(entry["effect_id"], eid)
            self.assertTrue(entry["register_effects_proven"])
            self.assertEqual(entry["register_effects"]["clobbered_registers"], [0])
            self.assertEqual(entry["register_effects"]["preserved_registers"], list(range(1, 16)))
            self.assertEqual(entry["memory_effects_status"], "proven_no_persistent_writes")
            self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
            self.assertIn("ev:wo64829", entry["source_evidence_refs"])
        effects = proven_helper_effects_for_rom("SH7058", ROM_SHA)
        self.assertEqual(effects[0x223FC]["clobbered_registers"], (0,))
        self.assertEqual(effects[0x223FE]["clobbered_registers"], (0,))

    def test_sub_228f0_has_exact_runtime_table_read_effects(self):
        entry = resolve_helper_effect("SH7058", ROM_SHA, 0x228F0)
        self.assertIsNotNone(entry)
        self.assertEqual(entry["effect_id"], "HE-228F0")
        self.assertTrue(entry["register_effects_proven"])
        self.assertEqual(entry["register_effects"]["clobbered_registers"], [0, 1, 2, 6])
        self.assertEqual(entry["register_effects"]["preserved_registers"], [3, 4, 5, 7, 8, 9, 10, 11, 12, 13, 14, 15])
        self.assertEqual(entry["memory_effects_status"], "proven_no_persistent_writes")
        self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
        effects = proven_helper_effects_for_rom("SH7058", ROM_SHA)
        self.assertEqual(effects[0x228F0]["clobbered_registers"], (0, 1, 2, 6))
        self.assertIn("ev:wo65892", entry["source_evidence_refs"])

    def test_sub_22c00_has_exact_2d_lookup_register_effects(self):
        entry = resolve_helper_effect("SH7058", ROM_SHA, 0x22C00)
        self.assertIsNotNone(entry)
        self.assertEqual(entry["effect_id"], "HE-22C00")
        self.assertTrue(entry["register_effects_proven"])
        self.assertEqual(entry["register_effects"]["clobbered_registers"], [0, 1, 2, 3, 4, 5, 7])
        self.assertEqual(entry["register_effects"]["preserved_registers"], [6, 8, 9, 10, 11, 12, 13, 14, 15])
        self.assertEqual(entry["memory_effects_status"], "proven_no_persistent_writes")
        self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
        effects = proven_helper_effects_for_rom("SH7058", ROM_SHA)
        self.assertEqual(effects[0x22C00]["clobbered_registers"], (0, 1, 2, 3, 4, 5, 7))
        self.assertIn("ev:lst-stage16", effects[0x22C00]["evidence_refs"])

    def test_sub_224ec_has_exact_runtime_entry_byte_effects(self):
        entry = resolve_helper_effect("SH7058", ROM_SHA, 0x224EC)
        self.assertIsNotNone(entry)
        self.assertEqual(entry["effect_id"], "HE-224EC")
        self.assertTrue(entry["register_effects_proven"])
        self.assertEqual(entry["register_effects"]["clobbered_registers"], [0, 1, 2, 5, 7])
        self.assertEqual(entry["register_effects"]["preserved_registers"], [3, 4, 6, 8, 9, 10, 11, 12, 13, 14, 15])
        self.assertEqual(entry["memory_effects_status"], "proven_no_persistent_writes")
        self.assertEqual(entry["source_listing_sha256"], LISTING_SHA)
        effects = proven_helper_effects_for_rom("SH7058", ROM_SHA)
        self.assertEqual(effects[0x224EC]["clobbered_registers"], (0, 1, 2, 5, 7))
        self.assertIn("ev:wo65904", entry["source_evidence_refs"])

    def test_two_calls_for_one_table_attach_only_exact_graph_call(self):
        graph = load_graph()
        document = make_document()
        result = self.merge(graph=graph, document=document)
        node_ids = {node["node_id"] for node in result["nodes"]}
        self.assertIn("static-flow-store-00085B34-FFFF29F6", node_ids)
        self.assertIn("static-flow-store-00085B38-FFFF37AE", node_ids)
        self.assertNotIn("static-flow-store-00086008-FFFF2910", node_ids)
        self.assertTrue(any(
            item.get("extension_id") == "per-call-static-flow-0000F10E-00085B2E"
            for item in result["analysis_extensions"]
        ))
        self.assertFalse(any(
            edge["edge_id"].startswith("static-flow-") and "00086000" in edge["edge_id"]
            for edge in result["edges"]
        ))

    def test_query_origin_becomes_call_scoped_derived_path(self):
        result = self.merge()
        self.assertTrue(any(
            edge["edge_id"] == "static-flow-query-load-0000F10E-00085B2E-5-FFFF84B8"
            and edge["basis"] == "derived"
            for edge in result["edges"]
        ))
        self.assertTrue(any(
            edge["edge_id"] == "static-flow-query-arg-0000F10E-00085B2E-5-FFFF84B8"
            and edge["basis"] == "derived"
            for edge in result["edges"]
        ))
        self.assertTrue(any(
            node.get("properties", {}).get("transform_unresolved")
            for node in result["nodes"] if node["kind"] == "register"
        ))

    def test_taint_proven_stores_use_their_explicit_r0_source_operand(self):
        result = self.merge()
        store_edge_ids = {
            edge["edge_id"] for edge in result["edges"]
            if edge["edge_id"].startswith("static-flow-tainted-store-")
        }
        self.assertEqual(len(store_edge_ids), 2)
        self.assertTrue(all("00085B2E" in edge_id for edge_id in store_edge_ids))
        self.assertTrue(all("r0" in edge_id for edge_id in store_edge_ids))
        self.assertTrue(any(
            edge["edge_id"] == "static-flow-result-taint-r0-0000F10E-00085B2E"
            and edge["basis"] == "derived"
            for edge in result["edges"]
        ))

    def test_tainted_store_uses_r2_when_that_is_the_observed_instruction_source(self):
        document = make_document(second_call=False)
        for dest in document["calls"][0]["dests"]:
            dest["instruction"] = "mov.b   r2, @(r0,r6)"
        graph = load_graph()
        add_document_evidence(graph, document)
        result = merge_per_call_static_flow(
            graph, document, static_flow_evidence_ref="ev:static-flow-calls"
        )
        r2_nodes = [
            node for node in result["nodes"]
            if node.get("properties", {}).get("register") == "R2"
            and node.get("properties", {}).get("taint_proven_by_static_tracker")
        ]
        self.assertEqual(len(r2_nodes), 1)
        self.assertFalse(any(
            node.get("node_id", "").startswith("static-flow-r0-result-")
            for node in result["nodes"]
        ))
        self.assertTrue(any(
            edge["edge_id"] == "static-flow-result-taint-r2-0000F10E-00085B2E"
            and edge["basis"] == "derived"
            for edge in result["edges"]
        ))
        store_edges = [
            edge for edge in result["edges"]
            if edge["edge_id"].startswith("static-flow-tainted-store-r2-")
        ]
        self.assertEqual(len(store_edges), 2)

    def test_near_call_store_is_heuristic_and_never_linked_from_r0(self):
        result = self.merge(document=make_document(first_tainted=False, second_call=False))
        self.assertTrue(any(
            edge["edge_id"].startswith("static-flow-near-store-")
            and edge["basis"] == "heuristic"
            for edge in result["edges"]
        ))
        self.assertFalse(any(
            edge["edge_id"].startswith("static-flow-tainted-store-")
            for edge in result["edges"]
        ))
        self.assertTrue(any(
            boundary["boundary_id"].startswith("static-flow-near-boundary-")
            for boundary in result["unresolved_boundaries"]
        ))

    def test_listing_identity_is_added_without_claiming_instruction_redecode(self):
        result = self.merge()
        self.assertEqual(result["coverage"]["source_listing_sha256"], LISTING_SHA)
        self.assertFalse(result["coverage"]["independent_redecode_performed"])
        listing = next(
            row for row in result["evidence"]
            if row["evidence_id"] == "ev:static-flow-stage16-listing"
        )
        self.assertEqual(listing["source_hash"], LISTING_SHA)
        self.assertEqual(listing["evidence_class"], "target_disassembly_listing")

    def test_production_callsite_validation_resolves_only_10f8a_listing_provenance(self):
        graph = load_graph("EL19A_F501_10F8A_32PT_UWORD.reader_trace.json")
        document = build_static_flow_call_document(
            {0x10F8A: [{
                "reader_pc": 0x648D8,
                "func": "sub_648A6",
                "helper": "sub_22FAC",
                "q_inputs": ["r6<-FFFF1064"],
                "dests": [(0xFFFF10E2, "w", 0x648DA, "mov.w r0,@(h'8e,gbr)", True)],
            }]},
            artifact_sha256=ROM_SHA,
            source_listing_sha256=LISTING_SHA,
            source_listing_path=LISTING_PATH,
        )
        document["call_site_validation"] = {
            "target_ea": 0x10F8A,
            "reader_pc": 0x648D8,
            "instruction_bytes": "42 0B",
            "assembly": "jsr @r2",
            "source_listing_sha256": LISTING_SHA,
            "listing_rom_byte_concordant": True,
            "validator": "build_static_indices.parse_listing",
        }
        add_document_evidence(graph, document)
        result = merge_per_call_static_flow(
            graph, document, static_flow_evidence_ref="ev:static-flow-calls"
        )
        unresolved = {row["boundary_id"] for row in result["unresolved_boundaries"]}
        self.assertNotIn("listing-provenance-10f8a", unresolved)
        self.assertIn("forward-query-operand-identity", unresolved)
        self.assertIn("physical-input-output-domain", unresolved)
        resolved = next(
            row for row in result["resolved_boundaries"]
            if row["boundary_id"] == "listing-provenance-10f8a"
        )
        self.assertEqual(resolved["source_listing_sha256"], LISTING_SHA)
        self.assertFalse(resolved["independent_redecode_performed"])
        extension = next(
            row for row in result["analysis_extensions"]
            if row.get("extension_id") == "per-call-static-flow-00010F8A-000648D8"
        )
        self.assertEqual(extension["resolved_boundary_ids"], ["listing-provenance-10f8a"])

    def test_callsite_validation_rejects_wrong_call_pc_or_unconcordant_listing(self):
        document = build_static_flow_call_document(
            {0x10F8A: [{
                "reader_pc": 0x648D8,
                "func": "sub_648A6",
                "helper": "sub_22FAC",
                "q_inputs": [],
                "dests": [],
            }]},
            artifact_sha256=ROM_SHA,
            source_listing_sha256=LISTING_SHA,
            source_listing_path=LISTING_PATH,
        )
        document["call_site_validation"] = {
            "target_ea": 0x10F8A,
            "reader_pc": 0x648D9,
            "instruction_bytes": "42 0B",
            "assembly": "jsr @r2",
            "source_listing_sha256": LISTING_SHA,
            "listing_rom_byte_concordant": True,
            "validator": "build_static_indices.parse_listing",
        }
        graph = load_graph("EL19A_F501_10F8A_32PT_UWORD.reader_trace.json")
        add_document_evidence(graph, document)
        with self.assertRaises(StaticFlowAdapterError):
            merge_per_call_static_flow(
                graph, document, static_flow_evidence_ref="ev:static-flow-calls"
            )

        document["call_site_validation"]["reader_pc"] = 0x648D8
        document["call_site_validation"]["listing_rom_byte_concordant"] = False
        with self.assertRaises(StaticFlowAdapterError):
            static_flow_document_sha256(document)

    def test_graph_and_document_are_not_mutated(self):
        graph = load_graph()
        document = make_document()
        add_document_evidence(graph, document)
        before_graph = copy.deepcopy(graph)
        before_document = copy.deepcopy(document)
        merge_per_call_static_flow(
            graph, document, static_flow_evidence_ref="ev:static-flow-calls"
        )
        self.assertEqual(graph, before_graph)
        self.assertEqual(document, before_document)

    def test_enriched_graph_passes_core_validator_with_only_expected_warning(self):
        result = self.merge()
        warnings = validate_trace_graph(result)
        self.assertEqual(len(warnings), 1)
        self.assertIn("derived 240", warnings[0])

    def test_document_rom_must_match_graph_rom(self):
        document = make_document()
        document["artifact_sha256"] = "0" * 64
        graph = load_graph()
        add_document_evidence(graph, document)
        with self.assertRaises(StaticFlowAdapterError):
            merge_per_call_static_flow(graph, document, static_flow_evidence_ref="ev:static-flow-calls")

    def test_target_and_call_pc_must_match_exactly(self):
        for target_ea, reader_pc in ((0x0F200, 0x85B2E), (0x0F10E, 0x85B2F)):
            document = make_document(second_call=False)
            document["calls"][0]["target_ea"] = target_ea
            document["calls"][0]["reader_pc"] = reader_pc
            graph = load_graph()
            add_document_evidence(graph, document)
            with self.assertRaises(StaticFlowAdapterError):
                merge_per_call_static_flow(graph, document, static_flow_evidence_ref="ev:static-flow-calls")

    def test_helper_ea_must_match_exact_graph_call_helper(self):
        document = make_document(first_helper="sub_22E11", second_call=False)
        graph = load_graph()
        add_document_evidence(graph, document)
        with self.assertRaises(StaticFlowAdapterError):
            merge_per_call_static_flow(graph, document, static_flow_evidence_ref="ev:static-flow-calls")

    def test_evidence_hash_must_match_serialized_static_flow_document(self):
        graph = load_graph()
        document = make_document()
        add_document_evidence(graph, document, digest="0" * 64)
        with self.assertRaises(StaticFlowAdapterError):
            merge_per_call_static_flow(graph, document, static_flow_evidence_ref="ev:static-flow-calls")

    def test_missing_evidence_reference_is_rejected(self):
        with self.assertRaises(StaticFlowAdapterError):
            merge_per_call_static_flow(load_graph(), make_document(), static_flow_evidence_ref="missing")

    def test_existing_listing_hash_conflict_is_rejected(self):
        graph = load_graph()
        graph["coverage"]["source_listing_sha256"] = "0" * 64
        document = make_document()
        add_document_evidence(graph, document)
        with self.assertRaises(StaticFlowAdapterError):
            merge_per_call_static_flow(graph, document, static_flow_evidence_ref="ev:static-flow-calls")

    def test_unparsed_query_origin_is_preserved_as_unresolved(self):
        document = make_document(second_call=False)
        document["calls"][0]["q_inputs"] = ["r5<-not-a-ram-cell"]
        graph = load_graph()
        add_document_evidence(graph, document)
        result = merge_per_call_static_flow(graph, document, static_flow_evidence_ref="ev:static-flow-calls")
        self.assertTrue(any(
            boundary["boundary_id"].startswith("static-flow-query-unparsed-")
            for boundary in result["unresolved_boundaries"]
        ))

    def test_duplicate_call_pc_for_same_target_is_rejected(self):
        calls = raw_calls(second_call=False)[0x0F10E]
        calls.append(copy.deepcopy(calls[0]))
        with self.assertRaises(StaticFlowAdapterError):
            build_static_flow_call_document(
                {0x0F10E: calls},
                artifact_sha256=ROM_SHA,
                source_listing_sha256=LISTING_SHA,
                source_listing_path=LISTING_PATH,
            )

    def test_export_writer_hash_matches_exact_file_bytes(self):
        document = make_document()
        with tempfile.TemporaryDirectory() as temp_dir:
            path = pathlib.Path(temp_dir) / "nested" / "static_flow.json"
            digest = write_static_flow_call_document(path, document)
            self.assertEqual(digest, hashlib.sha256(path.read_bytes()).hexdigest())
            reread = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(canonical_static_flow_json(reread), path.read_text(encoding="utf-8"))

    def test_canonical_export_is_deterministic(self):
        one = make_document()
        two = make_document()
        self.assertEqual(canonical_static_flow_json(one), canonical_static_flow_json(two))
        self.assertEqual(static_flow_document_sha256(one), static_flow_document_sha256(two))

    def test_adapter_is_idempotent(self):
        graph = load_graph()
        document = make_document()
        add_document_evidence(graph, document)
        once = merge_per_call_static_flow(graph, document, static_flow_evidence_ref="ev:static-flow-calls")
        twice = merge_per_call_static_flow(once, document, static_flow_evidence_ref="ev:static-flow-calls")
        self.assertEqual(once, twice)


if __name__ == "__main__":
    unittest.main()
