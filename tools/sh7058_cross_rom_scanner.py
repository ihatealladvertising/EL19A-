#!/usr/bin/env python3
"""
SH7058/SH7055 Nissan/Hitachi Lookup-Helper & Calibration Table Auto-Scanner
Read-only cross-ROM analysis tool:
  1. Auto-discovers 2D/3D ROM-axis and implicit-grid lookup helpers in Nissan/Hitachi SH7055/SH7058 ROMs (.bin or .zip),
     covering both modern post-cal (`mov.l` >= 0x15000) and earlier pre-cal (`mov.w` < 0x10000) helper layouts.
  2. Extracts every call-site (table_addr, axis1_addr, axis2_addr, dims, widths) via local SH-2 register tracking.
  3. Compares extracted tables across EL19A, EL13A, 8W83B, C12W 3DD9A, Qashqai 1TRKH1HN, EE310, EM62B, and CF48D,
     and audits EL19A (and optionally CF48D) against RomRaider XML definitions.
"""
import argparse
import csv
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Optional

# Thin adapter over the neutral SH-2 backend and the Nissan SH705x profile.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib.romtool.processors.sh705x import (  # noqa: E402
    HelperSpec,
    extract_helper_calls,
    resolve_pc_relative_pool,
    s12,
    s16,
    s8,
    track_register_window,
    u16,
    u32,
)
from lib.romtool.processors.sh705x_cfg import extract_helper_calls_cfg  # noqa: E402
from lib.romtool.profiles.nissan_sh705x import (  # noqa: E402
    build_call_context,
    classify_search_sub,
    discover_helpers,
    infer_layout,
    make_helper_call_policy,
)


def read_rom_bytes(path: Path) -> bytes:
    """Load a raw ROM binary from .bin or the largest member inside a .zip archive."""
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as zf:
            members = [info for info in zf.infolist() if not info.is_dir()]
            if not members:
                raise ValueError(f"Empty zip archive: {path}")
            bin_members = [m for m in members if m.filename.lower().endswith(".bin")]
            target = max(bin_members or members, key=lambda m: m.file_size)
            return zf.read(target.filename)
    return path.read_bytes()


# ---------------------------------------------------------------------------
# Thin adapter: processor semantics and ECU data now live under lib/romtool.
# Historical public names are retained for the proven tools/ importers.
# ---------------------------------------------------------------------------

# Historical name retained for sh705x_discovery_v2.py and other importers.
resolve_pc_pool = resolve_pc_relative_pool


def extract_calls(rom: bytes, helpers: Dict[int, HelperSpec], code_start: Optional[int] = None,
                  flow_mode: str = "bounded",
                  cfg_coverage_out: Optional[List[dict]] = None) -> List[dict]:
    """Extract helper calls; optionally collect CFG path-exit coverage summaries."""
    if cfg_coverage_out is not None:
        cfg_coverage_out.clear()
    if not helpers:
        return []
    if flow_mode not in ("bounded", "cfg"):
        raise ValueError(f"Unknown helper call flow mode: {flow_mode}")
    scanner_layout = infer_layout(rom, helpers)
    effective_start = code_start if code_start is not None else scanner_layout[0]
    policy = make_helper_call_policy(helpers, scanner_layout)
    if flow_mode == "cfg":
        # CFG mode is additive: retain every baseline observation so the opt-in
        # path-sensitive backend cannot regress previously discovered extents.
        baseline_calls = extract_helper_calls(rom, helpers, effective_start, policy)
        cfg_calls = extract_helper_calls_cfg(
            rom, helpers, effective_start, policy, coverage_out=cfg_coverage_out
        )

        def _event_key(call: dict) -> tuple:
            return (
                call.get("call_pc"),
                call.get("helper"),
                call.get("raw_r4"),
                call.get("raw_r5"),
                call.get("raw_r6"),
            )

        merged = {}
        for call in baseline_calls:
            row = dict(call)
            key = _event_key(row)
            row.setdefault(
                "call_event_id",
                "bounded:{:05X}:{:05X}:{}:{}:{}".format(
                    row.get("call_pc") or 0,
                    row.get("helper") or 0,
                    row.get("raw_r4") if row.get("raw_r4") is not None else "na",
                    row.get("raw_r5") if row.get("raw_r5") is not None else "na",
                    row.get("raw_r6") if row.get("raw_r6") is not None else "na",
                ),
            )
            row["call_event_source"] = "bounded_baseline_preserved"
            merged[key] = row
        for call in cfg_calls:
            row = dict(call)
            row["call_event_source"] = "cfg_path"
            merged[_event_key(row)] = row

        return sorted(
            merged.values(),
            key=lambda row: (
                row.get("call_pc") if row.get("call_pc") is not None else -1,
                row.get("helper") if row.get("helper") is not None else -1,
                row.get("raw_r4") if row.get("raw_r4") is not None else -1,
                row.get("raw_r5") if row.get("raw_r5") is not None else -1,
                row.get("raw_r6") if row.get("raw_r6") is not None else -1,
                row.get("call_event_id") or "",
            ),
        )
    return extract_helper_calls(rom, helpers, effective_start, policy)


