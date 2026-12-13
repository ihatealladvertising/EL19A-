#!/usr/bin/env python3
"""Verify the pinned EM43A RAM-mirror alias scan outputs; no semantic promotion."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

STOCK_SHA = "cabefd4be7cf13cfb8c81753cee830e0713a156d39487e3ab11f2636b885692c"
TUNED_SHA = "a5df3efd5425442362184664be3daeb107d66509bd4b6a3019d0127270b361ca"

EXPECTED_CALLS = {
    0x2CC6C: (0xFFFF66A0, 0x0C0660),
    0x3B732: (0xFFFF66A0, 0x0C0660),
    0x51448: (0xFFFF6260, 0x0C0220),
    0x68940: (0xFFFF62A0, 0x0C0260),
    0x6BE4A: (0xFFFF62A0, 0x0C0260),
    0x6D96C: (0xFFFF62A0, 0x0C0260),
    0x6DA18: (0xFFFF62A0, 0x0C0260),
    0x6DE96: (0xFFFF62A0, 0x0C0260),
    0x6F44E: (0xFFFF62A0, 0x0C0260),
    0x7238A: (0xFFFF62A0, 0x0C0260),
    0x723F0: (0xFFFF62A0, 0x0C0260),
    0x6BF4A: (0xFFFF62A0, 0x0C0260),
    0x6CB8A: (0xFFFF62A0, 0x0C0260),
    0x6CEB2: (0xFFFF62A0, 0x0C0260),
    0x6CF94: (0xFFFF62A0, 0x0C0260),
    0x72684: (0xFFFF62A0, 0x0C0260),
    0x6D99A: (0xFFFF67C0, 0x0C0780),
    0x5F3E2: (0xFFFF64A0, 0x0C0460),
    0x4010C: (0xFFFF67B0, 0x0C0770),
    0x3A42A: (0xFFFF6160, 0x0C0120),
}


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fail(message: str):
    raise SystemExit("EM43A alias verification failed: " + message)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stock-rom", required=True, type=Path)
    parser.add_argument("--tuned-rom", required=True, type=Path)
    parser.add_argument("--alias-map", required=True, type=Path)
    parser.add_argument("--stock-out", required=True, type=Path)
    parser.add_argument("--tuned-out", required=True, type=Path)
    parser.add_argument("--tuned-no-alias-out", required=True, type=Path)
    args = parser.parse_args()

    stock, tuned = args.stock_rom.read_bytes(), args.tuned_rom.read_bytes()
    if digest(args.stock_rom) != STOCK_SHA:
        fail("stock ROM SHA-256 does not match the pinned fixture")
    if digest(args.tuned_rom) != TUNED_SHA:
        fail("tuned ROM SHA-256 does not match the pinned fixture")
    if len(stock) != 0x100000 or len(tuned) != 0x100000:
        fail("expected 1 MiB decoded EM43A payloads")

    alias_map = read_json(args.alias_map)
    if alias_map.get("target_rom_sha256") != TUNED_SHA:
        fail("alias map is not pinned to the tuned decoded image")
    if len(alias_map.get("aliases") or []) != 1:
        fail("expected exactly one explicit RAM mirror page")
    alias = alias_map["aliases"][0]
    if (
        int(alias["source_start"], 16), int(alias["source_end_exclusive"], 16),
        int(alias["backing_start"], 16), int(alias["length"], 16)
    ) != (0xFFFF6040, 0xFFFF6840, 0x0C0000, 0x800):
        fail("mirror page mapping differs from the reviewed range")

    stock_scan = read_json(args.stock_out / "scan_export.json")
    tuned_scan = read_json(args.tuned_out / "scan_export.json")
    tuned_no_alias_scan = read_json(args.tuned_no_alias_out / "scan_export.json")

    # The two no-map target scans must retain the pre-alias structural baseline.
    stock_summary = stock_scan.get("summary") or {}
    no_alias_summary = tuned_no_alias_scan.get("summary") or {}
    if (stock_summary.get("call_count"), stock_summary.get("resolved_call_count"),
        stock_summary.get("unique_resolved_table_bases")) != (374, 359, 290):
        fail("stock no-map baseline changed")
    if (no_alias_summary.get("call_count"), no_alias_summary.get("resolved_call_count"),
        no_alias_summary.get("unique_resolved_table_bases")) != (374, 339, 282):
        fail("tuned no-map baseline changed")
    if "address_alias_resolution" in stock_scan or "address_alias_resolution" in tuned_no_alias_scan:
        fail("a no-map target scan unexpectedly emitted alias-resolution metadata")
    if any("address_aliases" in row for row in stock_scan.get("calls", [])):
        fail("stock no-map calls were modified by alias processing")
    if any("address_aliases" in row for row in tuned_no_alias_scan.get("calls", [])):
        fail("tuned no-map calls were modified by alias processing")

    tuned_summary = tuned_scan.get("summary") or {}
    if (tuned_summary.get("call_count"), tuned_summary.get("resolved_call_count"),
        tuned_summary.get("unique_resolved_table_bases")) != (374, 359, 289):
        fail("alias-aware tuned catalogue did not add exactly seven mirror-backed table bases")
    if len(tuned_scan.get("calls") or []) != 374:
        fail("tuned helper call denominator changed")
    tuned_calls = {int(row["call_pc"]): row for row in tuned_scan.get("calls", [])}

    resolved = []
    for call_pc, (raw_r4, backing_ea) in EXPECTED_CALLS.items():
        row = tuned_calls.get(call_pc)
        if row is None:
            fail("known mirror call 0x{:X} is missing".format(call_pc))
        raw = (row.get("raw_registers") or {}).get("r4") or {}
        alias_row = (row.get("address_aliases") or {}).get("r4") or {}
        if raw.get("value") != raw_r4 or alias_row.get("raw_address") != raw_r4:
            fail("raw R4 not preserved at call PC 0x{:X}".format(call_pc))
        if alias_row.get("status") != "alias_resolved":
            fail("mirror R4 not resolved at call PC 0x{:X}: {}".format(call_pc, alias_row))
        if alias_row.get("resolved_rom_ea") != backing_ea:
            fail("wrong backing ROM EA at call PC 0x{:X}".format(call_pc))
        if alias_row.get("resolved_file_offset") != backing_ea or row.get("table") != backing_ea:
            fail("wrong decoded file offset at call PC 0x{:X}".format(call_pc))
        if (alias_row.get("extent_validation") or {}).get("status") != "passed":
            fail("full table extent not validated at call PC 0x{:X}".format(call_pc))
        if alias_row.get("source_address_space") != "RAM_EA":
            fail("RAM source address-space provenance missing at call PC 0x{:X}".format(call_pc))
        resolved.append(row)

    if len(resolved) != 20:
        fail("expected 20 enumerated mirror-backed R4 calls")
    stats = (tuned_scan.get("address_alias_resolution") or {}).get("stats") or {}
    if (stats.get("resolved_by_register") or {}).get("r4") != 20:
        fail("alias-stage R4 count does not equal 20")

    # Every eligible R4/R5/R6 pointer inside the declared page must be resolved
    # with a complete extent or explicitly rejected; no implicit page extension.
    page_start = int(alias["source_start"], 16)
    page_end = int(alias["source_end_exclusive"], 16)
    backing_start = int(alias["backing_start"], 16)
    file_delta = int(alias.get("rom_ea_to_file_offset_delta", 0))
    checked_page_arguments = 0
    for row in tuned_scan.get("calls", []):
        helper_kind = row.get("helper_kind")
        regs, aliases = row.get("raw_registers") or {}, row.get("address_aliases") or {}
        for register in ("r4", "r5", "r6"):
            eligible = (
                register == "r4"
                or (register == "r5" and helper_kind in ("2D_AXIS", "3D_AXIS"))
                or (register == "r6" and helper_kind == "3D_AXIS")
            )
            if not eligible:
                continue
            raw_value = (regs.get(register) or {}).get("value")
            if not isinstance(raw_value, int) or not (page_start <= raw_value < page_end):
                continue
            evidence = aliases.get(register) or {}
            if evidence.get("status") == "extent_crosses_alias_end_or_oob":
                if (evidence.get("extent_validation") or {}).get("status") != "failed":
                    fail("page-boundary extent rejection is not explained")
            elif evidence.get("status") == "alias_resolved":
                offset = raw_value - page_start
                expected_rom_ea = backing_start + offset
                if evidence.get("resolved_rom_ea") != expected_rom_ea:
                    fail("wrong backing EA for in-page {} at {}".format(register, row.get("call_pc_hex")))
                if evidence.get("resolved_file_offset") != expected_rom_ea + file_delta:
                    fail("wrong decoded file offset for in-page {} at {}".format(register, row.get("call_pc_hex")))
                if (evidence.get("extent_validation") or {}).get("status") != "passed":
                    fail("in-page {} extent did not pass full-range validation".format(register))
            else:
                fail("eligible in-page {} argument was not resolved or extent-rejected".format(register))
            checked_page_arguments += 1
    if checked_page_arguments < 20:
        fail("too few explicit in-page R4/R5/R6 arguments checked")

    # Shared mirror destination must retain both OEM origins, never choose one.
    dual = (tuned_calls[0x68940].get("address_aliases") or {}).get("r4", {})
    matches = dual.get("origin_crosswalk_matches") or []
    if not matches or matches[0].get("origin_oem_rom_ea") != [0x0CA9E, 0x11BC4]:
        fail("dual origin candidates 0x0CA9E and 0x11BC4 were not both preserved")

    # This additional vector is structurally mapped but has no supplied OEM origin claim.
    extra = (tuned_calls[0x4010C].get("address_aliases") or {}).get("r4", {})
    if extra.get("resolved_rom_ea") != 0x0C0770 or extra.get("extent_bytes") != 16:
        fail("0x0EAA0 additional vector was not mapped to the expected 16-byte mirror extent")
    if extra.get("origin_crosswalk_matches") or extra.get("origin_crosswalk_status") != "unverified_origin_not_in_supplied_crosswalk":
        fail("0x0EAA0 was incorrectly promoted into the supplied origin crosswalk")

    # Verify all six supplied OEM-to-mirror crosswalk entries byte-for-byte.
    verified = 0
    for item in alias_map.get("object_crosswalk") or []:
        ram_ea = int(item["ram_ea"], 16)
        mirror_ea = int(item["mirror_rom_ea"], 16)
        extent = int(item["extent_bytes"])
        origins = [int(value, 16) for value in item["origin_oem_rom_ea"]]
        for origin in origins:
            if origin + extent > len(stock) or mirror_ea + extent > len(tuned):
                fail("crosswalk extent outside a decoded image")
            if stock[origin:origin + extent] != tuned[mirror_ea:mirror_ea + extent]:
                fail("stock/tuned bytes differ for OEM origin 0x{:X}".format(origin))
        if ram_ea == 0xFFFF6260 and (extent != 64 or "fragment" not in str(item.get("supplied_status", "")).lower()):
            fail("0x0AA6A fragment qualification was not preserved")
        if ram_ea == 0xFFFF62A0 and len(origins) != 2:
            fail("dual origin crosswalk was collapsed")
        verified += 1
    if verified != 6:
        fail("expected six supplied object crosswalks")

    # Values outside this single declared page must never be reported as alias-resolved.
    outside = {0xFFFF1054, 0xFFFF17B4, 0xFFFF1D1B}
    for row in tuned_scan.get("calls", []):
        regs, alias_regs = row.get("raw_registers") or {}, row.get("address_aliases") or {}
        for register in ("r4", "r5", "r6"):
            value = (regs.get(register) or {}).get("value")
            evidence = alias_regs.get(register) or {}
            if value in outside and (evidence.get("status") == "alias_resolved" or evidence.get("resolved_file_offset") is not None):
                fail("out-of-page pointer 0x{:X} was aliased".format(value))

    # Both reciprocal cross-ROM runs must retain the tuned alias-backed table
    # and classify its payload match against stock as relocation, not tune change.
    for output_dir in (args.stock_out, args.tuned_out):
        profiles = read_json(output_dir / "cross_rom_profiles.json")
        comparison = read_json(output_dir / "cross_rom_comparison.json")
        if len(profiles) != 2:
            fail("expected two ROM profiles in {}".format(output_dir))
        tuned_profile = next((p for p in profiles if p["target"]["decoded_sha256"] == TUNED_SHA), None)
        if tuned_profile is None:
            fail("tuned cross-ROM profile missing")
        if tuned_profile["target"].get("address_alias_map", {}).get("alias_map_id") != "EM43A_RAM_MIRROR_2026-12-01":
            fail("tuned profile did not consume the mirror map")
        if not any(int(t["table"]) == 0x0C0260 for t in tuned_profile.get("tables", [])):
            fail("alias-backed 0x0C0260 table absent from tuned profile")
        if comparison.get("semantic_equivalence_asserted") is not False or comparison.get("is_target_proof") is not False:
            fail("comparison top-level proof flags changed")
        relocated = []
        for pairwise in comparison.get("pairwise_comparisons", []):
            if pairwise.get("semantic_equivalence_asserted") is not False or pairwise.get("is_target_proof") is not False:
                fail("pairwise report asserted semantic proof")
            for pair in pairwise.get("table_pairs", []):
                a, b = int(pair["table_a"]), int(pair["table_b"])
                if (a == 0x0C0260 and b in (0x0CA9E, 0x11BC4)) or (b == 0x0C0260 and a in (0x0CA9E, 0x11BC4)):
                    if str(pair.get("stratum", "")).startswith("exact_table_relocated"):
                        relocated.append(pair)
        if not relocated:
            fail("cross-ROM matcher did not classify the backing payload as an exact relocation")

    print(json.dumps({
        "status": "passed",
        "stock_sha256": STOCK_SHA,
        "tuned_sha256": TUNED_SHA,
        "mirror_r4_calls_resolved": len(resolved),
        "crosswalk_entries_byte_verified": verified,
        "dual_origin_candidates": ["0x0CA9E", "0x11BC4"],
        "additional_unverified_origin": "0x0EAA0 -> 0x0C0770",
        "semantic_equivalence_asserted": False,
        "is_target_proof": False,
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
