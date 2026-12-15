#!/usr/bin/env python3
"""Build native Nissan A2L FUNCTION_LIST anchors without semantic transfer.

This generator is separate from a2l_function_anchors.py. The old v1/v1.1
address-order output remains immutable. v1.2 uses the native
CHARACTERISTIC -> FUNCTION_LIST -> FUNCTION relation; it does not infer
membership from address proximity or import Juke/CF48D/M4R group labels.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Tuple

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from romraider_ref_index import parse_a2l_relational

EXPECTED_V6_A2L_SHA256 = "6c1248fb0acf5e80a77ff470cf8e14cda97260b291a556f330967748a7b30a88"
EXPECTED_V6_ROM_SHA256 = "8cf39f78efc67f6ae162386454c121fcc6be4771fd624150ca7c2b4102679c0a"
EXPECTED_PROCESSOR_FRAGMENT = "SH7058RFCC"


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_tsv(path: str | Path) -> List[dict]:
    with open(path, "r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def clean(value: Any) -> str:
    return str(value or "").strip()


def address_int(value: Any) -> int:
    text = clean(value)
    if not text:
        raise ValueError("empty address")
    return int(text, 0)


def json_text(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def validate_v6_identity(parsed: dict, candidate_rows: List[dict],
                          expected_a2l_sha256: str = EXPECTED_V6_A2L_SHA256,
                          expected_rom_sha256: str = EXPECTED_V6_ROM_SHA256,
                          expected_processor_fragment: str = EXPECTED_PROCESSOR_FRAGMENT) -> dict:
    """Fail closed unless the native A2L and all positive V6 candidate pins agree."""
    a2l_sha = clean(parsed.get("source_sha256")).lower()
    processor = clean(parsed.get("processor_identity"))
    if a2l_sha != expected_a2l_sha256.lower():
        raise ValueError("V6 A2L SHA-256 mismatch: %s" % (a2l_sha or "<missing>"))
    if expected_processor_fragment.casefold() not in processor.casefold():
        raise ValueError("V6 processor identity mismatch: %s" % (processor or "<missing>"))

    v6_rows = [
        row for row in candidate_rows
        if clean(row.get("donor_family")) == "V6"
        and clean(row.get("semantic_disposition")) == "DONOR_HYPOTHESIS_ONLY"
        and clean(row.get("donor_symbol")) not in ("", "NONE")
    ]
    if len(v6_rows) != 48:
        raise ValueError("expected 48 positive typed V6 symbol rows; found %d" % len(v6_rows))
    for row in v6_rows:
        if clean(row.get("donor_source_class")) != "TYPED_DONOR_A2L_HEX":
            raise ValueError("V6 row is not a typed A2L/HEX source: %s" % clean(row.get("row_id")))
        if clean(row.get("donor_a2l_sha256")).lower() != expected_a2l_sha256.lower():
            raise ValueError("V6 row A2L hash mismatch: %s" % clean(row.get("row_id")))
        if clean(row.get("donor_rom_sha256")).lower() != expected_rom_sha256.lower():
            raise ValueError("V6 row paired-ROM hash mismatch: %s" % clean(row.get("row_id")))
    return {
        "a2l_sha256": a2l_sha,
        "paired_rom_sha256": expected_rom_sha256.lower(),
        "processor_identity": processor,
        "v6_positive_symbol_rows": len(v6_rows),
        "pairing_basis": "USER_CONFIRMED_AND_ALL_4614_A2L_EXTENTS_VERIFIED",
    }


def build_native_function_anchors(parsed: dict) -> Tuple[List[dict], List[dict]]:
    """Return function anchors and every FUNCTION_LIST edge without collapsing."""
    functions = parsed.get("functions", {})
    by_function: Dict[str, List[dict]] = defaultdict(list)
    edge_rows: List[dict] = []

    for symbol in parsed.get("symbols", []):
        refs = symbol.get("function_list") or []
        if not isinstance(refs, list):
            raise ValueError("function_list must be a list for %s" % clean(symbol.get("name")))
        symbol_id = clean(symbol.get("symbol_id"))
        symbol_name = clean(symbol.get("name"))
        addr = symbol.get("address")
        if refs and addr is None:
            raise ValueError("FUNCTION_LIST symbol has no parsed address: %s" % symbol_name)
        for position, raw_function_name in enumerate(refs, 1):
            function_name = clean(raw_function_name)
            if not function_name:
                raise ValueError("empty FUNCTION_LIST token on %s" % symbol_name)
            function = functions.get(function_name)
            edge = {
                "function_name": function_name,
                "function_description": clean(function.get("desc")) if function else "",
                "function_declared": function is not None,
                "function_list_position": position,
                "symbol_id": symbol_id,
                "symbol_name": symbol_name,
                "symbol_description": clean(symbol.get("desc")),
                "record_kind": clean(symbol.get("record_kind")),
                "char_type": clean(symbol.get("char_type")),
                "address_hex": clean(symbol.get("address_hex")) or ("0x%05X" % int(addr)),
                "address_int": int(addr),
                "symbol_membership_count": len(refs),
                "record_layout": clean(symbol.get("record_layout")),
                "datatype_hint": clean(symbol.get("datatype_hint")),
                "source_path": clean(symbol.get("source_path") or parsed.get("source_path")),
                "source_sha256": clean(symbol.get("source_sha256") or parsed.get("source_sha256")),
                "evidence_class": "donor_a2l_native_function_list",
                "is_target_proof": False,
            }
            by_function[function_name].append(edge)
            edge_rows.append(edge)

    anchors: List[dict] = []
    all_names = sorted(set(functions) | set(by_function), key=lambda value: value.casefold())
    for function_name in all_names:
        members = by_function.get(function_name, [])
        unique_symbols: Dict[str, dict] = {}
        for edge in members:
            unique_symbols.setdefault(edge["symbol_id"], {
                "symbol_id": edge["symbol_id"],
                "symbol_name": edge["symbol_name"],
                "symbol_description": edge["symbol_description"],
                "record_kind": edge["record_kind"],
                "char_type": edge["char_type"],
                "address_hex": edge["address_hex"],
            })
        addresses = [edge["address_int"] for edge in members]
        function = functions.get(function_name)
        anchors.append({
            "schema": "a2l-native-function-anchor-v1.2",
            "function_name": function_name,
            "function_description": clean(function.get("desc")) if function else "",
            "function_declared": function is not None,
            "membership_edge_count": len(members),
            "unique_symbol_count": len(unique_symbols),
            "unique_address_count": len({edge["address_int"] for edge in members}),
            "characteristic_edge_count": sum(edge["record_kind"] == "CHARACTERISTIC" for edge in members),
            "axis_pts_edge_count": sum(edge["record_kind"] == "AXIS_PTS" for edge in members),
            "address_min": "0x%05X" % min(addresses) if addresses else None,
            "address_max": "0x%05X" % max(addresses) if addresses else None,
            "address_span_bytes": max(addresses) - min(addresses) if addresses else None,
            "member_symbols": sorted(
                unique_symbols.values(),
                key=lambda row: (address_int(row["address_hex"]), row["symbol_name"], row["symbol_id"]),
            ),
            "bracket_policy": "EXACT_MEMBERS_ONLY_NO_ADDRESS_INTERPOLATION",
            "evidence_class": "donor_a2l_native_function_list",
            "is_target_proof": False,
        })

    edge_rows.sort(key=lambda row: (
        row["function_name"].casefold(), row["address_int"], row["symbol_name"],
        row["function_list_position"], row["symbol_id"],
    ))
    return anchors, edge_rows


def build_target_candidate_crosswalk(candidate_rows: List[dict], parsed: dict) -> List[dict]:
    """Collapse to (target_address, donor_symbol), retaining all source records."""
    grouped: Dict[Tuple[str, str], List[dict]] = defaultdict(list)
    for source in candidate_rows:
        donor_symbol = clean(source.get("donor_symbol"))
        if not donor_symbol or donor_symbol == "NONE":
            continue
        target = "0x%05X" % address_int(source.get("target_address"))
        grouped[(target, donor_symbol)].append(source)

    symbol_index: Dict[Tuple[int, str], List[dict]] = defaultdict(list)
    for symbol in parsed.get("symbols", []):
        if symbol.get("address") is not None:
            symbol_index[(int(symbol["address"]), clean(symbol.get("name")))].append(symbol)

    output: List[dict] = []
    ordered = sorted(grouped.items(), key=lambda item: (
        address_int(item[0][0]), item[0][1].casefold(), item[0][1]
    ))
    for ordinal, ((target, donor_symbol), sources) in enumerate(ordered, 1):
        semantic = sorted({clean(row.get("semantic_disposition")) for row in sources})
        v6_sources = [
            row for row in sources
            if clean(row.get("donor_family")) == "V6"
            and clean(row.get("semantic_disposition")) == "DONOR_HYPOTHESIS_ONLY"
        ]
        v6_matches: List[dict] = []
        for source in v6_sources:
            key = (address_int(source.get("donor_address")), donor_symbol)
            v6_matches.extend(symbol_index.get(key, []))
        unique_v6_matches = {clean(row.get("symbol_id")): row for row in v6_matches}
        matches = list(unique_v6_matches.values())

        if not v6_sources:
            link_status = "NO_V6_DONOR_ROW"
        elif len(matches) == 0:
            link_status = "V6_SYMBOL_ADDRESS_NOT_FOUND"
        elif len(matches) > 1:
            link_status = "V6_SYMBOL_ADDRESS_AMBIGUOUS"
        elif not (matches[0].get("function_list") or []):
            link_status = "EXACT_V6_SYMBOL_MATCH_NO_FUNCTION_LIST"
        else:
            link_status = "EXACT_V6_SYMBOL_MATCH_WITH_FUNCTION_LIST"

        function_list = []
        for symbol in matches:
            function_list.extend(clean(name) for name in (symbol.get("function_list") or []))
        function_list = list(dict.fromkeys(function_list))
        families = sorted({clean(row.get("donor_family")) for row in sources if clean(row.get("donor_family"))})
        output.append({
            "candidate_id": "TC-%04d" % ordinal,
            "target_address": target,
            "donor_symbol": donor_symbol,
            "semantic_disposition": semantic[0] if len(semantic) == 1 else "CONFLICTING_SOURCE_DISPOSITION",
            "source_record_count": len(sources),
            "source_row_ids_json": json_text(sorted(clean(row.get("row_id")) for row in sources)),
            "donor_families_json": json_text(families),
            "match_bases_json": json_text(sorted({clean(row.get("match_basis")) for row in sources})),
            "donor_addresses_by_family_json": json_text({
                family: sorted({
                    clean(row.get("donor_address")) for row in sources
                    if clean(row.get("donor_family")) == family and clean(row.get("donor_address"))
                }) for family in families
            }),
            "v6_a2l_match_count": len(matches),
            "v6_function_link_status": link_status,
            "v6_function_list_json": json_text(function_list),
            "v6_function_membership_count": len(function_list),
            "evidence_class": "deduplicated_donor_symbol_candidate",
            "is_target_proof": False,
        })
    return output


def percentile(sorted_values: List[int], fraction: float):
    if not sorted_values:
        return None
    return sorted_values[int((len(sorted_values) - 1) * fraction)]


def summarize_native_relations(parsed: dict, anchors: List[dict], edges: List[dict],
                               target_rows: List[dict], input_hashes: dict,
                               pair_identity: dict) -> dict:
    symbols = parsed.get("symbols", [])
    calibration_symbols = [
        symbol for symbol in symbols
        if clean(symbol.get("record_kind")) in ("CHARACTERISTIC", "AXIS_PTS")
    ]
    characteristic_symbols = [
        symbol for symbol in calibration_symbols
        if clean(symbol.get("record_kind")) == "CHARACTERISTIC"
    ]
    axis_pts_symbols = [
        symbol for symbol in calibration_symbols
        if clean(symbol.get("record_kind")) == "AXIS_PTS"
    ]
    measurement_symbols = [
        symbol for symbol in symbols
        if clean(symbol.get("record_kind")) == "MEASUREMENT"
    ]
    declared_functions = parsed.get("functions", {})
    function_refs = {edge["function_name"] for edge in edges}
    symbol_ref_counts: Dict[str, int] = defaultdict(int)
    by_function: Dict[str, List[int]] = defaultdict(list)
    for edge in edges:
        symbol_ref_counts[edge["symbol_id"]] += 1
        by_function[edge["function_name"]].append(edge["address_int"])
    gaps = []
    for addresses in by_function.values():
        ordered = sorted(addresses)
        gaps.extend(right - left for left, right in zip(ordered, ordered[1:]))
    gaps.sort()

    semantics: Dict[str, int] = defaultdict(int)
    for row in target_rows:
        semantics[row["semantic_disposition"]] += 1
    v6 = [row for row in target_rows if row["v6_a2l_match_count"] > 0]
    v6_with_fl = [row for row in v6 if row["v6_function_membership_count"] > 0]
    return {
        "schema": "a2l-native-function-anchors-summary-v1.2",
        "donor_family": "V6",
        "source_identity": {**pair_identity, "a2l_source_path": clean(parsed.get("source_path"))},
        "input_hashes": input_hashes,
        "native_function_list": {
            "declared_function_count": len(declared_functions),
            "functions_with_membership": len(function_refs),
            "functions_without_membership": len(set(declared_functions) - function_refs),
            "function_list_edge_count": len(edges),
            "symbol_records": len(calibration_symbols),
            "characteristic_records": len(characteristic_symbols),
            "axis_pts_records": len(axis_pts_symbols),
            "measurement_records_excluded": len(measurement_symbols),
            "all_parsed_symbol_records": len(symbols),
            "symbols_with_membership": len(symbol_ref_counts),
            "symbols_with_multiple_memberships": sum(count > 1 for count in symbol_ref_counts.values()),
            "unresolved_function_names": sorted(function_refs - set(declared_functions)),
            "anchor_function_count": sum(anchor["membership_edge_count"] > 0 for anchor in anchors),
            "anchors_including_empty_declarations": len(anchors),
        },
        "address_dispersion_diagnostic": {
            "adjacent_within_function_gap_count": len(gaps),
            "gap_bytes": {
                "min": gaps[0] if gaps else None,
                "p50": percentile(gaps, 0.50),
                "p75": percentile(gaps, 0.75),
                "p90": percentile(gaps, 0.90),
                "p95": percentile(gaps, 0.95),
                "p99": percentile(gaps, 0.99),
                "max": gaps[-1] if gaps else None,
            },
            "interpretation": "descriptive only; no address interpolation or inferred function assignment",
        },
        "target_symbol_candidates": {
            "unique_target_symbol_pairs": len(target_rows),
            "semantic_disposition_counts": dict(sorted(semantics.items())),
            "positive_hypothesis_pairs": semantics.get("DONOR_HYPOTHESIS_ONLY", 0),
            "false_friend_controls": semantics.get("FALSE_FRIEND", 0),
            "v6_exact_symbol_address_matches": len(v6),
            "v6_matches_with_native_function_list": len(v6_with_fl),
            "v6_matches_without_native_function_list": len(v6) - len(v6_with_fl),
            "v6_native_function_membership_edges": sum(row["v6_function_membership_count"] for row in v6),
            "v6_rows_with_ambiguous_or_missing_a2l_match": sum(
                row["v6_function_link_status"] in (
                    "V6_SYMBOL_ADDRESS_NOT_FOUND", "V6_SYMBOL_ADDRESS_AMBIGUOUS"
                ) for row in target_rows
            ),
        },
        "legacy_v1_1_baseline": {
            "anchor_count": 185,
            "bracket_row_count": 2502,
            "donor_target_crosswalk_rows": 108,
            "heldout_name_order_mean": 0.893016,
            "insertion_consistent_mean": 0.750243,
            "name_order_fraction_mean": 0.811092,
            "nearest_group_correct_count": 263,
            "nearest_group_accuracy": 0.105116,
            "crosswalk_source_path": "EVIDENCE/A2L_FUNCTION_ANCHORS/a2l_function_anchors_v1_1_donor_target_crosswalk.tsv",
            "crosswalk_source_sha256": "2aa00473e8602f2ee1d0a47b77dd69f024934e5d6af9c3e3c449695241d2a448",
            "crosswalk_match_basis_counts": {
                "EXACT_PAYLOAD_SAME_GEOMETRY_ROM_ONLY": 26,
                "EXACT_PAYLOAD_SAME_GEOMETRY_SYMBOL": 4,
                "EXACT_PAYLOAD_SAME_GEOMETRY_TYPED_DONOR_V6": 48,
                "EXACT_CONSTANT_PAYLOAD_V6_FALSE_FRIEND": 6,
                "GEOMETRY_ONLY_CONSTANT_FALSE_FRIEND": 24,
            },
            "crosswalk_named_symbol_rows": 82,
            "crosswalk_positive_symbol_rows": 52,
            "crosswalk_false_friend_rows": 30,
            "crosswalk_rom_only_rows": 26,
        },
        "precision_separation": {
            "v1_1_heldout_name_order_mean": 0.893016,
            "v1_1_nearest_group_bracket_accuracy": 0.105116,
            "v1_2_heldout_bracket_precision": None,
            "v1_2_heldout_bracket_status": "NOT_EVALUATED_NO_NEW_ADDRESS_INTERVAL_PREDICTIONS",
            "v1_2_target_linked_function_match_count": 0,
            "v1_2_target_linked_function_precision": None,
            "v1_2_target_linked_function_status": "NOT_ESTABLISHED_NO_UNIQUE_TARGET_DONOR_CODE_CORRESPONDENCE",
            "v1_2_exact_v6_symbol_address_matches": 48,
            "v1_2_v6_matches_with_native_function_list": 45,
            "v1_2_v6_matches_without_native_function_list": 3,
            "interpretation": "Exact V6 donor symbol/address links and donor FUNCTION_LIST memberships are not EL19A-side target/donor function correspondence.",
        },
        "native_anchor_family_scope": {
            "native_a2l_anchor_families": ["V6"],
            "juke_status": "NO_NATIVE_FUNCTION_OR_GROUP_MEMBERSHIP; retained as donor candidates only",
            "cf48d_status": "ROMRAIDER_XML_NOT_A2L; retained as donor candidates only",
            "m4r_kangoo_status": "CROSS_ARCHITECTURE_DONORS; excluded from SH705x native anchors",
        },
        "bracket_policy": {
            "v1_1_nearest_group_accuracy_baseline": 0.105116,
            "v1_2_address_interpolation": "NOT_IMPLEMENTED",
            "disposition": "Retain v1.1 as the only measured low-confidence local address-order prior; it is not a global group-to-symbol predictor. v1.2 uses exact native FUNCTION_LIST membership and emits no new address intervals.",
        },
        "output_hashes": {},
    }


def write_tsv(path: Path, rows: List[dict], headers: List[str]) -> None:
    with open(path, "w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=headers, delimiter="\t",
                                lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def render_report(summary: dict, output_hashes: dict) -> str:
    native = summary["native_function_list"]
    candidates = summary["target_symbol_candidates"]
    gaps = summary["address_dispersion_diagnostic"]["gap_bytes"]
    return f"""# A2L native FUNCTION_LIST anchor reconciliation — v1.2

