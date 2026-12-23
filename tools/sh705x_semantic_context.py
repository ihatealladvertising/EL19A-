#!/usr/bin/env python3
"""Pure-binary SH705x semantic context, scalar classifier, and INDEX join core.

Operates directly on any decoded SH705x ROM using the shared processor backend
(`lib.romtool.processors.sh705x`) and Nissan profile (`lib.romtool.profiles.nissan_sh705x`)
without requiring an IDA disassembly listing. Optionally enriches EL19A targets
with hash-validated `INDEX/*.tsv` diagnostic maps (OBD Mode 01, Consult Mode 22,
DTC writers, MMIO census, function GBR map) while keeping every inferred link
explicitly typed (`binary_static_flow` vs `index_pid_join`) and non-authoritative
for calibration naming/scaling unless verified separately.
"""

from __future__ import annotations

import argparse
import bisect
import csv
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

_REPO_ROOT = Path(__file__).resolve().parent.parent
_TOOLS_DIR = Path(__file__).resolve().parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
if str(_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_TOOLS_DIR))

from lib.romtool.processors.sh705x import (  # noqa: E402
    HelperSpec,
    branch_target,
    decode_instruction,
    extract_helper_calls,
    is_conditional_branch,
    is_unconditional_branch,
    resolve_pc_relative_pool,
    s8,
    s16,
    u16,
    u32,
)
from lib.romtool.profiles.nissan_sh705x import (  # noqa: E402
    EL19A_IDENTITY,
    discover_helpers,
    infer_layout,
    make_helper_call_policy,
)
from sh705x_discovery_v2 import (  # noqa: E402
    atomic_write_json,
    discover_cal_scalars,
    extract_calls_enhanced,
)
from sh705x_rom_loader import load_any_rom, read_container_bytes  # noqa: E402

SCHEMA_VERSION = "sh705x-semantic-context-v1"
TOOL_VERSION = "1.0.0"
DEFAULT_EL19A_SHA256 = str(EL19A_IDENTITY["decoded_sha256"]).lower()
DEFAULT_MIN_CAL_ADDR = 0x08200
_RAM_LO = 0xFFFF0000
_RAM_HI = 0xFFFFFFFF

_PROLOGUE_WORDS = (0x4F22,)
_HEX_ADDR_RE = re.compile(r"^(?:0x)?([0-9A-Fa-f]{1,8})$")
_SUB_RE = re.compile(r"^sub_([0-9A-Fa-f]{1,8})$", re.IGNORECASE)
_RAM_TOKEN_RE = re.compile(r"FFFF[0-9A-Fa-f]{4}", re.IGNORECASE)
_ROM_CONST_TOKEN_RE = re.compile(r"0x([0-9A-Fa-f]{4,6})\b")


def _hex(addr: Optional[int], width: int = 5) -> Optional[str]:
    return None if addr is None else f"0x{int(addr):0{width}X}"


def _parse_hex_opt(value: Any) -> Optional[int]:
    if value is None:
        return None
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    s = str(value).strip()
    if not s:
        return None
    m = _HEX_ADDR_RE.fullmatch(s)
    return int(m.group(1), 16) if m else None


def _parse_sub_addr(sym: Any) -> Optional[int]:
    if not isinstance(sym, str):
        return None
    m = _SUB_RE.fullmatch(sym.strip())
    return int(m.group(1), 16) if m else None


