#!/usr/bin/env python3
"""Comprehensive Reader Trace v0.2 acceptance tests (WO70071 / WO70070 matrix).

Covers all synthetic requirements SYN-CFG-01..08, SYN-STATE-01..07,
SYN-HELP-01..04, SYN-ENV-01..03, SYN-MIG-01..02, SYN-EVID-01..02,
SYN-DEC-01, SYN-FND-01, and checks production v0.1 golden immutability and
binary availability gates (PROD-*). Stdlib only; no fabricated ROM outputs.
"""
from __future__ import annotations

import ast
import copy
import hashlib
import json
import pathlib
import platform
import struct
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from lib.romtool.processors.sh705x import (  # noqa: E402
    build_bounded_cfg,
    classify_delay_slot,
    decode_instruction,
    instruction_support,
    pool_reference_status,
    resolve_pc_relative_pool,
)
from tools.reader_trace_graph import (  # noqa: E402
    CFG_SCHEMA_VERSION,
    SCHEMA_VERSION,
    SCHEMA_VERSION_V0_2,
    TraceValidationError,
    canonical_json,
    compute_deterministic_id,
    migrate_trace_graph_v01_to_v02,
    trace_sha256,
    validate_trace_graph,
)
from tools.reader_trace_static_flow_adapter import (  # noqa: E402
    StaticFlowAdapterError,
    build_static_flow_call_document,
    build_v02_trace_graph,
    main as adapter_cli_main,
    proven_helper_effects_for_rom,
    proven_indirect_call_targets_for_rom,
    resolve_helper_effect,
    select_exact_static_flow_call,
    static_flow_document_sha256,
)

EL19A_ROM_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"
EL19A_ROM_MD5 = "46991697c502052752a2cabcb84c9e27"
LISTING_SHA256 = "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549"
LISTING_PATH = (
    "EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip"
    "#EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst"
)
GOLDEN_DIR = REPO_ROOT / "EVIDENCE" / "READER_TRACE_V0_1"
V02_DIR = REPO_ROOT / "EVIDENCE" / "READER_TRACE_V0_2"
ROM_CANDIDATE_PATHS = (
    REPO_ROOT / "VERSA f501.bin",
    REPO_ROOT / "EVIDENCE" / "VERSA f501.bin",
)
GOLDEN_V01_SHA256 = {
    "EL19A_F501_0F10E.reader_trace.json": "f6e49080123babebb89d4d97cb9c41a708d33a1752becbad45b78219a05127bb",
    "EL19A_F501_10F8A_32PT_UWORD.reader_trace.json": "9ce337e5228779885b2b13335eb8fbebc49eeeaba32102326c0b00ca7fe22169",
    "EL19A_F501_0AFF2_2AXIS.reader_trace.json": "bdb1e16b19b0bdea887ff340c6ee30eced5c2676f0ebbc5efaa14e95ee7bb28b",
    "EL19A_F501_0F10E.reader_trace.production_enriched.json": "ba2d59170bd80cfe90b5fa7ea630d56b6c584959e72f9f117cb71a6ecfdd7d92",
    "EL19A_F501_10F8A.reader_trace.production_enriched.json": "605dcbd34b127bc9c1c23384f77f9b9a717cf0420d0ae556083d7f0384fc3e6f",
    "EL19A_F501_0F10E_static_flow_calls.json": "d50e2cc991f326fb987ac720d15953bbd85692826ac1225c3134d261f37ca463",
    "EL19A_F501_10F8A_static_flow_calls.json": "10ec51a93ba5ab6892cf4373cf5e0c42959e34e32da62a48e528b9a16630e76c",
}


def _find_versa_rom() -> pathlib.Path | None:
    for candidate in ROM_CANDIDATE_PATHS:
        if candidate.is_file():
            return candidate
    return None


