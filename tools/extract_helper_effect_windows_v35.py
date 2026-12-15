#!/usr/bin/env python3
"""WO70135: extract exact-ROM helper-effect windows for sub_2251A and sub_22DA8.

Verifies the pinned listing archive/member SHA-256, re-reads the same instruction
bytes from the target ROM so listing provenance and ROM bytes must agree, and
writes a machine-readable effect summary with instruction-level provenance plus a
short human-readable analysis for each helper.

Outputs (collision-safe, WO70135-owned paths):
  EVIDENCE/READER_TRACE_V0_1/WO70135_sub_2251A_helper_effect.json
  EVIDENCE/READER_TRACE_V0_1/WO70135_sub_22DA8_helper_effect.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.reader_trace_listing_source import (  # noqa: E402
    DEFAULT_ARCHIVE,
    DEFAULT_MEMBER,
    EXPECTED_ARCHIVE_SHA256,
    extract_verified_member,
    sha256_bytes,
)

SCHEMA = "reader-trace-v35-helper-effect-window-v1"
DEFAULT_ROM = Path("VERSA f501.bin")
EXPECTED_ROM_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"
OUT_V0_1 = Path("EVIDENCE/READER_TRACE_V0_1")

INSTRUCTION_RE = re.compile(
    r"^(?P<pc>[0-9A-F]{8})\s+(?P<bytes>(?:[0-9A-F]{2}\s)+)\s*(?:CODE|DATA)\s{2,}(?P<text>\S.*)$"
)
LABEL_RE = re.compile(r"^(?P<label>[A-Za-z_][A-Za-z0-9_]*):\s*$")


def instruction_provenance(
    listing_lines: Sequence[str],
    rom: bytes,
    start: int,
    end: int,
) -> List[dict]:
    """Return listing instructions in [start, end] with ROM byte verification."""
    rows: List[dict] = []
    label: Optional[str] = None
    for line in listing_lines:
        label_match = LABEL_RE.match(line.strip())
        if label_match:
            label = label_match.group("label")
            continue
        match = INSTRUCTION_RE.match(line)
        if not match:
            continue
        pc = int(match.group("pc"), 16)
        if pc < start or pc > end:
            continue
        raw = bytes.fromhex(" ".join(match.group("bytes").split()))
        rom_bytes = rom[pc:pc + len(raw)]
        rows.append({
            "pc": f"0x{pc:05X}",
            "listing_bytes_hex": raw.hex(),
            "rom_bytes_hex": rom_bytes.hex(),
            "bytes_match_rom": rom_bytes == raw,
            "listing_text": match.group("text").strip(),
            "preceding_label": label,
        })
    return rows


def _window_summary(rows: Iterable[dict]) -> dict:
    rows = list(rows)
    pc = [row["pc"] for row in rows]
    return {
        "instruction_count": len(rows),
        "first_pc": pc[0] if pc else None,
        "last_pc": pc[-1] if pc else None,
        "all_bytes_match_rom": all(row["bytes_match_rom"] for row in rows) if rows else False,
        "listing_sha256_of_window": sha256_bytes(
            "\n".join(
                f"{row['pc']} {row['listing_bytes_hex']} {row['listing_text']}" for row in rows
            ).encode("utf-8")
        ),
    }


def build_sub_2251A(rows: List[dict], helper_rows: List[dict]) -> dict:
    return {
        "schema": SCHEMA,
        "work_order": "WO70135",
        "helper_symbol": "sub_2251A",
        "helper_ea": "0x2251A",
        "effect_id": "HE-2251A",
        "evidence_class": "exact_rom_and_pinned_listing",
        "function_region": ["0x2251A", "0x22586"],
        "exit_kind": "rts_with_restored_pr",
        "return_paths": [
            {
                "exit_block": "loc_22580",
                "entry_condition": "any probe returns non-zero (TST R0,R0; BF at 0x22522..0x2257A)",
                "result": "R2 = 1",
            },
            {
                "exit_block": "loc_22582",
                "entry_condition": "all twelve probes return zero (fallthrough BRA at 0x2257C)",
                "result": "R2 = 0 via the BRA delay slot MOV #0,R2 at 0x2257E",
            },
        ],
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R4", "R5", "R7"],
            "preserves": [
                "R3", "R6", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15",
                "GBR", "PR", "MACL", "MACH",
            ],
            "return_register": 0,
            "preserves_gbr": True,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "clobber_derivation": {
                "R0": "probe result and final MOV R2,R0 in the RTS delay slot at 0x22586",
                "R1": "sub_224EC clobbers R1 (mov.w word_225C8,R1 at 0x224EC)",
                "R2": "MOV #1,R2 at 0x22580 / MOV #0,R2 at 0x2257E",
                "R4": "literal probe key MOV #imm,R4 in every BSR delay slot, never saved",
                "R5": "sub_224EC clobbers R5 (MOV #1,R5 / MOV #0,R5)",
                "R7": "sub_224EC clobbers R7 (MOV R0,R7; SHLL R7)",
                "R3/R6": "written on no path; only sub_224EC touches R0/R1/R2/R5/R7",
                "R8-R14": "written on no path",
                "R15": "balanced STS.L PR at 0x2251A and LDS.L PR at 0x22582",
            },
        },
        "path_dependence": {
            "status": "proven_total",
            "description": "only the returned R0 predicate varies; every exit applies the same clobber set",
            "paths_enumerated": 2,
        },
        "memory_effects": {
            "status": "proven_no_persistent_writes",
            "writes": [],
            "stack_effect": "balanced PR save/restore plus sub_224EC temporary use",
            "reads": [
                "ROM pointer word at 0x225C8",
                "UBYTE[FFFFA074 + 3*signext16(probe_key) + 2]",
            ],
        },
        "probe_sequence": [
            {"bsr_pc": "0x2251C", "delay_slot_pc": "0x2251E", "r4_key": "-1"},
            {"bsr_pc": "0x22524", "delay_slot_pc": "0x22526", "r4_key": "-1"},
            {"bsr_pc": "0x2252C", "delay_slot_pc": "0x2252E", "r4_key": "0x0D"},
            {"bsr_pc": "0x22534", "delay_slot_pc": "0x22536", "r4_key": "0x38"},
            {"bsr_pc": "0x2253C", "delay_slot_pc": "0x2253E", "r4_key": "0x39"},
            {"bsr_pc": "0x22544", "delay_slot_pc": "0x22546", "r4_key": "0x3A"},
            {"bsr_pc": "0x2254C", "delay_slot_pc": "0x2254E", "r4_key": "0x3B"},
            {"bsr_pc": "0x22554", "delay_slot_pc": "0x22556", "r4_key": "0x3C"},
            {"bsr_pc": "0x2255C", "delay_slot_pc": "0x2255E", "r4_key": "0x3D"},
            {"bsr_pc": "0x22564", "delay_slot_pc": "0x22566", "r4_key": "-1"},
            {"bsr_pc": "0x2256C", "delay_slot_pc": "0x2256E", "r4_key": "-1"},
            {"bsr_pc": "0x22574", "delay_slot_pc": "0x22576", "r4_key": "-1"},
        ],
        "callees": [
            {
                "helper_ea": "0x224EC",
                "helper_symbol": "sub_224EC",
                "existing_effect_id": "HE-224EC",
                "relationship": "direct BSR from every probe; PR is not saved by the caller beyond the single entry STS.L",
            },
        ],
        "unknowns": [],
        "open_items": [],
        "windows": {
            "sub_2251A": _window_summary(rows),
            "sub_224EC": _window_summary(helper_rows),
        },
        "instructions": {"sub_2251A": rows, "sub_224EC": helper_rows},
        "readable_analysis": [
            "sub_2251A is a pure predicate over twelve runtime-table probes; it saves PR once at entry and restores it at 0x22582, so it returns normally through RTS at 0x22584.",
            "Every probe is BSR sub_224EC with the key supplied as a literal in the BSR delay slot; the return value is tested at the next instruction and a non-zero result branches to loc_22580.",
            "R4 is never saved and is overwritten before each probe, therefore the caller's R4 cannot survive the call. R0/R1/R2/R5/R7 come from sub_224EC (already pinned as HE-224EC).",
            "No path writes memory, GBR, MACH or MACL; R3 and R6 are untouched on every path, so they remain exact across the return.",
        ],
    }


def build_sub_22DA8(rows: List[dict], tail_rows: List[dict], axis_rows: List[dict]) -> dict:
    return {
        "schema": SCHEMA,
        "work_order": "WO70135",
        "helper_symbol": "sub_22DA8",
        "helper_ea": "0x22DA8",
        "effect_id": "HE-22DA8",
        "evidence_class": "exact_rom_and_pinned_listing",
        "function_region": ["0x22DA8", "0x22DD6"],
        "exit_kind": "tail_jump_to_loc_2332C",
        "tail_target": "0x2332C",
        "return_paths": [
            {
                "exit_block": "loc_233B6 via loc_2332C",
                "entry_condition": "loc_2332C RTS at 0x233BE after either the interpolated path or the 0x80 sentinel path",
                "result": "R0 = sampled/interpolated UBYTE or the 0x80 sentinel",
            },
            {
                "exit_block": "loc_233B6 via loc_23394 branch",
                "entry_condition": "second query index at or beyond the last axis index (CMP/HS R10,R9 branch at 0x23354)",
                "result": "R0 = first sampled cell, or 0x80 when that cell is at least 0x80",
            },
        ],
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R3", "R5", "R6", "R7"],
            "preserves": [
                "R4", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15",
                "GBR", "PR", "MACL", "MACH",
            ],
            "return_register": 0,
            "preserves_gbr": True,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "clobber_derivation": {
                "R0": "axis-search return, interpolation return and final sampled value (return register)",
                "R1": "fraction handoff MOV.L @R15+,R1 at 0x22DC6 and cell byte register in loc_2332C",
                "R2": "MOV R4,R2 at 0x22DCA (second axis index) and arithmetic scratch in loc_2332C",
                "R3": "MOV R5,R3 at 0x22DCC (second axis fraction)",
                "R5": "MOV #0x10,R5 row stride in the JMP delay slot at 0x22DD6, then sub_231C8 result",
                "R6": "MOV.W word_233C8,R6 at 0x2334E (0x80 sentinel constant)",
                "R7": "MOV.L off_22DD8,R7 at 0x22DD2 (tail address) and MACL scratch at 0x2333E",
                "R4": "saved by MOV.L R4,@-R15 at 0x22DAA and restored by MOV.L @R15+,R4 at 0x22DCE; sub_233CC overwrites it only inside the saved window, so the caller value is preserved",
                "R8-R11": "pushed at 0x2332C..0x23332 and restored at 0x233B8..0x233C2 including the RTS delay slot",
                "R12-R14": "written on no path",
                "R15": "balanced across sub_22DA8 and loc_2332C frames",
            },
        },
        "path_dependence": {
            "status": "proven_total",
            "description": "axis-search early exits, the interpolation path and both 0x80 sentinel branches differ only in the returned R0 value",
            "paths_enumerated": 6,
        },
        "memory_effects": {
            "status": "proven_no_persistent_writes",
            "writes": [],
            "stack_effect": (
                "balanced R4/PR save-restore in sub_22DA8 and R8-R11/PR save-restore in loc_2332C; "
                "reads one caller stack argument (second query byte) at @(0x10,R15)"
            ),
            "reads": [
                "UBYTE map cells at the caller-supplied map base",
                "UBYTE axis tables supplied through R5 and R6",
                "ROM pointer words at 0x22DD8/0x22DDC/0x233C4 and UWORD 0x80 at 0x233C8",
            ],
        },
        "caller_inputs": {
            "registers": ["R4 = map base", "R5 = first axis pointer", "R6 = second axis pointer", "R7 = first UBYTE query"],
            "stack": ["second UBYTE query read from @(0x10,R15)"],
        },
        "callees": [
            {
                "helper_ea": "0x233CC",
                "helper_symbol": "sub_233CC",
                "relationship": "JSR @R7 twice; raw UBYTE axis search returning index in R4 and fraction in R5",
            },
            {
                "helper_ea": "0x231C8",
                "helper_symbol": "sub_231C8",
                "existing_effect_id": "HE-231C8",
                "relationship": "JSR @R7 inside loc_2332C; preserves R3-R15 and MACL",
            },
        ],
        "unknowns": [],
        "open_items": [],
        "windows": {
            "sub_22DA8": _window_summary(rows),
            "loc_2332C": _window_summary(tail_rows),
            "sub_233CC": _window_summary(axis_rows),
        },
        "instructions": {
            "sub_22DA8": rows,
            "loc_2332C": tail_rows,
            "sub_233CC": axis_rows,
        },
        "readable_analysis": [
            "sub_22DA8 is a two-axis 16x16 UBYTE map reader that ends in a tail jump to loc_2332C, so its return to the caller happens through loc_2332C's RTS at 0x233BE.",
            "The wrapper saves R4 at 0x22DAA and restores it at 0x22DCE; the axis search is therefore free to overwrite R4 without destroying the caller's map base.",
            "loc_2332C preserves R8-R11 and PR on its own frame, so the caller's R8-R11 survive even though the tail uses them as working registers.",
            "Both interpolation branches test sampled cells against 0x80 and can return that sentinel, but every branch applies the same clobber set; no path leaves R4, R8-R14, GBR, MACL or MACH modified.",
            "There are no memory writes on any path: the reader only samples UBYTE cells and axis tables supplied by the caller.",
        ],
    }


def write_json(path: Path, document: dict) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(document, indent=2, sort_keys=False) + "\n"
    path.write_text(text, encoding="utf-8")
    return sha256_bytes(text.encode("utf-8"))


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=DEFAULT_ROM)
    parser.add_argument("--listing-archive", type=Path, default=DEFAULT_ARCHIVE)
    parser.add_argument("--output-dir", type=Path, default=OUT_V0_1)
    args = parser.parse_args(argv)

    rom = args.rom.read_bytes()
    rom_sha = sha256_bytes(rom)
    if rom_sha != EXPECTED_ROM_SHA256:
        raise SystemExit(f"ROM SHA-256 mismatch: {rom_sha}")

    listing_bytes, source = extract_verified_member(
        args.listing_archive,
        member_name=DEFAULT_MEMBER,
        expected_archive_sha256=EXPECTED_ARCHIVE_SHA256,
    )
    lines = listing_bytes.decode("utf-8", "replace").splitlines()

    windows = {
        "sub_2251A": instruction_provenance(lines, rom, 0x2251A, 0x22586),
        "sub_224EC": instruction_provenance(lines, rom, 0x224EC, 0x22518),
        "sub_22DA8": instruction_provenance(lines, rom, 0x22DA8, 0x22DD6),
        "loc_2332C": instruction_provenance(lines, rom, 0x2332C, 0x233C2),
        "sub_233CC": instruction_provenance(lines, rom, 0x233CC, 0x23406),
    }
    for name, rows in windows.items():
        if not rows:
            raise SystemExit(f"empty listing window for {name}")
        bad = [row for row in rows if not row["bytes_match_rom"]]
        if bad:
            raise SystemExit(f"listing/ROM byte mismatch in {name}: {bad[:3]}")

    provenance = {
        "rom_sha256": rom_sha,
        "listing_archive_sha256": source.get("archive_sha256"),
        "listing_member_sha256": source.get("member_sha256"),
    }
    outputs: Dict[str, str] = {}
    for name, builder, keys in (
        ("sub_2251A", build_sub_2251A, ("sub_2251A", "sub_224EC")),
        ("sub_22DA8", build_sub_22DA8, ("sub_22DA8", "loc_2332C", "sub_233CC")),
    ):
        document = builder(*(windows[key] for key in keys))
        document["provenance"] = provenance
        document["all_window_bytes_match_rom"] = all(
            row["bytes_match_rom"] for key in keys for row in windows[key]
        )
        path = args.output_dir / f"WO70135_{name}_helper_effect.json"
        digest = write_json(path, document)
        outputs[path.as_posix()] = digest
        print(f"{path} sha256={digest}")

    manifest_path = args.output_dir / "WO70135_helper_effect_manifest.json"
    manifest = {
        "schema": "reader-trace-v35-helper-effect-manifest-v1",
        "work_order": "WO70135",
        "provenance": provenance,
        "outputs": outputs,
        "windows": {name: _window_summary(rows) for name, rows in windows.items()},
    }
    write_json(manifest_path, manifest)
    print(f"{manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
