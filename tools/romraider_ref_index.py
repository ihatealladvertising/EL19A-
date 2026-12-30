#!/usr/bin/env python3
"""
Milestone 3 Standalone Relational A2L / XML / ROM Reference Indexer (`tools/romraider_ref_index.py`)

Independently executable, rebuildable reference database builder and matcher.
Implements Milestone 3 (WO70034 + WO70035) and Manager Refinement E:
  1. Relational A2L parser (`CHARACTERISTIC`, `AXIS_PTS`, `MEASUREMENT`, `COMPU_METHOD`,
     `COMPU_TAB`, `COMPU_VTAB`, `RECORD_LAYOUT`, `FUNCTION`, `GROUP`), retaining duplicate
     address declarations, raw formulas, and source SHA-256 hashes.
  2. Ingestion of `CONTROL/WO70017_DONOR_METADATA.tsv`.
  3. Multi-source RomRaider XML corpus indexer (`.xml`, directories, and `.zip` archives),
     recording `<romid>`, `<scaling>`, `<table>` + nested axes, and parse errors without failing.
  4. Metadata-bounded ROM signature indexer (code-window hashes bounded by discovered
     layout/FID/active_end — never a single hardcoded split) + non-trivial payload hashes.
  5. Cross-reference matcher preserving all conflicts and keeping every donor lead typed as
     `evidence_class="donor"` (`is_target_proof=False`).
  6. WO70049 exact XML-table payload layer: bind a parsed XML document to decoded SH705x
     ROM images only by exact romid/ecuid -> parsed primary FID equality, slice the declared
     raw byte extent, and expose a separate hash+length lookup. No filename, prefix, model,
     address, shape or structural-family fallback is used.
"""
import argparse
import collections
import csv
import hashlib
import io
import json
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from sh705x_rom_loader import (  # noqa: E402
    container_spec_exists,
    load_any_rom,
    load_ems3110_cal_bytes,
    parse_nissan_metadata,
    read_container_bytes,
)
from sh7058_cross_rom_scanner import (  # noqa: E402
    _address_hex,
    discover_helpers,
    extract_calls,
    infer_layout,
)
from sh705x_discovery_v2 import DATA_MODEL_VERSION, atomic_write_json  # noqa: E402

SCHEMA_REF_INDEX_V1 = "sh705x-ref-index-v1"
INDEX_SCHEMA_VERSION = "1.3.0"
PARSER_VERSION = "1.3.0"
XML_TABLE_PAYLOAD_SCHEMA = "sh705x-xml-table-payload-v1"

# Explicit, declared RomRaider storage types only. Absent or unrecognised
# representations are retained with an explicit disposition instead of guessing.
XML_STORAGE_SPECS: Dict[str, Tuple[str, int]] = {
    "uint8": ("uint8", 1),
    "ubyte": ("uint8", 1),
    "int8": ("int8", 1),
    "sbyte": ("int8", 1),
    "uint16": ("uint16", 2),
    "uword": ("uint16", 2),
    "int16": ("int16", 2),
    "sword": ("int16", 2),
    "uint32": ("uint32", 4),
    "ulong": ("uint32", 4),
    "int32": ("int32", 4),
    "slong": ("int32", 4),
}


def _sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


# ---------------------------------------------------------------------------
# 1. Relational A2L Parser (Preserves Duplicates & Full Relation Graph)
# ---------------------------------------------------------------------------

def _iter_a2l_blocks(txt: str, keyword: str) -> Iterable[str]:
    marker_begin = f"/begin {keyword}"
    marker_end = f"/end {keyword}"
    pos = 0
    while True:
        idx = txt.find(marker_begin, pos)
        if idx == -1:
            break
        start_body = idx + len(marker_begin)
        # Ensure word boundary after keyword
        if start_body < len(txt) and not txt[start_body].isspace():
            pos = start_body
            continue
        end = txt.find(marker_end, start_body)
        if end == -1:
            yield txt[start_body:].strip()
            break
        yield txt[start_body:end].strip()
        pos = end + len(marker_end)


def _strip_subblocks(body: str, sub_kw: str) -> Tuple[str, List[str]]:
    subs: List[str] = []
    out_parts: List[str] = []
    mb = f"/begin {sub_kw}"
    me = f"/end {sub_kw}"
    pos = 0
    while True:
        idx = body.find(mb, pos)
        if idx == -1:
            out_parts.append(body[pos:])
            break
        out_parts.append(body[pos:idx])
        sb = idx + len(mb)
        end = body.find(me, sb)
        if end == -1:
            subs.append(body[sb:].strip())
            break
        subs.append(body[sb:end].strip())
        pos = end + len(me)
    return "".join(out_parts), subs


def _affine_abcf(coeffs: Optional[List[float]]):
    """Return (b, c, f) for an affine, constant-denominator RAT_FUNC.

    This helper requires b != 0 because it is used for the invertible
    internal-to-physical direction.
    """
    if not coeffs or len(coeffs) != 6:
        return None
    a, b, c, d, e, f = coeffs
    if a == 0.0 and d == 0.0 and e == 0.0 and b != 0.0 and f != 0.0:
        return b, c, f
    return None


def _rat_func_physical_to_internal_abcf(coeffs: Optional[List[float]]):
    """Return (b, c, f) for the declared affine RAT_FUNC direction.

    ASAP2 RAT_FUNC is the exception to the usual COMPU_METHOD direction:
    INT = (a*PHYS^2 + b*PHYS + c) / (d*PHYS^2 + e*PHYS + f).
    """
    if not coeffs or len(coeffs) != 6:
        return None
    a, b, c, d, e, f = coeffs
    if a == 0.0 and d == 0.0 and e == 0.0 and f != 0.0:
        return b, c, f
    return None


def _format_linear(scale: float, offset: float) -> str:
    if offset == 0.0:
        return f"x*{scale:g}"
    return f"x*{scale:g}{offset:+g}"


def _compute_linear_formula(coeffs: Optional[List[float]]) -> Optional[str]:
    """Return the invertible internal/raw-to-physical affine inverse of RAT_FUNC.

    RAT_FUNC declares INT=f(PHYS). For a=d=e=0, f!=0 and b!=0:
        INT = (b*PHYS + c)/f
        PHYS = (f*INT - c)/b
    The legacy `linear_formula` field is retained as the convenient
    internal-to-physical view used by workbench/export consumers.
    """
    r = _affine_abcf(coeffs)
    if r is None:
        return None
    b, c, f = r
    return _format_linear(f / b, -c / b)


def _compute_linear_scale(coeffs: Optional[List[float]]) -> Optional[float]:
    r = _affine_abcf(coeffs)
    if r is None:
        return None
    b, _c, f = r
    return f / b


def _compute_linear_offset(coeffs: Optional[List[float]]) -> Optional[float]:
    r = _affine_abcf(coeffs)
    if r is None:
        return None
    b, c, _f = r
    return -c / b


from fractions import Fraction as _Fraction


def _compute_linear_scale_frac(coeffs: Optional[List[float]]) -> Optional[tuple]:
    r = _affine_abcf(coeffs)
    if r is None:
        return None
    b, _c, f = r
    fr = _Fraction(str(f)) / _Fraction(str(b))
    return (fr.numerator, fr.denominator)


def _compute_linear_offset_frac(coeffs: Optional[List[float]]) -> Optional[tuple]:
    r = _affine_abcf(coeffs)
    if r is None:
        return None
    b, c, _f = r
    fr = -_Fraction(str(c)) / _Fraction(str(b))
    return (fr.numerator, fr.denominator)


def _compute_rat_func_physical_to_internal_formula(coeffs: Optional[List[float]]) -> Optional[str]:
    """Return the affine RAT_FUNC in its declared PHYS-to-INT direction."""
    r = _rat_func_physical_to_internal_abcf(coeffs)
    if r is None:
        return None
    b, c, f = r
    return _format_linear(b / f, c / f)


def _compute_rat_func_physical_to_internal_scale(coeffs: Optional[List[float]]) -> Optional[float]:
    r = _rat_func_physical_to_internal_abcf(coeffs)
    if r is None:
        return None
    b, _c, f = r
    return b / f


def _compute_rat_func_physical_to_internal_offset(coeffs: Optional[List[float]]) -> Optional[float]:
    r = _rat_func_physical_to_internal_abcf(coeffs)
    if r is None:
        return None
    _b, c, f = r
    return c / f


def _compute_rat_func_physical_to_internal_scale_frac(coeffs: Optional[List[float]]) -> Optional[tuple]:
    r = _rat_func_physical_to_internal_abcf(coeffs)
    if r is None:
        return None
    b, _c, f = r
    fr = _Fraction(str(b)) / _Fraction(str(f))
    return (fr.numerator, fr.denominator)


def _compute_rat_func_physical_to_internal_offset_frac(coeffs: Optional[List[float]]) -> Optional[tuple]:
    r = _rat_func_physical_to_internal_abcf(coeffs)
    if r is None:
        return None
    _b, c, f = r
    fr = _Fraction(str(c)) / _Fraction(str(f))
    return (fr.numerator, fr.denominator)