**Disposition:** exact donor-side structural association evidence; no EL19A semantic transfer.

## Source identity

- V6 A2L SHA-256: {summary['source_identity']['a2l_sha256']}
- Paired V6 ROM SHA-256: {summary['source_identity']['paired_rom_sha256']}
- Processor: {summary['source_identity']['processor_identity']}
- Pairing basis: {summary['source_identity']['pairing_basis']}

## Native FUNCTION_LIST relation

| Measure | Count |
|---|---:|
| Declared FUNCTION blocks | {native['declared_function_count']} |
| Functions with FUNCTION_LIST members | {native['functions_with_membership']} |
| Functions without FUNCTION_LIST members | {native['functions_without_membership']} |
| FUNCTION_LIST edges retained | {native['function_list_edge_count']} |
| CHARACTERISTIC/AXIS_PTS records | {native['symbol_records']} |
| CHARACTERISTIC records | {native['characteristic_records']} |
| AXIS_PTS records | {native['axis_pts_records']} |
| MEASUREMENT records excluded from anchors | {native['measurement_records_excluded']} |
| Records with memberships | {native['symbols_with_membership']} |
| Records with multiple memberships | {native['symbols_with_multiple_memberships']} |
| Unresolved function names | {len(native['unresolved_function_names'])} |