def load_xml_tables(xml_path: Path) -> Dict[int, dict]:
    tree = ET.parse(xml_path)
    out = {}
    for t in tree.getroot().findall(".//table"):
        sa = t.attrib.get("storageaddress")
        tp = t.attrib.get("type", "")
        if not sa or tp in ("X Axis", "Y Axis"):
            continue
        addr = int(sa, 16)
        axes = {}
        for ch in t.findall("./table"):
            atp = ch.attrib.get("type", "")
            asa = ch.attrib.get("storageaddress")
            axes[atp] = int(asa, 16) if asa else None
        out[addr] = {
            "name": t.attrib.get("name", ""),
            "type": tp,
            "storagetype": t.attrib.get("storagetype", ""),
            "sizex": int(t.attrib.get("sizex", "1")),
            "sizey": int(t.attrib.get("sizey", "1")),
            "axes": axes,
        }
    return out



def _element_width(elem_type: str) -> Optional[int]:
    """Return storage width in bytes for a recognized scalar element type."""
    if elem_type in ("uint8", "int8"):
        return 1
    if elem_type in ("uint16", "int16"):
        return 2
    return None


def _address_hex(value: Optional[int]) -> Optional[str]:
    return None if value is None else f"0x{value:05X}"


def _export_span(rom: bytes, addr: Optional[int], count: int, elem_type: str) -> dict:
    """Describe an exclusive-end ROM span; never silently truncate an invalid extent."""
    width = _element_width(elem_type)
    if addr is None or width is None or count <= 0:
        status = "unresolved_address" if addr is None else ("unknown_element_width" if width is None else "invalid_element_count")
        return {
            "start": addr, "start_hex": _address_hex(addr), "count": count,
            "element_type": elem_type, "element_width_bytes": width,
            "byte_length": None, "end_exclusive": None, "end_exclusive_hex": None,
            "in_bounds": False, "status": status, "sha256": None, "distinct_byte_values": None, "distinct_byte_values": None,
        }
    end = addr + count * width
    in_bounds = 0 <= addr < end <= len(rom)
    payload = rom[addr:end] if in_bounds else None
    return {
        "start": addr, "start_hex": _address_hex(addr), "count": count,
        "element_type": elem_type, "element_width_bytes": width,
        "byte_length": count * width, "end_exclusive": end,
        "end_exclusive_hex": _address_hex(end), "in_bounds": in_bounds,
        "status": "in_bounds" if in_bounds else "out_of_bounds",
        "sha256": hashlib.sha256(payload).hexdigest() if payload is not None else None,
        "distinct_byte_values": len(set(payload)) if payload is not None else None,
    }


_call_context = build_call_context