def parse_a2l_bytes_relational(raw: bytes, source_path: str = "<memory>") -> dict:
    """
    Parse ASAP2 A2L bytes relationally without collapsing duplicate addresses.
    Retains COMPU_METHOD, COMPU_TAB, COMPU_VTAB, RECORD_LAYOUT, AXIS_PTS,
    CHARACTERISTIC (with AXIS_DESCR and native FUNCTION_LIST), MEASUREMENT,
    FUNCTION, and GROUP. FUNCTION_LIST remains distinct from FUNCTION DEF/REF links.
    """
    txt = raw.decode("cp932", errors="replace")
    src_sha = _sha256_bytes(raw)
    source_id = f"a2l:{Path(source_path).name}#{src_sha[:12]}"
    bo_m = re.search(r"\bBYTE_ORDER\s+(MSB_LAST|MSB_FIRST)\b", txt)
    byte_order = bo_m.group(1) if bo_m else "MSB_FIRST"
    cpu_m = re.search(r'\bCPU_TYPE\s+"([^"]+)"', txt)
    processor_identity = cpu_m.group(1).strip() if cpu_m else None

    compu_methods: Dict[str, dict] = {}
    for blk in _iter_a2l_blocks(txt, "COMPU_METHOD"):
        m = re.match(r'^(\S+)\s+"([^"]*)"\s+(\S+)\s+"([^"]*)"\s+"([^"]*)"', blk)
        if not m:
            continue
        name, desc, conv_type, fmt, unit = m.groups()
        cm = re.search(
            r"\bCOEFFS\s+([-\deE.+]+)\s+([-\deE.+]+)\s+([-\deE.+]+)\s+([-\deE.+]+)\s+([-\deE.+]+)\s+([-\deE.+]+)",
            blk,
        )
        coeffs = [float(x) for x in cm.groups()] if cm else None
        ref_tab = re.search(r"\bCOMPU_TAB_REF\s+(\S+)", blk)
        is_rat_func = conv_type.upper() == "RAT_FUNC"
        linear_scale_frac = _compute_linear_scale_frac(coeffs) if is_rat_func else None
        linear_offset_frac = _compute_linear_offset_frac(coeffs) if is_rat_func else None
        phys_to_int_scale_frac = _compute_rat_func_physical_to_internal_scale_frac(coeffs) if is_rat_func else None
        phys_to_int_offset_frac = _compute_rat_func_physical_to_internal_offset_frac(coeffs) if is_rat_func else None
        compu_methods[name] = {
            "name": name,
            "desc": desc,
            "conversion_type": conv_type,
            "conversion_direction": "PHYSICAL_TO_INTERNAL" if is_rat_func else "INTERNAL_TO_PHYSICAL",
            "linear_formula_direction": "INTERNAL_TO_PHYSICAL" if is_rat_func else None,
            "format": fmt,
            "unit": unit,
            "coeffs": coeffs,
            "raw_coeffs": cm.group(0) if cm else None,
            # Legacy field names are retained, with their documented internal-to-physical meaning.
            "linear_formula": _compute_linear_formula(coeffs) if is_rat_func else None,
            "linear_scale": _compute_linear_scale(coeffs) if is_rat_func else None,
            "linear_offset": _compute_linear_offset(coeffs) if is_rat_func else None,
            "linear_scale_num": linear_scale_frac[0] if linear_scale_frac else None,
            "linear_scale_den": linear_scale_frac[1] if linear_scale_frac else None,
            "linear_offset_num": linear_offset_frac[0] if linear_offset_frac else None,
            "linear_offset_den": linear_offset_frac[1] if linear_offset_frac else None,
            "linear_affine": linear_scale_frac is not None,
            # Explicit A2L-declared RAT_FUNC direction (physical -> internal).
            "rat_func_physical_to_internal_formula": _compute_rat_func_physical_to_internal_formula(coeffs) if is_rat_func else None,
            "rat_func_physical_to_internal_scale": _compute_rat_func_physical_to_internal_scale(coeffs) if is_rat_func else None,
            "rat_func_physical_to_internal_offset": _compute_rat_func_physical_to_internal_offset(coeffs) if is_rat_func else None,
            "rat_func_physical_to_internal_scale_num": phys_to_int_scale_frac[0] if phys_to_int_scale_frac else None,
            "rat_func_physical_to_internal_scale_den": phys_to_int_scale_frac[1] if phys_to_int_scale_frac else None,
            "rat_func_physical_to_internal_offset_num": phys_to_int_offset_frac[0] if phys_to_int_offset_frac else None,
            "rat_func_physical_to_internal_offset_den": phys_to_int_offset_frac[1] if phys_to_int_offset_frac else None,
            "rat_func_physical_to_internal_affine": _rat_func_physical_to_internal_abcf(coeffs) is not None if is_rat_func else False,
            "rat_func_internal_to_physical_invertible": linear_scale_frac is not None,
            "compu_tab_ref": ref_tab.group(1) if ref_tab else None,
        }

    compu_tabs: Dict[str, dict] = {}
    for kw in ("COMPU_TAB", "COMPU_VTAB", "COMPU_VTAB_RANGE"):
        for blk in _iter_a2l_blocks(txt, kw):
            m = re.match(r'^(\S+)\s+"([^"]*)"\s+(\S+)\s+(\d+)', blk)
            if not m:
                continue
            name, desc, conv_type, count_s = m.groups()
            pairs: List[dict] = []
            tail = blk[m.end():]
            if kw == "COMPU_TAB":
                for pm in re.finditer(r"^\s*([-\deE.+]+)\s+([-\deE.+]+)", tail, re.MULTILINE):
                    pairs.append({"in": pm.group(1), "out": pm.group(2)})
            elif kw == "COMPU_VTAB":
                for pm in re.finditer(r'^\s*([-\deE.+]+)\s+"([^"]*)"', tail, re.MULTILINE):
                    pairs.append({"in": pm.group(1), "out": pm.group(2)})
            else:
                for pm in re.finditer(r'^\s*([-\deE.+]+)\s+([-\deE.+]+)\s+"([^"]*)"', tail, re.MULTILINE):
                    pairs.append({"in_min": pm.group(1), "in_max": pm.group(2), "out": pm.group(3)})
            compu_tabs[name] = {
                "kind": kw,
                "name": name,
                "desc": desc,
                "conversion_type": conv_type,
                "declared_count": int(count_s),
                "entries": pairs,
            }

    record_layouts: Dict[str, dict] = {}
    for blk in _iter_a2l_blocks(txt, "RECORD_LAYOUT"):
        tokens = blk.split()
        if not tokens:
            continue
        name = tokens[0]
        fnc_m = re.search(r"\bFNC_VALUES\s+\d+\s+(\S+)\s+(\S+)", blk)
        ax_x_m = re.search(r"\bAXIS_PTS_X\s+\d+\s+(\S+)\s+(\S+)", blk)
        ax_y_m = re.search(r"\bAXIS_PTS_Y\s+\d+\s+(\S+)\s+(\S+)", blk)
        record_layouts[name] = {
            "name": name,
            "fnc_datatype": fnc_m.group(1) if fnc_m else None,
            "fnc_index_mode": fnc_m.group(2) if fnc_m else None,
            "axis_x_datatype": ax_x_m.group(1) if ax_x_m else None,
            "axis_y_datatype": ax_y_m.group(1) if ax_y_m else None,
            "raw_block": blk,
        }

    functions: Dict[str, dict] = {}
    char_to_functions: Dict[str, List[str]] = defaultdict(list)
    meas_to_functions: Dict[str, List[str]] = defaultdict(list)
    for blk in _iter_a2l_blocks(txt, "FUNCTION"):
        hm = re.match(r'^(\S+)\s+"([^"]*)"', blk)
        if not hm:
            continue
        fn_name, fn_desc = hm.groups()
        _, def_chars = _strip_subblocks(blk, "DEF_CHARACTERISTIC")
        _, ref_chars = _strip_subblocks(blk, "REF_CHARACTERISTIC")
        _, in_meas = _strip_subblocks(blk, "IN_MEASUREMENT")
        _, out_meas = _strip_subblocks(blk, "OUT_MEASUREMENT")
        _, loc_meas = _strip_subblocks(blk, "LOC_MEASUREMENT")
        _, sub_fns = _strip_subblocks(blk, "SUB_FUNCTION")

        def_list = [tok for sb in def_chars for tok in sb.split()]
        ref_list = [tok for sb in ref_chars for tok in sb.split()]
        meas_list = [tok for sb in (in_meas + out_meas + loc_meas) for tok in sb.split()]
        sub_list = [tok for sb in sub_fns for tok in sb.split()]
        for ch in def_list + ref_list:
            if fn_name not in char_to_functions[ch]:
                char_to_functions[ch].append(fn_name)
        for ms in meas_list:
            if fn_name not in meas_to_functions[ms]:
                meas_to_functions[ms].append(fn_name)
        functions[fn_name] = {
            "name": fn_name,
            "desc": fn_desc,
            "def_characteristics": def_list,
            "ref_characteristics": ref_list,
            "measurements": meas_list,
            "sub_functions": sub_list,
        }

    groups: Dict[str, dict] = {}
    char_to_groups: Dict[str, List[str]] = defaultdict(list)
    for blk in _iter_a2l_blocks(txt, "GROUP"):
        hm = re.match(r'^(\S+)\s+"([^"]*)"', blk)
        if not hm:
            continue
        g_name, g_desc = hm.groups()
        _, ref_chars = _strip_subblocks(blk, "REF_CHARACTERISTIC")
        _, ref_meas = _strip_subblocks(blk, "REF_MEASUREMENT")
        _, sub_grps = _strip_subblocks(blk, "SUB_GROUP")
        chars = [tok for sb in ref_chars for tok in sb.split()]
        for ch in chars:
            if g_name not in char_to_groups[ch]:
                char_to_groups[ch].append(g_name)
        groups[g_name] = {
            "name": g_name,
            "desc": g_desc,
            "ref_characteristics": chars,
            "ref_measurements": [tok for sb in ref_meas for tok in sb.split()],
            "sub_groups": [tok for sb in sub_grps for tok in sb.split()],
        }

    symbols: List[dict] = []
    # AXIS_PTS
    for idx, blk in enumerate(_iter_a2l_blocks(txt, "AXIS_PTS")):
        _, function_list_blocks = _strip_subblocks(blk, "FUNCTION_LIST")
        function_list_refs = [tok for sb in function_list_blocks for tok in sb.split()]
        hm = re.match(
            r'^(\S+)\s+"([^"]*)"\s+0x([0-9A-Fa-f]+)\s+(\S+)\s+(\S+)\s+([-\deE.+]+)\s+(\S+)\s+(\d+)\s+([-\deE.+]+)\s+([-\deE.+]+)',
            blk,
        )
        if hm:
            (
                name, desc, addr_hex, input_qty, deposit, max_diff,
                cm_name, max_pts_s, low_s, high_s,
            ) = hm.groups()
            addr = int(addr_hex, 16)
            max_pts = int(max_pts_s)
        else:
            hm2 = re.match(r'^(\S+)\s+"([^"]*)"', blk)
            am = re.search(r"\b0x([0-9A-Fa-f]+)\b", blk)
            if not (hm2 and am):
                continue
            name, desc = hm2.groups()
            addr = int(am.group(1), 16)
            input_qty = deposit = cm_name = low_s = high_s = None
            max_diff = None
            max_pts = None

        cm_info = compu_methods.get(cm_name or "", {})
        rec_info = record_layouts.get(deposit or "", {})
        symbols.append({
            "symbol_id": f"{source_id}:AXIS_PTS:{idx}:{name}",
            "record_kind": "AXIS_PTS",
            "char_type": "AXIS_PTS",
            "name": name,
            "desc": desc,
            "address": addr,
            "address_hex": _address_hex(addr),
            "address_space": "rom_ea",
            "input_quantity": input_qty,
            "record_layout": deposit,
            "datatype_hint": rec_info.get("axis_x_datatype") or rec_info.get("fnc_datatype"),
            "compu_method": cm_name,
            "unit": cm_info.get("unit", ""),
            "conversion_type": cm_info.get("conversion_type"),
            "conversion_direction": cm_info.get("conversion_direction"),
            "compu_method_raw_coeffs": cm_info.get("raw_coeffs"),
            "linear_formula": cm_info.get("linear_formula"),
            "linear_formula_direction": "INTERNAL_TO_PHYSICAL" if cm_info.get("linear_formula") else None,
            "linear_scale": cm_info.get("linear_scale"),
            "linear_offset": cm_info.get("linear_offset"),
            "rat_func_physical_to_internal_formula": cm_info.get("rat_func_physical_to_internal_formula"),
            "rat_func_physical_to_internal_scale": cm_info.get("rat_func_physical_to_internal_scale"),
            "rat_func_physical_to_internal_offset": cm_info.get("rat_func_physical_to_internal_offset"),
            "max_points": max_pts,
            "lower_limit": low_s,
            "upper_limit": high_s,
            "axes": [],
            "functions": sorted(char_to_functions.get(name, [])),
            "groups": sorted(char_to_groups.get(name, [])),
            "function_list": function_list_refs,
            "source_path": source_path,
            "source_sha256": src_sha,
            "evidence_class": "donor",
            "is_target_proof": False,
        })

    # CHARACTERISTIC (with nested AXIS_DESCR and FUNCTION_LIST)
    for idx, blk in enumerate(_iter_a2l_blocks(txt, "CHARACTERISTIC")):
        head_txt, ax_blocks = _strip_subblocks(blk, "AXIS_DESCR")
        _, function_list_blocks = _strip_subblocks(head_txt, "FUNCTION_LIST")
        function_list_refs = [tok for sb in function_list_blocks for tok in sb.split()]
        hm = re.match(
            r'^(\S+)\s+"([^"]*)"\s+(\S+)\s+0x([0-9A-Fa-f]+)\s+(\S+)\s+([-\deE.+]+)\s+(\S+)\s+([-\deE.+]+)\s+([-\deE.+]+)',
            head_txt,
        )
        if hm:
            name, desc, ch_type, addr_hex, deposit, max_diff, cm_name, low_s, high_s = hm.groups()
            addr = int(addr_hex, 16)
        else:
            hm2 = re.match(r'^(\S+)\s+"([^"]*)"', head_txt)
            am = re.search(r"\b0x([0-9A-Fa-f]+)\b", head_txt)
            if not (hm2 and am):
                continue
            name, desc = hm2.groups()
            ch_type = "UNKNOWN"
            addr = int(am.group(1), 16)
            deposit = None
            cm_match = re.search(r"\b(COMP_\S+|NO_COMPU_METHOD)\b", head_txt)
            cm_name = cm_match.group(1) if cm_match else None
            low_s = high_s = None

        num_m = re.search(r"\bNUMBER\s+(\d+)", head_txt)
        parsed_axes = []
        for ax_idx, ablk in enumerate(ax_blocks):
            am = re.match(r"^(\S+)\s+(\S+)\s+(\S+)\s+(\d+)\s+([-\deE.+]+)\s+([-\deE.+]+)", ablk)
            ax_ref_m = re.search(r"\bAXIS_PTS_REF\s+(\S+)", ablk)
            fix_m = re.search(r"\bFIX_AXIS_PAR\s+([-\d]+)\s+([-\d]+)\s+(\d+)", ablk)
            if am:
                ax_attr, ax_qty, ax_cm, ax_pts_s, ax_lo, ax_hi = am.groups()
                parsed_axes.append({
                    "axis_index": ax_idx,
                    "attribute": ax_attr,
                    "input_quantity": ax_qty,
                    "compu_method": ax_cm,
                    "unit": compu_methods.get(ax_cm, {}).get("unit", ""),
                    "conversion_type": compu_methods.get(ax_cm, {}).get("conversion_type"),
                    "conversion_direction": compu_methods.get(ax_cm, {}).get("conversion_direction"),
                    "compu_method_raw_coeffs": compu_methods.get(ax_cm, {}).get("raw_coeffs"),
                    "linear_formula": compu_methods.get(ax_cm, {}).get("linear_formula"),
                    "linear_formula_direction": "INTERNAL_TO_PHYSICAL" if compu_methods.get(ax_cm, {}).get("linear_formula") else None,
                    "linear_scale": compu_methods.get(ax_cm, {}).get("linear_scale"),
                    "linear_offset": compu_methods.get(ax_cm, {}).get("linear_offset"),
                    "rat_func_physical_to_internal_formula": compu_methods.get(ax_cm, {}).get("rat_func_physical_to_internal_formula"),
                    "rat_func_physical_to_internal_scale": compu_methods.get(ax_cm, {}).get("rat_func_physical_to_internal_scale"),
                    "rat_func_physical_to_internal_offset": compu_methods.get(ax_cm, {}).get("rat_func_physical_to_internal_offset"),
                    "max_points": int(ax_pts_s),
                    "lower_limit": ax_lo,
                    "upper_limit": ax_hi,
                    "axis_pts_ref": ax_ref_m.group(1) if ax_ref_m else None,
                    "fix_axis_par": [int(fix_m.group(1)), int(fix_m.group(2)), int(fix_m.group(3))] if fix_m else None,
                })

        cm_info = compu_methods.get(cm_name or "", {})
        rec_info = record_layouts.get(deposit or "", {})
        symbols.append({
            "symbol_id": f"{source_id}:CHARACTERISTIC:{idx}:{name}",
            "record_kind": "CHARACTERISTIC",
            "char_type": ch_type,
            "name": name,
            "desc": desc,
            "address": addr,
            "address_hex": _address_hex(addr),
            "address_space": "rom_ea",
            "record_layout": deposit,
            "datatype_hint": rec_info.get("fnc_datatype"),
            "compu_method": cm_name,
            "unit": cm_info.get("unit", ""),
            "conversion_type": cm_info.get("conversion_type"),
            "conversion_direction": cm_info.get("conversion_direction"),
            "compu_method_raw_coeffs": cm_info.get("raw_coeffs"),
            "linear_formula": cm_info.get("linear_formula"),
            "linear_formula_direction": "INTERNAL_TO_PHYSICAL" if cm_info.get("linear_formula") else None,
            "linear_scale": cm_info.get("linear_scale"),
            "linear_offset": cm_info.get("linear_offset"),
            "rat_func_physical_to_internal_formula": cm_info.get("rat_func_physical_to_internal_formula"),
            "rat_func_physical_to_internal_scale": cm_info.get("rat_func_physical_to_internal_scale"),
            "rat_func_physical_to_internal_offset": cm_info.get("rat_func_physical_to_internal_offset"),
            "compu_tab_ref": cm_info.get("compu_tab_ref"),
            "number": int(num_m.group(1)) if num_m else None,
            "lower_limit": low_s,
            "upper_limit": high_s,
            "axes": parsed_axes,
            "functions": sorted(char_to_functions.get(name, [])),
            "groups": sorted(char_to_groups.get(name, [])),
            "function_list": function_list_refs,
            "source_path": source_path,
            "source_sha256": src_sha,
            "evidence_class": "donor",
            "is_target_proof": False,
        })

    # MEASUREMENT
    for idx, blk in enumerate(_iter_a2l_blocks(txt, "MEASUREMENT")):
        hm = re.match(r'^(\S+)\s+"([^"]*)"\s+(\S+)\s+(\S+)', blk)
        if not hm:
            continue
        name, desc, dtype, cm_name = hm.groups()
        am = re.search(r"\bECU_ADDRESS\s+0x([0-9A-Fa-f]+)", blk)
        addr = int(am.group(1), 16) if am else None
        cm_info = compu_methods.get(cm_name, {})
        symbols.append({
            "symbol_id": f"{source_id}:MEASUREMENT:{idx}:{name}",
            "record_kind": "MEASUREMENT",
            "char_type": "MEASUREMENT",
            "name": name,
            "desc": desc,
            "address": addr,
            "address_hex": _address_hex(addr) if addr is not None else None,
            "address_space": "ram_ea",
            "record_layout": None,
            "datatype_hint": dtype,
            "compu_method": cm_name,
            "unit": cm_info.get("unit", ""),
            "conversion_type": cm_info.get("conversion_type"),
            "conversion_direction": cm_info.get("conversion_direction"),
            "compu_method_raw_coeffs": cm_info.get("raw_coeffs"),
            "linear_formula": cm_info.get("linear_formula"),
            "linear_formula_direction": "INTERNAL_TO_PHYSICAL" if cm_info.get("linear_formula") else None,
            "linear_scale": cm_info.get("linear_scale"),
            "linear_offset": cm_info.get("linear_offset"),
            "rat_func_physical_to_internal_formula": cm_info.get("rat_func_physical_to_internal_formula"),
            "rat_func_physical_to_internal_scale": cm_info.get("rat_func_physical_to_internal_scale"),
            "rat_func_physical_to_internal_offset": cm_info.get("rat_func_physical_to_internal_offset"),
            "axes": [],
            "functions": sorted(meas_to_functions.get(name, [])),
            "groups": [],
            "source_path": source_path,
            "source_sha256": src_sha,
            "evidence_class": "donor",
            "is_target_proof": False,
        })

    # Retain duplicates by mapping address_hex -> list of indices/names
    dup_by_addr: Dict[str, List[str]] = defaultdict(list)
    for s in symbols:
        if s["address_hex"]:
            dup_by_addr[s["address_hex"]].append(s["symbol_id"])

    return {
        "source_id": source_id,
        "source_path": source_path,
        "source_sha256": src_sha,
        "byte_order": byte_order,
        "processor_identity": processor_identity,
        "compu_methods": compu_methods,
        "compu_tabs": compu_tabs,
        "record_layouts": record_layouts,
        "functions": functions,
        "groups": groups,
        "symbols": symbols,
        "duplicate_addresses": {k: v for k, v in sorted(dup_by_addr.items()) if len(v) > 1},
    }