Every FUNCTION_LIST reference is retained as an individual row. Multiple memberships are not collapsed to one function. The JSONL anchor file contains one record per declared or referenced function and a unique-symbol projection; the TSV is the lossless edge-level representation.

## Address dispersion

Within-function adjacent member gaps are descriptive only: count {summary['address_dispersion_diagnostic']['adjacent_within_function_gap_count']}; min {gaps['min']}; p50 {gaps['p50']}; p75 {gaps['p75']}; p90 {gaps['p90']}; p95 {gaps['p95']}; p99 {gaps['p99']}; max {gaps['max']} bytes.

These ranges are not used to infer function membership for unlinked symbols. No min/max interval interpolation is introduced by v1.2.

## Target/symbol crosswalk reconciliation

| Measure | Count |
|---|---:|
| De-duplicated (target_address, donor_symbol) pairs | {candidates['unique_target_symbol_pairs']} |
| Positive donor hypotheses | {candidates['positive_hypothesis_pairs']} |
| Explicit false-friend controls | {candidates['false_friend_controls']} |
| Exact V6 A2L symbol/address matches | {candidates['v6_exact_symbol_address_matches']} |
| V6 matches with native FUNCTION_LIST membership | {candidates['v6_matches_with_native_function_list']} |
| V6 matches without FUNCTION_LIST membership | {candidates['v6_matches_without_native_function_list']} |
| V6 native membership edges for matched symbols | {candidates['v6_native_function_membership_edges']} |