def build_scan_export(input_path: str, rom: bytes, helpers: Dict[int, HelperSpec], calls: List[dict],
                      xml_path: Optional[str] = None, xml_tables: Optional[Dict[int, dict]] = None,
                      cfg_coverage: Optional[List[dict]] = None) -> dict:
    """Build a complete, JSON-safe per-helper, per-call and per-table audit record."""
    code_start, cal_lo, cal_hi = infer_layout(rom, helpers)
    call_rows = []
    table_groups = {}

    for call in calls:
        helper = helpers[call["helper"]]
        width = _element_width(call["elem_type"])
        point_count = call["dim1"] * call["dim2"] if call["dim1"] > 0 and call["dim2"] > 0 else 0
        data_span = _export_span(rom, call["table"], point_count, call["elem_type"])
        axis1_span = _export_span(rom, call["axis1"], call["dim1"], call["axis1_type"]) if call["axis1"] is not None else None
        axis2_span = _export_span(rom, call["axis2"], call["dim2"], call["axis2_type"]) if call["axis2"] is not None else None

        raw_regs = {}
        for reg in (4, 5, 6):
            value = call.get(f"raw_r{reg}")
            raw_regs[f"r{reg}"] = {"value": value, "hex": _address_hex(value)}

        context = _call_context(rom, call["call_pc"], code_start)
        alias_regs = call.get("address_aliases") or {}
        r4_alias = alias_regs.get("r4")
        if call["table"] is not None and r4_alias and r4_alias.get("status") == "alias_resolved":
            resolution = "candidate_r4_pointer_resolved_by_explicit_alias_and_extent_validated"
        elif call["table"] is None and r4_alias and r4_alias.get("status") == "extent_crosses_alias_end_or_oob":
            resolution = "explicit_alias_extent_rejected"
        elif call["table"] is None and r4_alias and r4_alias.get("status") == "unresolved_unmapped_pointer":
            resolution = "r4_pointer_unmapped_by_explicit_alias"
        elif call["table"] is not None:
            resolution = ("candidate_r4_pointer_inside_inferred_calibration_window_and_extent_in_bounds"
                          if data_span["status"] == "in_bounds"
                          else "candidate_r4_pointer_inside_inferred_calibration_window_but_extent_unverified")
        elif call.get("raw_r4") is None:
            # Recompute stack-derivation for unresolved calls (WO90081 rule 4).
            _stack_derived = False
            try:
                _st = track_register_window(rom, call["call_pc"], call.get("scan_start", 0),
                                            call.get("delay_slot"), None, 0x400)
                _stack_derived = bool((_st.get(17, 0) or 0) & (1 << 4))
            except Exception:
                _stack_derived = False
            if _stack_derived:
                resolution = "non_rom_base"
            else:
                resolution = "unresolved_r4_in_bounded_register_window"
        else:
            raw_r4 = call.get("raw_r4")
            if (isinstance(raw_r4, int) and
                    (0xFFFF0000 <= raw_r4 <= 0xFFFFFFFF)):
                resolution = "non_rom_base"
            elif (isinstance(raw_r4, int) and raw_r4 >= 0x00FF0000 and raw_r4 < 0x10000000):
                # heuristic stack-pointer range
                resolution = "non_rom_base"
            else:
                resolution = "r4_value_outside_inferred_calibration_window_or_excluded_helper_band"

        row = {
            "call_pc": call["call_pc"], "call_pc_hex": _address_hex(call["call_pc"]),
            "call_instruction": call["call_instruction"], "call_instruction_hex": f"0x{call['call_instruction']:04X}",
            "call_form": call["call_form"], "target_load_pc": call["target_load_pc"],
            "target_load_pc_hex": _address_hex(call["target_load_pc"]), "target_register": call["target_register"],
            "target_register_moves": call["target_register_moves"],
            "delay_slot": call["delay_slot"],
            "delay_slot_hex": None if call["delay_slot"] is None else f"0x{call['delay_slot']:04X}",
            "helper": call["helper"], "helper_hex": _address_hex(call["helper"]),
            "helper_kind": call["kind"], "element_type": call["elem_type"], "element_width_bytes": width,
            "dim1": call["dim1"], "dim2": call["dim2"],
            "axis1_type": call["axis1_type"], "axis2_type": call["axis2_type"],
            "table": call["table"], "table_hex": _address_hex(call["table"]),
            "axis1": call["axis1"], "axis1_hex": _address_hex(call["axis1"]),
            "axis2": call["axis2"], "axis2_hex": _address_hex(call["axis2"]),
            "raw_registers": raw_regs,
            "caller_start_candidate": context["caller_start_candidate"],
            "caller_start_candidate_hex": context["caller_start_candidate_hex"],
            "resolution_status": resolution,
            "table_span": data_span, "axis1_span": axis1_span, "axis2_span": axis2_span,
            "argument_evidence_method": call.get("argument_evidence_method", "bounded_linear_register_window_56_bytes_plus_call_delay_slot"),
            "argument_evidence_limits": (call.get("argument_evidence_limits") or [
                "register values are static-window candidates, not full control-flow/data-flow proofs",
                "instruction words are supplied for independent caller-side review",
                "caller_start_candidate is a nearest-prologue heuristic, not a proven function boundary",
                "query register/source, signedness and downstream consumer are not inferred by this export",
            ]),
            "instruction_context": context,
        }
        if resolution == "non_rom_base":
            row["non_rom_base_address_space"] = ("ram" if (isinstance(call.get("raw_r4"), int) and 0xFFFF0000 <= call["raw_r4"] <= 0xFFFFFFFF) else "stack")
            row["non_rom_base_reason"] = "resolved base is not in ROM address space"
        for extra in ("call_event_id", "call_event_source", "cfg_function_start", "cfg_branch_path",
                      "cfg_argument_state", "cfg_truncation_status", "cfg_coverage_status",
                      "cfg_states_explored"):
            if extra in call:
                row[extra] = call[extra]
        aliases = call.get("address_aliases")
        if aliases:
            row["address_aliases"] = aliases
        call_rows.append(row)

        if call["table"] is not None:
            group = table_groups.setdefault(call["table"], {
                "table": call["table"], "table_hex": _address_hex(call["table"]),
                "call_pcs": [], "helper_addresses": [], "helper_kinds": [],
                "geometry_variants": [], "axis1_variants": [], "axis2_variants": [],
            })
            group["call_pcs"].append(call["call_pc"])
            if call.get("address_aliases"):
                alias_observation = {
                    "call_pc": call["call_pc"],
                    "raw_registers": {key: value for key, value in raw_regs.items()},
                    "address_aliases": call["address_aliases"],
                }
                group.setdefault("address_aliases", [])
                if alias_observation not in group["address_aliases"]:
                    group["address_aliases"].append(alias_observation)
            group["helper_addresses"].append(call["helper"])
            group["helper_kinds"].append(call["kind"])
            variant = {
                "helper_kind": call["kind"], "element_type": call["elem_type"],
                "element_width_bytes": width, "dim1": call["dim1"], "dim2": call["dim2"],
                "byte_length": data_span["byte_length"], "end_exclusive": data_span["end_exclusive"],
                "end_exclusive_hex": data_span["end_exclusive_hex"], "in_bounds": data_span["in_bounds"],
                "payload_sha256": data_span["sha256"],
                "distinct_byte_values": data_span["distinct_byte_values"],
            }
            if variant not in group["geometry_variants"]:
                group["geometry_variants"].append(variant)
            if axis1_span is not None:
                av = {"address": call["axis1"], "type": call["axis1_type"], "count": call["dim1"],
                      "end_exclusive": axis1_span["end_exclusive"], "sha256": axis1_span["sha256"]}
                if call.get("address_aliases", {}).get("r5"):
                    av["address_alias"] = call["address_aliases"]["r5"]
                if av not in group["axis1_variants"]:
                    group["axis1_variants"].append(av)
            if axis2_span is not None:
                av = {"address": call["axis2"], "type": call["axis2_type"], "count": call["dim2"],
                      "end_exclusive": axis2_span["end_exclusive"], "sha256": axis2_span["sha256"]}
                if call.get("address_aliases", {}).get("r6"):
                    av["address_alias"] = call["address_aliases"]["r6"]
                if av not in group["axis2_variants"]:
                    group["axis2_variants"].append(av)

    tables = []
    for _, group in sorted(table_groups.items()):
        group["call_pcs"] = sorted(set(group["call_pcs"]))
        group["helper_addresses"] = sorted(set(group["helper_addresses"]))
        group["helper_kinds"] = sorted(set(group["helper_kinds"]))
        group["geometry_conflict"] = len(group["geometry_variants"]) > 1
        group["axis1_conflict"] = len(group["axis1_variants"]) > 1
        group["axis2_conflict"] = len(group["axis2_variants"]) > 1
        tables.append(group)

    helper_rows = []
    for addr, helper in sorted(helpers.items()):
        helper_rows.append({
            "address": addr, "address_hex": _address_hex(addr), "kind": helper.kind,
            "element_type": helper.elem_type, "dim1": helper.dim1, "dim2": helper.dim2,
            "axis1_type": helper.axis1_type, "axis2_type": helper.axis2_type,
            "sub_search1": helper.sub_search1, "sub_search1_hex": _address_hex(helper.sub_search1),
            "sub_search2": helper.sub_search2, "sub_search2_hex": _address_hex(helper.sub_search2),
        })

    input_file_hash = None
    input_file_size = None
    selected_archive_member = None
    if Path(input_path).suffix.lower() == ".zip":
        try:
            with zipfile.ZipFile(input_path) as zf:
                members = [info for info in zf.infolist() if not info.is_dir()]
                bin_members = [m for m in members if m.filename.lower().endswith(".bin")]
                target_member = max(bin_members or members, key=lambda m: m.file_size) if members else None
                selected_archive_member = target_member.filename if target_member else None
        except (OSError, zipfile.BadZipFile):
            selected_archive_member = None
    try:
        source_bytes = Path(input_path).read_bytes()
        input_file_hash = hashlib.sha256(source_bytes).hexdigest()
        input_file_size = len(source_bytes)
    except OSError:
        pass

    xml_addrs = set((xml_tables or {}).keys())
    resolved_addrs = set(table_groups.keys())
    scan_doc = {
        "schema": "sh7058-cross-rom-scan-v1",
        "input": {
            "path": input_path, "container_size_bytes": input_file_size, "container_sha256": input_file_hash,
            "selected_archive_member": selected_archive_member,
            "decoded_rom_size_bytes": len(rom), "decoded_rom_sha256": hashlib.sha256(rom).hexdigest(),
        },
        "tool": {
            "name": "sh7058_cross_rom_scanner.py",
            "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "python_version": sys.version.split()[0], "command_line": list(sys.argv),
        },
        "layout": {
            "code_start": code_start, "code_start_hex": _address_hex(code_start),
            "calibration_start": cal_lo, "calibration_start_hex": _address_hex(cal_lo),
            "calibration_end_exclusive": cal_hi, "calibration_end_exclusive_hex": _address_hex(cal_hi),
            "inference_method": "infer_layout_heuristic",
        },
        "summary": {
            "helper_count": len(helpers), "helper_counts_by_kind": dict(Counter(h.kind for h in helpers.values())),
            "call_count": len(call_rows), "call_counts_by_kind": dict(Counter(row["helper_kind"] for row in call_rows)),
            "transfer_counts_by_form": dict(Counter(row["call_form"] for row in call_rows)),
            "resolved_call_count": sum(1 for row in call_rows if row["table"] is not None),
            "unresolved_call_count": sum(1 for row in call_rows if row["table"] is None),
            "resolved_calls_with_unverified_extent": sum(1 for row in call_rows if row["table"] is not None and row["table_span"]["status"] != "in_bounds"),
            "unique_resolved_table_bases": len(tables),
            "tables_with_geometry_conflicts": sum(1 for row in tables if row["geometry_conflict"]),
        },
        "xml_comparison": None if xml_path is None else {
            "path": xml_path, "xml_table_count": len(xml_tables or {}),
            "scanner_bases_in_xml": len(resolved_addrs & xml_addrs),
            "scanner_bases_missing_from_xml": sorted(resolved_addrs - xml_addrs),
            "xml_table_bases_absent_from_scanner": sorted(xml_addrs - resolved_addrs),
        },
        "helpers": helper_rows, "calls": call_rows, "tables": tables,
    }
    if cfg_coverage is not None:
        coverage_counts = Counter(row.get("coverage_status", "UNKNOWN") for row in cfg_coverage)
        termination_totals = Counter()
        for row in cfg_coverage:
            termination_totals.update(row.get("termination_counts") or {})
        scan_doc["cfg_coverage"] = {
            "schema": "sh705x-helper-call-cfg-coverage-v1",
            "function_count": len(cfg_coverage),
            "function_counts_by_status": dict(sorted(coverage_counts.items())),
            "termination_counts": dict(sorted(termination_totals.items())),
            "functions": cfg_coverage,
        }
    return scan_doc