def _pack_words(size: int, words_at_pc: dict[int, int], longs_at_ea: dict[int, int] | None = None) -> bytes:
    buf = bytearray(b"\x00\x09" * (size // 2))
    for pc, word in words_at_pc.items():
        struct.pack_into(">H", buf, pc, word & 0xFFFF)
    for ea, val in (longs_at_ea or {}).items():
        struct.pack_into(">I", buf, ea, val & 0xFFFFFFFF)
    return bytes(buf)


def _make_synthetic_v01_graph(
    rom_bytes: bytes,
    *,
    target_ea: int = 0x0F10E,
    call_pc: int = 0x0010,
    helper_ea: int = 0x22E10,
    call_form: str = "indirect_jsr",
) -> dict:
    rom_sha = hashlib.sha256(rom_bytes).hexdigest()
    payload = b"\x01" * 16
    payload_sha = hashlib.sha256(payload).hexdigest()
    return {
        "schema_version": SCHEMA_VERSION,
        "data_model_version": "sh705x-datamodel-v1.0.0",
        "trace_id": f"syn-{target_ea:05X}-{call_pc:05X}",
        "artifact": {
            "artifact_id": "syn-rom",
            "processor_family": "SH7058",
            "decoded_sha256": rom_sha,
            "source_path": "synthetic/rom.bin",
        },
        "target_object": {
            "ea": target_ea,
            "dimensions": [16, 1],
            "storage_type": "uint8",
            "byte_extent": 16,
            "payload_sha256": payload_sha,
        },
        "call_ref": {
            "call_id": f"call-{call_pc:05X}",
            "call_pc": call_pc,
            "helper_ea": helper_ea,
            "call_form": call_form,
        },
        "evidence": [
            {
                "evidence_id": "ev:syn-report",
                "source_path": "synthetic/report.md",
                "hash_algorithm": "sha256",
                "source_hash": "a" * 64,
                "anchor": "Synthetic unit fixture",
                "evidence_class": "synthetic_report",
                "status": "synthetic",
                "extraction_method": "unit_test",
            },
            {
                "evidence_id": "ev:wo70013",
                "source_path": "CONTROL/WO70013.md",
                "hash_algorithm": "git_blob_sha1",
                "source_hash": "b" * 40,
                "anchor": "sub_22E10",
                "evidence_class": "reported_wo",
                "status": "synthetic",
                "extraction_method": "unit_test",
            },
            {
                "evidence_id": "ev:fnd-000026",
                "source_path": "FINDINGS/FND-000026.md",
                "hash_algorithm": "git_blob_sha1",
                "source_hash": "c" * 40,
                "anchor": "sub_22E10",
                "evidence_class": "reported_finding",
                "status": "synthetic",
                "extraction_method": "unit_test",
            },
        ],
        "nodes": [
            {
                "node_id": "tbl-0",
                "kind": "rom_object",
                "label": "target",
                "address": {"space": "rom_ea", "value": target_ea},
                "confidence": "high",
                "evidence_refs": ["ev:syn-report"],
            },
            {
                "node_id": f"code-{call_pc:05x}",
                "kind": "code_site",
                "label": "call site",
                "address": {"space": "rom_ea", "value": call_pc},
                "confidence": "medium",
                "evidence_refs": ["ev:syn-report"],
            },
            {
                "node_id": f"helper-{helper_ea:05x}",
                "kind": "lookup_helper",
                "label": f"sub_{helper_ea:05X}",
                "address": {"space": "rom_ea", "value": helper_ea},
                "confidence": "medium",
                "evidence_refs": ["ev:syn-report"],
            },
            {
                "node_id": "ram-q",
                "kind": "ram_cell",
                "label": "query ram",
                "address": {"space": "ram_ea", "value": "0xFFFF84B8"},
                "confidence": "medium",
                "evidence_refs": ["ev:syn-report"],
            },
            {
                "node_id": "cons-0",
                "kind": "consumer",
                "label": "first software consumer",
                "address": {"space": "rom_ea", "value": call_pc + 8},
                "confidence": "medium",
                "evidence_refs": ["ev:syn-report"],
            },
        ],
        "edges": [
            {
                "edge_id": "e1",
                "from_node": f"code-{call_pc:05x}",
                "to_node": f"helper-{helper_ea:05x}",
                "relation": "calls",
                "basis": "reported_observation",
                "confidence": "medium",
                "evidence_refs": ["ev:syn-report"],
            }
        ],
        "lookup_contract": {
            "query_source_node": "ram-q",
            "helper_node": f"helper-{helper_ea:05x}",
            "query_type": {"storage": "uint8"},
            "axis_model": {"start": 0, "step": 16, "point_count": 16, "reported_last_coordinate": 224},
            "interpolation": "linear",
            "upper_boundary": 240,
        },
        "unresolved_boundaries": [
            {
                "boundary_id": "beyond-first-consumer",
                "at_node": "cons-0",
                "reason": "Downstream stops at first software consumer.",
                "required_evidence": "Downstream trace",
            },
            {
                "boundary_id": "physical-function-and-units",
                "at_node": "tbl-0",
                "reason": "Physical units and meaning are unresolved.",
                "required_evidence": "Target calibration proof",
            },
        ],
        "coverage": {
            "start": "call_site",
            "stop": "first_consumer",
            "source_listing_sha256": None,
            "independent_redecode_performed": False,
        },
        "semantic_disposition": {
            "physical_identity": "unresolved",
            "promotion": "not_supported",
            "evidence_grade": "reported_observation",
        },
    }


class ReaderTraceV02AcceptanceTests(unittest.TestCase):
    # SYN-CFG-01: CFG blocks, half-open intervals, fields
    def test_syn_cfg_01_basic_blocks_half_open_and_fields(self):
        rom = _pack_words(
            0x40,
            {
                0x00: 0xE50A,  # mov #10, r5
                0x02: 0x7502,  # add #2, r5
                0x04: 0x000B,  # rts
                0x06: 0x0009,  # nop (delay slot)
            },
        )
        v01 = _make_synthetic_v01_graph(rom, call_pc=0x00, helper_ea=0x22FAC)
        v02 = build_v02_trace_graph(v01, rom_bytes=rom, entry_pc=0x00)
        cfg = v02["cfg"]
        self.assertEqual(cfg["schema"], CFG_SCHEMA_VERSION)
        entry_blk = cfg["blocks"][0]
        self.assertEqual(entry_blk["start_pc"], 0x00)
        self.assertEqual(entry_blk["end_pc_exclusive"], 0x06)
        self.assertEqual([i["pc"] for i in entry_blk["instructions"]], [0x00, 0x02, 0x04])
        self.assertEqual(entry_blk["instructions"][0]["word_hex"], "0xE50A")
        self.assertEqual(entry_blk["instructions"][0]["decode_status"], "supported")
        self.assertIn("imm8", entry_blk["instructions"][0]["fields"])

    # SYN-CFG-02: conditional_true / conditional_false edges + unknown boundary
    def test_syn_cfg_02_conditional_branches_emit_both_heuristic_edges(self):
        rom = _pack_words(
            0x40,
            {
                0x00: 0x8902,  # bt +2 -> pc = 0 + 4 + 4 = 0x08
                0x02: 0x000B,  # rts (fallthrough)
                0x04: 0x0009,  # nop
                0x08: 0x000B,  # rts (taken)
                0x0A: 0x0009,  # nop
            },
        )
        cfg = build_bounded_cfg(rom, 0x00)
        cond_edges = [e for e in cfg["edges"] if e["kind"] in ("conditional_true", "conditional_false")]
        self.assertEqual({e["kind"] for e in cond_edges}, {"conditional_true", "conditional_false"})
        for e in cond_edges:
            self.assertEqual(e["basis"], "heuristic")
            self.assertEqual(e["confidence"], "low")
            self.assertEqual(e["branch_condition_node"], "cond-00000")
        self.assertTrue(any(b["boundary_id"] == "conditional-condition-unknown-0x00000" for b in cfg["boundaries"]))

    # SYN-CFG-03: delay slot distinct edge + OOB boundary
    def test_syn_cfg_03_delay_slot_edge_and_out_of_bounds_boundary(self):
        # In-bounds delayed conditional branch where slot modifies R5
        rom = _pack_words(
            0x40,
            {
                0x00: 0x8F01,  # bf.s +1 -> taken=0x06, fall=0x04
                0x02: 0xE52A,  # delay slot: mov #42, r5
                0x04: 0x000B,  # rts
                0x06: 0x000B,  # rts
                0x08: 0x0009,
            },
        )
        slot = classify_delay_slot(rom, 0x00, "conditional_branch_delayed")
        self.assertEqual(slot["status"], "present")
        cfg = build_bounded_cfg(rom, 0x00)
        slot_edges = [e for e in cfg["edges"] if e["kind"] == "delay_slot" and e["from_block"] == "blk-00000"]
        self.assertEqual(len(slot_edges), 1)
        slot_blk = next(b for b in cfg["blocks"] if b["block_id"] == slot_edges[0]["to_block"])
        self.assertEqual(slot_blk["instructions"][0]["delay_slot_of_pc"], 0x00)
        # Verify delay-slot effects happened BEFORE conditional edges (branch targets see r5=42)
        cond_edges = [e for e in cfg["edges"] if e["kind"] in ("conditional_true", "conditional_false")]
        self.assertTrue(all(e["from_block"] == slot_blk["block_id"] for e in cond_edges))

        # Out-of-bounds delay slot triggers delay-slot-out-of-bounds
        trunc = _pack_words(0x04, {0x02: 0xA000})  # bra at very last 2 bytes of ROM
        oob_slot = classify_delay_slot(trunc, 0x02, "bra")
        self.assertEqual(oob_slot["status"], "unavailable")
        self.assertEqual(oob_slot["reason"], "delay_slot_out_of_bounds")
        oob_cfg = build_bounded_cfg(trunc, 0x02)
        self.assertEqual(oob_cfg["unknown_transitions"][0]["reason"], "delay_slot_out_of_bounds")
        self.assertTrue(any(b["boundary_id"] == "delay-slot-out-of-bounds" for b in oob_cfg["boundaries"]))

    # SYN-CFG-04 & SYN-HELP-03: call/return edges + unknown callee termination
    def test_syn_cfg_04_and_syn_help_03_calls_returns_and_unknown_callee(self):
        # Case A: proven callee sub_22E10 on matched EL19A hash -> call + return edges, R0-R7 clobbered, GBR & R8 preserved
        rom = _pack_words(
            0x30,
            {
                0x00: 0xD203,  # mov.l @(0x10), r2 = 0x22E10
                0x02: 0x420B,  # jsr @r2 (call_pc=0x02, slot=0x04, fall=0x06)
                0x04: 0xE507,  # delay slot: mov #7, r5
                0x06: 0x000B,  # rts
                0x08: 0x0009,  # nop
            },
            {0x10: 0x00022E10},
        )
        proven_effects = {
            0x22E10: {
                "register_effects_proven": True,
                "clobbered_registers": tuple(range(8)),
                "preserves_gbr": True,
                "return_register": 0,
            }
        }
        cfg = build_bounded_cfg(rom, 0x00, helper_effects_by_ea=proven_effects)
        self.assertTrue(any(e["kind"] == "call" and e.get("helper_ea") == 0x22E10 and e.get("helper_symbol") == "sub_22E10" for e in cfg["edges"]))
        self.assertTrue(any(e["kind"] == "return" and e["to_block"] == "blk-00006" for e in cfg["edges"]))

        # Case B: unknown callee sub_99990 -> terminates with unknown-callee-effects-0x00002
        rom_unk = _pack_words(
            0x30,
            {
                0x00: 0xD203,
                0x02: 0x420B,
                0x04: 0x0009,
                0x06: 0x000B,
                0x08: 0x0009,
            },
            {0x10: 0x00099990},
        )
        cfg_unk = build_bounded_cfg(rom_unk, 0x00, helper_effects_by_ea=proven_effects)
        self.assertTrue(any(b["boundary_id"] == "unknown-callee-effects-0x00002" for b in cfg_unk["boundaries"]))
        self.assertTrue(any(u["reason"] == "unknown-callee-effects-0x00002" for u in cfg_unk["unknown_transitions"]))
        # Return path did not execute blk-00006 as a derived return edge
        self.assertFalse(any(e["kind"] == "return" for e in cfg_unk["edges"]))

    # SYN-CFG-05: merge alternatives retained + conflict boundary
    def test_syn_cfg_05_merge_retains_disagreeing_alternatives(self):
        # bt +2 -> true branch at 0x0A sets r5=9 -> bra 0x10
        # fallthrough at 0x02 sets r5=1 -> bra 0x10
        # merge at 0x10 retains both state alternatives & marks conflicting!
        rom = _pack_words(
            0x30,
            {
                0x00: 0x8903,  # bt 0x0A (0+4+6 = 0x0A)
                0x02: 0xE501,  # mov #1, r5
                0x04: 0xA004,  # bra 0x10 (4+4+8 = 0x10)
                0x06: 0x0009,  # nop (slot)
                0x08: 0x0009,  # pad
                0x0A: 0xE509,  # mov #9, r5
                0x0C: 0xA000,  # bra 0x10 (0x0C+4+0 = 0x10)
                0x0E: 0x0009,  # nop (slot)
                0x10: 0x000B,  # rts
                0x12: 0x0009,  # nop
            },
        )
        cfg = build_bounded_cfg(rom, 0x00)
        merge = next(m for m in cfg["merges"] if m["at_pc"] == 0x10)
        self.assertEqual(len(merge["alternatives"]), 2)
        self.assertEqual(merge["resolution_status"], "conflicting")
        self.assertTrue(any(b["boundary_id"] == "branch-merge-conflict-0x00010" for b in cfg["boundaries"]))

    # SYN-CFG-06A: SH-2 STS.L/STC.L predecrement stores advance without claiming memory values
    def test_syn_cfg_06a_system_register_predecrement_store(self):
        self.assertEqual(instruction_support(0x4F22)["status"], "supported")  # STS.L PR,@-R15
        self.assertEqual(instruction_support(0x4F12)["status"], "supported")  # STS.L MACL,@-R15
        self.assertEqual(instruction_support(0x4F13)["status"], "supported")  # STC.L GBR,@-R15
        rom = _pack_words(0x40, {
            0x00: 0x4F22,  # STS.L PR,@-R15
            0x02: 0xB00E,  # BSR 0x022
            0x04: 0x0009,  # delay-slot NOP
        })
        cfg = build_bounded_cfg(rom, 0x00, initial_registers={15: 0xFFFF9000})
        self.assertEqual(cfg["unsupported_transitions"], [])
        self.assertTrue(any(
            item.get("kind") == "predecrement"
            and item.get("register") == "R15"
            and item.get("delta") == -4
            and item.get("memory_value_modelled") is False
            for item in cfg["transforms"]
        ))
        call = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x02)
        self.assertEqual(call["pre_delay_slot_registers"]["R15"], 0xFFFF8FFC)

    # SYN-CFG-06B: fixed logical right shifts preserve exact register arithmetic
    def test_syn_cfg_06b_fixed_logical_right_shifts(self):
        self.assertEqual(instruction_support(0x4609)["status"], "supported")  # SHLR2 R6
        self.assertEqual(instruction_support(0x4419)["status"], "supported")  # SHLR8 R4
        self.assertEqual(instruction_support(0x4429)["status"], "supported")  # SHLR16 R4
        rom = _pack_words(0x40, {
            0x00: 0x4609,  # SHLR2 R6
            0x02: 0xB00E,  # BSR 0x022
            0x04: 0x0009,  # delay-slot NOP
        })
        cfg = build_bounded_cfg(rom, 0x00, initial_registers={6: 0x12345678})
        self.assertEqual(cfg["unsupported_transitions"], [])
        call = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x02)
        self.assertEqual(call["pre_delay_slot_registers"]["R6"], 0x048D159E)
        self.assertTrue(any(
            item.get("kind") == "shift"
            and item.get("register") == "R6"
            and item.get("bits") == -2
            for item in cfg["transforms"]
        ))

    # SYN-CFG-06C: LDC GBR/VBR records system-register writes without corrupting GPR state
    def test_syn_cfg_06c_ldc_control_register_write(self):
        self.assertEqual(instruction_support(0x401E)["status"], "supported")  # LDC R0,GBR
        self.assertEqual(instruction_support(0x402E)["status"], "supported")  # LDC R0,VBR
        rom = _pack_words(0x40, {
            0x00: 0x401E,  # LDC R0,GBR
            0x02: 0xB00E,  # BSR 0x022
            0x04: 0x0009,  # delay-slot NOP
        })
        cfg = build_bounded_cfg(rom, 0x00, initial_registers={0: 0xFFFF8A20})
        self.assertEqual(cfg["unsupported_transitions"], [])
        call = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x02)
        self.assertEqual(call["pre_delay_slot_registers"]["R0"], 0xFFFF8A20)
        self.assertTrue(any(
            item.get("kind") == "system_register_write"
            and item.get("register") == "GBR"
            and item.get("source") == "R0"
            and item.get("source_value") == 0xFFFF8A20
            for item in cfg["transforms"]
        ))

    # SYN-CFG-06D: immediate R0 logic and GBR-indexed byte operations stay distinct
    def test_syn_cfg_06d_immediate_r0_and_gbr_indexed_byte_ops(self):
        for word in (0xC880, 0xC9A5, 0xCAA5, 0xCBA5, 0xCC80, 0xCDA5, 0xCEA5, 0xCFA5):
            self.assertEqual(instruction_support(word)["status"], "supported", hex(word))
        rom = _pack_words(0x40, {
            0x00: 0xC880,  # TST #0x80,R0
            0x02: 0xC9A5,  # AND #0xA5,R0
            0x04: 0xCBA5,  # OR #0xA5,R0
            0x06: 0xCAA5,  # XOR #0xA5,R0
            0x08: 0xCC80,  # TST.B #0x80,@(R0,GBR)
            0x0A: 0xCDA5,  # AND.B #0xA5,@(R0,GBR)
            0x0C: 0xB007,  # BSR 0x01E
            0x0E: 0x0009,  # delay-slot NOP
        })
        cfg = build_bounded_cfg(rom, 0x00, initial_registers={0: 0xFFFF8123})
        self.assertEqual(cfg["unsupported_transitions"], [])
        call = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x0C)
        self.assertEqual(call["pre_delay_slot_registers"]["R0"], 0x00)
        kinds = [x.get("kind") for x in cfg["transforms"]]
        self.assertIn("condition_code_operation", kinds)
        self.assertIn("logic_immediate_operation", kinds)
        gbr_ops = [x for x in cfg["transforms"] if x.get("kind") == "gbr_indexed_memory_operation"]
        self.assertEqual([x["operation"] for x in gbr_ops], ["TST.B", "AND.B"])
        self.assertTrue(all(not x["address_resolved"] and not x["memory_value_modelled"] for x in gbr_ops))

    # SYN-CFG-06E: T-only register ops and system-register postincrement loads are bounded
    def test_syn_cfg_06e_condition_codes_and_system_register_postincrement(self):
        for word in (0x2008, 0x3622, 0x3623, 0x3626, 0x3627,
                     0x4F17, 0x4F27, 0x4F06, 0x4F16, 0x4F26, 0xCB80):
            self.assertEqual(instruction_support(word)["status"], "supported", hex(word))
        rom = _pack_words(0x40, {
            0x00: 0x2008,  # TST R0,R0
            0x02: 0x3622,  # CMP/HS R2,R6
            0x04: 0x4F17,  # LDC.L @R15+,GBR
            0x06: 0xB00A,  # BSR 0x022
            0x08: 0x0009,  # delay-slot NOP
        })
        cfg = build_bounded_cfg(rom, 0x00, initial_registers={
            0: 0x12345678, 2: 0x00000002, 6: 0x00000001, 15: 0xFFFF9000,
        })
        self.assertEqual(cfg["unsupported_transitions"], [])
        call = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x06)
        self.assertEqual(call["pre_delay_slot_registers"]["R15"], 0xFFFF9004)
        kinds = [x.get("kind") for x in cfg["transforms"]]
        self.assertIn("condition_code_operation", kinds)
        post = next(x for x in cfg["transforms"] if x.get("kind") == "postincrement_system_register_load")
        self.assertEqual(post["base_register"], "R15")
        self.assertEqual(post["delta"], 4)
        self.assertEqual(post["system_register"], "GBR")
        self.assertFalse(post["memory_value_modelled"])

    # SYN-CFG-06F: scalar arithmetic, one-bit shifts and T-dependent instructions
    def test_syn_cfg_06f_scalar_arithmetic_shifts_and_t_register_ops(self):
        for word in (0x326C, 0x3268, 0x4200, 0x4201, 0x0267,
                     0x4211, 0x4415, 0x8801, 0x0029):
            self.assertEqual(instruction_support(word)["status"], "supported", hex(word))
        rom = _pack_words(0x40, {
            0x00: 0x326C,  # ADD R6,R2
            0x02: 0x3268,  # SUB R6,R2
            0x04: 0x4200,  # SHLL R2
            0x06: 0x4201,  # SHLR R2
            0x08: 0x0267,  # MUL.L R6,R2 -> MACL
            0x0A: 0x4211,  # CMP/PZ R2
            0x0C: 0x4415,  # CMP/PL R4
            0x0E: 0x8801,  # CMP/EQ #1,R0
            0x10: 0x0029,  # MOVT R0 (T is untracked)
            0x12: 0xB006,  # BSR 0x022
            0x14: 0x0009,  # delay-slot NOP
        })
        cfg = build_bounded_cfg(rom, 0x00, initial_registers={
            0: 0x12345678, 2: 0x10, 4: 0, 6: 3,
        })
        self.assertEqual(cfg["unsupported_transitions"], [])
        call = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x12)
        self.assertEqual(call["pre_delay_slot_registers"]["R2"], 0x10)
        self.assertIsNone(call["pre_delay_slot_registers"]["R0"])
        self.assertTrue(any(x.get("kind") == "arithmetic_operation" and x.get("operation") == "ADD" for x in cfg["transforms"]))
        self.assertTrue(any(x.get("kind") == "arithmetic_operation" and x.get("operation") == "SUB" for x in cfg["transforms"]))
        self.assertTrue(any(x.get("kind") == "shift" and x.get("bits") == 1 for x in cfg["transforms"]))
        self.assertTrue(any(x.get("kind") == "shift" and x.get("bits") == -1 for x in cfg["transforms"]))
        self.assertTrue(any(x.get("kind") == "system_register_write" and x.get("register") == "MACL" for x in cfg["transforms"]))

    # SYN-CFG-06G: system-register reads, SHAR, DT, OR, XTRCT, MULU.W and CMP/EQ
    def test_syn_cfg_06g_system_register_and_common_cpu_ops(self):
        for word in (0x021A, 0x0312, 0x4221, 0x4410, 0x260B,
                     0x262D, 0x262E, 0x3620):
            self.assertEqual(instruction_support(word)["status"], "supported", hex(word))
        rom = _pack_words(0x40, {
            0x00: 0x4221,  # SHAR R2
            0x02: 0x4410,  # DT R4
            0x04: 0x260B,  # OR R0,R6
            0x06: 0x262D,  # XTRCT R2,R6
            0x08: 0x262E,  # MULU.W R2,R6 -> MACL
            0x0A: 0x3620,  # CMP/EQ R2,R6
            0x0C: 0x021A,  # STS MACL,R2 (MACL untracked)
            0x0E: 0x0312,  # STC GBR,R3 (GBR untracked)
            0x10: 0xB007,  # BSR 0x022
            0x12: 0x0009,  # delay-slot NOP
        })
        cfg = build_bounded_cfg(rom, 0x00, initial_registers={
            0: 0x0F000000, 2: 0x89ABCDEF, 3: 0x1234,
            4: 5, 6: 0x12345678,
        })
        self.assertEqual(cfg["unsupported_transitions"], [])
        call = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x10)
        self.assertEqual(call["pre_delay_slot_registers"]["R2"], None)
        self.assertEqual(call["pre_delay_slot_registers"]["R3"], None)
        self.assertEqual(call["pre_delay_slot_registers"]["R4"], 4)
        self.assertEqual(call["pre_delay_slot_registers"]["R6"], 0xE6F71F34)
        self.assertTrue(any(x.get("kind") == "shift" and x.get("arithmetic") for x in cfg["transforms"]))
        self.assertTrue(any(x.get("kind") == "data_transfer_operation" and x.get("operation") == "XTRCT" for x in cfg["transforms"]))
        self.assertTrue(any(x.get("kind") == "system_register_read" and x.get("system_register") == "MACL" for x in cfg["transforms"]))
        self.assertTrue(any(x.get("kind") == "system_register_read" and x.get("system_register") == "GBR" for x in cfg["transforms"]))

    # SYN-CFG-06H: STC SR, AND/XOR and T-dependent ADDC/SUBC
    def test_syn_cfg_06h_status_read_logic_and_carry_arithmetic(self):
        for word in (0x0002, 0x2469, 0x265A, 0x326E, 0x322A, 0x2D09, 0x2B09):
            self.assertEqual(instruction_support(word)["status"], "supported", hex(word))
        rom = _pack_words(0x40, {
            0x00: 0x0002,  # STC SR,R0 (SR is untracked)
            0x02: 0x2469,  # AND R6,R4
            0x04: 0x265A,  # XOR R5,R6
            0x06: 0x326E,  # ADDC R6,R2 (T is untracked)
            0x08: 0x322A,  # SUBC R2,R2 (T is untracked)
            0x0A: 0xB007,  # BSR 0x01C
            0x0C: 0x0009,  # delay-slot NOP
        })
        cfg = build_bounded_cfg(rom, 0x00, initial_registers={
            0: 0x12345678, 2: 0x10, 4: 0xF0F0, 5: 0x00FF, 6: 0x0FF0,
        })
        self.assertEqual(cfg["unsupported_transitions"], [])
        call = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x0A)
        self.assertIsNone(call["pre_delay_slot_registers"]["R0"])
        self.assertEqual(call["pre_delay_slot_registers"]["R4"], 0x00F0)
        self.assertEqual(call["pre_delay_slot_registers"]["R6"], 0x0F0F)
        self.assertIsNone(call["pre_delay_slot_registers"]["R2"])
        self.assertTrue(any(x.get("kind") == "system_register_read" and x.get("system_register") == "SR" for x in cfg["transforms"]))
        self.assertTrue(any(x.get("kind") == "logic_operation" and x.get("operation") == "AND" for x in cfg["transforms"]))
        self.assertTrue(any(x.get("kind") == "logic_operation" and x.get("operation") == "XOR" for x in cfg["transforms"]))
        self.assertTrue(any(x.get("kind") == "arithmetic_operation" and x.get("operation") == "ADDC" for x in cfg["transforms"]))
        self.assertTrue(any(x.get("kind") == "arithmetic_operation" and x.get("operation") == "SUBC" for x in cfg["transforms"]))

    # SYN-CFG-06I: ROTCR and LDC SR retain unknown status semantics
    def test_syn_cfg_06i_rotate_through_carry_and_status_load(self):
        for word in (0x4224, 0x4F0E):
            self.assertEqual(instruction_support(word)["status"], "supported", hex(word))
        rom = _pack_words(0x40, {
            0x00: 0x4224,  # ROTCR R2 (T is untracked)
            0x02: 0x4F0E,  # LDC R15,SR
            0x04: 0xB00D,  # BSR 0x022
            0x06: 0x0009,  # delay-slot NOP
        })
        cfg = build_bounded_cfg(rom, 0x00, initial_registers={2: 0x12345678, 15: 0xFFFF9000})
        self.assertEqual(cfg["unsupported_transitions"], [])
        call = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x04)
        self.assertIsNone(call["pre_delay_slot_registers"]["R2"])
        self.assertEqual(call["pre_delay_slot_registers"]["R15"], 0xFFFF9000)
        self.assertTrue(any(x.get("operation") == "ROTCR" for x in cfg["transforms"]))
        self.assertTrue(any(x.get("register") == "SR" and x.get("operation") == "LDC" for x in cfg["transforms"]))

    # SYN-CFG-06J: unresolved callee return continues only with explicit unknown state
    def test_syn_cfg_06j_unknown_callee_return_candidate_path(self):
        rom = _pack_words(0x40, {
            0x00: 0xB00E,  # BSR sub_020
            0x02: 0x0009,  # delay-slot NOP
            0x04: 0xE501,  # MOV #1,R5 after possible return
            0x06: 0xB013,  # BSR sub_030
            0x08: 0x0009,  # delay-slot NOP
        })
        stopped = build_bounded_cfg(rom, 0x00, initial_registers={4: 0xFFFF9000})
        self.assertFalse(any(row["call_pc"] == 0x06 for row in stopped["call_site_states"]))
        continued = build_bounded_cfg(
            rom, 0x00, initial_registers={4: 0xFFFF9000},
            continue_after_unknown_callee=True,
        )
        candidate = next(row for row in continued["call_site_states"] if row["call_pc"] == 0x06)
        self.assertEqual(candidate["path_status"], "unresolved_callee_return_path")
        self.assertEqual(candidate["path_confidence"], "unknown")
        self.assertEqual(candidate["path_basis"], "unresolved")
        self.assertTrue(candidate["unresolved_callee_ancestry"])
        self.assertIsNone(candidate["pre_delay_slot_registers"]["R4"])
        self.assertEqual(candidate["pre_delay_slot_registers"]["R5"], 1)
        self.assertTrue(any("unknown_callee_effects" in edge.get("relation", "") for edge in continued["edges"]))

    # SYN-CFG-06K: proven helper effects invalidate only documented clobbers
    def test_syn_cfg_06k_proven_helper_effects_preserve_unclobbered_registers(self):
        rom = _pack_words(0x23000, {
            0x22D00: 0xB07A,  # BSR sub_22DF8
            0x22D02: 0x0009,  # delay-slot NOP
            0x22D04: 0xE501,  # MOV #1,R5 after helper
            0x22D06: 0xB083,  # BSR sub_22E10
            0x22D08: 0x0009,  # delay-slot NOP
        })
        effects = {
            0x22DF8: {
                "register_effects_proven": True,
                "clobbered_registers": tuple(range(7)),
                "preserves_gbr": True,
                "return_register": 0,
                "effect_id": "HE-22DF8",
                "evidence_refs": ("ev:wo70033", "ev:fnd-000028", "ev:lst-stage16"),
            },
            0x22E10: {
                "register_effects_proven": True,
                "clobbered_registers": tuple(range(8)),
                "preserves_gbr": True,
                "return_register": 0,
            },
        }
        cfg = build_bounded_cfg(
            rom, 0x22D00, helper_effects_by_ea=effects,
            initial_registers={r: 0x1000 + r for r in range(16)},
        )
        call = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x22D06)
        regs = call["pre_delay_slot_registers"]
        self.assertEqual(call["path_status"], "bounded_path_observation")
        self.assertEqual(call["path_confidence"], "medium")
        self.assertIsNone(regs["R0"])
        self.assertIsNone(regs["R4"])
        self.assertEqual(regs["R5"], 1)
        self.assertEqual(regs["R7"], 0x1007)
        self.assertEqual(regs["R8"], 0x1008)
        self.assertEqual(regs["R14"], 0x100E)
        self.assertEqual(regs["R15"], 0x100F)
        self.assertTrue(call["gbr_preserved"])
        return_edge = next(
            edge for edge in cfg["edges"]
            if edge.get("relation") == "returns_from_sub_22DF8"
        )
        self.assertEqual(return_edge["helper_effect_id"], "HE-22DF8")
        self.assertIn("ev:lst-stage16", return_edge["evidence_refs"])

    # SYN-CFG-06L: sub_21AC0 preserves R2-R15 but has a conditional RAM write
    def test_syn_cfg_06l_sub_21ac0_register_and_memory_effects(self):
        rom = _pack_words(0x21B00, {
            0x21A00: 0xB05E,  # BSR sub_21AC0
            0x21A02: 0x0009,  # delay-slot NOP
            0x21A04: 0xE701,  # MOV #1,R7 after helper
            0x21A06: 0xB05B,  # BSR sub_21AC0 again
            0x21A08: 0x0009,  # delay-slot NOP
        })
        memory_effects = {
            "writes": [{
                "address": "0xFFFF983C", "width_bytes": 4,
                "value": "0x0000044E", "condition": "R0 == 0",
                "evidence_ref": "ev:wo64862",
            }],
            "stack_effect": "balanced temporary saves/restores",
        }
        effects = {
            0x21AC0: {
                "register_effects_proven": True,
                "clobbered_registers": (0, 1),
                "preserves_gbr": True,
                "return_register": 0,
                "effect_id": "HE-21AC0",
                "evidence_refs": ("ev:wo64862", "ev:wo65027", "ev:lst-stage16"),
                "memory_effects_status": "partial_known_conditional_write",
                "memory_effects": memory_effects,
            },
        }
        initial = {r: 0x1000 + r for r in range(16)}
        initial[0] = 0
        cfg = build_bounded_cfg(
            rom, 0x21A00, helper_effects_by_ea=effects,
            initial_registers=initial,
        )
        call = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x21A06)
        regs = call["pre_delay_slot_registers"]
        self.assertEqual(call["path_status"], "bounded_path_observation")
        self.assertEqual(call["path_confidence"], "medium")
        self.assertIsNone(regs["R0"])
        self.assertIsNone(regs["R1"])
        self.assertEqual(regs["R2"], 0x1002)
        self.assertEqual(regs["R3"], 0x1003)
        self.assertEqual(regs["R4"], 0x1004)
        self.assertEqual(regs["R7"], 1)
        self.assertEqual(regs["R15"], 0x100F)
        self.assertTrue(call["gbr_preserved"])
        self.assertTrue(any(
            b["boundary_id"] == "helper-memory-effects-unresolved-0x21A00"
            for b in cfg["boundaries"]
        ))
        edge = next(e for e in cfg["edges"] if e.get("relation") == "returns_from_sub_21AC0")
        self.assertEqual(edge["helper_effect_id"], "HE-21AC0")
        self.assertEqual(edge["memory_effects_status_for_call"], "partial_known_conditional_write")
        self.assertIn("ev:lst-stage16", edge["evidence_refs"])

    # SYN-CFG-06M: explicit-axis UBYTE lookup helper has bounded R0-R7 clobbers
    def test_syn_cfg_06m_sub_22efc_effects_preserve_high_registers(self):
        rom = _pack_words(0x23000, {
            0x22E00: 0xB07C,  # BSR sub_22EFC
            0x22E02: 0x0009,  # delay-slot NOP
            0x22E04: 0xE801,  # MOV #1,R8 after helper
            0x22E06: 0xB079,  # BSR sub_22EFC again
            0x22E08: 0x0009,  # delay-slot NOP
        })
        effects = {
            0x22EFC: {
                "register_effects_proven": True,
                "clobbered_registers": tuple(range(8)),
                "preserves_gbr": True,
                "return_register": 0,
                "effect_id": "HE-22EFC",
                "evidence_refs": ("ev:lst-stage16",),
                "memory_effects_status": "proven_no_persistent_writes",
                "memory_effects": {"writes": [], "stack_effect": "balanced"},
            },
        }
        cfg = build_bounded_cfg(
            rom, 0x22E00, helper_effects_by_ea=effects,
            initial_registers={r: 0x1000 + r for r in range(16)},
        )
        call = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x22E06)
        regs = call["pre_delay_slot_registers"]
        self.assertEqual(call["path_status"], "bounded_path_observation")
        self.assertEqual(call["path_confidence"], "medium")
        for reg in range(8):
            self.assertIsNone(regs[f"R{reg}"])
        self.assertEqual(regs["R8"], 1)
        for reg in range(9, 16):
            self.assertEqual(regs[f"R{reg}"], 0x1000 + reg)
        self.assertTrue(call["gbr_preserved"])
        self.assertFalse(any(
            b.get("boundary_id") == "helper-memory-effects-unresolved-0x22E00"
            for b in cfg["boundaries"]
        ))
        edge = next(e for e in cfg["edges"] if e.get("relation") == "returns_from_sub_22EFC")
        self.assertEqual(edge["helper_effect_id"], "HE-22EFC")
        self.assertIn("ev:lst-stage16", edge["evidence_refs"])

    # SYN-CFG-06N: UWORD explicit-axis wrapper uses the same proven R0-R7 effect set
    def test_syn_cfg_06n_sub_22f54_effects_preserve_high_registers(self):
        rom = _pack_words(0x23000, {
            0x22F00: 0xB028,  # BSR sub_22F54
            0x22F02: 0x0009,  # delay-slot NOP
            0x22F04: 0xE801,  # MOV #1,R8 after helper
            0x22F06: 0xB025,  # BSR sub_22F54 again
            0x22F08: 0x0009,  # delay-slot NOP
        })
        effects = {
            0x22F54: {
                "register_effects_proven": True,
                "clobbered_registers": tuple(range(8)),
                "preserves_gbr": True,
                "return_register": 0,
                "effect_id": "HE-22F54",
                "evidence_refs": ("ev:lst-stage16",),
                "memory_effects_status": "proven_no_persistent_writes",
                "memory_effects": {"writes": [], "stack_effect": "balanced"},
            },
        }
        cfg = build_bounded_cfg(
            rom, 0x22F00, helper_effects_by_ea=effects,
            initial_registers={r: 0x1000 + r for r in range(16)},
        )
        call = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x22F06)
        regs = call["pre_delay_slot_registers"]
        self.assertEqual(call["path_confidence"], "medium")
        for reg in range(8):
            self.assertIsNone(regs[f"R{reg}"])
        self.assertEqual(regs["R8"], 1)
        for reg in range(9, 16):
            self.assertEqual(regs[f"R{reg}"], 0x1000 + reg)
        self.assertTrue(call["gbr_preserved"])
        edge = next(e for e in cfg["edges"] if e.get("relation") == "returns_from_sub_22F54")
        self.assertEqual(edge["helper_effect_id"], "HE-22F54")
        self.assertIn("ev:lst-stage16", edge["evidence_refs"])

    # SYN-CFG-06O: implicit-axis UWORD helper clobbers R0-R6 and preserves R7-R15
    def test_syn_cfg_06o_sub_22e60_effects_preserve_high_registers(self):
        rom = _pack_words(0x23000, {
            0x22E50: 0xB006,  # BSR sub_22E60
            0x22E52: 0x0009,  # delay-slot NOP
            0x22E54: 0xE701,  # MOV #1,R7 after helper
            0x22E56: 0xB003,  # BSR sub_22E60 again
            0x22E58: 0x0009,  # delay-slot NOP
        })
        effects = {
            0x22E60: {
                "register_effects_proven": True,
                "clobbered_registers": tuple(range(7)),
                "preserves_gbr": True,
                "return_register": 0,
                "effect_id": "HE-22E60",
                "evidence_refs": ("ev:lst-stage16",),
                "memory_effects_status": "proven_no_persistent_writes",
                "memory_effects": {"writes": [], "stack_effect": "balanced"},
            },
        }
        cfg = build_bounded_cfg(
            rom, 0x22E50, helper_effects_by_ea=effects,
            initial_registers={r: 0x1000 + r for r in range(16)},
        )
        call = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x22E56)
        regs = call["pre_delay_slot_registers"]
        self.assertEqual(call["path_confidence"], "medium")
        for reg in range(7):
            self.assertIsNone(regs[f"R{reg}"])
        self.assertEqual(regs["R7"], 1)
        for reg in range(8, 16):
            self.assertEqual(regs[f"R{reg}"], 0x1000 + reg)
        self.assertTrue(call["gbr_preserved"])
        edge = next(e for e in cfg["edges"] if e.get("relation") == "returns_from_sub_22E60")
        self.assertEqual(edge["helper_effect_id"], "HE-22E60")
        self.assertIn("ev:lst-stage16", edge["evidence_refs"])

    # SYN-CFG-06P: sub_22B44 preserves R6 while clobbering R0-R5 and R7
    def test_syn_cfg_06p_sub_22b44_preserves_r6(self):
        rom = _pack_words(0x23000, {
            0x22B00: 0xB020,  # BSR sub_22B44
            0x22B02: 0x0009,  # delay-slot NOP
            0x22B04: 0xE801,  # MOV #1,R8 after helper
            0x22B06: 0xB01D,  # BSR sub_22B44 again
            0x22B08: 0x0009,  # delay-slot NOP
        })
        effects = {
            0x22B44: {
                "register_effects_proven": True,
                "clobbered_registers": (0, 1, 2, 3, 4, 5, 7),
                "preserves_gbr": True,
                "return_register": 0,
                "effect_id": "HE-22B44",
                "evidence_refs": ("ev:wo70033", "ev:fnd-000028", "ev:lst-stage16"),
                "memory_effects_status": "proven_no_persistent_writes",
                "memory_effects": {"writes": [], "stack_effect": "balanced"},
            },
        }
        cfg = build_bounded_cfg(
            rom, 0x22B00, helper_effects_by_ea=effects,
            initial_registers={r: 0x1000 + r for r in range(16)},
        )
        call = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x22B06)
        regs = call["pre_delay_slot_registers"]
        for reg in (0, 1, 2, 3, 4, 5, 7):
            self.assertIsNone(regs[f"R{reg}"])
        self.assertEqual(regs["R6"], 0x1006)
        self.assertEqual(regs["R8"], 1)
        for reg in range(9, 16):
            self.assertEqual(regs[f"R{reg}"], 0x1000 + reg)
        self.assertTrue(call["gbr_preserved"])
        edge = next(e for e in cfg["edges"] if e.get("relation") == "returns_from_sub_22B44")
        self.assertEqual(edge["helper_effect_id"], "HE-22B44")
        self.assertIn("ev:lst-stage16", edge["evidence_refs"])

    # SYN-CFG-06Q: sub_22E28 bounded effects preserve high registers and GBR
    def test_syn_cfg_06q_sub_22e28_threshold_and_tail_path_effects(self):
        rom = _pack_words(0x22E10, {
            0x22E00: 0xB012,  # BSR sub_22E28
            0x22E02: 0x0009,  # delay-slot NOP
            0x22E04: 0xE801,  # MOV #1,R8 after helper
            0x22E06: 0xB00F,  # BSR sub_22E28 again
            0x22E08: 0x0009,  # delay-slot NOP
        })
        effects = {
            0x22E28: {
                "register_effects_proven": True,
                "clobbered_registers": tuple(range(7)),
                "preserves_gbr": True,
                "return_register": 0,
                "effect_id": "HE-22E28",
                "evidence_refs": ("ev:lst-stage16",),
                "memory_effects_status": "proven_no_persistent_writes",
                "memory_effects": {"writes": [], "stack_effect": "balanced temporary save/restore"},
            },
        }
        cfg = build_bounded_cfg(
            rom, 0x22E00, helper_effects_by_ea=effects,
            initial_registers={r: 0x1000 + r for r in range(16)},
        )
        call = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x22E06)
        regs = call["pre_delay_slot_registers"]
        for reg in range(7):
            self.assertIsNone(regs[f"R{reg}"])
        self.assertEqual(regs["R8"], 1)
        for reg in range(9, 16):
            self.assertEqual(regs[f"R{reg}"], 0x1000 + reg)
        self.assertTrue(call["gbr_preserved"])
        edge = next(e for e in cfg["edges"] if e.get("relation") == "returns_from_sub_22E28")
        self.assertEqual(edge["helper_effect_id"], "HE-22E28")
        self.assertIn("ev:lst-stage16", edge["evidence_refs"])
        self.assertFalse(any(
            b.get("boundary_id") == "helper-memory-effects-unresolved-0x22E00"
            for b in cfg["boundaries"]
        ))

    # SYN-CFG-06S: sub_2319C nested callee effects propagate without stale GPR state
    def test_syn_cfg_06s_sub_2319c_nested_search_divide_interpolation_effects(self):
        rom = _pack_words(0x24000, {
            0x23000: 0xB0CC,  # BSR sub_2319C
            0x23002: 0x0009,  # delay-slot NOP
            0x23004: 0xE801,  # MOV #1,R8 after helper
            0x23006: 0xB0C9,  # BSR sub_2319C again
            0x23008: 0x0009,  # delay-slot NOP
        })
        effects = {
            0x2319C: {
                "register_effects_proven": True,
                "clobbered_registers": tuple(range(8)),
                "preserves_gbr": True,
                "return_register": 0,
                "effect_id": "HE-2319C",
                "evidence_refs": ("ev:lst-stage16",),
                "memory_effects_status": "proven_no_persistent_writes",
                "memory_effects": {
                    "writes": [],
                    "stack_effect": "balanced nested PR/R4 saves and callee stack use",
                },
            },
        }
        cfg = build_bounded_cfg(
            rom, 0x23000, helper_effects_by_ea=effects,
            initial_registers={r: 0x1000 + r for r in range(16)},
        )
        call = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x23006)
        regs = call["pre_delay_slot_registers"]
        for reg in range(8):
            self.assertIsNone(regs[f"R{reg}"])
        self.assertEqual(regs["R8"], 1)
        for reg in range(9, 16):
            self.assertEqual(regs[f"R{reg}"], 0x1000 + reg)
        self.assertTrue(call["gbr_preserved"])
        edge = next(e for e in cfg["edges"] if e.get("relation") == "returns_from_sub_2319C")
        self.assertEqual(edge["helper_effect_id"], "HE-2319C")
        self.assertIn("ev:lst-stage16", edge["evidence_refs"])
        self.assertEqual(edge["memory_effects_status"], "proven_no_persistent_writes")
        self.assertFalse(any(
            b.get("boundary_id") == "helper-memory-effects-unresolved-0x23000"
            for b in cfg["boundaries"]
        ))

    # SYN-CFG-06T: sub_22494 returns through R0 and only conditionally clobbers R4
    def test_syn_cfg_06t_sub_22494_absolute_value_effects(self):
        rom = _pack_words(0x23000, {
            0x22300: 0xB0C8,  # BSR sub_22494
            0x22302: 0x0009,  # delay-slot NOP
            0x22304: 0xE801,  # MOV #1,R8 after helper
            0x22306: 0xB0C5,  # BSR sub_22494 again
            0x22308: 0x0009,  # delay-slot NOP
        })
        effects = {
            0x22494: {
                "register_effects_proven": True,
                "clobbered_registers": (0, 4),
                "preserves_gbr": True,
                "return_register": 0,
                "effect_id": "HE-22494",
                "evidence_refs": ("ev:lst-stage16",),
                "memory_effects_status": "proven_no_persistent_writes",
                "memory_effects": {"writes": [], "reads": [], "stack_effect": "none"},
            },
        }
        cfg = build_bounded_cfg(
            rom, 0x22300, helper_effects_by_ea=effects,
            initial_registers={r: 0x1000 + r for r in range(16)},
        )
        call = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x22306)
        regs = call["pre_delay_slot_registers"]
        self.assertIsNone(regs["R0"])
        self.assertIsNone(regs["R4"])
        self.assertEqual(regs["R1"], 0x1001)
        self.assertEqual(regs["R2"], 0x1002)
        self.assertEqual(regs["R3"], 0x1003)
        self.assertEqual(regs["R5"], 0x1005)
        self.assertEqual(regs["R6"], 0x1006)
        self.assertEqual(regs["R7"], 0x1007)
        self.assertEqual(regs["R8"], 1)
        for reg in range(9, 16):
            self.assertEqual(regs[f"R{reg}"], 0x1000 + reg)
        self.assertTrue(call["gbr_preserved"])
        edge = next(e for e in cfg["edges"] if e.get("relation") == "returns_from_sub_22494")
        self.assertEqual(edge["helper_effect_id"], "HE-22494")
        self.assertIn("ev:lst-stage16", edge["evidence_refs"])
        self.assertFalse(any(
            b.get("boundary_id") == "helper-memory-effects-unresolved-0x22300"
            for b in cfg["boundaries"]
        ))

    # SYN-CFG-06U: sub_22448 clobbers R0 only and preserves its temporary R1 save
    def test_syn_cfg_06u_sub_22448_shift_carry_effects(self):
        rom = _pack_words(0x23000, {
            0x22300: 0xB0A2,  # BSR sub_22448
            0x22302: 0x0009,  # delay-slot NOP
            0x22304: 0xE801,  # MOV #1,R8 after helper
            0x22306: 0xB09F,  # BSR sub_22448 again
            0x22308: 0x0009,  # delay-slot NOP
        })
        effects = {
            0x22448: {
                "register_effects_proven": True,
                "clobbered_registers": (0,),
                "preserves_gbr": True,
                "return_register": 0,
                "effect_id": "HE-22448",
                "evidence_refs": ("ev:lst-stage16",),
                "memory_effects_status": "proven_no_persistent_writes",
                "memory_effects": {"writes": [], "reads": [], "stack_effect": "balanced temporary save/restore of R1"},
            },
        }
        cfg = build_bounded_cfg(
            rom, 0x22300, helper_effects_by_ea=effects,
            initial_registers={r: 0x1000 + r for r in range(16)},
        )
        call = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x22306)
        regs = call["pre_delay_slot_registers"]
        self.assertIsNone(regs["R0"])
        for reg in range(1, 8):
            self.assertEqual(regs[f"R{reg}"], 0x1000 + reg)
        self.assertEqual(regs["R8"], 1)
        for reg in range(9, 16):
            self.assertEqual(regs[f"R{reg}"], 0x1000 + reg)
        self.assertTrue(call["gbr_preserved"])
        edge = next(e for e in cfg["edges"] if e.get("relation") == "returns_from_sub_22448")
        self.assertEqual(edge["helper_effect_id"], "HE-22448")
        self.assertIn("ev:lst-stage16", edge["evidence_refs"])
        self.assertFalse(any(
            b.get("boundary_id") == "helper-memory-effects-unresolved-0x22300"
            for b in cfg["boundaries"]
        ))

    # SYN-CFG-06V: sub_22D68 composed 2D lookup preserves R6/R8-R15 and GBR
    def test_syn_cfg_06v_sub_22d68_composed_lookup_effects(self):
        rom = _pack_words(0x23000, {
            0x22D00: 0xB032,  # BSR sub_22D68
            0x22D02: 0x0009,  # delay-slot NOP
            0x22D04: 0xE801,  # MOV #1,R8 after helper
            0x22D06: 0xB02F,  # BSR sub_22D68 again
            0x22D08: 0x0009,  # delay-slot NOP
        })
        effects = {
            0x22D68: {
                "register_effects_proven": True,
                "clobbered_registers": (0, 1, 2, 3, 4, 5, 7),
                "preserves_gbr": True,
                "return_register": 0,
                "effect_id": "HE-22D68",
                "evidence_refs": ("ev:lst-stage16",),
                "memory_effects_status": "proven_no_persistent_writes",
                "memory_effects": {"writes": [], "reads": ["2D table values"], "stack_effect": "balanced PR/R4/R5 temporary saves"},
            },
        }
        cfg = build_bounded_cfg(
            rom, 0x22D00, helper_effects_by_ea=effects,
            initial_registers={r: 0x1000 + r for r in range(16)},
        )
        call = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x22D06)
        regs = call["pre_delay_slot_registers"]
        for reg in (0, 1, 2, 3, 4, 5, 7):
            self.assertIsNone(regs[f"R{reg}"])
        self.assertEqual(regs["R6"], 0x1006)
        self.assertEqual(regs["R8"], 1)
        for reg in range(9, 16):
            self.assertEqual(regs[f"R{reg}"], 0x1000 + reg)
        self.assertTrue(call["gbr_preserved"])
        edge = next(e for e in cfg["edges"] if e.get("relation") == "returns_from_sub_22D68")
        self.assertEqual(edge["helper_effect_id"], "HE-22D68")
        self.assertIn("ev:lst-stage16", edge["evidence_refs"])
        self.assertEqual(edge["memory_effects_status"], "proven_no_persistent_writes")
        self.assertFalse(any(
            b.get("boundary_id") == "helper-memory-effects-unresolved-0x22D00"
            for b in cfg["boundaries"]
        ))

    # SYN-CFG-06V: sub_64522 has five clobbers and three explicit R6-relative writes
    def test_syn_cfg_06v_sub_64522_struct_write_helper_effects(self):
        rom = _pack_words(0x64600, {
            0x64500: 0xB00F,  # BSR sub_64522
            0x64502: 0x0009,  # delay-slot NOP
            0x64504: 0xE801,  # MOV #1,R8 after helper
            0x64506: 0xB00C,  # BSR sub_64522 again
            0x64508: 0x0009,  # delay-slot NOP
        })
        effects = {
            0x64522: {
                "register_effects_proven": True,
                "clobbered_registers": (0, 2, 3, 4, 5),
                "preserves_gbr": True,
                "return_register": 0,
                "effect_id": "HE-64522",
                "evidence_refs": ("ev:lst-stage16",),
                "memory_effects_status": "partial_known_conditional_write",
                "memory_effects": {
                    "writes": [
                        {"address": "R6+0x4", "width_bytes": 2, "value": "selected index", "condition": "every return path", "evidence_ref": "ev:lst-stage16"},
                        {"address": "R6+0xA", "width_bytes": 2, "value": "clamped value", "condition": "every return path", "evidence_ref": "ev:lst-stage16"},
                        {"address": "R6+0x2", "width_bytes": 2, "value": "clamped value", "condition": "every return path", "evidence_ref": "ev:lst-stage16"},
                    ],
                    "stack_effect": "none",
                },
            },
        }
        cfg = build_bounded_cfg(
            rom, 0x64500, helper_effects_by_ea=effects,
            initial_registers={r: 0x1000 + r for r in range(16)},
        )
        call = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x64506)
        regs = call["pre_delay_slot_registers"]
        for reg in (0, 2, 3, 4, 5):
            self.assertIsNone(regs[f"R{reg}"])
        self.assertEqual(regs["R1"], 0x1001)
        self.assertEqual(regs["R6"], 0x1006)
        self.assertEqual(regs["R8"], 1)
        for reg in range(9, 16):
            self.assertEqual(regs[f"R{reg}"], 0x1000 + reg)
        self.assertTrue(call["gbr_preserved"])
        edge = next(e for e in cfg["edges"] if e.get("relation") == "returns_from_sub_64522")
        self.assertEqual(edge["helper_effect_id"], "HE-64522")
        self.assertEqual(edge["memory_effects_status"], "partial_known_conditional_write")
        self.assertEqual([w["address"] for w in edge["memory_effects"]["writes"]], ["R6+0x4", "R6+0xA", "R6+0x2"])
        self.assertIn("ev:lst-stage16", edge["evidence_refs"])
        memory_boundary = next(
            b for b in cfg["boundaries"]
            if b.get("boundary_id") == "helper-memory-effects-unresolved-0x64500"
        )
        self.assertIn("partial_known_conditional_write", memory_boundary["reason"])
        self.assertEqual(memory_boundary["required_evidence"], "path-conditioned helper memory-effect integration")
        self.assertEqual(memory_boundary["status"], "unresolved")

    # SYN-CFG-06W: sub_22DE0 threshold and bit-unpacked interpolation preserve high registers
    def test_syn_cfg_06w_sub_22de0_threshold_interpolation_effects(self):
        rom = _pack_words(0x23000, {
            0x22DD0: 0xB006,  # BSR sub_22DE0
            0x22DD2: 0x0009,  # delay-slot NOP
            0x22DD4: 0xE701,  # MOV #1,R7 after helper
            0x22DD6: 0xB003,  # BSR sub_22DE0 again
            0x22DD8: 0x0009,  # delay-slot NOP
        })
        effects = {
            0x22DE0: {
                "register_effects_proven": True,
                "clobbered_registers": tuple(range(7)),
                "preserves_gbr": True,
                "return_register": 0,
                "effect_id": "HE-22DE0",
                "evidence_refs": ("ev:lst-stage16",),
                "memory_effects_status": "proven_no_persistent_writes",
                "memory_effects": {"writes": [], "reads": ["threshold byte and table pair"], "stack_effect": "balanced sub_231C8 temporary R2 save/restore"},
            },
        }
        cfg = build_bounded_cfg(
            rom, 0x22DD0, helper_effects_by_ea=effects,
            initial_registers={r: 0x1000 + r for r in range(16)},
        )
        call = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x22DD6)
        regs = call["pre_delay_slot_registers"]
        for reg in range(7):
            self.assertIsNone(regs[f"R{reg}"])
        self.assertEqual(regs["R7"], 1)
        for reg in range(8, 16):
            self.assertEqual(regs[f"R{reg}"], 0x1000 + reg)
        self.assertTrue(call["gbr_preserved"])
        edge = next(e for e in cfg["edges"] if e.get("relation") == "returns_from_sub_22DE0")
        self.assertEqual(edge["helper_effect_id"], "HE-22DE0")
        self.assertIn("ev:lst-stage16", edge["evidence_refs"])
        self.assertFalse(any(
            b.get("boundary_id") == "helper-memory-effects-unresolved-0x22DD0"
            for b in cfg["boundaries"]
        ))

    # SYN-CFG-06X: pinned listing target resolves stack-spilled indirect JSR even after R2 clobber
    def test_syn_cfg_06x_pinned_indirect_target_for_stack_spill(self):
        rom = _pack_words(0x1100, {
            0x1000: 0x420B,  # JSR @R2; target not present in register state
            0x1002: 0x0009,  # delay-slot NOP
            0x1004: 0xE801,  # MOV #1,R8 after helper return
            0x1006: 0x420B,  # second JSR @R2 after helper clobbered R2
            0x1008: 0x0009,  # delay-slot NOP
        })
        profiles = proven_helper_effects_for_rom("SH7058", EL19A_ROM_SHA256)
        self.assertIn(0x22E7C, profiles)
        target_map = {
            0x1000: {
                "target_ea": 0x22E7C,
                "caller_function": "synthetic_stack_spill",
                "target_basis": "both paths store pinned function literal to a stack local",
                "evidence_refs": ["ev:lst-stage16"],
            },
            0x1006: {
                "target_ea": 0x22E7C,
                "caller_function": "synthetic_stack_spill",
                "target_basis": "both paths store pinned function literal to a stack local",
                "evidence_refs": ["ev:lst-stage16"],
            },
        }
        cfg = build_bounded_cfg(
            rom, 0x1000,
            helper_effects_by_ea=profiles,
            indirect_call_targets_by_pc=target_map,
            initial_registers={r: 0x2000 + r for r in range(16) if r != 2},
        )
        call = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x1006)
        regs = call["pre_delay_slot_registers"]
        self.assertEqual(regs["R8"], 1)
        self.assertIsNone(regs["R2"])
        self.assertFalse(any(x["reason"] == "unknown-callee-effects-0x01000" for x in cfg["unknown_transitions"]))
        self.assertFalse(any(x["reason"] == "unknown-callee-effects-0x01006" for x in cfg["unknown_transitions"]))
        call_edges = [e for e in cfg["edges"] if e.get("kind") == "call"]
        self.assertEqual([e["helper_ea"] for e in call_edges], [0x22E7C, 0x22E7C])
        self.assertTrue(all(e["basis"] == "pinned_listing_control_flow" for e in call_edges))
        self.assertTrue(all(e["target_resolution_caller"] == "synthetic_stack_spill" for e in call_edges))
        returns = [e for e in cfg["edges"] if e.get("relation") == "returns_from_sub_22E7C"]
        self.assertEqual(len(returns), 2)
        self.assertTrue(all("ev:lst-stage16" in e["evidence_refs"] for e in returns))

        conflict_cfg = build_bounded_cfg(
            _pack_words(0x1020, {0x1000: 0x420B, 0x1002: 0x0009}),
            0x1000,
            helper_effects_by_ea=profiles,
            indirect_call_targets_by_pc={
                0x1000: {"target_ea": 0x22E7C, "evidence_refs": ["ev:lst-stage16"]},
            },
            initial_registers={2: 0x1234},
        )
        self.assertTrue(any(
            b.get("boundary_id") == "indirect-call-target-conflict-0x01000"
            for b in conflict_cfg["boundaries"]
        ))
        self.assertFalse(any(
            e.get("relation") == "calls_sub_22E7C"
            for e in conflict_cfg["edges"]
        ))

    # SYN-CFG-09 (V34): pinned literal-pool indirect JMP resolves its target
    def test_syn_cfg_09_pinned_indirect_jump_resolves_listing_target(self):
        rom = _pack_words(
            0x2100,
            {
                0x1000: 0xD33F,  # MOV.L @(0x1100,PC),R3 -> literal 0x2000
                0x1002: 0x432B,  # JMP @R3
                0x1004: 0x0009,  # delay-slot NOP
                0x2000: 0x000B,  # target: RTS
                0x2002: 0x0009,  # delay-slot NOP
            },
            longs_at_ea={0x1100: 0x2000},
        )
        target_map = {
            0x1002: {
                "target_ea": 0x2000,
                "caller_function": "synthetic_sub_77608",
                "target_basis": "0x1000 mov.l literal 0x2000; 0x1002 jmp @R3",
                "evidence_refs": ["ev:synthetic-v34"],
            },
        }
        cfg = build_bounded_cfg(
            rom, 0x1000, indirect_jump_targets_by_pc=target_map
        )
        jumps = [e for e in cfg["edges"] if e.get("relation") == "indirect_jump"]
        self.assertEqual(len(jumps), 1)
        self.assertEqual(jumps[0]["to_block"], "blk-02000")
        self.assertEqual(jumps[0]["basis"], "pinned_listing_control_flow")
        self.assertEqual(jumps[0]["target_resolution_caller"], "synthetic_sub_77608")
        self.assertIn("ev:synthetic-v34", jumps[0]["evidence_refs"])
        self.assertFalse(any(
            x["reason"] == "indirect-jump-unresolved-0x01002"
            for x in cfg["unknown_transitions"]
        ))
        # Delay-slot semantics stay explicit: NOP block + delay_slot edge.
        slot_blocks = [b for b in cfg["blocks"] if b["block_id"] == "slot-01004"]
        self.assertEqual(len(slot_blocks), 1)
        self.assertEqual(slot_blocks[0]["instructions"][0]["word_hex"], "0x0009")
        self.assertTrue(any(
            e.get("kind") == "delay_slot" and e.get("to_block") == "slot-01004"
            for e in cfg["edges"]
        ))
        reached = [b for b in cfg["blocks"] if b["block_id"] == "blk-02000"]
        self.assertEqual(len(reached), 1)
        self.assertEqual(reached[0]["exit_kind"], "rts")

    # SYN-CFG-10 (V34): register/pinned target disagreement stays a boundary
    def test_syn_cfg_10_indirect_jump_target_conflict_is_unresolved(self):
        rom = _pack_words(
            0x2200,
            {
                0x1000: 0xD33F,  # MOV.L @(0x1100,PC),R3 -> literal 0x2000
                0x1002: 0x432B,  # JMP @R3
                0x1004: 0x0009,  # delay-slot NOP
                0x2000: 0x000B,  # RTS (register-proven target)
                0x2002: 0x0009,
                0x2004: 0x000B,  # RTS (pinned-but-disagreeing target)
                0x2006: 0x0009,
            },
            longs_at_ea={0x1100: 0x2000},
        )
        cfg = build_bounded_cfg(
            rom,
            0x1000,
            indirect_jump_targets_by_pc={
                0x1002: {
                    "target_ea": 0x2004,
                    "evidence_refs": ["ev:synthetic-v34"],
                },
            },
        )
        self.assertTrue(any(
            b.get("boundary_id") == "indirect-jump-target-conflict-0x01002"
            for b in cfg["boundaries"]
        ))
        self.assertTrue(any(
            x["reason"] == "indirect-jump-target-conflict-0x01002"
            for x in cfg["unknown_transitions"]
        ))
        self.assertFalse(any(
            e.get("relation") == "indirect_jump" for e in cfg["edges"]
        ))

    # SYN-CFG-11 (V34): unproven indirect JMP stays unresolved, no guessing
    def test_syn_cfg_11_unproven_indirect_jump_stays_unresolved(self):
        rom = _pack_words(0x1008, {0x1000: 0x432B, 0x1002: 0x0009})
        cfg = build_bounded_cfg(rom, 0x1000)
        self.assertTrue(any(
            x["reason"] == "indirect-jump-unresolved-0x01000"
            for x in cfg["unknown_transitions"]
        ))
        self.assertFalse(any(
            e.get("relation") == "indirect_jump" for e in cfg["edges"]
        ))
        self.assertEqual(cfg["blocks"][0]["exit_kind"], "unknown")

    # SYN-CFG-12 (V34): delay-slot effects are applied before jump validation
    def test_syn_cfg_12_delay_slot_effects_feed_jump_validation(self):
        rom = _pack_words(
            0x2100,
            {
                0x1000: 0xD33F,  # MOV.L @(0x1100,PC),R3 -> 0x2000
                0x1002: 0x432B,  # JMP @R3
                0x1004: 0x7302,  # delay-slot ADD #2,R3 -> R3 becomes 0x2002
                0x2000: 0x000B,
                0x2002: 0x0009,
            },
            longs_at_ea={0x1100: 0x2000},
        )
        cfg = build_bounded_cfg(
            rom,
            0x1000,
            indirect_jump_targets_by_pc={
                0x1002: {
                    "target_ea": 0x2000,
                    "evidence_refs": ["ev:synthetic-v34"],
                },
            },
        )
        slot = next(b for b in cfg["blocks"] if b["block_id"] == "slot-01004")
        self.assertEqual(slot["instructions"][0]["word_hex"], "0x7302")
        self.assertTrue(any(
            b.get("boundary_id") == "indirect-jump-target-conflict-0x01002"
            for b in cfg["boundaries"]
        ))
        self.assertFalse(any(
            e.get("relation") == "indirect_jump" for e in cfg["edges"]
        ))

    # SYN-CFG-13 (V34): pinned target outside the bounded function is rejected
    def test_syn_cfg_13_pinned_target_outside_function_region_rejected(self):
        rom = _pack_words(
            0x3100,
            {
                0x1000: 0xD33F,  # MOV.L @(0x1100,PC),R3 -> 0x3000
                0x1002: 0x432B,  # JMP @R3
                0x1004: 0x0009,  # delay-slot NOP
                0x3000: 0x000B,
                0x3002: 0x0009,
            },
            longs_at_ea={0x1100: 0x3000},
        )
        cfg = build_bounded_cfg(
            rom,
            0x1000,
            indirect_jump_targets_by_pc={
                0x1002: {
                    "target_ea": 0x3000,
                    "function_region": (0x1000, 0x2000),
                    "evidence_refs": ["ev:synthetic-v34"],
                },
            },
        )
        self.assertTrue(any(
            b.get("boundary_id") == "indirect-jump-target-out-of-region-0x01002"
            for b in cfg["boundaries"]
        ))
        self.assertFalse(any(
            e.get("relation") == "indirect_jump" for e in cfg["edges"]
        ))
        self.assertFalse(any(
            b.get("block_id") == "blk-03000" for b in cfg["blocks"]
        ))

    # SYN-CFG-14 (V34): unsupported target instruction is not traversed
    def test_syn_cfg_14_unsupported_target_instruction_rejected(self):
        rom = _pack_words(
            0x2100,
            {
                0x1000: 0xD33F,  # MOV.L @(0x1100,PC),R3 -> 0x2000
                0x1002: 0x432B,  # JMP @R3
                0x1004: 0x0009,  # delay-slot NOP
                0x2000: 0xF123,  # unsupported opcode at the target
            },
            longs_at_ea={0x1100: 0x2000},
        )
        cfg = build_bounded_cfg(
            rom,
            0x1000,
            indirect_jump_targets_by_pc={
                0x1002: {
                    "target_ea": 0x2000,
                    "function_region": (0x1000, 0x2100),
                    "evidence_refs": ["ev:synthetic-v34"],
                },
            },
        )
        self.assertTrue(any(
            b.get("boundary_id") == "indirect-jump-target-unsupported-0x01002"
            for b in cfg["boundaries"]
        ))
        self.assertFalse(any(
            e.get("relation") == "indirect_jump" for e in cfg["edges"]
        ))

    # SYN-CFG-15: sub_2251A preserves R3/R6 and clobbers R4 on the caller path
    def test_syn_cfg_15_sub_2251a_preserves_r3_r6_on_caller_path(self):
        rom, effects = self._two_call_2251a_fixture()
        cfg = self._two_call_cfg(rom, effects)
        second = self._second_call_state(cfg, 0x30006)
        self.assertEqual(second["path_status"], "bounded_path_observation")
        regs = second["pre_delay_slot_registers"]
        self.assertEqual(regs["R3"], 0x34)
        self.assertEqual(regs["R6"], 0x1006)
        self.assertEqual(regs["R8"], 0x77)
        self.assertIsNone(regs["R4"])
        self.assertTrue(second["gbr_preserved"])
        return_edge = next(
            edge for edge in cfg["edges"]
            if edge.get("relation") == "returns_from_sub_2FF00"
        )
        self.assertEqual(return_edge["helper_effect_id"], "HE-2251A")
        self.assertEqual(return_edge["memory_effects_status"], "proven_no_persistent_writes")

    # SYN-CFG-16: a caller-known value in a clobbered register is cleared, never kept
    def test_syn_cfg_16_clobber_is_not_overridden_by_known_caller_value(self):
        rom, effects = self._two_call_2251a_fixture()
        cfg = self._two_call_cfg(rom, effects, initial={0: 0, 2: 0x2222, 4: 0x4444})
        second = self._second_call_state(cfg, 0x30006)
        regs = second["pre_delay_slot_registers"]
        self.assertIsNone(regs["R0"])
        self.assertIsNone(regs["R2"])
        self.assertIsNone(regs["R4"])
        self.assertEqual(regs["R3"], 0x34)
        self.assertFalse(second["unresolved_callee_ancestry"])

    # SYN-CFG-17: missing evidence keeps the return explicitly unresolved
    def test_syn_cfg_17_missing_helper_evidence_stays_unresolved(self):
        rom, _ = self._two_call_2251a_fixture()
        cfg = build_bounded_cfg(
            rom, 0x30000,
            initial_registers={r: 0x1000 + r for r in range(16)},
            continue_after_unknown_callee=True,
        )
        calls = [row for row in cfg["call_site_states"] if row["call_pc"] in (0x30000, 0x30006)]
        self.assertTrue(calls)
        self.assertFalse(any(
            edge.get("helper_effect_id") for edge in cfg["edges"]
        ))
        reasons = {row["reason"] for row in cfg["unknown_transitions"]}
        self.assertIn("unknown-callee-effects-0x30000", reasons)
        self.assertIn("unknown-callee-effects-0x30006", reasons)
        self.assertTrue(all(
            row["status"] == "unresolved" for row in cfg["unknown_transitions"]
        ))

    # SYN-CFG-18: an unproven effect never promotes state to exact
    def test_syn_cfg_18_unproven_helper_effect_is_not_promoted(self):
        rom, effects = self._two_call_2251a_fixture()
        effects = {
            ea: dict(entry, register_effects_proven=False) for ea, entry in effects.items()
        }
        cfg = self._two_call_cfg(rom, effects)
        calls = [row for row in cfg["call_site_states"] if row["call_pc"] in (0x30000, 0x30006)]
        self.assertTrue(calls)
        self.assertFalse(any(
            edge.get("helper_effect_id") for edge in cfg["edges"]
        ))
        reasons = {row["reason"] for row in cfg["unknown_transitions"]}
        self.assertIn("unknown-callee-effects-0x30000", reasons)
        self.assertTrue(all(
            row["status"] == "unresolved" for row in cfg["unknown_transitions"]
        ))

    # SYN-CFG-19: sub_22DA8 preserves R4 and R8-R11 across its tail jump
    def test_syn_cfg_19_sub_22da8_preserves_r4_and_high_registers(self):
        rom, effects = self._two_call_22da8_fixture()
        cfg = self._two_call_cfg(rom, effects)
        second = self._second_call_state(cfg, 0x30006)
        regs = second["pre_delay_slot_registers"]
        self.assertEqual(regs["R4"], 0x1004)
        self.assertEqual(regs["R8"], 0x1008)
        self.assertEqual(regs["R9"], 0x1009)
        self.assertEqual(regs["R11"], 0x100B)
        self.assertIsNone(regs["R6"])
        return_edge = next(
            edge for edge in cfg["edges"]
            if edge.get("relation") == "returns_from_sub_2FF00"
        )
        self.assertEqual(return_edge["helper_effect_id"], "HE-22DA8")
        self.assertFalse(any(
            boundary["boundary_id"].startswith("helper-memory-effects-unresolved")
            for boundary in cfg["boundaries"]
        ))

    # SYN-CFG-20: HE-79320 preserves its saved registers and invalidates R4/R6 scratch.
    def test_syn_cfg_20_sub_79320_register_effects_reach_second_call(self):
        rom, effects = self._two_call_79320_fixture()
        cfg = self._two_call_cfg(rom, effects)
        second = self._second_call_state(cfg, 0x30006)
        regs = second["pre_delay_slot_registers"]
        self.assertEqual(regs["R3"], 0x1003)
        self.assertIsNone(regs["R4"])
        self.assertIsNone(regs["R5"])
        self.assertIsNone(regs["R6"])
        self.assertEqual(regs["R7"], 0x1007)
        self.assertEqual(regs["R8"], 0x77)
        self.assertEqual(regs["R9"], 0x1009)
        self.assertEqual(regs["R12"], 0x100C)
        self.assertEqual(regs["R13"], 0x100D)
        self.assertEqual(regs["R14"], 0x100E)
        self.assertEqual(regs["R15"], 0x100F)
        return_edge = next(
            edge for edge in cfg["edges"]
            if edge.get("relation") == "returns_from_sub_2FF00"
        )
        self.assertEqual(return_edge["helper_effect_id"], "HE-79320")
        self.assertEqual(return_edge["memory_effects_status_for_call"], "proven_no_persistent_writes")
        self.assertFalse(any(
            boundary["boundary_id"].startswith("helper-memory-effects-unresolved")
            for boundary in cfg["boundaries"]
        ))

    # SYN-CFG-21: JSR delay-slot MOV #10,R0 proves HE-21AC0's R0==0 write is not taken.
    def test_syn_cfg_21_nested_21ac0_conditional_write_is_absent_after_delay_slot(self):
        rom = _pack_words(0x30028, {
            0x30000: 0xBF7E,  # BSR sub_2FF00
            0x30002: 0xE00A,  # delay slot MOV #10,R0
        })
        effects = {
            0x2FF00: {
                "register_effects_proven": True,
                "clobbered_registers": (0, 1),
                "preserves_gbr": True,
                "return_register": 0,
                "effect_id": "HE-21AC0",
                "memory_effects_status": "partial_known_conditional_write",
                "memory_effects": {
                    "writes": [{
                        "address": "0xFFFF983C",
                        "width_bytes": 4,
                        "value": "0x0000044E",
                        "condition": "R0 == 0",
                    }],
                    "stack_effect": "balanced",
                },
            },
        }
        cfg = build_bounded_cfg(rom, 0x30000, helper_effects_by_ea=effects)
        return_edge = next(
            edge for edge in cfg["edges"]
            if edge.get("relation") == "returns_from_sub_2FF00"
        )
        self.assertEqual(return_edge["memory_effects_status_for_call"], "no_write_on_this_path")
        self.assertFalse(any(
            boundary["boundary_id"].startswith("helper-memory-effects-unresolved")
            for boundary in cfg["boundaries"]
        ))

    def _two_call_2251a_fixture(self):
        rom = _pack_words(0x30028, {
            0x30000: 0xBF7E,  # BSR sub_2FF00
            0x30002: 0xE334,  # delay slot MOV #0x34,R3
            0x30004: 0xE877,  # MOV #0x77,R8 after the return
            0x30006: 0xBF7B,  # BSR sub_2FF00 again
            0x30008: 0x0009,  # delay-slot NOP
        })
        return rom, {
            0x2FF00: {
                "register_effects_proven": True,
                "clobbered_registers": (0, 1, 2, 4, 5, 7),
                "preserves_gbr": True,
                "return_register": 0,
                "effect_id": "HE-2251A",
                "memory_effects_status": "proven_no_persistent_writes",
                "memory_effects": {"writes": [], "stack_effect": "balanced"},
            },
        }

    def _two_call_22da8_fixture(self):
        rom = _pack_words(0x30028, {
            0x30000: 0xBF7E,
            0x30002: 0x0009,
            0x30004: 0x0009,
            0x30006: 0xBF7B,
            0x30008: 0x0009,
        })
        return rom, {
            0x2FF00: {
                "register_effects_proven": True,
                "clobbered_registers": (0, 1, 2, 3, 5, 6, 7),
                "preserves_gbr": True,
                "return_register": 0,
                "effect_id": "HE-22DA8",
                "memory_effects_status": "proven_no_persistent_writes",
                "memory_effects": {"writes": [], "stack_effect": "balanced"},
            },
        }

    def _two_call_79320_fixture(self):
        rom = _pack_words(0x30028, {
            0x30000: 0xBF7E,
            0x30002: 0x0009,
            0x30004: 0xE877,
            0x30006: 0xBF7B,
            0x30008: 0x0009,
        })
        return rom, {
            0x2FF00: {
                "register_effects_proven": True,
                "clobbered_registers": (0, 1, 2, 4, 5, 6),
                "preserves_gbr": True,
                "return_register": 0,
                "effect_id": "HE-79320",
                "memory_effects_status": "proven_no_persistent_writes",
                "memory_effects": {"writes": [], "stack_effect": "balanced 12-byte local frame and saved callee registers"},
            },
        }

    def _two_call_cfg(self, rom, effects, initial=None):
        return build_bounded_cfg(
            rom, 0x30000,
            helper_effects_by_ea=effects,
            initial_registers=initial or {r: 0x1000 + r for r in range(16)},
        )

    def _second_call_state(self, cfg, call_pc):
        row = next(
            row for row in cfg["call_site_states"] if row["call_pc"] == call_pc
        )
        return row

    # SYN-CFG-06: unsupported opcode terminates cleanly without guessing
    def test_syn_cfg_06_unsupported_instruction_terminates_cleanly(self):
        rom = _pack_words(0x20, {0x00: 0xE501, 0x02: 0xF123, 0x04: 0x000B, 0x06: 0x0009})
        cfg = build_bounded_cfg(rom, 0x00)
        self.assertEqual(cfg["blocks"][0]["exit_kind"], "unsupported")
        self.assertEqual(cfg["unsupported_transitions"][0]["at_pc"], 0x02)
        self.assertEqual(cfg["unsupported_transitions"][0]["word_hex"], "0xF123")
        self.assertEqual(cfg["unsupported_transitions"][0]["reason"], "instruction_family_not_modelled_by_sh705x_backend")
        self.assertTrue(any(b["boundary_id"] == "unsupported-instruction-0x00002" for b in cfg["boundaries"]))

    # SYN-CFG-07: loop back-edge sets resolution_status=unresolved, no fixpoint claimed
    def test_syn_cfg_07_back_edge_loop_not_claimed_stable(self):
        rom = _pack_words(
            0x20,
            {
                0x00: 0x7501,  # add #1, r5
                0x02: 0xAFFD,  # bra -3*2 -> pc = 2 + 4 - 6 = 0x00 (back edge)
                0x04: 0x0009,  # nop
            },
        )
        cfg = build_bounded_cfg(rom, 0x00)
        back_edges = [e for e in cfg["edges"] if e.get("is_back_edge")]
        self.assertEqual(len(back_edges), 1)
        self.assertEqual(cfg["blocks"][0]["resolution_status"], "unresolved")
        self.assertTrue(any(b["boundary_id"] == "loop-state-not-stable-0x00002" for b in cfg["boundaries"]))

    # SYN-CFG-08: pool references come strictly from resolve_pc_relative_pool & OOB flagged
    def test_syn_cfg_08_pool_reference_and_unavailable_boundary(self):
        rom_ok = _pack_words(0x20, {0x00: 0xD401, 0x02: 0x000B, 0x04: 0x0009}, {0x08: 0x0000F10E})
        self.assertEqual(resolve_pc_relative_pool(rom_ok, 0x00, 0xD401), 0x0000F10E)
        # Pool load pointing past end of ROM
        rom_oob = _pack_words(0x08, {0x00: 0xD40F, 0x02: 0x000B, 0x04: 0x0009})
        pstat = pool_reference_status(rom_oob, 0x00, 0xD40F)
        self.assertEqual(pstat["status"], "unavailable")
        cfg = build_bounded_cfg(rom_oob, 0x00)
        self.assertTrue(any(b["boundary_id"] == "pool-reference-unavailable" for b in cfg["boundaries"]))

    # SYN-STATE-01 & SYN-STATE-02 & SYN-STATE-05 & SYN-STATE-06
    def test_syn_state_exact_triple_mismatch_tainted_vs_near(self):
        rom = _pack_words(
            0x40,
            {0x10: 0x420B, 0x12: 0x0009, 0x14: 0x000B, 0x16: 0x0009},
        )
        v01 = _make_synthetic_v01_graph(rom, target_ea=0x0F10E, call_pc=0x85B2E, helper_ea=0x22E10)
        doc = build_static_flow_call_document(
            {
                0x0F10E: [
                    {
                        "reader_pc": 0x85B2E,
                        "func": "sub_85AF4",
                        "helper": "sub_22E10",
                        "q_inputs": ["r5<-FFFF84B8"],
                        "dests": [
                            (0xFFFF29F6, "b", 0x85B3A, "mov.b r2, @r9", True),
                            (0xFFFF3000, "b", 0x85B48, "mov.b r1, @r9", False),
                        ],
                    },
                    {
                        "reader_pc": 0x86000,
                        "func": "sub_85F00",
                        "helper": "sub_22E10",
                        "q_inputs": ["r5<-FFFF9999"],
                        "dests": [(0xFFFF2910, "b", 0x86008, "mov.b r0, @r8", True)],
                    },
                ]
            },
            artifact_sha256=v01["artifact"]["decoded_sha256"],
            source_listing_sha256=LISTING_SHA256,
            source_listing_path=LISTING_PATH,
        )
        # Exact match (SYN-STATE-01, 05, 06)
        v02 = build_v02_trace_graph(v01, static_flow_document=doc)
        cs = v02["call_state"]
        self.assertEqual(cs["target_ea"], 0x0F10E)
        self.assertEqual(cs["call_pc"], 0x85B2E)
        self.assertEqual(cs["helper_ea"], 0x22E10)
        self.assertEqual(cs["helper_symbol"], "sub_22E10")
        self.assertEqual(cs["register_inputs"][0]["value_origin"], "r5<-FFFF84B8")
        # Tainted uses actual source_register R2 (never R0!), near stays heuristic/low
        tainted_dest = next(d for d in cs["result_destinations"] if d["taint"] is True)
        self.assertEqual(tainted_dest["source_register"], "R2")
        self.assertEqual(tainted_dest["basis"], "derived")
        near_dest = next(d for d in cs["result_destinations"] if d["taint"] is False)
        self.assertEqual(near_dest["basis"], "heuristic")
        self.assertEqual(near_dest["confidence"], "low")
        bids = {b["boundary_id"] for b in v02["unresolved_boundaries"]}
        self.assertIn("intermediate-transform-unreconstructed", bids)
        self.assertIn("near-store-not-result-0x85B48", bids)
        # Sibling reader 0x86000 did NOT leak
        self.assertFalse(any(d["ram_address"] == 0xFFFF2910 for d in cs["result_destinations"]))

        # Mismatch helper/pc/target rejects without fan-out (SYN-STATE-02)
        wrong_helper = copy.deepcopy(v01)
        wrong_helper["call_ref"]["helper_ea"] = 0x22FAC
        with self.assertRaises(StaticFlowAdapterError):
            build_v02_trace_graph(wrong_helper, static_flow_document=doc)
        v02_mismatch = build_v02_trace_graph(
            wrong_helper, static_flow_document=doc, allow_mismatch_boundary=True
        )
        self.assertTrue(any(b["boundary_id"] == "exact-call-mismatch-0x85B2E" for b in v02_mismatch["unresolved_boundaries"]))
        self.assertEqual(v02_mismatch["call_state"]["result_destinations"], [])

    # SYN-STATE-03, SYN-STATE-04, SYN-STATE-07, SYN-FND-01
    def test_syn_state_03_04_07_and_syn_fnd_01(self):
        rom = _pack_words(
            0x30,
            {
                0x00: 0x655C,  # extu.b r5, r5 -> clamp
                0x02: 0x4508,  # shll2 r5 -> shift
                0x04: 0x7501,  # add #1, r5 -> scale
                0x06: 0x8451,  # mov.b @(1, r5), r0 -> index
                0x08: 0x000B,  # rts
                0x0A: 0x0009,
            },
        )
        v01 = _make_synthetic_v01_graph(rom, call_pc=0x00, helper_ea=0x22E10)
        v02 = build_v02_trace_graph(v01, rom_bytes=rom, entry_pc=0x00)
        cs = v02["call_state"]
        self.assertEqual({x["kind"] for x in cs["transforms"]}, {"clamp", "shift", "scale", "index"})
        self.assertTrue(all(x["parameters"]["status"] == "unresolved" for x in cs["transforms"]))
        self.assertEqual(cs["consumer_refs"], ["cons-0"])
        self.assertEqual(v02["semantic_disposition"]["physical_identity"], "unresolved")
        self.assertEqual(v02["semantic_disposition"]["promotion"], "not_supported")
        bids = {b["boundary_id"] for b in v02["unresolved_boundaries"]}
        self.assertIn("register-origin-unknown", bids)
        self.assertIn("transform-parameters-unresolved", bids)
        self.assertIn("beyond-first-consumer", bids)
        self.assertIn("physical-function-and-units", bids)
        # Reported 224-vs-240 warning preserved
        warnings = validate_trace_graph(v02)
        self.assertTrue(any("240" in w for w in warnings))

    # SYN-HELP-01, SYN-HELP-02, SYN-HELP-04: Exact helper-effect registry & no fallback
    def test_syn_help_exact_key_registry_and_mismatch_boundaries(self):
        # HE-22E10 proven
        eff_e10 = resolve_helper_effect("SH7058", EL19A_ROM_SHA256, 0x22E10)
        self.assertIsNotNone(eff_e10)
        self.assertEqual(eff_e10["effect_id"], "HE-22E10")
        self.assertTrue(eff_e10["register_effects_proven"])
        self.assertEqual(eff_e10["register_effects"]["clobbers"], ["R0", "R1", "R2", "R3", "R4", "R5", "R6", "R7"])
        self.assertEqual(eff_e10["register_effects"]["preserves"], ["GBR", "R8", "R9", "R10", "R11", "R12", "R13", "R14"])

        # sub_22FAC and sub_22B44 have exact listing-derived clobber summaries.
        eff_22fac = resolve_helper_effect("SH7058", EL19A_ROM_SHA256, 0x22FAC)
        self.assertTrue(eff_22fac["register_effects_proven"])
        self.assertEqual(eff_22fac["register_effects"]["clobbered_registers"], list(range(8)))
        eff_22b44 = resolve_helper_effect("SH7058", EL19A_ROM_SHA256, 0x22B44)
        self.assertTrue(eff_22b44["register_effects_proven"])
        self.assertEqual(eff_22b44["register_effects"]["clobbered_registers"], [0, 1, 2, 3, 4, 5, 7])
        self.assertEqual(eff_22b44["register_effects"]["preserved_registers"], [6, 8, 9, 10, 11, 12, 13, 14, 15])

        # The implicit-axis UWORD wrappers share the bounded R0-R6 clobber set.
        for ea in (0x22E60, 0x22E7C):
            entry = resolve_helper_effect("SH7058", EL19A_ROM_SHA256, ea)
            self.assertTrue(entry["register_effects_proven"])
            self.assertEqual(entry["register_effects"]["clobbered_registers"], list(range(7)))
            self.assertEqual(entry["register_effects"]["preserved_registers"], list(range(7, 16)))
            self.assertEqual(entry["memory_effects_status"], "proven_no_persistent_writes")

        # The remaining explicit-axis wrappers share the same bounded R0-R7 clobber set.
        for ea in (0x22F28, 0x22F54, 0x22F80):
            entry = resolve_helper_effect("SH7058", EL19A_ROM_SHA256, ea)
            self.assertTrue(entry["register_effects_proven"])
            self.assertEqual(entry["register_effects"]["clobbered_registers"], list(range(8)))
            self.assertEqual(entry["register_effects"]["preserved_registers"], list(range(8, 16)))
            self.assertEqual(entry["memory_effects_status"], "proven_no_persistent_writes")

        # The shared DIV1 helper and explicit-axis UBYTE wrapper have proven register effects.
        eff_23700 = resolve_helper_effect("SH7058", EL19A_ROM_SHA256, 0x23700)
        self.assertTrue(eff_23700["register_effects_proven"])
        self.assertEqual(eff_23700["register_effects"]["clobbered_registers"], [0, 1])
        self.assertEqual(eff_23700["memory_effects_status"], "proven_no_persistent_writes")
        eff_22efc = resolve_helper_effect("SH7058", EL19A_ROM_SHA256, 0x22EFC)
        self.assertTrue(eff_22efc["register_effects_proven"])
        self.assertEqual(eff_22efc["register_effects"]["clobbered_registers"], list(range(8)))
        self.assertEqual(eff_22efc["memory_effects_status"], "proven_no_persistent_writes")

        # HE-21BE4 has the same bounded GPR preservation, with its own exact listing path.
        eff_21be4 = resolve_helper_effect("SH7058", EL19A_ROM_SHA256, 0x21BE4)
        self.assertIsNotNone(eff_21be4)
        self.assertEqual(eff_21be4["effect_id"], "HE-21BE4")
        self.assertTrue(eff_21be4["register_effects_proven"])
        self.assertEqual(eff_21be4["register_effects"]["clobbered_registers"], [0, 1])
        self.assertEqual(eff_21be4["memory_effects_status"], "partial_known_conditional_write")

        # HE-21AC0 register effects are proven; its conditional RAM write stays explicit.
        eff_1ac0 = resolve_helper_effect("SH7058", EL19A_ROM_SHA256, 0x21AC0)
        self.assertIsNotNone(eff_1ac0)
        self.assertEqual(eff_1ac0["effect_id"], "HE-21AC0")
        self.assertTrue(eff_1ac0["register_effects_proven"])
        self.assertEqual(eff_1ac0["register_effects"]["clobbered_registers"], [0, 1])
        self.assertEqual(eff_1ac0["register_effects"]["preserved_registers"], list(range(2, 16)))
        self.assertEqual(eff_1ac0["memory_effects_status"], "partial_known_conditional_write")
        self.assertEqual(eff_1ac0["memory_effects"]["writes"][0]["address"], "0xFFFF983C")

        # HE-22DF8 now has a listing-derived, exact-ROM register-effect summary.
        eff_df8 = resolve_helper_effect("SH7058", EL19A_ROM_SHA256, 0x22DF8)
        self.assertIsNotNone(eff_df8)
        self.assertEqual(eff_df8["effect_id"], "HE-22DF8")
        self.assertTrue(eff_df8["register_effects_proven"])
        self.assertEqual(eff_df8["register_effects"]["clobbered_registers"], [0, 1, 2, 3, 4, 5, 6])
        self.assertEqual(eff_df8["register_effects"]["return_register"], 0)
        self.assertTrue(eff_df8["register_effects"]["preserves_gbr"])
        self.assertEqual(eff_df8["source_listing_sha256"], LISTING_SHA256)

        # The exact-ROM helper registry includes every currently listing-pinned profile.
        self.assertEqual(
            set(proven_helper_effects_for_rom("SH7058", EL19A_ROM_SHA256)),
            {0x21AC0, 0x21BE4, 0x22E10, 0x22DF8, 0x22EFC, 0x23700, 0x22F28, 0x22F54, 0x22F80, 0x22E60, 0x22E7C, 0x22FAC, 0x22B44, 0x223FC, 0x223FE, 0x228F0, 0x224EC, 0x22C00, 0x22E28, 0x23798, 0x23580, 0x2360C, 0x2319C, 0x22494, 0x22448, 0x231C8, 0x2340C, 0x23494, 0x232D0, 0x22D68, 0x64522, 0x23504, 0x22DE0, 0x2304C, 0x644FE, 0x690C6, 0x21CD4, 0x644B2, 0x2245C, 0x224D8, 0x22E44, 0x22918, 0x803EC, 0x2251A, 0x22DA8, 0x79320},
        )

        # HE-22E28 combines the threshold return with the loc_23510 -> sub_231C8 tail path.
        status_grid = resolve_helper_effect("SH7058", EL19A_ROM_SHA256, 0x22E28)
        self.assertIsNotNone(status_grid)
        self.assertEqual(status_grid["effect_id"], "HE-22E28")
        self.assertTrue(status_grid["register_effects_proven"])
        self.assertEqual(status_grid["register_effects"]["clobbered_registers"], list(range(7)))
        self.assertEqual(status_grid["register_effects"]["preserved_registers"], list(range(7, 16)))
        self.assertTrue(status_grid["register_effects"]["preserves_gbr"])
        self.assertEqual(status_grid["memory_effects_status"], "proven_no_persistent_writes")
        self.assertEqual(status_grid["memory_effects"]["writes"], [])
        self.assertEqual(status_grid["source_listing_sha256"], LISTING_SHA256)
        self.assertIn("loc_23510", status_grid["called_entry_points"])
        self.assertIn("sub_231C8", status_grid["called_entry_points"])

        # HE-2319C's nested search/divide/interpolation path is pinned to the Stage-16 listing.
        for ea, eid, clobbers, preserves in (
            (0x23798, "HE-23798", [0, 1], list(range(2, 16))),
            (0x23580, "HE-23580", [0, 1, 2], list(range(3, 16))),
            (0x2360C, "HE-2360C", [0, 1, 2, 3, 4, 5], [6, 7, 8, 9, 10, 11, 12, 13, 14, 15]),
            (0x2319C, "HE-2319C", list(range(8)), list(range(8, 16))),
        ):
            entry = resolve_helper_effect("SH7058", EL19A_ROM_SHA256, ea)
            self.assertIsNotNone(entry)
            self.assertEqual(entry["effect_id"], eid)
            self.assertTrue(entry["register_effects_proven"])
            self.assertEqual(entry["register_effects"]["clobbered_registers"], clobbers)
            self.assertEqual(entry["register_effects"]["preserved_registers"], preserves)
            self.assertTrue(entry["register_effects"]["preserves_gbr"])
            self.assertEqual(entry["memory_effects_status"], "proven_no_persistent_writes")
            self.assertEqual(entry["source_listing_sha256"], LISTING_SHA256)
        self.assertEqual(resolve_helper_effect("SH7058", EL19A_ROM_SHA256, 0x2360C)["register_effects"]["return_register"], 5)
        self.assertEqual(resolve_helper_effect("SH7058", EL19A_ROM_SHA256, 0x2319C)["called_entry_points"], ["loc_2360C", "sub_23798", "loc_23580"])

        # The two arithmetic shift entry points are exact-ROM register summaries.
        for ea, eid in ((0x223FC, "HE-223FC"), (0x223FE, "HE-223FE")):
            shift = resolve_helper_effect("SH7058", EL19A_ROM_SHA256, ea)
            self.assertIsNotNone(shift)
            self.assertEqual(shift["effect_id"], eid)
            self.assertEqual(shift["register_effects"]["clobbered_registers"], [0])
            self.assertEqual(shift["memory_effects_status"], "proven_no_persistent_writes")

        # HE-22448 builds its result in R0 and restores the temporary R1.
        shift_helper = resolve_helper_effect("SH7058", EL19A_ROM_SHA256, 0x22448)
        self.assertIsNotNone(shift_helper)
        self.assertEqual(shift_helper["effect_id"], "HE-22448")
        self.assertEqual(shift_helper["register_effects"]["clobbered_registers"], [0])
        self.assertEqual(shift_helper["register_effects"]["preserved_registers"], list(range(1, 16)))
        self.assertEqual(shift_helper["memory_effects_status"], "proven_no_persistent_writes")
        self.assertEqual(shift_helper["source_listing_sha256"], LISTING_SHA256)

        # HE-22D68 composes byte-axis, UWORD-axis and 2D interpolation helpers.
        expected_22d68 = {
            0x231C8: ("HE-231C8", [0, 1, 2], list(range(3, 16))),
            0x2340C: ("HE-2340C", [0, 1, 2, 3, 4, 5], [6, 7, 8, 9, 10, 11, 12, 13, 14, 15]),
            0x23494: ("HE-23494", [0, 1, 2, 3, 4, 5], [6, 7, 8, 9, 10, 11, 12, 13, 14, 15]),
            0x232D0: ("HE-232D0", [0, 1, 2, 3, 4, 5, 7], [6, 8, 9, 10, 11, 12, 13, 14, 15]),
            0x22D68: ("HE-22D68", [0, 1, 2, 3, 4, 5, 7], [6, 8, 9, 10, 11, 12, 13, 14, 15]),
        }
        for ea, (effect_id, clobbers, preserves) in expected_22d68.items():
            entry = resolve_helper_effect("SH7058", EL19A_ROM_SHA256, ea)
            self.assertIsNotNone(entry, hex(ea))
            self.assertEqual(entry["effect_id"], effect_id)
            self.assertTrue(entry["register_effects_proven"])
            self.assertEqual(entry["register_effects"]["clobbered_registers"], clobbers)
            self.assertEqual(entry["register_effects"]["preserved_registers"], preserves)
            self.assertTrue(entry["register_effects"]["preserves_gbr"])
            self.assertEqual(entry["memory_effects_status"], "proven_no_persistent_writes")
            self.assertEqual(entry["source_listing_sha256"], LISTING_SHA256)
        self.assertEqual(resolve_helper_effect("SH7058", EL19A_ROM_SHA256, 0x2340C)["register_effects"]["return_register"], 5)
        self.assertEqual(resolve_helper_effect("SH7058", EL19A_ROM_SHA256, 0x23494)["register_effects"]["return_register"], 5)
        self.assertEqual(resolve_helper_effect("SH7058", EL19A_ROM_SHA256, 0x22D68)["called_entry_points"], ["sub_23494", "sub_2340C", "loc_232D0", "sub_231C8", "sub_23700"])

        # HE-22DE0 returns a byte at the threshold or selects a bit-unpacked interpolation path.
        for ea, effect_id in ((0x23504, "HE-23504"), (0x22DE0, "HE-22DE0")):
            entry = resolve_helper_effect("SH7058", EL19A_ROM_SHA256, ea)
            self.assertIsNotNone(entry)
            self.assertEqual(entry["effect_id"], effect_id)
            self.assertEqual(entry["register_effects"]["clobbered_registers"], list(range(7)))
            self.assertEqual(entry["register_effects"]["preserved_registers"], list(range(7, 16)))
            self.assertTrue(entry["register_effects"]["preserves_gbr"])
            self.assertEqual(entry["memory_effects_status"], "proven_no_persistent_writes")
            self.assertEqual(entry["source_listing_sha256"], LISTING_SHA256)
        self.assertEqual(resolve_helper_effect("SH7058", EL19A_ROM_SHA256, 0x22DE0)["called_entry_points"], ["loc_23504", "sub_231C8"])

        # HE-22494 returns abs(R4) in R0; the negative branch also overwrites R4.
        abs_helper = resolve_helper_effect("SH7058", EL19A_ROM_SHA256, 0x22494)
        self.assertIsNotNone(abs_helper)
        self.assertEqual(abs_helper["effect_id"], "HE-22494")
        self.assertEqual(abs_helper["register_effects"]["clobbered_registers"], [0, 4])
        self.assertEqual(abs_helper["register_effects"]["preserved_registers"], [1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15])
        self.assertEqual(abs_helper["register_effects"]["return_register"], 0)
        self.assertEqual(abs_helper["memory_effects_status"], "proven_no_persistent_writes")
        self.assertEqual(abs_helper["source_listing_sha256"], LISTING_SHA256)

        # HE-228F0 reads one runtime-built status-table byte and has no persistent writes.
        status_helper = resolve_helper_effect("SH7058", EL19A_ROM_SHA256, 0x228F0)
        self.assertIsNotNone(status_helper)
        self.assertEqual(status_helper["effect_id"], "HE-228F0")
        self.assertEqual(status_helper["register_effects"]["clobbered_registers"], [0, 1, 2, 6])
        self.assertEqual(status_helper["memory_effects_status"], "proven_no_persistent_writes")

        # HE-224EC reads byte2 of the runtime three-byte entry; it does not write memory.
        entry_helper = resolve_helper_effect("SH7058", EL19A_ROM_SHA256, 0x224EC)
        self.assertIsNotNone(entry_helper)
        self.assertEqual(entry_helper["effect_id"], "HE-224EC")
        self.assertEqual(entry_helper["register_effects"]["clobbered_registers"], [0, 1, 2, 5, 7])
        self.assertEqual(entry_helper["memory_effects_status"], "proven_no_persistent_writes")

        # HE-22C00 preserves R6 and all callee-saved registers through its 2D interpolation tail.
        map_helper = resolve_helper_effect("SH7058", EL19A_ROM_SHA256, 0x22C00)
        self.assertIsNotNone(map_helper)
        self.assertEqual(map_helper["effect_id"], "HE-22C00")
        self.assertEqual(map_helper["register_effects"]["clobbered_registers"], [0, 1, 2, 3, 4, 5, 7])
        self.assertEqual(map_helper["memory_effects_status"], "proven_no_persistent_writes")

        # Cross-ROM / cross-CPU / nearby-EA forbidden (SYN-HELP-04)
        self.assertIsNone(resolve_helper_effect("SH7055", EL19A_ROM_SHA256, 0x22E10))
        self.assertIsNone(resolve_helper_effect("SH7058", "0" * 64, 0x22E10))
        self.assertIsNone(resolve_helper_effect("SH7058", EL19A_ROM_SHA256, 0x22E12))

        # Check graph attachment emits profile-mismatch-<ea> + unknown-callee-effects-<pc>
        rom = _pack_words(0x20, {0x00: 0x000B, 0x02: 0x0009})
        v01 = _make_synthetic_v01_graph(rom, call_pc=0x00, helper_ea=0x22E10)
        v02 = build_v02_trace_graph(v01)
        bids = {b["boundary_id"] for b in v02["unresolved_boundaries"]}
        self.assertIn("profile-mismatch-0x22E10", bids)
        self.assertIn("unknown-callee-effects-0x00000", bids)

        # Exact-ROM sub_22FAC attaches its listing-pinned register summary without an unknown-callee boundary.
        v01_fac = _make_synthetic_v01_graph(rom, call_pc=0x10, helper_ea=0x22FAC)
        v01_fac["artifact"]["decoded_sha256"] = EL19A_ROM_SHA256
        v02_fac = build_v02_trace_graph(v01_fac)
        self.assertEqual(v02_fac["helper_effects"][0]["effect_id"], "HE-22FAC")
        self.assertEqual(v02_fac["helper_effects"][0]["register_effects"]["status"], "proven")
        self.assertIn("ev:lst-stage16", v02_fac["helper_effects"][0]["evidence_refs"])
        self.assertFalse(any(b["boundary_id"] == "unknown-callee-effects-0x00010" for b in v02_fac["unresolved_boundaries"]))

    # SYN-ENV-01, SYN-ENV-02, SYN-ENV-03, SYN-MIG-01, SYN-MIG-02
    def test_syn_env_determinism_address_disjointness_duplicates_and_migration(self):
        rom = _pack_words(0x20, {0x00: 0xE501, 0x02: 0x000B, 0x04: 0x0009})
        v01 = _make_synthetic_v01_graph(rom, call_pc=0x00, helper_ea=0x22E10)
        # Duplicate declaration sharing the same ROM EA (SYN-ENV-03)
        v01["nodes"].append({
            "node_id": "tbl-0-dup",
            "kind": "rom_object",
            "label": "duplicate declaration at same ea",
            "address": {"space": "rom_ea", "value": 0x0F10E},
            "confidence": "medium",
            "evidence_refs": ["ev:syn-report"],
        })
        run1 = build_v02_trace_graph(v01, rom_bytes=rom, entry_pc=0x00, run_id="det-check", argv=["tool", "--x"])
        run2 = build_v02_trace_graph(v01, rom_bytes=rom, entry_pc=0x00, run_id="det-check", argv=["tool", "--x"])
        self.assertEqual(canonical_json(run1), canonical_json(run2))
        self.assertEqual(trace_sha256(run1), trace_sha256(run2))
        self.assertEqual(
            run1["run_metadata"]["deterministic_id"],
            compute_deterministic_id("det-check", run1),
        )
        # Duplicate declarations retained with distinct IDs and disjoint file_offset
        ea_records = [r for r in run1["address_records"] if r.get("ea") == 0x0F10E]
        self.assertEqual(len({r["record_id"] for r in ea_records}), 3)  # addr-target + tbl-0 + tbl-0-dup
        self.assertTrue(all(r["file_offset"] is None for r in ea_records))
        # Migration metadata & unknown minor-version fields ignored (SYN-MIG-01/02)
        self.assertEqual(run1["migration"]["dropped_members"], [])
        self.assertTrue(run1["migration"]["golden_immutable"])
        extended = copy.deepcopy(run1)
        extended["future_v03_note"] = {"custom": [1, 2, 3]}
        extended["call_state"]["extra_minor_key"] = True
        self.assertEqual(len(validate_trace_graph(extended)), 1)

    # SYN-EVID-01 & SYN-EVID-02
    def test_syn_evid_hash_algorithms_and_missing_refs_rejected(self):
        rom = _pack_words(0x10, {0x00: 0x000B, 0x02: 0x0009})
        v01 = _make_synthetic_v01_graph(rom, call_pc=0x00, helper_ea=0x22E10)
        # git_blob_sha1 != sha256 length
        bad_ev = copy.deepcopy(v01)
        bad_ev["evidence"][1]["hash_algorithm"] = "sha256"  # 40-char git blob rejected under sha256!
        with self.assertRaises(TraceValidationError):
            validate_trace_graph(bad_ev)
        # CFG asserted edge missing evidence_refs rejected
        v02 = build_v02_trace_graph(v01, rom_bytes=rom, entry_pc=0x00)
        v02["cfg"]["edges"][0]["evidence_refs"] = []
        with self.assertRaises(TraceValidationError):
            validate_trace_graph(v02)

    # SYN-DEC-01: AST structural verification of single backend & processor neutrality
    def test_syn_dec_01_single_decoder_and_neutral_processor_boundary(self):
        proc_path = REPO_ROOT / "lib" / "romtool" / "processors" / "sh705x.py"
        adapter_path = TOOLS_DIR / "reader_trace_static_flow_adapter.py"
        proc_src = proc_path.read_text(encoding="utf-8")
        proc_tree = ast.parse(proc_src)
        for node in ast.walk(proc_tree):
            if isinstance(node, ast.Import):
                self.assertFalse(any("profiles" in a.name for a in node.names))
            elif isinstance(node, ast.ImportFrom):
                self.assertFalse(node.module and "profiles" in node.module)

        adapter_tree = ast.parse(adapter_path.read_text(encoding="utf-8"))
        imported_from_backend = set()
        for node in ast.walk(adapter_tree):
            if isinstance(node, ast.ImportFrom) and node.module == "lib.romtool.processors.sh705x":
                imported_from_backend.update(alias.name for alias in node.names)
        self.assertIn("build_bounded_cfg", imported_from_backend)
        self.assertIn("decode_instruction", imported_from_backend)
        self.assertIn("instruction_support", imported_from_backend)
        self.assertIn("classify_delay_slot", imported_from_backend)
        self.assertIn("resolve_pc_relative_pool", imported_from_backend)

    # PROD-0F10E-*, PROD-10F8A-*, PROD-COMMON-* immutability, committed v0.2 & ROM parity
    def test_production_golden_graphs_immutable_and_v02_artifacts_verified(self):
        for filename, expected_sha in GOLDEN_V01_SHA256.items():
            actual_sha = hashlib.sha256((GOLDEN_DIR / filename).read_bytes()).hexdigest()
            self.assertEqual(actual_sha, expected_sha, f"Golden v0.1 file mutated: {filename}")

        golden_0f10e = json.loads((GOLDEN_DIR / "EL19A_F501_0F10E.reader_trace.json").read_text(encoding="utf-8"))
        golden_10f8a = json.loads((GOLDEN_DIR / "EL19A_F501_10F8A_32PT_UWORD.reader_trace.json").read_text(encoding="utf-8"))
        enriched_0f10e = json.loads((GOLDEN_DIR / "EL19A_F501_0F10E.reader_trace.production_enriched.json").read_text(encoding="utf-8"))
        enriched_10f8a = json.loads((GOLDEN_DIR / "EL19A_F501_10F8A.reader_trace.production_enriched.json").read_text(encoding="utf-8"))

        # Golden & production-enriched v0.1 files stay valid and untouched
        self.assertEqual(len(validate_trace_graph(golden_0f10e)), 1)
        self.assertEqual(validate_trace_graph(golden_10f8a), [])
        self.assertEqual(len(validate_trace_graph(enriched_0f10e)), 1)
        self.assertEqual(validate_trace_graph(enriched_10f8a), [])

        # Validate committed additive v0.2 production artifacts unconditionally
        v02_0f10e_path = V02_DIR / "EL19A_F501_0F10E.reader_trace.v0_2.json"
        v02_10f8a_path = V02_DIR / "EL19A_F501_10F8A.reader_trace.v0_2.json"
        self.assertTrue(v02_0f10e_path.is_file())
        self.assertTrue(v02_10f8a_path.is_file())

        prod_0f10e = json.loads(v02_0f10e_path.read_text(encoding="utf-8"))
        prod_10f8a = json.loads(v02_10f8a_path.read_text(encoding="utf-8"))
        self.assertEqual(prod_0f10e["schema_version"], SCHEMA_VERSION_V0_2)
        self.assertEqual(prod_10f8a["schema_version"], SCHEMA_VERSION_V0_2)
        self.assertEqual(len(validate_trace_graph(prod_0f10e)), 1)
        self.assertEqual(validate_trace_graph(prod_10f8a), [])

        adapter_sha = hashlib.sha256((TOOLS_DIR / "reader_trace_static_flow_adapter.py").read_bytes()).hexdigest()
        for doc, base, run_id in (
            (prod_0f10e, enriched_0f10e, "el19a-f501-0f10e-v02"),
            (prod_10f8a, enriched_10f8a, "el19a-f501-10f8a-v02"),
        ):
            self.assertEqual(doc["migration"]["source_graph_sha256"], trace_sha256(base))
            self.assertEqual(doc["migration"]["dropped_members"], [])
            self.assertTrue(doc["migration"]["golden_immutable"])
            # Historical production graphs were generated by the prior v0.2 adapter.
            # Keep their pinned provenance immutable: the current adapter changed
            # additively, and the raw F501 ROM is not present to regenerate them.
            self.assertEqual(
                doc["run_metadata"]["tool_source_sha256"],
                "0d7fd11417594040e148d3235451168bc0aa9af68fb5a66c1ba9264781d477b7",
            )
            self.assertNotEqual(doc["run_metadata"]["tool_source_sha256"], adapter_sha)
            self.assertEqual(doc["run_metadata"]["deterministic_id"], compute_deterministic_id(run_id, doc))
            self.assertEqual(doc["semantic_disposition"]["physical_identity"], "unresolved")
            self.assertEqual(doc["semantic_disposition"]["promotion"], "not_supported")
            self.assertGreaterEqual(len(doc["cfg"]["blocks"]), 1)

        # 0x0F10E specifics: blk-85B2A -> slot-85B30 -> helper-22E10 (proven) -> blk-85B32 (stops at 0x85B3A / 0x0624)
        self.assertEqual(prod_0f10e["call_state"]["call_pc"], 0x85B2E)
        self.assertEqual(prod_0f10e["call_state"]["helper_ea"], 0x22E10)
        self.assertEqual(prod_0f10e["call_state"]["register_inputs"][0]["value_origin"], "r5<-FFFF84B8")
        self.assertEqual(
            {d["ram_address"]: d["source_register"] for d in prod_0f10e["call_state"]["result_destinations"] if d["taint"]},
            {0xFFFF29F6: "R2", 0xFFFF37AE: "R2"},
        )
        self.assertEqual(prod_0f10e["helper_effects"][0]["effect_id"], "HE-22E10")
        self.assertTrue(prod_0f10e["helper_effects"][0]["register_effects"]["preserves_gbr"])
        self.assertEqual([b["block_id"] for b in prod_0f10e["cfg"]["blocks"]], ["blk-85B2A", "slot-85B30", "blk-85B32"])
        self.assertEqual(prod_0f10e["cfg"]["unsupported_transitions"][0]["at_pc"], 0x85B3A)
        self.assertEqual(prod_0f10e["cfg"]["unsupported_transitions"][0]["word_hex"], "0x0624")
        bids_0f = {b["boundary_id"] for b in prod_0f10e["unresolved_boundaries"]}
        for required_bid in (
            "listing-provenance",
            "beyond-first-consumer",
            "physical-function-and-units",
            "precondition-bit-meaning",
            "grid-endpoint-wording",
            "unsupported-instruction-0x85B3A",
            "intermediate-transform-unreconstructed",
            "transform-parameters-unresolved",
            "address-domain-unknown",
        ):
            self.assertIn(required_bid, bids_0f)

        # 0x10F8A: historical artifact retains its prior unknown-callee boundary and unsupported delay slot.
        self.assertEqual(prod_10f8a["call_state"]["call_pc"], 0x648D8)
        self.assertEqual(prod_10f8a["call_state"]["helper_ea"], 0x22FAC)
        self.assertEqual(prod_10f8a["call_state"]["register_inputs"], [])
        self.assertEqual(prod_10f8a["call_state"]["result_destinations"][0]["source_register"], "R6")
        self.assertEqual(prod_10f8a["helper_effects"][0]["effect_id"], "HE-22FAC")
        self.assertEqual(prod_10f8a["helper_effects"][0]["register_effects"]["status"], "unknown")
        self.assertEqual([b["block_id"] for b in prod_10f8a["cfg"]["blocks"]], ["blk-648CC"])
        self.assertEqual(prod_10f8a["cfg"]["unsupported_transitions"][0]["at_pc"], 0x648DA)
        self.assertEqual(prod_10f8a["cfg"]["unsupported_transitions"][0]["word_hex"], "0xC147")
        resolved_10 = {b["boundary_id"] for b in prod_10f8a.get("resolved_boundaries", [])}
        self.assertEqual(resolved_10, {"listing-provenance-10f8a"})
        bids_10 = {b["boundary_id"] for b in prod_10f8a["unresolved_boundaries"]}
        for required_bid in (
            "forward-query-operand-identity",
            "physical-input-output-domain",
            "unsupported-instruction-0x648DA",
            "unknown-callee-effects-0x648D8",
            "intermediate-transform-unreconstructed",
            "register-origin-unknown",
            "transform-parameters-unresolved",
            "address-domain-unknown",
        ):
            self.assertIn(required_bid, bids_10)

        # Raw-ROM byte hash & deterministic CLI regeneration parity whenever VERSA f501.bin is present
        rom_path = _find_versa_rom()
        if rom_path is not None:
            rom_bytes = rom_path.read_bytes()
            self.assertEqual(len(rom_bytes), 1048576)
            self.assertEqual(hashlib.md5(rom_bytes).hexdigest(), EL19A_ROM_MD5)
            self.assertEqual(hashlib.sha256(rom_bytes).hexdigest(), EL19A_ROM_SHA256)
            self.assertEqual(
                hashlib.sha256(rom_bytes[0x0F10E : 0x0F10E + 16]).hexdigest(),
                "366fa16acec8b8645e5fa4c3462601f7060e369b2a0bc7cc030f74b113003605",
            )
            self.assertEqual(
                hashlib.sha256(rom_bytes[0x10F8A : 0x10F8A + 64]).hexdigest(),
                "55319d90b8e00136a477ced1c9d40b5d9a46ca983c941f38178cea4761dfed1b",
            )
            self.assertEqual(
                hashlib.sha256(rom_bytes[0x0F712 : 0x0F712 + 64]).hexdigest(),
                "d53d16bd0e469fac74fec47a01600f6cae5d44d522f8761626a250a513d62b2f",
            )

            rom_rel = rom_path.relative_to(REPO_ROOT).as_posix()
            with tempfile.TemporaryDirectory() as tmp:
                tmp_dir = pathlib.Path(tmp)
                regen_specs = [
                    (
                        prod_0f10e,
                        "EVIDENCE/READER_TRACE_V0_1/EL19A_F501_0F10E.reader_trace.production_enriched.json",
                        "EVIDENCE/READER_TRACE_V0_1/EL19A_F501_0F10E_static_flow_calls.json",
                        "ev:static-flow-production-0F10E",
                        "0x85B2A",
                        "el19a-f501-0f10e-v02",
                        "EVIDENCE/READER_TRACE_V0_2/EL19A_F501_0F10E.reader_trace.v0_2.json",
                        tmp_dir / "regen_0f10e.json",
                    ),
                    (
                        prod_10f8a,
                        "EVIDENCE/READER_TRACE_V0_1/EL19A_F501_10F8A.reader_trace.production_enriched.json",
                        "EVIDENCE/READER_TRACE_V0_1/EL19A_F501_10F8A_static_flow_calls.json",
                        "ev:static-flow-production-10F8A",
                        "0x648CC",
                        "el19a-f501-10f8a-v02",
                        "EVIDENCE/READER_TRACE_V0_2/EL19A_F501_10F8A.reader_trace.v0_2.json",
                        tmp_dir / "regen_10f8a.json",
                    ),
                ]
                for committed, base_rel, sf_rel, sf_ref, entry_hex, run_id, prod_rel, tmp_out in regen_specs:
                    exit_code = adapter_cli_main([
                        "--base-graph", str(REPO_ROOT / base_rel),
                        "--static-flow", str(REPO_ROOT / sf_rel),
                        "--static-flow-ref", sf_ref,
                        "--rom", str(rom_path),
                        "--entry-pc", entry_hex,
                        "--run-id", run_id,
                        "--out", str(tmp_out),
                    ])
                    self.assertEqual(exit_code, 0)
                    regen = json.loads(tmp_out.read_text(encoding="utf-8"))
                    for invariant_key in (
                        "schema_version",
                        "cfg",
                        "call_state",
                        "helper_effects",
                        "address_records",
                        "unresolved_boundaries",
                        "semantic_disposition",
                    ):
                        regenerated_value = copy.deepcopy(regen[invariant_key])
                        committed_value = copy.deepcopy(committed[invariant_key])
                        # The committed production v0.2 files are historical immutable
                        # artifacts. Compare the original v0.2 contract exactly while
                        # treating the new call-site snapshots as an additive extension.
                        if invariant_key == "cfg":
                            # New supported memory opcodes can extend decoded block
                            # ranges; the historical v0.2 CFG remains an immutable
                            # artifact, while regenerated output is checked against
                            # its stable target/call contract instead of old decode limits.
                            cfg_keys = ("schema", "entry_target_ea", "entry_call_pc", "helper_ea")
                            regenerated_value = {key: regenerated_value[key] for key in cfg_keys}
                            committed_value = {key: committed_value[key] for key in cfg_keys}
                            self.assertIn("call_site_states", regen["cfg"])
                            self.assertNotIn("call_site_states", committed["cfg"])
                        elif invariant_key == "call_state":
                            # The expanded decoder can legitimately discover transforms
                            # beyond the former unsupported-opcode boundary. Keep the
                            # pre-existing static-flow contract exact, but compare those
                            # fields independently of derived transform lists.
                            stable_call_keys = (
                                "call_site_id", "target_ea", "call_pc", "call_form",
                                "helper_ea", "helper_symbol", "register_inputs",
                                "ram_inputs", "argument_contract", "result_destinations",
                                "consumer_refs",
                            )
                            regenerated_value = {key: regenerated_value[key] for key in stable_call_keys}
                            committed_value = {key: committed_value[key] for key in stable_call_keys}
                            # Proven helper summaries add provenance annotations to
                            # nested call-state records. Strip only those helper-specific
                            # annotations for the historical contract comparison.
                            def strip_helper_provenance(value):
                                if isinstance(value, dict):
                                    helper_annotated = "helper_effect_id" in value
                                    return {
                                        key: strip_helper_provenance(item)
                                        for key, item in value.items()
                                        if key != "helper_effect_id"
                                        and not (helper_annotated and key == "evidence_refs")
                                    }
                                if isinstance(value, list):
                                    return [strip_helper_provenance(item) for item in value]
                                return value

                            regenerated_value = strip_helper_provenance(regenerated_value)
                            committed_value = strip_helper_provenance(committed_value)
                            if run_id == "el19a-f501-10f8a-v02":
                                self.assertEqual(regen["helper_effects"][0]["register_effects"]["status"], "proven")
                                self.assertFalse(any(
                                    boundary["boundary_id"] == "unknown-callee-effects-0x648D8"
                                    for boundary in regen["unresolved_boundaries"]
                                ))
                            self.assertIn("cfg_call_site_states", regen["call_state"])
                            self.assertNotIn("cfg_call_site_states", committed["call_state"])
                        elif invariant_key == "helper_effects":
                            # Helper register-effect proofs are an additive upgrade;
                            # preserve identity while allowing the current adapter to
                            # replace historical "unknown" effects with pinned proofs.
                            stable_effect_keys = ("effect_id", "helper_ea", "helper_symbol", "profile_key")
                            regenerated_value = [
                                {key: item.get(key) for key in stable_effect_keys}
                                for item in regenerated_value
                            ]
                            committed_value = [
                                {key: item.get(key) for key in stable_effect_keys}
                                for item in committed_value
                            ]
                            regenerated_effects = regen["helper_effects"]
                            committed_effects = committed["helper_effects"]
                            current_22fac = next((item for item in regenerated_effects if item["effect_id"] == "HE-22FAC"), None)
                            historical_22fac = next((item for item in committed_effects if item["effect_id"] == "HE-22FAC"), None)
                            if current_22fac is not None and historical_22fac is not None:
                                self.assertEqual(current_22fac["register_effects"]["status"], "proven")
                                self.assertEqual(historical_22fac["register_effects"]["status"], "unknown")
                        elif invariant_key == "unresolved_boundaries":
                            # New decode coverage can resolve an old stopping point;
                            # semantic promotion remains held independently below.
                            continue
                        self.assertEqual(regenerated_value, committed_value)
                    self.assertEqual(regen.get("resolved_boundaries"), committed.get("resolved_boundaries"))
                    self.assertEqual(regen["migration"]["source_graph_sha256"], committed["migration"]["source_graph_sha256"])

                    # When invoked with canonical relative paths on the same Python patch version, verify byte parity
                    if (
                        platform.python_version() == committed["run_metadata"]["python_version"]
                        and rom_rel == "VERSA f501.bin"
                    ):
                        parity_doc = build_v02_trace_graph(
                            json.loads((REPO_ROOT / base_rel).read_text(encoding="utf-8")),
                            rom_bytes=rom_bytes,
                            entry_pc=int(entry_hex, 16),
                            static_flow_document=json.loads((REPO_ROOT / sf_rel).read_text(encoding="utf-8")),
                            static_flow_evidence_ref=sf_ref,
                            run_id=run_id,
                            argv=[
                                "tools/reader_trace_static_flow_adapter.py",
                                "--base-graph", base_rel,
                                "--static-flow", sf_rel,
                                "--static-flow-ref", sf_ref,
                                "--rom", rom_rel,
                                "--entry-pc", entry_hex,
                                "--run-id", run_id,
                                "--out", prod_rel,
                            ],
                        )
                        parity_doc_repeat = build_v02_trace_graph(
                            json.loads((REPO_ROOT / base_rel).read_text(encoding="utf-8")),
                            rom_bytes=rom_bytes,
                            entry_pc=int(entry_hex, 16),
                            static_flow_document=json.loads((REPO_ROOT / sf_rel).read_text(encoding="utf-8")),
                            static_flow_evidence_ref=sf_ref,
                            run_id=run_id,
                            argv=[
                                "tools/reader_trace_static_flow_adapter.py",
                                "--base-graph", base_rel,
                                "--static-flow", sf_rel,
                                "--static-flow-ref", sf_ref,
                                "--rom", rom_rel,
                                "--entry-pc", entry_hex,
                                "--run-id", run_id,
                                "--out", prod_rel,
                            ],
                        )
                        self.assertEqual(canonical_json(parity_doc), canonical_json(parity_doc_repeat))