Target-linked V6 rows are joined only by exact donor symbol name and donor ROM address after verifying the pinned V6 A2L hash, paired-ROM hash and processor identity. This is donor-side association context, not target-side proof. Juke, CF48D and cross-architecture M4R/Kangoo rows remain in the 119-pair candidate crosswalk with source-family provenance, but receive no fabricated V6 function membership.

## Legacy v1.1 crosswalk baseline (108 rows; separate population)

| Match basis | Rows |
|---|---:|
| EXACT_PAYLOAD_SAME_GEOMETRY_ROM_ONLY | 26 |
| EXACT_PAYLOAD_SAME_GEOMETRY_SYMBOL | 4 |
| EXACT_PAYLOAD_SAME_GEOMETRY_TYPED_DONOR_V6 | 48 |
| EXACT_CONSTANT_PAYLOAD_V6_FALSE_FRIEND | 6 |
| GEOMETRY_ONLY_CONSTANT_FALSE_FRIEND | 24 |

The 108-row baseline therefore contains 52 positive named symbol rows, 30 false-friend controls and 26 ROM-only rows without a symbol. Its exact source is pinned separately in the summary; it is not the 119-pair v1.2 candidate population.

## Held-out and target-linked precision are separate

- v1.1 held-out name-order mean: **0.893016**; insertion-consistency mean: **0.750243**. These are donor name-order diagnostics, not target-linked function precision.
- v1.1 nearest-group bracket accuracy: **0.105116** (263/2,502). This is retained as the only measured low-confidence local address-order prior; it is not a global group-to-symbol predictor.
- v1.2 held-out bracket precision: **NOT EVALUATED** because v1.2 does not create address-interval predictions.
- v1.2 target-linked function precision: **NOT ESTABLISHED**; zero unique EL19A/donor caller-function correspondences are promoted. The 48 exact V6 symbol/address joins and 45 donor FUNCTION_LIST associations are donor-side structural evidence, not target-side function matches.
- Native A2L function-anchor family: **V6 only**. Juke has no native FUNCTION/GROUP/FUNCTION_LIST membership; CF48D is XML/BIN rather than A2L; M4R/Kangoo are cross-architecture donors.


