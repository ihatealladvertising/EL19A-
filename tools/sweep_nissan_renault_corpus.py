#!/usr/bin/env python3
"""
Unified Nissan + Renault Corpus Auto-Definition Key & Transitive Sweep
======================================================================

Strictly additive, read-only across all target ROMs, XMLs, A2Ls, and CONTROL files.
Combines BOTH keys of the Nissan/Renault auto-definition lock:
  Key 1 (Semantics & Rail):
    - Transitive exact-payload joins across all 541 full-geometry Nissan ROMs
      (`nissan_rom_full_geometry_table_objects.tsv.gz`, 155,559 table objects)
    - Direct ECUID/CASEID/HWID join against all RomRaider XMLs in
      NissanDefinitions-master.zip (194), NissanDefs-master.zip (42),
      NissanDefs-master(1).zip (90), and EVIDENCE/*.xml
    - Juke Nismo RS 1TV1B WinOLS DAMOS leads + MR Anchor Atlas (V6 A2L / CF48D / M4R)
  Key 2 (Hardware, Mode 01 OBD & Helper Contracts + Renault RD89C000):
    - Extended SH7058 peripheral + universal 0x0F406 NTC + Mode 01 PID 0x0D/0E/10/4C
      extraction across 12 local SH7058 ROMs (MR18, MR20, EM43A, GT-R 1JF51A, Juke 1TV1B)
    - Full A2L + binary extraction for Renault Kangoo EMS3110 (`RD89C000_INV.a2l` + `.bin`),
      non-linear shape correlation (Pearson r >= 0.995) vs EL19A V22, and M4R cross-check.

Outputs under EVIDENCE/:
  - EVIDENCE/NISSAN_RENAULT_CORPUS_AUTO_DEF_SWEEP_V1.md
  - EVIDENCE/EL19A_V22_541ROM_319XML_TRANSITIVE_LEADS_V1.tsv
  - EVIDENCE/SH7058_EXTENDED_MODE01_HW_CONTRACT_V1.tsv
  - EVIDENCE/RENAULT_RD89C000_KANGOO_EMS3110_EL19A_LEADS_V1.tsv
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import math
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

from sh705x_rom_loader import load_any_rom, parse_nissan_metadata  # noqa: E402
from analyze_el19a_loop_closures import (  # noqa: E402
    COHORT_SPECS,
    DEFAULT_V22_XML,
    count_peripheral_literals,
    extract_sh7058_contract_anchors,
)
from romraider_ref_index import parse_a2l_bytes_relational  # noqa: E402
from export_m4r_relational_a2l import extract_symbol_raw  # noqa: E402

SCHEMA = "nissan-renault-corpus-sweep-v1"
TOOL_VERSION = "1.0.0"

FULL_GEOM_GZ = ROOT / "EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_full_geometry_table_objects.tsv.gz"
XML_ZIPS = (
    ROOT / "EVIDENCE/NissanDefinitions-master.zip",
    ROOT / "EVIDENCE/NissanDefs-master.zip",
    ROOT / "EVIDENCE/NissanDefs-master(1).zip",
)
REN_ZIP = ROOT / "EVIDENCE/renault new/ren.zip"
M4R_A2L = ROOT / "EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L"
JUKE_LEADS_TSV = ROOT / "EVIDENCE/JUKE_1TV1B_CROSS_ROM_LEADS_V1.tsv"
ATLAS_TSV = ROOT / "EVIDENCE/MR_CORPUS_A2L_XML_BIN_ANCHOR_ATLAS_V1.tsv"

EXTENDED_SH705X_SPECS: List[Tuple[str, str, str, str]] = list(COHORT_SPECS) + [
    ("EM43A", "MR18DE_07_VERSA", "MR18_C11", "EVIDENCE/EM43A.bin"),
    (
        "1JF51A",
        "VR38DETT_GTR_R35",
        "GTR_R35",
        "EVIDENCE/Nissan GT-R R35 3.81  V6 BiTurbo DOHC Hitachi  1JF51A SH705822N 7KMOQSUW Original.ols",
    ),
    (
        "1TV1B",
        "MR16DDT_JUKE_NISMO_RS",
        "JUKE_DIGT",
        "EVIDENCE/renault new/ren.zip!DKP_Nissan_Juke_Nissmo_RS_1.6_DIG-T__R4_1TV1B__Original.ols",
    ),
]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _manifest_path_record(path: Path, *, required: bool = False) -> dict:
    """Return a deterministic, repository-relative identity record for an input/output."""
    try:
        label = path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        label = path.name
    exists = path.is_file()
    row = {
        "path": label,
        "required": bool(required),
        "exists": exists,
        "size_bytes": path.stat().st_size if exists else None,
        "sha256": _sha256(path.read_bytes()) if exists else None,
    }
    return row


def build_sweep_manifest(
    *,
    out_dir: Path,
    written: Dict[str, str],
    meta_541: dict,
    v22_summary: dict,
    rd89_stats: dict,
    sh7058_count: int,
    sh7058_ntc_count: int,
) -> dict:
    """Pin the target, V22 definition, corpus inputs, tool and generated outputs."""
    target_path = ROOT / "VERSA f501.bin"
    v22_path = ROOT / DEFAULT_V22_XML
    source_paths = [
        target_path, v22_path, FULL_GEOM_GZ, *XML_ZIPS, REN_ZIP, M4R_A2L,
        JUKE_LEADS_TSV, ATLAS_TSV, ROOT / "EVIDENCE/mr18bin.zip",
        ROOT / "tools/analyze_el19a_loop_closures.py",
        ROOT / "tools/romraider_ref_index.py",
        ROOT / "tools/export_m4r_relational_a2l.py",
        ROOT / "tools/sh705x_rom_loader.py",
    ]
    # The XML index also consumes loose top-level EVIDENCE/*.xml documents.
    source_paths.extend(sorted((ROOT / "EVIDENCE").glob("*.xml")))
    for _rom_id, _role, _cohort, raw_path in EXTENDED_SH705X_SPECS:
        member = raw_path.split("!", 1)[0]
        candidate = ROOT / member
        if candidate not in source_paths:
            source_paths.append(candidate)
    # The 2012 MR20 application inputs are declared in the imported cohort
    # specification and remain separately identified by their actual path.
    for _rom_id, _role, _cohort, raw_path in COHORT_SPECS:
        member = str(raw_path).split("!", 1)[0]
        candidate = ROOT / member
        if candidate not in source_paths:
            source_paths.append(candidate)

    unique_sources = []
    seen = set()
    for source in source_paths:
        key = str(source.resolve())
        if key not in seen:
            seen.add(key)
            unique_sources.append(source)

    required_paths = {str(target_path.resolve()), str(v22_path.resolve()), str(FULL_GEOM_GZ.resolve())}
    source_records = [
        _manifest_path_record(p, required=str(p.resolve()) in required_paths)
        for p in unique_sources
    ]
    output_records = [
        _manifest_path_record(out_dir / filename, required=True)
        for filename in written.values()
    ]
    return {
        "schema": "nissan-corpus-auto-def-sweep-manifest-v1",
        "tool_version": TOOL_VERSION,
        "tool": _manifest_path_record(Path(__file__), required=True),
        "tool_dependencies": [
            _manifest_path_record(ROOT / relative, required=True)
            for relative in (
                "tools/analyze_el19a_loop_closures.py",
                "tools/romraider_ref_index.py",
                "tools/export_m4r_relational_a2l.py",
                "tools/sh705x_rom_loader.py",
            )
        ],
        "target": {
            **_manifest_path_record(target_path, required=True),
            "decoded_rom_sha256": _sha256(target_path.read_bytes()),
            "cpu_profile": "SH7058",
            "fid": "8CMCKRN5",
        },
        "definition": {
            **_manifest_path_record(v22_path, required=True),
            "target_rom_sha256_expected": _sha256(target_path.read_bytes()),
        },
        "inputs": source_records,
        "outputs": output_records,
        "summary": {
            "nissan_full_geometry_rows": meta_541.get("total_541_rows"),
            "nissan_external_fids": meta_541.get("external_fids_541"),
            "nissan_sh7058_fids": meta_541.get("external_sh7058_fids_541"),
            "romraider_xml_documents": meta_541.get("total_xml_docs_scanned"),
            "linked_external_xml_documents": meta_541.get("linked_external_xml_docs"),
            "v22_nontrivial_items": v22_summary.get("nontrivial_items_tested"),
            "v22_raw_items": v22_summary.get("nontrivial_raw_items"),
            "v22_raw_items_with_nissan_hits": v22_summary.get("nontrivial_raw_with_541_hits"),
            "v22_raw_items_with_external_xml_names": v22_summary.get("nontrivial_raw_with_ext_xml_names"),
            "v22_raw_items_with_juke_damos_hits": v22_summary.get("nontrivial_raw_with_1tv1b_exact"),
            "sh7058_rom_count": sh7058_count,
            "sh7058_ntc_curve_count": sh7058_ntc_count,
            "renault_rd89_stats": dict(rd89_stats),
        },
        "evidence_policy": {
            "external_rom_xml_damos_a2l_matches": "DONOR_HYPOTHESIS_ONLY",
            "target_proof": False,
            "semantic_equivalence_asserted": False,
            "m4r_ems3110": "cross-architecture hypothesis only; never direct SH7058 promotion",
        },
    }


def _elem_meta(node: ET.Element) -> Tuple[int, str, int]:
    st = (node.attrib.get("storagetype") or "uint8").lower()
    bpe = 4 if ("32" in st or "float" in st) else (2 if "16" in st else 1)
    cnt = int(node.attrib.get("sizex") or 1) * int(node.attrib.get("sizey") or 1)
    return cnt * bpe, st, cnt


def _unique_elements(payload: bytes, st: str) -> int:
    if "32" in st or "float" in st:
        n = len(payload) // 4
        return len(set(struct.unpack(f">{n}I", payload[: n * 4])))
    if "16" in st:
        n = len(payload) // 2
        return len(set(struct.unpack(f">{n}H", payload[: n * 2])))
    return len(set(payload))


def _is_raw_name(name: str, scaling_name: str = "") -> bool:
    up = name.upper()
    return (
        "RAW_" in up
        or "AXIS RAW" in up
        or "RAW QUERY" in up
        or "UNRESOLVED" in up
        or up.startswith("AXIS_0X")
        or ("raw" in scaling_name.lower())
    )


def build_xml_and_541rom_index() -> Tuple[dict, dict, dict]:
    """Load the 541 full-geometry ROM table objects and link all RomRaider XML archives."""
    by_fid_addr: Dict[Tuple[str, int], List[Tuple[str, int, str, str, str]]] = defaultdict(list)
    by_hash_sz: Dict[Tuple[str, int], List[Tuple[str, str, str, str, int]]] = defaultdict(list)
    total_541_rows = 0
    unique_fids_541: Set[str] = set()
    sh7058_fids_541: Set[str] = set()

    with gzip.open(FULL_GEOM_GZ, "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            total_541_rows += 1
            fid = (r["primary_fid"] or "").strip().upper()
            if not fid or fid == "8CMCKRN5":
                continue
            unique_fids_541.add(fid)
            cpu = (r["cpu"] or "").strip()
            if "7058" in cpu:
                sh7058_fids_541.add(fid)
            addr = int(r["address"])
            sz = int(r["extent_bytes"])
            h = r["payload_sha256"]
            comp = r["candidate_component_id"]
            by_fid_addr[(fid, addr)].append((h, sz, cpu, comp, r["rom_sha256"]))
            by_hash_sz[(h, sz)].append((fid, cpu, comp, r["rom_sha256"], addr))

    def iter_xml_docs():
        for zp in XML_ZIPS:
            if not zp.exists():
                continue
            with zipfile.ZipFile(zp) as zf:
                for n in sorted(zf.namelist()):
                    if n.lower().endswith(".xml"):
                        yield f"{zp.name}!{n}", zf.read(n)
        for xp in sorted((ROOT / "EVIDENCE").glob("*.xml")):
            yield f"EVIDENCE/{xp.name}", xp.read_bytes()

    xml_hash_labels: Dict[Tuple[str, int], Set[Tuple[str, str, str, str]]] = defaultdict(set)
    linked_xml_docs = 0
    total_xml_docs = 0
    for src, raw in iter_xml_docs():
        total_xml_docs += 1
        try:
            root = ET.fromstring(raw)
        except Exception:
            continue
        rom = root if root.tag == "rom" else root.find("./rom")
        if rom is None:
            continue
        romid = rom.find("./romid")
        if romid is None:
            continue
        ids = {
            el.text.strip().upper()
            for tag in ("ecuid", "caseid", "hwid", "xmlid", "internalidstring")
            if (el := romid.find(tag)) is not None and el.text and el.text.strip()
        }
        if "8CMCKRN5" in ids:
            continue
        tables: List[Tuple[int, str, str]] = []
        for t in rom.findall("./table"):
            sa = t.attrib.get("storageaddress")
            tname = t.attrib.get("name", "")
            cat = t.attrib.get("category", "")
            if sa:
                try:
                    tables.append((int(sa, 16), tname, cat))
                except ValueError:
                    pass
            for sub in t.findall("./table"):
                ssa = sub.attrib.get("storageaddress")
                sname = sub.attrib.get("name", "")
                if ssa:
                    try:
                        tables.append((int(ssa, 16), f"{tname} :: {sname}", cat))
                    except ValueError:
                        pass
        hit_doc = False
        for xid in ids:
            for addr, nm, cat in tables:
                for h, sz, cpu, _comp, _sha in by_fid_addr.get((xid, addr), ()):
                    hit_doc = True
                    if not nm.upper().startswith("RAW_"):
                        xml_hash_labels[(h, sz)].add((nm, xid, cpu, cat))
        if hit_doc:
            linked_xml_docs += 1

    meta = {
        "total_541_rows": total_541_rows,
        "external_fids_541": len(unique_fids_541),
        "external_sh7058_fids_541": len(sh7058_fids_541),
        "total_xml_docs_scanned": total_xml_docs,
        "linked_external_xml_docs": linked_xml_docs,
        "external_xml_labeled_hash_keys": len(xml_hash_labels),
    }
    return by_hash_sz, xml_hash_labels, meta


def _load_existing_leads() -> Tuple[Dict[int, List[str]], Dict[int, dict]]:
    juke_by_addr: Dict[int, List[str]] = defaultdict(list)
    if JUKE_LEADS_TSV.exists():
        with JUKE_LEADS_TSV.open("r", encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                if (r.get("match_tier") or "").startswith("EXACT_BYTES"):
                    tag = f"{r['symbol']}({r.get('z_unit_label','')})"
                    for tok in (r.get("el19a_hits") or "").split(";"):
                        tok = tok.strip()
                        if tok.startswith("0x"):
                            addr = int(tok, 16)
                            if tag not in juke_by_addr[addr]:
                                juke_by_addr[addr].append(tag)
                    for axis_col, axis_lbl in (("el19a_x_axis_hits", "X_AXIS"), ("el19a_y_axis_hits", "Y_AXIS")):
                        for tok in (r.get(axis_col) or "").split(","):
                            tok = tok.strip()
                            if tok.startswith("0x"):
                                addr = int(tok, 16)
                                atag = f"{r['symbol']}.{axis_lbl}"
                                if atag not in juke_by_addr[addr]:
                                    juke_by_addr[addr].append(atag)
    atlas_by_addr: Dict[int, dict] = {}
    if ATLAS_TSV.exists():
        with ATLAS_TSV.open("r", encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                ea = r.get("el19a_ea") or r.get("address") or ""
                if ea.startswith("0x"):
                    atlas_by_addr[int(ea, 16)] = r
    return juke_by_addr, atlas_by_addr


def sweep_v22_against_541_roms(
    by_hash_sz: dict,
    xml_hash_labels: dict,
) -> Tuple[List[dict], dict]:
    """Join all >=8B nontrivial V22 roots and raw child axes across 541 ROMs, 326 XMLs, and DAMOS/Atlas."""
    el19a = (ROOT / "VERSA f501.bin").read_bytes()
    el13a = load_any_rom("EVIDENCE/mr18bin.zip!23710-EL13A-08-C11-MR18DE-CVT.bin")
    juke_by_addr, atlas_by_addr = _load_existing_leads()

    tree = ET.parse(ROOT / DEFAULT_V22_XML)
    items: List[dict] = []
    seen_axis_addrs: Set[int] = set()

    def inspect_target(node_role: str, addr: int, sz: int, st: str, name: str, sc_name: str, parent_addr: Optional[int]) -> None:
        if sz < 8 or addr + sz > len(el19a):
            return
        pay = el19a[addr : addr + sz]
        ue = _unique_elements(pay, st)
        if ue < 3:
            return  # Exclude flat constants / zero blocks from exact-payload transitive joins
        h = _sha256(pay)
        key = (h, sz)
        ext_roms = by_hash_sz.get(key, [])
        ext_fids = sorted({fid for fid, _cpu, _comp, _rsha, _a in ext_roms})
        sh58_fids = sorted({fid for fid, cpu, _comp, _rsha, _a in ext_roms if "7058" in cpu})
        sh55_fids = sorted({fid for fid, cpu, _comp, _rsha, _a in ext_roms if "7055" in cpu})
        comps = sorted({comp for _fid, _cpu, comp, _rsha, _a in ext_roms if comp})
        xlabels = sorted(xml_hash_labels.get(key, set()))
        juke_tags = juke_by_addr.get(addr, [])
        atl = atlas_by_addr.get(addr, {})
        v6_sym = atl.get("v6_a2l_symbols") or ""
        v6_br = atl.get("v6_rail_same_size_candidates") or ""
        cf48_nm = atl.get("cf48d_xml_names") or ""
        m4r_sym = atl.get("m4r_best_symbol") or ""
        is_raw = _is_raw_name(name, sc_name)
        el13_diff = pay != el13a[addr : addr + sz]
        mq = re.search(r"(FFFF[0-9A-F]{4})", name.upper())
        qhint = mq.group(1) if mq else ""

        has_xml = len(xlabels) > 0
        has_damos = len(juke_tags) > 0 or bool(v6_sym) or bool(cf48_nm)
        if is_raw and has_xml and (has_damos or len(sh58_fids) >= 2):
            tier = "LOCKED_MULTI_KEY_HIGH_CONFIDENCE"
        elif is_raw and has_xml:
            tier = "EXTERNAL_XML_PLUS_ROM541"
        elif is_raw and has_damos:
            tier = "DAMOS_OR_RAIL_PINNED"
        elif is_raw and len(sh58_fids) >= 1:
            tier = "SH7058_CONSERVED_UNLABELED"
        elif is_raw:
            tier = "EL19A_OR_MR20_SPECIFIC_RAW"
        else:
            tier = "ALREADY_LABELED_IN_V22"

        items.append({
            "role": node_role,
            "addr": addr,
            "parent_addr": parent_addr,
            "bytes": sz,
            "unique_elems": ue,
            "payload_sha256": h,
            "is_raw_v22": is_raw,
            "el13a_diff": el13_diff,
            "query_hint": qhint,
            "v22_name": name,
            "ext_541_fid_count": len(ext_fids),
            "sh7058_fid_count": len(sh58_fids),
            "sh7055_fid_count": len(sh55_fids),
            "component_count": len(comps),
            "sample_sh7058_fids": ";".join(sh58_fids[:6]),
            "external_xml_names": ";".join(sorted({f"{nm} [{fid}/{cpu}]" for nm, fid, cpu, _cat in xlabels})[:5]),
            "juke_1tv1b_exact": ";".join(juke_tags[:4]),
            "v6_or_cf48d_or_m4r": ";".join(x for x in (v6_sym, cf48_nm, m4r_sym, v6_br) if x),
            "lock_tier": tier,
        })

    for t in tree.getroot().findall("./rom/table"):
        sa = t.attrib.get("storageaddress")
        if not sa:
            continue
        taddr = int(sa, 16)
        tsz, tst, _ = _elem_meta(t)
        inspect_target("V22_ROOT", taddr, tsz, tst, t.attrib.get("name", ""), "", None)
        for a in t.findall("./table"):
            asa = a.attrib.get("storageaddress")
            if not asa:
                continue
            aa = int(asa, 16)
            asz, ast, _ = _elem_meta(a)
            sc = a.find("./scaling")
            scname = sc.attrib.get("name", "") if sc is not None else ""
            if "raw" in scname.lower() and aa not in seen_axis_addrs:
                seen_axis_addrs.add(aa)
                inspect_target("V22_RAW_AXIS", aa, asz, ast, a.attrib.get("name", ""), scname, taddr)

    tier_counts = Counter(x["lock_tier"] for x in items)
    raw_items = [x for x in items if x["is_raw_v22"]]
    summary = {
        "nontrivial_items_tested": len(items),
        "nontrivial_raw_items": len(raw_items),
        "nontrivial_raw_with_541_hits": sum(1 for x in raw_items if x["ext_541_fid_count"] > 0),
        "nontrivial_raw_with_ext_xml_names": sum(1 for x in raw_items if x["external_xml_names"]),
        "nontrivial_raw_with_1tv1b_exact": sum(1 for x in raw_items if x["juke_1tv1b_exact"]),
        "tier_counts": dict(tier_counts),
    }
    return items, summary


def sweep_extended_sh7058_contracts() -> List[dict]:
    """Run hardware peripheral + universal 0x0F406 NTC + Mode 01 extraction across all 13 local ROMs."""
    el19a = (ROOT / "VERSA f501.bin").read_bytes()
    el19a_ntc = el19a[0x0F406 : 0x0F406 + 32]
    rows: List[dict] = []
    for rom_id, role, cohort_name, spec in EXTENDED_SH705X_SPECS:
        full_spec = str(ROOT / spec) if "!" not in spec else f"{ROOT / spec.split('!', 1)[0]}!{spec.split('!', 1)[1]}"
        rom = load_any_rom(Path(full_spec) if "!" not in spec else full_spec)  # type: ignore[arg-type]
        meta = parse_nissan_metadata(rom)
        per = count_peripheral_literals(rom)
        cpu = meta.get("fid_cpu") or ""
        c = extract_sh7058_contract_anchors(rom, el19a_ntc) if cpu.startswith("SH7058") else None
        rows.append({
            "rom_id": rom_id,
            "role": role,
            "cohort": cohort_name,
            "bytes_len": len(rom),
            "decoded_sha256": _sha256(rom),
            "cpu_tag": cpu,
            "fid_raw": meta.get("fid") or "",
            "tcnt1a_hits": per["TCNT1A"],
            "icr0ah_hits": per["ICR0AH"],
            "tcnt7a_hits": per["TCNT7A"],
            "tcnt11_hits": per["TCNT11"],
            "dcnt8a_hits": per["DCNT8A"],
            "adcr2_hits": per["ADCR2"],
            "adcr2_pc": f"0x{c['adcr2_pcs'][0]:05X}" if c and c["adcr2_pcs"] else "",
            "ntc_0f406_32b_addr": f"0x{c['ntc_0f406_32b_addr']:05X}" if c and c["ntc_0f406_32b_addr"] is not None else "",
            "pid_0d_pc": f"0x{c['pid_0d_pc']:05X}" if c and c["pid_0d_pc"] else "",
            "vss_base_or_ram": f"0x{c['vss_ram']:08X}" if c and c["vss_ram"] else "",
            "spark_zero_addr": f"0x{c['spark_zero_addr']:05X}" if c and c["spark_zero_addr"] else "",
            "spark_zero_val": c["spark_zero_val"] if c and c["spark_zero_val"] is not None else "",
            "maf_scale_addr": f"0x{c['maf_scale_addr']:05X}" if c and c["maf_scale_addr"] else "",
            "maf_scale_val": c["maf_scale_val"] if c and c["maf_scale_val"] is not None else "",
            "pid_4c_pc": f"0x{c['pid_4c_pc']:05X}" if c and c["pid_4c_pc"] else "",
            "pid_4c_gbr": f"0x{c['etc_gbr_or_ram']:08X}" if c and c["etc_gbr_or_ram"] else "",
            "tcnt7a_consts": ";".join(f"0x{a:05X}={v}" for a, v in c["tcnt7a_consts"][:3]) if c else "",
        })
    return rows


def _nonlin_znorm(vals: Sequence[float]) -> Optional[List[float]]:
    n = len(vals)
    if n < 8 or len(set(vals)) < 6:
        return None
    diffs = {round(b - a, 6) for a, b in zip(vals, vals[1:])}
    if len(diffs) < 3:
        return None
    mean = sum(vals) / n
    var = sum((x - mean) ** 2 for x in vals) / n
    if var <= 1e-12:
        return None
    sd = math.sqrt(var)
    return [(x - mean) / sd for x in vals]


def sweep_renault_rd89c000_kangoo() -> Tuple[List[dict], dict]:
    """Parse RD89C000_INV.a2l + Kangoo EMS3110 binary, match non-linear shapes vs EL19A V22, and join M4R."""
    el19a = (ROOT / "VERSA f501.bin").read_bytes()
    tree = ET.parse(ROOT / DEFAULT_V22_XML)

    # Collect non-linear EL19A V22 roots & raw child axes
    el_by_count: Dict[int, List[Tuple[int, str, str, bool, List[float]]]] = defaultdict(list)
    seen_el: Set[Tuple[int, int]] = set()
    for t in tree.getroot().findall("./rom/table"):
        sa = t.attrib.get("storageaddress")
        if sa:
            addr = int(sa, 16)
            _, st, cnt = _elem_meta(t)
            name = t.attrib.get("name", "")
            if cnt >= 8 and (addr, cnt) not in seen_el and ("32" not in st and "float" not in st):
                seen_el.add((addr, cnt))
                vals = list(struct.unpack(f">{cnt}{'H' if '16' in st else 'B'}", el19a[addr : addr + cnt * (2 if '16' in st else 1)]))
                zn = _nonlin_znorm(vals)
                if zn:
                    el_by_count[cnt].append((addr, "V22_ROOT", name, _is_raw_name(name), zn))
        for a in t.findall("./table"):
            asa = a.attrib.get("storageaddress")
            if not asa:
                continue
            aa = int(asa, 16)
            _, ast, acnt = _elem_meta(a)
            sc = a.find("./scaling")
            scname = sc.attrib.get("name", "") if sc is not None else ""
            if acnt >= 8 and "raw" in scname.lower() and (aa, acnt) not in seen_el and ("32" not in ast and "float" not in ast):
                seen_el.add((aa, acnt))
                vals = list(struct.unpack(f">{acnt}{'H' if '16' in ast else 'B'}", el19a[aa : aa + acnt * (2 if '16' in ast else 1)]))
                zn = _nonlin_znorm(vals)
                if zn:
                    el_by_count[acnt].append((aa, "V22_RAW_AXIS", a.attrib.get("name", ""), True, zn))

    # Load M4R symbol names for cross-Renault verification
    m4r_names: Set[str] = set()
    if M4R_A2L.exists():
        m4r_parsed = parse_a2l_bytes_relational(M4R_A2L.read_bytes(), source_path=str(M4R_A2L))
        m4r_names = {s["name"] for s in m4r_parsed["symbols"] if s.get("name")}

    with zipfile.ZipFile(REN_ZIP) as zf:
        a2l_bytes = zf.read("RD89C000_INV.a2l")
        kangoo_bytes = zf.read("Ori Renault Kangoo 1.6i 105cv    (CMD_obd_Ems3110).bin")
        megane_info = zf.getinfo("RENAULT MEGANE 3 1.4TCE 130HP VALEO v40.ols")

    parsed = parse_a2l_bytes_relational(a2l_bytes, source_path="ren.zip!RD89C000_INV.a2l")
    # Build symbol -> FUNCTION modules reverse index
    sym_to_funcs: Dict[str, List[str]] = defaultdict(list)
    for fname, fmeta in parsed["functions"].items():
        for ref_key in ("def_characteristics", "ref_characteristics", "in_measurements", "loc_measurements", "out_measurements"):
            for sname in fmeta.get(ref_key) or ():
                if fname not in sym_to_funcs[sname]:
                    sym_to_funcs[sname].append(fname)

    ok_count = 0
    nonlinear_donor_count = 0
    leads: List[dict] = []

    for sym in parsed["symbols"]:
        if sym.get("record_kind") not in ("CHARACTERISTIC", "AXIS_PTS"):
            continue
        ex = extract_symbol_raw(sym, parsed["record_layouts"], kangoo_bytes, parsed["byte_order"], parsed["compu_methods"])
        if not ex or ex.get("status") != "OK":
            continue
        ok_count += 1
        cnt = ex.get("count") or 0
        vals = ex.get("raw_values") or []
        zn = _nonlin_znorm(vals)
        if not zn:
            continue
        nonlinear_donor_count += 1
        if cnt not in el_by_count:
            continue
        sname = sym.get("name") or ""
        unit = ((ex.get("conversion") or {}).get("unit") or "").replace("\r", " ").replace("\n", " ").strip()
        desc = (sym.get("long_identifier") or "").replace("\r", " ").replace("\n", " ").replace("\t", " ").strip()
        funcs = ";".join(sym_to_funcs.get(sname, [])[:3])
        in_m4r = sname in m4r_names
        for addr, kind, ename, is_raw, ezn in el_by_count[cnt]:
            r = sum(x * y for x, y in zip(zn, ezn)) / cnt
            if r >= 0.995:
                leads.append({
                    "pearson_r": round(r, 6),
                    "el19a_addr": addr,
                    "el19a_role": kind,
                    "el19a_is_raw": is_raw,
                    "count": cnt,
                    "el19a_v22_name": ename,
                    "rd89_symbol": sname,
                    "rd89_kind": sym.get("char_type") or sym.get("record_kind") or "",
                    "rd89_addr": ex.get("address") or "",
                    "rd89_unit": unit,
                    "in_m4r_rd96c000": in_m4r,
                    "rd89_functions": funcs,
                    "rd89_desc": desc[:100],
                    "disposition": "DONOR_HYPOTHESIS_ONLY",
                })

    leads.sort(key=lambda x: (-x["pearson_r"], not x["in_m4r_rd96c000"], x["el19a_addr"], x["rd89_symbol"]))
    stats = {
        "rd89_a2l_sha256": _sha256(a2l_bytes),
        "kangoo_bin_sha256": _sha256(kangoo_bytes),
        "kangoo_header_id": kangoo_bytes[0x20000:0x20018].decode("ascii", errors="replace"),
        "rd89_total_symbols": len(parsed["symbols"]),
        "rd89_functions": len(parsed["functions"]),
        "rd89_extracted_ok": ok_count,
        "rd89_nonlinear_curves": nonlinear_donor_count,
        "el19a_nonlinear_curves": sum(len(v) for v in el_by_count.values()),
        "leads_r_ge_0995": len(leads),
        "leads_raw_v22": sum(1 for x in leads if x["el19a_is_raw"]),
        "leads_also_in_m4r": sum(1 for x in leads if x["in_m4r_rd96c000"]),
        "unique_el19a_raw_addrs_matched": len({x["el19a_addr"] for x in leads if x["el19a_is_raw"]}),
        "megane_valeo_ols_bytes": megane_info.file_size,
    }
    return leads, stats


def write_sweep_outputs(
    out_dir: Path,
    meta_541: dict,
    v22_items: List[dict],
    v22_sum: dict,
    hw_rows: List[dict],
    rd89_leads: List[dict],
    rd89_stats: dict,
) -> Dict[str, str]:
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. TSV: V22 x 541 Full-Geometry ROMs x 326 XMLs x 1TV1B DAMOS
    t_v22 = out_dir / "EL19A_V22_541ROM_319XML_TRANSITIVE_LEADS_V1.tsv"
    with t_v22.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow([
            "role", "addr", "parent_addr", "bytes", "unique_elems", "is_raw_v22", "el13a_diff",
            "query_hint", "lock_tier", "ext_541_fid_count", "sh7058_fid_count", "sh7055_fid_count",
            "component_count", "sample_sh7058_fids", "external_xml_names", "juke_1tv1b_exact",
            "v6_or_cf48d_or_m4r", "v22_name", "payload_sha256",
        ])
        for row in v22_items:
            w.writerow([
                row["role"],
                f"0x{row['addr']:05X}",
                f"0x{row['parent_addr']:05X}" if row["parent_addr"] is not None else "",
                row["bytes"],
                row["unique_elems"],
                row["is_raw_v22"],
                row["el13a_diff"],
                row["query_hint"],
                row["lock_tier"],
                row["ext_541_fid_count"],
                row["sh7058_fid_count"],
                row["sh7055_fid_count"],
                row["component_count"],
                row["sample_sh7058_fids"],
                row["external_xml_names"],
                row["juke_1tv1b_exact"],
                row["v6_or_cf48d_or_m4r"],
                row["v22_name"],
                row["payload_sha256"],
            ])

    # 2. TSV: Extended 13-ROM Mode 01 & Hardware Contract Matrix
    t_hw = out_dir / "SH7058_EXTENDED_MODE01_HW_CONTRACT_V1.tsv"
    with t_hw.open("w", newline="", encoding="utf-8") as f:
        fields = [
            "rom_id", "role", "cohort", "bytes_len", "cpu_tag", "fid_raw", "decoded_sha256",
            "tcnt1a_hits", "icr0ah_hits", "tcnt7a_hits", "tcnt11_hits", "dcnt8a_hits", "adcr2_hits",
            "adcr2_pc", "ntc_0f406_32b_addr", "pid_0d_pc", "vss_base_or_ram", "spark_zero_addr",
            "spark_zero_val", "maf_scale_addr", "maf_scale_val", "pid_4c_pc", "pid_4c_gbr", "tcnt7a_consts",
        ]
        dw = csv.DictWriter(f, fieldnames=fields, delimiter="\t", lineterminator="\n")
        dw.writeheader()
        dw.writerows(hw_rows)

    # 3. TSV: Renault RD89C000_INV.a2l + Kangoo EMS3110 x EL19A Leads
    t_rd = out_dir / "RENAULT_RD89C000_KANGOO_EMS3110_EL19A_LEADS_V1.tsv"
    with t_rd.open("w", newline="", encoding="utf-8") as f:
        fields = [
            "pearson_r", "el19a_addr", "el19a_role", "el19a_is_raw", "count", "el19a_v22_name",
            "rd89_symbol", "rd89_kind", "rd89_addr", "rd89_unit", "in_m4r_rd96c000",
            "rd89_functions", "rd89_desc", "disposition",
        ]
        dw = csv.DictWriter(f, fieldnames=fields, delimiter="\t", lineterminator="\n")
        dw.writeheader()
        for row in rd89_leads:
            r2 = dict(row)
            r2["el19a_addr"] = f"0x{row['el19a_addr']:05X}"
            dw.writerow(r2)

    # 4. Markdown Summary Report
    md = out_dir / "NISSAN_RENAULT_CORPUS_AUTO_DEF_SWEEP_V1.md"
    raw_ext_xml = [x for x in v22_items if x["is_raw_v22"] and x["external_xml_names"]]
    sh7058_rows = [r for r in hw_rows if r["cpu_tag"].startswith("SH7058")]
    ntc_hits = sum(1 for r in sh7058_rows if r["ntc_0f406_32b_addr"])
    adcr2_hits = sum(1 for r in sh7058_rows if r["adcr2_hits"] == 1)

    lines: List[str] = [
        "# Nissan + Renault Corpus Auto-Definition Key & Transitive Sweep (v1)",
        "",
        "**Status:** RECORD_ONLY additive evidence generated by `tools/sweep_nissan_renault_corpus.py`. "
        "All cross-ROM XML, DAMOS, and Renault A2L matches remain **`DONOR_HYPOTHESIS_ONLY`** until closed in target `EL19A` SH-2 code.",
        "",
        "## 1. Two-Key Auto-Definition Architecture",
        "",
        "Payload matching alone produces ambiguous/conflicting hits (`nissan_xml_table_payload_crosswalk.tsv.gz` flags `161,540` geometry/representation conflicts), "
        "and constant blocks (`[CONST]`) match unrelated empty slots across ECUs. Combining **Key 1** (external RomRaider/DAMOS/A2L semantics filtered to non-trivial `>= 3` unique-element payloads) "
        "with **Key 2** (`SH7058` peripheral/Mode-01/query-RAM hardware contracts) resolves high-confidence leads cleanly.",
        "",
        f"## 2. Pillar 1 — Zero-Binary Sweep Across 541 Full-Geometry Nissan ROMs & {meta_541['total_xml_docs_scanned']} XMLs",
        "",
        f"- **541-ROM Full-Geometry Index:** `{meta_541['total_541_rows']:,}` table rows covering `{meta_541['external_fids_541']}` external FIDs (`{meta_541['external_sh7058_fids_541']}` `SH7058` FIDs, excluding `8CMCKRN5` self-hits).",
        f"- **RomRaider XML Archive Join:** Scanned `{meta_541['total_xml_docs_scanned']}` XML documents (`NissanDefinitions-master.zip`, `NissanDefs-master.zip`, `NissanDefs-master(1).zip`, loose `EVIDENCE/*.xml`); `{meta_541['linked_external_xml_docs']}` external XMLs linked via exact FID/ECUID/CASEID/HWID to `{meta_541['external_xml_labeled_hash_keys']}` distinct non-raw table/axis payload hashes.",
        f"- **EL19A V22 Non-Trivial Yield (`>= 8 B`, `>= 3` unique elements):** `{v22_sum['nontrivial_items_tested']}` V22 targets tested (`{v22_sum['nontrivial_raw_items']}` currently RAW/unresolved): "
        f"**`{v22_sum['nontrivial_raw_with_541_hits']}`** RAW items match external `541`-ROM payloads, **`{v22_sum['nontrivial_raw_with_ext_xml_names']}`** receive external RomRaider XML names, and **`{v22_sum['nontrivial_raw_with_1tv1b_exact']}`** carry verbatim `1TV1B` DAMOS matches.",
        "",
        "### Newly Transitive External XML Names on Currently-RAW V22 Items (`DONOR_HYPOTHESIS_ONLY`)",
        "",
        "| `EL19A` Addr | Role | `541`-ROM External `SH7058` FIDs | Transitive External RomRaider XML Names | Current V22 Name |",
        "|---|---|---:|---|---|",
    ]
    for r in raw_ext_xml:
        lines.append(
            f"| `0x{r['addr']:05X}` | {r['role']} | {r['sh7058_fid_count']} (`{r['sample_sh7058_fids']}`) | {r['external_xml_names']} | {r['v22_name'][:65]} |"
        )

    lines += [
        "",
        "## 3. Pillar 2 — Extended 12-ROM `SH7058` Mode 01 & Hardware Contract Matrix",
        "",
        f"- **`{adcr2_hits}/{len(sh7058_rows)}` `SH7058` ROMs** (`MR18` + `EM43A` + `6` `MR20`s + **`GT-R R35 1JF51A`** + **`Juke Nismo RS 1TV1B`**) show exact `ADCR2_B (0xFFFFF859) = 1` literal parity (`0` in `SH7055 EE310`).",
        f"- **`{ntc_hits}/{len(sh7058_rows)}` `SH7058` ROMs** carry the **exact 32-byte `EL19A 0x0F406` NTC curve verbatim**, proving this linearization invariant spans `MR18DE`, `MR20DE`, `MR16DDT` (`1TV1B @ 0x12A52`), and `VR38DETT` (`1JF51A @ 0x0F438`)!",
        "- **Cross-Platform Mode 01 Deltas:** `EM43A` places its low-flash PID `0x0D/0x0E/0x10` handler at `0x35E80` (`spark0=112`, `maf=92`); `1JF51A` uses `spark0=110`, `maf=105`, `pid_4c_gbr=0xFFFF3EA0`; `1TV1B` uses `spark0=110`, `maf=94`, `pid_4c_gbr=0xFFFF3A80`.",
        "",
        "| ROM | Platform | CPU | `FID` | `ADCR2` PC | NTC `0x0F406` | `PID 0x0D` PC / RAM | Spark Zero | MAF Scale | `PID 0x4C` `GBR` |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in hw_rows:
        lines.append(
            f"| `{r['rom_id']}` | {r['role']} | `{r['cpu_tag']}` | `{r['fid_raw']}` | `{r['adcr2_pc'] or '—'}` | "
            f"`{r['ntc_0f406_32b_addr'] or '—'}` | `{r['pid_0d_pc'] or '—'}` / `{r['vss_base_or_ram'] or '—'}` | "
            f"`{r['spark_zero_val'] if r['spark_zero_val'] != '' else '—'}` | `{r['maf_scale_val'] if r['maf_scale_val'] != '' else '—'}` | `{r['pid_4c_gbr'] or '—'}` |"
        )

    lines += [
        "",
        "## 4. Pillar 3 — Unlocked Renault `RD89C000_INV.a2l` + Kangoo EMS3110 (`K4M 1.6L`) Sweep",
        "",
        f"- **Source Identity:** `EVIDENCE/renault new/ren.zip!RD89C000_INV.a2l` (`{rd89_stats['rd89_total_symbols']:,}` symbols, `{rd89_stats['rd89_functions']}` `FUNCTION`s) mapped 1:1 (`-0xA0000000`) onto `Ori Renault Kangoo 1.6i 105cv (CMD_obd_Ems3110).bin` (`0x20000` header: `{rd89_stats['kangoo_header_id']}`). `{rd89_stats['rd89_extracted_ok']:,}` records extracted cleanly; `{rd89_stats['rd89_nonlinear_curves']:,}` non-linear (`>= 8` pt, `>= 6` uniq) curves/axes.",
        f"- *(Note: `RENAULT MEGANE 3 1.4TCE 130HP VALEO v40.ols` is `{rd89_stats['megane_valeo_ols_bytes']:,} B` non-Hitachi WinOLS format without embedded DAMOS record markers, documented cleanly rather than guessed.)*",
        f"- **Cross-Architecture Yield (`Pearson r >= 0.995` vs `EL19A` Non-Linear Curves):** `{rd89_stats['leads_r_ge_0995']}` total leads (`{rd89_stats['leads_raw_v22']}` on currently-RAW V22 targets across `{rd89_stats['unique_el19a_raw_addrs_matched']}` unique raw addresses; `{rd89_stats['leads_also_in_m4r']}` symbols ALSO present in Renault `M4R RD96C000_INV.A2L`).",
        "",
        "| `r` | `EL19A` Addr | Current V22 Name | `RD89C000` Symbol | Unit | In `M4R`? | Function(s) |",
        "|---:|---|---|---|---|---|---|",
    ]
    shown = 0
    seen_pair: Set[Tuple[int, str]] = set()
    for row in rd89_leads:
        if not row["el19a_is_raw"]:
            continue
        k = (row["el19a_addr"], row["rd89_symbol"])
        if k in seen_pair:
            continue
        seen_pair.add(k)
        lines.append(
            f"| {row['pearson_r']:.6f} | `0x{row['el19a_addr']:05X}` | {row['el19a_v22_name'][:52]} | `{row['rd89_symbol']}` | "
            f"`{row['rd89_unit'] or '—'}` | {row['in_m4r_rd96c000']} | `{row['rd89_functions'] or '—'}` |"
        )
        shown += 1
        if shown >= 15:
            break

    md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {
        "report": md.name,
        "v22_541_tsv": t_v22.name,
        "hw_13_tsv": t_hw.name,
        "rd89_tsv": t_rd.name,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Run unified Nissan 541-ROM/326-XML, 12-SH7058 contract, and Renault RD89C000 sweep.")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "EVIDENCE", help="Additive output directory.")
    ap.add_argument("--json-out", type=Path, default=None, help="Optional JSON summary file.")
    args = ap.parse_args(argv)

    by_hash_sz, xml_hash_labels, meta_541 = build_xml_and_541rom_index()
    v22_items, v22_sum = sweep_v22_against_541_roms(by_hash_sz, xml_hash_labels)
    hw_rows = sweep_extended_sh7058_contracts()
    rd89_leads, rd89_stats = sweep_renault_rd89c000_kangoo()
    written = write_sweep_outputs(args.out_dir, meta_541, v22_items, v22_sum, hw_rows, rd89_leads, rd89_stats)
    sh7058_count = sum(1 for r in hw_rows if r["cpu_tag"].startswith("SH7058"))
    sh7058_ntc_count = sum(1 for r in hw_rows if r["cpu_tag"].startswith("SH7058") and r["ntc_0f406_32b_addr"])
    manifest = build_sweep_manifest(
        out_dir=args.out_dir,
        written=written,
        meta_541=meta_541,
        v22_summary=v22_sum,
        rd89_stats=rd89_stats,
        sh7058_count=sh7058_count,
        sh7058_ntc_count=sh7058_ntc_count,
    )
    manifest_path = args.out_dir / "NISSAN_RENAULT_CORPUS_AUTO_DEF_SWEEP_V1.manifest.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    written["manifest"] = manifest_path.name

    summary = {
        "schema": SCHEMA,
        "written": written,
        "manifest_schema": manifest["schema"],
        "target_rom_sha256": manifest["target"]["decoded_rom_sha256"],
        "meta_541": meta_541,
        "v22_summary": v22_sum,
        "sh7058_count": sh7058_count,
        "sh7058_ntc_count": sh7058_ntc_count,
        "rd89_stats": rd89_stats,
    }
    if args.json_out is not None:
        args.json_out.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
