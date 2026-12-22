#!/usr/bin/env python3
"""
Curated RomRaider XML Generator for EL19A (VERSA f501.bin, FID 8CMCKRN5, SH705822N).

Combines:
  - V23 staging preview (`out/v23_staging/wo90358_v2/EL19A_SH7058_tunable_v23.preview.xml`)
  - Vetted non-overlapping legacy definitions (`v17`, `1.3`, `best_guess`)
  - Direct target ROM cell-value inspection (`VERSA f501.bin`)
  - Verified Nissan symbol catalogs (V22/V23, V6/Juke A2L/DAMOS atlas & crosswalk, template matches)
  - 2026-12-22 vector-relationship, ignition-pattern, RPM-sanity, and whole-XML disposition reviews

Outputs cleanly into `out/el19a_romraider_curated/` (never modifying `CALIBRATIONS/` or the ROM).
Organizes every table into a strict two-top-level-branch hierarchy: `Main//...` and `Other//...`.
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import json
import re
import struct
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from romraider_xml_export import audit_romraider_xml, validate_romraider_xml  # noqa: E402

TARGET_ROM_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"

# Concise curated descriptions for key Nissan symbols resolved in V6 / Juke DAMOS + target evidence
NISSAN_SYMBOL_HINTS: Dict[str, str] = {
    "mADVPIAT": "Ignition timing intake-air temperature (IAT) compensation",
    "mATGTVO": "Target throttle opening area (ADNV) reference vector paired with mTTGTVO",
    "mDDPAPO": "Dashpot (QDSPT) accelerator-pedal opening threshold",
    "mDDSHPTD": "Dashpot (QDSPT) airflow reduction rate in Drive",
    "mDDSHPTN": "Dashpot (QDSPT) airflow reduction rate in Neutral",
    "mDSHCUT": "Dashpot prohibition coolant temperature threshold",
    "mHADFD": "A/F feedback / air-fuel learning diagnostic constant",
    "mMPAMBFAC": "Barometric pressure compensation factor (Q12, 4096 = 1.000)",
    "mQTBL": "MAF sensor / internal airflow conditioning table (64-pt UWORD lookup)",
    "mTA5N": "Mid-coolant-temperature timing/control compensation vs RPM",
    "mTAFMRCGH": "Air-fuel mixture / purge or enrichment high compensation",
    "mTAFSFTR": "Rear O2 / AF learning voltage correction curve",
    "mTAPTR1": "Pedal-demand / torque-conversion weighted surface (A/B & mirrors)",
    "mTBASPDL1": "Base pedal progressivity demand curve 1 (Normalized APS -> demand)",
    "mTBASPDL2": "Base pedal progressivity demand curve 2 (Normalized APS -> demand)",
    "mTBASV": "Map transition blend weight (Q0.16 unitless 0..1)",
    "mTDSHPTD": "Dashpot (QDSPT) basic airflow table vs RPM (Drive)",
    "mTDSHPTN": "Dashpot (QDSPT) basic airflow table vs RPM (Neutral)",
    "mTDWLNE": "Ignition coil dwell factor vs RPM",
    "mTDWLVB": "Ignition coil dwell compensation vs battery voltage",
    "mTEHOSMAP": "Exhaust / torque-model correction surface (constant 0x8000 in stock EL19A)",
    "mTENBRTH": "Engine-brake region accelerator ratio threshold curve",
    "mTFDMAX_S": "Maximum driving-force / torque-ratio limit curve",
    "mTFLTSP": "TWF transient wall-wetting change filter time constant",
    "mTHAOSC": "Catalyst O2 storage / adsorption rate vector (constant 0x8000)",
    "mTHOSNTP": "High-O2 / catalyst or barometric transition curve",
    "mTHOSRCV": "High-O2 / recovery curve",
    "mTHOSTF": "Host / catalyst transition flag curve",
    "mTHPAMB": "Atmospheric/ambient pressure compensation factor",
    "mTHROSC": "Catalyst O2 release rate vector (constant 0x8000)",
    "mTHSTF2": "Secondary transition flag / step curve",
    "mTINWFT": "TWF wall-wetting initial factor vs AN31 IAT query",
    "mTISCPAMB": "Idle speed control ambient pressure compensation",
    "mTISCTA": "Idle speed control intake-air temperature compensation",
    "mTKHTTW1": "High coolant temperature fuel enrichment compensation",
    "mTKTETX": "First-order IIR filter weight (Q0.16)",
    "mTMAXPTQ": "Maximum engine output torque curve candidate",
    "mTPAMBHK": "WOT volumetric efficiency barometric pressure correction",
    "mTPDNSLIM": "Maximum EVAP purge density / flow limit curve",
    "mTQH0LMT": "QH0 throttle flow potential upper limit (constant 0xFD50)",
    "mTRPAMB": "Atmospheric pressure reference lookup curve",
    "mTROUTE": "Target / operating route progression curve",
    "mTSENNRPM": "Vehicle-speed-indexed engine speed limiter threshold",
    "mTSQASL": "SQASL airflow/temp trim candidate curve",
    "mTSTNGTM": "Engine stall / cylinder-identification judgement threshold",
    "mTSTPTRN": "Operating branch gain curve (high/low transition)",
    "mTTALPHA": "Throttle / blend alpha weighting curve",
    "mTTAMBHK": "WOT volumetric efficiency intake-air temperature correction",
    "mTTFDMIN": "Minimum driving-force / torque-ratio limit curve",
    "mTTGADNV": "Low-flow throttle opening area per rev vector (reciprocal with mTTQH0ST)",
    "mTTGADNVH": "High-flow throttle opening area per rev vector (reciprocal with mTTQH0STH)",
    "mTTGADNV_S": "Mirror low-flow throttle opening area per rev vector (reciprocal with mTTQH0ST_S)",
    "mTTGADNVH_S": "Mirror high-flow throttle opening area per rev vector (reciprocal with mTTQH0SH_S)",
    "mTTGTVO": "Target throttle opening (Q(TVO)) vs opening area conversion",
    "mTTHVSR": "Sensor / operating trim ratio candidate vs implicit axis",
    "mTTMHOS": "HEGO/element heater or O2 monitor compensation curve",
    "mTTNKAS": "After-start idle/fuel speed correction vs engine rotations",
    "mTTQH0ST": "Low-flow target throttle flow potential (%) vector (0..98.4%)",
    "mTTQH0STH": "High-flow target throttle flow potential (%) vector (98.4..100%)",
    "mTTQH0ST_S": "Mirror low-flow target throttle flow potential (%) vector",
    "mTTQH0SH_S": "Mirror high-flow target throttle flow potential (%) vector",
    "mTTRQPIG": "Torque model / ignition torque ratio constant (0x7FFF)",
    "mTTRQRT_S": "Torque converter torque-ratio / multiplication curve",
    "mTTVBHOS": "HEGO heater / battery voltage compensation curve",
    "mTTVOULM": "Intake pulsation upper TVO limit vs RPM (primary)",
    "mTTVOULMS": "Intake pulsation upper TVO limit vs RPM (sub/redundant)",
    "mTTWN": "Coolant temperature sensor NTC normalization curve (0x0F406)",
    "mTTXNEL": "Fuel-cut prohibition engine speed threshold vs AN27 ECT",
}

# Preferred explicit symbols when donor/ATLAS offers multiple aliases or M4R description text
PREFERRED_SYMBOL_BY_ADDR: Dict[str, str] = {
    "0x0848a": "mDDSHPTD",
    "0x0848b": "mDDSHPTN",
    "0x08550": "mDSHCUT",
    "0x0924e": "mDDPAPO",
    "0x0d456": "mTAPTR1",
    "0x121c4": "mTAPTR1",
    "0x0d856": "mTEHOSMAP",
    "0x0de6e": "mADVPIAT",
    "0x0e424": "mTA5N",
    "0x0e4d4": "mTAFMRCGH",
    "0x0e678": "mTDSHPTD",
    "0x0e688": "mTDSHPTN",
    "0x0e700": "mTDWLNE",
    "0x0e708": "mTDWLVB",
    "0x0e7d0": "mTFLTSP",
    "0x0e7e0": "mTFPON",
    "0x0e904": "mTHOSNTP",
    "0x0e914": "mTHOSRCV",
    "0x0e924": "mTHOSTF",
    "0x0e934": "mTHPAMB",
    "0x0e954": "mTHSTF2",
    "0x0e9bc": "mTINWFT",
    "0x0e9c4": "mTISCPAMB",
    "0x0e9ec": "mTISCTA",
    "0x0ea90": "mTKHTTW1",
    "0x0ee96": "mTPAMBHK",
    "0x0eede": "mTPDNSLIM",
    "0x0f062": "mTRPAMB",
    "0x0f0b2": "mTSENNRPM",
    "0x0f0de": "mTSQASL",
    "0x0f10e": "mTSTNGTM",
    "0x0f12e": "mTTAMBHK",
    "0x0f256": "mTTHVSR",
    "0x0f2a6": "mTTMHOS",
    "0x0f2b2": "mTTNKAS",
    "0x0f39e": "mTTVBHOS",
    "0x0f3d6": "mTTVOULM",
    "0x0f3de": "mTTVOULMS",
    "0x0f406": "mTTWN",
    "0x0f426": "mTTXNEL",
    "0x0f712": "mATGTVO",
    "0x128fe": "mATGTVO",
    "0x0f952": "mHADFD",
    "0x0fee0": "mQTBL",
    "0x1008e": "mTAFSFTR",
    "0x10206": "mTBASPDL1",
    "0x10cc2": "mTBASPDL1",
    "0x12a4e": "mTBASPDL1",
    "0x12d18": "mTBASPDL1",
    "0x10226": "mTBASPDL2",
    "0x10ce2": "mTBASPDL2",
    "0x12a6e": "mTBASPDL2_S",
    "0x12d38": "mTBASPDL2_S",
    "0x10286": "mTBASV",
    "0x104ec": "mTENBRTH",
    "0x12b0e": "mTENBRTH",
    "0x1074c": "mTHAOSC",
    "0x1075c": "mTHROSC",
    "0x108b4": "mTKTETX",
    "0x10954": "mTMAXPTQ",
    "0x10ac4": "mTQH0LMT",
    "0x10be8": "mTROUTE",
    "0x10d12": "mTSTPTRN",
    "0x10d1a": "mTSTPTRN",
    "0x10d6a": "mTTALPHA",
    "0x10d7a": "mMPAMBFAC",
    "0x10eaa": "mTFDMAX_S",
    "0x10eca": "mTTFDMIN",
    "0x12b5e": "mTTFDMIN",
    "0x10eea": "mTTGADNV",
    "0x10f2a": "mTTGADNVH",
    "0x10f8a": "mTTGTVO",
    "0x12d58": "mTTGTVO",
    "0x1100a": "mTTQH0ST",
    "0x1104a": "mTTQH0STH",
    "0x1108a": "mTTRQPIG",
    "0x1109a": "mTTRQRT_S",
    "0x12d98": "mTTRQRT_S",
    "0x12b9e": "mTTGADNVH_S",
    "0x12bde": "mTTGADNV_S",
    "0x12c7e": "mTTQH0SH_S",
    "0x12cbe": "mTTQH0ST_S",
    "0x0c0d6": "mMRDRTQSP",
}

SCALINGS: Dict[str, Dict[str, str]] = {
    "Raw_UBYTE": {
        "name": "Raw_UBYTE", "units": "raw", "expression": "x", "to_byte": "x",
        "format": "0", "fineincrement": "1", "coarseincrement": "5",
        "storagetype": "uint8", "endian": "big",
    },
    "Raw_SBYTE": {
        "name": "Raw_SBYTE", "units": "raw signed", "expression": "x", "to_byte": "x",
        "format": "0", "fineincrement": "1", "coarseincrement": "5",
        "storagetype": "int8", "endian": "big",
    },
    "Raw_UWORD": {
        "name": "Raw_UWORD", "units": "raw", "expression": "x", "to_byte": "x",
        "format": "0", "fineincrement": "1", "coarseincrement": "10",
        "storagetype": "uint16", "endian": "big",
    },
    "Raw_SWORD": {
        "name": "Raw_SWORD", "units": "raw signed", "expression": "x", "to_byte": "x",
        "format": "0", "fineincrement": "1", "coarseincrement": "10",
        "storagetype": "int16", "endian": "big",
    },
    "P_UWORD_SignedOffsetBinary": {
        "name": "P_UWORD_SignedOffsetBinary", "units": "raw offset (x-32768)", "expression": "x-32768", "to_byte": "x+32768",
        "format": "0", "fineincrement": "1", "coarseincrement": "16",
        "storagetype": "uint16", "endian": "big",
    },
    "P_ThrottleFlowPotential_Percent_x0p001525879": {
        "name": "P_ThrottleFlowPotential_Percent_x0p001525879", "units": "% [P]",
        "expression": "x*0.001525879", "to_byte": "x/0.001525879",
        "format": "0.00", "fineincrement": "0.1", "coarseincrement": "1",
        "storagetype": "uint16", "endian": "big",
    },
    "P_ThrottleFlowPerRev_x3p90625e_11": {
        "name": "P_ThrottleFlowPerRev_x3p90625e_11", "units": "cm2/rev [P]",
        "expression": "x*3.90625e-11", "to_byte": "x/3.90625e-11",
        "format": "0.000000", "fineincrement": "0.00001", "coarseincrement": "0.0001",
        "storagetype": "uint16", "endian": "big",
    },
    "P_ThrottleFlowPerRevHigh_x6p25e_10": {
        "name": "P_ThrottleFlowPerRevHigh_x6p25e_10", "units": "cm2/rev [P]",
        "expression": "x*6.25e-10", "to_byte": "x/6.25e-10",
        "format": "0.00000", "fineincrement": "0.0001", "coarseincrement": "0.001",
        "storagetype": "uint16", "endian": "big",
    },
    "Axis_RPM_x50": {
        "name": "Axis_RPM_x50", "units": "RPM", "expression": "x*50", "to_byte": "x/50",
        "format": "0", "fineincrement": "50", "coarseincrement": "200",
        "storagetype": "uint8", "endian": "big",
    },
    "Axis_APS_Internal_Count": {
        "name": "Axis_APS_Internal_Count", "units": "APS counts", "expression": "x", "to_byte": "x",
        "format": "0", "fineincrement": "8", "coarseincrement": "56",
        "storagetype": "uint16", "endian": "big",
    },
    "Axis_RPM_x0p1953125_P": {
        "name": "Axis_RPM_x0p1953125_P", "units": "RPM [P]", "expression": "x*0.1953125", "to_byte": "x/0.1953125",
        "format": "0", "fineincrement": "50", "coarseincrement": "200",
        "storagetype": "uint16", "endian": "big",
    },
    "Axis_Load_x0p0078125_P": {
        "name": "Axis_Load_x0p0078125_P", "units": "load [P]", "expression": "x*0.0078125", "to_byte": "x/0.0078125",
        "format": "0.00", "fineincrement": "0.05", "coarseincrement": "0.25",
        "storagetype": "uint16", "endian": "big",
    },
    "Torque_Nm_x0p1_P": {
        "name": "Torque_Nm_x0p1_P", "units": "Nm [P]", "expression": "x*0.1", "to_byte": "x/0.1",
        "format": "0.0", "fineincrement": "0.5", "coarseincrement": "5",
        "storagetype": "uint16", "endian": "big",
    },
    "Axis_RPM_x12p5": {
        "name": "Axis_RPM_x12p5", "units": "RPM", "expression": "x*12.5", "to_byte": "x/12.5",
        "format": "0", "fineincrement": "12.5", "coarseincrement": "100",
        "storagetype": "uint16", "endian": "big",
    },
}


def norm_addr(a: Optional[str]) -> Optional[str]:
    if not a:
        return None
    s = str(a).strip().lower()
    if not s:
        return None
    if s.startswith("0x"):
        s = s[2:]
    try:
        return f"0x{int(s, 16):05x}"
    except ValueError:
        return None


def decode_rom_values(rom: bytes, addr_hex: str, stype: str, count: int) -> List[int]:
    off = int(addr_hex, 16)
    fmt_map = {"uint8": f">{count}B", "int8": f">{count}b", "uint16": f">{count}H", "int16": f">{count}h"}
    fmt = fmt_map.get(stype)
    if not fmt:
        return []
    sz = struct.calcsize(fmt)
    if off < 0 or off + sz > len(rom):
        return []
    return list(struct.unpack_from(fmt, rom, off))


def inspect_cell_pattern(vals: List[int], tp: str, stype: str, sx: int, sy: int) -> dict:
    if not vals:
        return {"is_const": False, "is_sentinel_fffe": False, "summary": "UNDECODABLE", "unique": 0, "count": 0, "min": None, "max": None}
    n = len(vals)
    uniq = len(set(vals))
    mn, mx = min(vals), max(vals)
    is_const = uniq <= 1
    is_sentinel_fffe = stype == "uint16" and mn == 0xFFFE and mx == 0xFFFE

    if n == 1:
        summary = f"Scalar {stype}={mn} (0x{mn & 0xFFFF:X})"
    elif is_const:
        summary = f"CONST {stype}[{n}] all={mn} (0x{mn & 0xFFFF:X})"
    else:
        inc = all(b >= a for a, b in zip(vals, vals[1:]))
        dec = all(b <= a for a, b in zip(vals, vals[1:]))
        if tp == "3D":
            shape_desc = f"{sx}x{sy} {stype}"
            row_means = []
            for r in range(sy):
                row = vals[r * sx:(r + 1) * sx]
                row_means.append(sum(row) / float(len(row)))
            r_inc = all(b >= a for a, b in zip(row_means, row_means[1:]))
            r_dec = all(b <= a for a, b in zip(row_means, row_means[1:]))
            trend = "rows_inc" if r_inc else ("rows_dec" if r_dec else "non-mono-surface")
            bit7_cnt = sum(1 for v in vals if stype == "uint8" and (v & 0x80))
            b7 = f", bit7_set={bit7_cnt}/{n}" if (bit7_cnt and mn >= 0) else ""
            summary = f"{shape_desc} u={uniq}/{n} range=[{mn}..{mx}] ({trend}{b7})"
        else:
            trend = "monotonic_inc" if inc else ("monotonic_dec" if dec else "non-monotonic")
            head = ",".join(str(x) for x in vals[:4])
            tail = ",".join(str(x) for x in vals[-2:]) if n > 4 else ""
            preview = f"{head}..{tail}" if tail else head
            summary = f"{n}pt {stype} u={uniq}/{n} range=[{mn}..{mx}] {trend} [{preview}]"

    return {
        "is_const": is_const,
        "is_trivial_two": uniq <= 2 and n >= 8 and set(vals).issubset({0, 128, 255, 32768, 65535}),
        "is_sentinel_fffe": is_sentinel_fffe,
        "unique": uniq,
        "count": n,
        "min": mn,
        "max": mx,
        "summary": summary,
    }


def make_scaling_el(parent: ET.Element, sc: Dict[str, str]) -> ET.Element:
    for old in list(parent.findall("./scaling")):
        parent.remove(old)
    attrib = {k: str(v) for k, v in sc.items()}
    el = ET.Element("scaling", attrib)
    parent.insert(0, el)
    parent.set("scaling", sc["name"])
    return el


def set_description(tbl: ET.Element, text: str) -> None:
    if "description" in tbl.attrib:
        del tbl.attrib["description"]
    desc = tbl.find("./description")
    if desc is None:
        desc = ET.SubElement(tbl, "description")
    desc.text = text.strip()


def ensure_static_data(axis_el: ET.Element, length: int) -> None:
    data_els = axis_el.findall("./data")
    if len(data_els) == length:
        return
    for d in data_els:
        axis_el.remove(d)
    # Use clean 0..length-1 index grid when missing
    for idx in range(length):
        d = ET.SubElement(axis_el, "data")
        d.text = str(idx)


def classify_table(sa: str, tbl: ET.Element, pat: dict, source_origin: str) -> Tuple[str, str]:
    """Return (top_branch, category_path) strictly rooted under Main// or Other//."""
    orig_cat = (tbl.get("category") or "").strip()
    orig_nm = (tbl.get("name") or "").strip()
    tp = tbl.get("type", "1D")

    # 1. Legacy non-V23 definitions -> Other//Legacy Preserved Candidates
    if source_origin != "v23":
        if tp == "3D":
            return "Other", "Other//Legacy Preserved Candidates (v17 & Best-Guess)//3D Surfaces"
        return "Other", "Other//Legacy Preserved Candidates (v17 & Best-Guess)//2D Curves"

    # 2. Explicit constant / sentinel / verified non-tunable -> Other
    if pat["is_sentinel_fffe"] or sa in ("0x0ff60", "0x10c28"):
        return "Other", "Other//Static, Near-Constant & Step Data (Tunability Unproven)//Verified Non-Tunable & Sentinels"
    if pat["is_const"] and tp in ("2D", "3D"):
        return "Other", "Other//Static, Near-Constant & Step Data (Tunability Unproven)//Constant & Binary-Step Blobs"
    if "System//Static or Constant" in orig_cat or "System//Verified Non-Tunable" in orig_cat:
        return "Other", "Other//Static, Near-Constant & Step Data (Tunability Unproven)//Constant & Binary-Step Blobs"

    # 3. Targeted overrides fixed from 2026-12-22 reviews
    # QH0 & TVO reciprocal vectors + mirrors -> Main//Electronic Throttle Control
    if sa in (
        "0x10eea", "0x1100a", "0x10f2a", "0x1104a",
        "0x12bde", "0x12cbe", "0x12b9e", "0x12c7e",
        "0x0f712", "0x10f8a", "0x128fe", "0x12d58",
    ):
        return "Main", "Main//Electronic Throttle Control//Throttle Flow (QH0) & TVO Conversion"

    # Pedal Progressivity (mTBASPDL1/2 + mirrors, incl. EL13A-diff mTBASPDL1 curves)
    if sa in ("0x10206", "0x10cc2", "0x12a4e", "0x12d18", "0x10226", "0x10ce2", "0x12a6e", "0x12d38", "0x10246", "0x12a8e", "0x12b3e"):
        return "Main", "Main//Electronic Throttle Control//Pedal Progressivity & Ratio"

    # MAF Load Query conditioning sibling 0x10AA4 + 0x10A84 + 0x0FEE0
    if sa in ("0x10a84", "0x10aa4", "0x0fee0"):
        return "Main", "Main//Airflow & MAF//Conditioning & Filtering"

    # 0x0C0D6 16x16 Torque Model / Monitor surface -> Main//Torque & Corrections
    if sa == "0x0c0d6":
        return "Main", "Main//Torque & Corrections//Active 3D & 2D Correction Surfaces"

    # 0x0AB62 / 0x0AB72 ETC Diagnostic Threshold Maps -> Other//Diagnostics & Internal Monitors
    if sa in ("0x0ab62", "0x0ab72"):
        return "Other", "Other//Diagnostics & Internal Monitors//ETC Diagnostic Maps"

    # Internal ETC gate/integrator latch scalars -> Other//Diagnostics & Internal Monitors
    if sa in ("0x08231", "0x082e0", "0x082e1", "0x08808", "0x08809"):
        return "Other", "Other//Diagnostics & Internal Monitors//Internal Gates & Control Limits"

    # 4. M4R hypotheses & Diagnostics & Unknown -> Other
    if "M4R Donor" in orig_cat or "[M4R-HYP" in orig_nm:
        return "Other", "Other//M4R Donor Hypotheses (Non-Target-Proof)//Cross-Arch Candidates"

    if orig_cat.startswith("Diagnostics//") or orig_cat.startswith("Control Strategy//") or sa == "0x08811":
        if "Saturation" in orig_cat or "Filtering" in orig_cat or "Weighted" in orig_cat or "Timer" in orig_cat:
            return "Other", "Other//Diagnostics & Internal Monitors//Internal Gates & Control Limits"
        return "Other", "Other//Diagnostics & Internal Monitors//Thresholds, Counters & Monitors"

    if orig_cat == "Unknown" or "Unresolved" in orig_cat or "Sister-ROM" in orig_cat:
        if tp == "1D":
            return "Other", "Other//Unknown-Use & Unconfirmed Candidates//1D Scalars"
        if tp == "3D":
            return "Other", "Other//Unknown-Use & Unconfirmed Candidates//3D Surfaces"
        return "Other", "Other//Unknown-Use & Unconfirmed Candidates//2D Curves"

    # 5. Established Main Calibration Tree (all 3D, 2D & commonly-tuned 1D items)
    if orig_cat.startswith("Ignition Timing"):
        if "Knock Control" in orig_cat:
            return "Main", "Main//Knock Control//Slice Maps"
        if "Ignition Degrees Candidate" in orig_cat:
            return "Main", "Main//Ignition Timing//Base & Blend Maps"
        return "Main", "Main//Ignition Timing//Advance, Output Limits & IAT Comp"

    if orig_cat.startswith("Fuel Delivery"):
        if "Main" in orig_cat:
            return "Main", "Main//Fuel Delivery//Main & Enrichment"
        if "Transient" in orig_cat:
            return "Main", "Main//Fuel Delivery//Transient & Wall-Wetting"
        return "Main", "Main//Fuel Delivery//Pulsewidth Shaping & Injector Cut"

    if orig_cat.startswith("Airflow"):
        if "Main" in orig_cat or "MAF" in orig_cat:
            return "Main", "Main//Airflow & MAF//Conditioning & Filtering"
        return "Main", "Main//Airflow & MAF//IAT, Pressure & Corrections"

    if orig_cat.startswith("Electronic Throttle Control"):
        if "Dashpot" in orig_cat:
            return "Main", "Main//Electronic Throttle Control//Dashpot"
        if "Pedal Progressivity" in orig_cat:
            return "Main", "Main//Electronic Throttle Control//Pedal Progressivity & Ratio"
        if "Limiters" in orig_cat:
            return "Main", "Main//Electronic Throttle Control//TVO & Pulsation Limiters"
        if "Decel" in orig_cat:
            return "Main", "Main//Electronic Throttle Control//Decel & Dashpot Rates"
        return "Main", "Main//Electronic Throttle Control//Main & Coefficients"

    if orig_cat.startswith("Pedal & Torque"):
        return "Main", "Main//Electronic Throttle Control//Pedal Progressivity & Ratio"

    if orig_cat.startswith("Speed & RPM Limiters"):
        if "Vehicle Speed" in orig_cat:
            return "Main", "Main//Speed & RPM Limiters//Vehicle Speed Thresholds"
        return "Main", "Main//Speed & RPM Limiters//Rev Limiters"

    if orig_cat.startswith("Idle Speed Control"):
        return "Main", "Main//Idle Speed Control//PID Control & Corrections"

    if orig_cat.startswith("Engine Temperature") or orig_cat.startswith("Sensors//"):
        return "Main", "Main//Engine Temperature & Sensors//Coolant, NTC & Warm-Up"

    if orig_cat.startswith("Engine Control"):
        if "Speed-Indexed RPM" in orig_cat or "Threshold & Zone" in orig_cat:
            return "Main", "Main//Speed & RPM Limiters//Vehicle Speed & Zone Thresholds"
        if "Coolant" in orig_cat:
            return "Main", "Main//Engine Temperature & Sensors//Coolant, NTC & Warm-Up"
        if "Barometric" in orig_cat:
            return "Main", "Main//Airflow & MAF//IAT, Pressure & Corrections"
        if "Time Constant" in orig_cat:
            return "Main", "Main//Fuel Delivery//Transient & Wall-Wetting"
        return "Main", "Main//Torque & Corrections//Active 3D & 2D Correction Surfaces"

    return "Other", "Other//Unknown-Use & Unconfirmed Candidates//Uncategorized"