class ReaderTraceCallSiteSnapshotTests(unittest.TestCase):
    def test_branch_alternatives_reach_same_call_and_delay_slot_is_captured(self):
        rom = _pack_words(0x200, {
            0x100: 0x8902,  # bt 0x108
            0x102: 0xE501,  # mov #1,r5
            0x104: 0xA002,  # bra 0x10C
            0x106: 0x0009,  # delay-slot nop
            0x108: 0xE502,  # mov #2,r5
            0x10A: 0x0009,  # nop
            0x10C: 0x410B,  # jsr @r1
            0x10E: 0xE607,  # delay slot: mov #7,r6
        })
        cfg = build_bounded_cfg(rom, 0x100, initial_registers={1: 0x22000})
        rows = [x for x in cfg.get("call_site_states", []) if x["call_pc"] == 0x10C]
        self.assertEqual(len(rows), 2)
        self.assertEqual({x["pre_delay_slot_registers"]["R5"] for x in rows}, {1, 2})
        self.assertTrue(all(x["helper_entry_registers"]["R6"] == 7 for x in rows))
        self.assertTrue(all(x["helper_ea"] == 0x22000 for x in rows))
        self.assertEqual(len({x["path_variant_id"] for x in rows}), 2)
        again = build_bounded_cfg(rom, 0x100, initial_registers={1: 0x22000})
        self.assertEqual(rows, [x for x in again["call_site_states"] if x["call_pc"] == 0x10C])

    def test_v02_adapter_attaches_only_call_pc_and_keeps_unresolved_helper_reference_separate(self):
        rom = _pack_words(0x100, {0x10: 0x410B, 0x12: 0xE507})
        base = _make_synthetic_v01_graph(rom, call_pc=0x10, helper_ea=0x22E10)
        graph = build_v02_trace_graph(base, rom_bytes=rom)
        warnings = validate_trace_graph(graph)
        self.assertIn(
            "implicit-grid endpoint conflict: reported 224, derived 240; retain unresolved",
            warnings,
        )
        state = graph["call_state"]
        self.assertEqual(state["cfg_call_site_state_status"], "reference_only_cfg_helper_unresolved")
        self.assertEqual(len(state["cfg_call_site_states"]), 1)
        row = state["cfg_call_site_states"][0]
        self.assertEqual(row["target_ea"], base["target_object"]["ea"])
        self.assertEqual(row["call_pc"], 0x10)
        self.assertEqual(row["reference_helper_ea"], 0x22E10)
        self.assertIsNone(row["processor_helper_ea"])
        self.assertEqual(row["helper_entry_registers"]["R5"], 7)

    def test_cfg_helper_mismatch_is_not_attached_to_exact_graph_call(self):
        rom = _pack_words(0x100, {0x10: 0xB00E, 0x12: 0x0009})
        base = _make_synthetic_v01_graph(rom, call_pc=0x10, helper_ea=0x0040, call_form="bsr")
        graph = build_v02_trace_graph(base, rom_bytes=rom)
        self.assertEqual(graph["call_state"]["cfg_call_site_states"], [])
        self.assertEqual(graph["call_state"]["cfg_call_site_state_status"], "unresolved_helper_identity_conflict")
        self.assertTrue(any("cfg-call-helper-mismatch" in b.get("boundary_id", "") for b in graph["unresolved_boundaries"]))

    def test_typed_memory_events_capture_load_store_width_and_displacement(self):
        rom = _pack_words(0x200, {
            0x100: 0x6320,  # mov.b @r2,r3
            0x102: 0x2541,  # mov.w r4,@r5
            0x104: 0x5763,  # mov.l @(3,r6),r7
            0x106: 0xB00E,  # bsr 0x122
            0x108: 0x0009,  # delay-slot nop
        })
        cfg = build_bounded_cfg(
            rom, 0x100,
            initial_registers={2: 0xFFFF8400, 4: 0x12345678, 5: 0xFFFF8500, 6: 0xFFFF8600},
        )
        rows = [row for row in cfg["call_site_states"] if row["call_pc"] == 0x106]
        self.assertEqual(len(rows), 1)
        events = rows[0]["memory_events"]
        self.assertEqual([event["access"] for event in events], ["read", "write", "read"])
        self.assertEqual([event["width_bytes"] for event in events], [1, 2, 4])
        self.assertEqual(events[0]["mnemonic"], "mov.b")
        self.assertEqual(events[0]["signedness"], "signed")
        self.assertEqual(events[0]["load_extension"], "sign_extend_8_to_32")
        self.assertEqual(events[0]["effective_data_ea"], 0xFFFF8400)
        self.assertEqual(events[1]["source_register"], "R4")
        self.assertEqual(events[1]["source_value"], 0x12345678)
        self.assertEqual(events[1]["stored_value_mask"], 0xFFFF)
        self.assertEqual(events[2]["effective_data_ea"], 0xFFFF860C)
        for event in events:
            self.assertEqual(event["address_space"], "SH2_DATA_EA_CANDIDATE")
            self.assertEqual(event["memory_classification"], "unclassified_data_memory")
            self.assertIsNone(event["ram_ea"])
            self.assertIsNone(event["rom_ea"])
            self.assertIsNone(event["file_offset"])
            self.assertEqual(event["path_variant_id"], rows[0]["path_variant_id"])

    def test_indexed_and_gbr_memory_events_preserve_symbolic_address_domain(self):
        rom = _pack_words(0x200, {
            0x100: 0x032E,  # mov.l @(r0,r2),r3
            0x102: 0xC504,  # mov.w @(4,GBR),r0
            0x104: 0xB00E,
            0x106: 0x0009,
        })
        cfg = build_bounded_cfg(rom, 0x100, initial_registers={0: 0x10, 2: 0xFFFF9000})
        row = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x104)
        events = row["memory_events"]
        self.assertEqual(len(events), 2)
        self.assertEqual(events[0]["addressing_mode"], "indexed")
        self.assertEqual(events[0]["index_register"], "R0")
        self.assertEqual(events[0]["effective_data_ea"], 0xFFFF9010)
        self.assertEqual(events[1]["addressing_mode"], "gbr_relative")
        self.assertEqual(events[1]["address_resolution"], "symbolic")
        self.assertIsNone(events[1]["effective_data_ea"])
        self.assertEqual(events[1]["address_expression"], "GBR+0x8")
        self.assertEqual(events[1]["load_extension"], "sign_extend_16_to_32")

    def test_postincrement_and_predecrement_updates_are_path_local(self):
        rom = _pack_words(0x200, {
            0x100: 0x6324,  # mov.b @r2+,r3
            0x102: 0x2545,  # mov.w r4,@-r5
            0x104: 0xB00E,
            0x106: 0x0009,
        })
        cfg = build_bounded_cfg(
            rom, 0x100,
            initial_registers={2: 0xFFFF8000, 4: 0xAABBCCDD, 5: 0xFFFF8100},
        )
        row = next(row for row in cfg["call_site_states"] if row["call_pc"] == 0x104)
        events = row["memory_events"]
        self.assertEqual(events[0]["addressing_mode"], "postincrement")
        self.assertEqual(events[0]["effective_data_ea"], 0xFFFF8000)
        self.assertEqual(events[0]["base_update_status"], "updated_after_access")
        self.assertEqual(events[1]["addressing_mode"], "predecrement")
        self.assertEqual(events[1]["effective_data_ea"], 0xFFFF80FE)
        self.assertEqual(events[1]["base_update_status"], "updated_before_access")
        self.assertEqual(row["pre_delay_slot_registers"]["R2"], 0xFFFF8001)
        self.assertEqual(row["pre_delay_slot_registers"]["R5"], 0xFFFF80FE)

    def test_branch_merge_keeps_memory_history_bound_to_each_path(self):
        rom = _pack_words(0x200, {
            0x100: 0x8902,  # bt 0x108
            0x102: 0x6320,  # fallthrough: mov.b @r2,r3
            0x104: 0xA002,  # bra 0x10C
            0x106: 0x0009,
            0x108: 0x2541,  # taken: mov.w r4,@r5
            0x10A: 0x0009,
            0x10C: 0x410B,  # join: jsr @r1
            0x10E: 0x0009,
        })
        cfg = build_bounded_cfg(
            rom, 0x100,
            initial_registers={1: 0x22000, 2: 0xFFFF8400, 4: 0xAABBCCDD, 5: 0xFFFF8500},
        )
        rows = [row for row in cfg["call_site_states"] if row["call_pc"] == 0x10C]
        self.assertEqual(len(rows), 2)
        self.assertEqual(
            {tuple(event["access"] for event in row["memory_events"]) for row in rows},
            {("read",), ("write",)},
        )
        store_row = next(row for row in rows if row["memory_events"][0]["access"] == "write")
        self.assertEqual(store_row["memory_events"][0]["source_value"], 0xAABBCCDD)
        read_row = next(row for row in rows if row["memory_events"][0]["access"] == "read")
        self.assertEqual(read_row["memory_events"][0]["destination_register"], "R3")
        self.assertNotEqual(rows[0]["path_variant_id"], rows[1]["path_variant_id"])