def parse_a2l_relational(path) -> dict:
    """Parse a plain path or an exact `zip!member` spec without Path separator loss."""
    raw, _ = read_container_bytes(path)
    return parse_a2l_bytes_relational(raw, source_path=str(path))


def load_wo70017_metadata_tsv(path: Path) -> List[dict]:
    """Load pre-parsed CONTROL/WO70017_DONOR_METADATA.tsv rows cleanly preserving duplicates."""
    p = Path(path)
    if not p.exists():
        return []
    rows: List[dict] = []
    with p.open("r", encoding="utf-8", errors="replace", newline="") as fh:
        for idx, row in enumerate(csv.DictReader(fh, delimiter="\t")):
            addr_s = (row.get("address") or "").strip()
            addr = None
            if addr_s.lower().startswith("0x"):
                try:
                    addr = int(addr_s, 16)
                except ValueError:
                    addr = None
            rows.append({
                "row_index": idx,
                "donor_rom": row.get("donor_rom", ""),
                "source_path": row.get("donor_a2l_or_xml", ""),
                "source_sha256": row.get("source_hash", ""),
                "name": row.get("object_name", ""),
                "record_kind": row.get("object_kind", ""),
                "address": addr,
                "address_hex": _address_hex(addr) if addr is not None else addr_s,
                "storage_type": row.get("storage_type", ""),
                "record_layout": row.get("record_layout", ""),
                "dimensions": row.get("dimensions", ""),
                "byte_extent": row.get("byte_extent", ""),
                "axis_1_ref": row.get("axis_1_ref", ""),
                "axis_1_type": row.get("axis_1_type", ""),
                "axis_1_conversion": row.get("axis_1_conversion", ""),
                "axis_1_units": row.get("axis_1_units", ""),
                "axis_2_ref": row.get("axis_2_ref", ""),
                "axis_2_type": row.get("axis_2_type", ""),
                "axis_2_conversion": row.get("axis_2_conversion", ""),
                "axis_2_units": row.get("axis_2_units", ""),
                "compu_method": row.get("value_conversion", ""),
                "unit": row.get("value_units", ""),
                "raw_formula": row.get("raw_formula", ""),
                "function_group": row.get("function_group", ""),
                "parse_status": row.get("parse_status", ""),
                "unresolved_fields": row.get("unresolved_fields", ""),
                "evidence_class": "donor",
                "is_target_proof": False,
            })
    return rows


# ---------------------------------------------------------------------------
# 2. RomRaider XML Corpus Indexer (.xml, directories, .zip archives)
# ---------------------------------------------------------------------------

def _parse_hex_int(val: Optional[str]) -> Optional[int]:
    if not val:
        return None
    s = val.strip()
    try:
        return int(s, 16) if s.lower().startswith("0x") else int(s, 16)
    except ValueError:
        return None


def _parse_int_opt(val: Optional[str]) -> Optional[int]:
    if not val:
        return None
    try:
        return int(val.strip())
    except ValueError:
        return None


def _try_parse_xml_tolerant(raw: bytes, archive_member: Optional[str]) -> Tuple[Optional[ET.Element], Optional[str]]:
    """Parse standard XML cleanly, with bounded fallback ONLY for known RomRaider template fragments."""
    try:
        return ET.parse(io.BytesIO(raw)).getroot(), None
    except ET.ParseError as exc:
        member_name = (archive_member or "").lower().rsplit("/", 1)[-1]
        is_template_frag = member_name in ("table_templates", "scalingdata.xml")
        if is_template_frag:
            txt = raw.decode("utf-8", errors="replace").lstrip("\ufeff \t\r\n")
            if txt.startswith("<roms>"):
                if "</roms>" not in txt:
                    txt = txt + "\n</roms>"
            else:
                txt = f"<roms>\n{txt}\n</roms>"
            try:
                return ET.fromstring(txt), None
            except ET.ParseError:
                pass
        return None, str(exc)