def load_crosswalk_notes(root_dir: Path) -> Dict[str, dict]:
    notes: Dict[str, dict] = {}
    atlas_p = root_dir / "EVIDENCE/MR_CORPUS_A2L_XML_BIN_ANCHOR_ATLAS_V1.tsv"
    if atlas_p.exists():
        with open(atlas_p, encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                a = norm_addr(r.get("el19a_ea"))
                if a:
                    notes.setdefault(a, {})["atlas"] = r
    cw_p = root_dir / "out/v23_staging/wo90358_v2/consumer_object_crosswalk.tsv"
    if cw_p.exists():
        with open(cw_p, encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                a = norm_addr(r.get("address_hex") or r.get("table_address"))
                if a:
                    notes.setdefault(a, {})["consumer"] = r
    return notes


def build_human_title(orig_name: str, sa: str, symbol: Optional[str], tp: str, pat: dict, source_origin: str) -> str:
    # Clean noisy generated tags while preserving status markers
    clean = orig_name
    if sa == "0x10aa4":
        clean = "Load Query Conditioning Sibling 0x10AA4 (16x1 UWORD; branch pair with 0x10A84)"
    elif sa == "0x087c6":
        clean = "MAF Internal-Level Filter Coefficient K=26/256"
    elif sa == "0x08811":
        clean = "Weighted State Update Selector / Depth"
    elif sa == "0x088ce":
        clean = "Per-Channel Injector Fire/Skip Threshold (0x08 << 7 = 0x0400)"
    elif sa == "0x0fee0":
        clean = "MAF Internal-Level Conditioning Lookup (64x1 UWORD)"
    elif sa == "0x10a84":
        clean = "Load Query Conditioning Lookup A (16x1 UWORD; P0101 / normal)"
    elif sa == "0x0f712":
        clean = "Opening Area Vector (Primary, 32x1 UWORD reciprocal with 0x10F8A)"
    elif sa == "0x128fe":
        clean = "Opening Area Vector (Mirror, 32x1 UWORD reciprocal with 0x12D58)"
    elif sa == "0x10f8a":
        clean = "Target Throttle Opening vs Opening Area (Primary, 32x1 UWORD)"
    elif sa == "0x12d58":
        clean = "Target Throttle Opening vs Opening Area (Mirror, 32x1 UWORD)"
    elif sa == "0x12c7e":
        clean = "High-Flow Target Throttle Flow Potential (Mirror, 98.4..100%)"
    elif sa == "0x12cbe":
        clean = "Low-Flow Target Throttle Flow Potential (Mirror, 0..98.4%)"
    elif sa == "0x0c0d6":
        clean = "[P] Torque Model / Monitor Surface (16x16 UWORD; RPM x Load -> Nm provisional)"
    elif sa == "0x0adf2":
        clean = "Cold Intake Cam Timing Map [CONST 0x80 Neutral; Donor 15-ROM Match]"
    elif sa == "0x0d856":
        clean = "Torque / EHOs Map Surface [CONST 0x8000 Neutral]"
    elif sa == "0x0a0f2":
        clean = "Torque / Operating Correction Surface 8x8 [SH7058-TARGET AXES]"
    elif sa == "0x10206":
        clean = "Base Pedal Progressivity Curve 1A (Primary [EL13A-DIFF])"
    elif sa == "0x10cc2":
        clean = "Base Pedal Progressivity Curve 1B (Alternate [EL13A-DIFF])"
    elif sa == "0x12a4e":
        clean = "Base Pedal Progressivity Curve 1A Mirror ([EL13A-DIFF])"
    elif sa == "0x12d18":
        clean = "Base Pedal Progressivity Curve 1B Mirror ([EL13A-DIFF])"
    elif clean.startswith("RAW_"):
        # Replace generic RAW_0x..._2D_... names with cleaner symbol/pattern summary
        if symbol and symbol in NISSAN_SYMBOL_HINTS:
            hint_short = NISSAN_SYMBOL_HINTS[symbol].split("(")[0].strip()
            tag = "[CONST]" if pat["is_const"] else ("[M4R-HYP]" if "M4R-HYP" in orig_name else "[P]")
            clean = f"{hint_short} {tag}"
        else:
            clean = re.sub(r"^RAW_0x[0-9A-Fa-f]+_", "", clean).replace("_", " ").strip()

    # Ensure Nissan symbol prefix if known and not already present
    if symbol and symbol not in clean:
        title = f"{symbol} — {clean}"
    else:
        title = clean

    # Always append unique hex suffix if not already in title
    addr_tag = f"({sa.upper().replace('0X', '0x')})"
    if sa.lower() not in title.lower() and sa[2:].lower().lstrip("0") not in title.lower():
        title = f"{title} {addr_tag}"
    if source_origin != "v23" and "[Legacy-" not in title:
        title = f"{title} [Legacy-{source_origin}]"
    return title


def build_curated_xml(root_dir: Path, out_dir: Path) -> dict:
    rom_path = root_dir / "VERSA f501.bin"
    rom_bytes = rom_path.read_bytes()
    rom_sha = hashlib.sha256(rom_bytes).hexdigest()
    if rom_sha != TARGET_ROM_SHA256:
        raise RuntimeError(f"Target ROM SHA-256 mismatch: {rom_sha} != {TARGET_ROM_SHA256}")

    v23_path = root_dir / "out/v23_staging/wo90358_v2/EL19A_SH7058_tunable_v23.preview.xml"
    v23_tree = ET.parse(v23_path)
    v23_root = v23_tree.getroot()
    v23_rom = v23_root.find("./rom")
    if v23_rom is None:
        raise RuntimeError("Missing <rom> element in V23 preview XML")

    cw_notes = load_crosswalk_notes(root_dir)

    # Collect V23 tables + vetted non-overlapping legacy tables (`v17`, `1.3`, `best_guess`)
    entries: List[Tuple[str, str, ET.Element]] = []
    seen_addrs = set()
    for tbl in v23_rom.findall("./table"):
        sa = norm_addr(tbl.get("storageaddress"))
        if not sa:
            continue
        # Drop 0x10C32 because it partially overlaps 0x10C28 (both all-zero 8x1 UWORD constants)
        if sa == "0x10c32":
            continue
        seen_addrs.add(sa)
        entries.append((sa, "v23", copy.deepcopy(tbl)))

    legacy_sources = [
        ("v17", root_dir / "CALIBRATIONS/EL19A_release1_conservative_v17.xml"),
        ("1.3", root_dir / "CALIBRATIONS/EL19A_1.3.xml"),
        ("best_guess", root_dir / "CALIBRATIONS/EL19A_best_guess_provisional_full_definition.xml"),
    ]
    occupied_spans: List[Tuple[int, int]] = []
    for sa, _, tbl in entries:
        off = int(sa, 16)
        st = tbl.get("storagetype", "uint8")
        bpe = {"uint8": 1, "int8": 1, "uint16": 2, "int16": 2}.get(st, 1)
        tp = tbl.get("type", "1D")
        cnt = (
            int(tbl.get("sizex") or 1) * int(tbl.get("sizey") or 1) if tp == "3D"
            else (int(tbl.get("sizey") or tbl.get("sizex") or 1) if tp == "2D" else 1)
        )
        occupied_spans.append((off, off + cnt * bpe))

    legacy_added = 0
    for src_name, src_path in legacy_sources:
        if not src_path.exists():
            continue
        lroot = ET.parse(src_path).getroot()
        for tbl in lroot.findall("./rom/table"):
            sa = norm_addr(tbl.get("storageaddress"))
            if not sa or sa in seen_addrs:
                continue
            off = int(sa, 16)
            st = tbl.get("storagetype", "uint8")
            bpe = {"uint8": 1, "int8": 1, "uint16": 2, "int16": 2}.get(st, 1)
            tp = tbl.get("type", "1D")
            sx = int(tbl.get("sizex") or 1)
            sy = int(tbl.get("sizey") or 1)
            cnt = sx * sy if tp == "3D" else (sy if tp == "2D" else 1)
            end = off + cnt * bpe
            if end > len(rom_bytes):
                continue
            if any(not (end <= s0 or off >= e0) for s0, e0 in occupied_spans):
                continue
            seen_addrs.add(sa)
            occupied_spans.append((off, end))
            entries.append((sa, src_name, copy.deepcopy(tbl)))
            legacy_added += 1

    # Build clean output XML document
    out_roms = ET.Element("roms")
    out_rom = ET.SubElement(out_roms, "rom")
    romid_src = v23_rom.find("./romid")
    if romid_src is not None:
        romid_out = copy.deepcopy(romid_src)
        xmlid = romid_out.find("./xmlid")
        if xmlid is not None:
            xmlid.text = "EL19A_8CMCKRN5_CURATED_V23"
        model = romid_out.find("./model")
        if model is not None:
            model.text = "Versa MR18DE (SH7058) [EL19A Curated V23 Main/Other]"
        notes_el = romid_out.find("./notes")
        if notes_el is not None:
            notes_el.text = (
                "Curated RomRaider definition for EL19A (VERSA f501.bin / FID 8CMCKRN5). "
                "Organized into Main (active 3D/2D & commonly tuned items) and Other (unconfirmed, "
                "constant/non-tunable, diagnostics, M4R hypotheses, and preserved legacy candidates). "
                "Reconciles QH0/TVO/0x0FEC0/0x109B4 vector scalings and annotates direct ROM cell patterns."
            )
        out_rom.append(romid_out)

    used_names: Counter = Counter()
    catalog_rows: List[dict] = []

    for sa, origin, tbl in entries:
        tp = tbl.get("type", "1D")
        st = tbl.get("storagetype", "uint8")
        sx = int(tbl.get("sizex") or 1)
        sy = int(tbl.get("sizey") or 1)
        cnt = sx * sy if tp == "3D" else (sy if tp == "2D" else 1)
        vals = decode_rom_values(rom_bytes, sa, st, cnt)
        pat = inspect_cell_pattern(vals, tp, st, sx, sy)

        symbol = PREFERRED_SYMBOL_BY_ADDR.get(sa)
        orig_name = tbl.get("name") or f"Table_{sa}"
        orig_cat = tbl.get("category") or ""
        existing_desc = (tbl.findtext("./description") or tbl.attrib.get("description") or "").strip()

        top_branch, new_cat = classify_table(sa, tbl, pat, origin)
        tbl.set("category", new_cat)
        tbl.set("endian", tbl.get("endian") or "big")

        # Reconcile specific root/child scalings & broken axis links
        if sa in ("0x1100a", "0x12cbe", "0x1104a", "0x12c7e"):
            make_scaling_el(tbl, SCALINGS["P_ThrottleFlowPotential_Percent_x0p001525879"])
        elif sa in ("0x10eea", "0x12bde"):
            make_scaling_el(tbl, SCALINGS["P_ThrottleFlowPerRev_x3p90625e_11"])
        elif sa in ("0x10f2a", "0x12b9e"):
            make_scaling_el(tbl, SCALINGS["P_ThrottleFlowPerRevHigh_x6p25e_10"])
        elif sa in ("0x0f712", "0x128fe", "0x10f8a", "0x12d58"):
            make_scaling_el(tbl, SCALINGS["Raw_UWORD"])
        elif sa == "0x0fec0":
            make_scaling_el(tbl, SCALINGS["P_UWORD_SignedOffsetBinary"])
            # Replace buggy 0x0CD56 partial-overlap axis child with clean static 16-point index
            for ch in list(tbl.findall("./table")):
                tbl.remove(ch)
            st_ax = ET.SubElement(tbl, "table", {
                "name": "Static Index (0..15)",
                "type": "Static Y Axis",
                "sizey": "16",
                "storagetype": "uint16",
                "endian": "big",
            })
            make_scaling_el(st_ax, SCALINGS["Raw_UWORD"])
            ensure_static_data(st_ax, 16)
        elif sa == "0x0c0d6":
            make_scaling_el(tbl, SCALINGS["Torque_Nm_x0p1_P"])
            for ch in tbl.findall("./table"):
                csa = norm_addr(ch.get("storageaddress"))
                if csa == "0x0fbf0":
                    ch.set("name", "Engine Speed (RPM) [P; 0.1953125 RPM/count] @ 0x0FBF0")
                    make_scaling_el(ch, SCALINGS["Axis_RPM_x0p1953125_P"])
                elif csa == "0x0fb02":
                    ch.set("name", "Normalized Load [P; 1/128 per count] @ 0x0FB02")
                    make_scaling_el(ch, SCALINGS["Axis_Load_x0p0078125_P"])

        # Reconcile child axis scalings & ensure static <data> completeness for all tables
        has_x = False
        has_y = False
        for ch in tbl.findall("./table"):
            ctype = ch.get("type", "")
            if "X" in ctype:
                has_x = True
            if "Y" in ctype:
                has_y = True
            csa = norm_addr(ch.get("storageaddress"))
            if csa == "0x0e006":
                ch.set("name", "Engine Speed Coarse (RPM)")
                make_scaling_el(ch, SCALINGS["Axis_RPM_x50"])
            elif csa == "0x0dff2":
                ch.set("name", "Engine Speed (RPM) [U8; x50] @ 0x0DFF2")
                make_scaling_el(ch, SCALINGS["Axis_RPM_x50"])
            elif csa == "0x0dffa":
                ch.set("name", "Raw Query [U8 FFFF857A] @ 0x0DFFA")
                make_scaling_el(ch, SCALINGS["Raw_UBYTE"])
            elif csa == "0x0fcfc":
                ch.set("name", "Engine Speed (RPM) [U16 FFFF85B2; x12.5] @ 0x0FCFC")
                make_scaling_el(ch, SCALINGS["Axis_RPM_x12p5"])
            elif csa == "0x109b4":
                ch.set("name", "Normalized APS input (internal count; U16[FFFF9878]) @ 0x109B4")
                make_scaling_el(ch, SCALINGS["Axis_APS_Internal_Count"])
            elif csa in ("0x1100a", "0x12cbe"):
                ch.set("name", f"mTTQH0ST{'' if csa=='0x1100a' else '_S'} — Throttle Flow Potential (%) @ {csa.upper().replace('0X','0x')}")
                make_scaling_el(ch, SCALINGS["P_ThrottleFlowPotential_Percent_x0p001525879"])
            elif csa in ("0x1104a", "0x12c7e"):
                ch.set("name", f"mTTQH0STH{'' if csa=='0x1104a' else '_S'} — High-Flow Throttle Flow Potential (%) @ {csa.upper().replace('0X','0x')}")
                make_scaling_el(ch, SCALINGS["P_ThrottleFlowPotential_Percent_x0p001525879"])
            elif csa in ("0x10eea", "0x12bde"):
                ch.set("name", f"mTTGADNV{'' if csa=='0x10eea' else '_S'} — Low-Flow Opening Area per Rev @ {csa.upper().replace('0X','0x')}")
                make_scaling_el(ch, SCALINGS["P_ThrottleFlowPerRev_x3p90625e_11"])
            elif csa in ("0x10f2a", "0x12b9e"):
                ch.set("name", f"mTTGADNVH{'' if csa=='0x10f2a' else '_S'} — High-Flow Opening Area per Rev @ {csa.upper().replace('0X','0x')}")
                make_scaling_el(ch, SCALINGS["P_ThrottleFlowPerRevHigh_x6p25e_10"])
            elif csa in ("0x0f712", "0x128fe"):
                ch.set("name", f"mATGTVO — Opening Area Vector (Raw UWORD) @ {csa.upper().replace('0X','0x')}")
                make_scaling_el(ch, SCALINGS["Raw_UWORD"])
            elif csa in ("0x10f8a", "0x12d58"):
                ch.set("name", f"mTTGTVO — Target Throttle Opening Q(TVO) (Raw UWORD) @ {csa.upper().replace('0X','0x')}")
                make_scaling_el(ch, SCALINGS["Raw_UWORD"])
            elif ch.find("./scaling") is None:
                cst = ch.get("storagetype") or "uint16"
                make_scaling_el(ch, SCALINGS.get({"uint8": "Raw_UBYTE", "int8": "Raw_SBYTE", "int16": "Raw_SWORD"}.get(cst, "Raw_UWORD")))
            if ctype.startswith("Static"):
                clen = int(ch.get("sizex") or 1) if "X" in ctype else int(ch.get("sizey") or 1)
                ensure_static_data(ch, clen)

        if tp == "3D":
            if not has_x:
                st_x = ET.SubElement(tbl, "table", {"name": f"Static X Axis ({sx}pt)", "type": "Static X Axis", "sizex": str(sx), "storagetype": "uint16", "endian": "big"})
                make_scaling_el(st_x, SCALINGS["Raw_UWORD"])
                ensure_static_data(st_x, sx)
            if not has_y:
                st_y = ET.SubElement(tbl, "table", {"name": f"Static Y Axis ({sy}pt)", "type": "Static Y Axis", "sizey": str(sy), "storagetype": "uint16", "endian": "big"})
                make_scaling_el(st_y, SCALINGS["Raw_UWORD"])
                ensure_static_data(st_y, sy)
        elif tp == "2D" and not has_y:
            st_y = ET.SubElement(tbl, "table", {"name": f"Static Y Axis ({sy}pt)", "type": "Static Y Axis", "sizey": str(sy), "storagetype": "uint16", "endian": "big"})
            make_scaling_el(st_y, SCALINGS["Raw_UWORD"])
            ensure_static_data(st_y, sy)

        # Normalize scaling name consistency when missing inline <scaling>
        if tbl.find("./scaling") is None:
            sc_key = {"uint8": "Raw_UBYTE", "int8": "Raw_SBYTE", "uint16": "Raw_UWORD", "int16": "Raw_SWORD"}.get(st, "Raw_UWORD")
            make_scaling_el(tbl, SCALINGS[sc_key])

        # Build human-readable title + Nissan symbol + guaranteed unique table name
        title = build_human_title(orig_name, sa, symbol, tp, pat, origin)
        used_names[title] += 1
        if used_names[title] > 1:
            title = f"{title} [{sa}]"
        tbl.set("name", title)

        # Build concise, accurate use-description combining function role + Nissan symbol + ROM cell pattern
        desc_parts: List[str] = []
        if symbol and symbol in NISSAN_SYMBOL_HINTS:
            desc_parts.append(f"Use ({symbol}): {NISSAN_SYMBOL_HINTS[symbol]}.")
        if existing_desc:
            line0 = existing_desc.splitlines()[0].strip()
            if len(line0) > 360:
                short_prev = line0[:360].rsplit(" ", 1)[0].rstrip(" ,;:") + "..."
            else:
                short_prev = line0
            if not desc_parts or symbol not in short_prev:
                desc_parts.append(f"Evidence: {short_prev}")
        desc_parts.append(f"ROM Pattern: {pat['summary']}.")
        if origin != "v23":
            desc_parts.append(f"Preserved from {origin} (non-overlapping extent; parked in Other until target reader proof closes).")
        set_description(tbl, " ".join(desc_parts))

        out_rom.append(tbl)

        sc_el = tbl.find("./scaling")
        catalog_rows.append({
            "address": sa,
            "branch": top_branch,
            "category": new_cat,
            "type": tp,
            "dims": f"{sx}x{sy}",
            "storagetype": st,
            "symbol": symbol or "",
            "name": title,
            "scaling": sc_el.get("name") if sc_el is not None else tbl.get("scaling", ""),
            "expression": sc_el.get("expression") if sc_el is not None else "",
            "cell_pattern": pat["summary"],
            "unique_values": pat["unique"],
            "min_raw": pat["min"],
            "max_raw": pat["max"],
            "is_const": pat["is_const"],
            "source_origin": origin,
            "orig_v23_category": orig_cat,
        })

    # Sort tables cleanly in XML: Main// first, then Other//, then by type (3D, 2D, 1D), then by address
    type_rank = {"3D": 0, "2D": 1, "1D": 2}
    table_els = list(out_rom.findall("./table"))
    for el in table_els:
        out_rom.remove(el)
    table_els.sort(key=lambda t: (
        0 if (t.get("category") or "").startswith("Main//") else 1,
        t.get("category") or "",
        type_rank.get(t.get("type") or "1D", 9),
        int(t.get("storageaddress") or "0x0", 16),
    ))
    for el in table_els:
        out_rom.append(el)

    ET.indent(out_roms, space="  ")
    xml_text = '<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(out_roms, encoding="unicode") + "\n"

    out_dir.mkdir(parents=True, exist_ok=True)
    xml_out = out_dir / "EL19A_8CMCKRN5_curated_v23.xml"
    xml_out.write_text(xml_text, encoding="utf-8")

    # Validate & audit against target ROM bytes
    val_res = validate_romraider_xml(xml_text, rom_size=len(rom_bytes), rom_bytes=rom_bytes, require_complete_axes=True)
    audit_res = audit_romraider_xml(xml_text, rom_bytes=rom_bytes)

    # Check scaling consistency across all repeated addresses
    addr_scalings: Dict[str, set] = defaultdict(set)
    for t in out_rom.findall(".//table"):
        tsa = norm_addr(t.get("storageaddress"))
        if tsa:
            sc = t.find("./scaling")
            addr_scalings[tsa].add((sc.get("name") if sc is not None else t.get("scaling"), sc.get("expression") if sc is not None else ""))
    scaling_conflicts = {a: sorted(list(v)) for a, v in addr_scalings.items() if len(v) > 1}

    catalog_path = out_dir / "curated_xml_catalog.tsv"
    catalog_rows.sort(key=lambda r: (0 if r["branch"] == "Main" else 1, r["category"], type_rank.get(r["type"], 9), int(r["address"], 16)))
    with open(catalog_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(catalog_rows[0].keys()), delimiter="\t")
        w.writeheader()
        w.writerows(catalog_rows)

    branch_counts = Counter(r["branch"] for r in catalog_rows)
    cat_counts = Counter(r["category"] for r in catalog_rows)
    dim_by_branch = Counter((r["branch"], r["type"]) for r in catalog_rows)
    try:
        rel_xml_path = str(xml_out.relative_to(root_dir))
    except ValueError:
        rel_xml_path = str(xml_out)

    manifest = {
        "target_rom": "VERSA f501.bin",
        "target_rom_sha256": rom_sha,
        "xml_path": rel_xml_path,
        "xml_sha256": hashlib.sha256(xml_text.encode("utf-8")).hexdigest(),
        "total_tables": len(catalog_rows),
        "legacy_tables_added": legacy_added,
        "branch_counts": dict(branch_counts),
        "dimension_by_branch": {f"{k[0]}_{k[1]}": v for k, v in sorted(dim_by_branch.items())},
        "symbol_named_count": sum(1 for r in catalog_rows if r["symbol"]),
        "scaling_conflicts_remaining": len(scaling_conflicts),
        "scaling_conflicts": scaling_conflicts,
        "validation_valid": val_res["valid"],
        "validation_errors": val_res["errors"],
        "validation_warnings": val_res["warnings"],
        "category_counts": dict(sorted(cat_counts.items())),
    }
    (out_dir / "curated_xml_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (out_dir / "validation_report.json").write_text(json.dumps({"validate": val_res, "audit_summary": audit_res["summary"]}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser(description="Build curated Main/Other RomRaider XML for EL19A")
    ap.add_argument("--root", default=".", help="Repository root directory")
    ap.add_argument("--out-dir", default="out/el19a_romraider_curated", help="Output directory")
    args = ap.parse_args()
    manifest = build_curated_xml(Path(args.root).resolve(), Path(args.out_dir).resolve())
    print(json.dumps({
        "total_tables": manifest["total_tables"],
        "legacy_tables_added": manifest["legacy_tables_added"],
        "branch_counts": manifest["branch_counts"],
        "dimension_by_branch": manifest["dimension_by_branch"],
        "symbol_named_count": manifest["symbol_named_count"],
        "scaling_conflicts_remaining": manifest["scaling_conflicts_remaining"],
        "validation_valid": manifest["validation_valid"],
        "validation_errors": len(manifest["validation_errors"]),
        "validation_warnings": len(manifest["validation_warnings"]),
    }, indent=2))
    return 0 if manifest["validation_valid"] and manifest["scaling_conflicts_remaining"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