def build_cross_rom_comparisons(scans: List[dict]) -> List[dict]:
    """Compare exported unique table bases by address/kind and exact payload hash+length."""
    if len(scans) < 2:
        return []
    target = scans[0]
    target_tables = target["tables"]
    target_by_addr = {row["table"]: row for row in target_tables}
    comparisons = []
    for sibling in scans[1:]:
        same_address_kind = 0
        exact_matches = []
        nontrivial_matches = 0
        for sibling_table in sibling["tables"]:
            target_at_address = target_by_addr.get(sibling_table["table"])
            if target_at_address and set(target_at_address["helper_kinds"]) & set(sibling_table["helper_kinds"]):
                same_address_kind += 1

            pairs = []
            for sibling_variant in sibling_table["geometry_variants"]:
                shash = sibling_variant["payload_sha256"]
                ssize = sibling_variant["byte_length"]
                if shash is None or ssize is None:
                    continue
                for target_table in target_tables:
                    for target_variant in target_table["geometry_variants"]:
                        if target_variant["byte_length"] == ssize and target_variant["payload_sha256"] == shash:
                            pairs.append({
                                "target_table": target_table["table"],
                                "target_table_hex": target_table["table_hex"],
                                "sibling_table": sibling_table["table"],
                                "sibling_table_hex": sibling_table["table_hex"],
                                "byte_length": ssize,
                                "payload_sha256": shash,
                                "distinct_byte_values": sibling_variant["distinct_byte_values"],
                            })
            if pairs:
                exact_matches.append({
                    "sibling_table": sibling_table["table"],
                    "sibling_table_hex": sibling_table["table_hex"],
                    "target_matches": pairs,
                })
                if any(pair["distinct_byte_values"] is not None and pair["distinct_byte_values"] > 2 for pair in pairs):
                    nontrivial_matches += 1

        exact_bases = {row["sibling_table"] for row in exact_matches}
        same_address_payload_bases = {
            row["sibling_table"] for row in exact_matches
            if any(pair["target_table"] == row["sibling_table"] for pair in row["target_matches"])
        }
        relocated_bases = exact_bases - same_address_payload_bases
        comparisons.append({
            "target_rom": target["input"]["path"],
            "target_rom_sha256": target["input"]["decoded_rom_sha256"],
            "sibling_rom": sibling["input"]["path"],
            "sibling_rom_sha256": sibling["input"]["decoded_rom_sha256"],
            "comparison_method": "same-address+shared-helper-kind; exact-payload SHA-256 plus byte-length; unique sibling table bases",
            "target_unique_table_bases": len(target_tables),
            "sibling_unique_table_bases": len(sibling["tables"]),
            "same_address_and_helper_kind_count": same_address_kind,
            "exact_payload_match_count": len(exact_bases),
            "same_address_exact_payload_match_count": len(same_address_payload_bases),
            "nontrivial_exact_payload_match_count": nontrivial_matches,
            "relocated_exact_payload_match_count": len(relocated_bases),
            "exact_payload_matches": exact_matches,
        })
    return comparisons