def parse_romraider_xml_bytes(raw: bytes, source_path: str, archive_member: Optional[str] = None) -> dict:
    """Parse one RomRaider XML document without flattening conflicts or failing hard on malformed XML."""
    src_sha = _sha256_bytes(raw)
    doc_id = f"xml:{Path(archive_member or source_path).name}#{src_sha[:12]}"
    root, err = _try_parse_xml_tolerant(raw, archive_member)
    if root is None:
        return {
            "doc_id": doc_id,
            "source_path": source_path,
            "archive_member": archive_member,
            "source_sha256": src_sha,
            "status": "parse_error",
            "error": err,
            "rom_base": "",
            "romid": {},
            "scalings": {},
            "tables": [],
        }

    romid: Dict[str, str] = {}
    rid_el = root.find(".//romid")
    if rid_el is not None:
        for ch in rid_el:
            if ch.text is not None:
                romid[ch.tag] = ch.text.strip()

    scalings: Dict[str, dict] = {}
    for tag_name in ("scaling", "scalingbase"):
        for sc in root.findall(f".//{tag_name}"):
            sname = sc.attrib.get("name")
            if sname and sname not in scalings:
                scalings[sname] = dict(sc.attrib)

    rom_el = root.find(".//rom") or root
    rom_base = (rom_el.attrib.get("base", "") if rom_el is not None else "").strip()
    tables: List[dict] = []
    # Index top-level / rom tables; avoid double counting nested X/Y/Static axis tables
    for t_idx, tbl in enumerate(rom_el.findall("./table")):
        sa = tbl.attrib.get("storageaddress")
        addr = _parse_hex_int(sa)
        tp = tbl.attrib.get("type", "")
        child_axes = []
        for ch in tbl.findall("./table"):
            asa = ch.attrib.get("storageaddress")
            ax_sx = _parse_int_opt(ch.attrib.get("sizex"))
            ax_sy = _parse_int_opt(ch.attrib.get("sizey"))
            child_axes.append({
                "name": ch.attrib.get("name", ""),
                "type": ch.attrib.get("type", ""),
                "storageaddress": _parse_hex_int(asa),
                "storageaddress_raw": asa,
                "storagetype": ch.attrib.get("storagetype", ""),
                "scaling": ch.attrib.get("scaling", ""),
                "sizex": ax_sx,
                "sizey": ax_sy,
                "static_values": [d.text.strip() for d in ch.findall("./data") if d.text is not None],
            })
        sc_name = tbl.attrib.get("scaling", "")
        sc_meta = scalings.get(sc_name, {})
        sx_opt = _parse_int_opt(tbl.attrib.get("sizex"))
        sy_opt = _parse_int_opt(tbl.attrib.get("sizey"))
        tables.append({
            "doc_id": doc_id,
            "table_index": t_idx,
            "name": tbl.attrib.get("name", ""),
            "category": tbl.attrib.get("category", ""),
            "type": tp,
            "storageaddress": addr,
            "storageaddress_raw": sa,
            "storageaddress_hex": _address_hex(addr) if addr is not None else None,
            "storagetype": tbl.attrib.get("storagetype", "") or sc_meta.get("storagetype", ""),
            "endian": tbl.attrib.get("endian", "") or sc_meta.get("endian", ""),
            "sizex": sx_opt if sx_opt is not None else 1,
            "sizey": sy_opt if sy_opt is not None else 1,
            "sizex_explicit": sx_opt is not None,
            "sizey_explicit": sy_opt is not None,
            "scaling": sc_name,
            "scaling_units": sc_meta.get("units", ""),
            "scaling_expression": sc_meta.get("expression", ""),
            "axes": child_axes,
            "ecuid": romid.get("ecuid", ""),
            "xmlid": romid.get("xmlid", ""),
            "source_path": source_path,
            "archive_member": archive_member,
            "source_sha256": src_sha,
            "evidence_class": "donor",
            "is_target_proof": False,
        })

    return {
        "doc_id": doc_id,
        "source_path": source_path,
        "archive_member": archive_member,
        "source_sha256": src_sha,
        "status": "ok",
        "error": None,
        "rom_base": rom_base,
        "romid": romid,
        "scalings": scalings,
        "tables": tables,
    }


def resolve_xml_inheritance(docs: List[dict]) -> dict:
    """
    Resolve RomRaider `<rom base="...">` inheritance across parsed XML documents
    (e.g., `base="A2L"`, `base="NISSAN_BASE"`, `base="CF48D"`) without mutating
    source identities or erasing multi-XML conflicts.
    Returns summary stats while updating resolved fields in-place on `docs`.
    """
    # Build candidate base lookup preferring docs from same source archive/dir and with tables/scalings
    by_id: Dict[str, List[dict]] = defaultdict(list)
    for d in docs:
        if d.get("status") != "ok":
            continue
        rid = d.get("romid", {})
        for key in (rid.get("xmlid"), rid.get("internalidstring")):
            if key and key.strip():
                by_id[key.strip().upper()].append(d)

    def _pick_parent(base_name: str, child_doc: dict) -> Optional[dict]:
        cands = by_id.get(base_name.strip().upper(), [])
        if not cands:
            return None
        # Prefer same source_path (same zip/dir), then template with most tables/scalings
        return max(
            cands,
            key=lambda p: (
                1 if p.get("source_path") == child_doc.get("source_path") else 0,
                1 if (p.get("tables") or p.get("scalings")) else 0,
                len(p.get("tables", [])),
                len(p.get("scalings", {})),
            ),
        )

    def _ancestors(doc: dict) -> List[dict]:
        chain: List[dict] = []
        seen = {doc.get("doc_id")}
        cur = doc
        for _ in range(8):
            b = (cur.get("rom_base") or "").strip()
            if not b:
                break
            par = _pick_parent(b, cur)
            if par is None or par.get("doc_id") in seen:
                break
            seen.add(par.get("doc_id"))
            chain.append(par)
            cur = par
        return chain  # nearest parent first

    # Pre-collect global scalingbase fallback from any ScalingData doc in same source_path
    global_scalings_by_src: Dict[str, Dict[str, dict]] = defaultdict(dict)
    for d in docs:
        if d.get("status") == "ok" and d.get("scalings"):
            for k, v in d["scalings"].items():
                global_scalings_by_src[d.get("source_path", "")].setdefault(k, v)

    docs_with_base = 0
    docs_resolved = 0
    unresolved_bases: Dict[str, int] = defaultdict(int)
    tables_enriched = 0

    for doc in docs:
        if doc.get("status") != "ok":
            continue
        base_name = (doc.get("rom_base") or "").strip()
        chain = _ancestors(doc)
        if base_name:
            docs_with_base += 1
            if chain:
                docs_resolved += 1
            else:
                unresolved_bases[base_name] += 1

        # Effective scalings: same-source global scalingbases < farthest ancestor < ... < nearest < doc
        eff_scalings: Dict[str, dict] = {}
        eff_scalings.update(global_scalings_by_src.get(doc.get("source_path", ""), {}))
        for anc in reversed(chain):
            eff_scalings.update(anc.get("scalings", {}))
        eff_scalings.update(doc.get("scalings", {}))

        # Build parent table lookup (nearest ancestor wins)
        parent_tbl_exact: Dict[str, dict] = {}
        parent_tbl_norm: Dict[str, dict] = {}
        for anc in reversed(chain):
            for pt in anc.get("tables", []):
                nm = pt.get("name", "")
                if nm:
                    parent_tbl_exact[nm] = pt
                    parent_tbl_norm[nm.strip().lower()] = pt

        doc["inherited_from"] = [a.get("romid", {}).get("xmlid") or a.get("doc_id") for a in chain]
        doc["base_resolved"] = bool(chain) if base_name else True

        for tbl in doc.get("tables", []):
            nm = tbl.get("name", "")
            pt = parent_tbl_exact.get(nm) or parent_tbl_norm.get(nm.strip().lower())
            if pt is not None:
                changed = False
                for fld in ("category", "type", "storagetype", "endian", "scaling"):
                    if not tbl.get(fld) and pt.get(fld):
                        tbl[fld] = pt[fld]
                        changed = True
                if not tbl.get("sizex_explicit") and pt.get("sizex", 1) > 1:
                    tbl["sizex"] = pt["sizex"]
                    changed = True
                if not tbl.get("sizey_explicit") and pt.get("sizey", 1) > 1:
                    tbl["sizey"] = pt["sizey"]
                    changed = True
                # Merge template child axes onto matching child axes (by type or index)
                pt_axes = pt.get("axes", [])
                if not tbl.get("axes") and pt_axes:
                    tbl["axes"] = [dict(a) for a in pt_axes]
                    changed = True
                elif tbl.get("axes") and pt_axes:
                    pt_by_type = {a.get("type", "").strip().lower(): a for a in pt_axes if a.get("type")}
                    for ax_i, ax in enumerate(tbl["axes"]):
                        pax = pt_by_type.get((ax.get("type") or "").strip().lower()) or (pt_axes[ax_i] if ax_i < len(pt_axes) else None)
                        if pax:
                            for af in ("name", "type", "storagetype", "scaling"):
                                if not ax.get(af) and pax.get(af):
                                    ax[af] = pax[af]
                            if ax.get("sizex") is None and pax.get("sizex") is not None:
                                ax["sizex"] = pax["sizex"]
                            if ax.get("sizey") is None and pax.get("sizey") is not None:
                                ax["sizey"] = pax["sizey"]
                            if not ax.get("static_values") and pax.get("static_values"):
                                ax["static_values"] = list(pax["static_values"])
                if changed:
                    tables_enriched += 1

            # Re-bind scaling metadata against merged scalings
            sc_name = tbl.get("scaling", "")
            sc_meta = eff_scalings.get(sc_name, {})
            if sc_meta:
                if not tbl.get("storagetype") and sc_meta.get("storagetype"):
                    tbl["storagetype"] = sc_meta["storagetype"]
                if not tbl.get("endian") and sc_meta.get("endian"):
                    tbl["endian"] = sc_meta["endian"]
                if not tbl.get("scaling_units") and sc_meta.get("units"):
                    tbl["scaling_units"] = sc_meta["units"]
                if not tbl.get("scaling_expression") and sc_meta.get("expression"):
                    tbl["scaling_expression"] = sc_meta["expression"]

    return {
        "docs_total": len(docs),
        "docs_with_base": docs_with_base,
        "docs_resolved": docs_resolved,
        "unresolved_bases": dict(sorted(unresolved_bases.items())),
        "tables_enriched": tables_enriched,
    }


def collect_xml_documents(inputs: List[Path], *, resolve_inheritance: bool = True) -> List[dict]:
    """Collect and parse RomRaider XMLs from .xml files, directories, and .zip archives."""
    docs: List[dict] = []
    for raw_p in sorted(inputs, key=lambda x: str(x)):
        p = Path(raw_p)
        if not p.exists():
            continue
        if p.is_dir():
            for child in sorted(p.rglob("*")):
                if child.is_file() and (
                    child.suffix.lower() == ".xml" or child.name.lower() == "table_templates"
                ):
                    docs.append(parse_romraider_xml_bytes(child.read_bytes(), source_path=str(child)))
        elif p.suffix.lower() == ".zip":
            with zipfile.ZipFile(p) as zf:
                members = sorted(
                    [
                        m for m in zf.infolist()
                        if not m.is_dir() and (
                            m.filename.lower().endswith(".xml")
                            or m.filename.lower().rsplit("/", 1)[-1] == "table_templates"
                        )
                    ],
                    key=lambda m: m.filename,
                )
                for m in members:
                    docs.append(parse_romraider_xml_bytes(zf.read(m.filename), source_path=str(p), archive_member=m.filename))
        else:
            docs.append(parse_romraider_xml_bytes(p.read_bytes(), source_path=str(p)))
    if resolve_inheritance and docs:
        resolve_xml_inheritance(docs)
    return docs


# ---------------------------------------------------------------------------
# 2a. Exact XML-document -> decoded-ROM identity binding and raw table payloads
# ---------------------------------------------------------------------------

def _rom_sig_value(rom_sig: dict, *names: str) -> Any:
    for name in names:
        if name in rom_sig:
            return rom_sig.get(name)
    return None


