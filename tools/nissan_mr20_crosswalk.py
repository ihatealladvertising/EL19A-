#!/usr/bin/env python3
"""Reproducible Nissan MR20DE / EL19A cross-generation firmware comparison.

This is an evidence generator, not a tuning-definition builder. It decodes the
Consult DAT members, fingerprints each image independently, scans supported
SH705x helper/call structures, compares exact bytes and table payloads, ranks
structural function-profile candidates, and writes a six-subsystem evidence
crosswalk. Structural matches never promote a physical function or calibration
meaning by themselves.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import struct
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

from sh705x_rom_loader import load_any_rom, load_dat_bytes, load_hitachi_ecm_can_dat, parse_nissan_metadata
from sh7058_cross_rom_scanner import build_scan_export, discover_helpers, extract_calls
from sh705x_discovery_v2 import to_per_address_catalogue
from lib.romtool.processors.sh705x_direct import (
    DEFAULT_MAX_BLOCKS_PER_ROUTINE,
    DEFAULT_MAX_INSTRUCTIONS_PER_BLOCK,
    MAX_BLOCKS_PER_ROUTINE_CAP,
    discover_direct_rom_reads,
)
from lib.romtool.evidence.direct_reader_audit_provider import load_direct_reader_audit
from lib.romtool.profiles.nissan_sh705x import infer_layout
from nissan_sh705x_workbench import (
    build_func_profiles,
    elem_width,
    rom_fingerprint,
    score_func_pair,
    summarize_tables,
)
from lib.romtool.processors.sh705x import (
    branch_target,
    build_bounded_cfg,
    instruction_support,
    is_bsr,
    resolve_pc_relative_pool,
)

SCHEMA = "nissan-mr20-el19a-crosswalk-v1"
DAT_ARCHIVE = "EVIDENCE/side project/dat.zip"
EL19A_PATH = "VERSA f501.bin"
EL19A_LST_ZIP = "EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip"
QASHQAI_PATH = "EVIDENCE/Nissan_Qashqai_2006_2.0i_140_hp_Hitachi_BEDxxx_MECxxx_OBD_NR.zip"
REFERENCE_ROM_ZIPS = (
    ("14ME6B_20180703", "EVIDENCE/rr roms/14ME6B_2XHK19BDF1-20180703-184814.bin.zip", "059508601a8c259535446df0e3cc6a0e76676576099ff72e898bab91d5e26354"),
    ("14ME6B_20180802", "EVIDENCE/rr roms/14ME6B_2XHK19BDF1-20180802-181458.bin.zip", "707fe48d52e1cceef2163b6c2050a4f21bfaa9b3bbe33411b663371ec00478a4"),
)
EXPECTED_CODES = ("BB13D", "9AH3E", "4ME6B", "9SA1A", "3HN8A")
IDENTIFIER_TSV = "EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_identifier_links.tsv"

# External family-level platform leads. These do NOT identify the processor embedded in the extracted DATs.
EXTERNAL_IDENTITY_QUALIFICATIONS = {
    "3HN8A": [{
        "warning": "The repository catalogue row labels this ECU code as 2016 Micra_K12 / MR20DE / MT, but independent 2016 Micra technical data specifies HR16DE and Micra K12 is an earlier generation; treat the vehicle/engine association as disputed.",
        "scope": "The internal index confidence is HIGH_FOR_ECU_PART_NUMBER, not independent proof of the model/year/engine mapping.",
        "sources": [
            "https://fr.nissan.ca/content/dam/Nissan/Canada/manuals-and-guides/micra-fr/2016/2016F-Nissan-Micra.pdf#page=321",
            "https://sct-catalogue.de/imgbank/Image/public/download/Filter_PKW_2016.pdf#page=160",
        ],
        "evidence_grade": "CATALOGUE_MODEL_ENGINE_CONFLICT",
    }]
}

EXTERNAL_PROCESSOR_LEADS = {
    "BB13D": [
        {
            "claim": "2012 Qashqai J10 2.0 MR20DE listed with Hitachi MEC951; ECU micro field is blank",
            "scope": "Exact model/year/engine platform lead, but does not identify MCU or the exact 23710-BB13D DAT",
            "source_title": "Alientech Powergate3 vehicle compatibility list",
            "url": "https://www.alientech-tools.com/docs/powergate3_list.pdf#page=267",
            "evidence_grade": "MODEL_PLATFORM_ECU_FAMILY_ONLY",
        },
        {
            "claim": "Older KESS vehicle list maps 2011-2013 Qashqai J10 2.0 MR20DE to Hitachi A56-876 (K-Line) / SH7055",
            "scope": "Conflicting older platform listing; market/ECU part/version is not tied to this DAT",
            "source_title": "Alientech KESSv2 vehicle list",
            "url": "https://www.turmax.com/alientech/files/img_news/ksuite-list_3.32.pdf#page=654",
            "evidence_grade": "OLDER_PLATFORM_PROCESSOR_CONFLICT",
        },
        {
            "claim": "SH705828N family lead for a Qashqai 2.0 ECU carrying hardware prefix 2371-BB13D",
            "scope": "Separate ECU production/software identifier 2TRKH9RN5 / 1BB13D_2TRKH9RN5; not this exact BB13D DAT and not proof of its memory map",
            "source_title": "Hitachi SH705828N 2TRKH9RN5 2371-bb13d",
            "url": "https://www.chiptuning-files-service.com/nissan/qashqai/2-0-r4/278879-2trkh9rn5-2371-bb13d-1bb13d_2trkh9rn5",
            "evidence_grade": "RELATED_HARDWARE_PREFIX_LEAD",
        },
    ],
    "9AH3E": [{
        "claim": "MEC90-xxx / SH7058 is catalogued for 2007-2012 Sentra B16 2.0 MR20DE",
        "scope": "Model/platform compatibility evidence; exact 23710-9AH3E application is a catalogue lead. Independently, the correctly decrypted DAT carries FID 2TRKHB4N6 and embedded SH705828N metadata.",
        "source_title": "Alientech Powergate3 vehicle compatibility list and Nissan OE ECM parts listing",
        "url": "https://www.alientech-tools.com/docs/powergate3_list.pdf#page=267",
        "companion_url": "https://www.nissanpartsdeal.com/parts-list/2012-nissan-sentra/engine_electrical/engine_control_module.html",
        "evidence_grade": "MODEL_PLATFORM_PROCESSOR_LEAD",
    }],
}
DEFINITION_ARCHIVES = (
    "EVIDENCE/NissanDefinitions-master.zip",
    "EVIDENCE/side project/NissanDefinitions-master.zip",
    "EVIDENCE/side project/NissanDefs-master.zip",
    "EVIDENCE/side project/NissanDefs-master(1).zip",
)

# These are EL19A-side anchors recovered from the repository's target-side
# disassembly/work orders. They are not assumed to be same-address in donors.
SUBSYSTEMS = [
    {
        "id": "crank_cam_engine_state",
        "name": "Crank/cam synchronization and engine-state calculation",
        "el19a_anchors": "sub_257AC; sub_2088C; INT_ATU02_ICI0A; INT_ATU12_IMI1AE; sub_34476",
        "el19a_established": (
            "sub_257AC reads UDWORD FFFF14E0 and previous sample FFFF8650, "
            "forms an unsigned interval, shifts by 5 and stores FFFF85E4; "
            "sub_34476 derives a reciprocal speed-related value. WO65104 "
            "records a conditional ATU-II ICR0A read/store to FFFF14E0."
        ),
        "el19a_gaps": (
            "The complete CKP/CMP phase relationship, active capture event/edge, "
            "timer timebase and full synchronization-loss state machine are not "
            "closed. The two interrupt paths share sub_2088C; that alone does "
            "not identify every physical source."
        ),
        "2012_search": (
            "Find input-capture vector setup, timer register reads, edge/pulse "
            "validation, period history, missing-tooth/pulse state and the "
            "shared engine-speed/position state consumed by fuel and spark."
        ),
        "proof_status": "PARTIAL_TARGET_PATH; DONOR_FUNCTION_ID_UNRESOLVED",
        "sources": "CONTROL/WO65104.md; CONTROL/WO64851.md; FINDINGS/records/FND-000014.md",
    },
    {
        "id": "maf_temperature",
        "name": "MAF and temperature sensor conditioning",
        "el19a_anchors": "ADC2 AN27; sub_22E28; 0x0F406; 0x0F712/0x10F8A; FFFF8588/FFFF8589",
        "el19a_established": (
            "ECT AN27 acquisition reaches FFFF8588 and the 0x0F406 lookup; "
            "the same 32-point NTC-like transfer is also used by an IAT path. "
            "OBD temperature conversion is separately traced."
        ),
        "el19a_gaps": (
            "A physical MAF-voltage/frequency-to-air-mass transfer and its "
            "downstream air-mass consumer are not established. The 0x0F712/"
            "0x10F8A UWORD pair remains physically unidentified."
        ),
        "2012_search": (
            "Trace ADC channel configuration and scan order, filter/state "
            "buffers, NTC conversion callers, MAF frequency/voltage input, "
            "air-mass state and all consumers. Keep ECT, IAT and MAF separated."
        ),
        "proof_status": "ECT_IAT_PATH_PARTIAL; PHYSICAL_MAF_UNRESOLVED",
        "sources": "EVIDENCE/EL19A_WO90228_REV_LIMIT_IGNITION_FUEL_V14.md; FINDINGS/records/FND-000014.md; FINDINGS/records/FND-000006.md",
    },
    {
        "id": "fuel_injector",
        "name": "Fuel calculations and injector scheduling",
        "el19a_anchors": "sub_4A784; sub_543CC; sub_4A876; sub_28794; FFFF1276; ATUII FFFFF640..FFFFF646",
        "el19a_established": (
            "The four-channel loop builds/shapes UWORD values in FFFF1276+2*ch; "
            "sub_4A876 passes that buffer to sub_28794, which programs the "
            "four ATU-II DCNT8 compare channels at FFFFF640+2*ch."
        ),
        "el19a_gaps": (
            "The upstream producer of FFFF119C+2*ch, physical fuel-mass/AFR "
            "meaning, injector K, battery dead-time, timer timebase and "
            "external pin/load mapping are not fully established."
        ),
        "2012_search": (
            "Trace airflow/load and temperature inputs through base-fuel "
            "arithmetic, transient/enrichment corrections, per-cylinder "
            "allocation, injector offset and the final compare-register writes."
        ),
        "proof_status": "FOUR_CHANNEL_TIMER_SINK_PROVEN; PHYSICAL_QUANTITY_PARTIAL",
        "sources": "EVIDENCE/EL19A_WO90233_FUEL_TIMER_SINK_TRACE_V1.md; CONTROL/WO90233.md; CONTROL/WO90228.md",
    },
    {
        "id": "ignition_coil",
        "name": "Ignition calculations and coil scheduling",
        "el19a_anchors": "sub_470CC; sub_27720; 0x09B2E/0x09C2E/0x09DAE; ATUII FFFFF5C2/FFFFF5C4",
        "el19a_established": (
            "The timing path computes FFFF85CB for OBD PID 0x0E and calls "
            "sub_27720, which programs ATU-II channel-11 compare words "
            "FFFFF5C2/FFFFF5C4. Target timing-map/correction paths feed this chain."
        ),
        "el19a_gaps": (
            "The external coil pin/load assignment and full dwell/charge "
            "strategy are not independently established by the timer write "
            "alone. Preserve the distinction between advance calculation "
            "and physical coil output."
        ),
        "2012_search": (
            "Trace base advance, load/speed interpolation, temperature and "
            "knock corrections, dwell/charge scheduling, final timer compare "
            "writes and the external output routing."
        ),
        "proof_status": "TIMING_TO_TIMER_PATH_PROVEN; EXTERNAL_COIL_MAPPING_OPEN",
        "sources": "EVIDENCE/EL19A_WO90228_REV_LIMIT_IGNITION_FUEL_V14.md; EVIDENCE/EL19A_V18_ACTION_A_TO_C_AND_AXIS_CONSOLIDATION_V1.md",
    },
    {
        "id": "throttle_idle_vtc",
        "name": "Throttle, idle and VTC control",
        "el19a_anchors": "sub_36D80; sub_369D0; 0x0FEE0; sub_36A26; sub_36E02; 0x0EEDE",
        "el19a_established": (
            "The ETC target path includes the 64-point 0x0FEE0 lookup, "
            "FFFF84A6/FFFF1840 target staging and the sub_36A26 first-order "
            "lag to FFFF1810, followed by feedback processing."
        ),
        "el19a_gaps": (
            "The complete idle-speed/actuator loop is not closed. No "
            "convergent target-side cam-angle query/consumer proves a VTC "
            "target map; 0x0EEDE and related donor labels remain hypotheses."
        ),
        "2012_search": (
            "Separate electronic throttle target/feedback from idle-speed "
            "control and cam-phaser control. Trace throttle actuator registers, "
            "idle target/state, cam sensor phase, VTC target/error and solenoid PWM."
        ),
        "proof_status": "ETC_TARGET_LAG_PATH_PROVEN; IDLE_AND_VTC_IDENTITY_OPEN",
        "sources": "EVIDENCE/EL19A_0x65XXX_0x6FXXX_ETC_BATCH_SOLVE_V1.md; EVIDENCE/EL19A_WO90223_VTC_MAF_CVT_REVIEW_V1.tsv; CONTROL/WO90223.md",
    },
    {
        "id": "diagnostics_protection",
        "name": "Diagnostics and protection paths",
        "el19a_anchors": "sub_48024; sub_47B54; sub_4A912; sub_4A876; sub_28794; FFFF100E; FFFF1C70",
        "el19a_established": (
            "The hard rev-limit path uses target RPM thresholds 0x095D6 "
            "(6,550 RPM entry) and 0x095DE (6,250 RPM recovery), creates a "
            "per-cylinder fire/skip mask and reaches the four-channel "
            "DCNT8 injector scheduling routine."
        ),
        "el19a_gaps": (
            "This establishes a protection-to-injector-skip path, not the "
            "entire DTC system. Diagnostic producers, fail-safe substitutions, "
            "limp modes and all ignition/throttle protection endpoints need "
            "separate tracing."
        ),
        "2012_search": (
            "Trace fault detection and DTC state producers, substitution/"
            "fallback values, rev/overspeed protection, cylinder cut masks, "
            "throttle protection and their final actuator/diagnostic sinks."
        ),
        "proof_status": "REV_LIMIT_TO_INJECTOR_CUT_PROVEN; FULL_DTC_GRAPH_OPEN",
        "sources": "CONTROL/WO90228.md; EVIDENCE/EL19A_WO90228_REV_LIMIT_IGNITION_FUEL_V14.md",
    },
]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def hex_addr(value: int | None) -> str:
    return "" if value is None else f"0x{value:05X}"


def contiguous_runs(a: bytes, b: bytes) -> list[dict[str, int]]:
    """Return half-open same-offset differing runs across the common image extent."""
    limit = min(len(a), len(b))
    runs: list[dict[str, int]] = []
    start = None
    for i in range(limit):
        if a[i] != b[i]:
            if start is None:
                start = i
        elif start is not None:
            runs.append({"start": start, "end_exclusive": i, "length": i - start})
            start = None
    if start is not None:
        runs.append({"start": start, "end_exclusive": limit, "length": limit - start})
    if len(a) != len(b):
        runs.append({
            "start": limit,
            "end_exclusive": max(len(a), len(b)),
            "length": abs(len(a) - len(b)),
        })
    return runs


def same_offset_diff_summary(a: bytes, b: bytes, window_size: int = 0x10000) -> dict:
    common = min(len(a), len(b))
    changed = sum(x != y for x, y in zip(a[:common], b[:common]))
    length_delta = abs(len(a) - len(b))
    runs = contiguous_runs(a, b)
    common_suffix = 0
    if len(a) == len(b):
        i = len(a) - 1
        while i >= 0 and a[i] == b[i]:
            common_suffix += 1
            i -= 1
    windows = []
    for start in range(0, common, window_size):
        end = min(common, start + window_size)
        n = sum(x != y for x, y in zip(a[start:end], b[start:end]))
        if n:
            windows.append({
                "start": start,
                "end_exclusive": end,
                "different_bytes": n,
                "compared_bytes": end - start,
            })
    return {
        "len_a": len(a),
        "len_b": len(b),
        "common_length": common,
        "length_delta": length_delta,
        "different_bytes_same_offset": changed,
        "identical_bytes_same_offset": common - changed,
        "agreement_percent_common_range": round((common - changed) * 100.0 / common, 6) if common else None,
        "diff_run_count": len(runs),
        "first_difference": runs[0]["start"] if runs else None,
        "last_difference_end_exclusive": runs[-1]["end_exclusive"] if runs else None,
        "same_offset_common_suffix_bytes": common_suffix,
        "same_offset_common_suffix_start": (len(a) - common_suffix) if len(a) == len(b) else None,
        "windows": windows,
        "runs": runs,
    }


def sh2_opcode_probe(rom: bytes, block_size: int = 0x10000) -> dict:
    """Heuristic SH-2-like opcode census; scans both code and data, never proves CPU."""
    first = next((i for i, value in enumerate(rom) if value != 0xFF), len(rom))
    start = first + (first & 1)
    counts = Counter()
    per_block: dict[int, Counter] = defaultdict(Counter)
    branch_targets = Counter()
    literal_classes = Counter()
    for pc in range(start, len(rom) - 1, 2):
        op = (rom[pc] << 8) | rom[pc + 1]
        kind = None
        target = None
        if (op & 0xF000) in (0xA000, 0xB000):
            kind = "BRA" if (op & 0xF000) == 0xA000 else "BSR"
            disp = op & 0x0FFF
            if disp & 0x800: disp -= 0x1000
            target = pc + 4 + disp * 2
        elif (op & 0xFF00) in (0x8900, 0x8B00, 0x8D00, 0x8F00):
            kind = {0x8900:"BT", 0x8B00:"BF", 0x8D00:"BT_S", 0x8F00:"BF_S"}[op & 0xFF00]
            disp = op & 0xFF
            if disp & 0x80: disp -= 0x100
            target = pc + 4 + disp * 2
        elif (op & 0xF0FF) == 0x0023: kind = "BRAF"
        elif (op & 0xF0FF) == 0x0003: kind = "BSRF"
        elif (op & 0xF0FF) == 0x402B: kind = "JMP"
        elif (op & 0xF0FF) == 0x400B: kind = "JSR"
        elif op == 0x000B: kind = "RTS"
        elif op == 0x002B: kind = "RTE"
        elif (op & 0xF000) == 0xD000:
            kind = "MOVL_PC"
            pool = ((pc + 4) & ~3) + (op & 0xFF) * 4
            if 0 <= pool <= len(rom) - 4:
                value = int.from_bytes(rom[pool:pool+4], "big")
                literal_classes["mmio_ram" if value >= 0xFFFF0000 else "rom_like" if value < len(rom) else "other"] += 1
        elif (op & 0xF000) == 0x9000:
            kind = "MOVW_PC"
            pool = pc + 4 + (op & 0xFF) * 2
            if 0 <= pool <= len(rom) - 2:
                value = int.from_bytes(rom[pool:pool+2], "big")
                literal_classes["u16_ffxx" if value >= 0xFF00 else "u16_other"] += 1
        elif (op & 0xFF00) == 0xC700: kind = "MOVA_PC"
        if kind:
            counts[kind] += 1
            per_block[pc // block_size][kind] += 1
            if target is not None and 0 <= target < len(rom): branch_targets[target] += 1
    return {
        "basis": "HEURISTIC_SH2_OPCODE_PATTERN_CENSUS_ONLY; aligned halfwords across code and data; not CPU proof",
        "active_scan_start": start,
        "active_scan_end_exclusive": len(rom),
        "scanned_halfwords": max(0, (len(rom) - start) // 2),
        "counts": dict(counts),
        "valid_branch_target_references": sum(branch_targets.values()),
        "unique_in_image_branch_targets": len(branch_targets),
        "literal_pool_reference_classes": dict(literal_classes),
        "per_64k_block": [
            {"start": block * block_size, "end_exclusive": min(len(rom), (block + 1) * block_size),
             "pattern_count": sum(c.values()), "counts": dict(c)}
            for block, c in sorted(per_block.items())
        ],
    }


def repeated_word_fill_runs(rom: bytes, minimum_words: int = 16) -> list[dict]:
    """Find long aligned runs of the decoded Consult fill word 0x40799E25.

    The output is an observed repeated-word run, not a claim that it means erased
    flash. The DAT's own encoding/decryption format is not identified from this
    pattern alone.
    """
    marker = bytes.fromhex("40799E25")
    runs = []
    p = 0
    while p + 4 <= len(rom):
        if rom[p:p+4] != marker:
            p += 4
            continue
        start = p
        while p + 4 <= len(rom) and rom[p:p+4] == marker:
            p += 4
        words = (p - start) // 4
        if words >= minimum_words:
            runs.append({"start": start, "end_exclusive": p, "length_bytes": p-start,
                         "word_count": words, "word_hex": "0x40799E25",
                         "interpretation": "REPEATED_DECODED_WORD; ERASED_FLASH_SEMANTICS_UNPROVEN"})
    return runs


def _inside_ranges(address: int, ranges: list[dict]) -> bool:
    return any(row["start"] <= address < row["end_exclusive"] for row in ranges)


def backend_cfg_probe(label: str, rom: bytes, max_candidates: int = 32) -> dict:
    """Run the canonical bounded SH-2 decoder/CFG on high-priority call-target candidates.

    Candidates are selected by in-image direct-BSR target recurrence after masking
    long 0x40799E25 runs. They are candidate entries only: without vectors/boot/FID,
    CFG reachability does not establish the firmware's true reset path or function role.
    """
    fill_runs = repeated_word_fill_runs(rom)
    first = next((i for i, value in enumerate(rom) if value != 0xFF), len(rom))
    bsr_targets: dict[int, list[int]] = defaultdict(list)
    opcode_counts = Counter()
    support_by_block: dict[int, Counter] = defaultdict(Counter)
    scanned = 0
    for pc in range(first + (first & 1), len(rom) - 1, 2):
        if _inside_ranges(pc, fill_runs):
            continue
        word = int.from_bytes(rom[pc:pc+2], "big")
        support = instruction_support(word)
        opcode_counts[support["status"]] += 1
        support_by_block[pc // 0x10000][support["status"]] += 1
        scanned += 1
        if is_bsr(word):
            target = branch_target(pc, word)
            if target is not None and 0 <= target + 2 <= len(rom) and target % 2 == 0 and not _inside_ranges(target, fill_runs):
                bsr_targets[target].append(pc)

    ranked = sorted(bsr_targets.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    selected = ranked[:max_candidates]
    # Explicit anchors are included as separate experiments, not as asserted entries.
    explicit = [
        (first if first % 2 == 0 else first + 1, "first_non_ff_application_offset"),
        (0x14694, "BB13D_9AH3E_common_suffix_start_candidate"),
        (0x20000, "post_repeated_fill_transition_candidate"),
    ]
    seeds: list[tuple[int, str, list[int]]] = []
    seen = set()
    for address, callers in selected:
        if address not in seen:
            seeds.append((address, "recurrent_direct_BSR_target", callers[:8]))
            seen.add(address)
    for address, reason in explicit:
        if 0 <= address + 2 <= len(rom) and address % 2 == 0 and not _inside_ranges(address, fill_runs) and address not in seen:
            seeds.append((address, reason, []))
            seen.add(address)

    candidate_results = []
    for address, reason, callers in seeds:
        try:
            cfg = build_bounded_cfg(
                rom, address, max_blocks=12, max_instructions_per_block=32,
                default_evidence_ref=f"ev:{label}:candidate-{address:05X}",
                continue_after_unknown_callee=True,
            )
            blocks = cfg.get("blocks", [])
            insns = [insn for block in blocks for insn in block.get("instructions", [])]
            edges = cfg.get("edges", [])
            calls = cfg.get("call_site_states", [])
            mem_events = [
                event for call in calls for event in call.get("memory_events", [])
            ]
            effective = sorted({
                event.get("effective_data_ea") for event in mem_events
                if isinstance(event.get("effective_data_ea"), int)
            })
            literal_values = [
                row.get("value") for row in cfg.get("pool_events", [])
                if row.get("status") == "resolved" and isinstance(row.get("value"), int)
            ]
            candidate_results.append({
                "entry_pc": address,
                "entry_pc_hex": hex_addr(address),
                "entry_candidate_basis": reason,
                "direct_BSR_callers_count": len(bsr_targets.get(address, [])),
                "direct_BSR_callers_sample": [hex_addr(x) for x in callers],
                "first_16_words": [rom[p:p+2].hex() for p in range(address, min(address+32, len(rom)), 2)],
                "cfg_block_count": len(blocks),
                "cfg_instruction_count": len(insns),
                "cfg_supported_instruction_count": sum(1 for x in insns if x.get("decode_status") == "supported"),
                "cfg_unsupported_instruction_count": sum(1 for x in insns if x.get("decode_status") != "supported"),
                "cfg_call_edge_count": sum(1 for x in edges if x.get("kind") == "call"),
                "cfg_return_edge_count": sum(1 for x in edges if x.get("kind") == "return"),
                "cfg_unresolved_transition_count": len(cfg.get("unknown_transitions", [])),
                "cfg_unsupported_transition_count": len(cfg.get("unsupported_transitions", [])),
                "cfg_boundary_count": len(cfg.get("boundaries", [])),
                "call_site_state_count": len(calls),
                "memory_event_count_on_call_paths": len(mem_events),
                "computed_data_EA_count_on_call_paths": len(effective),
                "computed_data_EA_sample": [hex_addr(x) for x in effective[:24]],
                "resolved_PC_literal_pool_value_count": len(literal_values),
                "PC_literal_values_sample": [hex_addr(x) for x in literal_values[:24]],
                "cfg_exit_kinds": dict(Counter(x.get("exit_kind") for x in blocks)),
                "evidence_class": "CANONICAL_SH2_BOUNDED_CFG_CANDIDATE_ONLY",
                "true_function_entry_proven": False,
                "physical_engine_role_proven": False,
            })
        except Exception as exc:
            candidate_results.append({
                "entry_pc": address, "entry_pc_hex": hex_addr(address),
                "entry_candidate_basis": reason,
                "direct_BSR_callers_count": len(bsr_targets.get(address, [])),
                "error": f"{type(exc).__name__}: {exc}",
                "evidence_class": "CANONICAL_SH2_BOUNDED_CFG_ERROR",
                "true_function_entry_proven": False,
            })

    return {
        "backend": "lib.romtool.processors.sh705x.build_bounded_cfg / instruction_support",
        "analysis_basis": "Direct-BSR recurrence plus explicit exploratory seeds; no reset vector/boot/FID exists in DAT; not a complete disassembly or semantic function map.",
        "decoded_length": len(rom),
        "active_start": first,
        "fill_runs_0x40799E25": fill_runs,
        "nonfill_aligned_halfwords_scanned": scanned,
        "instruction_support_counts": dict(opcode_counts),
        "instruction_support_by_64k_block": [
            {"start": block * 0x10000, "end_exclusive": min(len(rom), (block+1)*0x10000), "counts": dict(c)}
            for block, c in sorted(support_by_block.items())
        ],
        "direct_BSR_target_count": sum(len(x) for x in bsr_targets.values()),
        "unique_in_image_direct_BSR_targets": len(bsr_targets),
        "candidate_cfg_count": len(candidate_results),
        "candidate_cfgs": candidate_results,
    }


def extract_dat_ciphertext_image(raw: bytes) -> tuple[bytes, dict]:
    """Reconstruct addressed 0x8015/0x3482 payload before Feistel inversion."""
    pos = raw.find(b"\x80\x15\xfc", 0, min(len(raw), 0x200))
    if pos < 0:
        raise ValueError("No standard 0x8015/0x3482 Consult marker found")
    records: list[tuple[int, bytes]] = []
    max_end = 0x80000
    frame_count = 0
    while pos + 11 <= len(raw) and raw[pos:pos+2] == b"\x80\x15":
        kwp_len = raw[pos+3]
        frame_len = 4 + kwp_len + 1
        if pos + frame_len > len(raw):
            raise ValueError(f"Truncated Consult frame at 0x{pos:X}")
        frame = raw[pos:pos+frame_len]
        if (sum(frame[:-1]) & 0xFF) != frame[-1]:
            raise ValueError(f"Consult checksum mismatch at 0x{pos:X}")
        if frame[4:6] != b"\x34\x82":
            raise ValueError(f"Unexpected Consult command {frame[4:6].hex()} at 0x{pos:X}")
        addr = int.from_bytes(frame[6:9], "big")
        plen = frame[9]
        if plen % 4 or 10 + plen > frame_len - 1:
            raise ValueError(f"Invalid encrypted payload length {plen} at 0x{pos:X}")
        payload = frame[10:10+plen]
        records.append((addr, payload))
        max_end = max(max_end, addr + plen)
        frame_count += 1
        pos += frame_len
    if not records:
        raise ValueError("No Consult application payload records")
    image = bytearray(b"\xff" * max_end)
    written = bytearray(max_end)
    overlaps = 0
    for address, payload in records:
        end = address + len(payload)
        if any(written[address:end]):
            overlaps += 1
        image[address:end] = payload
        written[address:end] = b"\x01" * len(payload)
    active = [i for i,v in enumerate(written) if v]
    result = bytes(image)
    return result, {
        "frame_count": frame_count,
        "ciphertext_image_bytes": len(result),
        "ciphertext_sha256": sha256(result),
        "first_payload_address": min(active) if active else None,
        "last_payload_end_exclusive": max(active)+1 if active else None,
        "overlapping_payload_writes": overlaps,
        "interpretation": "ADDRESSED_RAW_TRANSFER_PAYLOAD_BEFORE_32BIT_FEISTEL_INVERSE; NOT_A_PLAINTEXT_ROM",
    }


def inspect_kwp_dat(raw: bytes) -> dict:
    """Independently census standard 0x80 0x15 0xFC / 0x34 0x82 DAT frames."""
    pos = raw.find(b"\x80\x15\xfc", 0, min(len(raw), 0x200))
    if pos < 0:
        return {"format": "not_standard_8015", "frame_count": 0, "checksum_failures": None}
    count = 0
    failures = 0
    command_failures = 0
    addresses: list[int] = []
    ends: list[int] = []
    payload_bytes = 0
    last_end = None
    gaps = 0
    overlaps = 0
    while pos + 11 <= len(raw) and raw[pos:pos + 2] == b"\x80\x15":
        kwp_len = raw[pos + 3]
        frame_len = 4 + kwp_len + 1
        if frame_len < 11 or pos + frame_len > len(raw):
            return {
                "format": "standard_8015",
                "frame_count": count,
                "truncated_at": pos,
                "checksum_failures": failures,
                "command_failures": command_failures,
            }
        frame = raw[pos:pos + frame_len]
        if (sum(frame[:-1]) & 0xFF) != frame[-1]:
            failures += 1
        if frame[4:6] != b"\x34\x82":
            command_failures += 1
            plen = frame[9] if len(frame) > 9 else 0
            addr = int.from_bytes(frame[6:9], "big") if len(frame) >= 9 else 0
        else:
            addr = int.from_bytes(frame[6:9], "big")
            plen = frame[9]
            if 10 + plen > frame_len - 1:
                return {
                    "format": "standard_8015",
                    "frame_count": count,
                    "invalid_payload_at": pos,
                    "checksum_failures": failures,
                    "command_failures": command_failures,
                }
            payload_bytes += plen
            addresses.append(addr)
            ends.append(addr + plen)
            if last_end is not None:
                if addr > last_end:
                    gaps += 1
                elif addr < last_end:
                    overlaps += 1
            last_end = addr + plen
        count += 1
        pos += frame_len
    return {
        "format": "standard_8015",
        "frame_count": count,
        "checksum_failures": failures,
        "command_failures": command_failures,
        "payload_bytes": payload_bytes,
        "min_address": min(addresses) if addresses else None,
        "max_end_exclusive": max(ends) if ends else None,
        "address_span_bytes": max(ends) - min(addresses) if addresses else 0,
        "sequential_gaps": gaps,
        "sequential_overlaps": overlaps,
        "trailing_bytes": len(raw) - pos,
    }


def identify_dat_members(archive_path: Path) -> tuple[list[dict], list[str]]:
    """Select every unique DAT payload matching the five requested ROM-code tokens."""
    selected: list[dict] = []
    missing: list[str] = []
    ambiguous: list[str] = []
    archive_dat_members: list[str] = []
    with zipfile.ZipFile(archive_path) as zf:
        names = [n for n in zf.namelist() if not n.endswith("/")]
        archive_dat_members = sorted(n for n in names if Path(n).suffix.lower() == ".dat")
        for code in EXPECTED_CODES:
            candidates = [
                n for n in names
                if code.lower() in Path(n).name.lower()
                and Path(n).suffix.lower() == ".dat"
            ]
            if not candidates:
                missing.append(code)
                continue
            unique: dict[str, str] = {}
            for member in candidates:
                raw = zf.read(member)
                unique.setdefault(sha256(raw), member)
            if len(unique) > 1:
                ambiguous.append(code)
            for digest, member in sorted(unique.items()):
                selected.append({
                    "code": code,
                    "member": member,
                    "raw_sha256": digest,
                    "raw_bytes": len(zf.read(member)),
                })
    return selected, missing, archive_dat_members, ambiguous


def load_catalogue_claims(path: Path) -> dict[str, dict]:
    claims: dict[str, dict] = {}
    if not path.exists():
        return claims
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            if row.get("identifier_namespace") != "UPREV_ROM_CODE":
                continue
            code = (row.get("normalized_identifier") or "").upper()
            if code in EXPECTED_CODES:
                claims[code] = {
                    "model": row.get("model"),
                    "make": row.get("make"),
                    "year": row.get("vehicle_year"),
                    "engine": row.get("engine_code"),
                    "transmission": row.get("transmission"),
                    "catalogue_link_status": row.get("link_status"),
                    "catalogue_confidence": row.get("match_confidence"),
                    "source_path": row.get("source_paths"),
                }
    return claims


def scan_rom(
    label: str,
    origin: str,
    rom: bytes,
    user_identity: dict | None = None,
    *,
    enable_direct_readers: bool = False,
    direct_data_window: tuple[int, int] | None = None,
    direct_data_window_basis: str = "not supplied",
    direct_max_routines: int = 2048,
    source_container_sha256: str | None = None,
    source_container_size_bytes: int | None = None,
    selected_archive_member: str | None = None,
) -> dict:
    fp = rom_fingerprint(rom)
    meta = fp.get("nissan_meta") or parse_nissan_metadata(rom)
    helpers = discover_helpers(rom)
    calls = extract_calls(rom, helpers) if helpers else []
    tables = summarize_tables(rom, calls)
    layout = None
    if helpers:
        try:
            code_start, cal_lo, cal_hi = infer_layout(rom, helpers)
            layout = {
                "code_start": code_start,
                "calibration_low": cal_lo,
                "calibration_high": cal_hi,
                "basis": "SH-2 helper-profile layout inference; heuristic, not MCU proof",
            }
        except Exception as exc:
            layout = {"error": f"{type(exc).__name__}: {exc}", "basis": "helper-profile inference failed"}
    direct_reader_discovery = None
    if enable_direct_readers:
        if not layout or "code_start" not in layout:
            raise RuntimeError(f"{label}: direct-reader scan requires an explicit per-image code start")
        data_low, data_high = direct_data_window or (
            layout["calibration_low"], layout["calibration_high"]
        )
        direct_reader_discovery = discover_direct_rom_reads(
            rom,
            code_start=layout["code_start"],
            data_low=data_low,
            data_high=data_high,
            helper_addresses=helpers.keys(),
            max_function_lookback=0x1000,
            max_routines=direct_max_routines,
            max_blocks_per_routine=DEFAULT_MAX_BLOCKS_PER_ROUTINE,
            max_blocks_per_routine_cap=MAX_BLOCKS_PER_ROUTINE_CAP,
            max_instructions_per_block=DEFAULT_MAX_INSTRUCTIONS_PER_BLOCK,
            continue_after_unknown_callee=True,
            evidence_ref=f"ev:direct-rom-read:{label}:{sha256(rom)}",
            data_window_basis=direct_data_window_basis,
        )
    profiles = build_func_profiles(rom, calls) if calls else {}
    table_rows = []
    for address, table in sorted(tables.items()):
        payload = table.get("payload", b"")
        table_rows.append({
            "address": address,
            "end_exclusive": table.get("end_exclusive"),
            "extent_bytes": table.get("bytes"),
            "helper_kind": table.get("kind"),
            "element_type": table.get("elem_type"),
            "dim1": table.get("dim1"),
            "dim2": table.get("dim2"),
            "payload_sha256": sha256(payload) if payload else None,
            "nontrivial": bool(table.get("nontrivial")),
            "call_pcs": table.get("call_pcs", []),
            "axis1_addresses": table.get("axis1s", []),
            "axis2_addresses": table.get("axis2s", []),
        })
    profile_rows = []
    for start, profile in sorted(profiles.items()):
        profile_rows.append({
            "start": start,
            "end": profile.get("end"),
            "length": profile.get("len"),
            "call_count": len(profile.get("calls", [])),
            "signature": [list(x) for x in profile.get("sig", ())],
            "nontrivial_payload_count": sum(1 for p in profile.get("payloads", []) if p is not None),
            "ram_literal_refs": profile.get("ram_names", []),
        })
    cpu_evidence = {
        "embedded_database_cpu": meta.get("fid_cpu"),
        "embedded_fid": meta.get("fid"),
        "embedded_loader": meta.get("loader"),
        "weak_cpu_string_candidates": fp.get("cpu_tags", []),
        "external_family_leads": EXTERNAL_PROCESSOR_LEADS.get(label.split("#")[0], []),
        "external_identity_qualifications": EXTERNAL_IDENTITY_QUALIFICATIONS.get(label.split("#")[0], []),
        "exact_image_processor_identified": bool(meta.get("fid_cpu")),
        "processor_verdict": (
            "EMBEDDED_DATABASE_CPU" if meta.get("fid_cpu")
            else "UNRESOLVED_NO_EMBEDDED_DATABASE_CPU"
        ),
    }
    bootblock_ff = bool(meta.get("bootblock_ff"))
    non_ff = [i for i, b in enumerate(rom) if b != 0xFF]
    opcode_probe = sh2_opcode_probe(rom)
    backend_probe = backend_cfg_probe(label, rom)
    block_size = 0x1000
    occupied_blocks = []
    for start in range(0, len(rom), block_size):
        chunk = rom[start:start + block_size]
        if chunk and any(b != 0xFF for b in chunk):
            occupied_blocks.append(start)
    memory_layout = {
        "rom_bytes": len(rom),
        "boot_prefix_0x00000_0x081FF_all_ff": bootblock_ff,
        "first_non_ff_offset": non_ff[0] if non_ff else None,
        "last_non_ff_offset": non_ff[-1] if non_ff else None,
        "occupied_4k_block_starts": occupied_blocks,
        "scanner_layout": layout,
        "reset_pc": fp.get("reset_pc"),
        "reset_sp": fp.get("reset_sp"),
        "ivt_unique_handlers": meta.get("ivt_unique"),
        "ramf_pointer_count": meta.get("ramf_ptrs"),
        "extraction_interpretation": ("The application reprogramming transfer begins at 0x08200 and omits the bootloader; embedded DATABASE/FID/CPU metadata is present in the decoded application. The 0x00000-0x081FF FF prefix is an analysis placeholder, not a recovered boot block." if bootblock_ff else "Boot prefix contains non-FF bytes; inspect embedded metadata and reset/vector evidence."),
        "sh2_opcode_probe": opcode_probe,
        "canonical_backend_cfg_probe": backend_probe,
    }
    return {
        "label": label,
        "origin": origin,
        "input_sha256": sha256(rom),
        "user_identity": user_identity or {},
        "fingerprint": fp,
        "processor_evidence": cpu_evidence,
        "memory_layout": memory_layout,
        "scanner": {
            "helper_count": len(helpers),
            "helper_kinds": dict(Counter(getattr(h, "kind", "unknown") for h in helpers.values())),
            "call_count": len(calls),
            "resolved_call_count": sum(1 for c in calls if c.get("table") is not None),
            "unique_table_count": len(tables),
            "function_profile_count": len(profiles),
            "direct_reader_scan_status": "available" if direct_reader_discovery is not None else "not_requested",
            "direct_reader_candidate_count": (
                (direct_reader_discovery or {}).get("coverage", {}).get("direct_rom_read_candidate_count", 0)
            ),
            "direct_reader_observation_count": (
                (direct_reader_discovery or {}).get("coverage", {}).get("direct_rom_read_observation_count", 0)
            ),
            "direct_reader_unresolved_count": (
                (direct_reader_discovery or {}).get("coverage", {}).get("unresolved_base_or_provenance_count", 0)
            ),
        },
        "direct_reader_source": None if direct_reader_discovery is None else {
            "container_sha256": source_container_sha256,
            "container_size_bytes": source_container_size_bytes,
            "selected_archive_member": selected_archive_member,
            "decoded_rom_sha256": sha256(rom),
            "candidate_data_window_basis": direct_data_window_basis,
        },
        "tables": table_rows,
        "function_profiles": profile_rows,
        "_rom": rom,
        "_helpers_raw": helpers,
        "_calls_raw": calls,
        "_tables_raw": tables,
        "_profiles_raw": profiles,
        "_direct_reader_discovery": direct_reader_discovery,
    }


def table_payload_matches(scans: list[dict]) -> list[dict]:
    rows: list[dict] = []
    for i, left in enumerate(scans):
        by_hash: dict[tuple, list[dict]] = defaultdict(list)
        for t in left["_tables_raw"].values():
            p = t.get("payload", b"")
            if p and t.get("nontrivial"):
                key = (t.get("kind"), t.get("dim1"), t.get("dim2"), t.get("elem_type"), sha256(p))
                by_hash[key].append(t)
        for right in scans[i + 1:]:
            right_by_key: dict[tuple, list[dict]] = defaultdict(list)
            for t in right["_tables_raw"].values():
                p = t.get("payload", b"")
                if p and t.get("nontrivial"):
                    key = (t.get("kind"), t.get("dim1"), t.get("dim2"), t.get("elem_type"), sha256(p))
                    right_by_key[key].append(t)
            for key in sorted(set(by_hash) & set(right_by_key), key=str):
                for a in by_hash[key]:
                    for b in right_by_key[key]:
                        rows.append({
                            "rom_a": left["label"],
                            "table_a": a["table"],
                            "rom_b": right["label"],
                            "table_b": b["table"],
                            "helper_kind": key[0],
                            "dim1": key[1],
                            "dim2": key[2],
                            "element_type": key[3],
                            "extent_bytes": a["bytes"],
                            "table_a_axis1": a.get("axis1s", []),
                            "table_a_axis2": a.get("axis2s", []),
                            "table_b_axis1": b.get("axis1s", []),
                            "table_b_axis2": b.get("axis2s", []),
                            "payload_sha256": key[4],
                            "identity_class": "EXACT_PAYLOAD_AND_GEOMETRY_ONLY",
                            "semantic_identity_proven": False,
                        })
    return rows


def extract_listing_function_symbols(repo_root: Path) -> dict:
    """Read IDA-style sub_<address> labels from the pinned annotated EL19A listing."""
    path = repo_root / EL19A_LST_ZIP
    if not path.exists():
        return {"available": False, "reason": "listing_archive_missing", "symbols": {}, "members": []}
    symbols: dict[int, dict] = {}
    members = []
    with zipfile.ZipFile(path) as zf:
        candidates = [n for n in zf.namelist() if not n.endswith("/") and Path(n).suffix.lower() == ".lst"]
        for member in candidates:
            raw = zf.read(member)
            text_data = raw.decode("utf-8", errors="replace")
            members.append({"member": member, "bytes": len(raw), "sha256": sha256(raw)})
            for line_no, line in enumerate(text_data.splitlines(), start=1):
                for match in re.finditer(r"\bsub_([0-9A-Fa-f]{5,8})\b", line):
                    address = int(match.group(1), 16)
                    symbols.setdefault(address, {
                        "address": address,
                        "symbol": f"sub_{address:X}",
                        "listing_member": member,
                        "line_number": line_no,
                        "line_context": line.strip()[:600],
                    })
    return {
        "available": bool(members),
        "archive": EL19A_LST_ZIP,
        "members": members,
        "symbol_count": len(symbols),
        "symbols": {hex_addr(k): v for k, v in sorted(symbols.items())},
        "evidence_class": "IDA_LISTING_SYMBOL_LABEL_ONLY; DOES_NOT_PROVE_FUNCTION_BOUNDARY_OR_SEMANTICS",
    }


def function_profile_match_rows(
    scans: list[dict],
    target_label: str = "EL19A",
    listing_symbols: dict | None = None,
) -> list[dict]:
    by_label = {s["label"]: s for s in scans}
    target = by_label.get(target_label)
    if not target:
        return []
    rows: list[dict] = []
    for candidate in scans:
        if candidate["label"] == target_label:
            continue
        c_profiles = candidate["_profiles_raw"]
        if not c_profiles:
            continue
        for t_start, t_profile in target["_profiles_raw"].items():
            ranked = []
            for c_start, c_profile in c_profiles.items():
                score, detail = score_func_pair(t_profile, c_profile)
                ranked.append((score, c_start, c_profile, detail))
            ranked.sort(key=lambda x: (x[0], x[3]["n_pay"], x[3]["exact_order"]), reverse=True)
            for rank, (score, c_start, c_profile, detail) in enumerate(ranked[:3], start=1):
                target_symbol = (listing_symbols or {}).get("symbols", {}).get(hex_addr(t_start), {})
                target_calls = t_profile.get("calls", [])
                candidate_calls = c_profile.get("calls", [])
                rows.append({
                    "target_rom": target_label,
                    "target_profile_start": t_start,
                    "target_symbol": target_symbol.get("symbol", ""),
                    "target_listing_line": target_symbol.get("line_number", ""),
                    "target_listing_context": target_symbol.get("line_context", ""),
                    "target_profile_end": t_profile.get("end"),
                    "candidate_rom": candidate["label"],
                    "candidate_rank": rank,
                    "candidate_profile_start": c_start,
                    "candidate_profile_end": c_profile.get("end"),
                    "score": score,
                    "exact_call_signature_order": detail["exact_order"],
                    "exact_nontrivial_payload_matches": detail["n_pay"],
                    "shared_calibration_literal_count": detail["cal_ov"],
                    "shared_immediate_count": detail["imm_ov"],
                    "target_call_count": len(t_profile.get("calls", [])),
                    "candidate_call_count": len(c_profile.get("calls", [])),
                    "target_call_signature": [
                        {"kind": c.get("kind"), "dim1": c.get("dim1"), "dim2": c.get("dim2"), "elem_type": c.get("elem_type"),
                         "call_pc": c.get("call_pc"), "table": c.get("table"), "axis1": c.get("axis1"), "axis2": c.get("axis2")}
                        for c in target_calls
                    ],
                    "candidate_call_signature": [
                        {"kind": c.get("kind"), "dim1": c.get("dim1"), "dim2": c.get("dim2"), "elem_type": c.get("elem_type"),
                         "call_pc": c.get("call_pc"), "table": c.get("table"), "axis1": c.get("axis1"), "axis2": c.get("axis2")}
                        for c in candidate_calls
                    ],
                    "target_nontrivial_payload_sha256": [sha256(x) for x in t_profile.get("payloads", []) if x is not None],
                    "candidate_nontrivial_payload_sha256": [sha256(x) for x in c_profile.get("payloads", []) if x is not None],
                    "evidence_class": "STRUCTURAL_PROFILE_CANDIDATE_ONLY",
                    "semantic_function_identity_proven": False,
                })
    return rows


def pairwise_rows(scans: list[dict]) -> tuple[list[dict], list[dict]]:
    summaries: list[dict] = []
    bb_runs: list[dict] = []
    for i, a in enumerate(scans):
        for b in scans[i + 1:]:
            d = same_offset_diff_summary(a["_rom"], b["_rom"])
            la = a["memory_layout"].get("scanner_layout") or {}
            lb = b["memory_layout"].get("scanner_layout") or {}
            code_a, code_b = la.get("code_start"), lb.get("code_start")
            code_comp = None
            if isinstance(code_a, int) and isinstance(code_b, int):
                start = max(code_a, code_b)
                end = min(len(a["_rom"]), len(b["_rom"]))
                if start < end:
                    x, y = a["_rom"][start:end], b["_rom"][start:end]
                    n_diff = sum(v1 != v2 for v1, v2 in zip(x, y))
                    code_comp = {
                        "start": start,
                        "end_exclusive": end,
                        "compared_bytes": len(x),
                        "different_bytes": n_diff,
                        "agreement_percent": round((len(x) - n_diff) * 100.0 / len(x), 6),
                        "basis": "max of two inferred code starts; heuristic extent",
                    }
            active_start_a = a["memory_layout"].get("first_non_ff_offset")
            active_start_b = b["memory_layout"].get("first_non_ff_offset")
            active_start = max(active_start_a if isinstance(active_start_a, int) else 0,
                               active_start_b if isinstance(active_start_b, int) else 0)
            active_end = min(len(a["_rom"]), len(b["_rom"]))
            active_a, active_b = a["_rom"][active_start:active_end], b["_rom"][active_start:active_end]
            active_diff = sum(x != y for x, y in zip(active_a, active_b))
            active_common = len(active_a)
            summaries.append({
                "rom_a": a["label"],
                "rom_b": b["label"],
                "len_a": d["len_a"],
                "len_b": d["len_b"],
                "common_length": d["common_length"],
                "length_delta": d["length_delta"],
                "different_bytes_same_offset": d["different_bytes_same_offset"],
                "identical_bytes_same_offset": d["identical_bytes_same_offset"],
                "agreement_percent_common_range": d["agreement_percent_common_range"],
                "active_range_start": active_start,
                "active_range_end_exclusive": active_end,
                "active_range_length": active_common,
                "active_range_different_bytes": active_diff,
                "active_range_agreement_percent": round((active_common - active_diff) * 100.0 / active_common, 6) if active_common else None,
                "diff_run_count": d["diff_run_count"],
                "first_difference": d["first_difference"],
                "last_difference_end_exclusive": d["last_difference_end_exclusive"],
                "same_offset_common_suffix_start": d["same_offset_common_suffix_start"],
                "same_offset_common_suffix_bytes": d["same_offset_common_suffix_bytes"],
                "inferred_code_region_comparison": code_comp,
            })
            if {a["label"].split("#")[0], b["label"].split("#")[0]} == {"BB13D", "9AH3E"}:
                for run_index, run in enumerate(d["runs"], start=1):
                    bb_runs.append({
                        "rom_a": a["label"],
                        "rom_b": b["label"],
                        "run_index": run_index,
                        "start": run["start"],
                        "start_hex": hex_addr(run["start"]),
                        "end_exclusive": run["end_exclusive"],
                        "end_exclusive_hex": hex_addr(run["end_exclusive"]),
                        "length": run["length"],
                    })
    return summaries, bb_runs


def extract_rr_xml_leads(repo_root: Path) -> list[dict]:
    """Extract code-specific RomRaider XML plus any explicitly inherited base XML."""
    import xml.etree.ElementTree as ET

    out: list[dict] = []

    def parse_table_nodes(root: Any) -> list[dict]:
        tables = []
        for node in root.findall(".//table"):
            address = node.attrib.get("storageaddress", "")
            tables.append({
                "address": address,
                "has_storageaddress": bool(address),
                "raw_attributes": dict(node.attrib),
                "name": node.attrib.get("name", ""),
                "category": node.attrib.get("category", ""),
                "type": node.attrib.get("type", ""),
                "storage_type": node.attrib.get("storagetype", ""),
                "size_x": node.attrib.get("sizex", ""),
                "size_y": node.attrib.get("sizey", ""),
                "scaling": node.attrib.get("scaling", ""),
                "unit": node.attrib.get("units", ""),
                "axis_children": [
                    {
                        "type": child.attrib.get("type", ""),
                        "address": child.attrib.get("storageaddress", ""),
                        "name": child.attrib.get("name", ""),
                    }
                    for child in node.findall("./table")
                ],
            })
        return tables

    for archive_rel in DEFINITION_ARCHIVES:
        archive_path = repo_root / archive_rel
        if not archive_path.exists():
            continue
        try:
            with zipfile.ZipFile(archive_path) as zf:
                members = zf.namelist()
                candidates = [
                    n for n in members
                    if not n.endswith("/")
                    and Path(n).suffix.lower() == ".xml"
                    and any(code.lower() in Path(n).stem.lower() for code in EXPECTED_CODES)
                ]
                for member in candidates:
                    raw = zf.read(member)
                    try:
                        root = ET.fromstring(raw)
                    except ET.ParseError:
                        continue
                    stem = Path(member).stem.lower()
                    code = next((code for code in EXPECTED_CODES if code.lower() in stem), "UNKNOWN")
                    tables = parse_table_nodes(root)
                    base_reference = root.attrib.get("base", "")
                    base_candidates = sorted(
                        n for n in members
                        if not n.endswith("/")
                        and Path(n).stem.lower() == str(base_reference).lower()
                        and Path(n).suffix.lower() in (".xml", ".a2l", ".xdf")
                    ) if base_reference else []
                    base_metadata = []
                    for base_member in base_candidates:
                        base_raw = zf.read(base_member)
                        try:
                            base_root = ET.fromstring(base_raw)
                        except ET.ParseError:
                            base_metadata.append({
                                "member": base_member,
                                "sha256": sha256(base_raw),
                                "parse_error": "XML parse failed",
                                "table_count": None,
                                "tables": [],
                            })
                            continue
                        base_tables = parse_table_nodes(base_root)
                        base_metadata.append({
                            "member": base_member,
                            "sha256": sha256(base_raw),
                            "byte_length": len(base_raw),
                            "root_tag": base_root.tag,
                            "root_attributes": dict(base_root.attrib),
                            "root_child_tags": [child.tag for child in list(base_root)],
                            "element_tag_counts": dict(Counter(node.tag for node in base_root.iter())),
                            "table_count": len(base_tables),
                            "storageaddress_table_count": sum(1 for table in base_tables if table.get("has_storageaddress")),
                            "tables": base_tables,
                            "evidence_class": "INHERITED_BASE_XML_METADATA_LEAD_ONLY",
                        })
                    out.append({
                        "rom_code": code,
                        "archive": archive_rel,
                        "member": member,
                        "member_sha256": sha256(raw),
                        "root_attributes": dict(root.attrib),
                        "base_reference": base_reference,
                        "base_reference_candidates": base_candidates,
                        "base_reference_metadata": base_metadata,
                        "table_count": len(tables),
                        "tables": tables,
                        "evidence_class": "DONOR_XML_METADATA_LEAD_ONLY",
                    })
        except (OSError, zipfile.BadZipFile):
            continue
    return out


def write_tsv(path: Path, rows: list[dict], fields: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(rows[0].keys()) if rows else []
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t", lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            cooked = {}
            for k, v in row.items():
                if isinstance(v, (dict, list, tuple)):
                    cooked[k] = json.dumps(v, ensure_ascii=False, sort_keys=True)
                else:
                    cooked[k] = v
            writer.writerow(cooked)


def build_report(inventory: dict, pairwise: list[dict], table_matches: list[dict], function_matches: list[dict]) -> str:
    lines = [
        "# 2012 MR20DE / EL19A cross-generation comparison",
        "",
        f"**Schema:** `{SCHEMA}`  ",
        f"**Generated:** {inventory['generated_utc']}  ",
        f"**DAT archive SHA-256:** `{inventory['dat_archive_sha256']}`",
        "",
        "## Scope and evidence rules",
        "",
        "This report compares BB13D, 9AH3E, the three additional MR20DE DATs, "
        "the pinned EL19A Versa MR18DE target, and the 2006 Qashqai 1TRKH1HN6 donor. "
        "Every image is fingerprinted independently before byte/function comparison.",
        "",
        "Exact byte identity, scanner-discovered lookup-table identity, helper-call "
        "profile similarity, and physical engine-control semantics are separate evidence "
        "layers. No function or calibration meaning is transferred from an exact payload "
        "or structural score alone. Missing bootblock/FID/CPU data is recorded as unresolved, "
        "not filled from vehicle model assumptions.",
        "",
        "The project owner supplied a first-hand forum operating report that a Versa MR18 "
        "ECU starts and runs an MR20 engine and reportedly adapts the modest displacement/"
        "compression difference during roughly one or two days of driving. This is retained "
        "as user-supplied field context; it is not a binary-derived or OEM-documentation claim.",
        "",
        "## Per-image identity and memory layout",
        "",
        "| Image | Vehicle / engine catalogue lead | Decoded bytes | CPU/FID evidence | Helpers / calls / tables |",
        "|---|---|---:|---|---:|",
    ]
    for item in inventory["images"]:
        ident = item.get("user_identity") or {}
        vehicle = " ".join(str(ident.get(k) or "") for k in ("year", "model", "engine", "transmission")).strip() or "not catalogued"
        p = item["processor_evidence"]
        cpu = p.get("embedded_database_cpu") or "UNRESOLVED"
        fid = p.get("embedded_fid") or "no embedded FID"
        s = item["scanner"]
        lines.append(
            f"| {item['label']} | {vehicle} | {item['fingerprint']['size']:,} | "
            f"{cpu} / {fid} | {s['helper_count']} / {s['call_count']} / {s['unique_table_count']} |"
        )
    lines += [
        "",
        "### External processor-family leads (not per-DAT CPU proof)",
        "",
        "| DAT | External catalogue / file lead | Evidence boundary |",
        "|---|---|---|",
    ]
    for item in inventory["images"]:
        for lead in item["processor_evidence"].get("external_family_leads", []):
            lines.append(
                f"| {item['label']} | [{lead['source_title']}]({lead['url']}) | "
                f"{lead['claim']}; {lead['scope']} |"
            )
    if inventory.get("donor_xml_leads"):
        lines += [
            "",
            "### Matching definition XML metadata (donor leads only)",
            "",
            "| DAT code | Child XML | Base reference | Child tables | Inherited base tables | Inherited storage-addressed |",
            "|---|---|---|---:|---:|---:|",
        ]
        for lead in inventory["donor_xml_leads"]:
            inherited = sum((base.get("table_count") or 0) for base in lead.get("base_reference_metadata", []))
            addressed = sum((base.get("storageaddress_table_count") or 0) for base in lead.get("base_reference_metadata", []))
            lines.append(
                f"| {lead['rom_code']} | {lead['archive']}::{lead['member']} | "
                f"{lead.get('base_reference', '')} | {lead['table_count']} | {inherited} | {addressed} |"
            )
        lines += [
            "",
            "The matching child XML's tables are distinguished from those inherited through its base reference. "
            "The XML remains a donor-definition lead until its addresses, types and consumers are checked against the binary.",
        ]
    lines += [
        "",
        "These external records inform which processor-family hypotheses to test. They do not "
        "replace a CPU tag, boot/vector table, or instruction/control-flow proof from the exact DAT.",
        "",
        "A helper-derived code/calibration split is explicitly heuristic. An erased/padded "
        "0x00000–0x081FF prefix is an extraction property, not evidence of a particular MCU. "
        "The five MR20 application DATs contain embedded `DATABASE ... SH705828N` CPU metadata "
        "and FIDs after format-correct decryption. Their application transfers begin at 0x08200 "
        "and omit the bootloader; the 0xFF prefix is an analysis placeholder. Reset-vector/boot "
        "entry identification therefore remains open.",
        "",
        "### Catalogue identity conflict",
        "",
        "The 3HN8A internal index row maps the part-prefix to 2016 Micra_K12 / MR20DE / MT. "
        "Independent 2016 Micra documentation identifies HR16DE, while the K12 generation is "
        "earlier. The ECU code remains a valid archive identifier, but the claimed vehicle/engine "
        "association is explicitly disputed and is not used to classify it as an MR20 donor.",
        "",
        "## Canonical SH-2 decoder / bounded CFG candidate scan",
        "",
        "In addition to the legacy Nissan lookup-helper recognizer, this run uses the repository's "
        "`lib.romtool.processors.sh705x` instruction-support decoder and bounded CFG builder. "
        "Candidate entries are the most recurrent in-image direct-BSR targets after excluding long "
        "runs of the repeated decoded 32-bit word `0x40799E25`, plus explicit exploratory offsets "
        "for the application start, common suffix and post-fill transition. The repeated word is "
        "an observed fill pattern only; its erased-flash meaning is unproven. The DATs carry "
        "application FID/CPU metadata, but not the bootloader/reset-vector region. None of these "
        "exploratory candidates is asserted as the true reset path or a confirmed function entry.",
        "",
        "| Image | Long 0x40799E25 runs | Non-fill halfwords scanned | Direct BSR targets | CFG candidates | Max candidate instructions | Candidates with memory events |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for item in inventory["images"]:
        bp = item["memory_layout"].get("canonical_backend_cfg_probe", {})
        candidates = bp.get("candidate_cfgs", [])
        max_insns = max((x.get("cfg_instruction_count", 0) for x in candidates), default=0)
        with_mem = sum(1 for x in candidates if x.get("memory_event_count_on_call_paths", 0) > 0)
        runs = bp.get("fill_runs_0x40799E25", [])
        lines.append(
            f"| {item['label']} | {len(runs)} | {bp.get('nonfill_aligned_halfwords_scanned', 0):,} | "
            f"{bp.get('direct_BSR_target_count', 0):,} / {bp.get('unique_in_image_direct_BSR_targets', 0):,} | "
            f"{len(candidates)} | {max_insns} | {with_mem} |"
        )
    lines += [
        "",
        "Every CFG row is labelled `CANONICAL_SH2_BOUNDED_CFG_CANDIDATE_ONLY`. The CFG builder models "
        "supported instruction families, delay slots, direct calls, PC-relative literal pools and "
        "bounded register/data-memory effects. Unsupported opcodes, unresolved indirect transfers, "
        "and back-edge fixpoints remain explicit boundaries. A candidate that decodes several instructions "
        "is still not a named engine function; semantic identity requires a validated code region, "
        "caller/callee context, state/dataflow and peripheral/actuator sinks.",
        "",
        "The repeated `0x40799E25` runs and their boundaries are independently recorded per image. "
        "They are useful extraction/layout markers but are not treated as erased flash or a CPU signature.",
        "",
        "## BB13D ↔ 9AH3E byte comparison",
        "",
    ]
    pair = next((p for p in pairwise if {p["rom_a"].split("#")[0], p["rom_b"].split("#")[0]} == {"BB13D", "9AH3E"}), None)
    if pair:
        lines += [
            f"- Same-offset agreement including erased prefix: **{pair['agreement_percent_common_range']}%** over {pair['common_length']:,} common bytes.",
            f"- Agreement over active Consult payload only: **{pair['active_range_agreement_percent']}%** over {pair['active_range_length']:,} bytes beginning at {hex_addr(pair['active_range_start'])}.",
            f"- Different same-offset bytes: **{pair['different_bytes_same_offset']:,}** in {pair['diff_run_count']:,} contiguous runs.",
            f"- First differing byte: `{hex_addr(pair['first_difference'])}`; last differing run ends at `{hex_addr(pair['last_difference_end_exclusive'])}`.",
            f"- Identical same-offset suffix begins at `{hex_addr(pair['same_offset_common_suffix_start'])}` and spans {pair['same_offset_common_suffix_bytes']:,} bytes.",
        ]
        if pair["inferred_code_region_comparison"]:
            c = pair["inferred_code_region_comparison"]
            lines.append(
                f"- Inferred-code-zone comparison (heuristic start): `{hex_addr(c['start'])}–{hex_addr(c['end_exclusive'])}`; "
                f"{c['agreement_percent']}% byte agreement. This is not a verified executable boundary."
            )
    else:
        lines.append("- BB13D and 9AH3E could not both be decoded; see the machine-readable inventory and decoder errors.")
    lines += [
        "",
        "The first/last differing offsets and suffix agreement are byte observations only. "
        "They do not by themselves prove a calibration/code boundary, a common entry point, "
        "or that every identical byte belongs to executable code.",
        "",
        "## Structural table and function-profile comparisons",
        "",
        f"- Exact nontrivial payload **and geometry** address-pair correspondences: {len(table_matches)}. "
        "These are limited to recognized helper tables and retain X/Y axis address lists; their semantics are not inherited.",
        f"- EL19A-to-1TRKH1HN6 and the two 14ME6B controls: {len(function_matches)} ranked helper-call profile rows (three candidates per target profile per donor). "
        "The corrected per-file-key decoder exposes each 2012 application as SH705828N and the helper/call/table inventories are now generated from the plaintext image. Inspect the resulting candidate ledger and CFG exports; profile candidates remain structural, never semantic function proof.",
        "- Function scores use lookup-call geometry/order, exact payload matches, literal calibration "
        "values and immediates. They are candidate rankings, not semantic function identifications "
        "or a substitute for CFG/interrupt/vector/peripheral tracing.",
        "",
        "## Six-subsystem EL19A ↔ 2012 MR20 crosswalk",
        "",
        "| Subsystem | EL19A evidence status | What to trace in 2012 pair | 2012 result status |",
        "|---|---|---|---|",
    ]
    for row in inventory["six_function_crosswalk"]:
        lines.append(
            f"| {row['name']} | {row['proof_status']} | {row['2012_search']} | "
            "SH705828N app scanned; candidate CFG/helper/consumer tracing required |"
        )
    lines += [
        "",
        "The five DAT containers were decoded with the Hitachi ECM-CAN per-file-key path. A1 header sum8, 8B part-record sum8, every 80 frame CRC-16/X.25 and sum8, and the file CRC-16/XMODEM are validated. The key is independently recovered from repeated encrypted erased-flash words and disambiguated against the part-number/application header. Each decrypted image exposes its own embedded DATABASE/FID/SH705828N metadata. The bootloader is absent from the application transfer and remains explicitly unrecovered; the 0xFF prefix is not treated as a valid boot block.",
        "",
        "The two 14ME6B controls carry SH705828N / FID 2XHK1Q4DP and agree with each other at 99.999332% (seven differing bytes). Their active-range same-offset agreement with the 4ME6B DAT is only 0.181622%, so they do not validate the DAT payload transform or prove 4ME6B equivalence.",
        "",
        "The six rows are the trace contract. The SH705x helper recognizer found 37–38 helper "
        "signatures in each of the five corrected MR20 images, with 599–651 helper calls and "
        "480–521 table objects. BB13D and 9AH3E each yield 37 helpers, 611 calls and 484 tables. "
        "Function-profile and bounded-CFG exports now include the corrected plaintext 2012 apps; "
        "all profile matches remain structural candidates, not semantic proof.",
        "",
        "## Donor role",
        "",
        "The 2006 Qashqai 1TRKH1HN6 is treated as an independently fingerprinted SH705828N "
        "structural donor. Its previously recorded exact calibration payload overlaps with "
        "EL19A are corroborative conservation evidence only; geometry, query mechanics and "
        "consumer roles must still be checked before semantic use.",
        "",
        "Two additional 1 MiB 14ME6B-labelled Nissan ROM controls are included. Both carry "
        "embedded SH705828N / FID 2XHK1Q4DP metadata and have pinned decoded-image hashes. "
        "They are not assumed byte-identical to the 4ME6B DAT; their same-offset comparisons "
        "are a close MR20-family plaintext/layout cross-check, not proof of exact model or ECU-part equivalence.",
        "",
        "## Generated artifacts",
        "",
        "- `rom_inventory.json`: source identity, decoded hashes, embedded/external processor leads, memory-layout observations, heuristic SH-2 opcode census, scanner outputs and six-subsystem crosswalk.",
        "- `decoded_dat_roms/`: five decoded 1 MiB DAT application images in the workflow artifact only, for independent disassembly; these are not committed to the repository as replacement source ROMs.",
        "- `dat_ciphertext_images/`: addressed DAT transfer payloads before Feistel inversion, retained for independent decoder validation; not plaintext ROMs.",
        "- `six_subsystem_crosswalk.tsv`: the six requested engine-control function groups, EL19A-side evidence, unresolved boundaries and 2012 trace objectives.",
        "- `reference_roms/`: the two hash-pinned 14ME6B SH705828N / FID 2XHK1Q4DP comparison controls.",
        "- `pairwise_diff_summary.tsv`: byte agreement, diff runs and heuristic code-zone comparisons for every image pair.",
        "- `bb13d_9ah3e_diff_runs.tsv`: contiguous same-offset difference spans for the 2012 pair.",
        "- `exact_table_payload_matches.tsv`: cross-image exact payload plus geometry joins.",
        "- `function_profile_matches.tsv`: top-three structural helper-call profile candidates for every EL19A profile against each donor, with exact target sub_<address> labels and detailed call signatures where present.",
        "- `el19a_listing_symbols.json`: listing archive/member hashes and symbol-to-line mapping used by the profile join.",
        "- `canonical_backend_cfg_candidates.tsv`: per-image bounded SH-2 CFG candidate addresses, instruction support, call/return counts, literal-pool data and memory events.",
        "- `donor_xml_leads.json`: matching RomRaider XML metadata for any of the five DAT identifiers found in the checked definition archives.",
        "- `inherited_base_a2l_tables.tsv`: storage-addressed table metadata parsed from any A2L/base XML referenced by a matching ROM-specific XML stub.",
        "",
        "## Reproducibility and stop conditions",
        "",
        "The run validates the modern Hitachi ECM-CAN header, part records, frame CRC-16/X.25 "
        "and sum8 values, file CRC-16/XMODEM, and recovered per-file Feistel key, then fingerprints "
        "and scans all five decrypted applications. The bootloader is not transported by these "
        "application DATs; semantic closure requires function-local CFG/dataflow and peripheral-state tracing.",
        "",
    ]
    return "\n".join(lines)


def run_analysis(repo_root: Path, out_dir: Path, require_five: bool = True) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    dat_archive = repo_root / DAT_ARCHIVE
    if not dat_archive.exists():
        raise FileNotFoundError(f"Required archive is missing: {DAT_ARCHIVE}")
    selected, missing, archive_dat_members, ambiguous = identify_dat_members(dat_archive)
    claims = load_catalogue_claims(repo_root / IDENTIFIER_TSV)

    images: list[dict] = []
    decode_errors: list[dict] = []
    with zipfile.ZipFile(dat_archive) as zf:
        for item in selected:
            raw = zf.read(item["member"])
            frame_stats = inspect_kwp_dat(raw)
            try:
                if raw.startswith(b"\xA1\x15"):
                    decoded, decoder_metadata = load_hitachi_ecm_can_dat(raw)
                else:
                    decoded = load_dat_bytes(raw)
                    decoder_metadata = {
                        "container_format": "LEGACY_CONSULT_DAT",
                        "decode_method": "legacy loader path",
                        "validation_scope": "legacy format-specific validation; see loader implementation",
                    }
            except Exception as exc:
                decode_errors.append({
                    "code": item["code"],
                    "member": item["member"],
                    "error": f"{type(exc).__name__}: {exc}",
                    "frame_stats": frame_stats,
                })
                continue
            label = item["code"] if sum(1 for x in selected if x["code"] == item["code"]) == 1 else f"{item['code']}#{item['raw_sha256'][:8]}"
            scan = scan_rom(
                label,
                item["member"],
                decoded,
                claims.get(item["code"], {}),
            )
            ciphertext_image, ciphertext_stats = extract_dat_ciphertext_image(raw)
            scan["dat_container"] = {
                "archive": DAT_ARCHIVE,
                "decode_method": (
                    "Hitachi ECM-CAN A1/15 header + 8B/15 part records + 80/15 FC 88 34 82 "
                    "application frames; per-file 32-bit two-round Feistel key recovered from "
                    "the encrypted erased-flash tail"
                    if decoder_metadata.get("container_format") == "HITACHI_ECM_CAN_A1_15"
                    else decoder_metadata.get("decode_method", "format-specific loader")
                ),
                "decode_validation": (
                    "A1 header sum8, every 8B part-record sum8, every frame CRC-16/X.25 and sum8, "
                    "file CRC-16/XMODEM, unique per-file key recovery and decrypted DATABASE/SH705x "
                    "metadata sanity checks all passed"
                    if decoder_metadata.get("container_format") == "HITACHI_ECM_CAN_A1_15"
                    else decoder_metadata.get("validation_scope", "format-specific loader validation")
                ),
                "decoder_metadata": decoder_metadata,
                "ciphertext_image_sha256": ciphertext_stats["ciphertext_sha256"],
                "ciphertext_image_bytes": ciphertext_stats["ciphertext_image_bytes"],
                "ciphertext_first_payload_address": ciphertext_stats["first_payload_address"],
                "ciphertext_last_payload_end_exclusive": ciphertext_stats["last_payload_end_exclusive"],
                "ciphertext_overlapping_payload_writes": ciphertext_stats["overlapping_payload_writes"],
                "member": item["member"],
                "raw_bytes": len(raw),
                "raw_sha256": sha256(raw),
                "frame_stats": frame_stats,
                "decoded_bytes": len(decoded),
                "decoded_sha256": sha256(decoded),
            }
            scan["_ciphertext_image"] = ciphertext_image
            images.append(scan)

    el_rom = load_any_rom(repo_root / EL19A_PATH)
    if sha256(el_rom) != "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a":
        raise RuntimeError("Pinned EL19A SHA-256 mismatch; stop rather than compare a different target.")
    images.append(scan_rom(
        "EL19A",
        EL19A_PATH,
        el_rom,
        {"year": "2008", "model": "Versa", "engine": "MR18DE", "transmission": "MT", "identity_basis": "pinned FID/hash"},
        enable_direct_readers=True,
        direct_data_window=(0x04000, 0x20000),
        direct_data_window_basis=(
            "Same explicit numeric candidate window used by the pinned EL19A direct-reader "
            "regeneration (0x04000..0x1FFFF; end-exclusive 0x20000); candidate search bound "
            "only, with no ROM-EA/file-offset translation claim"
        ),
        direct_max_routines=4096,
    ))

    qashqai_path = repo_root / QASHQAI_PATH
    if not qashqai_path.exists():
        raise FileNotFoundError(f"Required 1TRKH1HN6 donor is missing: {QASHQAI_PATH}")
    qashqai_container = qashqai_path.read_bytes()
    qashqai_container_sha256 = sha256(qashqai_container)
    qashqai_selected_member = None
    with zipfile.ZipFile(qashqai_path) as qzf:
        q_members = [info for info in qzf.infolist() if not info.is_dir()]
        q_bins = [info for info in q_members if info.filename.lower().endswith(".bin")]
        q_selected = max(q_bins or q_members, key=lambda info: info.file_size) if q_members else None
        qashqai_selected_member = q_selected.filename if q_selected else None
    qashqai_rom = load_any_rom(qashqai_path)
    # Qashqai-specific conservative window: 0x08200 is the observed calibration
    # header start; 0x20000 is the helper-profile code split used only as an upper
    # candidate bound. Stage 3 will replace this broad bound with a per-ROM map.
    qashqai_scan = scan_rom(
        "1TRKH1HN6",
        QASHQAI_PATH,
        qashqai_rom,
        {"year": "2006", "model": "Qashqai J10", "engine": "MR20DE", "identity_basis": "embedded FID/CPU metadata"},
        enable_direct_readers=True,
        direct_data_window=(0x08200, 0x19260),
        direct_data_window_basis=(
            "User-supplied independently inspected Qashqai calibration span 0x08200..0x1925F "
            "(end-exclusive 0x19260); consumed as a pilot bound, not independently re-derived "
            "by this scanner run"
        ),
        source_container_sha256=qashqai_container_sha256,
        source_container_size_bytes=len(qashqai_container),
        selected_archive_member=qashqai_selected_member,
    )
    images.append(qashqai_scan)

    for label, relative_path, expected_sha in REFERENCE_ROM_ZIPS:
        reference_path = repo_root / relative_path
        if not reference_path.exists():
            raise FileNotFoundError(f"Required SH705828N reference ROM is missing: {relative_path}")
        reference_rom = load_any_rom(reference_path)
        if sha256(reference_rom) != expected_sha:
            raise RuntimeError(f"Reference ROM hash mismatch for {relative_path}; stop rather than compare a changed input.")
        images.append(scan_rom(
            label, relative_path, reference_rom,
            {"model": "14ME6B-labelled Nissan ROM reference", "identity_basis": "archive inventory filename + embedded FID/CPU; vehicle mapping intentionally not inferred"},
        ))

    decoded_dir = out_dir / "decoded_dat_roms"
    decoded_dir.mkdir(parents=True, exist_ok=True)
    ciphertext_dir = out_dir / "dat_ciphertext_images"
    ciphertext_dir.mkdir(parents=True, exist_ok=True)
    for item in images:
        if item.get("dat_container"):
            (decoded_dir / f"{item['label']}.bin").write_bytes(item["_rom"])
            (ciphertext_dir / f"{item['label']}.cipher.bin").write_bytes(item["_ciphertext_image"])
        elif item["label"].startswith("14ME6B_"):
            reference_dir = out_dir / "reference_roms"
            reference_dir.mkdir(parents=True, exist_ok=True)
            (reference_dir / f"{item['label']}.bin").write_bytes(item["_rom"])

    # Stage-2 Qashqai pilot acceptance: this is a bounded discovery run, not
    # a whole-image coverage claim. Every denominator and omitted budget stays visible.
    q_direct_coverage = qashqai_scan.get("_direct_reader_discovery", {}).get("coverage") or {}
    q_direct_observations = qashqai_scan.get("_direct_reader_discovery", {}).get("observations") or []
    qashqai_decoded_sha256 = qashqai_scan.get("input_sha256")
    if qashqai_scan.get("processor_evidence", {}).get("embedded_fid") != "1TRKH1HN6":
        raise RuntimeError("Qashqai direct-reader pilot stopped: embedded FID is not 1TRKH1HN6")
    if qashqai_scan.get("processor_evidence", {}).get("embedded_database_cpu") != "SH705828N":
        raise RuntimeError("Qashqai direct-reader pilot stopped: embedded processor is not SH705828N")
    if q_direct_coverage.get("direct_rom_read_observation_count", 0) <= 0:
        raise RuntimeError("Qashqai direct-reader pilot produced no resolved direct-ROM observations")
    if q_direct_coverage.get("direct_rom_read_candidate_count", 0) <= 0:
        raise RuntimeError("Qashqai direct-reader pilot produced no grouped direct-ROM candidates")
    if not any(
        row.get("discovery_class") == "DIRECT_INDEXED_READ"
        and isinstance(row.get("object_base"), int)
        for row in q_direct_observations
    ):
        raise RuntimeError("Qashqai direct-reader pilot lacks a resolved indexed ROM-pointer read")
    if q_direct_coverage.get("routine_omitted_by_budget", 0) != 0:
        raise RuntimeError("Qashqai direct-reader routine budget omitted candidates; increase budget before acceptance")
    if q_direct_coverage.get("non_rom_memory_event_count") is None:
        raise RuntimeError("Qashqai direct-reader coverage lacks separate non-ROM memory accounting")
    if qashqai_decoded_sha256 != qashqai_scan.get("_direct_reader_discovery", {}).get("decoded_rom_sha256"):
        raise RuntimeError("Qashqai direct-reader decoded ROM identity mismatch")

    # The fresh EL19A direct-reader census is authorized by the current WO90311
    # regeneration. Keep it separate from the closed WO70090 audited evidence below.
    audit_root = repo_root / "EVIDENCE/EL19A_DIRECT_INDEX_STRUCTURES"
    el19a_audited_direct = load_direct_reader_audit(
        audit_root / "direct_index_object_register_v1.tsv",
        audit_root / "direct_index_access_paths_v1.tsv",
        expected_object_blob_sha1="1b14867232f4479c3318b7f923ed117eed1513de",
        expected_paths_blob_sha1="b1ccf6e2cb6b2f2fe0ac746bae00678474777cd8",
        expected_target_decoded_rom_sha256="bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a",
    )

    el19a_scan = next(row for row in images if row["label"] == "EL19A")
    el19a_direct = el19a_scan.get("_direct_reader_discovery") or {}
    if not el19a_direct.get("candidates"):
        raise RuntimeError("EL19A direct-reader census produced no grouped candidates")
    if el19a_direct.get("decoded_rom_sha256") != sha256(el_rom):
        raise RuntimeError("EL19A direct-reader decoded ROM identity mismatch")
    if el19a_direct.get("coverage", {}).get("routine_omitted_by_budget", 0) != 0:
        raise RuntimeError("EL19A direct-reader routine budget omitted candidates")

    unified_catalogues = {}
    for image_label in ("EL19A", "1TRKH1HN6"):
        image = next(row for row in images if row["label"] == image_label)
        source_path = Path(image["origin"])
        if not source_path.is_absolute():
            source_path = repo_root / source_path
        helper_scan_document = build_scan_export(
            str(source_path),
            image["_rom"],
            image["_helpers_raw"],
            image["_calls_raw"],
        )
        catalogue = to_per_address_catalogue(
            helper_scan_document,
            processor_profile=(
                image["processor_evidence"].get("embedded_database_cpu") or "SH705x_UNRESOLVED"
            ),
            direct_reader_discovery=image.get("_direct_reader_discovery"),
            audited_direct_reader_evidence=(
                el19a_audited_direct if image_label == "EL19A" else None
            ),
        )
        unified_catalogues[image_label] = catalogue
        catalogue_name = (
            "EL19A_unified_address_catalogue.json"
            if image_label == "EL19A"
            else "Qashqai_1TRKH1HN6_unified_address_catalogue.json"
        )
        (out_dir / catalogue_name).write_text(
            json.dumps(catalogue, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )

    el19a_direct_catalogue = unified_catalogues["EL19A"]
    if len(el19a_direct_catalogue.get("direct_reader_candidates", [])) != len(el19a_direct.get("candidates", [])):
        raise RuntimeError("EL19A unified catalogue dropped direct-reader candidate rows")
    (out_dir / "EL19A_direct_reader_discovery.json").write_text(
        json.dumps(el19a_direct, indent=2, sort_keys=True) + "\\n", encoding="utf-8"
    )
    el19a_direct_observations = []
    for observation in el19a_direct.get("observations", []):
        event = observation.get("event") or observation.get("source_memory_event") or {}
        el19a_direct_observations.append({
            "observation_id": observation.get("observation_id"),
            "discovery_class": observation.get("discovery_class"),
            "reader_pc": observation.get("reader_pc", event.get("instruction_pc")),
            "function_entry_pc": observation.get("function_entry_pc", event.get("function_entry_pc")),
            "object_base": observation.get("object_base"),
            "effective_ea": observation.get("effective_ea", event.get("effective_data_ea")),
            "width_bytes": observation.get("element_width_bytes", event.get("width_bytes")),
            "addressing_mode": observation.get("addressing_mode", event.get("addressing_mode")),
            "address_expression": observation.get("address_expression", event.get("address_expression")),
            "index_register": observation.get("index_register", event.get("index_register")),
            "index_value": observation.get("index_value", event.get("index_register_value_before_access")),
            "base_register_origin": observation.get("base_register_origin", event.get("base_register_origin_before_access")),
            "path_state_id": observation.get("path_state_id", event.get("path_state_id")),
            "delay_slot_of_pc": observation.get("delay_slot_of_pc", event.get("delay_slot_of_pc")),
            "resolution_status": observation.get("resolution_status"),
            "is_target_proof": False,
        })
    write_tsv(
        out_dir / "EL19A_direct_reader_observations.tsv",
        el19a_direct_observations,
        [
            "observation_id", "discovery_class", "reader_pc", "function_entry_pc",
            "object_base", "effective_ea", "width_bytes", "addressing_mode",
            "address_expression", "index_register", "index_value",
            "base_register_origin", "path_state_id", "delay_slot_of_pc",
            "resolution_status", "is_target_proof",
        ],
    )
    write_tsv(
        out_dir / "EL19A_direct_reader_candidates.tsv",
        el19a_direct.get("candidates") or [],
        [
            "candidate_id", "discovery_class", "object_base", "element_width_bytes",
            "candidate_window", "reader_sites", "observations", "observed_offsets",
            "minimum_observed_span_bytes", "extent_bytes", "dimensions", "extent_status",
            "physical_semantics", "is_target_proof",
        ],
    )

    qashqai_direct = qashqai_scan.get("_direct_reader_discovery") or {}
    (out_dir / "Qashqai_1TRKH1HN6_direct_reader_discovery.json").write_text(
        json.dumps(qashqai_direct, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    direct_observations = []
    for observation in qashqai_direct.get("observations", []):
        event = observation.get("event") or observation.get("source_memory_event") or {}
        direct_observations.append({
            "observation_id": observation.get("observation_id"),
            "discovery_class": observation.get("discovery_class"),
            "reader_pc": observation.get("reader_pc", event.get("instruction_pc")),
            "function_entry_pc": observation.get("function_entry_pc", event.get("function_entry_pc")),
            "object_base": observation.get("object_base"),
            "effective_ea": observation.get("effective_ea", event.get("effective_data_ea")),
            "width_bytes": observation.get("element_width_bytes", event.get("width_bytes")),
            "addressing_mode": observation.get("addressing_mode", event.get("addressing_mode")),
            "address_expression": observation.get("address_expression", event.get("address_expression")),
            "index_register": observation.get("index_register", event.get("index_register")),
            "index_value": observation.get("index_value", event.get("index_register_value_before_access")),
            "base_register_origin": observation.get("base_register_origin", event.get("base_register_origin_before_access")),
            "path_state_id": observation.get("path_state_id", event.get("path_state_id")),
            "delay_slot_of_pc": observation.get("delay_slot_of_pc", event.get("delay_slot_of_pc")),
            "resolution_status": observation.get("resolution_status"),
            "is_target_proof": False,
        })
    write_tsv(
        out_dir / "Qashqai_1TRKH1HN6_direct_reader_observations.tsv",
        direct_observations,
        [
            "observation_id", "discovery_class", "reader_pc", "function_entry_pc",
            "object_base", "effective_ea", "width_bytes", "addressing_mode",
            "address_expression", "index_register", "index_value",
            "base_register_origin", "path_state_id", "delay_slot_of_pc",
            "resolution_status", "is_target_proof",
        ],
    )
    write_tsv(
        out_dir / "Qashqai_1TRKH1HN6_direct_reader_candidates.tsv",
        qashqai_direct.get("candidates") or [],
        [
            "candidate_id", "discovery_class", "object_base", "element_width_bytes",
            "candidate_window", "reader_sites", "observations", "observed_offsets",
            "minimum_observed_span_bytes", "extent_bytes", "dimensions", "extent_status",
            "physical_semantics", "is_target_proof",
        ],
    )
    (out_dir / "EL19A_WO70090_audited_direct_reader_evidence.json").write_text(
        json.dumps(el19a_audited_direct, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    summaries, bb_runs = pairwise_rows(images)
    payload_matches = table_payload_matches(images)
    listing_symbols = extract_listing_function_symbols(repo_root)
    function_matches = function_profile_match_rows(images, listing_symbols=listing_symbols)
    xml_leads = extract_rr_xml_leads(repo_root)
    crosswalk = []
    for row in SUBSYSTEMS:
        crosswalk.append({
            **row,
            "2012_pair": "BB13D + 9AH3E",
            "2012_search": row["2012_search"],
            "2012_result": "SH705828N APPLICATION SCANNED; HELPER/CFG/TABLE OUTPUTS EXPORTED; subsystem-level semantic match remains open until function-local dataflow and peripheral sink are traced",
            "one_trkh1hn6_role": "SH705828N structural donor; not a semantic substitute for the 2012 pair",
            "is_target_proof": False,
        })

    # Strip binary payloads and transient internal maps before serializing.
    public_images = []
    for item in images:
        public_images.append({k: v for k, v in item.items() if not k.startswith("_")})
    inventory = {
        "schema": SCHEMA,
        "generated_utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        "repository": "ihatealladvertising/EL19A-",
        "dat_archive": DAT_ARCHIVE,
        "dat_archive_sha256": sha256(dat_archive.read_bytes()),
        "expected_dat_codes": list(EXPECTED_CODES),
        "missing_dat_codes": missing,
        "ambiguous_dat_codes": ambiguous,
        "archive_dat_members": archive_dat_members,
        "decoded_dat_count": sum(1 for x in public_images if x.get("dat_container")),
        "complete": (not missing and not ambiguous and not decode_errors and
                     {x.get("label").split("#")[0] for x in public_images if x.get("dat_container")} >= set(EXPECTED_CODES)),
        "decode_errors": decode_errors,
        "images": public_images,
        "six_function_crosswalk": crosswalk,
        "donor_xml_leads": xml_leads,
        "direct_reader_programme": {
            "el19a_audited_objects": el19a_audited_direct.get("object_count"),
            "el19a_audited_reader_paths": el19a_audited_direct.get("reader_path_count"),
            "el19a_live_direct_reader_candidate_count": len(el19a_direct.get("candidates", [])),
            "el19a_live_direct_reader_observation_count": len(el19a_direct.get("observations", [])),
            "el19a_live_direct_reader_coverage": (el19a_direct.get("coverage") or {}),
            "qashqai_live_direct_reader_coverage": (qashqai_direct.get("coverage") or {}),
            "separate_unified_catalogues": {
                "EL19A": "EL19A_unified_address_catalogue.json",
                "1TRKH1HN6": "Qashqai_1TRKH1HN6_unified_address_catalogue.json",
            },
            "cross_rom_direct_semantics_promoted": False,
        },
        "el19a_listing_symbols": {k: v for k, v in listing_symbols.items() if k != "symbols"},
        "evidence_rules": {
            "processor_identity": "embedded DATABASE/FID CPU metadata only; weak byte-string tags are never proof",
            "memory_layout": "observed byte ranges plus explicitly heuristic helper-derived layout",
            "table_identity": "exact payload plus geometry only; no automatic semantic transfer",
            "function_identity": "helper-call profile score is candidate ranking only; no semantic transfer",
            "physical_function": "requires function-local CFG, state/dataflow and peripheral/sink evidence",
        },
    }

    (out_dir / "rom_inventory.json").write_text(json.dumps(inventory, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    write_tsv(out_dir / "pairwise_diff_summary.tsv", summaries)
    write_tsv(out_dir / "bb13d_9ah3e_diff_runs.tsv", bb_runs, [
        "rom_a", "rom_b", "run_index", "start", "start_hex", "end_exclusive", "end_exclusive_hex", "length"
    ])
    write_tsv(out_dir / "exact_table_payload_matches.tsv", payload_matches)
    write_tsv(out_dir / "six_subsystem_crosswalk.tsv", crosswalk)
    write_tsv(out_dir / "function_profile_matches.tsv", function_matches)
    (out_dir / "donor_xml_leads.json").write_text(json.dumps(xml_leads, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (out_dir / "el19a_listing_symbols.json").write_text(json.dumps(listing_symbols, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    inherited_base_rows = []
    for lead in xml_leads:
        for base in lead.get("base_reference_metadata", []):
            for table in base.get("tables", []):
                inherited_base_rows.append({
                    "rom_code": lead["rom_code"],
                    "child_archive": lead["archive"],
                    "child_member": lead["member"],
                    "base_member": base["member"],
                    "base_sha256": base["sha256"],
                    **table,
                    "evidence_class": "INHERITED_BASE_XML_METADATA_LEAD_ONLY",
                })
    write_tsv(out_dir / "inherited_base_a2l_tables.tsv", inherited_base_rows)
    backend_candidate_rows = []
    for item in public_images:
        probe = item["memory_layout"].get("canonical_backend_cfg_probe", {})
        for candidate in probe.get("candidate_cfgs", []):
            backend_candidate_rows.append({"rom": item["label"], **candidate})
    write_tsv(out_dir / "canonical_backend_cfg_candidates.tsv", backend_candidate_rows)
    (out_dir / "README.md").write_text(build_report(inventory, summaries, payload_matches, function_matches), encoding="utf-8")
    return {
        "inventory": inventory,
        "pairwise_summary_count": len(summaries),
        "bb13d_9ah3e_diff_run_count": len(bb_runs),
        "exact_table_payload_match_count": len(payload_matches),
        "function_profile_match_count": len(function_matches),
        "donor_xml_lead_count": len(xml_leads),
        "out_dir": str(out_dir),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=ROOT)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--allow-missing-dat", action="store_true", help="Generate partial output if one or more named DAT files are absent.")
    args = parser.parse_args()
    result = run_analysis(args.repo_root.resolve(), args.out_dir.resolve(), require_five=not args.allow_missing_dat)
    inv = result["inventory"]
    print("MR20 / EL19A comparison complete")
    print(f"Decoded DAT images: {result['inventory']['decoded_dat_count']} / {len(EXPECTED_CODES)} expected")
    print(f"Total images scanned: {len(inv['images'])}")
    print(f"Pairwise comparisons: {result['pairwise_summary_count']}")
    print(f"BB13D/9AH3E difference runs: {result['bb13d_9ah3e_diff_run_count']}")
    print(f"Exact table-payload+geometry matches: {result['exact_table_payload_match_count']}")
    print(f"Structural function-profile candidates: {result['function_profile_match_count']}")
    print(f"Donor definition XML leads: {result['donor_xml_lead_count']}")
    print(f"Output: {result['out_dir']}")
    for item in inv["images"]:
        p = item["processor_evidence"]
        print(
            f"{item['label']}: size={item['fingerprint']['size']} "
            f"CPU={p.get('embedded_database_cpu') or 'UNRESOLVED'} "
            f"FID={p.get('embedded_fid') or 'NONE'} "
            f"helpers={item['scanner']['helper_count']} calls={item['scanner']['call_count']} "
            f"tables={item['scanner']['unique_table_count']}"
        )
    if inv["missing_dat_codes"]:
        print("Missing DAT codes: " + ", ".join(inv["missing_dat_codes"]))
    if inv["ambiguous_dat_codes"]:
        print("Ambiguous DAT codes (multiple distinct raw members): " + ", ".join(inv["ambiguous_dat_codes"]))
    if inv["decode_errors"]:
        print("DAT decode errors:")
        for error in inv["decode_errors"]:
            print(f"  {error['member']}: {error['error']}")
    print(f"Complete five-DAT set: {inv['complete']}")
    return 0 if inv["complete"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