## Address-order bracket disposition

The v1.1 nearest-group bracket accuracy remains **0.105116** (263/2,502). v1.1 remains the only measured low-confidence local address-order prior; it is not a global group-to-symbol predictor. v1.2 does not publish new interval predictions because its native FUNCTION_LIST membership is non-contiguous and an address span would imply unsupported membership.

v1.2 held-out bracket precision is **NOT EVALUATED** because no new address-interval predictions are made. v1.2 target-linked caller-function precision is **NOT ESTABLISHED**: no unique EL19A/donor caller-function correspondence is promoted. The donor-side V6 symbol/address joins and FUNCTION_LIST memberships are reported separately above.

No donor name, unit, conversion, axis or physical description is assigned to an EL19A object. All output rows remain is_target_proof=false.

## Output hashes

- Anchors JSONL: {output_hashes['anchors_jsonl_sha256']}
- Memberships TSV: {output_hashes['memberships_tsv_sha256']}
- Donor-target crosswalk TSV: {output_hashes['donor_target_crosswalk_tsv_sha256']}

## Findings disposition

**RECORD_ONLY.** This package expands donor-side relation evidence and target-linked structural context. It changes no EL19A calibration identity, geometry, axis, unit, conversion, XML entry, Finding or calibration value.
"""

def generate(a2l_path: str, crosswalk_path: str, out_dir: str, stem: str,
             expected_a2l_sha256: str = EXPECTED_V6_A2L_SHA256,
             expected_rom_sha256: str = EXPECTED_V6_ROM_SHA256,
             expected_processor_fragment: str = EXPECTED_PROCESSOR_FRAGMENT) -> dict:
    parsed = parse_a2l_relational(a2l_path)
    candidate_rows = read_tsv(crosswalk_path)
    pair_identity = validate_v6_identity(
        parsed, candidate_rows, expected_a2l_sha256, expected_rom_sha256,
        expected_processor_fragment,
    )
    anchors, edges = build_native_function_anchors(parsed)
    target_rows = build_target_candidate_crosswalk(candidate_rows, parsed)

    if len(edges) != 5143:
        raise ValueError("expected 5,143 native FUNCTION_LIST edges; found %d" % len(edges))
    if len(anchors) != 366:
        raise ValueError("expected 366 declared V6 functions; found %d" % len(anchors))
    if len(target_rows) != 119:
        raise ValueError("expected 119 de-duplicated target/symbol pairs; found %d" % len(target_rows))
    counts = {
        disposition: sum(row["semantic_disposition"] == disposition for row in target_rows)
        for disposition in ("DONOR_HYPOTHESIS_ONLY", "FALSE_FRIEND")
    }
    if counts != {"DONOR_HYPOTHESIS_ONLY": 89, "FALSE_FRIEND": 30}:
        raise ValueError("target/symbol disposition counts changed: %r" % counts)

    output_dir = Path(out_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    anchors_path = output_dir / (stem + "_anchors.jsonl")
    edges_path = output_dir / (stem + "_memberships.tsv")
    crosswalk_out_path = output_dir / (stem + "_donor_target_crosswalk.tsv")
    summary_path = output_dir / (stem + "_summary.json")
    report_path = output_dir / (stem + "_reconciliation.md")

    with open(anchors_path, "w", encoding="utf-8", newline="\n") as stream:
        for row in anchors:
            stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")) + "\n")

    edge_headers = [
        "function_name", "function_description", "function_declared",
        "function_list_position", "symbol_id", "symbol_name", "symbol_description",
        "record_kind", "char_type", "address_hex", "symbol_membership_count",
        "record_layout", "datatype_hint", "source_path", "source_sha256",
        "evidence_class", "is_target_proof",
    ]
    write_tsv(edges_path, edges, edge_headers)
    crosswalk_headers = [
        "candidate_id", "target_address", "donor_symbol", "semantic_disposition",
        "source_record_count", "source_row_ids_json", "donor_families_json",
        "match_bases_json", "donor_addresses_by_family_json", "v6_a2l_match_count",
        "v6_function_link_status", "v6_function_list_json",
        "v6_function_membership_count", "evidence_class", "is_target_proof",
    ]
    write_tsv(crosswalk_out_path, target_rows, crosswalk_headers)

    input_hashes = {
        "a2l_sha256": sha256_file(a2l_path),
        "candidate_crosswalk_sha256": sha256_file(crosswalk_path),
    }
    summary = summarize_native_relations(parsed, anchors, edges, target_rows,
                                         input_hashes, pair_identity)
    output_hashes = {
        "anchors_jsonl_sha256": sha256_file(anchors_path),
        "memberships_tsv_sha256": sha256_file(edges_path),
        "donor_target_crosswalk_tsv_sha256": sha256_file(crosswalk_out_path),
    }
    with open(report_path, "w", encoding="utf-8", newline="\n") as stream:
        stream.write(render_report(summary, output_hashes))
    output_hashes["reconciliation_md_sha256"] = sha256_file(report_path)
    summary["output_hashes"] = output_hashes
    with open(summary_path, "w", encoding="utf-8", newline="\n") as stream:
        json.dump(summary, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write("\n")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--a2l", default="EVIDENCE/64811000p2_m.a2l")
    parser.add_argument("--crosswalk", default="EVIDENCE/EL19A_DONOR_CROSSWALK/donor_symbol_candidate_crosswalk_v1.tsv")
    parser.add_argument("--out-dir", default="EVIDENCE/A2L_FUNCTION_ANCHORS")
    parser.add_argument("--stem", default="a2l_function_anchors_v1_2")
    parser.add_argument("--expected-a2l-sha256", default=EXPECTED_V6_A2L_SHA256)
    parser.add_argument("--expected-rom-sha256", default=EXPECTED_V6_ROM_SHA256)
    parser.add_argument("--expected-processor-fragment", default=EXPECTED_PROCESSOR_FRAGMENT)
    args = parser.parse_args()
    summary = generate(
        args.a2l, args.crosswalk, args.out_dir, args.stem,
        expected_a2l_sha256=args.expected_a2l_sha256,
        expected_rom_sha256=args.expected_rom_sha256,
        expected_processor_fragment=args.expected_processor_fragment,
    )
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