def bind_xml_documents_to_roms(xml_docs: List[dict], rom_sigs: List[dict]) -> dict:
    """
    Bind each parsed XML document to decoded ROM images using exact XML-to-ROM
    primary FID equality only:
      1. `romid/ecuid == fid` (`EXACT_XML_ECUID_EQUALS_DECODED_ROM_FID`)
      2. `romid/caseid == fid` (`EXACT_XML_CASEID_EQUALS_DECODED_ROM_FID`)
      3. `romid/hwid == fid` (`EXACT_XML_HWID_EQUALS_DECODED_ROM_FID`)

    In real Nissan RomRaider XMLs, `<ecuid>` commonly stores calibration/ECU code
    strings while internal firmware FIDs are stored in `<caseid>` or `<hwid>`.
    Every matching decoded image is preserved. No filename, prefix, model text,
    address overlap, master-ROM group, structural component or shape similarity
    is consulted.
    """
    by_fid: Dict[str, List[dict]] = defaultdict(list)
    by_fid_upper: Dict[str, List[dict]] = defaultdict(list)
    for rs in rom_sigs or []:
        fid = _rom_sig_value(rs, "fid")
        if fid is None:
            continue
        fid_s = str(fid).strip()
        if not fid_s:
            continue
        entry = {
            "rom_id": _rom_sig_value(rs, "rom_id"),
            "source_path": _rom_sig_value(rs, "source_path"),
            "container_sha256": _rom_sig_value(rs, "container_sha256"),
            "decoded_rom_sha256": _rom_sig_value(rs, "decoded_rom_sha256"),
            "fid": fid_s,
        }
        by_fid[fid_s].append(entry)
        by_fid_upper[fid_s.upper()].append(entry)

    counts = collections.Counter()
    basis_counts = collections.Counter()
    for doc in xml_docs or []:
        romid = doc.get("romid") or {}
        ecuid = str(romid.get("ecuid") or "").strip()
        caseid = str(romid.get("caseid") or "").strip()
        hwid = str(romid.get("hwid") or "").strip()

        def _lookup_exact(val: str) -> List[dict]:
            if not val:
                return []
            return by_fid.get(val) or by_fid_upper.get(val.upper(), [])

        candidates: List[dict] = []
        matched_fid = ""
        if ecuid and _lookup_exact(ecuid):
            candidates = _lookup_exact(ecuid)
            matched_fid = candidates[0]["fid"]
            status = "LINKED_EXACT_FID"
            basis = "EXACT_XML_ECUID_EQUALS_DECODED_ROM_FID"
            reason = ""
        elif caseid and _lookup_exact(caseid):
            candidates = _lookup_exact(caseid)
            matched_fid = candidates[0]["fid"]
            status = "LINKED_EXACT_FID"
            basis = "EXACT_XML_CASEID_EQUALS_DECODED_ROM_FID"
            reason = ""
        elif hwid and _lookup_exact(hwid):
            candidates = _lookup_exact(hwid)
            matched_fid = candidates[0]["fid"]
            status = "LINKED_EXACT_FID"
            basis = "EXACT_XML_HWID_EQUALS_DECODED_ROM_FID"
            reason = ""
        elif not (ecuid or caseid or hwid):
            status = "UNLINKED_XML_IDENTITY"
            basis = "ABSENT_XML_ECUID"
            reason = "XML romid/ecuid is absent or empty"
        else:
            status = "UNLINKED_XML_IDENTITY"
            basis = "NO_EXACT_DECODED_ROM_FID"
            reason = "No decoded ROM has an equal parsed primary FID"

        binding = {
            "status": status,
            "match_basis": basis,
            "xml_ecuid": ecuid,
            "xml_caseid": caseid,
            "xml_hwid": hwid,
            "linked_fid": matched_fid if candidates else "",
            "reason": reason,
            "candidate_count": len(candidates),
            "candidates": sorted(
                candidates,
                key=lambda c: (str(c.get("decoded_rom_sha256") or ""), str(c.get("source_path") or "")),
            ),
        }
        doc["xml_identity_binding"] = binding
        counts[status] += 1
        basis_counts[basis] += 1
        counts["candidate_images"] += len(candidates)
    return {
        "schema": "sh705x-xml-identity-binding-v1",
        "docs_total": len(xml_docs or []),
        "docs_linked_exact_fid": counts["LINKED_EXACT_FID"],
        "docs_unlinked_xml_identity": counts["UNLINKED_XML_IDENTITY"],
        "docs_by_match_basis": dict(sorted(basis_counts.items())),
        "linked_candidate_images": counts["candidate_images"],
        "decoded_roms_with_fid": sum(len(v) for v in by_fid.values()),
        "exact_fid_groups": len(by_fid),
    }


def _xml_byte_order(storage_type: str, endian: str) -> str:
    width = XML_STORAGE_SPECS.get(storage_type, ("", 0))[1]
    if width <= 1:
        return "byte"
    e = (endian or "").strip().lower()
    if e in ("big", "msb_first", ">"):
        return "big_endian"
    if e in ("little", "msb_last", "<"):
        return "little_endian"
    return "unknown"


def _default_decoded_rom_loader(path: Any) -> bytes:
    return load_any_rom(Path(path))


def extract_xml_table_payloads(
    xml_docs: List[dict],
    *,
    rom_loader=None,
    binding_summary: Optional[dict] = None,
) -> Tuple[List[dict], dict]:
    """
    Extract declared raw byte ranges from identity-linked XML documents.

    One record is emitted per top-level XML table per linked decoded ROM image.
    Duplicate declarations and multiple ROM versions sharing one FID therefore
    remain separate records. Non-extracted rows retain an explicit disposition
    and never carry a payload hash or match key.
    """
    loader = rom_loader or _default_decoded_rom_loader
    # `binding_summary` is accepted for call-site provenance; per-document
    # `xml_identity_binding` is authoritative and is never rewritten here.
    records: List[dict] = []
    dispositions = collections.Counter()
    link_statuses = collections.Counter()
    rom_cache: Dict[str, Optional[bytes]] = {}

    for doc in xml_docs or []:
        binding = doc.get("xml_identity_binding") or {
            "status": "UNLINKED_XML_IDENTITY",
            "match_basis": "MISSING_BINDING",
            "xml_ecuid": str((doc.get("romid") or {}).get("ecuid") or "").strip(),
            "linked_fid": "",
            "reason": "No identity binding was produced for this document",
            "candidate_count": 0,
            "candidates": [],
        }
        ecuid = str((doc.get("romid") or {}).get("ecuid") or "").strip()
        doc_identity = {
            "doc_id": doc.get("doc_id"),
            "source_path": doc.get("source_path"),
            "archive_member": doc.get("archive_member"),
            "source_sha256": doc.get("source_sha256"),
            "document_status": doc.get("status"),
            "rom_base": doc.get("rom_base", ""),
            "inherited_from": list(doc.get("inherited_from", [])),
            "xml_ecuid": ecuid,
            "xmlid": str((doc.get("romid") or {}).get("xmlid") or "").strip(),
            "identity_link_status": binding.get("status"),
            "identity_match_basis": binding.get("match_basis"),
            "linked_fid": binding.get("linked_fid", ""),
        }
        link_statuses[str(binding.get("status"))] += 1

        if doc.get("status") != "ok":
            dispositions["DOCUMENT_PARSE_ERROR"] += 1
            records.append({
                **doc_identity,
                "table_index": None,
                "table_name": "",
                "table_category": "",
                "table_type": "",
                "storageaddress_raw": "",
                "storageaddress": None,
                "storageaddress_hex": None,
                "storagetype_raw": "",
                "storagetype_normalized": "",
                "element_type": "",
                "element_width_bytes": None,
                "byte_order": "",
                "sizex": None,
                "sizey": None,
                "scaling": "",
                "scaling_units": "",
                "scaling_expression": "",
                "axis_storage_signature": "",
                "axis_details_json": "[]",
                "linked_rom_id": "",
                "linked_decoded_rom_sha256": "",
                "linked_container_sha256": "",
                "linked_source_path": "",
                "extraction_disposition": "DOCUMENT_PARSE_ERROR",
                "payload_sha256": "",
                "byte_length": None,
                "payload_match_key": "",
                "error": str(doc.get("error") or "XML document did not parse"),
                "payload_schema": XML_TABLE_PAYLOAD_SCHEMA,
                "architecture_scope": "SH705X_ONLY",
                "evidence_class": "donor",
                "is_target_proof": False,
            })
            continue

        for table in doc.get("tables", []):
            common = {
                **doc_identity,
                "table_index": table.get("table_index"),
                "table_name": table.get("name", ""),
                "table_category": table.get("category", ""),
                "table_type": table.get("type", ""),
                "storageaddress_raw": table.get("storageaddress_raw", ""),
                "storageaddress": table.get("storageaddress"),
                "storageaddress_hex": table.get("storageaddress_hex"),
                "storagetype_raw": str(table.get("storagetype", "") or "").strip(),
                "sizex": table.get("sizex"),
                "sizey": table.get("sizey"),
                "scaling": table.get("scaling", ""),
                "scaling_units": table.get("scaling_units", ""),
                "scaling_expression": table.get("scaling_expression", ""),
                "axis_storage_signature": ";".join(
                    str((axis or {}).get("storagetype", "") or "") for axis in table.get("axes", [])
                ),
                "axis_details_json": json.dumps(table.get("axes", []), sort_keys=True, ensure_ascii=False),
                "linked_rom_id": "",
                "linked_decoded_rom_sha256": "",
                "linked_container_sha256": "",
                "linked_source_path": "",
                "extraction_disposition": "",
                "payload_sha256": "",
                "byte_length": None,
                "payload_match_key": "",
                "error": "",
                "payload_schema": XML_TABLE_PAYLOAD_SCHEMA,
                "architecture_scope": "SH705X_ONLY",
                "evidence_class": "donor",
                "is_target_proof": False,
            }
            raw_st = common["storagetype_raw"]
            spec = XML_STORAGE_SPECS.get(raw_st.lower()) if raw_st else None
            common["storagetype_normalized"] = spec[0] if spec else ""
            common["element_type"] = spec[0] if spec else ""
            common["element_width_bytes"] = spec[1] if spec else None
            common["byte_order"] = _xml_byte_order(raw_st.lower() if spec else "", str(table.get("endian", "") or ""))

            if binding.get("status") != "LINKED_EXACT_FID":
                records.append({**common, "extraction_disposition": "UNLINKED_XML_IDENTITY",
                                "error": binding.get("reason", "")})
                dispositions["UNLINKED_XML_IDENTITY"] += 1
                continue

            sx = table.get("sizex")
            sy = table.get("sizey")
            addr = table.get("storageaddress")
            try:
                sx_i = int(sx)
                sy_i = int(sy)
            except (TypeError, ValueError):
                sx_i = sy_i = 0
            if addr is None or int(addr) < 0 or sx_i <= 0 or sy_i <= 0:
                records.append({**common, "extraction_disposition": "MISSING_GEOMETRY_OR_ADDRESS",
                                "error": "storage address and positive sizex/sizey are required"})
                dispositions["MISSING_GEOMETRY_OR_ADDRESS"] += 1
                continue
            if spec is None:
                records.append({**common, "extraction_disposition": "UNSUPPORTED_STORAGE_TYPE",
                                "error": "storagetype is absent or not an explicitly supported width"})
                dispositions["UNSUPPORTED_STORAGE_TYPE"] += 1
                continue

            width = spec[1]
            extent = sx_i * sy_i * width
            common["sizex"] = sx_i
            common["sizey"] = sy_i
            common["byte_length"] = extent

            for cand in binding.get("candidates", []):
                cand_record = {
                    **common,
                    "linked_rom_id": cand.get("rom_id", ""),
                    "linked_decoded_rom_sha256": cand.get("decoded_rom_sha256", ""),
                    "linked_container_sha256": cand.get("container_sha256", ""),
                    "linked_source_path": cand.get("source_path", ""),
                }
                cache_key = str(cand.get("source_path") or "")
                if cache_key not in rom_cache:
                    try:
                        rom_cache[cache_key] = loader(cache_key)
                    except Exception as exc:
                        rom_cache[cache_key] = None
                rom = rom_cache.get(cache_key)
                if rom is None:
                    cand_record["extraction_disposition"] = "LINKED_ROM_UNAVAILABLE"
                    cand_record["error"] = "Identity-linked decoded ROM could not be loaded"
                    dispositions["LINKED_ROM_UNAVAILABLE"] += 1
                    records.append(cand_record)
                    continue
                start = int(addr)
                if start + extent > len(rom):
                    cand_record["extraction_disposition"] = "OUT_OF_BOUNDS"
                    cand_record["error"] = f"range 0x{start:X}+{extent} exceeds decoded ROM length {len(rom)}"
                    cand_record["byte_length"] = None
                    dispositions["OUT_OF_BOUNDS"] += 1
                    records.append(cand_record)
                    continue
                blob = rom[start : start + extent]
                cand_record["payload_sha256"] = _sha256_bytes(blob)
                cand_record["payload_match_key"] = f"{cand_record['payload_sha256']}:{extent}"
                cand_record["extraction_disposition"] = "EXTRACTED"
                dispositions["EXTRACTED"] += 1
                records.append(cand_record)

    summary = {
        "schema": XML_TABLE_PAYLOAD_SCHEMA,
        "records_total": len(records),
        "link_status_counts": dict(sorted(link_statuses.items())),
        "extraction_disposition_counts": dict(sorted(dispositions.items())),
        "supported_storage_types": sorted(XML_STORAGE_SPECS),
    }
    return records, summary


