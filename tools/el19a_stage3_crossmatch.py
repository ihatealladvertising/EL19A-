#!/usr/bin/env python3
"""
Stage 3 Unified Cross-Match & Ranked Lead Generator for EL19A
(`tools/el19a_stage3_crossmatch.py`).

Unifies four independent, non-authoritative donor lead axes across all 291
EL19A `TARGET_CANDIDATE` calibration tables:
  1. Structural Family & Corpus Conservation:
     - `EL19A_CALIBRATION_ADDRESS_REGISTER_v1.json` + `EL19A_ADDRESS_SOURCE_CROSSWALK_v1.tsv`
     - Local SH705x donor ROMs (`Juke_1TV1B` 0KHDCFDZ7, `GTR_1JF51A` 8SMF9TDE)
     - `WO65324` V6/Juke exact non-constant matches & `WO70027` V6 A2L alignments
     - Required current full-corpus `nissan_rom_full_geometry_table_objects.tsv.gz` (the actual FULL_GEOMETRY observations) &
       `NISSAN_ROM_FAMILY_INDEX` components/profiles. The older 434-layout base set is historical input only.
  2. Expanded Stage-1 RomRaider XML Corpus (`CF48D.xml`, `NissanDefinitions-master.zip`,
     `NissanDefs-master.zip`, `NissanDefs-master(1).zip`):
     - Exact-payload matches from `nissan_xml_table_payload_crosswalk.tsv.gz` (when present)
       or direct linked-ROM extraction on local donors
     - Exact same-address + geometry-compatible XML leads (`donor`, never target proof)
  3. `WO70046` Monotonic Address-Order Priors + `WO70017` A2L Neighbor Brackets:
     - Anchors unresolved EL19A addresses between adjacent verified EL19A<->V6
       exact-payload anchors and ranks geometry-matching V6 A2L candidates that
       satisfy monotonic address and alphabetical/prefix ordering inside `[lo, hi]`
  4. `M4R` / Continental EMS3110 Cross-Architecture Shape & Pearson Leads:
     - `RD9A0200_INV.A2L` (`m4r746`), `RD96C000_INV.A2L` (`m4r712`), `RD89C000_INV.a2l` (`Kangoo`)
     - Exact `quant16` normalized shape hits + bounded Pearson `r >= 0.990` exact-dim leads
     - Strictly tagged `evidence_class="cross_arch_donor"`, `sh705x_compatible=False`,
       `is_target_proof=False`.

No donor label, scaling, unit, or cross-arch match is ever promoted to EL19A target proof.
"""

from __future__ import annotations

import argparse
import bisect
import csv
import gzip
import hashlib
import json
import math
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from reader_trace_listing_source import (  # noqa: E402
    DEFAULT_ARCHIVE as DEFAULT_LST_ARCHIVE,
    extract_verified_member,
)
from romraider_ref_index import (  # noqa: E402
    _DTYPE_SPEC,
    bind_xml_documents_to_roms,
    collect_xml_documents,
    compute_normalized_shape_signature,
    extract_xml_table_payloads,
    index_rom_signature,
    load_wo70017_metadata_tsv,
    parse_a2l_bytes_relational,
)
from sh705x_discovery_v2 import atomic_write_json  # noqa: E402
from sh705x_rom_loader import (  # noqa: E402
    container_spec_exists,
    load_any_rom,
    load_ems3110_cal_bytes,
    read_container_bytes,
)

SCHEMA_STAGE3_LEADS = "el19a-stage3-unified-leads-v1"
PINNED_EL19A_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"
PINNED_EL19A_FID = "8CMCKRN5"
CALIBRATION_SLICE_LIMIT = 0x25000

DEFAULT_REGISTER_JSON = Path(
    "EVIDENCE/EL19A_CALIBRATION_ADDRESS_REGISTER/EL19A_CALIBRATION_ADDRESS_REGISTER_v1.json"
)
DEFAULT_CROSSWALK_TSV = Path(
    "EVIDENCE/EL19A_CALIBRATION_ADDRESS_REGISTER/EL19A_ADDRESS_SOURCE_CROSSWALK_v1.tsv"
)
DEFAULT_STAGE2_JSON = Path("EVIDENCE/STAGE2_RELEASE2_15TABLE_TRIAGE.json")
DEFAULT_WO65324_TSV = Path(
    "EVIDENCE/WO65324_V6_JUKE_EL19A_EXACT_NAMED_NONCONSTANT_MATCHES_2026-11-27.tsv"
)
DEFAULT_WO70017_TSV = Path("CONTROL/WO70017_DONOR_METADATA.tsv")
DEFAULT_WO70027_TSV = Path("EVIDENCE/WO70027_TABLE_MAP.tsv")
DEFAULT_WO70046_TSV = Path("EVIDENCE/WO70046_address_order_adjacency.tsv")
DEFAULT_STAGE1_XML_INPUTS: Tuple[Path, ...] = (
    Path("EVIDENCE/CF48D.xml"),
    Path("EVIDENCE/NissanDefinitions-master.zip"),
    Path("EVIDENCE/NissanDefs-master.zip"),
    Path("EVIDENCE/NissanDefs-master(1).zip"),
)
DEFAULT_DONOR_ROM_SPECS: Tuple[Tuple[str, str], ...] = (
    ("GTR_1JF51A", "EVIDENCE/Nissan GT-R R35 3.81  V6 BiTurbo DOHC Hitachi  1JF51A SH705822N 7KMOQSUW Original.ols"),
    ("Juke_1TV1B", "EVIDENCE/renault new/ren.zip!DKP_Nissan_Juke_Nissmo_RS_1.6_DIG-T__R4_1TV1B__Original.ols"),
)
DEFAULT_EMS3110_PAIRS: Tuple[Tuple[str, str, str], ...] = (
    ("m4r746", "EVIDENCE/renault new/m4r/RD9A0200_INV.A2L", "EVIDENCE/renault new/m4r/D9A0201653_DOSMOT.S19"),
    ("m4r712", "EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L", "EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_BMS.ULP"),
    ("kangoo_rd89", "EVIDENCE/renault new/ren.zip!RD89C000_INV.a2l", "EVIDENCE/renault new/ren.zip!Ori Renault Kangoo 1.6i 105cv    (CMD_obd_Ems3110).bin"),
)
DEFAULT_XML_CROSSWALK_TSV = Path("EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_xml_table_payload_crosswalk.tsv.gz")
DEFAULT_BASE_TABLE_OBJECTS = Path("EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_full_geometry_table_objects.tsv.gz")
DEFAULT_FAMILY_PROFILES_TSV = Path("EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_structural_profiles.tsv")
DEFAULT_FAMILY_COMPONENTS_TSV = Path("EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_candidate_components.tsv")
DEFAULT_FAMILY_RUN_SUMMARY = Path("EVIDENCE/NISSAN_ROM_FAMILY_INDEX/run_summary.json")

_LST_BYTES_RE = re.compile(r"^([0-9A-Fa-f]{8})\s+((?:[0-9A-Fa-f]{2}\s+)+)")
_DIM_RE = re.compile(r"^\s*(\d+)\s*(?:[xX]\s*(\d+))?\s*$")
_R1_DISP_RE = re.compile(r"xml_release1=PRESENT\[([^\]]+)\]")


def _parse_int_opt(val: Any) -> Optional[int]:
    if val is None or val == "":
        return None
    try:
        return int(str(val).strip(), 0)
    except ValueError:
        try:
            return int(str(val).strip())
        except ValueError:
            return None


