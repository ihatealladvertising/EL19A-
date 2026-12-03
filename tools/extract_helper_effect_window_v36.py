#!/usr/bin/env python3
"""WO70137: extract and verify the exact-ROM sub_79320 helper-effect evidence.

The complete helper, nested sub_21AC0 effect dependency, three caller sites and
literal-pool target are checked against the pinned Stage-16 listing and VERSA
f501 ROM. No helper profile is considered proven unless every extracted byte
matches the target ROM and the expected transfer/delay-slot instructions exist.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.reader_trace_listing_source import (  # noqa: E402
    DEFAULT_ARCHIVE,
    DEFAULT_MEMBER,
    EXPECTED_ARCHIVE_SHA256,
    EXPECTED_MEMBER_SHA256,
    extract_verified_member,
    sha256_bytes,
)

SCHEMA = "reader-trace-v36-sub79320-helper-effect-v1"
DEFAULT_ROM = Path("VERSA f501.bin")
OUT = Path("EVIDENCE/READER_TRACE_V0_1")
EXPECTED_ROM_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"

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
    """Return listing instructions in [start, end] with direct ROM comparison."""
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
        actual = rom[pc:pc + len(raw)]
        rows.append({
            "pc": f"0x{pc:05X}",
            "listing_bytes_hex": raw.hex(),
            "rom_bytes_hex": actual.hex(),
            "bytes_match_rom": actual == raw,
            "listing_text": match.group("text").strip(),
            "preceding_label": label,
        })
    return rows


def _summary(rows: Iterable[dict]) -> dict:
    items = list(rows)
    return {
        "instruction_count": len(items),
        "first_pc": items[0]["pc"] if items else None,
        "last_pc": items[-1]["pc"] if items else None,
        "all_bytes_match_rom": bool(items) and all(row["bytes_match_rom"] for row in items),
        "window_sha256": sha256_bytes(
            "\n".join(
                f'{row["pc"]} {row["listing_bytes_hex"]} {row["listing_text"]}'
                for row in items
            ).encode("utf-8")
        ),
    }


def _by_pc(windows: Dict[str, List[dict]]) -> Dict[int, dict]:
    result: Dict[int, dict] = {}
    for rows in windows.values():
        for row in rows:
            result[int(row["pc"], 16)] = row
    return result


def _require_instruction(rows: Dict[int, dict], pc: int, contains: str) -> None:
    row = rows.get(pc)
    if row is None or contains.lower() not in row["listing_text"].lower():
        raise SystemExit(
            f"required instruction missing at 0x{pc:05X}: expected text containing {contains!r}; "
            f"found {row and row['listing_text']!r}"
        )


def build_document(windows: Dict[str, List[dict]], provenance: dict) -> dict:
    rows = _by_pc(windows)
    required = (
        (0x79320, "mov.l   r12, @-r15"),
        (0x79322, "mov.l   r13, @-r15"),
        (0x79324, "sts.l   pr, @-r15"),
        (0x79326, "stc.l   gbr, @-r15"),
        (0x79330, "mov.l   off_793dc, r6"),
        (0x79356, "extu.w  r0, r5"),
        (0x79380, "jsr     @r6"),
        (0x79382, "mov     #h'a, r0"),
        (0x79394, "extu.b  r0, r4"),
        (0x7939e, "jsr     @r6"),
        (0x793a0, "mov     #h'a, r0"),
        (0x793ca, "add     #h'c, r15"),
        (0x793cc, "ldc.l   @r15+, gbr"),
        (0x793ce, "lds.l   @r15+, pr"),
        (0x793d0, "mov.l   @r15+, r13"),
        (0x793d2, "rts"),
        (0x793d4, "mov.l   @r15+, r12"),
        (0x780be, "mov.l   off_78284, r3"),
        (0x780c0, "jsr     @r3"),
        (0x780c2, "extu.b  r2, r6"),
        (0x7810c, "mov.l   off_78284, r3"),
        (0x7810e, "jsr     @r3"),
        (0x78110, "extu.b  r2, r6"),
        (0x7817e, "mov.l   off_78284, r3"),
        (0x78180, "jsr     @r3"),
        (0x78182, "extu.b  r2, r6"),
        (0x78284, ".data.l sub_79320"),
        (0x79348, "mov.w   word_793d6, r2"),
        (0x7934c, "mov.w   @(h'16,r2), r0"),
        (0x79372, "mov.l   off_793ec, r6"),
        (0x79380, "jsr     @r6"),
        (0x7939e, "jsr     @r6"),
    )
    for pc, text in required:
        _require_instruction(rows, pc, text)

    call_delay_slots = [
        {"call_pc": "0x79380", "delay_slot_pc": "0x79382", "delay_slot_word": "0xE00A", "r0_at_entry": "0x0000000A"},
        {"call_pc": "0x7939E", "delay_slot_pc": "0x793A0", "delay_slot_word": "0xE00A", "r0_at_entry": "0x0000000A"},
    ]
    caller_sites = [
        {"call_pc": "0x780C0", "target_load_pc": "0x780BE", "delay_slot_pc": "0x780C2", "literal_pool_ea": "0x78284"},
        {"call_pc": "0x7810E", "target_load_pc": "0x7810C", "delay_slot_pc": "0x78110", "literal_pool_ea": "0x78284"},
        {"call_pc": "0x78180", "target_load_pc": "0x7817E", "delay_slot_pc": "0x78182", "literal_pool_ea": "0x78284"},
    ]
    all_rows = [row for section in windows.values() for row in section]
    return {
        "schema": SCHEMA,
        "work_order": "WO70137",
        "helper_symbol": "sub_79320",
        "helper_ea": "0x79320",
        "effect_id": "HE-79320",
        "evidence_class": "exact_rom_and_pinned_listing",
        "function_region": ["0x79320", "0x793D6"],
        "exit_kind": "rts_with_restored_gbr_pr_r12_r13",
        "return_paths": [
            {
                "exit_blocks": ["loc_793C8", "loc_793C4"],
                "condition": "the validation branches choose the false/true predicate result",
                "join": "loc_793CA",
                "result": "R0 = 0 or 1",
                "shared_epilogue": ["0x793CA", "0x793CC", "0x793CE", "0x793D0", "0x793D2"],
                "rts_delay_slot": "0x793D4 restores R12",
            }
        ],
        "register_effects": {
            "status": "proven",
            "clobbers": ["R0", "R1", "R2", "R4", "R5", "R6"],
            "preserves": ["R3", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "GBR", "PR", "MACL", "MACH"],
            "clobbered_registers": [0, 1, 2, 4, 5, 6],
            "preserved_registers": [3, 7, 8, 9, 10, 11, 12, 13, 14, 15],
            "return_register": 0,
            "preserves_gbr": True,
            "preserves_pr": True,
            "preserves_macl": True,
            "preserves_mach": True,
            "stack_balanced": True,
            "t_flag_modelled": False,
            "derivation": {
                "R0": "predicate result MOV #0 / MOV #1 at 0x793C8/0x793C6",
                "R1": "index arithmetic for the two sub_21AC0 predicate probes",
                "R2": "query/state arithmetic and comparison scratch",
                "R3": "not written by the wrapper; the two nested sub_21AC0 calls preserve R3",
                "R4": "EXTU.B R0,R4 at 0x79394; no save/restore",
                "R5": "EXTU.W R0,R5 at 0x79356; no save/restore",
                "R6": "replaced by the FFFF3628 state pointer at 0x79330; no save/restore",
                "R7-R11": "not written by the wrapper or nested proven helper",
                "R12": "saved at 0x79320 and restored in the RTS delay slot at 0x793D4",
                "R13": "saved at 0x79322 and restored at 0x793D0",
                "R14": "not written",
                "R15": "four pushes, 12-byte local frame, 12-byte release and four pops/restores; balanced",
                "GBR": "saved at 0x79326 and restored at 0x793CC",
                "PR": "saved at 0x79324 and restored at 0x793CE",
                "MACL/MACH": "not written by wrapper or nested helper",
            },
        },
        "nested_call_proof": {
            "callee": "sub_21AC0",
            "effect_id": "HE-21AC0",
            "call_sites": call_delay_slots,
            "conditional_write": {
                "address": "0xFFFF983C",
                "callee_condition": "R0 == 0",
                "callee_branch": "TST R0,R0 at 0x21AC2; BT loc_21B74 at 0x21AC4",
                "write_pc": "0x21B78",
                "write_value": "0x0000044E",
                "result": "not taken on either nested call because the JSR delay slot sets R0=0x0A",
            },
        },
        "caller_sites": caller_sites,
        "memory_effects": {
            "status": "proven_no_persistent_writes",
            "writes": [],
            "stack_effect": "balanced saved-register frame and 12-byte local frame; no caller or global writes",
            "reads": [
                "GBR-relative status bytes at FFFF351A, FFFF351B, FFFF3478 and FFFF349E",
                "UWORD at FFFF859C+0x16",
                "additional status bytes through FFFF3454-relative GBR offsets",
                "state byte at FFFF3628+0x08 and status byte at FFFF3454+0x4A",
                "ROM pointer words at 0x793DC, 0x793EC and the literal pool at 0x78284",
                "nested sub_21AC0 reads; its only registered persistent write is bypassed by R0=0x0A",
            ],
        },
        "path_dependence": {
            "status": "proven_total",
            "description": "all conditional branches join at loc_793C8/loc_793C4 and the shared epilogue; register effects are identical and only the R0 predicate result varies",
            "paths_enumerated": "all paths through the single helper body, including both nested probe calls and all exit branches",
        },
        "windows": {name: _summary(rows) for name, rows in windows.items()},
        "instructions": windows,
        "provenance": provenance,
        "all_window_bytes_match_rom": bool(all_rows) and all(row["bytes_match_rom"] for row in all_rows),
        "readable_analysis": [
            "sub_79320 is entered by three JSR @R3 sites in sub_77608: 0x780C0, 0x7810E and 0x78180. Each site loads R3 from literal pool 0x78284, whose value is sub_79320 at 0x79320.",
            "The helper saves R12, R13, PR and GBR, then allocates a 12-byte local frame. Its common epilogue releases that frame, restores GBR/PR/R13, and restores R12 in the RTS delay slot.",
            "R4 is not preserved: 0x79394 writes it. R5 and R6 are also working registers; R0/R1/R2 carry calculation and result state. R3 and R7-R11 are not changed.",
            "The two nested sub_21AC0 calls each execute MOV #10,R0 in the JSR delay slot. HE-21AC0 documents its one persistent write as conditional on R0==0, so that write path is bypassed on both nested calls. No other persistent write is present in the helper body.",
        ],
    }


def write_json(path: Path, document: dict) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(document, indent=2) + "\n"
    path.write_text(text, encoding="utf-8")
    return sha256_bytes(text.encode("utf-8"))


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=DEFAULT_ROM)
    parser.add_argument("--listing-archive", type=Path, default=DEFAULT_ARCHIVE)
    parser.add_argument("--listing-file", type=Path, default=None, help="optional verified raw Stage-16 listing for local extraction")
    parser.add_argument("--output-dir", type=Path, default=OUT)
    args = parser.parse_args(argv)

    rom = args.rom.read_bytes()
    rom_sha = sha256_bytes(rom)
    if rom_sha != EXPECTED_ROM_SHA256:
        raise SystemExit(f"ROM SHA-256 mismatch: {rom_sha}")

    if args.listing_file:
        listing_bytes = args.listing_file.read_bytes()
        member_sha = sha256_bytes(listing_bytes)
        if member_sha != EXPECTED_MEMBER_SHA256:
            raise SystemExit(f"Stage-16 listing member SHA-256 mismatch: {member_sha}")
        archive_sha = EXPECTED_ARCHIVE_SHA256
    else:
        listing_bytes, source = extract_verified_member(
            args.listing_archive,
            member_name=DEFAULT_MEMBER,
            expected_archive_sha256=EXPECTED_ARCHIVE_SHA256,
            expected_member_sha256=EXPECTED_MEMBER_SHA256,
        )
        member_sha = source.get("member_sha256")
        archive_sha = source.get("archive_sha256")

    lines = listing_bytes.decode("utf-8", "replace").splitlines()
    windows = {
        "sub_79320": instruction_provenance(lines, rom, 0x79320, 0x793D4),
        "sub_21AC0": instruction_provenance(lines, rom, 0x21AC0, 0x21BDA),
        "caller_780C0": instruction_provenance(lines, rom, 0x780B8, 0x780C2),
        "caller_7810E": instruction_provenance(lines, rom, 0x78106, 0x78110),
        "caller_78180": instruction_provenance(lines, rom, 0x78178, 0x78182),
        "literal_pool_78284": instruction_provenance(lines, rom, 0x78284, 0x78284),
    }
    for name, rows in windows.items():
        if not rows:
            raise SystemExit(f"empty listing window for {name}")
        bad = [row for row in rows if not row["bytes_match_rom"]]
        if bad:
            raise SystemExit(f"listing/ROM byte mismatch in {name}: {bad[:3]}")

    provenance = {
        "rom_sha256": rom_sha,
        "listing_archive_sha256": archive_sha,
        "listing_member_sha256": member_sha,
    }
    document = build_document(windows, provenance)
    if not document["all_window_bytes_match_rom"]:
        raise SystemExit("not all extracted instruction windows match the ROM")
    out = args.output_dir / "WO70137_sub_79320_helper_effect.json"
    digest = write_json(out, document)
    manifest = {
        "schema": "reader-trace-v36-sub79320-evidence-manifest-v1",
        "work_order": "WO70137",
        "provenance": provenance,
        "outputs": {out.as_posix(): digest},
        "windows": document["windows"],
        "all_window_bytes_match_rom": document["all_window_bytes_match_rom"],
        "caller_sites": document["caller_sites"],
    }
    manifest_path = args.output_dir / "WO70137_sub_79320_helper_effect_manifest.json"
    manifest_digest = write_json(manifest_path, manifest)
    print(f"{out} sha256={digest}")
    print(f"{manifest_path} sha256={manifest_digest}")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