# ---------------------------------------------------------------------------
# 2b. Cross-Architecture / EMS3110 Normalized Numeric Shape Index
# ---------------------------------------------------------------------------

_DTYPE_SPEC: Dict[str, Tuple[str, int]] = {
    "UBYTE": ("B", 1),
    "uint8": ("B", 1),
    "SBYTE": ("b", 1),
    "int8": ("b", 1),
    "UWORD": ("H", 2),
    "uint16": ("H", 2),
    "SWORD": ("h", 2),
    "int16": ("h", 2),
}


def compute_normalized_shape_signature(
    blob: bytes,
    *,
    datatype: str,
    endian: str,
    dim1: int,
    dim2: int,
) -> Optional[dict]:
    """
    Compute an architecture- and endianness-independent quantized shape key
    (16-bin min-max normalized profile) for non-trivial arrays (`len >= 4`, `distinct >= 3`).
    Never emits target-proof claims or raw byte-hash equality across CPU endians.
    """
    spec = _DTYPE_SPEC.get(datatype)
    if not spec:
        return None
    fmt_char, width = spec
    count = dim1 * dim2
    if count < 4 or len(blob) != count * width:
        return None
    prefix = "<" if endian.lower() in ("little", "msb_last", "<") else ">"
    vals = list(struct.unpack(f"{prefix}{count}{fmt_char}", blob))
    vmin, vmax = min(vals), max(vals)
    if vmax <= vmin or len(set(vals)) < 3:
        return None
    span = float(vmax - vmin)
    q16 = bytes(min(15, int(((v - vmin) * 15.0) / span + 0.5)) for v in vals)
    dims = sorted((dim1, dim2)) if dim2 > 1 else [dim1, 1]
    sig_sha = _sha256_bytes(q16)[:24]
    mono = "non_decreasing" if all(b >= a for a, b in zip(vals, vals[1:])) else (
        "non_increasing" if all(b <= a for a, b in zip(vals, vals[1:])) else "non_monotonic"
    )
    return {
        "shape_key": f"{dims[0]}x{dims[1]}:{sig_sha}",
        "dims": [dim1, dim2],
        "point_count": count,
        "min_raw": vmin,
        "max_raw": vmax,
        "distinct_values": len(set(vals)),
        "monotonic": mono,
        "quant16_sha256": sig_sha,
    }


def extract_ems3110_shape_bucket(
    a2l_record: dict,
    cal_bytes: bytes,
    *,
    cal_label: str,
    cal_source_path: str = "",
    cal_container_sha256: str = "",
    decoded_image_sha256: str = "",
    decoded_metadata: Optional[dict] = None,
    a2l_source_sha256: str = "",
    duplicate_source_refs: Optional[List[dict]] = None,
    base_addr: int = 0xA0000000,
) -> dict:
    """
    Extract normalized curve/map shape signatures from an EMS3110/TriCore A2L+CAL pair
    into an isolated `cross_arch_donor` bucket (`sh705x_compatible=False`, `is_target_proof=False`).
    Provenance fields are additive and keep every source representation distinguishable.
    """
    endian = "little" if a2l_record.get("byte_order") == "MSB_LAST" else "big"
    entries: List[dict] = []
    skipped = 0
    for sym in a2l_record.get("symbols", []):
        if sym.get("char_type") not in ("CURVE", "MAP"):
            continue
        dtype = sym.get("datatype_hint") or ""
        spec = _DTYPE_SPEC.get(dtype)
        axes = sym.get("axes") or []
        if not spec or not axes:
            skipped += 1
            continue
        dim1 = axes[0].get("max_points") or 0
        dim2 = axes[1].get("max_points") if len(axes) > 1 else 1
        if not dim1 or not dim2:
            skipped += 1
            continue
        addr = sym.get("address")
        if addr is None:
            skipped += 1
            continue
        off = addr - base_addr if addr >= base_addr else addr
        sz = dim1 * dim2 * spec[1]
        if off < 0 or off + sz > len(cal_bytes):
            skipped += 1
            continue
        blob = cal_bytes[off : off + sz]
        sig = compute_normalized_shape_signature(
            blob, datatype=dtype, endian=endian, dim1=dim1, dim2=dim2
        )
        if sig is None:
            skipped += 1
            continue
        entries.append({
            "source_id": a2l_record.get("source_id"),
            "cal_label": cal_label,
            "name": sym.get("name"),
            "desc": sym.get("desc", ""),
            "char_type": sym.get("char_type"),
            "address_hex": sym.get("address_hex"),
            "datatype": dtype,
            "endian": endian,
            "unit": sym.get("unit", ""),
            "linear_formula": sym.get("linear_formula"),
            "axes": [
                {"input_quantity": a.get("input_quantity"), "unit": a.get("unit"), "points": a.get("max_points")}
                for a in axes
            ],
            "shape_key": sig["shape_key"],
            "monotonic": sig["monotonic"],
            "min_raw": sig["min_raw"],
            "max_raw": sig["max_raw"],
            "evidence_class": "cross_arch_donor",
            "sh705x_compatible": False,
            "is_target_proof": False,
        })

    return {
        "schema": "cross-arch-ems3110-v1",
        "source_id": a2l_record.get("source_id"),
        "source_path": a2l_record.get("source_path"),
        "a2l_source_sha256": a2l_source_sha256,
        "cal_source_path": cal_source_path,
        "cal_label": cal_label,
        "cal_container_sha256": cal_container_sha256,
        "decoded_image_sha256": decoded_image_sha256,
        "decoded_metadata": decoded_metadata or {},
        "duplicate_source_refs": duplicate_source_refs or [],
        "byte_order": a2l_record.get("byte_order"),
        "extracted_count": len(entries),
        "skipped_count": skipped,
        "entries": entries,
        "evidence_class": "cross_arch_donor",
        "sh705x_compatible": False,
        "is_target_proof": False,
    }


# ---------------------------------------------------------------------------
# 3. Metadata-Bounded ROM Signature & Payload Indexing (Code-Twin Fast Path)
# ---------------------------------------------------------------------------

def index_rom_signature(
    rom_path: Path,
    *,
    a2l_source_sha256: Optional[str] = None,
    xml_doc_id: Optional[str] = None,
) -> dict:
    """
    Build a signature & payload hash entry for one donor/reference ROM image.
    Code-region boundary is derived from discovered `infer_layout(rom, helpers)` and
    `parse_nissan_metadata(rom)` — never a single hardcoded universal offset split.
    """
    p = Path(rom_path)
    container_raw, member_name = read_container_bytes(rom_path)
    rom = load_any_rom(p)
    meta = parse_nissan_metadata(rom)
    helpers = discover_helpers(rom)
    calls = extract_calls(rom, helpers)
    code_start, cal_lo, cal_hi = infer_layout(rom, helpers)

    active_end = len(rom)
    while active_end > 0x10000 and rom[active_end - 0x10000 : active_end] == b"\xff" * 0x10000:
        active_end -= 0x10000

    # Derive explicit code window from layout + bootblock state
    if active_end > code_start:
        code_region_hash = _sha256_bytes(rom[code_start:active_end])
        code_end = active_end
    else:
        code_region_hash = None
        code_end = code_start

    # Index non-trivial and trivial resolved table payloads
    payload_entries: List[dict] = []
    seen_tbls = set()
    for c in sorted(calls, key=lambda x: (x["call_pc"], x.get("table") or -1)):
        t = c.get("table")
        if t is None or t in seen_tbls:
            continue
        seen_tbls.add(t)
        w = {"uint8": 1, "int8": 1, "uint16": 2, "int16": 2}.get(c["elem_type"], 0)
        sz = c["dim1"] * c["dim2"] * w
        if w == 0 or sz <= 0 or t + sz > len(rom):
            continue
        blob = rom[t : t + sz]
        payload_entries.append({
            "address": t,
            "address_hex": _address_hex(t),
            "helper": c["helper"],
            "helper_kind": c["kind"],
            "element_type": c["elem_type"],
            "dim1": c["dim1"],
            "dim2": c["dim2"],
            "byte_length": sz,
            "payload_sha256": _sha256_bytes(blob),
            "distinct_byte_values": len(set(blob)),
        })

    return {
        "rom_id": f"rom:{member_name}#{_sha256_bytes(rom)[:12]}",
        "source_path": str(p),
        "container_sha256": _sha256_bytes(container_raw),
        "decoded_rom_sha256": _sha256_bytes(rom),
        "decoded_size_bytes": len(rom),
        "fid": meta.get("fid"),
        "fid_addr": meta.get("fid_addr"),
        "fid_cpu": meta.get("fid_cpu"),
        "loader": meta.get("loader"),
        "bootblock_ff": meta.get("bootblock_ff"),
        "layout": {
            "code_start": code_start,
            "code_end_exclusive": code_end,
            "cal_lo": cal_lo,
            "cal_hi": cal_hi,
            "boundary_method": "infer_layout_plus_active_end_and_nissan_meta",
        },
        "code_region_sha256": code_region_hash,
        "a2l_source_sha256": a2l_source_sha256,
        "xml_doc_id": xml_doc_id,
        "table_count": len(payload_entries),
        "table_payloads": payload_entries,
    }


# ---------------------------------------------------------------------------
# 4. Reference Index Assembly & Cross-Reference Matcher
# ---------------------------------------------------------------------------

