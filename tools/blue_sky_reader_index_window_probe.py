#!/usr/bin/env python3
"""Extract the reader-index address window at an alias-mapped base; labels are post-hoc only."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


def _num(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value, 16) if value.lower().startswith("0x") else int(value)
        except ValueError:
            return None
    return None


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _alias_file_offset(alias_map: dict, target_sha: str, ram_ea: int) -> dict:
    if str(alias_map.get("target_rom_sha256") or "").lower() != target_sha.lower():
        raise ValueError("alias map target SHA does not match ROM")
    found = []
    for row in alias_map.get("aliases") or []:
        start, end = _num(row.get("source_start")), _num(row.get("source_end_exclusive"))
        backing, delta = _num(row.get("backing_start")), _num(row.get("rom_ea_to_file_offset_delta"))
        if None in (start, end, backing, delta):
            continue
        if start <= ram_ea < end:
            found.append((row, start, backing, delta))
    if len(found) != 1:
        raise ValueError(f"expected one explicit alias for RAM EA 0x{ram_ea:08X}, found {len(found)}")
    row, start, backing, delta = found[0]
    if row.get("backing_space") != "ROM_EA":
        raise ValueError("alias does not map to ROM_EA")
    rom_ea = backing + ram_ea - start
    return {
        "alias_id": row.get("id"),
        "ram_ea": f"0x{ram_ea:08X}",
        "rom_ea": f"0x{rom_ea:06X}",
        "file_offset": rom_ea + delta,
        "translation_delta": delta,
        "translation_basis": "explicit_rom_ea_to_file_offset_delta",
    }


def _validate_producer_cfg(cfg: dict, target_sha: str) -> dict:
    if str(cfg.get("target_rom_sha256") or "").lower() != target_sha.lower():
        raise ValueError("producer CFG target hash does not match ROM")
    helpers = {int(row["callee_entry_pc"]): row for row in cfg.get("downstream_helper_cfgs") or []}
    if set(helpers) != {0x4CA98, 0x4CB18}:
        raise ValueError("producer CFG does not contain the expected downstream helper pair")
    instructions = cfg.get("wrapper_continuation_after_unknown_call", {}).get("instructions") or []
    words = {_num(row.get("pc")): str(row.get("word_hex") or "").lower() for row in instructions}
    required = {
        0x4CA7A: "0x2008",  # TST R0,R0
        0x4CA7C: "0x8907",  # BT zero result path
        0x4CA84: "0x2f00",  # save sub_4CA98 byte at @R15
        0x4CA86: "0x65f0",  # reload byte from @R15 into R5
        0x4CA88: "0x250b",  # OR R0,R5
        0x4CA8C: "0x605c",  # EXTU.B R5,R0 in BRA delay slot
    }
    if any(words.get(pc) != word for pc, word in required.items()):
        raise ValueError("producer CFG wrapper continuation does not match the pinned return composition")
    if helpers[0x4CA98].get("initial_registers_used") != {"R0": 1}:
        raise ValueError("sub_4CA98 CFG is not conditioned on the nonzero selector path")
    return {
        "producer_cfg_hash": _sha(json.dumps(cfg, sort_keys=True, separators=(",", ":")).encode()),
        "downstream_helpers": ["0x4CA98", "0x4CB18"],
        "wrapper_instruction_checks": {
            f"0x{pc:05X}": word for pc, word in required.items()
        },
        "index_domain_basis": "static CFG/code-path analysis recorded in WO90345 Phase B3",
    }


def build_window_report(
    rom: bytes,
    reader_evidence: dict,
    producer_cfg: dict,
    alias_map: dict,
    selector_codes: list[int],
) -> dict:
    target_sha = _sha(rom)
    if str((reader_evidence.get("target") or {}).get("decoded_rom_sha256") or "").lower() != target_sha:
        raise ValueError("reader evidence target hash does not match ROM")
    if not selector_codes or any(value < 0 or value > 255 for value in selector_codes):
        raise ValueError("selector codes must be a nonempty list of byte values")
    unique_codes = sorted(set(selector_codes))
    cfg_validation = _validate_producer_cfg(producer_cfg, target_sha)
    observation = reader_evidence.get("scanner_observation") or {}
    source = observation.get("source_memory_event") or {}
    if (
        source.get("addressing_mode") != "indexed"
        or source.get("base_register") != "R5"
        or source.get("index_register") != "R0"
        or source.get("width_bytes") != 1
    ):
        raise ValueError("reader evidence is not the pinned R0-indexed byte read")
    ram_base = _num(observation.get("source_ram_base_value"))
    if ram_base is None:
        raise ValueError("reader evidence lacks the source RAM base")
    translated = _alias_file_offset(alias_map, target_sha, ram_base)
    expected_base = _num(observation.get("object_base_file_offset"))
    if expected_base is None or translated["file_offset"] != expected_base:
        raise ValueError("explicit alias does not reproduce the direct-reader backing offset")
    if translated["alias_id"] != observation.get("ram_alias_id"):
        raise ValueError("direct-reader alias identity mismatch")

    window_length = max(unique_codes) + 1
    base = translated["file_offset"]
    end = base + window_length
    if base < 0 or end > len(rom):
        raise ValueError("reader-index window falls outside the decoded ROM")
    raw = rom[base:end]
    bytes_by_index = [
        {"selector_code": code, "value_hex": f"0x{raw[code]:02X}"}
        for code in unique_codes
    ]

    report = {
        "schema": "sh705x-reader-index-window-probe-v1",
        "target_rom_sha256": target_sha,
        "input_contract": {
            "seed_source": "direct-reader scanner observation plus explicit RAM alias",
            "producer_source": "separately rebuilt producer CFG; no expected-placement inputs",
            "known_good_anchor_input": False,
            "uprev_crosswalk_input": False,
            "donor_input": False,
        },
        "producer_cfg_validation": cfg_validation,
        "alias_translation": translated,
        "reader_observation": {
            "reader_pc": observation.get("reader_pc_hex"),
            "reader_instruction": observation.get("instruction_mnemonic"),
            "addressing_mode": "indexed",
            "element_width_bytes": 1,
            "base_ram_ea": f"0x{ram_base:08X}",
            "base_file_offset": f"0x{base:06X}",
        },
        "selector_code_envelope": {
            "values": unique_codes,
            "basis": "literal return-code immediates from bounded static CFG; branch reachability and runtime values are unresolved",
            "maximum_candidate_code": max(unique_codes),
            "minimum_forward_probe_window": window_length,
            "is_proven_runtime_index_domain": False,
            "window_is_complete_object_extent": False,
        },
        "extracted_window": {
            "start": f"0x{base:06X}",
            "end_exclusive": f"0x{end:06X}",
            "byte_length": window_length,
            "bytes_hex": raw.hex(),
            "sha256": _sha(raw),
            "distinct_byte_values": len(set(raw)),
            "byte_values_at_hypothesized_indices": bytes_by_index,
        },
        "search_and_output_policy": {
            "window_source": "reader-derived base only",
            "evaluation_labels_used_during_extraction": False,
            "candidate_count_added": 0,
            "xml_declarations_added": 0,
            "geometry_inferred": False,
            "axes_inferred": False,
            "physical_semantics_inferred": False,
            "rom_modified": False,
        },
        "evaluation_after_extraction": None,
    }
    return report


def evaluate_labels_after_extraction(report: dict, rom: bytes, anchors: dict) -> dict:
    labels = list(anchors.get("anchors") or [])
    base = int(report["alias_translation"]["file_offset"])
    window = bytes.fromhex(report["extracted_window"]["bytes_hex"])
    window_hash = report["extracted_window"]["sha256"]
    rows = []
    for anchor in anchors.get("anchors") or []:
        if anchor.get("anchor_id") not in ("UPREV-SRC-00ECF0", "UPREV-MIRROR-0C0768"):
            continue
        address = _num(anchor.get("address"))
        storage = anchor.get("expected_storage") or {}
        length = _num(storage.get("byte_length"))
        expected = str(storage.get("payload_sha256") or "").lower()
        actual = None
        in_bounds = False
        if address is not None and length and 0 <= address <= len(rom) - length:
            actual = _sha(rom[address:address + length])
            in_bounds = True
        rows.append({
            "anchor_id": anchor.get("anchor_id"),
            "address": anchor.get("address"),
            "address_space": anchor.get("address_space"),
            "expected_length": length,
            "expected_payload_sha256": expected,
            "actual_payload_sha256": actual,
            "payload_match": actual == expected if in_bounds and expected else False,
            "is_scanner_detection": False,
            "is_xml_recovery": False,
        })
    mirror_prefix = window[:4]
    source_window_comparison = None
    source_anchor = next(
        (row for row in labels if row.get("anchor_id") == "UPREV-SRC-00ECF0"),
        None,
    )
    source_address = _num(source_anchor.get("address")) if source_anchor else None
    if source_address is not None and source_address >= 0 and source_address + len(window) <= len(rom):
        source_window = rom[source_address:source_address + len(window)]
        source_window_comparison = {
            "source_anchor_id": source_anchor.get("anchor_id"),
            "source_address": f"0x{source_address:06X}",
            "comparison_length_bytes": len(window),
            "source_window_hex": source_window.hex(),
            "source_window_sha256": _sha(source_window),
            "matches_reader_window_exactly": source_window == window,
            "comparison_is_post_extraction": True,
            "comparison_window_is_object_extent": False,
        }
    return {
        "labels_attached_after_window_extraction": True,
        "anchors_used_as_window_seeds": False,
        "anchor_rows": rows,
        "reader_window_prefix": {
            "address": f"0x{base:06X}",
            "byte_length": len(mirror_prefix),
            "bytes_hex": mirror_prefix.hex(),
            "sha256": _sha(mirror_prefix),
        },
        "interpretation": (
            "This compares the first four bytes at the reader-derived mirror base "
            "against independent OEM/mirror labels after extraction. A prefix match "
            "does not prove the complete reader-index window is the same object."
        ),
        "reader_window_sha256": window_hash,
        "source_window_comparison": source_window_comparison,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rom", required=True, type=Path)
    ap.add_argument("--reader-evidence", required=True, type=Path)
    ap.add_argument("--producer-cfg", required=True, type=Path)
    ap.add_argument("--alias-map", required=True, type=Path)
    ap.add_argument("--expected-sha256", required=True)
    ap.add_argument("--selector-codes", required=True, help="comma-separated candidate return-code values from static CFG evidence")
    ap.add_argument("--evaluation-anchors", type=Path)
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()

    rom = args.rom.read_bytes()
    observed = _sha(rom)
    if observed.lower() != args.expected_sha256.lower():
        raise SystemExit(f"ROM SHA-256 mismatch: expected {args.expected_sha256.lower()}, got {observed}")
    selector_codes = [int(x.strip(), 0) for x in args.selector_codes.split(",") if x.strip()]
    report = build_window_report(
        rom,
        json.loads(args.reader_evidence.read_text(encoding="utf-8")),
        json.loads(args.producer_cfg.read_text(encoding="utf-8")),
        json.loads(args.alias_map.read_text(encoding="utf-8")),
        selector_codes,
    )
    if args.evaluation_anchors:
        report["evaluation_after_extraction"] = evaluate_labels_after_extraction(
            report, rom, json.loads(args.evaluation_anchors.read_text(encoding="utf-8"))
        )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        "Reader-index window probe:",
        report["extracted_window"]["start"],
        report["extracted_window"]["byte_length"],
        "bytes",
        "anchor-labels-post-extraction="
        + str(len((report.get("evaluation_after_extraction") or {}).get("anchor_rows") or [])),
        "candidates-added=0",
        "xml-added=0",
    )


if __name__ == "__main__":
    main()
