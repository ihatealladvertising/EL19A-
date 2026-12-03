#!/usr/bin/env python3
"""Regression tests binding the HE-22D68 helper chain to pinned CODE rows."""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import sys
import unittest

TOOLS_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from reader_trace_listing_source import DEFAULT_ARCHIVE, build_source_report
from reader_trace_static_flow_adapter import resolve_helper_effect

ROM_SHA = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"
EVIDENCE_DIR = REPO_ROOT / "EVIDENCE" / "READER_TRACE_V0_1"
MANIFEST_PATH = EVIDENCE_DIR / "WO70131_helper_chain_manifest.json"

WINDOW_SOURCES = {
    "sub_22D68": ("helper_functions", 0x22D68, "HE-22D68"),
    "sub_23494": ("helper_functions", 0x23494, "HE-23494"),
    "sub_2340C": ("helper_functions", 0x2340C, "HE-2340C"),
    "loc_232D0": ("helper_entry_points", 0x232D0, "HE-232D0"),
    "sub_231C8": ("helper_functions", 0x231C8, "HE-231C8"),
    "sub_23700": ("helper_functions", 0x23700, "HE-23700"),
}


def _fixture(name: str) -> dict:
    path = EVIDENCE_DIR / f"WO70131_helper_chain_{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _pack_live_rows(rows: list[dict]) -> list[list[object]]:
    return [
        [
            int(row["pc"]),
            row["bytes_hex"],
            row["assembly"],
            row.get("comment", ""),
            row.get("label", ""),
            int(row.get("source_line", 0)),
        ]
        for row in rows
    ]