def build_reference_index(
    *,
    a2l_paths: Optional[List[Path]] = None,
    xml_inputs: Optional[List[Path]] = None,
    rom_paths: Optional[List[Path]] = None,
    wo70017_tsv: Optional[Path] = None,
    ems3110_pairs: Optional[List[Tuple[Path, Optional[Path]]]] = None,
) -> dict:
    """Assemble a rebuildable, deterministic JSON reference database preserving conflicts."""
    a2l_records = [parse_a2l_relational(Path(p)) for p in sorted(a2l_paths or [], key=str) if container_spec_exists(p)]
    xml_docs = collect_xml_documents(list(xml_inputs or []), resolve_inheritance=True)
    rom_sigs = [index_rom_signature(Path(p)) for p in sorted(rom_paths or [], key=str) if container_spec_exists(p)]
    wo70017_rows = load_wo70017_metadata_tsv(Path(wo70017_tsv)) if wo70017_tsv else []

    # Cross-architecture EMS3110 / non-SH705x bucket (kept strictly separate from SH705x tables)
    cross_arch_buckets: List[dict] = []
    cross_arch_shape_idx: Dict[str, List[dict]] = defaultdict(list)
    seen_ems_states: Dict[tuple, dict] = {}
    for a2l_p, cal_p in (ems3110_pairs or []):
        a2l_spec = str(a2l_p)
        cal_spec = str(cal_p) if cal_p is not None else None
        if not container_spec_exists(a2l_spec):
            continue
        rec = parse_a2l_relational(a2l_spec)
        a2l_raw, _a2l_label = read_container_bytes(a2l_spec)
        a2l_sha = _sha256_bytes(a2l_raw)
        cal_container_sha = ""
        cal_label = None
        decoded_sha = ""
        decoded_meta: dict = {}
        cal_bytes = b""
        if cal_spec and container_spec_exists(cal_spec):
            cal_raw, cal_label = read_container_bytes(cal_spec)
            cal_container_sha = _sha256_bytes(cal_raw)
            cal_bytes, decoded_meta = load_ems3110_cal_bytes(cal_raw)
            decoded_sha = _sha256_bytes(cal_bytes)
        state_key = (a2l_sha, decoded_sha) if decoded_sha else ("a2l_only", a2l_sha, a2l_spec)
        provenance = {
            "a2l_source_path": a2l_spec,
            "a2l_source_sha256": a2l_sha,
            "cal_source_path": cal_spec or "",
            "cal_container_sha256": cal_container_sha,
            "decoded_image_sha256": decoded_sha,
            "decoded_format": decoded_meta.get("format", ""),
            "decoded_record_count": decoded_meta.get("record_count"),
        }
        if state_key in seen_ems_states:
            seen_ems_states[state_key]["duplicate_source_refs"].append(provenance)
            continue
        if decoded_sha:
            bucket = extract_ems3110_shape_bucket(
                rec,
                cal_bytes,
                cal_label=cal_label or "",
                cal_source_path=cal_spec or "",
                cal_container_sha256=cal_container_sha,
                decoded_image_sha256=decoded_sha,
                decoded_metadata=decoded_meta,
                a2l_source_sha256=a2l_sha,
            )
        else:
            bucket = {
                "schema": "cross-arch-ems3110-v1",
                "source_id": rec.get("source_id"),
                "source_path": rec.get("source_path"),
                "a2l_source_sha256": a2l_sha,
                "cal_source_path": "",
                "cal_label": None,
                "cal_container_sha256": "",
                "decoded_image_sha256": "",
                "decoded_metadata": {},
                "byte_order": rec.get("byte_order"),
                "extracted_count": 0,
                "skipped_count": len(rec.get("symbols", [])),
                "entries": [],
                "evidence_class": "cross_arch_donor",
                "sh705x_compatible": False,
                "is_target_proof": False,
            }
        bucket["source_provenance"] = provenance
        bucket["duplicate_source_refs"] = []
        seen_ems_states[state_key] = bucket
        cross_arch_buckets.append(bucket)
        for ent in bucket["entries"]:
            cross_arch_shape_idx[ent["shape_key"]].append(ent)

    # WO70049: exact identity binding + declared XML table byte extraction.
    # This uses only the parsed SH705x ROM signatures above; EMS3110 shape
    # buckets are deliberately not inputs to this layer.
    xml_binding_summary = bind_xml_documents_to_roms(xml_docs, rom_sigs)
    xml_payload_records, xml_payload_summary = extract_xml_table_payloads(
        xml_docs, binding_summary=xml_binding_summary
    )
    xml_payload_index: Dict[str, List[dict]] = defaultdict(list)
    xml_payload_by_ecuid: Dict[str, List[int]] = defaultdict(list)
    for record_index, record in enumerate(xml_payload_records):
        ecuid = str(record.get("xml_ecuid") or "")
        if ecuid:
            xml_payload_by_ecuid[ecuid].append(record_index)
        key = str(record.get("payload_match_key") or "")
        if not key:
            continue
        xml_payload_index[key].append({
            "record_index": record_index,
            "doc_id": record.get("doc_id"),
            "table_index": record.get("table_index"),
            "table_name": record.get("table_name"),
            "linked_fid": record.get("linked_fid"),
            "linked_decoded_rom_sha256": record.get("linked_decoded_rom_sha256"),
            "storageaddress_hex": record.get("storageaddress_hex"),
            "sizex": record.get("sizex"),
            "sizey": record.get("sizey"),
            "element_type": record.get("element_type"),
            "element_width_bytes": record.get("element_width_bytes"),
            "byte_order": record.get("byte_order"),
            "byte_length": record.get("byte_length"),
            "evidence_class": "donor",
            "is_target_proof": False,
        })

    # Fast lookup tables (stored as sorted multi-value lists so conflicts are preserved)
    xml_by_ecuid: Dict[str, List[str]] = defaultdict(list)
    xml_by_addr: Dict[str, List[dict]] = defaultdict(list)
    for doc in xml_docs:
        if doc["status"] != "ok":
            continue
        ecuid = doc["romid"].get("ecuid")
        if ecuid:
            xml_by_ecuid[ecuid].append(doc["doc_id"])
        for tbl in doc["tables"]:
            if tbl["storageaddress_hex"]:
                xml_by_addr[tbl["storageaddress_hex"]].append({
                    "doc_id": doc["doc_id"],
                    "ecuid": tbl["ecuid"],
                    "xmlid": tbl.get("xmlid", ""),
                    "name": tbl["name"],
                    "category": tbl.get("category", ""),
                    "type": tbl["type"],
                    "storagetype": tbl["storagetype"],
                    "endian": tbl.get("endian", ""),
                    "sizex": tbl["sizex"],
                    "sizey": tbl["sizey"],
                    "scaling": tbl["scaling"],
                    "scaling_units": tbl["scaling_units"],
                    "scaling_expression": tbl["scaling_expression"],
                    "inherited_from": doc.get("inherited_from", []),
                    "source_path": tbl["source_path"],
                    "archive_member": tbl["archive_member"],
                    "source_sha256": tbl["source_sha256"],
                })

    a2l_by_addr: Dict[str, List[dict]] = defaultdict(list)
    for a2l in a2l_records:
        for sym in a2l["symbols"]:
            if sym["address_hex"]:
                a2l_by_addr[sym["address_hex"]].append(sym)
    for row in wo70017_rows:
        if row["address_hex"]:
            a2l_by_addr[row["address_hex"]].append(row)

    payload_index: Dict[str, List[dict]] = defaultdict(list)
    code_hash_index: Dict[str, List[dict]] = defaultdict(list)
    for rs in rom_sigs:
        if rs["code_region_sha256"]:
            code_hash_index[rs["code_region_sha256"]].append({
                "rom_id": rs["rom_id"],
                "source_path": rs["source_path"],
                "decoded_rom_sha256": rs["decoded_rom_sha256"],
                "fid": rs["fid"],
                "code_start": rs["layout"]["code_start"],
                "code_end_exclusive": rs["layout"]["code_end_exclusive"],
            })
        for tp in rs["table_payloads"]:
            key = f"{tp['payload_sha256']}:{tp['byte_length']}"
            payload_index[key].append({
                "rom_id": rs["rom_id"],
                "source_path": rs["source_path"],
                "decoded_rom_sha256": rs["decoded_rom_sha256"],
                "address": tp["address"],
                "address_hex": tp["address_hex"],
                "helper_kind": tp["helper_kind"],
                "element_type": tp["element_type"],
                "dim1": tp["dim1"],
                "dim2": tp["dim2"],
                "byte_length": tp["byte_length"],
                "distinct_byte_values": tp["distinct_byte_values"],
            })

    return {
        "schema": SCHEMA_REF_INDEX_V1,
        "index_schema_version": INDEX_SCHEMA_VERSION,
        "parser_version": PARSER_VERSION,
        "output_schema_version": DATA_MODEL_VERSION,
        "sources": {
            "a2l_files": [
                {"source_id": a["source_id"], "path": a["source_path"], "sha256": a["source_sha256"], "symbol_count": len(a["symbols"])}
                for a in a2l_records
            ],
            "xml_documents": [
                {
                    "doc_id": d["doc_id"],
                    "path": d["source_path"],
                    "archive_member": d["archive_member"],
                    "sha256": d["source_sha256"],
                    "status": d["status"],
                    "rom_base": d.get("rom_base", ""),
                    "inherited_from": d.get("inherited_from", []),
                    "ecuid": d["romid"].get("ecuid", ""),
                    "xmlid": d["romid"].get("xmlid", ""),
                    "table_count": len(d["tables"]),
                    "identity_binding": d.get("xml_identity_binding", {}),
                }
                for d in xml_docs
            ],
            "donor_roms": [
                {
                    "rom_id": r["rom_id"],
                    "path": r["source_path"],
                    "container_sha256": r["container_sha256"],
                    "decoded_rom_sha256": r["decoded_rom_sha256"],
                    "fid": r["fid"],
                    "layout": r["layout"],
                    "code_region_sha256": r["code_region_sha256"],
                    "table_count": r["table_count"],
                }
                for r in rom_sigs
            ],
            "wo70017_tsv": {
                "path": str(wo70017_tsv) if wo70017_tsv else None,
                "sha256": _sha256_bytes(Path(wo70017_tsv).read_bytes()) if (wo70017_tsv and Path(wo70017_tsv).exists()) else None,
                "row_count": len(wo70017_rows),
            },
            "cross_arch_sources": [
                {
                    "source_id": b["source_id"],
                    "path": b["source_path"],
                    "a2l_source_sha256": b.get("a2l_source_sha256", ""),
                    "cal_source_path": b.get("cal_source_path", ""),
                    "cal_label": b["cal_label"],
                    "cal_container_sha256": b.get("cal_container_sha256", ""),
                    "decoded_image_sha256": b.get("decoded_image_sha256", ""),
                    "decoded_format": (b.get("decoded_metadata") or {}).get("format", ""),
                    "decoded_record_count": (b.get("decoded_metadata") or {}).get("record_count"),
                    "duplicate_source_refs": b.get("duplicate_source_refs", []),
                    "byte_order": b["byte_order"],
                    "extracted_count": b["extracted_count"],
                }
                for b in cross_arch_buckets
            ],
        },
        "a2l": a2l_records,
        "xml": xml_docs,
        "wo70017_rows": wo70017_rows,
        "xml_table_payload": {
            "schema": XML_TABLE_PAYLOAD_SCHEMA,
            "identity_binding": xml_binding_summary,
            "extraction": xml_payload_summary,
            "records": xml_payload_records,
        },
        "cross_arch_references": {
            "schema": "cross-arch-ems3110-v1",
            "sh705x_compatible": False,
            "is_target_proof": False,
            "buckets": cross_arch_buckets,
            "shape_index": dict(sorted(cross_arch_shape_idx.items())),
        },
        "lookups": {
            "xml_by_ecuid": {k: sorted(v) for k, v in sorted(xml_by_ecuid.items())},
            "xml_by_addr": dict(sorted(xml_by_addr.items())),
            "a2l_by_addr": dict(sorted(a2l_by_addr.items())),
            "payload_index": dict(sorted(payload_index.items())),
            "xml_payload_index": dict(sorted(xml_payload_index.items())),
            "xml_payload_by_ecuid": dict(sorted(xml_payload_by_ecuid.items())),
            "code_hash_index": dict(sorted(code_hash_index.items())),
            "cross_arch_shape_index": dict(sorted(cross_arch_shape_idx.items())),
        },
    }


def compact_reference_index(idx: Dict[str, Any]) -> Dict[str, Any]:
    """Return the publishable, size-bounded projection of a built reference index.

    The full in-memory index retains every parsed A2L object and every address
    lookup. Those structures are useful while building the family index but make
    the serialized JSON far larger than the repository's 100 MB file limit. The
    published projection keeps all provenance, XML documents, WO70017 rows,
    XML payload records, M4R cross-architecture references and the small lookups
    required by downstream consumers. The omitted large lookup maps are
    summarized by entry count so the omission is explicit and auditable.
    """
    lookups = idx.get("lookups", {}) or {}
    omitted_counts = {
        key: len(value)
        for key, value in sorted(lookups.items())
        if key not in {"code_hash_index", "cross_arch_shape_index"} and isinstance(value, (dict, list))
    }
    compact = {
        key: idx[key]
        for key in (
            "schema",
            "output_schema_version",
            "index_schema_version",
            "parser_version",
            "sources",
            "xml",
            "wo70017_rows",
            "xml_table_payload",
            "cross_arch_references",
        )
        if key in idx
    }
    compact["lookups"] = {
        key: value
        for key, value in sorted(lookups.items())
        if key in {"code_hash_index", "cross_arch_shape_index"}
    }
    compact["omitted_lookup_counts"] = omitted_counts
    compact["compact_projection"] = {
        "schema": "sh705x-ref-index-publishable-v1",
        "omitted_full_a2l_objects": True,
        "retained_downstream_lookups": sorted(compact["lookups"]),
        "note": "Full relational objects and large address lookup maps are build-time data; provenance and all payload records are retained.",
    }
    return compact


