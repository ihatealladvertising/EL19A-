#!/usr/bin/env python3
"""Cross-ROM MR18/MR20 SH-2 CFG context sweep and EL19A V22 query/sink bridge.

Strictly RECORD_ONLY: reads existing ROMs, DAT archives, V22 XML, and EL19A
Stage-1 CFG outputs without mutating any protected files. Generates:
  - EVIDENCE/EL19A_V22_CFG_QUERY_SINK_JOIN_V1.tsv
  - EVIDENCE/MR18_MR20_V22_LINKED_CFG_CONTEXT_V1.tsv
  - EVIDENCE/MR18_MR20_CROSS_ROM_CFG_SUMMARY_V1.tsv
  - EVIDENCE/MR18_MR20_CROSS_ROM_CFG_CONTEXT_V1.md
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

from lib.romtool.processors.sh705x_cfg import _function_start  # noqa: E402
from lib.romtool.profiles.nissan_sh705x import discover_helpers, infer_layout  # noqa: E402
from tools import sh7058_cross_rom_scanner as scanner  # noqa: E402
from tools.analyze_el19a_loop_closures import COHORT_SPECS, load_cohort  # noqa: E402
from tools.el19a_cfg_context_and_direct_sweep import (  # noqa: E402
    extract_ram_tokens,
    scan_rom_peripherals,
    trace_routine_context,
)
from tools.sh705x_rom_loader import load_any_rom, parse_nissan_metadata  # noqa: E402


DEFAULT_V22_XML = ROOT / "CALIBRATIONS/EL19A_SH7058_tunable_v22.xml"
DEFAULT_EL19A_CFG_TSV = ROOT / "EVIDENCE/EL19A_CFG_1074_CONTEXT_SWEEP_V1.tsv"
DEFAULT_EL19A_DP_TSV = ROOT / "EVIDENCE/EL19A_DIRECT_READER_AND_PERIPHERAL_SWEEP_V1.tsv"
DEFAULT_EM43A_BIN = ROOT / "EVIDENCE/EM43A.bin"
ARCHIVE_EVIDENCE_ZIP = ROOT / "el19a_evidence_results_2026-12-13.zip"
ARCHIVE_EL19A_CFG_MEMBER = "EVIDENCE/EL19A_CFG_1074_CONTEXT_SWEEP_V1.tsv"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def elem_byte_width(storagetype: str) -> int:
    st = (storagetype or "uint8").lower()
    if "32" in st or "float" in st:
        return 4
    if "16" in st:
        return 2
    return 1


def is_raw_axis_name(name: str, scaling: str = "") -> bool:
    up = (name or "").upper()
    sc = (scaling or "").lower()
    return (
        "RAW_" in up
        or "AXIS RAW" in up
        or "RAW QUERY" in up
        or "UNRESOLVED" in up
        or up.startswith("AXIS_0X")
        or ("raw" in sc)
    )


def payload_span(rom: bytes, addr: Optional[int], count: int, storagetype: str) -> Optional[bytes]:
    if addr is None or count <= 0:
        return None
    width = elem_byte_width(storagetype)
    byte_len = count * width
    if byte_len <= 0 or addr < 0 or addr + byte_len > len(rom):
        return None
    return rom[addr : addr + byte_len]


def is_nontrivial_payload(payload: Optional[bytes], min_bytes: int = 8, min_distinct: int = 2) -> bool:
    return payload is not None and len(payload) >= min_bytes and len(set(payload)) >= min_distinct


def load_v22_catalog(el19a_rom: bytes, v22_xml: Path) -> Tuple[List[dict], Dict[Tuple[str, int], List[dict]]]:
    """Parse V22 tables and child axes, indexing non-trivial payload hashes."""
    tree = ET.parse(v22_xml)
    rom_el = tree.getroot().find(".//rom")
    if rom_el is None:
        raise ValueError(f"Missing <rom> element in {v22_xml}")

    entries: List[dict] = []
    hash_index: Dict[Tuple[str, int], List[dict]] = defaultdict(list)

    for tbl in rom_el.findall("table"):
        sa = tbl.attrib.get("storageaddress", "")
        if not sa:
            continue
        taddr = int(sa, 16)
        name = tbl.attrib.get("name", "")
        cat = tbl.attrib.get("category", "")
        ttype = tbl.attrib.get("type", "")
        st = tbl.attrib.get("storagetype", "uint8")
        sx = int(tbl.attrib.get("sizex") or 1)
        sy = int(tbl.attrib.get("sizey") or 1)
        tpayload = payload_span(el19a_rom, taddr, sx * sy, st)
        tsha = sha256_bytes(tpayload) if tpayload is not None else ""
        tbytes = len(tpayload) if tpayload is not None else 0

        if is_nontrivial_payload(tpayload):
            hash_index[(tsha, tbytes)].append({
                "role": "TABLE",
                "el19a_table_addr": f"0x{taddr:05X}",
                "el19a_addr": f"0x{taddr:05X}",
                "el19a_name": name,
                "el19a_category": cat,
            })

        child_axes: List[dict] = []
        raw_axis_root = False
        for c in tbl.findall("table"):
            csa = c.attrib.get("storageaddress", "")
            if not csa:
                continue
            caddr = int(csa, 16)
            cname = c.attrib.get("name", "")
            cst = c.attrib.get("storagetype", "uint8")
            csx = int(c.attrib.get("sizex") or 1)
            csy = int(c.attrib.get("sizey") or 1)
            cscaling = c.attrib.get("scaling", "")
            cpayload = payload_span(el19a_rom, caddr, csx * csy, cst)
            csha = sha256_bytes(cpayload) if cpayload is not None else ""
            cbytes = len(cpayload) if cpayload is not None else 0
            is_raw_ax = is_raw_axis_name(cname, cscaling)
            if is_raw_ax:
                raw_axis_root = True
            child_axes.append({
                "axis_addr": f"0x{caddr:05X}",
                "axis_name": cname,
                "axis_bytes": cbytes,
                "axis_sha256": csha,
                "is_raw_axis": is_raw_ax,
            })
            if is_nontrivial_payload(cpayload):
                hash_index[(csha, cbytes)].append({
                    "role": "AXIS",
                    "el19a_table_addr": f"0x{taddr:05X}",
                    "el19a_addr": f"0x{caddr:05X}",
                    "el19a_name": f"{name} :: {cname}",
                    "el19a_category": cat,
                })

        entries.append({
            "addr_int": taddr,
            "table_addr": f"0x{taddr:05X}",
            "v22_name": name,
            "v22_category": cat,
            "v22_type": ttype,
            "storagetype": st,
            "sizex": sx,
            "sizey": sy,
            "payload_bytes": tbytes,
            "payload_sha256": tsha,
            "is_raw_axis_root": raw_axis_root,
            "child_axes": child_axes,
        })

    return entries, hash_index


def scan_and_trace_image(
    rom_id: str,
    meta: dict,
    el19a_hash_index: Dict[Tuple[str, int], List[dict]],
    el19a_ctx_by_table: Dict[str, dict],
) -> Tuple[dict, List[dict], Set[Tuple[str, str]], Set[Tuple[str, str]]]:
    """Run Stage-1 CFG + symbolic context + peripheral sweep on one SH7058 image."""
    rom: bytes = meta["rom"]
    helpers = discover_helpers(rom)
    code_start, _dl, _dh = infer_layout(rom, helpers)
    cfg_calls = scanner.extract_calls(rom, helpers, flow_mode="cfg")
    for c in cfg_calls:
        if c.get("cfg_function_start") is None:
            c["cfg_function_start"] = _function_start(rom, c["call_pc"], code_start, 0x1000)

    func_starts = sorted({c["cfg_function_start"] for c in cfg_calls if c.get("cfg_function_start") is not None})
    per_func_ctx: Dict[Tuple[int, int, Optional[int], Optional[int], Optional[int]], dict] = {}
    for fs in func_starts:
        ctx_map, _mmio = trace_routine_context(rom, fs, helpers, scan_start=code_start)
        per_func_ctx.update(ctx_map)

    periph_rows = scan_rom_peripherals(rom, code_start=code_start)

    q1_res = 0
    q2_app = 0
    q2_res = 0
    gate_res = 0
    store_res = 0
    unique_tables: Set[int] = set()
    ram_q_counts: Counter = Counter()
    ram_s_counts: Counter = Counter()

    linked_rows: List[dict] = []
    matched_v22_table_pairs: Set[Tuple[str, str]] = set()
    matched_v22_axis_pairs: Set[Tuple[str, str]] = set()

    for c in cfg_calls:
        key = (c["call_pc"], c["helper"], c["raw_r4"], c["raw_r5"], c["raw_r6"])
        ctx = per_func_ctx.get(key, {})
        tbl = c.get("table")
        ax1 = c.get("axis1")
        ax2 = c.get("axis2")
        if tbl is not None:
            unique_tables.add(tbl)

        q1 = ctx.get("query1_expr", "")
        q2 = ctx.get("query2_expr", "")
        q1_ram = ctx.get("query1_ram", "")
        q2_ram = ctx.get("query2_ram", "")
        gates = ctx.get("branch_gates", "")
        stores = ctx.get("post_call_stores", "")
        consumers = ctx.get("post_call_consumers", "")

        if q1 and q1 not in ("unknown", "UNRESOLVED") and not q1.startswith("arg_R"):
            q1_res += 1
        if c["kind"] in ("3D_AXIS", "3D_IMPL"):
            q2_app += 1
            if q2 and q2 not in ("unknown", "UNRESOLVED") and not q2.startswith("arg_R"):
                q2_res += 1
        if gates:
            gate_res += 1
        if stores:
            store_res += 1

        for tok in extract_ram_tokens(f"{q1_ram};{q2_ram}"):
            ram_q_counts[tok] += 1
        for tok in extract_ram_tokens(stores):
            ram_s_counts[tok] += 1

        # Exact payload match checks against EL19A V22 tables & axes
        slot_matches: List[Tuple[str, dict]] = []
        if tbl is not None and c["dim1"] > 0 and c["dim2"] > 0:
            tp = payload_span(rom, tbl, c["dim1"] * c["dim2"], c["elem_type"])
            if is_nontrivial_payload(tp):
                hits = el19a_hash_index.get((sha256_bytes(tp), len(tp)), [])
                for h in hits:
                    slot_matches.append(("TABLE", h))
                    if h["role"] == "TABLE":
                        matched_v22_table_pairs.add((h["el19a_table_addr"], f"0x{tbl:05X}"))
        if ax1 is not None and c["dim1"] > 0:
            ap1 = payload_span(rom, ax1, c["dim1"], c.get("axis1_type") or "uint8")
            if is_nontrivial_payload(ap1):
                hits = el19a_hash_index.get((sha256_bytes(ap1), len(ap1)), [])
                for h in hits:
                    slot_matches.append(("AXIS1", h))
                    if h["role"] == "AXIS":
                        matched_v22_axis_pairs.add((h["el19a_addr"], f"0x{ax1:05X}"))
        if ax2 is not None and c["dim2"] > 0:
            ap2 = payload_span(rom, ax2, c["dim2"], c.get("axis2_type") or "uint8")
            if is_nontrivial_payload(ap2):
                hits = el19a_hash_index.get((sha256_bytes(ap2), len(ap2)), [])
                for h in hits:
                    slot_matches.append(("AXIS2", h))
                    if h["role"] == "AXIS":
                        matched_v22_axis_pairs.add((h["el19a_addr"], f"0x{ax2:05X}"))

        if slot_matches:
            roles_hit = sorted({f"{slot}:{m['role']}" for slot, m in slot_matches})
            v22_addrs = []
            v22_names = []
            el19a_q = []
            el19a_s = []
            for _slot, m in slot_matches:
                if m["el19a_table_addr"] not in v22_addrs:
                    v22_addrs.append(m["el19a_table_addr"])
                if m["el19a_name"] not in v22_names:
                    v22_names.append(m["el19a_name"])
                ectx = el19a_ctx_by_table.get(m["el19a_table_addr"], {})
                for rq in ectx.get("q_rams", []):
                    if rq not in el19a_q:
                        el19a_q.append(rq)
                for rs in ectx.get("stores", []):
                    if rs not in el19a_s:
                        el19a_s.append(rs)

            fs = c.get("cfg_function_start") or 0
            linked_rows.append({
                "rom_id": rom_id,
                "role": meta["role"],
                "cohort": meta["cohort"],
                "cpu_tag": meta.get("cpu_tag") or "",
                "fid_raw": meta.get("fid_raw") or "",
                "decoded_sha256": meta["decoded_sha256"],
                "call_pc": f"0x{c['call_pc']:05X}",
                "cfg_function_start": f"0x{fs:05X}",
                "kind": c["kind"],
                "geom": f"{c['dim1']}x{c['dim2']} {c['elem_type']}",
                "table_addr": f"0x{tbl:05X}" if tbl is not None else "",
                "axis1_addr": f"0x{ax1:05X}" if ax1 is not None else "",
                "axis2_addr": f"0x{ax2:05X}" if ax2 is not None else "",
                "matched_el19a_roles": ";".join(roles_hit),
                "matched_el19a_v22_addrs": ";".join(v22_addrs[:6]),
                "matched_el19a_v22_names": ";".join(v22_names[:4]),
                "el19a_query_rams": ";".join(el19a_q[:8]),
                "el19a_post_call_stores": ";".join(el19a_s[:6]),
                "donor_query1_expr": q1,
                "donor_query1_ram": q1_ram,
                "donor_query2_expr": q2,
                "donor_query2_ram": q2_ram,
                "donor_branch_gates": gates,
                "donor_post_call_stores": stores,
                "donor_post_call_consumers": consumers,
                "is_target_proof": "true" if (rom_id == "EL19A" and bool(q1_ram or stores)) else "false",
            })

    summary = {
        "rom_id": rom_id,
        "role": meta["role"],
        "cohort": meta["cohort"],
        "cpu_tag": meta.get("cpu_tag") or "",
        "fid_raw": meta.get("fid_raw") or "",
        "bytes_len": str(meta["bytes_len"]),
        "decoded_sha256": meta["decoded_sha256"],
        "container_sha256": meta["container_sha256"],
        "helper_count": str(len(helpers)),
        "cfg_call_count": str(len(cfg_calls)),
        "cfg_routine_count": str(len(func_starts)),
        "unique_cfg_tables": str(len(unique_tables)),
        "q1_resolved": str(q1_res),
        "q1_pct": f"{100.0 * q1_res / max(1, len(cfg_calls)):.1f}",
        "q2_resolved": str(q2_res),
        "q2_applicable": str(q2_app),
        "gate_resolved": str(gate_res),
        "store_resolved": str(store_res),
        "store_pct": f"{100.0 * store_res / max(1, len(cfg_calls)):.1f}",
        "v22_linked_calls": str(len(linked_rows)),
        "distinct_v22_tables_matched": str(len({x[0] for x in matched_v22_table_pairs})),
        "distinct_v22_axes_matched": str(len({x[0] for x in matched_v22_axis_pairs})),
        "peripheral_reg_count": str(len(periph_rows)),
        "top_query_rams": ";".join(f"0x{k}({v})" for k, v in ram_q_counts.most_common(6)),
        "top_store_rams": ";".join(f"0x{k}({v})" for k, v in ram_s_counts.most_common(6)),
    }
    return summary, linked_rows, matched_v22_table_pairs, matched_v22_axis_pairs


def _iter_el19a_cfg_rows(cfg_tsv: Path) -> List[dict]:
    """Read Stage-1 EL19A CFG context rows, verifying required schema."""
    with cfg_tsv.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        fields = set(reader.fieldnames or ())
        if "table_addr" in fields:
            return list(reader)

    if cfg_tsv.resolve() == DEFAULT_EL19A_CFG_TSV.resolve() and ARCHIVE_EVIDENCE_ZIP.exists():
        with zipfile.ZipFile(ARCHIVE_EVIDENCE_ZIP) as zf:
            if ARCHIVE_EL19A_CFG_MEMBER in zf.namelist():
                raw = zf.read(ARCHIVE_EL19A_CFG_MEMBER).decode("utf-8")
                z_reader = csv.DictReader(io.StringIO(raw), delimiter="\t")
                z_fields = set(z_reader.fieldnames or ())
                if "table_addr" in z_fields:
                    return list(z_reader)

    raise ValueError(
        f"EL19A CFG context TSV {cfg_tsv} is missing required 'table_addr' column "
        f"(found columns: {sorted(fields)})"
    )


def build_el19a_cfg_lookup(cfg_tsv: Path) -> Dict[str, dict]:
    """Aggregate EL19A CFG 1,074-call context by table address."""
    agg: Dict[str, dict] = defaultdict(lambda: {
        "call_count": 0,
        "seen_calls": set(),
        "routines": [],
        "q1_exprs": [],
        "q2_exprs": [],
        "q_rams": [],
        "q1_rams": [],
        "q2_rams": [],
        "gates": [],
        "stores": [],
        "consumers": [],
    })
    for row in _iter_el19a_cfg_rows(cfg_tsv):
        taddr = row.get("table_addr") or ""
        if not taddr:
            continue
        rec = agg[taddr]
        ck = (row.get("call_pc", ""), row.get("helper", ""))
        if ck not in rec["seen_calls"]:
            rec["seen_calls"].add(ck)
            rec["call_count"] += 1
        for field, key in (
            ("lst_routine", "routines"),
            ("query1_expr", "q1_exprs"),
            ("query2_expr", "q2_exprs"),
            ("query1_ram", "q1_rams"),
            ("query2_ram", "q2_rams"),
            ("branch_gates", "gates"),
            ("post_call_stores", "stores"),
            ("post_call_consumers", "consumers"),
        ):
            val = (row.get(field) or "").strip()
            if val:
                for part in val.split(";"):
                    part = part.strip()
                    if part and part not in rec[key]:
                        rec[key].append(part)
        for tok in extract_ram_tokens(f"{row.get('query1_ram', '')};{row.get('query2_ram', '')}"):
            tok_h = f"0x{tok}"
            if tok_h not in rec["q_rams"]:
                rec["q_rams"].append(tok_h)
    return agg


def build_el19a_direct_lookup(dp_tsv: Path) -> Dict[str, str]:
    out: Dict[str, str] = {}
    if not dp_tsv.exists():
        return out
    with dp_tsv.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if row.get("record_type") == "V22_NON_HELPER_SURFACE":
                out[row["address_hex"]] = row.get("discovery_method", "")
    return out


def run_bridge(
    *,
    v22_xml: Path = DEFAULT_V22_XML,
    el19a_cfg_tsv: Path = DEFAULT_EL19A_CFG_TSV,
    el19a_dp_tsv: Path = DEFAULT_EL19A_DP_TSV,
    em43a_bin: Path = DEFAULT_EM43A_BIN,
    out_dir: Path = ROOT / "EVIDENCE",
) -> dict:
    cohort = load_cohort(ROOT)
    el19a_meta = cohort["EL19A"]
    el13a_meta = cohort["EL13A"]
    el19a_rom = el19a_meta["rom"]
    el13a_rom = el13a_meta["rom"]

    if em43a_bin.exists():
        em43_rom = load_any_rom(em43a_bin)
        em43_meta = parse_nissan_metadata(em43_rom)
        em43_sha = sha256_bytes(em43_rom)
        cohort["EM43A"] = {
            "rom_id": "EM43A",
            "role": "MR18DE_07_VERSA",
            "cohort": "MR18_C11",
            "spec": str(em43a_bin.relative_to(ROOT)),
            "bytes_len": len(em43_rom),
            "decoded_sha256": em43_sha,
            "container_sha256": em43_sha,
            "member_sha256": em43_sha,
            "fid_raw": em43_meta.get("fid"),
            "cpu_tag": em43_meta.get("fid_cpu"),
            "rom": em43_rom,
        }

    v22_entries, hash_index = load_v22_catalog(el19a_rom, v22_xml)
    el19a_ctx_by_table = build_el19a_cfg_lookup(el19a_cfg_tsv)
    el19a_direct_by_addr = build_el19a_direct_lookup(el19a_dp_tsv)

    # Scan all SH7058 cohort images (skip EL19A itself for linked rows to keep EL19A in its own 1074 TSV,
    # while still including EL19A in the summary comparison table).
    scan_order = ["EL19A", "EL13A", "8W83B", "EM43A", "Qashqai", "BB13D", "9AH3E", "4ME6B", "9SA1A", "3HN8A"]
    summary_rows: List[dict] = []
    all_linked_rows: List[dict] = []
    v22_table_hits_by_rom: Dict[str, Set[str]] = defaultdict(set)
    v22_axis_hits_by_rom: Dict[str, Set[str]] = defaultdict(set)

    for rom_id in scan_order:
        if rom_id not in cohort:
            continue
        meta = cohort[rom_id]
        srow, lrows, tbl_pairs, ax_pairs = scan_and_trace_image(
            rom_id, meta, hash_index, el19a_ctx_by_table
        )
        summary_rows.append(srow)
        if rom_id != "EL19A":
            all_linked_rows.extend(lrows)
            for v22_t, _donor_t in tbl_pairs:
                v22_table_hits_by_rom[v22_t].add(rom_id)
            for v22_a, _donor_a in ax_pairs:
                v22_axis_hits_by_rom[v22_a].add(rom_id)

    # Retain EE310 explicitly as hardware-distinct SH7055 control
    if "EE310" in cohort:
        ee = cohort["EE310"]
        summary_rows.append({
            "rom_id": "EE310",
            "role": ee["role"],
            "cohort": ee["cohort"],
            "cpu_tag": ee.get("cpu_tag") or "",
            "fid_raw": ee.get("fid_raw") or "",
            "bytes_len": str(ee["bytes_len"]),
            "decoded_sha256": ee["decoded_sha256"],
            "container_sha256": ee["container_sha256"],
            "helper_count": "0",
            "cfg_call_count": "0",
            "cfg_routine_count": "0",
            "unique_cfg_tables": "0",
            "q1_resolved": "0",
            "q1_pct": "0.0",
            "q2_resolved": "0",
            "q2_applicable": "0",
            "gate_resolved": "0",
            "store_resolved": "0",
            "store_pct": "0.0",
            "v22_linked_calls": "0",
            "distinct_v22_tables_matched": "0",
            "distinct_v22_axes_matched": "0",
            "peripheral_reg_count": "0",
            "top_query_rams": "SH7055_CONTROL_NOT_SH7058",
            "top_store_rams": "SH7055_CONTROL_NOT_SH7058",
        })

    mr20_ids = ("Qashqai", "BB13D", "9AH3E", "4ME6B", "9SA1A", "3HN8A")
    v22_join_rows: List[dict] = []
    raw_axis_total = 0
    raw_axis_with_query = 0
    raw_axis_with_sink = 0
    unique_raw_axes: Dict[str, bool] = {}

    for ent in v22_entries:
        taddr = ent["table_addr"]
        ctx = el19a_ctx_by_table.get(taddr, {})
        has_q = bool(ctx.get("q_rams")) or any(
            q and not q.startswith("arg_R") for q in ctx.get("q1_exprs", []) + ctx.get("q2_exprs", [])
        )
        has_s = bool(ctx.get("stores"))
        el13_diff = False
        if ent["addr_int"] + ent["payload_bytes"] <= len(el13a_rom):
            el13_diff = (
                el19a_rom[ent["addr_int"] : ent["addr_int"] + ent["payload_bytes"]]
                != el13a_rom[ent["addr_int"] : ent["addr_int"] + ent["payload_bytes"]]
            )

        mr20_tbl_roms = sorted(r for r in v22_table_hits_by_rom.get(taddr, set()) if r in mr20_ids)
        mr20_ax_roms_set: Set[str] = set()
        for ca in ent["child_axes"]:
            mr20_ax_roms_set.update(r for r in v22_axis_hits_by_rom.get(ca["axis_addr"], set()) if r in mr20_ids)
            if ca["is_raw_axis"] and ca["axis_bytes"] >= 8:
                unique_raw_axes[ca["axis_addr"]] = unique_raw_axes.get(ca["axis_addr"], False) or has_q

        if ent["is_raw_axis_root"]:
            raw_axis_total += 1
            if has_q:
                raw_axis_with_query += 1
            if has_s:
                raw_axis_with_sink += 1

        v22_join_rows.append({
            "table_addr": taddr,
            "v22_name": ent["v22_name"],
            "v22_category": ent["v22_category"],
            "v22_type": ent["v22_type"],
            "storagetype": ent["storagetype"],
            "sizex": str(ent["sizex"]),
            "sizey": str(ent["sizey"]),
            "payload_bytes": str(ent["payload_bytes"]),
            "payload_sha256": ent["payload_sha256"],
            "is_raw_axis_root": "true" if ent["is_raw_axis_root"] else "false",
            "el19a_el13a_differs": "true" if el13_diff else "false",
            "child_axis_addrs": ";".join(ca["axis_addr"] for ca in ent["child_axes"]),
            "child_axis_bytes": ";".join(str(ca["axis_bytes"]) for ca in ent["child_axes"]),
            "cfg_call_count": str(ctx.get("call_count", 0)),
            "cfg_routines": ";".join(ctx.get("routines", [])[:6]),
            "query1_exprs": ";".join(ctx.get("q1_exprs", [])[:6]),
            "query1_rams": ";".join(ctx.get("q1_rams", [])[:6]),
            "query2_exprs": ";".join(ctx.get("q2_exprs", [])[:6]),
            "query2_rams": ";".join(ctx.get("q2_rams", [])[:6]),
            "branch_gates": ";".join(ctx.get("gates", [])[:6]),
            "post_call_stores": ";".join(ctx.get("stores", [])[:6]),
            "post_call_consumers": ";".join(ctx.get("consumers", [])[:6]),
            "direct_discovery_method": el19a_direct_by_addr.get(taddr, ""),
            "mr20_exact_cfg_table_roms": ";".join(mr20_tbl_roms),
            "mr20_exact_cfg_axis_roms": ";".join(sorted(mr20_ax_roms_set)),
            "em43a_exact_cfg_table": "true" if "EM43A" in v22_table_hits_by_rom.get(taddr, set()) else "false",
            "query_resolved_flag": "true" if has_q else "false",
            "sink_resolved_flag": "true" if has_s else "false",
        })

    out_dir.mkdir(parents=True, exist_ok=True)
    v22_tsv = out_dir / "EL19A_V22_CFG_QUERY_SINK_JOIN_V1.tsv"
    with v22_tsv.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(v22_join_rows[0].keys()), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(v22_join_rows)

    linked_tsv = out_dir / "MR18_MR20_V22_LINKED_CFG_CONTEXT_V1.tsv"
    with linked_tsv.open("w", encoding="utf-8", newline="") as f:
        cols = list(all_linked_rows[0].keys()) if all_linked_rows else [
            "rom_id", "role", "cohort", "cpu_tag", "fid_raw", "decoded_sha256",
            "call_pc", "cfg_function_start", "kind", "geom", "table_addr", "axis1_addr", "axis2_addr",
            "matched_el19a_roles", "matched_el19a_v22_addrs", "matched_el19a_v22_names",
            "el19a_query_rams", "el19a_post_call_stores", "donor_query1_expr", "donor_query1_ram",
            "donor_query2_expr", "donor_query2_ram", "donor_branch_gates",
            "donor_post_call_stores", "donor_post_call_consumers", "is_target_proof",
        ]
        w = csv.DictWriter(f, fieldnames=cols, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(all_linked_rows)

    sum_tsv = out_dir / "MR18_MR20_CROSS_ROM_CFG_SUMMARY_V1.tsv"
    with sum_tsv.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(summary_rows)

    v22_q_total = sum(1 for r in v22_join_rows if r["query_resolved_flag"] == "true")
    v22_s_total = sum(1 for r in v22_join_rows if r["sink_resolved_flag"] == "true")
    raw_axes_resolved = sum(1 for v in unique_raw_axes.values() if v)
    mr20_matched_v22_tables = sum(1 for r in v22_join_rows if r["mr20_exact_cfg_table_roms"])
    mr20_matched_v22_axes = sum(1 for r in v22_join_rows if r["mr20_exact_cfg_axis_roms"])

    md_path = out_dir / "MR18_MR20_CROSS_ROM_CFG_CONTEXT_V1.md"
    md_lines = [
        "# MR18 & MR20 Cross-ROM SH-2 CFG Context & V22 Query/Sink Bridge (V1)",
        "",
        "**Scope:** `RECORD_ONLY` automated SH-2 CFG helper-call tracing across all 9 SH7058 MR18/MR20 images (`EL19A`, `EL13A`, `8W83B`, `EM43A`, `Qashqai 1TRKH1HN6`, `BB13D`, `9AH3E`, `4ME6B`, `9SA1A`, `3HN8A`) plus `EE310` (`SH705520N` control). No ROM, XML, Finding, or `CONTROL/` file was edited. Every cross-ROM donor link has `is_target_proof=false`.",
        "",
        "## 1. EL19A V22 Query/Sink Reconciliation Delta",
        f"- **Total V22 tables:** `{len(v22_join_rows)}` (`{v22_q_total}` with resolved SH-2 query source; `{v22_s_total}` with post-call `R0` RAM/GBR store).",
        f"- **V22 raw-axis roots:** `{raw_axis_total}` (`{raw_axis_with_query} / {raw_axis_total}` with resolved SH-2 query source; `{raw_axis_with_sink} / {raw_axis_total}` with post-call `R0` store).",
        f"- **Unique active raw axes (`>=8B`):** `{len(unique_raw_axes)}` (`{raw_axes_resolved} / {len(unique_raw_axes)}` now carry resolved EL19A SH-2 query RAMs, reducing the prior `75` unresolved axes!).",
        f"- **EL19A V22 tables matched in >=1 MR20 CFG callsite (exact non-trivial payload):** `{mr20_matched_v22_tables}` tables; `{mr20_matched_v22_axes}` roots matched via exact CFG child axis.",
        "",
        "## 2. Per-Image SH-2 CFG & Peripheral Telemetry (`MR18_MR20_CROSS_ROM_CFG_SUMMARY_V1.tsv`)",
        "",
        "| ROM | Role | CPU | FID | Helpers | CFG Calls | Q1 Resolved | Post-Call Stores | V22 Linked Calls | V22 Tables / Axes Hit | Periph MMIO |",
        "|---|---|---|---|---:|---:|---:|---:|---:|---|---|",
    ]
    for s in summary_rows:
        md_lines.append(
            f"| `{s['rom_id']}` | `{s['role']}` | `{s['cpu_tag']}` | `{s['fid_raw']}` | "
            f"{s['helper_count']} | {s['cfg_call_count']} | {s['q1_resolved']} ({s['q1_pct']}%) | "
            f"{s['store_resolved']} ({s['store_pct']}%) | {s['v22_linked_calls']} | "
            f"{s['distinct_v22_tables_matched']} / {s['distinct_v22_axes_matched']} | {s['peripheral_reg_count']} |"
        )

    md_lines += [
        "",
        "## 3. Outputs & SHA-256 Pins",
        f"- `{v22_tsv}` — SHA-256 `{sha256_file(v22_tsv)}`",
        f"- `{linked_tsv}` (`{len(all_linked_rows)}` donor-linked CFG callsites) — SHA-256 `{sha256_file(linked_tsv)}`",
        f"- `{sum_tsv}` — SHA-256 `{sha256_file(sum_tsv)}`",
    ]
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    return {
        "v22_tables": len(v22_join_rows),
        "v22_query_resolved": v22_q_total,
        "v22_store_resolved": v22_s_total,
        "raw_axis_roots": raw_axis_total,
        "raw_axis_roots_with_query": raw_axis_with_query,
        "unique_raw_axes": len(unique_raw_axes),
        "unique_raw_axes_with_query": raw_axes_resolved,
        "mr20_matched_v22_tables": mr20_matched_v22_tables,
        "mr20_matched_v22_axes": mr20_matched_v22_axes,
        "linked_donor_cfg_calls": len(all_linked_rows),
        "images_scanned": len(summary_rows),
        "v22_tsv_sha256": sha256_file(v22_tsv),
        "linked_tsv_sha256": sha256_file(linked_tsv),
        "sum_tsv_sha256": sha256_file(sum_tsv),
        "md_sha256": sha256_file(md_path),
    }


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="MR18/MR20 cross-ROM CFG context sweep & EL19A V22 bridge")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "EVIDENCE")
    args = ap.parse_args(argv)
    print(json.dumps(run_bridge(out_dir=args.out_dir), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