def write_machine_exports(json_path: Optional[Path], tsv_dir: Optional[Path], scans: List[dict]) -> None:
    """Write one combined JSON evidence file and optional per-ROM TSV companions."""
    if json_path is not None:
        json_path.parent.mkdir(parents=True, exist_ok=True)
        with json_path.open("w", encoding="utf-8", newline="\n") as stream:
            json.dump({
                "schema": "sh7058-cross-rom-batch-v1",
                "scans": scans,
                "cross_rom_comparisons": build_cross_rom_comparisons(scans),
            }, stream, indent=2, sort_keys=True)
            stream.write("\n")
    if tsv_dir is None:
        return
    tsv_dir.mkdir(parents=True, exist_ok=True)
    for scan in scans:
        stem = Path(scan["input"]["path"]).stem
        suffix = scan["input"]["decoded_rom_sha256"][:8]
        prefix = f"{stem}_{suffix}"
        outputs = (
            ("calls", scan["calls"], [
                "call_pc_hex", "call_form", "target_load_pc_hex", "target_register", "target_register_moves", "caller_start_candidate_hex",
                "helper_hex", "helper_kind", "table_hex", "element_type", "dim1", "dim2",
                "axis1_hex", "axis1_type", "axis2_hex", "axis2_type", "resolution_status",
                "table_span", "axis1_span", "axis2_span", "raw_registers", "instruction_context",
            ]),
            ("tables", scan["tables"], [
                "table_hex", "call_pcs", "helper_addresses", "helper_kinds", "geometry_variants",
                "geometry_conflict", "axis1_variants", "axis1_conflict", "axis2_variants", "axis2_conflict",
            ]),
            ("helpers", scan["helpers"], [
                "address_hex", "kind", "element_type", "dim1", "dim2", "axis1_type", "axis2_type",
                "sub_search1_hex", "sub_search2_hex",
            ]),
        )
        for name, rows, fields in outputs:
            path = tsv_dir / f"{prefix}.{name}.tsv"
            with path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t", lineterminator="\n")
                writer.writeheader()
                for row in rows:
                    flat = {}
                    for field in fields:
                        value = row.get(field)
                        flat[field] = json.dumps(value, sort_keys=True) if isinstance(value, (dict, list)) else value
                    writer.writerow(flat)