def _norm_bool(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    return str(val or "").strip().upper() in ("TRUE", "1", "YES", "Y")


def _fmt_addr(addr: int) -> str:
    return f"0x{int(addr):05X}"


def _parse_dims_str(dim_s: str) -> Tuple[Optional[int], Optional[int]]:
    if not dim_s:
        return (None, None)
    m = _DIM_RE.match(str(dim_s))
    if not m:
        return (None, None)
    d1 = int(m.group(1))
    d2 = int(m.group(2)) if m.group(2) else 1
    return (d1, d2)


def _dims_compatible(
    d1_a: int, d2_a: int, w_a: int, d1_b: int, d2_b: int, w_b: Optional[int]
) -> str:
    if w_b is not None and w_a > 0 and w_b > 0 and w_a != w_b:
        return ""
    if (d1_a, d2_a) == (d1_b, d2_b):
        return "EXACT_DIM"
    if d2_a > 1 and d2_b > 1 and (d1_a, d2_a) == (d2_b, d1_b):
        return "TRANSPOSED_DIM"
    return ""


def _read_tsv(path: Optional[Path]) -> List[Dict[str, str]]:
    if not path or not Path(path).exists():
        return []
    with Path(path).open("r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def _write_tsv(path: Path, fields: Sequence[str], rows: Iterable[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, delimiter="\t", lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fields})


def reconstruct_cal_slice_from_lst(
    lst_archive: Path = DEFAULT_LST_ARCHIVE, limit: int = CALIBRATION_SLICE_LIMIT
) -> bytes:
    """Deterministically reconstruct EL19A calibration bytes 0x00000..limit from the verified LST zip."""
    if not Path(lst_archive).exists():
        return b""
    buf = bytearray([0xFF] * limit)
    lst_bytes, _meta = extract_verified_member(Path(lst_archive))
    text = lst_bytes.decode("utf-8", errors="replace")
    for line in text.splitlines():
        m = _LST_BYTES_RE.match(line)
        if not m:
            continue
        addr = int(m.group(1), 16)
        if addr >= limit:
            continue
        raw = bytes.fromhex(m.group(2).replace(" ", ""))
        end = min(limit, addr + len(raw))
        buf[addr:end] = raw[: end - addr]
    return bytes(buf)


def _unpack_values(blob: bytes, elem_type: str, endian: str, count: int) -> Optional[List[int]]:
    spec = _DTYPE_SPEC.get(elem_type)
    if not spec or count <= 0:
        return None
    fmt_char, width = spec
    if len(blob) != count * width:
        return None
    prefix = "<" if endian.lower() in ("little", "msb_last", "<") else ">"
    return list(struct.unpack(f"{prefix}{count}{fmt_char}", blob))


def _pearson_corr(xs: Sequence[float], ys: Sequence[float]) -> Optional[float]:
    n = len(xs)
    if n != len(ys) or n < 4:
        return None
    mx = sum(xs) / n
    my = sum(ys) / n
    cov = 0.0
    vx = 0.0
    vy = 0.0
    for a, b in zip(xs, ys):
        da = a - mx
        db = b - my
        cov += da * db
        vx += da * da
        vy += db * db
    denom = math.sqrt(vx * vy)
    if denom <= 1e-12:
        return None
    return cov / denom


def _is_trivial_ramp(vals: Sequence[int]) -> bool:
    if len(vals) < 4:
        return True
    diffs = {b - a for a, b in zip(vals, vals[1:])}
    return len(diffs) <= 1


def _build_ems3110_vectors(
    ems_pairs: Sequence[Tuple[str, str, str]],
    base_addr: int = 0xA0000000,
) -> Dict[str, Any]:
    """Extract normalized quant16 shape index and float vectors for EMS3110 CURVE/MAP records."""
    by_shape: Dict[str, List[dict]] = defaultdict(list)
    by_dims: Dict[Tuple[int, int], List[dict]] = defaultdict(list)
    bucket_summaries: List[dict] = []
    seen_sym_keys = set()

    for label, a2l_spec, cal_spec in ems_pairs:
        if not (container_spec_exists(a2l_spec) and container_spec_exists(cal_spec)):
            continue
        a2l_raw, _ = read_container_bytes(a2l_spec)
        a2l_rec = parse_a2l_bytes_relational(a2l_raw, source_path=a2l_spec)
        cal_raw, cal_name = read_container_bytes(cal_spec)
        cal_bytes, meta = load_ems3110_cal_bytes(cal_raw, base_addr=base_addr)
        endian = "little" if a2l_rec.get("byte_order") == "MSB_LAST" else "big"
        extracted = 0
        for sym in a2l_rec.get("symbols", []):
            if sym.get("char_type") not in ("CURVE", "MAP"):
                continue
            dtype = sym.get("datatype_hint") or ""
            spec = _DTYPE_SPEC.get(dtype)
            axes = sym.get("axes") or []
            addr = sym.get("address")
            if not spec or not axes or addr is None:
                continue
            dim1 = axes[0].get("max_points") or 0
            dim2 = axes[1].get("max_points") if len(axes) > 1 else 1
            if not dim1 or not dim2:
                continue
            off = addr - base_addr if addr >= base_addr else addr
            sz = dim1 * dim2 * spec[1]
            if off < 0 or off + sz > len(cal_bytes):
                continue
            blob = cal_bytes[off : off + sz]
            sig = compute_normalized_shape_signature(
                blob, datatype=dtype, endian=endian, dim1=dim1, dim2=dim2
            )
            if sig is None:
                continue
            vals = _unpack_values(blob, dtype, endian, dim1 * dim2)
            if vals is None:
                continue
            dedup_k = (label, sym.get("name"), sym.get("address_hex"))
            if dedup_k in seen_sym_keys:
                continue
            seen_sym_keys.add(dedup_k)
            extracted += 1
            entry = {
                "cal_family": label,
                "cal_label": cal_name,
                "name": sym.get("name", ""),
                "desc": sym.get("desc", ""),
                "char_type": sym.get("char_type", ""),
                "address_hex": sym.get("address_hex", ""),
                "unit": sym.get("unit", ""),
                "dim1": dim1,
                "dim2": dim2,
                "shape_key": sig["shape_key"],
                "monotonic": sig["monotonic"],
                "distinct_values": sig["distinct_values"],
                "trivial_ramp": _is_trivial_ramp(vals),
                "vals": vals,
                "evidence_class": "cross_arch_donor",
                "sh705x_compatible": False,
                "is_target_proof": False,
            }
            by_shape[sig["shape_key"]].append(entry)
            by_dims[(dim1, dim2)].append(entry)
        bucket_summaries.append({
            "cal_family": label,
            "a2l_spec": a2l_spec,
            "cal_spec": cal_spec,
            "decoded_format": meta.get("format", ""),
            "extracted_vectors": extracted,
        })
    return {
        "buckets": bucket_summaries,
        "by_shape": by_shape,
        "by_dims": by_dims,
    }


def _collect_local_donor_roms(
    specs: Sequence[Tuple[str, str]],
) -> Dict[str, Any]:
    """Scan local SH705x donor ROMs (e.g. 1JF51A, 1TV1B) and index payloads + metadata."""
    by_payload_key: Dict[str, List[dict]] = defaultdict(list)
    by_fid: Dict[str, List[dict]] = defaultdict(list)
    rom_sigs: List[dict] = []
    raw_sigs: List[dict] = []
    for label, spec in specs:
        if not container_spec_exists(spec):
            continue
        sig = index_rom_signature(Path(spec))
        raw_sigs.append(sig)
        sig_summary = {
            "label": label,
            "rom_id": sig.get("rom_id", ""),
            "source_path": spec,
            "decoded_rom_sha256": sig.get("decoded_rom_sha256", ""),
            "container_sha256": sig.get("container_sha256", ""),
            "fid": sig.get("fid", ""),
            "cpu": sig.get("fid_cpu", ""),
            "table_count": sig.get("table_count", 0),
        }
        rom_sigs.append(sig_summary)
        fid = str(sig.get("fid") or "").strip().upper()
        if fid:
            by_fid[fid].append(sig)
        for tp in sig.get("table_payloads", []):
            key = f"{tp['payload_sha256']}:{tp['byte_length']}"
            by_payload_key[key].append({
                "donor_label": label,
                "fid": fid,
                "address": tp.get("address"),
                "address_hex": tp.get("address_hex", ""),
                "helper_kind": tp.get("helper_kind", ""),
                "element_type": tp.get("element_type", ""),
                "dim1": tp.get("dim1"),
                "dim2": tp.get("dim2"),
                "byte_length": tp.get("byte_length"),
                "distinct_byte_values": tp.get("distinct_byte_values"),
                "evidence_class": "donor",
                "is_target_proof": False,
            })
    return {
        "roms": rom_sigs,
        "raw_sigs": raw_sigs,
        "by_payload_key": by_payload_key,
        "by_fid": by_fid,
    }


def _build_donor_a2l_catalog(
    wo70017_rows: Sequence[dict],
    wo70046_rows: Sequence[dict],
    donor_key: str,
) -> Tuple[List[dict], Dict[int, List[dict]]]:
    """Combine donor A2L characteristics from WO70017 with WO70046 ordering metadata."""
    dk_upper = donor_key.strip().upper()
    order_by_addr_name: Dict[Tuple[int, str], dict] = {}
    for row in wo70046_rows:
        if str(row.get("donor") or "").strip().upper() != dk_upper:
            continue
        addr = _parse_int_opt(row.get("address"))
        sym = str(row.get("symbol") or "").strip()
        if addr is None or not sym:
            continue
        order_by_addr_name[(addr, sym)] = row

    objects: List[dict] = []
    by_addr: Dict[int, List[dict]] = defaultdict(list)
    seen = set()
    for row in wo70017_rows:
        if str(row.get("donor_rom") or "").strip().upper() != dk_upper:
            continue
        addr = row.get("address")
        name = str(row.get("name") or "").strip()
        if addr is None or not name:
            continue
        kind = str(row.get("record_kind") or "").strip().upper()
        if kind not in ("CURVE", "MAP", "VALUE", "AXIS_PTS"):
            continue
        d1, d2 = _parse_dims_str(str(row.get("dimensions") or ""))
        extent = _parse_int_opt(row.get("byte_extent"))
        st = str(row.get("storage_type") or "").strip().upper()
        width = _DTYPE_SPEC.get(st, ("", None))[1]
        ord_meta = order_by_addr_name.get((addr, name), {})
        key = (addr, name, kind)
        if key in seen:
            continue
        seen.add(key)
        item = {
            "address": int(addr),
            "address_hex": _fmt_addr(addr),
            "name": name,
            "kind": kind,
            "storage_type": st,
            "width": width,
            "dim1": d1,
            "dim2": d2,
            "byte_extent": extent,
            "unit": str(row.get("unit") or ""),
            "compu_method": str(row.get("compu_method") or ""),
            "function_group": str(row.get("function_group") or ""),
            "axis_1_ref": str(row.get("axis_1_ref") or ""),
            "axis_2_ref": str(row.get("axis_2_ref") or ""),
            "wo70046_run_id": ord_meta.get("ascending_run_id", ""),
            "wo70046_run_length": ord_meta.get("ascending_run_length", ""),
        }
        objects.append(item)
        by_addr[int(addr)].append(item)
    objects.sort(key=lambda x: (x["address"], x["name"], x["kind"]))
    return objects, by_addr


def _longest_monotonic_anchor_chain(anchors: List[dict]) -> List[dict]:
    """Select the longest strictly increasing `(el19a_addr, donor_addr)` subsequence (LIS on donor_addr)."""
    if not anchors:
        return []
    ordered = sorted(anchors, key=lambda a: (a["el19a_addr"], a["donor_addr"]))
    n = len(ordered)
    dp = [1] * n
    prev = [-1] * n
    for i in range(n):
        for j in range(i):
            if ordered[j]["el19a_addr"] < ordered[i]["el19a_addr"] and ordered[j]["donor_addr"] < ordered[i]["donor_addr"]:
                if dp[j] + 1 > dp[i]:
                    dp[i] = dp[j] + 1
                    prev[i] = j
    best_i = max(range(n), key=lambda i: dp[i])
    chain: List[dict] = []
    cur = best_i
    while cur != -1:
        chain.append(ordered[cur])
        cur = prev[cur]
    chain.reverse()
    return chain


def _evaluate_monotonic_bracket(
    el_addr: int,
    dim1: int,
    dim2: int,
    width: int,
    anchor_chain: Sequence[dict],
    chain_el_addrs: Sequence[int],
    donor_objects: Sequence[dict],
    *,
    donor_tag: str,
    addr_field: str,
    span_limit: int = 0x2000,
) -> Dict[str, Any]:
    """Bracket `el_addr` inside `anchor_chain` and filter geometry/order-consistent A2L candidates."""
    status = "UNBRACKETED"
    anchors: Dict[str, Any] = {}
    candidates: List[dict] = []
    span = None
    if anchor_chain:
        pos = bisect.bisect_left(chain_el_addrs, el_addr)
        if pos < len(anchor_chain) and anchor_chain[pos]["el19a_addr"] == el_addr:
            anc = anchor_chain[pos]
            status = "DIRECT_ANCHOR_NODE"
            anchors = {"lower": anc, "upper": anc}
        elif 0 < pos < len(anchor_chain):
            lo = anchor_chain[pos - 1]
            hi = anchor_chain[pos]
            span = hi["donor_addr"] - lo["donor_addr"]
            anchors = {"lower": lo, "upper": hi}
            if 0 < span <= span_limit:
                status = "TIGHT_MONOTONIC_BRACKET"
                lo_sym = lo["symbol"]
                hi_sym = hi["symbol"]
                for obj in donor_objects:
                    if obj["kind"] == "VALUE":
                        continue
                    if not (lo["donor_addr"] < obj["address"] < hi["donor_addr"]):
                        continue
                    od1 = obj["dim1"] or 1
                    od2 = obj["dim2"] or 1
                    compat = _dims_compatible(dim1, dim2, width, od1, od2, obj["width"])
                    if not compat:
                        continue
                    alpha_ok = (lo_sym <= obj["name"] <= hi_sym) if (lo_sym and hi_sym and lo_sym <= hi_sym) else False
                    candidates.append({
                        "donor": donor_tag,
                        "name": obj["name"],
                        "kind": obj["kind"],
                        addr_field: obj["address_hex"],
                        "donor_addr_hex": obj["address_hex"],
                        "dims": f"{od1}x{od2}",
                        "dim_compat": compat,
                        "unit": obj["unit"],
                        "alpha_bracket_consistent": alpha_ok,
                        "wo70046_run_id": obj["wo70046_run_id"],
                        "evidence_class": "donor",
                        "is_target_proof": False,
                    })
                candidates.sort(
                    key=lambda c: (
                        0 if c["alpha_bracket_consistent"] else 1,
                        0 if c["dim_compat"] == "EXACT_DIM" else 1,
                        int(c["donor_addr_hex"], 16),
                        c["name"],
                    )
                )
                candidates = candidates[:8]
            else:
                status = "WIDE_BRACKET"
    return {
        "status": status,
        "span_bytes": span,
        "anchors": anchors,
        "candidate_count": len(candidates),
        "candidates": candidates,
    }


def run_stage3_crossmatch(
    *,
    register_json: Path = DEFAULT_REGISTER_JSON,
    crosswalk_tsv: Path = DEFAULT_CROSSWALK_TSV,
    lst_archive: Path = DEFAULT_LST_ARCHIVE,
    stage2_json: Optional[Path] = DEFAULT_STAGE2_JSON,
    wo65324_tsv: Optional[Path] = DEFAULT_WO65324_TSV,
    wo70017_tsv: Optional[Path] = DEFAULT_WO70017_TSV,
    wo70027_tsv: Optional[Path] = DEFAULT_WO70027_TSV,
    wo70046_tsv: Optional[Path] = DEFAULT_WO70046_TSV,
    xml_inputs: Sequence[Path] = DEFAULT_STAGE1_XML_INPUTS,
    donor_rom_specs: Sequence[Tuple[str, str]] = DEFAULT_DONOR_ROM_SPECS,
    ems3110_pairs: Sequence[Tuple[str, str, str]] = DEFAULT_EMS3110_PAIRS,
    xml_crosswalk_tsv: Optional[Path] = DEFAULT_XML_CROSSWALK_TSV,
    base_table_objects: Optional[Path] = DEFAULT_BASE_TABLE_OBJECTS,
    family_profiles_tsv: Optional[Path] = DEFAULT_FAMILY_PROFILES_TSV,
    family_components_tsv: Optional[Path] = DEFAULT_FAMILY_COMPONENTS_TSV,
    family_run_summary: Optional[Path] = None,
    target_sha256: str = PINNED_EL19A_SHA256,
) -> dict:
    """Build the unified deterministic Stage 3 cross-match report across all 4 axes."""
    reg_doc = json.loads(Path(register_json).read_text(encoding="utf-8"))
    target_candidates = [
        r for r in (reg_doc.get("records") or []) if r.get("record_class") == "TARGET_CANDIDATE"
    ]
    target_candidates.sort(key=lambda r: _parse_int_opt(r.get("address")) or 0)

    # Calibration bytes reconstructed from annotated LST archive for non-constant curves/maps
    cal_bytes = reconstruct_cal_slice_from_lst(lst_archive) if Path(lst_archive).exists() else b""
    lst_bytes_verified = 0
    lst_bytes_mismatch = 0

    # Stage 2 triage lookup (15 tables)
    stage2_by_addr: Dict[int, dict] = {}
    if stage2_json and Path(stage2_json).exists():
        s2_doc = json.loads(Path(stage2_json).read_text(encoding="utf-8"))
        for row in s2_doc.get("tables") or []:
            a = _parse_int_opt(row.get("address_hex"))
            if a is not None:
                stage2_by_addr[a] = row

    # Crosswalk donor exact-payload & Release-1 name lookup
    cw_rows = _read_tsv(crosswalk_tsv)
    cw_exact_by_el19a: Dict[int, List[dict]] = defaultdict(list)
    r1_names_by_addr: Dict[int, List[str]] = defaultdict(list)
    for r in cw_rows:
        sid = r.get("source_id")
        if sid == "xml_r1":
            el_addr = _parse_int_opt(r.get("address_normalized")) or _parse_int_opt(r.get("raw_address"))
            obj_name = str(r.get("object_name") or "").strip()
            if el_addr is not None and obj_name and obj_name not in r1_names_by_addr[el_addr]:
                r1_names_by_addr[el_addr].append(obj_name)
            continue
        if sid != "donor":
            continue
        el_addr = _parse_int_opt(r.get("address_normalized"))
        dn_addr = _parse_int_opt(r.get("donor_address_normalized"))
        if el_addr is None or dn_addr is None:
            continue
        pf = {}
        try:
            pf = json.loads(r.get("parsed_fields_json") or "{}")
        except json.JSONDecodeError:
            pf = {}
        comp_cls = str(pf.get("comparison_class") or "")
        dfam = str(pf.get("donor_family") or "")
        entry = {
            "donor_family": dfam,
            "donor_address": dn_addr,
            "donor_address_hex": _fmt_addr(dn_addr),
            "comparison_class": comp_cls,
            "donor_address_count": _parse_int_opt(pf.get("donor_address_count")) or 1,
        }
        if comp_cls == "exact_payload_same_geometry":
            cw_exact_by_el19a[el_addr].append(entry)

    # WO65324 15 exact non-constant named matches + WO70027 V6 A2L <-> scanner align
    w65324_by_el19a: Dict[int, List[dict]] = defaultdict(list)
    for r in _read_tsv(wo65324_tsv):
        el_addr = _parse_int_opt(r.get("el19a_address"))
        if el_addr is None:
            continue
        w65324_by_el19a[el_addr].append(r)

    w70027_by_v6_addr: Dict[int, List[dict]] = defaultdict(list)
    for r in _read_tsv(wo70027_tsv):
        if str(r.get("geometry_match") or "").upper() != "YES":
            continue
        va = _parse_int_opt(r.get("a2l_addr")) or _parse_int_opt(r.get("table_addr"))
        if va is not None and r.get("a2l_name"):
            w70027_by_v6_addr[va].append(r)

    # WO70017 + WO70046 V6 & Juke A2L catalogs
    wo70017_rows = load_wo70017_metadata_tsv(Path(wo70017_tsv)) if (wo70017_tsv and Path(wo70017_tsv).exists()) else []
    wo70046_rows = _read_tsv(wo70046_tsv)
    v6_objects, v6_by_addr = _build_donor_a2l_catalog(wo70017_rows, wo70046_rows, "V6")
    juke_objects, juke_by_addr = _build_donor_a2l_catalog(wo70017_rows, wo70046_rows, "Juke")

    # Build V6 and Juke monotonic anchor chains on non-constant EL19A tables
    raw_v6_anchors: List[dict] = []
    raw_juke_anchors: List[dict] = []
    for tc in target_candidates:
        el_addr = _parse_int_opt(tc.get("address"))
        if el_addr is None or _norm_bool(tc.get("constant")):
            continue
        if el_addr in w65324_by_el19a:
            w = w65324_by_el19a[el_addr][0]
            sym = str(w.get("shared_a2l_symbol_reference_only") or "").strip()
            va = _parse_int_opt(w.get("v6_donor_address"))
            if va is not None:
                raw_v6_anchors.append({
                    "el19a_addr": el_addr,
                    "el19a_addr_hex": _fmt_addr(el_addr),
                    "donor_addr": va,
                    "donor_addr_hex": _fmt_addr(va),
                    "symbol": sym or (v6_by_addr[va][0]["name"] if va in v6_by_addr else ""),
                    "anchor_basis": "WO65324_EXACT_NONCONST",
                })
            ja = _parse_int_opt(w.get("juke_donor_address"))
            if ja is not None:
                raw_juke_anchors.append({
                    "el19a_addr": el_addr,
                    "el19a_addr_hex": _fmt_addr(el_addr),
                    "donor_addr": ja,
                    "donor_addr_hex": _fmt_addr(ja),
                    "symbol": sym or (juke_by_addr[ja][0]["name"] if ja in juke_by_addr else ""),
                    "anchor_basis": "WO65324_EXACT_NONCONST",
                })
            continue
        v6_exacts = [
            e for e in cw_exact_by_el19a.get(el_addr, [])
            if e["donor_family"].upper() == "V6" and e["donor_address_count"] == 1
        ]
        if len(v6_exacts) == 1:
            va = v6_exacts[0]["donor_address"]
            a2l_cands = [x for x in v6_by_addr.get(va, []) if x["kind"] in ("CURVE", "MAP", "AXIS_PTS")]
            sym = a2l_cands[0]["name"] if a2l_cands else (
                w70027_by_v6_addr[va][0]["a2l_name"] if va in w70027_by_v6_addr else ""
            )
            if sym:
                raw_v6_anchors.append({
                    "el19a_addr": el_addr,
                    "el19a_addr_hex": _fmt_addr(el_addr),
                    "donor_addr": va,
                    "donor_addr_hex": _fmt_addr(va),
                    "symbol": sym,
                    "anchor_basis": "CROSSWALK_EXACT_V6_UNIQUE_ADDR",
                })
        juke_exacts = [
            e for e in cw_exact_by_el19a.get(el_addr, [])
            if e["donor_family"].upper() == "JUKE" and e["donor_address_count"] == 1
        ]
        if len(juke_exacts) == 1:
            ja = juke_exacts[0]["donor_address"]
            a2l_cands = [x for x in juke_by_addr.get(ja, []) if x["kind"] in ("CURVE", "MAP", "AXIS_PTS")]
            sym = a2l_cands[0]["name"] if a2l_cands else ""
            if sym:
                raw_juke_anchors.append({
                    "el19a_addr": el_addr,
                    "el19a_addr_hex": _fmt_addr(el_addr),
                    "donor_addr": ja,
                    "donor_addr_hex": _fmt_addr(ja),
                    "symbol": sym,
                    "anchor_basis": "CROSSWALK_EXACT_JUKE_UNIQUE_ADDR",
                })

    anchor_chain = _longest_monotonic_anchor_chain(raw_v6_anchors)
    chain_el_addrs = [a["el19a_addr"] for a in anchor_chain]
    juke_anchor_chain = _longest_monotonic_anchor_chain(raw_juke_anchors)
    juke_chain_el_addrs = [a["el19a_addr"] for a in juke_anchor_chain]

    # Axis 1a: Local SH705x donor ROMs (1TV1B, 1JF51A)
    local_donors = _collect_local_donor_roms(donor_rom_specs)

    # Axis 1b: the persisted FULL_GEOMETRY corpus used by the current family build.
    base_exact_by_key: Dict[str, dict] = {}
    base_corpus_stats = {
        "available": False, "rows_indexed": 0, "unique_images": 0,
        "unique_components": 0, "target_image_present": False,
        "target_image_rows": 0, "path": "", "sha256": "",
    }
    el19a_component_id = ""
    el19a_component_members: set = set()
    component_by_image: Dict[str, str] = {}
    family_profiles = _read_tsv(family_profiles_tsv)
    family_components = _read_tsv(family_components_tsv)
    for row in family_profiles:
        iid = str(row.get("image_id") or "")
        cid = str(row.get("candidate_component_id") or "")
        if iid and cid:
            component_by_image[iid] = cid
        if str(row.get("decoded_rom_sha256") or "").strip().lower() == target_sha256.lower():
            el19a_component_id = cid
    base_corpus_stats["candidate_components"] = len(family_components)
    if el19a_component_id:
        el19a_component_members = {
            iid for iid, cid in component_by_image.items() if cid == el19a_component_id
        }

    target_payload_keys = {
        f"{str(tc.get('payload_sha256') or '').lower()}:{_parse_int_opt(tc.get('byte_length'))}"
        for tc in target_candidates
        if tc.get("payload_sha256") and _parse_int_opt(tc.get("byte_length"))
    }
    if base_table_objects is not None:
        bpath = Path(base_table_objects)
        if not bpath.is_file():
            raise FileNotFoundError(f"Required Stage 3 full-geometry corpus is missing: {bpath}")
        base_corpus_stats.update({
            "available": True,
            "path": str(bpath),
            "sha256": hashlib.sha256(bpath.read_bytes()).hexdigest(),
        })
        opener = gzip.open if bpath.suffix.lower() == ".gz" else open
        required = {
            "image_id", "rom_sha256", "primary_fid", "candidate_component_id",
            "address", "extent_bytes", "table_kind", "element_type",
            "element_width_bytes", "dim1", "dim2", "payload_sha256",
        }
        seen_imgs = set()
        seen_components = set()
        agg_imgs: Dict[str, set] = defaultdict(set)
        agg_fids: Dict[str, set] = defaultdict(set)
        agg_sibs: Dict[str, set] = defaultdict(set)
        agg_components: Dict[str, set] = defaultdict(set)
        agg_standalone: Dict[str, set] = defaultdict(set)
        agg_target: Dict[str, bool] = defaultdict(bool)
        with opener(bpath, "rt", encoding="utf-8-sig", newline="") as fh:
            reader = csv.DictReader(fh, delimiter="\t")
            missing = required - set(reader.fieldnames or [])
            if missing:
                raise ValueError(
                    "Full-geometry corpus schema is incomplete; missing: "
                    + ", ".join(sorted(missing))
                )
            for row in reader:
                base_corpus_stats["rows_indexed"] += 1
                iid = str(row.get("image_id") or "").strip()
                sha = str(row.get("rom_sha256") or "").strip().lower()
                if not iid or not sha:
                    raise ValueError("Full-geometry corpus row lacks image_id or rom_sha256")
                seen_imgs.add(iid)
                cid = str(row.get("candidate_component_id") or "").strip()
                if cid:
                    seen_components.add(cid)
                    component_by_image.setdefault(iid, cid)
                if sha == target_sha256.lower():
                    base_corpus_stats["target_image_present"] = True
                    base_corpus_stats["target_image_rows"] += 1
                    if cid and not el19a_component_id:
                        el19a_component_id = cid
                    if cid:
                        el19a_component_members.add(iid)
                payload_sha = str(row.get("payload_sha256") or "").strip().lower()
                extent = _parse_int_opt(row.get("extent_bytes"))
                if not payload_sha or extent is None:
                    continue
                k = f"{payload_sha}:{extent}"
                if k not in target_payload_keys:
                    continue
                if sha == target_sha256.lower():
                    agg_target[k] = True
                    continue
                agg_imgs[k].add(iid)
                fid = str(row.get("primary_fid") or "").strip().upper()
                if fid:
                    agg_fids[k].add(fid)
                if cid:
                    agg_components[k].add(cid)
                else:
                    agg_standalone[k].add(iid)
                if el19a_component_id and cid == el19a_component_id:
                    agg_sibs[k].add(iid)
        base_corpus_stats["unique_images"] = len(seen_imgs)
        base_corpus_stats["unique_components"] = len(seen_components)
        base_corpus_stats["target_component_id"] = el19a_component_id
        for k in target_payload_keys:
            base_exact_by_key[k] = {
                "image_count": len(agg_imgs.get(k, set())),
                "fid_count": len(agg_fids.get(k, set())),
                "fids_sample": sorted(agg_fids.get(k, set()))[:10],
                "component_sibling_count": len(agg_sibs.get(k, set())),
                "component_count": len(agg_components.get(k, set())),
                "components_sample": sorted(agg_components.get(k, set()))[:10],
                "standalone_image_count": len(agg_standalone.get(k, set())),
                "target_exact_present": bool(agg_target.get(k, False)),
            }

    # Axis 2: Expanded Stage-1 XML corpus + CI XML payload crosswalk
    existing_xml_inputs = [Path(p) for p in xml_inputs if Path(p).exists()]
    xml_docs = collect_xml_documents(existing_xml_inputs, resolve_inheritance=True)
    xml_by_addr: Dict[int, List[dict]] = defaultdict(list)
    for d in xml_docs:
        if d.get("status") != "ok":
            continue
        rid = d.get("romid") or {}
        xmlid = str(rid.get("xmlid") or "").strip()
        ecuid = str(rid.get("ecuid") or "").strip()
        caseid = str(rid.get("caseid") or rid.get("hwid") or "").strip()
        base = str(d.get("rom_base") or "").strip()
        for tbl in d.get("tables", []):
            sa = tbl.get("storageaddress")
            if sa is None:
                continue
            sx = _parse_int_opt(tbl.get("sizex")) or 1
            sy = _parse_int_opt(tbl.get("sizey")) or 1
            st = str(tbl.get("storagetype") or "").strip().lower()
            xml_by_addr[int(sa)].append({
                "xmlid": xmlid,
                "ecuid": ecuid,
                "fid_tag": caseid,
                "rom_base": base,
                "name": str(tbl.get("name") or ""),
                "category": str(tbl.get("category") or ""),
                "type": str(tbl.get("type") or ""),
                "storagetype": st,
                "sizex": sx,
                "sizey": sy,
                "scaling_units": str(tbl.get("scaling_units") or ""),
                "source_member": Path(d.get("archive_member") or d.get("source_path") or "").name,
            })

    xml_xw_pinned_by_key: Dict[str, List[dict]] = defaultdict(list)
    xml_xw_stats = {
        "available": False,
        "path": "",
        "sha256": "",
        "rows_total": 0,
        "extracted_rows": 0,
        "pinned_exact_rows": 0,
        "local_direct_extracted_rows": 0,
        "xml_documents": 0,
        "exact_identity_linked_documents": 0,
        "linked_decoded_images": 0,
        "extraction_dispositions": {},
        "classifications": {},
        "all_rows_is_target_proof_false": True,
    }
    if xml_crosswalk_tsv is not None:
        xw_path = Path(xml_crosswalk_tsv)
        if not xw_path.is_file():
            raise FileNotFoundError(f"Required refreshed Stage 1 XML crosswalk is missing: {xw_path}")
        xw_opener = gzip.open if xw_path.suffix.lower() == ".gz" else open
        with xw_opener(xw_path, "rt", encoding="utf-8-sig", newline="") as xw_stream:
            xw_reader = csv.DictReader(xw_stream, delimiter="\t")
            xw_fields = set(xw_reader.fieldnames or [])
            xw_rows = list(xw_reader)
        required_xw = {
            "crosswalk_id", "classification", "extraction_disposition",
            "identity_link_status", "xml_doc_id", "linked_decoded_rom_sha256",
            "payload_match_key", "counterpart_decoded_rom_sha256",
            "counterpart_candidate_component_id", "counterpart_target_role",
            "is_target_proof",
        }
        missing_xw = required_xw - xw_fields
        if missing_xw:
            raise ValueError(
                "Refreshed Stage 1 XML crosswalk schema is incomplete; missing: "
                + ", ".join(sorted(missing_xw))
            )
        xml_xw_stats.update({
            "available": True,
            "path": str(xw_path),
            "sha256": hashlib.sha256(xw_path.read_bytes()).hexdigest(),
            "rows_total": len(xw_rows),
        })
        dispositions = Counter()
        classifications = Counter()
        xml_doc_ids = set()
        linked_doc_ids = set()
        linked_image_ids = set()
        for row in xw_rows:
            disposition = str(row.get("extraction_disposition") or "")
            classification = str(row.get("classification") or "")
            dispositions[disposition] += 1
            classifications[classification] += 1
            doc_id = str(row.get("xml_doc_id") or "")
            if doc_id:
                xml_doc_ids.add(doc_id)
            if row.get("identity_link_status") == "LINKED_EXACT_FID" and doc_id:
                linked_doc_ids.add(doc_id)
            linked_sha = str(row.get("linked_decoded_rom_sha256") or "").strip().lower()
            if linked_sha:
                linked_image_ids.add(linked_sha)
            if str(row.get("is_target_proof") or "").strip().lower() in ("true", "1", "yes"):
                xml_xw_stats["all_rows_is_target_proof_false"] = False
            if disposition == "EXTRACTED":
                xml_xw_stats["extracted_rows"] += 1
            cls = classification
            pk = str(row.get("payload_match_key") or "")
            c_sha = str(row.get("counterpart_decoded_rom_sha256") or "").strip().lower()
            target_role = str(row.get("counterpart_target_role") or "")
            if cls == "EXACT_PAYLOAD_AND_GEOMETRY_MATCH" and pk in target_payload_keys:
                if c_sha == target_sha256.lower() and target_role == "EL19A_TARGET_COUNTERPART_PINNED":
                    xml_xw_stats["pinned_exact_rows"] += 1
                    xml_xw_pinned_by_key[pk].append(row)
        xml_xw_stats["table_bearing_xml_documents"] = len(xml_doc_ids)
        xml_xw_stats["table_bearing_exact_identity_linked_documents"] = len(linked_doc_ids)
        xml_xw_stats["table_bearing_decoded_images"] = len(linked_image_ids)
        xml_xw_stats["extraction_dispositions"] = dict(sorted(dispositions.items()))
        xml_xw_stats["classifications"] = dict(sorted(classifications.items()))
        if not xml_xw_stats["all_rows_is_target_proof_false"]:
            raise ValueError("Stage 1 XML crosswalk contains an impermissible is_target_proof=True row")

    # Pin the full document denominator and verify both large inputs are from
    # the same family-index batch. The crosswalk TSV has table-bearing documents
    # only; the identity summary also accounts for documents containing no tables.
    if family_run_summary is not None:
        summary_path = Path(family_run_summary)
        if not summary_path.is_file():
            raise FileNotFoundError(f"Required family-index run summary is missing: {summary_path}")
        family_run = json.loads(summary_path.read_text(encoding="utf-8"))
        family_index_summary = family_run.get("index_summary") or {}
        family_xml_summary = family_index_summary.get("xml_table_payload_crosswalk_summary") or {}
        family_full = family_index_summary.get("full_geometry_table_objects") or {}
        expected_xw_sha = (family_run.get("output_hashes") or {}).get(Path(xml_crosswalk_tsv).name, "")
        expected_full_sha = (family_run.get("output_hashes") or {}).get("nissan_rom_full_geometry_table_objects.tsv.gz", "")
        if expected_xw_sha and xml_xw_stats.get("sha256") != expected_xw_sha:
            raise ValueError("Stage 3 XML crosswalk SHA-256 does not match the family-index run summary")
        if expected_full_sha and base_corpus_stats.get("sha256") != expected_full_sha:
            raise ValueError("Stage 3 full-geometry corpus SHA-256 does not match the family-index run summary")
        xml_xw_stats["family_run_summary_path"] = str(summary_path)
        xml_xw_stats["family_run_summary_sha256"] = hashlib.sha256(summary_path.read_bytes()).hexdigest()
        xml_xw_stats["reference_index_xml_documents"] = family_xml_summary.get("docs_total", 0)
        xml_xw_stats["reference_index_exact_identity_linked_documents"] = family_xml_summary.get("docs_linked_exact_fid", 0)
        xml_xw_stats["reference_index_unlinked_xml_documents"] = family_xml_summary.get("docs_unlinked_xml_identity", 0)
        xml_xw_stats["reference_index_linked_candidate_images"] = family_xml_summary.get("linked_candidate_images", 0)
        xml_xw_stats["reference_index_identity_match_bases"] = family_xml_summary.get("docs_by_match_basis", {})
        xml_xw_stats["reference_index_xml_payload_records"] = family_xml_summary.get("xml_payload_records", 0)
        xml_xw_stats["family_index_xml_crosswalk_sha256"] = expected_xw_sha
        xml_xw_stats["family_index_full_geometry_sha256"] = expected_full_sha
        if xml_xw_stats["reference_index_xml_documents"] <= 0 or xml_xw_stats["reference_index_exact_identity_linked_documents"] <= 0:
            raise ValueError("Family-index run summary contains no exact XML identity binding coverage")
        if family_full.get("unique_images", 0) != base_corpus_stats.get("unique_images", 0):
            raise ValueError("Stage 3 full-geometry image count disagrees with the family-index run summary")

    # Local fallback is permitted only when no full-corpus XML crosswalk was supplied.
    if xml_crosswalk_tsv is None and local_donors["raw_sigs"] and xml_docs:
        local_bind = bind_xml_documents_to_roms(xml_docs, local_donors["raw_sigs"])
        if local_bind.get("docs_linked_exact_fid", 0) > 0:
            local_recs, _ = extract_xml_table_payloads(
                xml_docs,
                rom_loader=lambda p: load_any_rom(Path(p)),
                binding_summary=local_bind,
            )
            for rec in local_recs:
                if rec.get("extraction_disposition") != "EXTRACTED":
                    continue
                xml_xw_stats["local_direct_extracted_rows"] += 1
                pk = str(rec.get("payload_match_key") or "")
                if pk in target_payload_keys:
                    xml_xw_stats["pinned_exact_rows"] += 1
                    xml_xw_pinned_by_key[pk].append({
                        "table_name": rec.get("table_name", ""),
                        "xml_ecuid": rec.get("xml_ecuid", ""),
                        "linked_fid": rec.get("linked_fid", ""),
                        "source_path": rec.get("linked_source_path", ""),
                        "classification": "EXACT_PAYLOAD_AND_GEOMETRY_MATCH",
                        "match_source": "local_direct_xml_donor_extraction",
                    })

    # Axis 4: M4R / EMS3110 normalized vectors
    ems_vectors = _build_ems3110_vectors(ems3110_pairs)

    # Score & rank all 291 TARGET_CANDIDATE tables
    records_out: List[dict] = []
    tier_counts: Counter = Counter()

    for tc in target_candidates:
        el_addr = _parse_int_opt(tc.get("address"))
        if el_addr is None:
            continue
        addr_hex = _fmt_addr(el_addr)
        etype = str(tc.get("element_type") or "")
        width = _parse_int_opt(tc.get("element_width_bytes")) or 1
        dim1 = _parse_int_opt(tc.get("dim1")) or 1
        dim2 = _parse_int_opt(tc.get("dim2")) or 1
        blen = _parse_int_opt(tc.get("byte_length")) or (dim1 * dim2 * width)
        psha = str(tc.get("payload_sha256") or "").strip().lower()
        pkey = f"{psha}:{blen}" if psha else ""
        is_const = _norm_bool(tc.get("constant"))
        is_r1 = _norm_bool(tc.get("xml_release1_presence"))
        r1_names = list(r1_names_by_addr.get(el_addr, []))
        if not r1_names and is_r1:
            m_r1 = _R1_DISP_RE.search(str(tc.get("source_specific_dispositions") or ""))
            if m_r1:
                r1_names = [s.strip() for s in m_r1.group(1).split(";") if s.strip()]
        r1_name_str = " | ".join(r1_names)
        sem_status = str(tc.get("semantic_status") or "")
        s2_info = stage2_by_addr.get(el_addr)
        distinct_bytes = _parse_int_opt(tc.get("distinct_byte_values")) or 0

        # Verify LST calibration slice match & extract numeric values for non-constant curves/maps
        el_vals: Optional[List[int]] = None
        el_shape: Optional[dict] = None
        if cal_bytes and 0 <= el_addr and el_addr + blen <= len(cal_bytes):
            blob = cal_bytes[el_addr : el_addr + blen]
            if psha and hashlib.sha256(blob).hexdigest() == psha:
                lst_bytes_verified += 1
            elif psha:
                lst_bytes_mismatch += 1
            if not is_const:
                el_vals = _unpack_values(blob, etype, "big", dim1 * dim2)
                el_shape = compute_normalized_shape_signature(
                    blob, datatype=etype, endian="big", dim1=dim1, dim2=dim2
                )

        # ---- Axis 1: Structural Conservation & SH705x Donors ----
        reg_donor_cnt = _parse_int_opt(tc.get("donor_exact_unique_donor_rom_ids")) or 0
        reg_v6_cnt = _parse_int_opt(tc.get("donor_exact_unique_v6_addresses")) or 0
        cw_hits = cw_exact_by_el19a.get(el_addr, [])
        cw_families = sorted({h["donor_family"] for h in cw_hits if h.get("donor_family")})

        local_hits = local_donors["by_payload_key"].get(pkey, [])
        tv1b_hits = [h for h in local_hits if h["donor_label"] == "Juke_1TV1B"]
        jf51a_hits = [h for h in local_hits if h["donor_label"] == "GTR_1JF51A"]

        v6_a2l_exact_names: List[str] = []
        for w in w65324_by_el19a.get(el_addr, []):
            s = str(w.get("shared_a2l_symbol_reference_only") or "").strip()
            if s and s not in v6_a2l_exact_names:
                v6_a2l_exact_names.append(s)
        for h in cw_hits:
            if h["donor_family"] == "V6":
                va = h["donor_address"]
                for x in v6_by_addr.get(va, []):
                    if x["kind"] in ("CURVE", "MAP", "AXIS_PTS") and x["name"] not in v6_a2l_exact_names:
                        v6_a2l_exact_names.append(x["name"])
                for x in w70027_by_v6_addr.get(va, []):
                    nm = str(x.get("a2l_name") or "").strip()
                    if nm and nm not in v6_a2l_exact_names:
                        v6_a2l_exact_names.append(nm)

        base_info = base_exact_by_key.get(pkey, {})
        conservation_score = 0.0
        if not is_const:
            if reg_donor_cnt > 0:
                conservation_score += min(25.0, 8.0 + 17.0 * min(reg_donor_cnt, 40) / 40.0)
            if tv1b_hits:
                conservation_score += 12.0
            if jf51a_hits:
                conservation_score += 10.0
            if v6_a2l_exact_names:
                conservation_score += 18.0
            if base_info.get("fid_count", 0) > 1:
                conservation_score += min(15.0, 3.0 * base_info["fid_count"])
            # Exact payload recurrence across distinct structural components is
            # a modest conservation lead, never a family/semantic proof.
            if base_info.get("component_count", 0) > 0:
                conservation_score += min(9.0, 3.0 * base_info["component_count"])

        # ---- Axis 2: Expanded Stage-1 XML Crosswalk ----
        pinned_xw = xml_xw_pinned_by_key.get(pkey, [])
        same_addr_xml_cands: List[dict] = []
        for xm in xml_by_addr.get(el_addr, []):
            xw_w = 2 if "16" in xm["storagetype"] else (1 if "8" in xm["storagetype"] else None)
            compat = _dims_compatible(dim1, dim2, width, xm["sizex"], xm["sizey"], xw_w)
            if compat:
                same_addr_xml_cands.append({
                    **xm,
                    "dim_compat": compat,
                    "evidence_class": "donor",
                    "is_target_proof": False,
                })
        # Deduplicate same-address XML leads by (name, dim_compat, storagetype) preserving CF48D / named priority
        same_addr_xml_cands.sort(
            key=lambda x: (
                0 if x["xmlid"] == "CF48D" else (1 if x["rom_base"] == "A2L" else 2),
                0 if x["dim_compat"] == "EXACT_DIM" else 1,
                x["name"],
                x["xmlid"],
            )
        )
        dedup_xml_leads: List[dict] = []
        seen_xml_names = set()
        for x in same_addr_xml_cands:
            k = (x["name"], x["dim_compat"])
            if k in seen_xml_names:
                continue
            seen_xml_names.add(k)
            dedup_xml_leads.append(x)
            if len(dedup_xml_leads) >= 6:
                break

        xml_score = 0.0
        if pinned_xw and not is_const:
            xml_score += 30.0
        elif dedup_xml_leads:
            xml_score += 14.0 if any(x["dim_compat"] == "EXACT_DIM" for x in dedup_xml_leads) else 8.0

        # ---- Axis 3: WO70046 Monotonic Address-Order Bracket & Neighbor Priors (V6 + Juke) ----
        if not is_const:
            v6_br = _evaluate_monotonic_bracket(
                el_addr,
                dim1,
                dim2,
                width,
                anchor_chain,
                chain_el_addrs,
                v6_objects,
                donor_tag="V6",
                addr_field="v6_addr_hex",
            )
            juke_br = _evaluate_monotonic_bracket(
                el_addr,
                dim1,
                dim2,
                width,
                juke_anchor_chain,
                juke_chain_el_addrs,
                juke_objects,
                donor_tag="Juke",
                addr_field="juke_addr_hex",
            )
        else:
            v6_br = {"status": "UNBRACKETED", "span_bytes": None, "anchors": {}, "candidate_count": 0, "candidates": []}
            juke_br = {"status": "UNBRACKETED", "span_bytes": None, "anchors": {}, "candidate_count": 0, "candidates": []}

        bracket_status = v6_br["status"]
        bracket_span = v6_br["span_bytes"]
        bracket_anchors = v6_br["anchors"]
        bracket_candidates = v6_br["candidates"]

        order_score = 0.0
        if bracket_status == "DIRECT_ANCHOR_NODE":
            order_score = 18.0
        elif bracket_status == "TIGHT_MONOTONIC_BRACKET" and bracket_candidates:
            if any(c["alpha_bracket_consistent"] for c in bracket_candidates):
                order_score = 22.0 if len(bracket_candidates) <= 3 else 16.0
            else:
                order_score = 12.0 if len(bracket_candidates) <= 4 else 8.0

        juke_has_signal = (
            juke_br["status"] == "DIRECT_ANCHOR_NODE"
            or (juke_br["status"] == "TIGHT_MONOTONIC_BRACKET" and juke_br["candidate_count"] > 0)
        )
        if juke_has_signal:
            if order_score > 0.0:
                order_score = min(26.0, order_score + 4.0)
            elif juke_br["status"] == "DIRECT_ANCHOR_NODE":
                order_score = 16.0
            else:
                order_score = 14.0 if any(c["alpha_bracket_consistent"] for c in juke_br["candidates"]) else 10.0

        # ---- Axis 4: M4R / EMS3110 Cross-Architecture Shape & Pearson Leads ----
        m4r_shape_hits: List[dict] = []
        m4r_pearson_hits: List[dict] = []
        if el_shape is not None and not is_const:
            for ent in ems_vectors["by_shape"].get(el_shape["shape_key"], []):
                if ent["trivial_ramp"] and distinct_bytes <= 4:
                    continue
                m4r_shape_hits.append({
                    "cal_family": ent["cal_family"],
                    "name": ent["name"],
                    "desc": ent["desc"][:100],
                    "unit": ent["unit"],
                    "dim": f"{ent['dim1']}x{ent['dim2']}",
                    "match_basis": "quant16_exact_shape",
                    "monotonic": ent["monotonic"],
                    "r": 1.0,
                    "evidence_class": "cross_arch_donor",
                    "sh705x_compatible": False,
                    "is_target_proof": False,
                })
        if el_vals is not None and not is_const and (dim1 * dim2) >= 6 and distinct_bytes >= 4 and not _is_trivial_ramp(el_vals):
            el_floats = [float(v) for v in el_vals]
            seen_m4r_names = {h["name"] for h in m4r_shape_hits}
            for ent in ems_vectors["by_dims"].get((dim1, dim2), []):
                if ent["name"] in seen_m4r_names or ent["trivial_ramp"]:
                    continue
                r_val = _pearson_corr(el_floats, [float(v) for v in ent["vals"]])
                if r_val is not None and r_val >= 0.990:
                    seen_m4r_names.add(ent["name"])
                    m4r_pearson_hits.append({
                        "cal_family": ent["cal_family"],
                        "name": ent["name"],
                        "desc": ent["desc"][:100],
                        "unit": ent["unit"],
                        "dim": f"{ent['dim1']}x{ent['dim2']}",
                        "match_basis": "pearson_r>=0.990",
                        "monotonic": ent["monotonic"],
                        "r": round(r_val, 5),
                        "evidence_class": "cross_arch_donor",
                        "sh705x_compatible": False,
                        "is_target_proof": False,
                    })
            m4r_pearson_hits.sort(key=lambda h: (-h["r"], h["cal_family"], h["name"]))
        m4r_all_hits = (m4r_shape_hits + m4r_pearson_hits)[:5]

        m4r_score = 0.0
        if m4r_all_hits:
            best_r = max(h["r"] for h in m4r_all_hits)
            non_mono = el_shape is not None and el_shape.get("monotonic") == "non_monotonic"
            if any(h["match_basis"] == "quant16_exact_shape" for h in m4r_all_hits):
                m4r_score = 16.0 if non_mono else 10.0
            else:
                m4r_score = 12.0 if (non_mono and best_r >= 0.995) else 8.0

        # ---- Synthesis & Priority Tier ----
        active_axes = []
        if (not is_const) and (reg_donor_cnt > 0 or tv1b_hits or jf51a_hits or v6_a2l_exact_names or base_info.get("image_count", 0) > 0 or base_info.get("component_count", 0) > 0):
            active_axes.append("A1_CONSERVATION")
        if pinned_xw or dedup_xml_leads:
            active_axes.append("A2_XML")
        has_a3_order = (
            (bracket_status == "TIGHT_MONOTONIC_BRACKET" and bool(bracket_candidates))
            or bracket_status == "DIRECT_ANCHOR_NODE"
            or juke_has_signal
        )
        if (not is_const) and has_a3_order:
            active_axes.append("A3_ORDER_BRACKET")
        if m4r_all_hits:
            active_axes.append("A4_M4R_SHAPE")

        total_score = round(conservation_score + xml_score + order_score + m4r_score, 2)
        is_unresolved = (sem_status == "SEMANTIC_UNRESOLVED")
        if not is_unresolved:
            priority_tier = "T3_FINDINGS_QUALIFIED_OR_CONSTANT"
        elif is_const:
            priority_tier = "T4_UNMATCHED_OR_CONSTANT_QUEUE_TRACE"
        else:
            is_multi_axis = len(active_axes) >= 2 and total_score >= 28.0
            is_single_axis = len(active_axes) >= 1 and total_score >= 12.0
            if not is_r1:
                if is_multi_axis:
                    priority_tier = "T1A_MISSING_R1_MULTI_AXIS"
                elif is_single_axis:
                    priority_tier = "T2A_MISSING_R1_SINGLE_AXIS"
                else:
                    priority_tier = "T4_UNMATCHED_OR_CONSTANT_QUEUE_TRACE"
            else:
                if is_multi_axis:
                    priority_tier = "T1B_R1_UNRESOLVED_MULTI_AXIS"
                elif is_single_axis:
                    priority_tier = "T2B_R1_UNRESOLVED_SINGLE_AXIS"
                else:
                    priority_tier = "T4_UNMATCHED_OR_CONSTANT_QUEUE_TRACE"

        if s2_info:
            stage2_tag = str(s2_info.get("release2_disposition") or "")
        elif not is_r1 and not is_const:
            stage2_tag = "UNMAPPED_IN_R1_NONCONST"
        else:
            stage2_tag = "IN_RELEASE1" if is_r1 else "CONSTANT_OR_ZERO"

        tier_counts[priority_tier] += 1
        records_out.append({
            "address_hex": addr_hex,
            "address": el_addr,
            "geometry": f"{dim1}x{dim2}",
            "element_type": etype,
            "byte_length": blen,
            "payload_sha256": psha,
            "payload_match_key": pkey,
            "constant": is_const,
            "distinct_byte_values": distinct_bytes,
            "helper_kinds": str(tc.get("helper_kinds") or ""),
            "call_count": _parse_int_opt(tc.get("call_count")) or 0,
            "xml_release1_presence": is_r1,
            "xml_release1_name": r1_name_str,
            "semantic_status": sem_status,
            "stage2_status": stage2_tag,
            "priority_tier": priority_tier,
            "composite_stage3_score": total_score,
            "active_axes_count": len(active_axes),
            "active_axes": active_axes,
            "score_breakdown": {
                "axis1_conservation": round(conservation_score, 2),
                "axis2_xml": round(xml_score, 2),
                "axis3_order_bracket": round(order_score, 2),
                "axis4_m4r_shape": round(m4r_score, 2),
            },
            "axis1_conservation": {
                "register_exact_donor_roms": reg_donor_cnt,
                "register_exact_v6_addrs": reg_v6_cnt,
                "crosswalk_exact_families": cw_families,
                "juke_1tv1b_exact_hits": len(tv1b_hits),
                "juke_1tv1b_addrs": sorted({h["address_hex"] for h in tv1b_hits})[:5],
                "gtr_1jf51a_exact_hits": len(jf51a_hits),
                "gtr_1jf51a_addrs": sorted({h["address_hex"] for h in jf51a_hits})[:5],
                "v6_a2l_exact_symbols": v6_a2l_exact_names,
                "base541_exact_images": base_info.get("image_count", 0),
                "base541_exact_fids": base_info.get("fid_count", 0),
                "base541_component_count": base_info.get("component_count", 0),
                "base541_components_sample": base_info.get("components_sample", []),
                "base541_standalone_images": base_info.get("standalone_image_count", 0),
                "base541_target_exact_present": base_info.get("target_exact_present", False),
                "component_siblings_conserved": base_info.get("component_sibling_count", 0),
            },
            "axis2_expanded_xml": {
                "pinned_exact_crosswalk_hits": len(pinned_xw),
                "pinned_exact_names": sorted({str(r.get("table_name") or "") for r in pinned_xw if r.get("table_name")})[:5],
                "same_address_geometry_hits": len(dedup_xml_leads),
                "leads": dedup_xml_leads,
            },
            "axis3_wo70046_bracket": {
                "status": bracket_status,
                "v6_span_bytes": bracket_span,
                "anchors": bracket_anchors,
                "candidate_count": len(bracket_candidates),
                "candidates": bracket_candidates,
                "juke": juke_br,
            },
            "axis4_m4r_cross_arch": {
                "shape_hit_count": len(m4r_shape_hits),
                "pearson_hit_count": len(m4r_pearson_hits),
                "leads": m4r_all_hits,
            },
            "evidence_class": "stage3_multi_axis_lead_index",
            "is_target_proof": False,
        })

    # Sort output cleanly by priority tier rank, descending composite score, then address
    tier_order = {
        "T1A_MISSING_R1_MULTI_AXIS": 0,
        "T2A_MISSING_R1_SINGLE_AXIS": 1,
        "T1B_R1_UNRESOLVED_MULTI_AXIS": 2,
        "T2B_R1_UNRESOLVED_SINGLE_AXIS": 3,
        "T3_FINDINGS_QUALIFIED_OR_CONSTANT": 4,
        "T4_UNMATCHED_OR_CONSTANT_QUEUE_TRACE": 5,
    }
    records_out.sort(
        key=lambda r: (
            tier_order.get(r["priority_tier"], 9),
            -r["composite_stage3_score"],
            r["address"],
        )
    )

    nonconst_all = [r for r in records_out if not r["constant"]]
    nonconst_unresolved = [r for r in nonconst_all if r["semantic_status"] == "SEMANTIC_UNRESOLVED"]
    missing_r1_nonconst_total = [r for r in nonconst_all if not r["xml_release1_presence"]]
    missing_r1_nonconst_unresolved = [r for r in nonconst_unresolved if not r["xml_release1_presence"]]

    return {
        "schema": SCHEMA_STAGE3_LEADS,
        "target": {
            "name": "EL19A",
            "fid": PINNED_EL19A_FID,
            "decoded_rom_sha256": target_sha256,
            "target_candidate_count": len(records_out),
            "nonconstant_count": len(nonconst_all),
            "unresolved_nonconstant_count": len(nonconst_unresolved),
            "missing_release1_nonconstant_total_count": len(missing_r1_nonconst_total),
            "missing_release1_nonconstant_count": len(missing_r1_nonconst_unresolved),
        },
        "provenance": {
            "lst_bytes_verified": lst_bytes_verified,
            "lst_bytes_mismatch": lst_bytes_mismatch,
            "local_donor_roms": local_donors["roms"],
            "wo70017_v6_objects": len(v6_objects),
            "wo70017_juke_objects": len(juke_objects),
            "wo70046_v6_monotonic_anchor_chain_len": len(anchor_chain),
            "wo70046_juke_monotonic_anchor_chain_len": len(juke_anchor_chain),
            "stage1_xml_docs_loaded": len(xml_docs),
            "stage1_xml_tables_indexed": sum(len(d.get("tables", [])) for d in xml_docs),
            "ems3110_buckets": ems_vectors["buckets"],
            "full_corpus_base_objects": base_corpus_stats,
            "xml_payload_crosswalk_stats": xml_xw_stats,
            "el19a_candidate_component_id": el19a_component_id,
            "el19a_component_members": len(el19a_component_members),
        },
        "summary": {
            "tier_counts": dict(sorted(tier_counts.items())),
            "unresolved_nonconst_with_1tv1b_exact": sum(1 for r in nonconst_unresolved if r["axis1_conservation"]["juke_1tv1b_exact_hits"] > 0),
            "unresolved_nonconst_with_1jf51a_exact": sum(1 for r in nonconst_unresolved if r["axis1_conservation"]["gtr_1jf51a_exact_hits"] > 0),
            "unresolved_nonconst_with_v6_a2l_exact": sum(1 for r in nonconst_unresolved if r["axis1_conservation"]["v6_a2l_exact_symbols"]),
            "unresolved_nonconst_with_xml_same_addr_geom": sum(1 for r in nonconst_unresolved if r["axis2_expanded_xml"]["same_address_geometry_hits"] > 0),
            "unresolved_nonconst_with_xml_pinned_exact": sum(1 for r in nonconst_unresolved if r["axis2_expanded_xml"]["pinned_exact_crosswalk_hits"] > 0),
            "unresolved_nonconst_with_tight_wo70046_bracket": sum(1 for r in nonconst_unresolved if r["axis3_wo70046_bracket"]["candidate_count"] > 0),
            "unresolved_nonconst_with_tight_juke_bracket": sum(1 for r in nonconst_unresolved if r["axis3_wo70046_bracket"]["juke"]["candidate_count"] > 0),
            "unresolved_nonconst_with_m4r_shape_or_pearson": sum(1 for r in nonconst_unresolved if r["axis4_m4r_cross_arch"]["leads"]),
            "unresolved_nonconst_with_541_exact_images": sum(1 for r in nonconst_unresolved if r["axis1_conservation"]["base541_exact_images"] > 0),
            "unresolved_nonconst_with_541_component_support": sum(1 for r in nonconst_unresolved if r["axis1_conservation"]["base541_component_count"] > 0),
            "unresolved_nonconst_with_541_multi_component_support": sum(1 for r in nonconst_unresolved if r["axis1_conservation"]["base541_component_count"] > 1),
            "unresolved_nonconst_with_541_target_exact_present": sum(1 for r in nonconst_unresolved if r["axis1_conservation"]["base541_target_exact_present"]),
        },
        "anchor_chain": anchor_chain,
        "juke_anchor_chain": juke_anchor_chain,
        "records": records_out,
        "epistemic_note": (
            "All donor XML/A2L/ROM/WO70046/M4R entries are strictly non-authoritative leads "
            "(is_target_proof=False). Stage 4 disassembly/reader verification is required before "
            "promoting any semantic name, scaling, or axis meaning into EL19A Release 2."
        ),
    }


TSV_FIELDS: Tuple[str, ...] = (
    "priority_tier",
    "composite_stage3_score",
    "axis1_conservation_score",
    "axis2_xml_score",
    "axis3_order_bracket_score",
    "axis4_m4r_shape_score",
    "address_hex",
    "geometry",
    "element_type",
    "byte_length",
    "constant",
    "xml_release1_presence",
    "xml_release1_name",
    "semantic_status",
    "stage2_status",
    "active_axes",
    "reg_exact_donors",
    "crosswalk_exact_families",
    "juke_1tv1b_hits",
    "gtr_1jf51a_hits",
    "v6_a2l_exact_symbols",
    "base541_exact_images",
    "base541_exact_fids",
    "base541_component_count",
    "base541_component_siblings",
    "base541_standalone_images",
    "base541_target_exact_present",
    "xml_pinned_exact_hits",
    "xml_same_addr_geom_hits",
    "top_xml_leads",
    "wo70046_bracket_status",
    "wo70046_top_candidates",
    "m4r_hits",
    "top_m4r_leads",
    "is_target_proof",
)


def to_tsv_rows(report: dict) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for rec in report.get("records", []):
        a1 = rec["axis1_conservation"]
        a2 = rec["axis2_expanded_xml"]
        a3 = rec["axis3_wo70046_bracket"]
        a4 = rec["axis4_m4r_cross_arch"]
        rows.append({
            "priority_tier": rec["priority_tier"],
            "composite_stage3_score": rec["composite_stage3_score"],
            "axis1_conservation_score": rec["score_breakdown"]["axis1_conservation"],
            "axis2_xml_score": rec["score_breakdown"]["axis2_xml"],
            "axis3_order_bracket_score": rec["score_breakdown"]["axis3_order_bracket"],
            "axis4_m4r_shape_score": rec["score_breakdown"]["axis4_m4r_shape"],
            "address_hex": rec["address_hex"],
            "geometry": rec["geometry"],
            "element_type": rec["element_type"],
            "byte_length": rec["byte_length"],
            "constant": str(rec["constant"]).upper(),
            "xml_release1_presence": str(rec["xml_release1_presence"]).upper(),
            "xml_release1_name": rec["xml_release1_name"],
            "semantic_status": rec["semantic_status"],
            "stage2_status": rec["stage2_status"],
            "active_axes": ";".join(rec["active_axes"]),
            "reg_exact_donors": a1["register_exact_donor_roms"],
            "crosswalk_exact_families": ";".join(a1["crosswalk_exact_families"]),
            "juke_1tv1b_hits": a1["juke_1tv1b_exact_hits"],
            "gtr_1jf51a_hits": a1["gtr_1jf51a_exact_hits"],
            "v6_a2l_exact_symbols": ";".join(a1["v6_a2l_exact_symbols"]),
            "base541_exact_images": a1["base541_exact_images"],
            "base541_exact_fids": a1["base541_exact_fids"],
            "base541_component_count": a1["base541_component_count"],
            "base541_component_siblings": a1["component_siblings_conserved"],
            "base541_standalone_images": a1["base541_standalone_images"],
            "base541_target_exact_present": str(a1["base541_target_exact_present"]).upper(),
            "xml_pinned_exact_hits": a2["pinned_exact_crosswalk_hits"],
            "xml_same_addr_geom_hits": a2["same_address_geometry_hits"],
            "top_xml_leads": "; ".join(f"{x['name']}({x['xmlid']}:{x['dim_compat']})" for x in a2["leads"][:3]),
            "wo70046_bracket_status": a3["status"],
            "wo70046_top_candidates": "; ".join(
                f"{c['name']}@{c['v6_addr_hex']}[{'A' if c['alpha_bracket_consistent'] else 'G'}]"
                for c in a3["candidates"][:3]
            ),
            "m4r_hits": len(a4["leads"]),
            "top_m4r_leads": "; ".join(
                f"{m['name']}({m['cal_family']}:{m['match_basis']}:r={m['r']})"
                for m in a4["leads"][:2]
            ),
            "is_target_proof": "FALSE",
        })
    return rows


def render_markdown_summary(report: dict) -> str:
    tgt = report["target"]
    prov = report["provenance"]
    summ = report["summary"]
    lines = [
        "# Stage 3 — EL19A Unified Multi-Axis Cross-Match Report",
        "",
        f"- **Schema:** `{report['schema']}`",
        f"- **Target:** `{tgt['name']}` (FID `{tgt['fid']}`, SHA-256 `{tgt['decoded_rom_sha256'][:16]}...`)",
        f"- **Target Scope:** `{tgt['target_candidate_count']}` `TARGET_CANDIDATE` tables (`{tgt['nonconstant_count']}` non-constant, `{tgt['unresolved_nonconstant_count']}` unresolved non-constant, `{tgt['missing_release1_nonconstant_total_count']}` missing from Release 1 XML / `{tgt['missing_release1_nonconstant_count']}` unresolved missing from Release 1 XML)",
        f"- **LST Byte Verification:** `{prov['lst_bytes_verified']}` SHA-256 verified (`{prov['lst_bytes_mismatch']}` mismatches)",
        f"- **Stage-1 Expanded XML Corpus:** `{prov['xml_payload_crosswalk_stats'].get('reference_index_xml_documents', prov['stage1_xml_docs_loaded'])}` XML docs (`{prov['xml_payload_crosswalk_stats'].get('reference_index_xml_payload_records', prov['stage1_xml_tables_indexed'])}` table payload rows)",
        f"- **Stage-1 Exact Identity Bindings:** `{prov['xml_payload_crosswalk_stats'].get('reference_index_exact_identity_linked_documents', 0)}` exact-FID-linked docs / `{prov['xml_payload_crosswalk_stats'].get('reference_index_linked_candidate_images', 0)}` decoded image candidates",
        f"- **XML table-bearing subset:** `{prov['xml_payload_crosswalk_stats'].get('table_bearing_xml_documents', 0)}` docs, `{prov['xml_payload_crosswalk_stats'].get('table_bearing_exact_identity_linked_documents', 0)}` exact-linked docs, `{prov['xml_payload_crosswalk_stats'].get('rows_total', 0)}` placement-crosswalk rows",
        f"- **WO70046 Monotonic Anchor Chains:** V6 `{prov['wo70046_v6_monotonic_anchor_chain_len']}` anchored points (`{prov['wo70017_v6_objects']}` V6 A2L objects); Juke `{prov['wo70046_juke_monotonic_anchor_chain_len']}` anchored points (`{prov['wo70017_juke_objects']}` Juke A2L objects)",
        f"- **Local Donor SH705x ROMs:** " + ", ".join(f"{r['label']} (`{r['fid']}`, {r['table_count']} tables)" for r in prov["local_donor_roms"]),
        f"- **EMS3110 / M4R Cross-Arch Vectors:** " + ", ".join(f"{b['cal_family']} ({b['extracted_vectors']} vectors)" for b in prov["ems3110_buckets"]),
        f"- **541-ROM Full-Corpus Base Objects Attached:** `{prov['full_corpus_base_objects']['available']}` (`{prov['full_corpus_base_objects']['unique_images']}` images, `{prov['full_corpus_base_objects']['rows_indexed']}` rows, `{prov['full_corpus_base_objects'].get('unique_components', 0)}` components)",
        f"- **Full-Corpus Target Link:** target image present=`{prov['full_corpus_base_objects'].get('target_image_present', False)}`, target rows=`{prov['full_corpus_base_objects'].get('target_image_rows', 0)}`, component=`{prov['full_corpus_base_objects'].get('target_component_id', '') or 'NO_MULTI_IMAGE_COMPONENT'}`, source SHA-256=`{prov['full_corpus_base_objects'].get('sha256', '')}`",
        "",
        "## Priority Tiers & Signal Coverage (Unresolved Non-Constant)",
        "",
        "> **Tier terminology:** T1/T2 “multi-axis” means two or more independent evidence channels (A1–A4) are active; it does not describe the physical dimensions of the EL19A table. The table geometry remains in the separate Dim column.",
        "> **Target self-match boundary:** the 541-corpus target-exact flag is a byte-coverage check against the pinned EL19A image. It is not counted as donor image/FID/component support and is not an independent corroboration signal.",
        "",
    ]
    for k, v in sorted(summ["tier_counts"].items()):
        lines.append(f"- `{k}`: **{v}**")
    lines.extend([
        "",
        "Signal hits across the unresolved non-constant cohort:",
        f"- `Juke_1TV1B` exact payload matches: **{summ['unresolved_nonconst_with_1tv1b_exact']}**",
        f"- `GTR_1JF51A` exact payload matches: **{summ['unresolved_nonconst_with_1jf51a_exact']}**",
        f"- `V6` A2L exact payload symbol links: **{summ['unresolved_nonconst_with_v6_a2l_exact']}**",
        f"- Stage-1 XML pinned exact crosswalk matches: **{summ['unresolved_nonconst_with_xml_pinned_exact']}**",
        f"- Stage-1 XML same-address + compatible geometry leads: **{summ['unresolved_nonconst_with_xml_same_addr_geom']}**",
        f"- `WO70046` tight V6 monotonic bracket candidates: **{summ['unresolved_nonconst_with_tight_wo70046_bracket']}**",
        f"- `WO70046` tight Juke monotonic bracket candidates: **{summ['unresolved_nonconst_with_tight_juke_bracket']}**",
        f"- `M4R`/`Kangoo` EMS3110 normalized shape / `r >= 0.990` leads: **{summ['unresolved_nonconst_with_m4r_shape_or_pearson']}**",
        f"- 541-image exact payload donors: **{summ['unresolved_nonconst_with_541_exact_images']}**",
        f"- 541-image structural-component support: **{summ['unresolved_nonconst_with_541_component_support']}** (multi-component: **{summ['unresolved_nonconst_with_541_multi_component_support']}**)",
        "",
    ])

    def _emit_table(title: str, rows: List[dict], limit: int) -> None:
        lines.extend([
            f"## {title}",
            "",
            "| Addr | Dim | R1 Name | Score | Tier | Exact Donors / V6 / 1TV1B / 1JF51A | Top XML Lead | Top WO70046 Bracket | Top M4R Lead |",
            "|------|-----|---------|-------|------|------------------------------------|--------------|---------------------|--------------|",
        ])
        for r in rows[:limit]:
            a1 = r["axis1_conservation"]
            a2 = r["axis2_expanded_xml"]
            a3 = r["axis3_wo70046_bracket"]
            a4 = r["axis4_m4r_cross_arch"]
            a1_txt = f"541={a1['base541_exact_images']} donors/{a1['base541_component_count']} comps, R={a1['register_exact_donor_roms']}, 1TV1B={a1['juke_1tv1b_exact_hits']}, 1JF51A={a1['gtr_1jf51a_exact_hits']}"
            if a1["v6_a2l_exact_symbols"]:
                a1_txt += f", V6={','.join(a1['v6_a2l_exact_symbols'][:2])}"
            xml_txt = f"{a2['leads'][0]['name']} ({a2['leads'][0]['xmlid']})" if a2["leads"] else "-"
            if a3["candidates"]:
                w46_txt = f"{a3['candidates'][0]['name']} ({a3['candidates'][0]['donor_addr_hex']})"
            elif a3["juke"]["candidates"]:
                jc = a3["juke"]["candidates"][0]
                w46_txt = f"Juke:{jc['name']} ({jc['donor_addr_hex']})"
            else:
                w46_txt = a3["status"]
            m4r_txt = f"{a4['leads'][0]['name']} (r={a4['leads'][0]['r']})" if a4["leads"] else "-"
            r1_disp = (r["xml_release1_name"] or "-")[:42]
            lines.append(
                f"| `{r['address_hex']}` | `{r['geometry']}` ({r['element_type']}) | {r1_disp} | "
                f"**{r['composite_stage3_score']}** | `{r['priority_tier'][:3]}` | {a1_txt} | {xml_txt} | {w46_txt} | {m4r_txt} |"
            )
        lines.append("")

    missing_top = [
        r for r in report["records"]
        if r["priority_tier"] in ("T1A_MISSING_R1_MULTI_AXIS", "T2A_MISSING_R1_SINGLE_AXIS")
    ]
    r1_top = [
        r for r in report["records"]
        if r["priority_tier"] in ("T1B_R1_UNRESOLVED_MULTI_AXIS", "T2B_R1_UNRESOLVED_SINGLE_AXIS")
    ]
    _emit_table("Top Missing-from-Release-1 Unresolved Leads (`is_target_proof=False`)", missing_top, 25)
    _emit_table("Top Release-1 Semantic-Unresolved Multi-Axis Leads (`is_target_proof=False`)", r1_top, 25)
    lines.extend([f"> **Epistemic Boundary:** {report['epistemic_note']}", ""])
    return "\n".join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Stage 3 EL19A unified multi-axis cross-match & ranked lead generator")
    ap.add_argument("--register-json", default=str(DEFAULT_REGISTER_JSON))
    ap.add_argument("--crosswalk-tsv", default=str(DEFAULT_CROSSWALK_TSV))
    ap.add_argument("--lst-archive", default=str(DEFAULT_LST_ARCHIVE))
    ap.add_argument("--stage2-json", default=str(DEFAULT_STAGE2_JSON))
    ap.add_argument("--wo65324-tsv", default=str(DEFAULT_WO65324_TSV))
    ap.add_argument("--wo70017-tsv", default=str(DEFAULT_WO70017_TSV))
    ap.add_argument("--wo70027-tsv", default=str(DEFAULT_WO70027_TSV))
    ap.add_argument("--wo70046-tsv", default=str(DEFAULT_WO70046_TSV))
    ap.add_argument("--xml-crosswalk-tsv", default=str(DEFAULT_XML_CROSSWALK_TSV))
    ap.add_argument("--base-table-objects", default=str(DEFAULT_BASE_TABLE_OBJECTS))
    ap.add_argument("--family-profiles-tsv", default=str(DEFAULT_FAMILY_PROFILES_TSV))
    ap.add_argument("--family-components-tsv", default=str(DEFAULT_FAMILY_COMPONENTS_TSV))
    ap.add_argument("--family-run-summary", default=str(DEFAULT_FAMILY_RUN_SUMMARY))
    ap.add_argument("--out-json", default="EVIDENCE/STAGE3_EL19A_UNIFIED_LEADS.json")
    ap.add_argument("--out-tsv", default="EVIDENCE/STAGE3_EL19A_UNIFIED_LEADS.tsv")
    ap.add_argument("--out-md", default="EVIDENCE/STAGE3_EL19A_UNIFIED_LEADS.md")
    args = ap.parse_args(argv)

    def _opt(p: str) -> Optional[Path]:
        return Path(p) if p and Path(p).exists() else None

    for required_path in (
        args.base_table_objects,
        args.xml_crosswalk_tsv,
        args.family_profiles_tsv,
        args.family_components_tsv,
        args.family_run_summary,
    ):
        if not Path(required_path).is_file():
            raise FileNotFoundError(f"Required Stage 3 batch input is missing: {required_path}")
    stage1_xml_inputs = set(DEFAULT_STAGE1_XML_INPUTS)
    scanned_xml_dir = Path("EVIDENCE/rr roms")
    if scanned_xml_dir.is_dir():
        stage1_xml_inputs.update(
            path for path in scanned_xml_dir.rglob("*.xml") if path.is_file()
        )
    report = run_stage3_crossmatch(
        register_json=Path(args.register_json),
        crosswalk_tsv=Path(args.crosswalk_tsv),
        lst_archive=Path(args.lst_archive),
        stage2_json=_opt(args.stage2_json),
        wo65324_tsv=_opt(args.wo65324_tsv),
        wo70017_tsv=_opt(args.wo70017_tsv),
        wo70027_tsv=_opt(args.wo70027_tsv),
        wo70046_tsv=_opt(args.wo70046_tsv),
        xml_inputs=tuple(sorted(stage1_xml_inputs, key=lambda p: p.as_posix().lower())),
        xml_crosswalk_tsv=Path(args.xml_crosswalk_tsv),
        base_table_objects=Path(args.base_table_objects),
        family_profiles_tsv=Path(args.family_profiles_tsv),
        family_components_tsv=Path(args.family_components_tsv),
        family_run_summary=Path(args.family_run_summary),
    )
    atomic_write_json(Path(args.out_json), report)
    _write_tsv(Path(args.out_tsv), TSV_FIELDS, to_tsv_rows(report))
    md_path = Path(args.out_md)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_markdown_summary(report), encoding="utf-8")
    print(json.dumps({
        "schema": report["schema"],
        "out_json": args.out_json,
        "out_tsv": args.out_tsv,
        "out_md": args.out_md,
        "summary": report["summary"],
        "lst_bytes_verified": report["provenance"]["lst_bytes_verified"],
        "lst_bytes_mismatch": report["provenance"]["lst_bytes_mismatch"],
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