def _hydrate_compact_lookups(ref_index: dict) -> dict:
    """Reconstruct omitted address/payload lookup maps from retained compact_projection records."""
    lookups = dict(ref_index.get("lookups", {}))
    if not lookups.get("xml_by_addr") and ref_index.get("xml"):
        xml_by_addr: Dict[str, List[dict]] = defaultdict(list)
        for doc in ref_index.get("xml", []):
            if doc.get("status") != "ok":
                continue
            for tbl in doc.get("tables", []):
                addr_hex = tbl.get("storageaddress_hex")
                if addr_hex:
                    xml_by_addr[addr_hex].append({
                        "doc_id": doc["doc_id"],
                        "ecuid": tbl["ecuid"],
                        "xmlid": tbl.get("xmlid", ""),
                        "name": tbl["name"],
                        "category": tbl.get("category", ""),
                        "type": tbl["type"],
                        "storagetype": tbl["storagetype"],
                        "endian": tbl.get("endian", ""),
                        "sizex": tbl["sizex"],
                        "sizey": tbl["sizey"],
                        "scaling": tbl["scaling"],
                        "scaling_units": tbl["scaling_units"],
                        "scaling_expression": tbl["scaling_expression"],
                        "inherited_from": doc.get("inherited_from", []),
                        "source_path": tbl["source_path"],
                        "archive_member": tbl["archive_member"],
                        "source_sha256": tbl["source_sha256"],
                    })
        lookups["xml_by_addr"] = dict(xml_by_addr)

    if not lookups.get("a2l_by_addr") and (ref_index.get("wo70017_rows") or ref_index.get("a2l")):
        a2l_by_addr: Dict[str, List[dict]] = defaultdict(list)
        for a2l in ref_index.get("a2l", []):
            for sym in a2l.get("symbols", []):
                if sym.get("address_hex"):
                    a2l_by_addr[sym["address_hex"]].append(sym)
        for row in ref_index.get("wo70017_rows", []):
            if row.get("address_hex"):
                a2l_by_addr[row["address_hex"]].append(row)
        lookups["a2l_by_addr"] = dict(a2l_by_addr)

    if not lookups.get("payload_index"):
        records = ref_index.get("xml_table_payload", {}).get("records", [])
        if records:
            payload_idx: Dict[str, List[dict]] = defaultdict(list)
            for rec in records:
                key = rec.get("payload_match_key")
                if key:
                    payload_idx[key].append({
                        "rom_id": rec.get("linked_rom_id", rec.get("doc_id", "")),
                        "source_path": rec.get("linked_source_path", rec.get("source_path", "")),
                        "decoded_rom_sha256": rec.get("linked_decoded_rom_sha256", ""),
                        "address": rec.get("storageaddress"),
                        "address_hex": rec.get("storageaddress_hex", ""),
                        "helper_kind": rec.get("table_type", ""),
                        "element_type": rec.get("element_type", ""),
                        "dim1": rec.get("sizex"),
                        "dim2": rec.get("sizey"),
                        "table_name": rec.get("table_name", ""),
                        "xml_ecuid": rec.get("xml_ecuid", ""),
                    })
            lookups["payload_index"] = dict(payload_idx)

    return lookups


def match_target_against_index(
    target_catalogue: dict,
    ref_index: dict,
    *,
    target_rom: Optional[bytes] = None,
) -> dict:
    """
    Cross-reference a Milestone 2 `to_per_address_catalogue()` output against a built
    reference index. Keeps donor matches strictly typed and preserves all conflicts.
    """
    lookups = _hydrate_compact_lookups(ref_index)
    payload_idx = lookups.get("payload_index", {})
    xml_by_addr = lookups.get("xml_by_addr", {})
    a2l_by_addr = lookups.get("a2l_by_addr", {})
    code_hash_idx = lookups.get("code_hash_index", {})
    cross_shape_idx = lookups.get("cross_arch_shape_index", {})

    manifest = target_catalogue.get("manifest", {})
    layout = manifest.get("layout", {})
    target_ecuid = None
    code_twin_hits: List[dict] = []

    if target_rom is not None:
        meta = parse_nissan_metadata(target_rom)
        target_ecuid = meta.get("fid")
        c_start = layout.get("code_start")
        active_end = len(target_rom)
        while active_end > 0x10000 and target_rom[active_end - 0x10000 : active_end] == b"\xff" * 0x10000:
            active_end -= 0x10000
        if c_start is not None and active_end > c_start:
            c_sha = _sha256_bytes(target_rom[c_start:active_end])
            for hit in code_hash_idx.get(c_sha, []):
                code_twin_hits.append({
                    **hit,
                    "target_code_start": c_start,
                    "target_code_end_exclusive": active_end,
                    "match_basis": "exact_code_region_sha256",
                    "evidence_class": "donor",
                    "is_target_proof": False,
                })

    per_candidate_matches: Dict[str, dict] = {}
    for cand in target_catalogue.get("candidates", []):
        addr_hex = cand["base_hex"]
        xml_hits = [
            {**h, "match_basis": "xml_same_address", "evidence_class": "donor", "is_target_proof": False}
            for h in xml_by_addr.get(addr_hex, [])
        ]
        a2l_same_addr_hits = [
            {**s, "match_basis": "a2l_same_address_unverified", "evidence_class": "donor", "is_target_proof": False}
            for s in a2l_by_addr.get(addr_hex, [])
        ]

        payload_hits: List[dict] = []
        cross_arch_shape_hits: List[dict] = []
        seen_shape_keys = set()
        for gv in cand.get("geometry_variants", []):
            psha = gv.get("payload_sha256")
            blen = gv.get("byte_length")
            if psha and blen:
                for pmatch in payload_idx.get(f"{psha}:{blen}", []):
                    payload_hits.append({
                        **pmatch,
                        "nontrivial": (pmatch.get("distinct_byte_values") or 0) > 2,
                        "match_basis": "exact_payload_sha256_and_length",
                        "evidence_class": "donor",
                        "is_target_proof": False,
                    })
            if target_rom is not None and cross_shape_idx and blen:
                t_off = cand["base"]
                if 0 <= t_off and t_off + blen <= len(target_rom):
                    sig = compute_normalized_shape_signature(
                        target_rom[t_off : t_off + blen],
                        datatype=gv.get("element_type", ""),
                        endian="big",
                        dim1=gv.get("dim1") or 0,
                        dim2=gv.get("dim2") or 1,
                    )
                    if sig and sig["shape_key"] not in seen_shape_keys:
                        seen_shape_keys.add(sig["shape_key"])
                        for smatch in cross_shape_idx.get(sig["shape_key"], []):
                            cross_arch_shape_hits.append({
                                **smatch,
                                "match_basis": "normalized_quant16_shape",
                                "evidence_class": "cross_arch_donor",
                                "is_target_proof": False,
                            })

        # Explicitly surface any conflicting donor names / geometries rather than picking a winner
        conflicts: List[dict] = []
        distinct_xml_names = sorted({h["name"] for h in xml_hits if h.get("name")})
        if len(distinct_xml_names) > 1:
            conflicts.append({"kind": "xml_name_conflict", "values": distinct_xml_names})
        distinct_xml_dims = sorted({(h["sizex"], h["sizey"], h["storagetype"]) for h in xml_hits})
        if len(distinct_xml_dims) > 1:
            conflicts.append({"kind": "xml_geometry_conflict", "values": [list(x) for x in distinct_xml_dims]})
        distinct_a2l_names = sorted({h.get("name", "") for h in a2l_same_addr_hits if h.get("name")})
        if len(distinct_a2l_names) > 1:
            conflicts.append({"kind": "a2l_same_address_homonym_conflict", "values": distinct_a2l_names})

        per_candidate_matches[addr_hex] = {
            "candidate_id": cand["candidate_id"],
            "address": cand["base"],
            "address_hex": addr_hex,
            "xml_address_hits": xml_hits,
            "a2l_same_address_hits": a2l_same_addr_hits,
            "payload_hits": payload_hits,
            "cross_arch_shape_hits": cross_arch_shape_hits,
            "conflicts": conflicts,
        }

    return {
        "schema": "sh705x-crossref-match-v1",
        "output_schema_version": DATA_MODEL_VERSION,
        "target_rom_sha256": manifest.get("input", {}).get("decoded_rom_sha256"),
        "target_fid": target_ecuid,
        "code_twin_matches": code_twin_hits,
        "candidates": per_candidate_matches,
    }


# ---------------------------------------------------------------------------
# Standalone CLI
# ---------------------------------------------------------------------------

def parse_ems3110_pair_spec(raw_pair: str) -> Tuple[str, Optional[str]]:
    """Split an `A2L[:CAL]` CLI spec while preserving Windows `X:` drive prefixes on either path."""
    raw = str(raw_pair or "")
    search_start = 2 if len(raw) >= 2 and raw[0].isalpha() and raw[1] == ":" else 0
    sep = raw.find(":", search_start)
    if sep == -1:
        return raw, None
    a_s = raw[:sep]
    c_s = raw[sep + 1 :]
    return a_s, (c_s or None)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="SH705x Milestone 3 standalone relational reference indexer")
    sub = ap.add_subparsers(dest="cmd", required=True)

    pb = sub.add_parser("build", help="Build rebuildable JSON reference index atomically")
    pb.add_argument("--out", required=True, help="Output index JSON path")
    pb.add_argument("--compact", action="store_true", help="Write the size-bounded publishable projection (full data remains available to the caller)")
    pb.add_argument("--a2l", action="append", default=[], help="A2L donor file path (repeatable)")
    pb.add_argument("--xml", action="append", default=[], help="RomRaider XML file, directory, or .zip (repeatable)")
    pb.add_argument("--rom", action="append", default=[], help="Donor ROM file (.bin/.s19/.hex/.dat/.ols/.zip, repeatable)")
    pb.add_argument("--wo70017-tsv", help="Optional CONTROL/WO70017_DONOR_METADATA.tsv path")
    pb.add_argument(
        "--ems3110-pair",
        action="append",
        default=[],
        help="Optional A2L:CAL pair (colon-separated) for cross-architecture normalized shape bucket",
    )

    pq = sub.add_parser("query", help="Query a built reference index by --addr or --ecuid")
    pq.add_argument("--index", required=True, help="Built reference index JSON path")
    pq.add_argument("--addr", help="Hex address to query (e.g. 0x09000)")
    pq.add_argument("--ecuid", help="ECUID string to query")

    args = ap.parse_args(argv)
    if args.cmd == "build":
        ems_pairs: List[Tuple[str, Optional[str]]] = [
            parse_ems3110_pair_spec(raw_pair)
            for raw_pair in args.ems3110_pair
            if raw_pair
        ]
        idx = build_reference_index(
            a2l_paths=[Path(x) for x in args.a2l],
            xml_inputs=[Path(x) for x in args.xml],
            rom_paths=[Path(x) for x in args.rom],
            wo70017_tsv=Path(args.wo70017_tsv) if args.wo70017_tsv else None,
            ems3110_pairs=ems_pairs,
        )
        out_p = Path(args.out)
        atomic_write_json(out_p, compact_reference_index(idx) if args.compact else idx)
        print(
            f"Built ref index ({len(idx['sources']['a2l_files'])} A2L, "
            f"{len(idx['sources']['xml_documents'])} XMLs, "
            f"{len(idx['sources']['donor_roms'])} ROMs, "
            f"{len(idx['sources']['cross_arch_sources'])} cross-arch) -> {out_p}"
        )
        return 0

    idx_data = json.loads(Path(args.index).read_text(encoding="utf-8"))
    lookups = idx_data.get("lookups", {})
    result: Dict[str, Any] = {}
    if args.addr:
        norm = _address_hex(_parse_hex_int(args.addr))
        result["address_hex"] = norm
        result["xml_hits"] = lookups.get("xml_by_addr", {}).get(norm, [])
        result["a2l_hits"] = lookups.get("a2l_by_addr", {}).get(norm, [])
    if args.ecuid:
        result["ecuid"] = args.ecuid
        result["xml_doc_ids"] = lookups.get("xml_by_ecuid", {}).get(args.ecuid, [])
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