def main():
    ap = argparse.ArgumentParser(description="SH7055/SH7058 Nissan/Hitachi lookup-helper & table scanner")
    ap.add_argument("--el19a", default="VERSA f501.bin")
    ap.add_argument("--xml", default="CALIBRATIONS/EL19A_release1_conservative.xml")
    ap.add_argument("--cf48d-xml", default="EVIDENCE/CF48D.xml")
    ap.add_argument("--siblings", nargs="*", default=[
        "EVIDENCE/23710-EL13A-08-C11-MR18DE-CVT.bin",
        "EVIDENCE/23710-8W83B-08-C11-MR18DE-AT.bin",
        "EVIDENCE/23710-EE310-07-C11-MR18DE-MT.bin",
        "EVIDENCE/unknown_EM62B_SH7055.bin.zip",
        "EVIDENCE/CF48D.bin",
        "EVIDENCE/Nissan Tiida_C12W_3DD9A_705828N.bin",
        "EVIDENCE/Nissan_Qashqai_2006_2.0i_140_hp_Hitachi_BEDxxx_MECxxx_OBD_NR.zip",
    ])
    ap.add_argument("--json-out", type=Path, help="Write a combined JSON export with all helpers, calls, unresolved calls, table groups and ROM hashes")
    ap.add_argument("--tsv-dir", type=Path, help="Write per-ROM calls/tables/helpers TSV companions into this directory")
    args = ap.parse_args()

    el_path = Path(args.el19a)
    el_rom = read_rom_bytes(el_path)
    el_helpers = discover_helpers(el_rom)
    el_calls = extract_calls(el_rom, el_helpers)
    xml_tables = load_xml_tables(Path(args.xml))
    cf_xml_tables = load_xml_tables(Path(args.cf48d_xml)) if Path(args.cf48d_xml).exists() else {}
    machine_scans = [build_scan_export(str(el_path), el_rom, el_helpers, el_calls, str(Path(args.xml)), xml_tables)]

    print(f"=== {el_path.name} (SHA256 {hashlib.sha256(el_rom).hexdigest()[:12]}) ===")
    print(f"Auto-discovered helpers: {len(el_helpers)} (2D_IMPL={sum(1 for h in el_helpers.values() if h.kind=='2D_IMPL')}, "
          f"2D_AXIS={sum(1 for h in el_helpers.values() if h.kind=='2D_AXIS')}, "
          f"3D_IMPL={sum(1 for h in el_helpers.values() if h.kind=='3D_IMPL')}, "
          f"3D_AXIS={sum(1 for h in el_helpers.values() if h.kind=='3D_AXIS')})")
    resolved_el = [c for c in el_calls if c["table"] is not None]
    uniq_el_tables = sorted({c["table"] for c in resolved_el})
    print(f"Call sites to lookup helpers: {len(el_calls)} total, {len(resolved_el)} with resolved ROM table pointer ({len(uniq_el_tables)} unique table addrs)")

    xml_addrs = set(xml_tables.keys())
    in_xml = [a for a in uniq_el_tables if a in xml_addrs]
    missing_from_xml = [a for a in uniq_el_tables if a not in xml_addrs]
    print(f"Overlap with Release 1 XML ({len(xml_addrs)} tables): {len(in_xml)} in XML, {len(missing_from_xml)} caller-backed tables NOT in Release 1 XML")

    by_addr = defaultdict(list)
    for c in resolved_el:
        by_addr[c["table"]].append(c)
    if missing_from_xml:
        kind_cnt = Counter(by_addr[a][0]["kind"] for a in missing_from_xml)
        print(f"  Missing-from-XML breakdown by kind: {dict(kind_cnt)}")

    mismatches = []
    for a in in_xml:
        xt = xml_tables[a]
        c = by_addr[a][0]
        x_pts = xt["sizex"] * xt["sizey"]
        c_pts = c["dim1"] * c["dim2"]
        if x_pts != c_pts or (xt["storagetype"] != c["elem_type"] and not (xt["storagetype"].startswith("int") and c["elem_type"].startswith("uint"))):
            mismatches.append((a, xt, c))
    print(f"Scanner vs XML geometry/type disagreements on matched tables: {len(mismatches)}")
    for a, xt, c in mismatches[:15]:
        print(f"  DIFF 0x{a:05X}: XML={xt['type']} {xt['storagetype']} {xt['sizex']}x{xt['sizey']} | Code={c['kind']} {c['elem_type']} {c['dim1']}x{c['dim2']} @ 0x{c['call_pc']:05X}")

    el_by_sig = {}
    for a in uniq_el_tables:
        c = by_addr[a][0]
        sz = c["dim1"] * c["dim2"] * (2 if "16" in c["elem_type"] else 1)
        el_by_sig.setdefault(el_rom[a : a + sz], []).append((a, c))

    for spath_str in args.siblings:
        spath = Path(spath_str)
        if not spath.exists():
            continue
        srom = read_rom_bytes(spath)
        s_helpers = discover_helpers(srom)
        s_calls = extract_calls(srom, s_helpers)
        s_res = [c for c in s_calls if c["table"] is not None]
        s_uniq = sorted({c["table"] for c in s_res})
        s_by_addr = defaultdict(list)
        for c in s_res:
            s_by_addr[c["table"]].append(c)
        sibling_xml_path = args.cf48d_xml if "CF48D" in spath.name and Path(args.cf48d_xml).exists() else None
        sibling_xml_tables = cf_xml_tables if sibling_xml_path else None
        machine_scans.append(build_scan_export(str(spath), srom, s_helpers, s_calls, sibling_xml_path, sibling_xml_tables))

        same_addr = 0
        payload_match = 0
        nontriv_match = 0
        for sa in s_uniq:
            sc = s_by_addr[sa][0]
            if sa in by_addr and by_addr[sa][0]["kind"] == sc["kind"]:
                same_addr += 1
            sz = sc["dim1"] * sc["dim2"] * (2 if "16" in sc["elem_type"] else 1)
            blob = srom[sa : sa + sz]
            if blob in el_by_sig:
                payload_match += 1
                if len(set(blob)) > 2:
                    nontriv_match += 1

        print(f"\n=== Sibling: {spath.name} (SHA256 {hashlib.sha256(srom).hexdigest()[:12]}) ===")
        print(f"  Auto-discovered helpers: {len(s_helpers)} (2D_IMPL={sum(1 for h in s_helpers.values() if h.kind=='2D_IMPL')}, "
              f"2D_AXIS={sum(1 for h in s_helpers.values() if h.kind=='2D_AXIS')}, "
              f"3D_IMPL={sum(1 for h in s_helpers.values() if h.kind=='3D_IMPL')}, "
              f"3D_AXIS={sum(1 for h in s_helpers.values() if h.kind=='3D_AXIS')})")
        print(f"  Helper call sites: {len(s_calls)} total, {len(s_res)} with resolved table ptr ({len(s_uniq)} unique tables)")
        print(f"  EL19A cross-match: {same_addr} same-addr+kind, {payload_match} exact-payload match ({nontriv_match} non-trivial)")
        if "CF48D" in spath.name and cf_xml_tables:
            cf_in = [a for a in s_uniq if a in cf_xml_tables]
            cf_miss = [a for a in s_uniq if a not in cf_xml_tables]
            cf_explicit_diffs = []
            cf_inherited = 0
            for a in cf_in:
                xt = cf_xml_tables[a]
                c = s_by_addr[a][0]
                if xt["sizex"] == 1 and xt["sizey"] == 1 and not xt["type"]:
                    cf_inherited += 1
                elif xt["sizex"] * xt["sizey"] != c["dim1"] * c["dim2"]:
                    cf_explicit_diffs.append((a, xt, c))
            print(f"  CF48D.xml ({len(cf_xml_tables)} tables) check: {len(cf_in)} matched ({cf_inherited} base-inherited dims), {len(cf_miss)} caller-backed outside XML, {len(cf_explicit_diffs)} explicit geometry diffs")
            for a, xt, c in cf_explicit_diffs[:10]:
                print(f"    CF48D DIFF 0x{a:05X}: XML={xt['sizex']}x{xt['sizey']} | Code={c['dim1']}x{c['dim2']} ({xt['name']})")

    if args.json_out is not None or args.tsv_dir is not None:
        write_machine_exports(args.json_out, args.tsv_dir, machine_scans)
        if args.json_out is not None:
            print(f"Machine-readable JSON written: {args.json_out}")
        if args.tsv_dir is not None:
            print(f"Per-ROM TSV exports written under: {args.tsv_dir}")


if __name__ == "__main__":
    main()