class CompuMethodTargetVerificationTests(unittest.TestCase):
    """WO70102: target arithmetic vs donor COMPU_METHOD verification (synthetic)."""

    def setUp(self):
        import target_compu_method_verifier as cmv

        self.cmv = cmv

    def _target(self, storage="UWORD", points=32, extent=64, affine_ops=None):
        return {
            "storage": storage,
            "dimensions": [points, 1],
            "point_count": points,
            "byte_extent": extent,
            "affine_ops": affine_ops or [],
        }

    def _donor(self, coeffs, storage="UWORD", points=32, extent=64, unit="deg"):
        normal = self.cmv.rat_func_normal(coeffs)
        return {
            "normal": normal,
            "storage": storage,
            "point_count": points,
            "byte_extent": extent,
            "unit": unit,
        }

    def test_rat_func_normal_uses_asam_coefficient_denominator(self):
        normal = self.cmv.rat_func_normal([0, 1, 0, 0, 0, 0.0275])
        self.assertTrue(normal["affine"])
        self.assertFalse(normal["identity"])
        self.assertEqual((normal["scale_num"], normal["scale_den"]), (400, 11))
        self.assertEqual(normal["expression"], "x*(400/11)")
        self.assertEqual(self.cmv.rat_func_normal([0, 1, 0, 0, 0, 1])["identity"], True)
        non_affine = self.cmv.rat_func_normal([1, 1, 0, 0, 1, 1])
        self.assertFalse(non_affine["affine"])
        self.assertEqual(non_affine["kind"], "RAT_FUNC")

    def test_parse_coeffs_and_identity_survive_non_decimal_scale(self):
        coeffs = self.cmv.parse_coeffs("COEFFS 0 1 0 0 0 0.0275")
        self.assertEqual(coeffs, [0, 1, 0, 0, 0, self.cmv.Fraction(11, 400)])
        self.assertTrue(self.cmv.rat_func_normal([0, 1, 0, 0, 0, 1])["identity"])

    def test_exact_identity_without_target_transform_matches(self):
        disposition, matched, missing, contradictions, _ = self.cmv._classify(
            True, self._target(), self._donor([0, 1, 0, 0, 0, 1]), False
        )
        self.assertEqual(disposition, "MATCH_TARGET_ARITHMETIC")
        self.assertIn("identity_conversion", matched)
        self.assertEqual(missing, [])
        self.assertEqual(contradictions, [])

    def test_exact_nonidentity_without_target_transform_is_partial(self):
        disposition, matched, missing, contradictions, _ = self.cmv._classify(
            True, self._target(), self._donor([0, 1, 0, 0, 0, 0.0275]), False
        )
        self.assertEqual(disposition, "PARTIAL_MATCH_MISSING_FACTOR")
        self.assertIn("storage=UWORD", matched)
        self.assertTrue(any("conversion application" in item for item in missing))
        self.assertEqual(contradictions, [])

    def test_structural_mismatch_downgrades_to_donor_only(self):
        disposition, _, missing, _, _ = self.cmv._classify(
            True,
            self._target(storage="UBYTE", points=16, extent=16),
            self._donor([0, 1, 0, 0, 0, 0.0275]),
            False,
        )
        self.assertEqual(disposition, "DONOR_ONLY")
        self.assertTrue(any("storage" in item for item in missing))

    def test_hypothesis_link_never_promotes(self):
        disposition, _, missing, _, _ = self.cmv._classify(
            False, self._target(), self._donor([0, 1, 0, 0, 0, 100]), False
        )
        self.assertEqual(disposition, "DONOR_ONLY")
        self.assertIn("exact payload/link identity", missing)

    def test_observed_conflicting_scale_is_contradicted(self):
        disposition, _, _, contradictions, _ = self.cmv._classify(
            True,
            self._target(affine_ops=[{"kind": "scale", "scale": 2}]),
            self._donor([0, 1, 0, 0, 0, 1]),
            False,
        )
        self.assertEqual(disposition, "CONTRADICTED")
        self.assertTrue(contradictions)

    def test_observed_equal_scale_matches(self):
        disposition, _, _, _, _ = self.cmv._classify(
            True,
            self._target(affine_ops=[{"kind": "scale", "scale": 0.5}]),
            self._donor([0, 1, 0, 0, 0, 2]),
            False,
        )
        self.assertEqual(disposition, "MATCH_TARGET_ARITHMETIC")

    def test_missing_donor_formula_is_unavailable(self):
        disposition, _, missing, _, _ = self.cmv._classify(
            True, self._target(), {"normal": self.cmv.rat_func_normal(None)}, False
        )
        self.assertEqual(disposition, "UNAVAILABLE")
        self.assertTrue(any("COEFFS" in item for item in missing))

    def test_ambiguous_donor_symbol_is_unavailable(self):
        disposition, _, missing, _, _ = self.cmv._classify(
            True, self._target(), self._donor([0, 1, 0, 0, 0, 1]), True
        )
        self.assertEqual(disposition, "UNAVAILABLE")
        self.assertTrue(any("unambiguous" in item for item in missing))

    def test_address_and_storage_normalization(self):
        self.assertEqual(self.cmv.norm_address("0x10f8a"), "0x10F8A")
        self.assertEqual(self.cmv.norm_address(69514), "0x10F8A")
        self.assertEqual(self.cmv.canonical_storage("uint16"), "UWORD")
        self.assertEqual(self.cmv.canonical_storage("UWORD/MSB_FIRST"), "UWORD")
        self.assertEqual(self.cmv.canonical_storage("uint8"), "UBYTE")


if __name__ == "__main__":
    unittest.main()