def _read_tsv_with_meta(path: Path) -> Tuple[dict, List[dict]]:
    if not path.exists():
        return {"status": "unavailable", "reason": "missing", "path": str(path)}, []
    raw = path.read_bytes()
    with path.open("r", encoding="utf-8", errors="replace", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    return {
        "status": "available",
        "path": str(path),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "row_count": len(rows),
    }, rows


# ---------------------------------------------------------------------------
# 1. Optional Hash-Validated INDEX Semantic Lookup Adapter
# ---------------------------------------------------------------------------


def load_index_semantic_tables(
    rom: bytes,
    *,
    index_dir: Optional[Path] = Path("INDEX"),
    expected_rom_sha256: str = DEFAULT_EL19A_SHA256,
) -> dict:
    """Load hash-validated EL19A INDEX diagnostic tables for RAM/func/ROM joins.

    Never promotes donor names or guesses non-EL19A semantics; returns an explicit
    ``unavailable`` record when ``rom`` does not match ``expected_rom_sha256``
    or when ``index_dir`` is missing.
    """
    observed_sha = hashlib.sha256(rom).hexdigest().lower()
    if index_dir is None:
        return {
            "status": "unavailable",
            "reason": "index_dir_not_configured",
            "expected_rom_sha256": expected_rom_sha256.lower(),
            "observed_rom_sha256": observed_sha,
            "sources": {},
        }
    if observed_sha != expected_rom_sha256.lower():
        return {
            "status": "unavailable",
            "reason": "rom_hash_mismatch",
            "expected_rom_sha256": expected_rom_sha256.lower(),
            "observed_rom_sha256": observed_sha,
            "sources": {},
        }
    idx_path = Path(index_dir)
    if not idx_path.exists():
        return {
            "status": "unavailable",
            "reason": "index_dir_missing",
            "expected_rom_sha256": expected_rom_sha256.lower(),
            "observed_rom_sha256": observed_sha,
            "sources": {},
        }

    sources: Dict[str, dict] = {}
    ram_to_obd: Dict[int, List[dict]] = defaultdict(list)
    ram_to_cid: Dict[int, List[dict]] = defaultdict(list)
    ram_to_dtc: Dict[int, List[dict]] = defaultdict(list)
    func_to_dtc: Dict[int, List[dict]] = defaultdict(list)
    func_to_mmio: Dict[int, List[dict]] = defaultdict(list)
    func_to_gbr: Dict[int, List[dict]] = defaultdict(list)
    rom_to_obd_const: Dict[int, List[dict]] = defaultdict(list)
    rom_to_cid_entry: Dict[int, List[dict]] = defaultdict(list)

    meta, obd_rows = _read_tsv_with_meta(idx_path / "obd_mode01_pid_map.tsv")
    sources["obd_mode01_pid_map"] = meta
    for r in obd_rows:
        pid = (r.get("pid_hex") or "").strip()
        name = (r.get("sae_name") or "").strip()
        unit = (r.get("unit") or "").strip()
        formula = (r.get("sae_formula") or "").strip()
        rec = {"pid_hex": pid, "sae_name": name, "unit": unit, "sae_formula": formula}
        seen_rams: Set[int] = set()
        for col in ("kline_ram_sources", "can_ram_sources"):
            txt = r.get(col) or ""
            for m in _RAM_TOKEN_RE.finditer(txt):
                ea = int(m.group(0), 16)
                if ea not in seen_rams:
                    seen_rams.add(ea)
                    ram_to_obd[ea].append(rec)
        seen_roms: Set[int] = set()
        for m in _ROM_CONST_TOKEN_RE.finditer(r.get("rom_constants") or ""):
            rom_ea = int(m.group(1), 16)
            if rom_ea not in seen_roms:
                seen_roms.add(rom_ea)
                rom_to_obd_const[rom_ea].append(rec)

    meta, cid_rows = _read_tsv_with_meta(idx_path / "consult_mode22_pid_map.tsv")
    sources["consult_mode22_pid_map"] = meta
    for r in cid_rows:
        cid = (r.get("cid_hex") or "").strip()
        m01 = (r.get("mode01_cross_match") or "").strip()
        fmt = (r.get("handler_format") or "").strip()
        p1_space = (r.get("ptr1_space") or "").strip().upper()
        rec = {"cid_hex": cid, "mode01_cross_match": m01, "handler_format": fmt}
        for col in ("ptr1_addr", "ptr2_addr"):
            raw_v = (r.get(col) or "").strip()
            ea = _parse_hex_opt(raw_v)
            if ea is None:
                continue
            if _RAM_LO <= ea <= _RAM_HI:
                ram_to_cid[ea].append(rec)
            elif col == "ptr1_addr" and "ROM" in p1_space:
                rom_to_cid_entry[ea].append(rec)

    meta, dtc_rows = _read_tsv_with_meta(idx_path / "dtc_198_and_writers.tsv")
    sources["dtc_198_and_writers"] = meta
    for r in dtc_rows:
        pcode = (r.get("pcode") or "").strip()
        akind = (r.get("access_kind") or "").strip()
        rec = {"pcode": pcode, "access_kind": akind, "via": (r.get("via") or "").strip()}
        t_ram = _parse_hex_opt(r.get("target_ram"))
        if t_ram is not None and _RAM_LO <= t_ram <= _RAM_HI:
            ram_to_dtc[t_ram].append(rec)
        f_ea = _parse_sub_addr(r.get("function"))
        if f_ea is not None:
            func_to_dtc[f_ea].append(rec)

    meta, mmio_rows = _read_tsv_with_meta(idx_path / "sh7058_mmio_census.tsv")
    sources["sh7058_mmio_census"] = meta
    for r in mmio_rows:
        sym = (r.get("ida_symbol") or "").strip()
        subsys = (r.get("subsystem") or "").strip()
        mmio_addr = (r.get("mmio_addr") or "").strip()
        sample_sites = r.get("sample_sites") or ""
        seen_funcs: Set[int] = set()
        for m in re.finditer(r"sub_([0-9A-Fa-f]{1,8})", sample_sites):
            f_ea = int(m.group(1), 16)
            if f_ea not in seen_funcs:
                seen_funcs.add(f_ea)
                func_to_mmio[f_ea].append(
                    {"mmio_addr": mmio_addr, "symbol": sym, "subsystem": subsys}
                )

    meta, gbr_rows = _read_tsv_with_meta(idx_path / "function_gbr_map.tsv")
    sources["function_gbr_map"] = meta
    for r in gbr_rows:
        f_ea = _parse_sub_addr(r.get("function"))
        base = _parse_hex_opt(r.get("gbr_base"))
        if f_ea is not None and base is not None:
            func_to_gbr[f_ea].append(
                {
                    "gbr_base": base,
                    "gbr_hex": _hex(base, 8 if base >= 0x100000 else 5),
                    "space": (r.get("space") or "").strip(),
                    "pc": _parse_hex_opt(r.get("pc")),
                }
            )

    avail_count = sum(1 for m in sources.values() if m["status"] == "available")
    return {
        "status": "available" if avail_count > 0 else "unavailable",
        "reason": "ok" if avail_count > 0 else "no_index_files_found",
        "expected_rom_sha256": expected_rom_sha256.lower(),
        "observed_rom_sha256": observed_sha,
        "sources": sources,
        "ram_to_obd": dict(ram_to_obd),
        "ram_to_cid": dict(ram_to_cid),
        "ram_to_dtc": dict(ram_to_dtc),
        "func_to_dtc": dict(func_to_dtc),
        "func_to_mmio": dict(func_to_mmio),
        "func_to_gbr": dict(func_to_gbr),
        "rom_to_obd_const": dict(rom_to_obd_const),
        "rom_to_cid_entry": dict(rom_to_cid_entry),
    }


def _dedup_dicts(items: Sequence[dict]) -> List[dict]:
    out: List[dict] = []
    seen: Set[str] = set()
    for item in items:
        key = json.dumps(item, sort_keys=True)
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out


def join_index_semantics(
    *,
    index_tables: Optional[Mapping[str, Any]],
    ram_reads: Sequence[int] = (),
    ram_writes: Sequence[int] = (),
    func_ea: Optional[int] = None,
    rom_ea: Optional[int] = None,
    ram_snapshot_aliases: Optional[Mapping[str, Any]] = None,
) -> dict:
    """Attach non-authoritative INDEX PID/DTC/MMIO joins for traced RAM/func/ROM EAs."""
    if not index_tables or index_tables.get("status") != "available":
        return {
            "status": "unavailable",
            "reason": index_tables.get("reason") if index_tables else "not_supplied",
            "evidence_class": "index_pid_join",
            "is_target_proof": False,
        }

    dst_to_src: Mapping[int, dict] = (
        (ram_snapshot_aliases or {}).get("dst_to_src")
        or index_tables.get("ram_snapshot_dst_to_src")
        or {}
    )
    src_to_dsts: Mapping[int, Sequence[dict]] = (
        (ram_snapshot_aliases or {}).get("src_to_dsts")
        or index_tables.get("ram_snapshot_src_to_dsts")
        or {}
    )

    def _expand_ram_aliases(ea: int) -> List[Tuple[int, Optional[str]]]:
        seen = {ea}
        ordered: List[Tuple[int, Optional[str]]] = [(ea, None)]
        cur = ea
        for _ in range(3):
            link = dst_to_src.get(cur)
            if not link:
                break
            src_ea = int(link["src_ea"])
            if src_ea in seen:
                break
            seen.add(src_ea)
            ordered.append((src_ea, f"{_hex(cur, 8)}<-{_hex(src_ea, 8)}"))
            cur = src_ea
        for link in src_to_dsts.get(ea, ()):
            d_ea = int(link["dst_ea"])
            if d_ea not in seen:
                seen.add(d_ea)
                ordered.append((d_ea, f"{_hex(ea, 8)}->{_hex(d_ea, 8)}"))
        return ordered

    ram_to_obd = index_tables.get("ram_to_obd", {})
    ram_to_cid = index_tables.get("ram_to_cid", {})
    ram_to_dtc = index_tables.get("ram_to_dtc", {})
    func_to_dtc = index_tables.get("func_to_dtc", {})
    func_to_mmio = index_tables.get("func_to_mmio", {})
    rom_to_obd = index_tables.get("rom_to_obd_const", {})
    rom_to_cid = index_tables.get("rom_to_cid_entry", {})

    query_obd: List[dict] = []
    query_cid: List[dict] = []
    query_dtc: List[dict] = []
    snapshot_read_links: List[dict] = []
    for ea in ram_reads:
        hx = _hex(ea, 8)
        for cand_ea, via_alias in _expand_ram_aliases(ea):
            if via_alias is not None:
                snapshot_read_links.append({"ram_ea": hx, "alias_ea": _hex(cand_ea, 8), "path": via_alias})
            extra = {"via_snapshot_alias": via_alias} if via_alias is not None else {}
            for rec in ram_to_obd.get(cand_ea, ()):
                query_obd.append({"ram_ea": hx, **extra, **rec})
            for rec in ram_to_cid.get(cand_ea, ()):
                query_cid.append({"ram_ea": hx, **extra, **rec})
            for rec in ram_to_dtc.get(cand_ea, ()):
                query_dtc.append({"ram_ea": hx, **extra, **rec})

    dest_obd: List[dict] = []
    dest_cid: List[dict] = []
    dest_dtc: List[dict] = []
    snapshot_write_links: List[dict] = []
    for ea in ram_writes:
        hx = _hex(ea, 8)
        for cand_ea, via_alias in _expand_ram_aliases(ea):
            if via_alias is not None:
                snapshot_write_links.append({"ram_ea": hx, "alias_ea": _hex(cand_ea, 8), "path": via_alias})
            extra = {"via_snapshot_alias": via_alias} if via_alias is not None else {}
            for rec in ram_to_obd.get(cand_ea, ()):
                dest_obd.append({"ram_ea": hx, **extra, **rec})
            for rec in ram_to_cid.get(cand_ea, ()):
                dest_cid.append({"ram_ea": hx, **extra, **rec})
            for rec in ram_to_dtc.get(cand_ea, ()):
                dest_dtc.append({"ram_ea": hx, **extra, **rec})

    fn_dtcs = _dedup_dicts(func_to_dtc.get(func_ea, ()) if func_ea is not None else ())
    fn_mmios = _dedup_dicts(func_to_mmio.get(func_ea, ()) if func_ea is not None else ())
    rom_obd = _dedup_dicts(rom_to_obd.get(rom_ea, ()) if rom_ea is not None else ())
    rom_cid = _dedup_dicts(rom_to_cid.get(rom_ea, ()) if rom_ea is not None else ())

    out = {
        "status": "available",
        "evidence_class": "index_pid_join",
        "is_target_proof": False,
        "query_obd_pids": _dedup_dicts(query_obd),
        "query_consult_cids": _dedup_dicts(query_cid),
        "query_dtc_slots": _dedup_dicts(query_dtc),
        "dest_obd_pids": _dedup_dicts(dest_obd),
        "dest_consult_cids": _dedup_dicts(dest_cid),
        "dest_dtc_slots": _dedup_dicts(dest_dtc),
        "function_dtcs": fn_dtcs,
        "function_mmios": fn_mmios,
        "rom_obd_consts": rom_obd,
        "rom_consult_entries": rom_cid,
    }
    if snapshot_read_links or snapshot_write_links:
        out["snapshot_alias_links"] = _dedup_dicts(snapshot_read_links + snapshot_write_links)
    return out



def load_axis_query_register(
    path: Optional[Path],
    *,
    expected_rom_sha256: str,
    helper_axis_crosswalk_path: Optional[Path] = Path("EVIDENCE/EL19A_HELPER_AXIS_QUERY_MULTIPLIER_CROSSWALK_V3.tsv"),
    expected_helper_axis_crosswalk_blob_sha1: Optional[str] = "39b39c3479a7c0cfac2449f687081e95ffa3332b",
) -> dict:
    """Load the pinned, dimension-specific V3 axis/query register for one exact target ROM.

    The register is descriptive evidence, not target proof. Rows are accepted only when
    their target ROM SHA-256 matches the decoded input. Exact call PCs are indexed;
    prose/range placeholders remain in the register but are not guessed into a call.
    """
    if path is None:
        return {"status": "disabled", "rows": [], "row_count": 0, "target_mismatch_rows": 0}
    if not path.is_file():
        return {"status": "unavailable", "reason": "register_file_not_found", "path": str(path), "rows": [], "row_count": 0, "target_mismatch_rows": 0}

    required = {
        "map_address", "dimension", "call_pc_or_range", "reader_variant",
        "axis_address_or_grid", "axis_source_kind", "query_operand",
        "query_transform", "lookup_contract", "physical_domain_status",
        "supported_physical_conversion", "target_rom_sha256",
        "producer_lineage_status", "confidence", "unresolved_boundary",
    }
    accepted: List[dict] = []
    target_mismatch_rows = 0
    non_callsite_rows = 0
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        missing = sorted(required - set(reader.fieldnames or []))
        if missing:
            return {"status": "invalid_schema", "reason": "missing_columns", "missing_columns": missing, "path": str(path), "rows": [], "row_count": 0, "target_mismatch_rows": 0}
        for source_row in reader:
            row = dict(source_row)
            row_hash = (row.get("target_rom_sha256") or "").strip().lower()
            if row_hash != expected_rom_sha256.lower():
                target_mismatch_rows += 1
                continue
            call_text = (row.get("call_pc_or_range") or "").strip()
            call_match = re.fullmatch(r"(?:0x)?([0-9a-fA-F]{4,8})", call_text, flags=re.IGNORECASE)
            if not call_match:
                non_callsite_rows += 1
                continue
            row["_map_ea"] = int(row["map_address"], 16)
            row["_call_pc"] = int(call_match.group(1), 16)
            row["_dimension"] = (row.get("dimension") or "").strip().upper()
            source_class = (row.get("map_source_class") or "").strip().upper()
            row["_non_target_source_only"] = (
                source_class.startswith("DEFINITION_XML_ONLY")
                or (row.get("map_id") or "").strip().upper().startswith("SRC-")
            )
            row["_target_supplemental"] = source_class == "TARGET_SUPPLEMENTAL_FND"
            row["reader_multiplier"] = None
            row["reader_multiplier_evidence"] = None
            row["helper_axis_crosswalk_disposition"] = "not_joined"
            row["evidence_class"] = "axis_query_register"
            row["is_target_proof"] = False
            accepted.append(row)

    crosswalk_status = "unavailable"
    crosswalk_rows = 0
    crosswalk_key_matches = 0
    crosswalk_excluded_non_target = 0
    crosswalk_mismatch = 0
    if helper_axis_crosswalk_path is not None and helper_axis_crosswalk_path.is_file():
        raw_crosswalk = helper_axis_crosswalk_path.read_bytes()
        git_blob_sha1 = hashlib.sha1(
            f"blob {len(raw_crosswalk)}\0".encode("ascii") + raw_crosswalk
        ).hexdigest()
        if expected_helper_axis_crosswalk_blob_sha1 and git_blob_sha1 != expected_helper_axis_crosswalk_blob_sha1:
            crosswalk_status = "pinned_blob_mismatch"
        else:
            crosswalk_status = "available"
            with helper_axis_crosswalk_path.open("r", encoding="utf-8-sig", newline="") as handle:
                crosswalk_reader = csv.DictReader(handle, delimiter="\t")
                crosswalk_required = {"map_address", "dimension", "call_pc", "helper_axis_multiplier", "helper_axis_expression"}
                if not crosswalk_required.issubset(set(crosswalk_reader.fieldnames or [])):
                    crosswalk_status = "invalid_schema"
                else:
                    by_key: Dict[Tuple[int, int, str], dict] = {}
                    for cw in crosswalk_reader:
                        pc_text = (cw.get("call_pc") or "").strip()
                        pc_match = re.fullmatch(r"(?:0x)?([0-9a-fA-F]{4,8})", pc_text, flags=re.IGNORECASE)
                        if not pc_match:
                            continue
                        key = (int(cw["map_address"], 16), int(pc_match.group(1), 16), (cw.get("dimension") or "").strip().upper())
                        by_key[key] = cw
                    has_profile_flag = "helper_profile_present" in set(crosswalk_reader.fieldnames or [])
                    for row in accepted:
                        key = (row["_map_ea"], row["_call_pc"], row["_dimension"])
                        cw = by_key.get(key)
                        if not cw:
                            crosswalk_mismatch += 1
                            continue
                        crosswalk_key_matches += 1
                        if row.get("_non_target_source_only"):
                            crosswalk_excluded_non_target += 1
                            row["helper_axis_crosswalk_disposition"] = "excluded_non_target_source_only"
                            continue
                        mult_text = (cw.get("helper_axis_multiplier") or "").strip()
                        profile_text = (cw.get("helper_profile_present") or "").strip().lower()
                        profile_present = profile_text not in {"false", "0", "no"} if has_profile_flag else True
                        multiplier = int(mult_text) if profile_present and mult_text in {"1", "4", "16"} else None
                        row["reader_multiplier"] = multiplier
                        row["reader_multiplier_evidence"] = cw.get("helper_axis_expression")
                        row["helper_profile"] = cw.get("helper_mode")
                        row["helper_axis_expression"] = cw.get("helper_axis_expression")
                        row["query_domain_status"] = cw.get("query_domain_status")
                        row["query_domain_unit"] = cw.get("query_domain_unit")
                        row["query_domain_formula"] = cw.get("query_domain_formula")
                        row["physical_display_formula"] = cw.get("physical_display_formula")
                        row["map_reader_conversion"] = cw.get("map_reader_conversion")
                        row["helper_axis_crosswalk_disposition"] = (
                            "matched_helper_profile" if profile_present else "no_exact_helper_profile"
                        )
                        crosswalk_rows += 1
    else:
        crosswalk_status = "file_not_found"

    multiplier_counts = {"1": 0, "4": 0, "16": 0, "unresolved": 0}
    for row in accepted:
        if row.get("_non_target_source_only"):
            continue
        multiplier = row.get("reader_multiplier")
        key = str(multiplier) if multiplier in (1, 4, 16) else "unresolved"
        multiplier_counts[key] += 1

    by_call: Dict[Tuple[int, int], List[dict]] = defaultdict(list)
    target_by_call: Dict[Tuple[int, int], List[dict]] = defaultdict(list)
    for row in accepted:
        key = (row["_call_pc"], row["_map_ea"])
        by_call[key].append(row)
        if not row.get("_non_target_source_only"):
            target_by_call[key].append(row)
    non_target_source_rows = sum(1 for row in accepted if row.get("_non_target_source_only"))
    target_supplemental_rows = sum(1 for row in accepted if row.get("_target_supplemental"))
    return {
        "status": "available" if accepted else ("target_hash_mismatch" if target_mismatch_rows else "no_exact_callsite_rows"),
        "path": str(path),
        "row_count": len(accepted),
        "target_exact_row_count": len(accepted) - non_target_source_rows,
        "non_target_source_rows": non_target_source_rows,
        "target_supplemental_rows": target_supplemental_rows,
        "target_mismatch_rows": target_mismatch_rows,
        "non_callsite_rows": non_callsite_rows,
        "call_map_pair_count": len(by_call),
        "target_call_map_pair_count": len(target_by_call),
        "helper_axis_crosswalk_status": crosswalk_status,
        "helper_axis_crosswalk_rows_key_matched": crosswalk_key_matches,
        "helper_axis_crosswalk_rows_matched": crosswalk_rows,
        "helper_axis_crosswalk_rows_excluded_non_target": crosswalk_excluded_non_target,
        "helper_axis_crosswalk_unmatched_rows": crosswalk_mismatch,
        "helper_axis_multiplier_counts": multiplier_counts,
        "by_call_map": dict(by_call),
        "rows": accepted,
        "evidence_class": "axis_query_register",
        "is_target_proof": False,
    }


def attach_axis_query_register(
    calls: Sequence[dict],
    register: Mapping[str, Any],
) -> dict:
    """Attach exact map+callsite X/Y register rows without promoting physical units."""
    matched_rows = 0
    matched_calls = 0
    for call in calls:
        map_ea = call.get("table")
        call_pc = call.get("call_pc")
        rows = []
        if isinstance(map_ea, int) and isinstance(call_pc, int):
            rows = list(register.get("by_call_map", {}).get((call_pc, map_ea), ()))
        if rows:
            matched_calls += 1
            matched_rows += len(rows)
            call["axis_query_register"] = {
                "status": "matched_exact_map_and_callsite",
                "rows": rows,
                "evidence_class": "axis_query_register",
                "is_target_proof": False,
            }
        else:
            call["axis_query_register"] = {
                "status": "no_exact_map_and_callsite_row",
                "rows": [],
                "evidence_class": "axis_query_register",
                "is_target_proof": False,
            }
    return {
        "status": register.get("status", "unavailable"),
        "row_count": register.get("row_count", 0),
        "target_mismatch_rows": register.get("target_mismatch_rows", 0),
        "non_callsite_rows": register.get("non_callsite_rows", 0),
        "helper_axis_crosswalk_status": register.get("helper_axis_crosswalk_status", "unavailable"),
        "target_exact_row_count": register.get("target_exact_row_count", register.get("row_count", 0)),
        "non_target_source_rows": register.get("non_target_source_rows", 0),
        "target_supplemental_rows": register.get("target_supplemental_rows", 0),
        "target_call_map_pair_count": register.get("target_call_map_pair_count", register.get("call_map_pair_count", 0)),
        "helper_axis_crosswalk_rows_key_matched": register.get("helper_axis_crosswalk_rows_key_matched", register.get("helper_axis_crosswalk_rows_matched", 0)),
        "helper_axis_crosswalk_rows_matched": register.get("helper_axis_crosswalk_rows_matched", 0),
        "helper_axis_crosswalk_rows_excluded_non_target": register.get("helper_axis_crosswalk_rows_excluded_non_target", 0),
        "helper_axis_crosswalk_unmatched_rows": register.get("helper_axis_crosswalk_unmatched_rows", 0),
        "helper_axis_multiplier_counts": register.get("helper_axis_multiplier_counts", {"1": 0, "4": 0, "16": 0, "unresolved": 0}),
        "matched_call_count": matched_calls,
        "matched_row_count": matched_rows,
        "target_rows_not_attached_to_lookup_calls": max(0, register.get("target_exact_row_count", register.get("row_count", 0)) - matched_rows),
        "non_target_source_rows_not_attached": register.get("non_target_source_rows", 0),
        "is_target_proof": False,
    }


# ---------------------------------------------------------------------------
# 2. Pure-Binary SH-2 Function, Literal-Pool, and GBR/RAM Flow Extractor
# ---------------------------------------------------------------------------


def _mark_pool_range(pool_pcs: Set[int], ea: int, width_bytes: int, limit_hi: int) -> None:
    if ea < 0 or ea + width_bytes > limit_hi:
        return
    for off in range(0, width_bytes, 2):
        pool_pcs.add(ea + off)


def _decode_reg_step(
    rom: bytes,
    pc: int,
    word: int,
    regs: Dict[int, Optional[int]],
    gbr_base: Optional[int],
    pool_pcs: Set[int],
    fn_end: int,
) -> Tuple[Optional[int], List[dict], List[dict], List[dict]]:
    """Advance register/GBR tracking across one SH-2 word inside a function.

    Returns ``(new_gbr_base, ram_reads, ram_writes, cal_refs)``.
    """
    ram_reads: List[dict] = []
    ram_writes: List[dict] = []
    cal_refs: List[dict] = []
    f = decode_instruction(word)
    top, n, m, imm8 = f.top, f.n, f.m, f.imm8

    if top == 0xD:  # mov.l @(d,PC), rN
        ea = (pc & ~3) + 4 + imm8 * 4
        if ea + 4 <= len(rom):
            if pc < ea < fn_end:
                _mark_pool_range(pool_pcs, ea, 4, len(rom))
            val = u32(rom, ea)
            regs[n] = val
            cal_refs.append({"pc": pc, "ea": val, "load_form": "mov.l", "reg": n, "pool_ea": ea})
    elif top == 0x9:  # mov.w @(d,PC), rN
        ea = pc + 4 + imm8 * 2
        if ea + 2 <= len(rom):
            if pc < ea < fn_end:
                _mark_pool_range(pool_pcs, ea, 2, len(rom))
            val = s16(rom, ea) & 0xFFFFFFFF
            regs[n] = val
            cal_refs.append({"pc": pc, "ea": val, "load_form": "mov.w", "reg": n, "pool_ea": ea})
    elif top == 0xE:  # mov #imm, rN
        regs[n] = s8(imm8) & 0xFFFFFFFF
    elif top == 0x7:  # add #imm, rN
        if regs.get(n) is not None:
            regs[n] = (regs[n] + s8(imm8)) & 0xFFFFFFFF
    elif (word & 0xF00F) == 0x6003:  # mov Rm, Rn
        regs[n] = regs.get(m)
    elif (word & 0xF00F) == 0x600C:  # extu.b Rm, Rn
        regs[n] = (regs[m] & 0xFF) if regs.get(m) is not None else None
    elif (word & 0xF00F) == 0x600D:  # extu.w Rm, Rn
        regs[n] = (regs[m] & 0xFFFF) if regs.get(m) is not None else None
    elif (word & 0xF00F) == 0x600E:  # exts.b Rm, Rn
        regs[n] = (s8(regs[m] & 0xFF) & 0xFFFFFFFF) if regs.get(m) is not None else None
    elif (word & 0xF00F) == 0x600F:  # exts.w Rm, Rn
        if regs.get(m) is not None:
            v16 = regs[m] & 0xFFFF
            regs[n] = ((v16 - 65536) if v16 >= 32768 else v16) & 0xFFFFFFFF
        else:
            regs[n] = None
    elif (word & 0xF0FF) == 0x401E:  # ldc rN, gbr
        if regs.get(n) is not None:
            gbr_base = regs[n]
    elif (word & 0xFF00) in (0xC400, 0xC500, 0xC600):  # mov.[bwl] @(d,gbr), r0
        if gbr_base is not None:
            w_op = word & 0xFF00
            width, scale = {0xC400: ("b", 1), 0xC500: ("w", 2), 0xC600: ("l", 4)}[w_op]
            ea = (gbr_base + imm8 * scale) & 0xFFFFFFFF
            if _RAM_LO <= ea <= _RAM_HI:
                ram_reads.append({"pc": pc, "ram_ea": ea, "width": width, "mode": "gbr", "dst_reg": 0})
        regs[0] = None
    elif (word & 0xFF00) in (0xC000, 0xC100, 0xC200):  # mov.[bwl] r0, @(d,gbr)
        if gbr_base is not None:
            w_op = word & 0xFF00
            width, scale = {0xC000: ("b", 1), 0xC100: ("w", 2), 0xC200: ("l", 4)}[w_op]
            ea = (gbr_base + imm8 * scale) & 0xFFFFFFFF
            if _RAM_LO <= ea <= _RAM_HI:
                ram_writes.append({"pc": pc, "ram_ea": ea, "width": width, "mode": "gbr", "src_reg": 0})
    elif (word & 0xFF00) in (0xCC00, 0xCD00, 0xCE00, 0xCF00):  # tst/and/or/xor #imm, @(r0,gbr)
        if gbr_base is not None and regs.get(0) is not None and regs[0] < 0x1000:
            ea = (gbr_base + regs[0]) & 0xFFFFFFFF
            if _RAM_LO <= ea <= _RAM_HI:
                op_name = {0xCC00: "tst_b", 0xCD00: "and_b", 0xCE00: "or_b", 0xCF00: "xor_b"}[word & 0xFF00]
                rec = {"pc": pc, "ram_ea": ea, "width": "b", "mode": f"gbr_r0_{op_name}", "mask": imm8}
                ram_reads.append(rec)
                if (word & 0xFF00) != 0xCC00:
                    ram_writes.append({"pc": pc, "ram_ea": ea, "width": "b", "mode": f"gbr_r0_{op_name}", "src_reg": None})
    elif (word & 0xF00F) in (0x6000, 0x6001, 0x6002):  # mov.[bwl] @Rm, Rn
        base = regs.get(m)
        if base is not None and _RAM_LO <= base <= _RAM_HI:
            width = {0: "b", 1: "w", 2: "l"}[word & 0xF]
            ram_reads.append({"pc": pc, "ram_ea": base, "width": width, "mode": "direct", "dst_reg": n})
        regs[n] = None
    elif (word & 0xFF00) in (0x8400, 0x8500):  # mov.b/w @(d, Rm), r0
        base = regs.get(m)
        disp = word & 0xF
        if base is not None:
            width, scale = ("b", 1) if (word & 0xFF00) == 0x8400 else ("w", 2)
            ea = (base + disp * scale) & 0xFFFFFFFF
            if _RAM_LO <= ea <= _RAM_HI:
                ram_reads.append({"pc": pc, "ram_ea": ea, "width": width, "mode": "disp", "dst_reg": 0})
        regs[0] = None
    elif top == 0x5:  # mov.l @(d*4, Rm), Rn
        base = regs.get(m)
        disp = word & 0xF
        if base is not None:
            ea = (base + disp * 4) & 0xFFFFFFFF
            if _RAM_LO <= ea <= _RAM_HI:
                ram_reads.append({"pc": pc, "ram_ea": ea, "width": "l", "mode": "disp", "dst_reg": n})
        regs[n] = None
    elif (word & 0xF00F) in (0x2000, 0x2001, 0x2002):  # mov.[bwl] Rm, @Rn
        base = regs.get(n)
        if base is not None and _RAM_LO <= base <= _RAM_HI:
            width = {0: "b", 1: "w", 2: "l"}[word & 0xF]
            ram_writes.append({"pc": pc, "ram_ea": base, "width": width, "mode": "direct", "src_reg": m})
    elif (word & 0xFF00) in (0x8000, 0x8100):  # mov.b/w r0, @(d, Rm)
        base = regs.get(m)
        disp = word & 0xF
        if base is not None:
            width, scale = ("b", 1) if (word & 0xFF00) == 0x8000 else ("w", 2)
            ea = (base + disp * scale) & 0xFFFFFFFF
            if _RAM_LO <= ea <= _RAM_HI:
                ram_writes.append({"pc": pc, "ram_ea": ea, "width": width, "mode": "disp", "src_reg": 0})
    elif top == 0x1:  # mov.l Rm, @(d*4, Rn)
        base = regs.get(n)
        disp = word & 0xF
        if base is not None:
            ea = (base + disp * 4) & 0xFFFFFFFF
            if _RAM_LO <= ea <= _RAM_HI:
                ram_writes.append({"pc": pc, "ram_ea": ea, "width": "l", "mode": "disp", "src_reg": m})
    elif top == 0xB or (word & 0xF0FF) == 0x400B:  # bsr / jsr @rN
        for r in range(8):
            regs[r] = None
    elif (word & 0xF0FF) in (0x0023, 0x4008, 0x4018, 0x4028):
        regs[n] = None
    elif top in (0x2, 0x3, 0x6):
        # Conservative invalidation for instructions writing Rn via ALU ops
        if top == 0x3 and (word & 0xF) in (0x8, 0xA, 0xB, 0xC, 0xE, 0xF):
            regs[n] = None
        elif top == 0x6 and (word & 0xF) not in (0x3, 0xC, 0xD, 0xE, 0xF):
            regs[n] = None

    return gbr_base, ram_reads, ram_writes, cal_refs


def extract_binary_function_contexts(
    rom: bytes,
    *,
    scan_start: Optional[int] = None,
    helpers: Optional[Mapping[int, HelperSpec]] = None,
    max_func_bytes: int = 0x8000,
) -> Tuple[Dict[int, dict], Set[int]]:
    """Recover literal-pool-filtered function boundaries, GBR bases, and RAM R/W maps.

    Returns ``(func_contexts_by_start, all_literal_pool_pcs)``.
    """
    if helpers is None:
        helpers = discover_helpers(rom)
    if scan_start is None:
        scan_start, _, _ = infer_layout(rom, helpers)

    prologues = [
        pc for pc in range(scan_start, len(rom) - 2, 2)
        if u16(rom, pc) in _PROLOGUE_WORDS
    ]
    func_contexts: Dict[int, dict] = {}
    all_pool_pcs: Set[int] = set()

    for idx, fn_start in enumerate(prologues):
        next_pro = prologues[idx + 1] if idx + 1 < len(prologues) else len(rom) - 2
        fn_end = min(fn_start + max_func_bytes, next_pro, len(rom) - 2)
        regs: Dict[int, Optional[int]] = {i: None for i in range(16)}
        gbr_base: Optional[int] = None
        gbr_bases: List[int] = []
        pool_pcs: Set[int] = set()
        ram_reads: List[dict] = []
        ram_writes: List[dict] = []
        cal_refs: List[dict] = []
        sub_calls: List[dict] = []
        norm_words: List[int] = []
        ff_run = 0
        actual_end = fn_end
        opcode_hist: Counter = Counter()
        branch_counts: Dict[str, int] = {"bra": 0, "bsr": 0, "jsr": 0, "cond": 0, "rts": 0}

        for pc in range(fn_start, fn_end, 2):
            if pc in pool_pcs:
                all_pool_pcs.add(pc)
                ff_run = 0
                continue
            w = u16(rom, pc)
            if w == 0xFFFF:
                ff_run += 1
                if ff_run >= 16:
                    actual_end = pc - (ff_run - 1) * 2
                    break
            else:
                ff_run = 0
            new_gbr, reads, writes, cals = _decode_reg_step(rom, pc, w, regs, gbr_base, pool_pcs, fn_end)
            if new_gbr is not None and new_gbr != gbr_base:
                gbr_base = new_gbr
                if new_gbr not in gbr_bases:
                    gbr_bases.append(new_gbr)
            ram_reads.extend(reads)
            ram_writes.extend(writes)
            cal_refs.extend(cals)

            top = w >> 12
            opcode_hist[top] += 1
            if top == 0xB:
                branch_counts["bsr"] += 1
                sub_calls.append({"pc": pc, "form": "bsr", "target": branch_target(pc, w)})
            elif (w & 0xF0FF) == 0x400B:
                branch_counts["jsr"] += 1
                rn = (w >> 8) & 0xF
                sub_calls.append({"pc": pc, "form": "jsr", "target": regs.get(rn)})
            elif top == 0xA:
                branch_counts["bra"] += 1
            elif top == 0x8:
                branch_counts["cond"] += 1
            elif w == 0x000B:
                branch_counts["rts"] += 1

            # Normalized opcode word (zero out PC-relative literal displacement)
            norm_words.append((w & 0xFF00) if top in (0xD, 0x9) else w)

        if actual_end < fn_end and ff_run >= 16:
            trim = ff_run - 1
            if trim > 0 and len(norm_words) >= trim:
                del norm_words[-trim:]
        all_pool_pcs.update(pool_pcs)
        shape_sig = hashlib.sha256(
            b"".join(struct.pack(">H", nw) for nw in norm_words)
        ).hexdigest()
        func_contexts[fn_start] = {
            "func_ea": fn_start,
            "func_hex": _hex(fn_start),
            "end_pc": actual_end,
            "byte_length": actual_end - fn_start,
            "insn_count": len(norm_words),
            "pool_byte_count": len(pool_pcs) * 2,
            "gbr_bases": gbr_bases,
            "gbr_bases_hex": [_hex(g, 8 if g >= 0x100000 else 5) for g in gbr_bases],
            "ram_reads": ram_reads,
            "ram_writes": ram_writes,
            "unique_ram_reads": sorted({r["ram_ea"] for r in ram_reads}),
            "unique_ram_writes": sorted({r["ram_ea"] for r in ram_writes}),
            "cal_refs": cal_refs,
            "sub_calls": sub_calls,
            "code_shape_sha256": shape_sig,
            "opcode_histogram": {f"{k:X}": v for k, v in sorted(opcode_hist.items())},
            "branch_counts": dict(branch_counts),
        }

    return func_contexts, all_pool_pcs


def _is_ram_copy_helper(rom: bytes, target: Optional[int]) -> bool:
    """Return True when `target` begins with a pure-binary SH-2 memcpy/block-copy pattern."""
    if target is None or target < 0x200 or target + 16 > len(rom):
        return False
    words = [u16(rom, target + off) for off in range(0, min(72, len(rom) - target), 2)]
    has_byte_src = 0x6024 in words or 0x6124 in words or 0x6025 in words or 0x6026 in words
    has_r1_store = any((w & 0xFF0F) in (0x2100, 0x2101, 0x2102) or (w & 0xFFF0) in (0x8010, 0x8110, 0x1100) for w in words)
    has_braf = any((w & 0xF0FF) == 0x0023 for w in words)
    has_r2_disp_load = any((w & 0xF0F0) == 0x5020 for w in words)
    has_r1_disp_store = any((w & 0xFF00) == 0x1100 for w in words)
    return (has_byte_src and has_r1_store) or (has_braf and has_r2_disp_load and has_r1_disp_store)


def detect_ram_snapshot_aliases(
    rom: bytes,
    func_contexts: Mapping[int, dict],
    *,
    pool_pcs: Optional[Set[int]] = None,
    max_block_bytes: int = 1024,
) -> dict:
    """Detect RAM-to-RAM snapshot block copies and scalar mirrors across functions.

    Executes SH-2 branch/call delay slots before reading block-copy call arguments
    ``(R2=src_ram, R1=dst_ram, R0=len_bytes)`` when calling verified RAM-copy helpers,
    plus single-instruction scalar RAM-to-RAM copies via GBR or base registers.
    """
    pool_set = pool_pcs or set()
    copy_helper_cache: Dict[int, bool] = {}
    block_copies: List[dict] = []
    scalar_copies: List[dict] = []
    dst_to_src: Dict[int, dict] = {}
    src_to_dsts: Dict[int, List[dict]] = defaultdict(list)

    for fn_ea, fc in sorted(func_contexts.items()):
        fn_end = int(fc["end_pc"])
        regs: Dict[int, Any] = {i: None for i in range(16)}
        gbr: Optional[int] = None

        def _step(step_pc: int) -> None:
            nonlocal gbr
            if step_pc >= fn_end or step_pc in pool_set:
                return
            w = u16(rom, step_pc)
            f = decode_instruction(w)
            top, n, m, imm8 = f.top, f.n, f.m, f.imm8
            d4 = w & 0xF

            if top == 0xE:
                regs[n] = s8(imm8) & 0xFFFFFFFF
            elif top == 0x7:
                if isinstance(regs.get(n), int):
                    regs[n] = (regs[n] + s8(imm8)) & 0xFFFFFFFF
            elif top == 0x9:
                ea = step_pc + 4 + imm8 * 2
                if ea + 2 <= len(rom):
                    regs[n] = s16(rom, ea) & 0xFFFFFFFF
            elif top == 0xD:
                ea = ((step_pc + 4) & ~3) + imm8 * 4
                if ea + 4 <= len(rom):
                    regs[n] = u32(rom, ea)
            elif (w & 0xF0FF) == 0x401E:
                if isinstance(regs.get(n), int):
                    gbr = regs[n]
            elif top == 0x4:
                lo = w & 0xFF
                if isinstance(regs.get(n), int):
                    shifts = {0x00: 1, 0x08: 2, 0x18: 8, 0x28: 16}
                    rshifts = {0x01: 1, 0x09: 2, 0x19: 8, 0x29: 16}
                    if lo in shifts:
                        regs[n] = (regs[n] << shifts[lo]) & 0xFFFFFFFF
                    elif lo in rshifts:
                        regs[n] = (regs[n] >> rshifts[lo]) & 0xFFFFFFFF
            elif top == 0x3:
                sub = w & 0xF
                if sub == 0xC and isinstance(regs.get(n), int) and isinstance(regs.get(m), int):
                    regs[n] = (regs[n] + regs[m]) & 0xFFFFFFFF
                elif sub == 0x8 and isinstance(regs.get(n), int) and isinstance(regs.get(m), int):
                    regs[n] = (regs[n] - regs[m]) & 0xFFFFFFFF
                elif sub in (0x8, 0xA, 0xB, 0xC, 0xE, 0xF):
                    regs[n] = None
            elif top == 0x6:
                sub = w & 0xF
                if sub == 0x3:
                    regs[n] = regs.get(m)
                elif sub == 0xC:
                    regs[n] = (regs[m] & 0xFF) if isinstance(regs.get(m), int) else None
                elif sub == 0xD:
                    regs[n] = (regs[m] & 0xFFFF) if isinstance(regs.get(m), int) else None
                elif sub in (0, 1, 2):
                    base = regs.get(m)
                    if isinstance(base, int) and _RAM_LO <= base <= _RAM_HI:
                        regs[n] = ("MEM", base, {0: 1, 1: 2, 2: 4}[sub])
                    else:
                        regs[n] = None
                else:
                    regs[n] = None
            elif (w & 0xFF00) in (0x8400, 0x8500):
                base = regs.get(m)
                scale = 1 if (w & 0xFF00) == 0x8400 else 2
                if isinstance(base, int) and _RAM_LO <= ((base + d4 * scale) & 0xFFFFFFFF) <= _RAM_HI:
                    regs[0] = ("MEM", (base + d4 * scale) & 0xFFFFFFFF, scale)
                else:
                    regs[0] = None
            elif (w & 0xFF00) in (0x8000, 0x8100):
                base = regs.get(m)
                scale = 1 if (w & 0xFF00) == 0x8000 else 2
                src_mem = regs.get(0)
                if isinstance(base, int) and isinstance(src_mem, tuple) and src_mem[0] == "MEM":
                    dst_ea = (base + d4 * scale) & 0xFFFFFFFF
                    if _RAM_LO <= dst_ea <= _RAM_HI and src_mem[1] != dst_ea:
                        scalar_copies.append({
                            "pc": step_pc, "pc_hex": _hex(step_pc), "func_ea": fn_ea,
                            "src_ea": src_mem[1], "src_hex": _hex(src_mem[1], 8),
                            "dst_ea": dst_ea, "dst_hex": _hex(dst_ea, 8), "width": scale,
                        })
            elif (w & 0xF00F) in (0x2000, 0x2001, 0x2002):
                base = regs.get(n)
                src_mem = regs.get(m)
                width = {0: 1, 1: 2, 2: 4}[w & 0xF]
                if isinstance(base, int) and isinstance(src_mem, tuple) and src_mem[0] == "MEM":
                    if _RAM_LO <= base <= _RAM_HI and src_mem[1] != base:
                        scalar_copies.append({
                            "pc": step_pc, "pc_hex": _hex(step_pc), "func_ea": fn_ea,
                            "src_ea": src_mem[1], "src_hex": _hex(src_mem[1], 8),
                            "dst_ea": base, "dst_hex": _hex(base, 8), "width": width,
                        })
            elif (w & 0xFF00) in (0xC400, 0xC500):
                scale = 1 if (w & 0xFF00) == 0xC400 else 2
                if isinstance(gbr, int) and _RAM_LO <= ((gbr + imm8 * scale) & 0xFFFFFFFF) <= _RAM_HI:
                    regs[0] = ("MEM", (gbr + imm8 * scale) & 0xFFFFFFFF, scale)
                else:
                    regs[0] = None
            elif (w & 0xFF00) in (0xC000, 0xC100):
                scale = 1 if (w & 0xFF00) == 0xC000 else 2
                src_mem = regs.get(0)
                if isinstance(gbr, int) and isinstance(src_mem, tuple) and src_mem[0] == "MEM":
                    dst_ea = (gbr + imm8 * scale) & 0xFFFFFFFF
                    if _RAM_LO <= dst_ea <= _RAM_HI and src_mem[1] != dst_ea:
                        scalar_copies.append({
                            "pc": step_pc, "pc_hex": _hex(step_pc), "func_ea": fn_ea,
                            "src_ea": src_mem[1], "src_hex": _hex(src_mem[1], 8),
                            "dst_ea": dst_ea, "dst_hex": _hex(dst_ea, 8), "width": scale,
                        })

        pc = fn_ea
        while pc < fn_end:
            if pc in pool_set:
                pc += 2
                continue
            w = u16(rom, pc)
            is_jsr = (w & 0xF0FF) == 0x400B
            is_bsr = (w >> 12) == 0xB
            if is_jsr or is_bsr:
                target = regs.get((w >> 8) & 0xF) if is_jsr else branch_target(pc, w)
                if pc + 2 < fn_end:
                    _step(pc + 2)
                if isinstance(target, int):
                    if target not in copy_helper_cache:
                        copy_helper_cache[target] = _is_ram_copy_helper(rom, target)
                    if (
                        copy_helper_cache[target]
                        and isinstance(regs.get(2), int)
                        and isinstance(regs.get(1), int)
                        and isinstance(regs.get(0), int)
                        and _RAM_LO <= regs[2] <= _RAM_HI
                        and _RAM_LO <= regs[1] <= _RAM_HI
                        and 1 <= regs[0] <= max_block_bytes
                        and regs[2] != regs[1]
                    ):
                        block_copies.append({
                            "call_pc": pc,
                            "call_pc_hex": _hex(pc),
                            "func_ea": fn_ea,
                            "helper_pc": target,
                            "helper_hex": _hex(target),
                            "src_ea": regs[2],
                            "src_hex": _hex(regs[2], 8),
                            "dst_ea": regs[1],
                            "dst_hex": _hex(regs[1], 8),
                            "length_bytes": regs[0],
                        })
                for r in range(8):
                    regs[r] = None
                pc += 4
                continue
            if (w >> 12) == 0xA:
                disp = w & 0xFFF
                if disp & 0x800:
                    disp -= 4096
                target = pc + 4 + disp * 2
                if pc + 2 < fn_end:
                    _step(pc + 2)
                if pc < target < fn_end:
                    pc = target
                    continue
                pc += 4
                continue
            _step(pc)
            pc += 2

    for bc in block_copies:
        src_base = int(bc["src_ea"])
        dst_base = int(bc["dst_ea"])
        for off in range(int(bc["length_bytes"])):
            s_ea = src_base + off
            d_ea = dst_base + off
            link = {
                "src_ea": s_ea,
                "dst_ea": d_ea,
                "kind": "block_copy",
                "call_pc": bc["call_pc"],
                "func_ea": bc["func_ea"],
                "length_bytes": bc["length_bytes"],
            }
            dst_to_src.setdefault(d_ea, link)
            src_to_dsts[s_ea].append(link)

    for sc in scalar_copies:
        src_base = int(sc["src_ea"])
        dst_base = int(sc["dst_ea"])
        for off in range(int(sc["width"])):
            s_ea = src_base + off
            d_ea = dst_base + off
            link = {
                "src_ea": s_ea,
                "dst_ea": d_ea,
                "kind": "scalar_copy",
                "call_pc": sc["pc"],
                "func_ea": sc["func_ea"],
                "length_bytes": sc["width"],
            }
            dst_to_src.setdefault(d_ea, link)
            src_to_dsts[s_ea].append(link)

    return {
        "block_copies": block_copies,
        "scalar_copies": scalar_copies,
        "dst_to_src": dst_to_src,
        "src_to_dsts": dict(src_to_dsts),
        "aliased_dst_count": len(dst_to_src),
        "aliased_src_count": len(src_to_dsts),
    }


def merge_pinned_snapshot_alias_map(
    detected: Mapping[str, Any],
    path: Optional[Path],
    *,
    expected_rom_sha256: str,
    func_contexts: Mapping[int, dict],
    expected_blob_sha1: Optional[str] = "f3ac3693459b9e0804df918298fed0f3ef023166",
) -> dict:
    """Merge target-hash- and Git-blob-pinned sub_20DCE copy evidence into RAM aliases.

    The generic binary detector remains authoritative for independently decoded copies.
    This additive evidence adapter fills known dispatcher/helper forms that the generic
    memcpy signature recognizer intentionally does not classify. Every row is checked
    against any independently detected callsite before being merged.
    """
    out = dict(detected)
    if path is None:
        out["pinned_snapshot_map"] = {"status": "disabled", "is_target_proof": False}
        return out
    if not path.is_file():
        out["pinned_snapshot_map"] = {
            "status": "file_not_found", "path": str(path), "is_target_proof": False
        }
        return out

    raw = path.read_bytes()
    blob_sha1 = hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()
    if expected_blob_sha1 and blob_sha1 != expected_blob_sha1:
        out["pinned_snapshot_map"] = {
            "status": "pinned_blob_mismatch",
            "path": str(path),
            "observed_blob_sha1": blob_sha1,
            "expected_blob_sha1": expected_blob_sha1,
            "is_target_proof": False,
        }
        return out

    evidence = json.loads(raw.decode("utf-8-sig"))
    evidence_rom_sha256 = str(evidence.get("target_rom_sha256") or "").lower()
    if evidence_rom_sha256 != expected_rom_sha256.lower():
        out["pinned_snapshot_map"] = {
            "status": "target_rom_mismatch",
            "path": str(path),
            "observed_target_rom_sha256": evidence_rom_sha256,
            "expected_target_rom_sha256": expected_rom_sha256.lower(),
            "blob_sha1": blob_sha1,
            "is_target_proof": False,
        }
        return out

    block_copies = [dict(row) for row in out.get("block_copies", [])]
    by_pc = {int(row["call_pc"]): row for row in block_copies}
    func_starts = sorted(func_contexts)
    range_text = str(evidence.get("sub_20DCE_range") or "")
    fallback_func_ea = int(range_text.split("..", 1)[0], 0) if ".." in range_text else None
    merged_rows = 0
    verified_rows = 0
    for source_row in evidence.get("block_copies", []):
        call_pc = int(str(source_row["call_pc"]), 0)
        helper_pc = int(str(source_row["helper_pc"]), 0)
        src_ea = int(str(source_row["src_ram"]), 0)
        dst_ea = int(str(source_row["dst_ram"]), 0)
        length_bytes = int(source_row["length_bytes"])
        if not (_RAM_LO <= src_ea <= _RAM_HI and _RAM_LO <= dst_ea <= _RAM_HI):
            raise ValueError(f"pinned snapshot map has non-RAM range at {_hex(call_pc)}")
        if not (1 <= length_bytes <= 1024):
            raise ValueError(f"pinned snapshot map has invalid length at {_hex(call_pc)}")
        candidate = {
            "call_pc": call_pc,
            "call_pc_hex": _hex(call_pc),
            "helper_pc": helper_pc,
            "helper_hex": _hex(helper_pc),
            "src_ea": src_ea,
            "src_hex": _hex(src_ea, 8),
            "dst_ea": dst_ea,
            "dst_hex": _hex(dst_ea, 8),
            "length_bytes": length_bytes,
            "evidence_source": "pinned_target_snapshot_map",
            "pinned_snapshot_map_verified": True,
        }
        existing = by_pc.get(call_pc)
        if existing is not None:
            for field in ("helper_pc", "src_ea", "dst_ea", "length_bytes"):
                if int(existing[field]) != int(candidate[field]):
                    raise ValueError(
                        f"pinned snapshot map conflicts with binary detection at {_hex(call_pc)} ({field})"
                    )
            existing["pinned_snapshot_map_verified"] = True
            existing["evidence_source"] = "binary_detection+ pinned_target_snapshot_map"
            verified_rows += 1
            continue
        func_ea = next(
            (start for start in func_starts if start <= call_pc < int(func_contexts[start]["end_pc"])),
            fallback_func_ea,
        )
        candidate["func_ea"] = func_ea
        block_copies.append(candidate)
        by_pc[call_pc] = candidate
        merged_rows += 1

    block_copies.sort(key=lambda row: int(row["call_pc"]))
    dst_to_src: Dict[int, dict] = {}
    src_to_dsts: Dict[int, List[dict]] = defaultdict(list)
    for bc in block_copies:
        src_base = int(bc["src_ea"])
        dst_base = int(bc["dst_ea"])
        for off in range(int(bc["length_bytes"])):
            src_ea = src_base + off
            dst_ea = dst_base + off
            link = {
                "src_ea": src_ea,
                "dst_ea": dst_ea,
                "kind": "block_copy",
                "call_pc": bc["call_pc"],
                "func_ea": bc.get("func_ea"),
                "length_bytes": bc["length_bytes"],
            }
            dst_to_src.setdefault(dst_ea, link)
            src_to_dsts[src_ea].append(link)
    for sc in out.get("scalar_copies", []):
        src_base = int(sc["src_ea"])
        dst_base = int(sc["dst_ea"])
        for off in range(int(sc["width"])):
            src_ea = src_base + off
            dst_ea = dst_base + off
            link = {
                "src_ea": src_ea,
                "dst_ea": dst_ea,
                "kind": "scalar_copy",
                "call_pc": sc["pc"],
                "func_ea": sc["func_ea"],
                "length_bytes": sc["width"],
            }
            dst_to_src.setdefault(dst_ea, link)
            src_to_dsts[src_ea].append(link)

    out.update({
        "block_copies": block_copies,
        "dst_to_src": dst_to_src,
        "src_to_dsts": dict(src_to_dsts),
        "aliased_dst_count": len(dst_to_src),
        "aliased_src_count": len(src_to_dsts),
        "pinned_snapshot_map": {
            "status": "available",
            "path": str(path),
            "blob_sha1": blob_sha1,
            "target_rom_sha256": evidence_rom_sha256,
            "block_copy_rows": len(evidence.get("block_copies", [])),
            "merged_block_copy_rows": merged_rows,
            "independently_detected_rows_verified": verified_rows,
            "is_target_proof": False,
        },
    })
    return out


def _find_enclosing_func(func_starts: Sequence[int], func_contexts: Mapping[int, dict], pc: int) -> Optional[dict]:
    if not func_starts:
        return None
    idx = bisect.bisect_right(func_starts, pc) - 1
    if idx < 0:
        return None
    fc = func_contexts[func_starts[idx]]
    if fc["func_ea"] <= pc < fc["end_pc"]:
        return fc
    return None


def _classify_transform_word(word: int, pc: int) -> Optional[dict]:
    top = (word >> 12) & 0xF
    n = (word >> 8) & 0xF
    m = (word >> 4) & 0xF
    if (word & 0xF0FF) in (0x4000, 0x4001, 0x4008, 0x4009, 0x4018, 0x4019, 0x4028, 0x4029):
        op_map = {
            0x4000: ("shll", 1),
            0x4001: ("shlr", 1),
            0x4008: ("shll2", 2),
            0x4009: ("shlr2", 2),
            0x4018: ("shll8", 8),
            0x4019: ("shlr8", 8),
            0x4028: ("shll16", 16),
            0x4029: ("shlr16", 16),
        }
        name, bits = op_map[word & 0xF0FF]
        return {"pc": pc, "kind": "shift", "op": name, "bits": bits, "reg": f"R{n}"}
    if (word & 0xF00F) in (0x600C, 0x600D, 0x600E, 0x600F):
        op_name = {0xC: "extu.b", 0xD: "extu.w", 0xE: "exts.b", 0xF: "exts.w"}[word & 0xF]
        return {"pc": pc, "kind": "extend", "op": op_name, "reg": f"R{n}", "src": f"R{m}"}
    if (word & 0xF00F) in (0x200E, 0x200F) or (word & 0xF0FF) == 0x0007:
        op_name = "muls.w" if (word & 0xF) == 0xF else ("mul.l" if top == 0 else "mulu.w")
        return {"pc": pc, "kind": "mul", "op": op_name, "reg": f"R{n}", "src": f"R{m}"}
    if top == 0x7:
        return {"pc": pc, "kind": "add_imm", "op": "add", "delta": s8(word & 0xFF), "reg": f"R{n}"}
    if (word & 0xF00F) in (0x3000, 0x3002, 0x3003, 0x3006, 0x3007):
        cmp_map = {0: "cmp/eq", 2: "cmp/hs", 3: "cmp/ge", 6: "cmp/hi", 7: "cmp/gt"}
        return {"pc": pc, "kind": "compare", "op": cmp_map[word & 0xF], "reg": f"R{n}", "src": f"R{m}"}
    if (word & 0xFF00) == 0x8800:
        return {"pc": pc, "kind": "compare", "op": "cmp/eq_imm", "imm": s8(word & 0xFF), "reg": "R0"}
    if (word & 0xFF00) in (0xC800, 0xC900):
        op_name = "tst_imm" if (word & 0xFF00) == 0xC800 else "and_imm"
        return {"pc": pc, "kind": "bitmask", "op": op_name, "mask": word & 0xFF, "reg": "R0"}
    return None


# ---------------------------------------------------------------------------
# 3. Per-Lookup Call Binary Flow Contexts
# ---------------------------------------------------------------------------


def trace_lookup_call_contexts(
    rom: bytes,
    calls: Sequence[Mapping[str, Any]],
    func_contexts: Mapping[int, dict],
    *,
    pool_pcs: Optional[Set[int]] = None,
    pre_window_bytes: int = 96,
    post_window_bytes: int = 72,
    index_tables: Optional[Mapping[str, Any]] = None,
    ram_snapshot_aliases: Optional[Mapping[str, Any]] = None,
) -> List[dict]:
    """Trace binary pre-call RAM/transforms and post-call R0/destination RAM per lookup call."""
    func_starts = sorted(func_contexts.keys())
    pool_set = pool_pcs or set()
    rows: List[dict] = []

    for call in calls:
        call_pc = int(call["call_pc"])
        fc = _find_enclosing_func(func_starts, func_contexts, call_pc)
        fn_start = fc["func_ea"] if fc else max(0, call_pc - pre_window_bytes)
        fn_end = fc["end_pc"] if fc else min(len(rom) - 2, call_pc + post_window_bytes)
        gbr_bases = fc["gbr_bases"] if fc else []

        pre_lo = max(fn_start, call_pc - pre_window_bytes)
        post_hi = min(fn_end, call_pc + post_window_bytes)

        # Pre-call RAM reads & transforms from enclosing function or direct window
        pre_ram_reads: List[dict] = []
        if fc:
            pre_ram_reads = [
                {
                    "pc": r["pc"],
                    "pc_hex": _hex(r["pc"]),
                    "ram_ea": r["ram_ea"],
                    "ram_hex": _hex(r["ram_ea"], 8),
                    "width": r["width"],
                    "mode": r["mode"],
                    "distance_bytes": call_pc - r["pc"],
                }
                for r in fc["ram_reads"]
                if pre_lo <= r["pc"] < call_pc
            ]
        pre_transforms: List[dict] = []
        for pc in range(pre_lo, call_pc, 2):
            if pc in pool_set:
                continue
            xf = _classify_transform_word(u16(rom, pc), pc)
            if xf:
                pre_transforms.append(xf)

        # Post-call R0 taint & transforms (stop at rts/rte or next bsr/jsr)
        r0_derived = {0}
        post_transforms: List[dict] = []
        post_dest_ram: List[dict] = []
        writes_by_pc: Dict[int, List[dict]] = defaultdict(list)
        if fc:
            for wr in fc["ram_writes"]:
                if call_pc + 4 <= wr["pc"] < post_hi:
                    writes_by_pc[wr["pc"]].append(wr)

        for pc in range(call_pc + 4, post_hi, 2):
            if pc in pool_set:
                continue
            w = u16(rom, pc)
            if w in (0x000B, 0x002B):  # rts / rte
                break
            if (w >> 12) == 0xB or (w & 0xF0FF) == 0x400B:  # next subroutine call
                break
            f = decode_instruction(w)
            if (w & 0xF00F) in (0x6003, 0x600C, 0x600D, 0x600E, 0x600F):
                if f.m in r0_derived:
                    r0_derived.add(f.n)
                else:
                    r0_derived.discard(f.n)
            elif (w >> 12) in (0xD, 0x9, 0xE):
                r0_derived.discard(f.n)

            xf = _classify_transform_word(w, pc)
            if xf:
                post_transforms.append(xf)

            for wr in writes_by_pc.get(pc, ()):
                src_reg = wr.get("src_reg")
                tainted = src_reg in r0_derived if src_reg is not None else False
                post_dest_ram.append({
                    "pc": pc,
                    "pc_hex": _hex(pc),
                    "ram_ea": wr["ram_ea"],
                    "ram_hex": _hex(wr["ram_ea"], 8),
                    "width": wr["width"],
                    "mode": wr["mode"],
                    "src_reg": f"R{src_reg}" if src_reg is not None else None,
                    "r0_tainted": tainted,
                })

        query_eas = sorted({r["ram_ea"] for r in pre_ram_reads})
        dest_eas = sorted({w["ram_ea"] for w in post_dest_ram})
        idx_join = join_index_semantics(
            index_tables=index_tables,
            ram_reads=query_eas,
            ram_writes=dest_eas,
            func_ea=fc["func_ea"] if fc else None,
            rom_ea=call.get("table"),
            ram_snapshot_aliases=ram_snapshot_aliases,
        )

        rows.append({
            "call_pc": call_pc,
            "call_pc_hex": _hex(call_pc),
            "helper": call.get("helper"),
            "helper_hex": _hex(call.get("helper")),
            "kind": call.get("kind"),
            "table": call.get("table"),
            "table_hex": _hex(call.get("table")),
            "axis1": call.get("axis1"),
            "axis1_hex": _hex(call.get("axis1")),
            "axis2": call.get("axis2"),
            "axis2_hex": _hex(call.get("axis2")),
            "dim1": call.get("dim1"),
            "dim2": call.get("dim2"),
            "elem_type": call.get("elem_type"),
            "func_ea": fc["func_ea"] if fc else None,
            "func_hex": fc["func_hex"] if fc else None,
            "gbr_bases_hex": fc["gbr_bases_hex"] if fc else [],
            "pre_call_ram_reads": pre_ram_reads,
            "pre_call_transforms": pre_transforms,
            "post_call_transforms": post_transforms,
            "post_call_ram_writes": post_dest_ram,
            "index_joins": idx_join,
            "evidence_class": "binary_static_flow",
            "is_target_proof": False,
        })

    return rows


# ---------------------------------------------------------------------------
# 4. Calibration Scalar & Bitflag Binary Usage Classifier
# ---------------------------------------------------------------------------


def _trace_scalar_usage_window(
    rom: bytes,
    load_pc: int,
    reg: int,
    *,
    pool_pcs: Set[int],
    window_bytes: int = 28,
) -> dict:
    """Inspect instructions after a PC-relative calibration load to classify true scalar usage."""
    ptr_regs: Set[int] = {reg}
    base_ptr_regs: Set[int] = {reg}
    val_regs: Set[int] = set()
    deref_widths: Set[str] = set()
    deref_pcs: List[int] = []
    displaced_reads: List[dict] = []
    compare_ops: List[dict] = []
    bitmask_ops: List[dict] = []
    arith_ops: List[dict] = []
    indexed_array = False

    end_pc = min(len(rom) - 2, load_pc + window_bytes)
    for pc in range(load_pc + 2, end_pc, 2):
        if pc in pool_pcs:
            continue
        w = u16(rom, pc)
        if w in (0x000B, 0x002B):
            break
        f = decode_instruction(w)
        top, n, m = f.top, f.n, f.m

        # Overwrite checks
        if top in (0xD, 0x9, 0xE):
            ptr_regs.discard(n)
            base_ptr_regs.discard(n)
            val_regs.discard(n)
            if not ptr_regs and not val_regs:
                break
            continue

        # Pointer register copied
        if (w & 0xF00F) == 0x6003:
            if m in ptr_regs:
                ptr_regs.add(n)
            else:
                ptr_regs.discard(n)
            if m in base_ptr_regs:
                base_ptr_regs.add(n)
            else:
                base_ptr_regs.discard(n)
            if m in val_regs:
                val_regs.add(n)
            else:
                val_regs.discard(n)
            continue

        # Indexed array load: mov.[bwl] @(r0, Rm), Rn
        if (w & 0xF00F) in (0x000C, 0x000D, 0x000E) and m in ptr_regs:
            indexed_array = True
            wname = {0xC: "uint8_array", 0xD: "uint16_array", 0xE: "uint32_array"}[w & 0xF]
            deref_widths.add(wname)
            deref_pcs.append(pc)
            base_ptr_regs.discard(n)
            val_regs.add(n)
            continue

        # Direct dereference: mov.[bwl] @Rm, Rn
        if (w & 0xF00F) in (0x6000, 0x6001, 0x6002) and m in ptr_regs:
            wname = {0: "uint8", 1: "uint16", 2: "uint32"}[w & 0xF]
            deref_widths.add(wname)
            deref_pcs.append(pc)
            base_ptr_regs.discard(n)
            val_regs.add(n)
            continue

        # Displaced read: mov.b/w @(d, Rm), r0
        if (w & 0xFF00) in (0x8400, 0x8500) and m in ptr_regs:
            wname = "uint8" if (w & 0xFF00) == 0x8400 else "uint16"
            elem_w = 1 if wname == "uint8" else 2
            disp_idx = w & 0xF
            if disp_idx > 0 and m in base_ptr_regs:
                displaced_reads.append({
                    "pc": pc,
                    "disp_bytes": disp_idx * elem_w,
                    "storage": wname,
                })
            deref_widths.add(wname)
            deref_pcs.append(pc)
            base_ptr_regs.discard(0)
            val_regs.add(0)
            continue

        # Displaced mov.l @(d, Rm), Rn
        if top == 0x5 and m in ptr_regs:
            deref_widths.add("uint32")
            deref_pcs.append(pc)
            base_ptr_regs.discard(n)
            val_regs.add(n)
            continue

        # Track pointer mutations so base_ptr_regs stays exact
        if top == 0x7 or (w & 0xF00F) in (0x3008, 0x300C, 0x300E, 0x300F, 0x6004, 0x6005, 0x6006):
            base_ptr_regs.discard(n)

        # Value register extension preserving val_regs
        if (w & 0xF00F) in (0x600C, 0x600D, 0x600E, 0x600F) and m in val_regs:
            base_ptr_regs.discard(n)
            val_regs.add(n)
            arith_ops.append({"pc": pc, "op": {0xC: "extu.b", 0xD: "extu.w", 0xE: "exts.b", 0xF: "exts.w"}[w & 0xF]})
            continue

        # Track operations on loaded scalar value registers
        uses_val = (
            (n in val_regs)
            or (m in val_regs)
            or (0 in val_regs and (w & 0xFF00) in (0x8800, 0xC800, 0xC900, 0xCA00, 0xCB00))
        )
        if uses_val:
            if (w & 0xFF00) in (0xC800, 0xC900, 0xCA00, 0xCB00) and 0 in val_regs:
                op = {0xC800: "tst_imm", 0xC900: "and_imm", 0xCA00: "xor_imm", 0xCB00: "or_imm"}[w & 0xFF00]
                bitmask_ops.append({"pc": pc, "op": op, "mask": w & 0xFF})
            elif (w & 0xF00F) in (0x2008, 0x2009, 0x200A, 0x200B):
                op = {8: "tst", 9: "and", 0xA: "xor", 0xB: "or"}[w & 0xF]
                bitmask_ops.append({"pc": pc, "op": op, "mask": None})
            elif (w & 0xFF00) == 0x8800 and 0 in val_regs:
                compare_ops.append({"pc": pc, "op": "cmp/eq_imm", "imm": s8(w & 0xFF)})
            elif (w & 0xF00F) in (0x3000, 0x3002, 0x3003, 0x3006, 0x3007):
                cmp_op = {0: "cmp/eq", 2: "cmp/hs", 3: "cmp/ge", 6: "cmp/hi", 7: "cmp/gt"}[w & 0xF]
                compare_ops.append({"pc": pc, "op": cmp_op})
            elif (w & 0xF0FF) in (0x4011, 0x4015):
                compare_ops.append({"pc": pc, "op": "cmp/pz" if (w & 0xFF) == 0x11 else "cmp/pl"})
            elif (w & 0xF00F) in (0x200E, 0x200F, 0x3008, 0x300A, 0x300B, 0x300C, 0x300E, 0x300F) or (w & 0xF0FF) == 0x0007 or top == 0x7:
                arith_ops.append({"pc": pc, "op": f"0x{w:04X}"})
            elif (w & 0xF0FF) in (0x4000, 0x4001, 0x4008, 0x4009, 0x4018, 0x4019, 0x4028, 0x4029):
                arith_ops.append({"pc": pc, "op": f"shift_0x{w & 0xF0FF:04X}"})

        if top == 0xB or (w & 0xF0FF) == 0x400B:
            break

    return {
        "deref_widths": sorted(deref_widths),
        "deref_pcs": deref_pcs,
        "displaced_reads": displaced_reads,
        "indexed_array": indexed_array,
        "bitmask_ops": bitmask_ops,
        "compare_ops": compare_ops,
        "arith_ops": arith_ops,
    }


def classify_cal_scalar_candidates(
    rom: bytes,
    helpers: Mapping[int, HelperSpec],
    calls: Sequence[Mapping[str, Any]],
    func_contexts: Mapping[int, dict],
    *,
    pool_pcs: Optional[Set[int]] = None,
    raw_scalars: Optional[Sequence[Mapping[str, Any]]] = None,
    min_cal_addr: int = DEFAULT_MIN_CAL_ADDR,
    index_tables: Optional[Mapping[str, Any]] = None,
    ram_snapshot_aliases: Optional[Mapping[str, Any]] = None,
) -> dict:
    """Filter raw literal-pool scalar hits and classify genuine scalars vs bitmasks/arrays/noise."""
    pool_set = pool_pcs or set()
    func_starts = sorted(func_contexts.keys())
    if raw_scalars is None:
        raw_scalars = discover_cal_scalars(rom, helpers=dict(helpers), calls=list(calls))

    kept: List[dict] = []
    filtered = Counter()
    class_counts = Counter()
    displaced_accum: Dict[int, dict] = {}

    for raw in raw_scalars:
        addr = int(raw["address"])
        ref_pcs = [int(pc) for pc in raw.get("ref_pcs", [])]
        valid_ref_pcs = [pc for pc in ref_pcs if pc not in pool_set]
        if not valid_ref_pcs:
            filtered["inside_literal_pool"] += 1
            continue

        # Filter mov.w immediate integer loads unless direct pointer deref was observed
        load_forms = set(raw.get("load_forms", []))
        deref_hints = set(raw.get("deref_hints", []))
        if "mov.l" not in load_forms and not deref_hints:
            filtered["mov_w_immediate_constant"] += 1
            continue
        if addr < min_cal_addr and not deref_hints:
            filtered["below_min_cal_addr"] += 1
            continue

        usage_widths: Set[str] = set()
        bitmask_ops: List[dict] = []
        compare_ops: List[dict] = []
        arith_ops: List[dict] = []
        indexed_array = False
        enclosing_funcs: List[int] = []
        nearby_ram_reads: Set[int] = set()
        nearby_ram_writes: Set[int] = set()

        for pc in valid_ref_pcs:
            w = u16(rom, pc)
            if (w >> 12) not in (0xD, 0x9):
                continue
            rn = (w >> 8) & 0xF
            u = _trace_scalar_usage_window(rom, pc, rn, pool_pcs=pool_set)
            usage_widths.update(u["deref_widths"])
            bitmask_ops.extend(u["bitmask_ops"])
            compare_ops.extend(u["compare_ops"])
            arith_ops.extend(u["arith_ops"])
            indexed_array = indexed_array or u["indexed_array"]

            fc = _find_enclosing_func(func_starts, func_contexts, pc)
            if fc:
                enclosing_funcs.append(fc["func_ea"])
                for r in fc["ram_reads"]:
                    if abs(r["pc"] - pc) <= 48:
                        nearby_ram_reads.add(r["ram_ea"])
                for wr in fc["ram_writes"]:
                    if 0 <= wr["pc"] - pc <= 64:
                        nearby_ram_writes.add(wr["ram_ea"])

            if "mov.l" in load_forms:
                for dr in u.get("displaced_reads") or ():
                    d_addr = addr + int(dr["disp_bytes"])
                    elem_w = 1 if dr["storage"] == "uint8" else 2
                    if min_cal_addr <= d_addr and d_addr + elem_w <= len(rom):
                        d_ent = displaced_accum.setdefault(d_addr, {
                            "widths": set(),
                            "ref_pcs": [],
                            "funcs": set(),
                            "ram_reads": set(),
                            "ram_writes": set(),
                            "bases": set(),
                        })
                        d_ent["widths"].add(dr["storage"])
                        d_ent["ref_pcs"].append(int(dr["pc"]))
                        d_ent["bases"].add(_hex(addr))
                        if fc:
                            d_ent["funcs"].add(fc["func_ea"])
                            for r in fc["ram_reads"]:
                                if abs(r["pc"] - dr["pc"]) <= 48:
                                    d_ent["ram_reads"].add(r["ram_ea"])
                            for wr in fc["ram_writes"]:
                                if 0 <= wr["pc"] - dr["pc"] <= 64:
                                    d_ent["ram_writes"].add(wr["ram_ea"])

        all_widths = sorted(deref_widths := (set(deref_hints) | usage_widths))
        if indexed_array or any(w.endswith("_array") for w in all_widths):
            usage_class = "unhelpered_array"
        elif bitmask_ops:
            usage_class = "scalar_bitmask"
        elif compare_ops:
            usage_class = "scalar_compare"
        elif arith_ops:
            usage_class = "scalar_arith"
        elif all_widths:
            usage_class = "scalar_direct_read"
        else:
            usage_class = "pointer_or_deferred"

        class_counts[usage_class] += 1
        primary_func = enclosing_funcs[0] if enclosing_funcs else None
        idx_join = join_index_semantics(
            index_tables=index_tables,
            ram_reads=sorted(nearby_ram_reads),
            ram_writes=sorted(nearby_ram_writes),
            func_ea=primary_func,
            rom_ea=addr,
            ram_snapshot_aliases=ram_snapshot_aliases,
        )

        scalar_widths = [w for w in all_widths if w in ("uint8", "uint16", "uint32")]
        inferred_width = scalar_widths[0] if len(scalar_widths) == 1 else ("mixed" if len(scalar_widths) > 1 else "unknown")

        kept.append({
            "address": addr,
            "address_hex": _hex(addr),
            "address_space": "rom_ea",
            "usage_class": usage_class,
            "inferred_storage": inferred_width,
            "deref_widths": all_widths,
            "load_forms": sorted(load_forms),
            "ref_pcs": valid_ref_pcs,
            "ref_pcs_hex": [_hex(p) for p in valid_ref_pcs],
            "enclosing_funcs_hex": sorted({_hex(f) for f in enclosing_funcs}),
            "bitmask_ops": bitmask_ops,
            "compare_ops": compare_ops,
            "arith_ops": arith_ops[:8],
            "nearby_ram_reads_hex": [_hex(ea, 8) for ea in sorted(nearby_ram_reads)],
            "nearby_ram_writes_hex": [_hex(ea, 8) for ea in sorted(nearby_ram_writes)],
            "u8_preview": raw.get("u8_preview"),
            "u16_preview": raw.get("u16_preview"),
            "u32_preview": raw.get("u32_preview"),
            "index_joins": idx_join,
            "evidence_class": "binary_scalar_classification",
            "is_target_proof": False,
        })

    existing_addrs = {int(r["address"]) for r in kept}
    for d_addr, d_ent in sorted(displaced_accum.items()):
        if d_addr in existing_addrs:
            continue
        widths = sorted(d_ent["widths"])
        inferred_width = widths[0] if len(widths) == 1 else "mixed"
        funcs = sorted(d_ent["funcs"])
        idx_join = join_index_semantics(
            index_tables=index_tables,
            ram_reads=sorted(d_ent["ram_reads"]),
            ram_writes=sorted(d_ent["ram_writes"]),
            func_ea=funcs[0] if funcs else None,
            rom_ea=d_addr,
            ram_snapshot_aliases=ram_snapshot_aliases,
        )
        ref_pcs = sorted(set(d_ent["ref_pcs"]))
        class_counts["scalar_direct_read"] += 1
        kept.append({
            "address": d_addr,
            "address_hex": _hex(d_addr),
            "address_space": "rom_ea",
            "usage_class": "scalar_direct_read",
            "inferred_storage": inferred_width,
            "deref_widths": widths,
            "load_forms": ["displaced_read"],
            "derived_from_bases_hex": sorted(d_ent["bases"]),
            "ref_pcs": ref_pcs,
            "ref_pcs_hex": [_hex(p) for p in ref_pcs],
            "enclosing_funcs_hex": sorted({_hex(f) for f in funcs}),
            "bitmask_ops": [],
            "compare_ops": [],
            "arith_ops": [],
            "nearby_ram_reads_hex": [_hex(ea, 8) for ea in sorted(d_ent["ram_reads"])],
            "nearby_ram_writes_hex": [_hex(ea, 8) for ea in sorted(d_ent["ram_writes"])],
            "u8_preview": rom[d_addr] if d_addr < len(rom) else None,
            "u16_preview": u16(rom, d_addr) if d_addr + 2 <= len(rom) else None,
            "u32_preview": struct.unpack_from(">I", rom, d_addr)[0] if d_addr + 4 <= len(rom) else None,
            "index_joins": idx_join,
            "evidence_class": "binary_scalar_classification",
            "is_target_proof": False,
        })

    kept.sort(key=lambda r: r["address"])
    return {
        "raw_candidate_count": len(raw_scalars),
        "retained_count": len(kept),
        "filtered_counts": dict(filtered),
        "usage_class_counts": dict(class_counts),
        "scalars": kept,
    }


# ---------------------------------------------------------------------------
# 5. End-to-End Deterministic Report & CLI
# ---------------------------------------------------------------------------


def build_semantic_context_report(
    rom: bytes,
    *,
    rom_label: str,
    raw_container_sha256: Optional[str] = None,
    enhanced_window: Optional[int] = 128,
    index_dir: Optional[Path] = Path("INDEX"),
    expected_el19a_sha256: str = DEFAULT_EL19A_SHA256,
    min_cal_addr: int = DEFAULT_MIN_CAL_ADDR,
    axis_query_register_path: Optional[Path] = Path("EVIDENCE/EL19A_AXIS_COMPLETION/map_reader_query_register_v3.tsv"),
    helper_axis_crosswalk_path: Optional[Path] = Path("EVIDENCE/EL19A_HELPER_AXIS_QUERY_MULTIPLIER_CROSSWALK_V3.tsv"),
    snapshot_alias_map_path: Optional[Path] = Path("EVIDENCE/EL19A_SNAPSHOT_AND_QUERY_DOMAIN_MAP_V1.json"),
) -> dict:
    """Build deterministic sh705x-semantic-context-v1 report for any SH705x ROM."""
    decoded_sha = hashlib.sha256(rom).hexdigest().lower()
    helpers = discover_helpers(rom)
    scan_start, cal_lo, cal_hi = infer_layout(rom, helpers)
    if helpers:
        policy = make_helper_call_policy(helpers, (scan_start, cal_lo, cal_hi))
        baseline_calls = extract_helper_calls(rom, helpers, scan_start, policy)
        if enhanced_window and enhanced_window > policy.register_window_bytes:
            calls = extract_calls_enhanced(rom, helpers, window_bytes=enhanced_window)
            call_mode = f"enhanced_{enhanced_window}B"
        else:
            calls = baseline_calls
            call_mode = f"baseline_{policy.register_window_bytes}B"
    else:
        calls = []
        call_mode = "no_helpers"

    func_contexts, pool_pcs = extract_binary_function_contexts(
        rom, scan_start=scan_start, helpers=helpers
    )
    snapshot_aliases = detect_ram_snapshot_aliases(
        rom, func_contexts, pool_pcs=pool_pcs
    )
    snapshot_aliases = merge_pinned_snapshot_alias_map(
        snapshot_aliases,
        snapshot_alias_map_path,
        expected_rom_sha256=decoded_sha,
        func_contexts=func_contexts,
    )
    index_tables = load_index_semantic_tables(
        rom, index_dir=index_dir, expected_rom_sha256=expected_el19a_sha256
    )
    traced_calls = trace_lookup_call_contexts(
        rom,
        calls,
        func_contexts,
        pool_pcs=pool_pcs,
        index_tables=index_tables,
        ram_snapshot_aliases=snapshot_aliases,
    )
    axis_query_register = load_axis_query_register(
        axis_query_register_path,
        expected_rom_sha256=decoded_sha,
        helper_axis_crosswalk_path=helper_axis_crosswalk_path,
    )
    axis_query_summary = attach_axis_query_register(traced_calls, axis_query_register)
    scalar_bundle = classify_cal_scalar_candidates(
        rom,
        helpers,
        calls,
        func_contexts,
        pool_pcs=pool_pcs,
        min_cal_addr=min_cal_addr,
        index_tables=index_tables,
        ram_snapshot_aliases=snapshot_aliases,
    )

    calls_with_query_ram = sum(1 for c in traced_calls if c["pre_call_ram_reads"])
    calls_with_dest_ram = sum(1 for c in traced_calls if c["post_call_ram_writes"])
    calls_with_pid = sum(
        1 for c in traced_calls
        if c["index_joins"].get("query_obd_pids")
        or c["index_joins"].get("query_consult_cids")
        or c["index_joins"].get("dest_obd_pids")
        or c["index_joins"].get("dest_consult_cids")
    )
    calls_with_snapshot_pid = sum(
        1 for c in traced_calls
        if c["index_joins"].get("snapshot_alias_links")
    )
    scalars_with_pid_or_dtc = sum(
        1 for s in scalar_bundle["scalars"]
        if s["index_joins"].get("query_obd_pids")
        or s["index_joins"].get("query_consult_cids")
        or s["index_joins"].get("rom_obd_consts")
        or s["index_joins"].get("rom_consult_entries")
        or s["index_joins"].get("function_dtcs")
    )

    func_summaries = [
        {
            "func_ea": fc["func_ea"],
            "func_hex": fc["func_hex"],
            "byte_length": fc["byte_length"],
            "insn_count": fc["insn_count"],
            "pool_byte_count": fc["pool_byte_count"],
            "gbr_bases_hex": fc["gbr_bases_hex"],
            "unique_ram_reads_hex": [_hex(ea, 8) for ea in fc["unique_ram_reads"]],
            "unique_ram_writes_hex": [_hex(ea, 8) for ea in fc["unique_ram_writes"]],
            "sub_call_count": len(fc["sub_calls"]),
            "code_shape_sha256": fc["code_shape_sha256"],
        }
        for _, fc in sorted(func_contexts.items())
    ]

    return {
        "schema": SCHEMA_VERSION,
        "tool_version": TOOL_VERSION,
        "target": {
            "rom_label": rom_label,
            "decoded_sha256": decoded_sha,
            "raw_container_sha256": raw_container_sha256 or decoded_sha,
            "rom_size_bytes": len(rom),
            "scan_start": scan_start,
            "cal_lo": cal_lo,
            "cal_hi": cal_hi,
            "call_extraction_mode": call_mode,
        },
        "index_adapter": {
            "status": index_tables["status"],
            "reason": index_tables["reason"],
            "sources": index_tables.get("sources", {}),
        },
        "summary": {
            "helper_count": len(helpers),
            "function_count": len(func_contexts),
            "functions_with_gbr": sum(1 for fc in func_contexts.values() if fc["gbr_bases"]),
            "filtered_literal_pool_words": len(pool_pcs),
            "snapshot_block_copies": len(snapshot_aliases["block_copies"]),
            "snapshot_scalar_copies": len(snapshot_aliases["scalar_copies"]),
            "snapshot_aliased_dst_bytes": snapshot_aliases["aliased_dst_count"],
            "lookup_call_count": len(traced_calls),
            "lookup_calls_with_query_ram": calls_with_query_ram,
            "lookup_calls_with_dest_ram": calls_with_dest_ram,
            "lookup_calls_with_index_pid": calls_with_pid,
            "lookup_calls_with_snapshot_alias": calls_with_snapshot_pid,
            "lookup_calls_with_axis_query_register": axis_query_summary["matched_call_count"],
            "axis_query_register_rows_matched": axis_query_summary["matched_row_count"],
            "axis_query_register_target_rows": axis_query_summary["target_exact_row_count"],
            "axis_query_register_non_target_source_rows": axis_query_summary["non_target_source_rows"],
            "axis_query_register_target_supplemental_rows": axis_query_summary["target_supplemental_rows"],
            "axis_query_register_target_rows_not_attached_to_lookup_calls": axis_query_summary["target_rows_not_attached_to_lookup_calls"],
            "helper_axis_crosswalk_rows_key_matched": axis_query_summary["helper_axis_crosswalk_rows_key_matched"],
            "helper_axis_crosswalk_rows_matched": axis_query_summary["helper_axis_crosswalk_rows_matched"],
            "helper_axis_crosswalk_rows_excluded_non_target": axis_query_summary["helper_axis_crosswalk_rows_excluded_non_target"],
            "helper_axis_crosswalk_unmatched_rows": axis_query_summary["helper_axis_crosswalk_unmatched_rows"],
            "helper_axis_multiplier_counts": axis_query_summary["helper_axis_multiplier_counts"],
            "snapshot_alias_map_status": snapshot_aliases.get("pinned_snapshot_map", {}).get("status", "not_loaded"),
            "raw_scalar_candidates": scalar_bundle["raw_candidate_count"],
            "retained_scalar_candidates": scalar_bundle["retained_count"],
            "filtered_scalar_counts": scalar_bundle["filtered_counts"],
            "scalar_usage_classes": scalar_bundle["usage_class_counts"],
            "scalars_with_index_join": scalars_with_pid_or_dtc,
        },
        "ram_snapshot_aliases": {
            "evidence_class": "binary_static_flow",
            "is_target_proof": False,
            "block_copies": snapshot_aliases["block_copies"],
            "scalar_copy_count": len(snapshot_aliases["scalar_copies"]),
            "pinned_snapshot_map": snapshot_aliases.get("pinned_snapshot_map", {"status": "not_loaded", "is_target_proof": False}),
        },
        "functions": func_summaries,
        "axis_query_register": axis_query_summary,
        "lookup_calls": traced_calls,
        "scalar_candidates": scalar_bundle["scalars"],
    }


def _build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Extract pure-binary SH705x function/GBR context, table call flows, scalar classifications, and optional INDEX joins."
    )
    p.add_argument("--rom", required=True, type=Path, help="Target ROM path (.bin/.zip/.s19/.hex/.dat/.ols)")
    p.add_argument("--out", required=True, type=Path, help="Output JSON report path")
    p.add_argument("--index-dir", type=Path, default=Path("INDEX"), help="Optional EL19A INDEX directory (hash-validated)")
    p.add_argument("--no-index", action="store_true", help="Disable optional INDEX joins")
    p.add_argument("--enhanced-window", type=int, default=128, help="Register window bytes for lookup extraction")
    p.add_argument("--min-cal-addr", type=lambda v: int(v, 0), default=DEFAULT_MIN_CAL_ADDR, help="Minimum un-dereferenced calibration EA")
    p.add_argument("--axis-query-register", type=Path, default=Path("EVIDENCE/EL19A_AXIS_COMPLETION/map_reader_query_register_v3.tsv"), help="Optional hash-pinned V3 per-map/dimension/callsite axis-query register")
    p.add_argument("--no-axis-query-register", action="store_true", help="Disable V3 axis/query register joins")
    p.add_argument("--helper-axis-crosswalk", type=Path, default=Path("EVIDENCE/EL19A_HELPER_AXIS_QUERY_MULTIPLIER_CROSSWALK_V3.tsv"), help="Hash-pinned helper ×1/×4/×16 axis crosswalk")
    p.add_argument("--snapshot-alias-map", type=Path, default=Path("EVIDENCE/EL19A_SNAPSHOT_AND_QUERY_DOMAIN_MAP_V1.json"), help="Target-hash- and Git-blob-pinned snapshot-copy evidence map")
    return p


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    rom = load_any_rom(args.rom)
    raw_bytes, _ = read_container_bytes(args.rom)
    raw_sha = hashlib.sha256(raw_bytes).hexdigest().lower()
    idx_dir = None if args.no_index else args.index_dir
    report = build_semantic_context_report(
        rom,
        rom_label=str(args.rom),
        raw_container_sha256=raw_sha,
        enhanced_window=args.enhanced_window,
        index_dir=idx_dir,
        min_cal_addr=args.min_cal_addr,
        axis_query_register_path=None if args.no_axis_query_register else args.axis_query_register,
        helper_axis_crosswalk_path=None if args.no_axis_query_register else args.helper_axis_crosswalk,
        snapshot_alias_map_path=args.snapshot_alias_map,
    )
    atomic_write_json(args.out, report)
    print(json.dumps({"out": str(args.out), "schema": report["schema"], **report["summary"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