def _sequence_sha256(rows: list[list[object]]) -> str:
    sequence = [[row[0], row[1], row[2]] for row in rows]
    canonical = json.dumps(sequence, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _normalise_assembly(value: str) -> str:
    return " ".join(value.lower().split())


class HelperChainListingEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        extracted_path = os.environ.get("READER_TRACE_PINNED_WINDOWS")
        if extracted_path:
            # CI reuses the output produced by the immediately preceding
            # pinned-extraction workflow step; no second archive parse.
            cls.live_report = json.loads(pathlib.Path(extracted_path).read_text(encoding="utf-8"))
        else:
            # Standalone/local invocation rebuilds from the hash-pinned archive.
            cls.live_report = build_source_report(DEFAULT_ARCHIVE)

    def test_persisted_windows_match_current_pinned_extraction(self) -> None:
        self.assertEqual(self.live_report["source"], self.manifest["source"])
        self.assertEqual(self.live_report["schema"], self.manifest["extractor_schema"])

        for name, (group, entry_pc, _) in WINDOW_SOURCES.items():
            with self.subTest(window=name):
                fixture = _fixture(name)["window"]
                live = self.live_report["windows"][group][name]
                actual_rows = _pack_live_rows(live["instructions"])
                expected_rows = fixture["instructions"]
                self.assertEqual(live.get("start_pc", live.get("entry_pc")), entry_pc)
                self.assertEqual(actual_rows, expected_rows)
                self.assertEqual(len(actual_rows), fixture["instruction_count"])
                self.assertEqual(_sequence_sha256(actual_rows), fixture["sequence_sha256"])
                self.assertEqual(
                    _sequence_sha256(actual_rows),
                    self.manifest["sequence_summary"][name]["sequence_sha256"],
                )

    def test_loc_232d0_window_stops_at_its_own_return_delay_slot(self) -> None:
        fixture = _fixture("loc_232D0")["window"]
        pcs = [row[0] for row in fixture["instructions"]]
        self.assertEqual(fixture["entry_scope_end_pc_exclusive"], 0x23328)
        self.assertEqual(pcs[0], 0x232D0)
        self.assertEqual(pcs[-1], 0x23326)
        self.assertIn(0x23324, pcs)  # RTS
        self.assertIn(0x23326, pcs)  # R8 restore in the RTS delay slot
        self.assertNotIn(0x2332C, pcs)  # sibling loc_2332C entry
        self.assertNotIn(0x233CC, pcs)  # later sub_233CC helper

    def test_complete_ida_blocks_record_primary_entry_scope_separately(self) -> None:
        byte_axis = _fixture("sub_23494")["window"]
        interp_1d = _fixture("sub_231C8")["window"]
        self.assertGreater(byte_axis["instruction_count"], 35)
        self.assertEqual(byte_axis["entry_scope_end_pc_exclusive"], 0x234DE)
        self.assertIn(0x234E4, [row[0] for row in byte_axis["instructions"]])
        self.assertEqual(interp_1d["entry_scope_end_pc_exclusive"], 0x231F6)
        self.assertIn(0x231F8, [row[0] for row in interp_1d["instructions"]])

    def test_stack_register_and_call_effects_are_visible_in_actual_instruction_rows(self) -> None:
        # PC -> exact normalized instruction. This checks the instruction
        # evidence directly instead of accepting the effect registry as proof.
        required = {
            "sub_22D68": {
                0x22D68: "sts.l pr, @-r15",
                0x22D6A: "mov.l r4, @-r15",
                0x22D78: "mov.l r5, @-r15",
                0x22D7A: "mov.l r4, @-r15",
                0x22D88: "mov.l @r15+, r0",
                0x22D8A: "mov.l @r15+, r1",
                0x22D92: "mov.l @r15+, r4",
                0x22D94: "lds.l @r15+, pr",
                0x22D98: "jmp @r7",
                0x22D9A: "mov #h'10, r5",
            },
            "sub_23494": {
                0x234C2: "sts.l pr, @-r15",
                0x234C8: "jsr @r2",
                0x234CC: "lds.l @r15+, pr",
                0x234CE: "rts",
                0x234D0: "mov r0, r5",
                0x234DA: "rts",
                0x234DC: "mov #ivect1, r5",
            },
            "sub_2340C": {
                0x2342C: "sts.l pr, @-r15",
                0x23432: "jsr @r2",
                0x23436: "lds.l @r15+, pr",
                0x23438: "rts",
                0x2343A: "mov r0, r5",
                0x23444: "rts",
                0x23446: "mov #ivect1, r5",
            },
            "sub_23700": {
                0x23704: "mov.l r2, @-r15",
                0x2378C: "mov.l @r15+, r2",
                0x2378E: "rts",
                0x23790: "mov r1, r0",
                0x23792: "rts",
                0x23794: "mov #ivect1, r0",
            },
            "sub_231C8": {
                0x231CC: "mov.l r0, @-r15",
                0x231D0: "sts macl, r1",
                0x231D6: "lds r1, macl",
                0x231DA: "mov.l @r15+, r2",
                0x231E0: "rts",
                0x231E2: "mov r2, r0",
                0x231F2: "rts",
                0x231F4: "add r2, r0",
            },
            "loc_232D0": {
                0x232D0: "mov.l r8, @-r15",
                0x232D2: "sts.l pr, @-r15",
                0x232D4: "sts macl, r7",
                0x232DC: "lds r7, macl",
                0x232F2: "jsr @r7",
                0x23322: "lds.l @r15+, pr",
                0x23324: "rts",
                0x23326: "mov.l @r15+, r8",
            },
        }
        for name, expected in required.items():
            fixture = _fixture(name)["window"]
            by_pc = {row[0]: row for row in fixture["instructions"]}
            for pc, assembly in expected.items():
                with self.subTest(window=name, pc=hex(pc)):
                    self.assertIn(pc, by_pc)
                    self.assertEqual(_normalise_assembly(by_pc[pc][2]), assembly)

        divide_rows = _fixture("sub_23700")["window"]["instructions"]
        self.assertEqual(
            sum(_normalise_assembly(row[2]).startswith("div1 ") for row in divide_rows),
            32,
        )
        self.assertEqual(
            sum(_normalise_assembly(row[2]).startswith("rotcl ") for row in divide_rows),
            32,
        )

        byte_rows = _fixture("sub_22D68")["window"]["instructions"]
        by_pc = {row[0]: row for row in byte_rows}
        self.assertEqual(by_pc[0x22D74][3], "sub_23494")
        self.assertEqual(by_pc[0x22D84][3], "sub_2340C")
        self.assertEqual(by_pc[0x22D98][3], "loc_232D0")

    def test_all_six_existing_profiles_match_independent_register_and_stack_reconciliation(self) -> None:
        contracts = self.manifest["reconciliation"]["register_contracts"]
        for name, (_, ea, effect_id) in WINDOW_SOURCES.items():
            with self.subTest(effect=effect_id):
                contract = contracts[effect_id]
                profile = resolve_helper_effect("SH7058", ROM_SHA, ea)
                self.assertIsNotNone(profile)
                self.assertEqual(profile["effect_id"], effect_id)
                self.assertEqual(
                    profile["source_listing_sha256"],
                    self.manifest["source"]["member_sha256"],
                )
                self.assertEqual(profile["memory_effects_status"], "proven_no_persistent_writes")

                registers = profile["register_effects"]
                self.assertEqual(registers["clobbered_registers"], contract["clobbered_registers"])
                self.assertEqual(registers["preserved_registers"], contract["preserved_registers"])
                self.assertEqual(registers["return_register"], contract["return_register"])
                self.assertTrue(registers["stack_balanced"])
                for special in contract["preserves"]:
                    key = {
                        "GBR": "preserves_gbr",
                        "PR": "preserves_pr",
                        "MACL": "preserves_macl",
                        "MACH": "preserves_mach",
                    }[special]
                    self.assertTrue(registers[key], f"{effect_id} does not preserve {special}")
                self.assertEqual(contract["stack_net_delta_bytes"], 0)

        wrapper = resolve_helper_effect("SH7058", ROM_SHA, 0x22D68)
        self.assertEqual(
            wrapper["called_entry_points"],
            ["sub_23494", "sub_2340C", "loc_232D0", "sub_231C8", "sub_23700"],
        )

    def test_sub_231c8_stack_description_does_not_claim_r2_is_restored(self) -> None:
        profile = resolve_helper_effect("SH7058", ROM_SHA, 0x231C8)
        text = profile["memory_effects"]["stack_effect"].lower()
        self.assertIn("r0", text)
        self.assertIn("r2", text)
        self.assertNotIn("save/restore of r2", text)


if __name__ == "__main__":
    unittest.main()
