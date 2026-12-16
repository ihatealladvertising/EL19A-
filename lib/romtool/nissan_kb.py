#!/usr/bin/env python3
"""
Unified Nissan SH705x Calibration Knowledge Base (`lib/romtool/nissan_kb.py`)

Compiles verified EL19A V22 definitions, SH7058 paired A2L+ROM corpora
(Juke MR16DDT / V6 VQ), linked RomRaider XML+ROM pairs, axis breakpoint banks,
implicit-grid query-domain scalings, function-role exemplar profiles, and M4R
quarantine guards into a single deterministic, hash-manifested knowledge base.

Strictly read-only toward CALIBRATIONS/ and EVIDENCE/ sources; never fabricates
target proof (`is_target_proof` stays False for all donor-derived matches).
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import math
import re
import struct
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

from lib.romtool.nissan_template_library import (
    load_nissan_template_library,
    match_nissan_template_library,
)

NISSAN_KB_SCHEMA = "nissan-sh705x-kb-v1"
NISSAN_KB_VERSION = "1.5.0"
EL19A_TARGET_FEEDBACK_PATH = Path("EVIDENCE") / "EL19A_TARGET_FEEDBACK_V1.json"
NISSAN_TEMPLATE_LIBRARY_PATH = Path("EVIDENCE") / "NISSAN_TEMPLATE_LIBRARY_V0_1"

EL19A_EXPECTED_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"
JUKE_SEMANTIC_TRANSFER_EXCLUSIONS = frozenset({
    "mTRPAMB", "mTINWFT", "mTISCTA", "mTTMHOS", "mTTWN", "mTISCPAMB",
})
# Forced-induction-only donor symbols from CONTROL/WO65319.md §4.2 (MR16DDT / turbo-only families)
JUKE_FI_SPECIFIC_SYMBOLS = frozenset({
    "mMPCHS", "mMWGDUTY", "mMWGROUU", "mMPTFATR", "mMKFBRLMT", "mMKTRMT",
    "mMABFS185", "mMABFS285", "mMABFSFT1", "mMABFSFT2",
    "mBSTAN", "mBSTANTH", "mBSTW", "mBLBSTC", "mDBLBST", "mOBSTNG", "mNTURBO",
    "mCWGSPR", "mKWGSPR", "mOVCHGCU", "mQACHG", "mAWGACT", "mAWGVALVE",
    "mCCHGADH", "mCCHGADH2", "mCCHGADL", "mCCHGADL2", "mCCHGADM2",
    "mCHGTSTMP", "mCHGTSTTM", "mICHGTM", "mICHGTMVC", "mCLCHGOVT",
    "mTMSTHLO", "mTMSTHATI",
})
_FI_ENGINE_KEYWORDS = ("MR16DDT", "VR38DETT", "SR20DET", "RB26", "RB25DET", "VQ30DET", "DIG-T", "TURBO", "SUPERCHARG", "DDT", "DET")
_FI_DESC_RE = re.compile(
    r"(?:\bturbo(?:charged|-charged)?\b|\bwastegate\b|\bwg gas\b|\bboost[\s-]+pressure\b|\btarget boost\b|\bsupercharg|\bcharge[\s-]+air\b|\bintercooler\b|\b3-way solenoid\b)",
    re.IGNORECASE,
)
RAW_SCALING_NAMES = frozenset({
    "Raw_UBYTE", "Raw_SBYTE", "Raw_UWORD", "Raw_SWORD", "Raw_ULONG", "Axis_Raw", "raw",
})
_M4R_COMMON_DELAY_SYMBOLS = frozenset({
    "Ctp_agb_csm_drag_red_dly_cor",
    "Ctp_egb_dri_drag_red_dly_temp",
    "Ctp_egb_dri_neut_dly_temp",
})

STORAGE_SPECS: Dict[str, Tuple[str, str, int, bool]] = {
    "uint8": ("uint8", ">B", 1, False),
    "ubyte": ("uint8", ">B", 1, False),
    "int8": ("int8", ">b", 1, True),
    "sbyte": ("int8", ">b", 1, True),
    "uint16": ("uint16", ">H", 2, False),
    "uword": ("uint16", ">H", 2, False),
    "int16": ("int16", ">h", 2, True),
    "sword": ("int16", ">h", 2, True),
    "uint32": ("uint32", ">I", 4, False),
    "ulong": ("uint32", ">I", 4, False),
    "int32": ("int32", ">i", 4, True),
    "slong": ("int32", ">i", 4, True),
}

DEFAULT_RAW_SCALINGS: Dict[str, dict] = {
    "uint8": {"name": "Raw_UBYTE", "units": "raw", "expression": "x", "to_byte": "x", "format": "0", "fineincrement": "1", "coarseincrement": "5", "storagetype": "uint8", "endian": "big"},
    "int8": {"name": "Raw_SBYTE", "units": "raw signed", "expression": "x", "to_byte": "x", "format": "0", "fineincrement": "1", "coarseincrement": "5", "storagetype": "int8", "endian": "big"},
    "uint16": {"name": "Raw_UWORD", "units": "raw", "expression": "x", "to_byte": "x", "format": "0", "fineincrement": "1", "coarseincrement": "5", "storagetype": "uint16", "endian": "big"},
    "int16": {"name": "Raw_SWORD", "units": "raw signed", "expression": "x", "to_byte": "x", "format": "0", "fineincrement": "1", "coarseincrement": "5", "storagetype": "int16", "endian": "big"},
    "uint32": {"name": "Raw_ULONG", "units": "raw", "expression": "x", "to_byte": "x", "format": "0", "fineincrement": "1", "coarseincrement": "5", "storagetype": "uint32", "endian": "big"},
    "int32": {"name": "Raw_SLONG", "units": "raw signed", "expression": "x", "to_byte": "x", "format": "0", "fineincrement": "1", "coarseincrement": "5", "storagetype": "int32", "endian": "big"},
}

# Canonical verified query-domain scalings from EL19A V22 & SH705x reader proofs
CANONICAL_DOMAIN_SCALINGS: Dict[str, dict] = {
    "rpm_x50": {
        "name": "Axis_RPM_x50",
        "units": "RPM",
        "expression": "x*50",
        "to_byte": "x/50",
        "format": "0",
        "fineincrement": "50",
        "coarseincrement": "200",
        "storagetype": "uint8",
        "endian": "big",
    },
    "rpm_x25_static": {
        "name": "Axis_RPM_x25_Static",
        "units": "RPM",
        "expression": "x*25",
        "to_byte": "x/25",
        "format": "0",
        "fineincrement": "25",
        "coarseincrement": "100",
        "storagetype": "uint16",
        "endian": "big",
    },
    "rpm_x12p5": {
        "name": "Axis_RPM_x12p5",
        "units": "RPM",
        "expression": "x*12.5",
        "to_byte": "x/12.5",
        "format": "0",
        "fineincrement": "12.5",
        "coarseincrement": "100",
        "storagetype": "uint16",
        "endian": "big",
    },
    "rpm_x400_p": {
        "name": "Axis_RPM_x400_P",
        "units": "RPM (P; 400 RPM/bin; saturating)",
        "expression": "x*400",
        "to_byte": "x/400",
        "format": "0",
        "fineincrement": "400",
        "coarseincrement": "1600",
        "storagetype": "uint8",
        "endian": "big",
    },
    "load_pct_0p78125": {
        "name": "Axis_Load_Pct_0p78125",
        "units": "%",
        "expression": "x*0.78125",
        "to_byte": "x/0.78125",
        "format": "0.0",
        "fineincrement": "0.78125",
        "coarseincrement": "7.8125",
        "storagetype": "uint8",
        "endian": "big",
    },
    "load_pct_x0p390625_static": {
        "name": "Axis_Load_Pct_x0p390625_P",
        "units": "%",
        "expression": "x*0.390625",
        "to_byte": "x/0.390625",
        "format": "0.000",
        "fineincrement": "0.390625",
        "coarseincrement": "3.90625",
        "storagetype": "uint16",
        "endian": "big",
    },
    "temp_an27_ect_static": {
        "name": "Axis_Temp_C_from_AN27_ECT_x0p625_minus40",
        "units": "Celsius",
        "expression": "x*0.625-40",
        "to_byte": "x*1.6+64",
        "format": "0.0",
        "fineincrement": "0.625",
        "coarseincrement": "6.25",
        "storagetype": "uint16",
        "endian": "big",
    },
    "temp_ntc_minus50": {
        "name": "NTC_Temperature_C_RawMinus50",
        "units": "Celsius",
        "expression": "x-50",
        "to_byte": "x+50",
        "format": "0.0",
        "fineincrement": "1",
        "coarseincrement": "5",
        "storagetype": "uint8",
        "endian": "big",
    },
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _norm_storage(val: Optional[str]) -> str:
    key = (val or "").strip().lower()
    spec = STORAGE_SPECS.get(key)
    return spec[0] if spec else "uint16"


def _storage_width(val: Optional[str]) -> int:
    key = (val or "").strip().lower()
    spec = STORAGE_SPECS.get(key)
    return spec[2] if spec else 2


def _decode_bytes(rom: bytes, offset: int, count: int, stype: str) -> Optional[Tuple[bytes, List[int]]]:
    spec = STORAGE_SPECS.get((stype or "").strip().lower())
    if spec is None or offset < 0 or count <= 0:
        return None
    norm_t, fmt_ch, width, _ = spec
    end = offset + count * width
    if end > len(rom):
        return None
    raw = rom[offset:end]
    vals = list(struct.unpack(f">{count}{fmt_ch[1]}", raw))
    return raw, vals


def _monotonicity(values: Sequence[int]) -> str:
    if len(values) < 2:
        return "single_point"
    pairs = list(zip(values, values[1:]))
    if all(b == a for a, b in pairs):
        return "constant"
    if all(b > a for a, b in pairs):
        return "strictly_increasing"
    if all(b < a for a, b in pairs):
        return "strictly_decreasing"
    if all(b >= a for a, b in pairs):
        return "non_decreasing"
    if all(b <= a for a, b in pairs):
        return "non_increasing"
    return "non_monotonic"


def _normalize_curve_16(values: Sequence[int]) -> Optional[List[int]]:
    """Sample/quantize a 1D/2D/3D sequence into 16 0..255 bins for fast cross-ROM shape correlation."""
    if not values or len(values) < 4:
        return None
    lo, hi = min(values), max(values)
    if lo == hi:
        return None
    span = float(hi - lo)
    out = []
    n = len(values)
    for i in range(16):
        idx = int(round(i * (n - 1) / 15.0))
        out.append(int(round(((values[idx] - lo) / span) * 255.0)))
    return out


def _pearson(xs: Sequence[float], ys: Sequence[float]) -> Optional[float]:
    if len(xs) != len(ys) or len(xs) < 4:
        return None
    n = float(len(xs))
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = sum((x - mx) ** 2 for x in xs)
    dy = sum((y - my) ** 2 for y in ys)
    if dx <= 0.0 or dy <= 0.0:
        return None
    return num / math.sqrt(dx * dy)


def _strip_v22_name(name: str) -> str:
    s = (name or "").strip()
    for prefix in ("[P] ", "[SH7058-TARGET] ", "[SH7058-CONSENSUS] ", "[CONST] "):
        if s.startswith(prefix):
            s = s[len(prefix):]
    s = re.sub(r"\s*\[(SH7058-TARGET|SH7058-CONSENSUS|CONST|RAW|SHARED_AXIS|EL13A-DIFF|TARGET QUERY-VERIFIED[^\]]*)\]\s*", " ", s)
    s = re.sub(r"\s*@\s*(?:0x)?[0-9A-Fa-f]{4,6}(?:\s*\([XY]\))?\s*$", "", s)
    s = re.sub(r"\s*\((?:0x)?[0-9A-Fa-f]{4,6}(?:;\s*[^)]*)?\)\s*$", "", s)
    return re.sub(r"\s{2,}", " ", s).strip()


def _is_fi_symbol_or_desc(name: str = "", symbol: str = "", category: str = "", desc: str = "") -> bool:
    sym = (symbol or "").strip()
    if sym in JUKE_FI_SPECIFIC_SYMBOLS:
        return True
    for s in (name, symbol):
        for pat in JUKE_FI_SPECIFIC_SYMBOLS:
            if pat and pat in (s or ""):
                return True
    blob = " ".join(x for x in (name, category, desc) if x)
    return bool(_FI_DESC_RE.search(blob))


def _load_aspiration_rom_index(repo_root: Path) -> Dict[str, List[str]]:
    """Build deterministic NA vs FI ROM code index from repo identifier tables."""
    fi_codes: Set[str] = {"1TV1B", "0KHDCFDZ7", "9APCTDEM06", "1JF51A", "2XHK19BDF1"}
    na_codes: Set[str] = {"EL19A", "8CMCKRN5", "EM43A", "EL13A", "CF44C", "CF48D", "E1JD60D", "64810223"}

    links_tsv = repo_root / "EVIDENCE" / "NISSAN_ROM_FAMILY_INDEX" / "nissan_rom_identifier_links.tsv"
    if links_tsv.exists():
        with links_tsv.open("r", encoding="utf-8", errors="replace", newline="") as fh:
            for row in csv.DictReader(fh, delimiter="\t"):
                eng = (row.get("engine_code") or "").upper()
                mod = (row.get("model") or "").upper()
                code = (row.get("normalized_identifier") or row.get("identifier") or "").upper()
                if not code or not re.fullmatch(r"[0-9A-Z]{4,10}", code):
                    continue
                if any(k in eng for k in _FI_ENGINE_KEYWORDS) or any(k in mod for k in ("GT-R", "GTR", "R35", "SILVIA")):
                    fi_codes.add(code)
                elif eng:
                    na_codes.add(code)
    na_codes -= fi_codes
    return {
        "fi_codes": sorted(fi_codes),
        "na_codes": sorted(na_codes),
    }


def infer_target_aspiration(
    rom_bytes: Optional[bytes] = None,
    rom_label: str = "",
    kb: Optional[dict] = None,
    *,
    explicit: str = "auto",
) -> str:
    """Infer target ROM aspiration ('na' or 'fi'); defaults conservatively to 'na'."""
    exp = (explicit or "auto").strip().lower()
    if exp in ("na", "fi"):
        return exp
    if exp != "auto":
        raise ValueError(f"Unsupported aspiration mode: {explicit!r}")

    asp_idx = (kb or {}).get("aspiration_index") or {}
    fi_codes = set(asp_idx.get("fi_codes") or ())
    na_codes = set(asp_idx.get("na_codes") or ())

    tokens: Set[str] = set()
    label_u = str(rom_label or "").upper()
    for tok in re.findall(r"[0-9A-Z]{4,12}", label_u):
        tokens.add(tok)
    if rom_bytes is not None and len(rom_bytes) >= 0x8000:
        try:
            from tools.sh705x_rom_loader import parse_nissan_metadata
            meta = parse_nissan_metadata(rom_bytes)
            fid = (meta.get("fid") or "").strip().upper()
            if fid:
                tokens.add(fid)
        except Exception:
            pass

    if any(k in label_u for k in ("MR16DDT", "VR38DETT", "DIG-T", "DIG_T", "NISMO_RS", "GT-R", "GTR", "R35", "1TV1B", "0KHDCFDZ7", "9APCTDEM06", "TURBO")):
        return "fi"
    if tokens & fi_codes:
        return "fi"
    if tokens & na_codes:
        return "na"
    return "na"


def _engine_profile(engine_code: str = "", **metadata: Any) -> dict:
    code = re.sub(r"[^A-Z0-9]", "", str(engine_code or "").upper())
    family = "MR" if code == "M4R" or code.startswith("MR") else next(
        (prefix for prefix in ("HR", "VQ", "VK", "QR", "SR") if code.startswith(prefix)),
        "",
    )
    cylinders = 4 if family in ("MR", "HR", "QR", "SR") else 6 if family == "VQ" else 8 if family == "VK" else None
    profile = {
        "engine_code": code or None,
        "engine_family": family or None,
        "cylinder_count": cylinders,
    }
    profile.update({k: v for k, v in metadata.items() if v not in (None, "")})
    return profile


def _load_vehicle_identity_index(repo_root: Path) -> Dict[str, List[dict]]:
    """Load high-confidence ROM identifier-to-engine metadata for target selection."""
    path = repo_root / "EVIDENCE" / "NISSAN_ROM_FAMILY_INDEX" / "nissan_rom_identifier_links.tsv"
    out: Dict[str, List[dict]] = defaultdict(list)
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8", errors="replace", newline="") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            code = str(row.get("normalized_identifier") or row.get("identifier") or "").strip().upper()
            engine = str(row.get("engine_code") or "").strip().upper()
            confidence = str(row.get("match_confidence") or "").upper()
            status = str(row.get("link_status") or "").upper()
            if not code or not engine or "LOW" in confidence or "PREFIX_CANDIDATE" in status:
                continue
            profile = _engine_profile(
                engine,
                model=str(row.get("model") or "").strip(),
                vehicle_year=str(row.get("vehicle_year") or "").strip(),
                make=str(row.get("make") or "").strip(),
                aspiration_class="fi" if any(k in engine for k in _FI_ENGINE_KEYWORDS) else "na",
            )
            if profile not in out[code]:
                out[code].append(profile)
    return {key: sorted(rows, key=lambda row: (row.get("engine_code") or "", row.get("model") or "")) for key, rows in out.items()}


def _resolve_vehicle_profile(
    identifiers: Iterable[str],
    identity_index: Mapping[str, List[dict]],
    *,
    processor_profile: str = "",
    aspiration_class: str = "",
) -> dict:
    tokens = {str(token or "").strip().upper() for token in identifiers if str(token or "").strip()}
    matches = [
        profile
        for token in tokens
        for profile in identity_index.get(token, [])
    ]
    distinct = {
        (p.get("engine_code"), p.get("engine_family"), p.get("cylinder_count"), p.get("model"), p.get("vehicle_year"))
        for p in matches
    }
    result: dict = {
        "identifiers": sorted(tokens),
        "processor_profile": str(processor_profile or "").upper() or None,
    }
    if len(distinct) == 1:
        result.update(matches[0])
    elif matches:
        engine_families = {p.get("engine_family") for p in matches if p.get("engine_family")}
        if len(engine_families) == 1:
            result["engine_family"] = next(iter(engine_families))
            result["cylinder_count"] = next(iter({p.get("cylinder_count") for p in matches if p.get("cylinder_count")}), None)
        result["identity_ambiguous"] = True
    if aspiration_class:
        result["aspiration_class"] = aspiration_class
    return result


def _exemplar_similarity(target: Mapping[str, Any], source: Mapping[str, Any]) -> dict:
    """Return an explainable 0..1 similarity score; unknown metadata is neutral."""
    weights = {
        "engine_family": 0.32,
        "engine_code": 0.10,
        "aspiration_class": 0.18,
        "cylinder_count": 0.12,
        "processor_profile": 0.12,
        "vehicle_year": 0.08,
    }
    earned = 0.0
    available = 0.0
    reasons = []
    for field, weight in weights.items():
        left, right = target.get(field), source.get(field)
        if left in (None, "") or right in (None, ""):
            continue
        available += weight
        if field == "vehicle_year":
            try:
                proximity = max(0.0, 1.0 - abs(int(left) - int(right)) / 10.0)
            except (TypeError, ValueError):
                continue
            earned += weight * proximity
            reasons.append(f"vehicle_year_proximity:{proximity:.2f}")
            continue
        if field == "processor_profile":
            left = re.sub(r"[^A-Z0-9]", "", str(left).upper())
            right = re.sub(r"[^A-Z0-9]", "", str(right).upper())
        else:
            left, right = str(left).strip().lower(), str(right).strip().lower()
        if left == right:
            earned += weight
            reasons.append(f"same_{field}")
        else:
            reasons.append(f"different_{field}")

    preferred = {str(v).upper() for v in source.get("preferred_for_identifiers") or []}
    target_ids = {str(v).upper() for v in target.get("identifiers") or []}
    curated_affinity = bool(preferred & target_ids)
    if curated_affinity:
        reasons.append("curated_target_affinity")
    metadata_score = earned / available if available else 0.0
    score = 1.0 if curated_affinity else metadata_score
    return {
        "score": round(score, 6),
        "metadata_score": round(metadata_score, 6),
        "curated_affinity": curated_affinity,
        "reasons": reasons,
        "compared_weight": round(available, 4),
    }


def select_primary_exemplar(target: Mapping[str, Any], sources: Iterable[Mapping[str, Any]]) -> dict:
    """Rank all available exemplars by target similarity without discarding lower-ranked sources."""
    ranked = []
    seen = set()
    for source in sources:
        source_id = str(source.get("source_id") or "")
        rom_sha = str(source.get("source_rom_sha256") or source.get("rom_sha256") or "")
        key = rom_sha or source_id
        if not key or key in seen:
            continue
        seen.add(key)
        scored = _exemplar_similarity(target, source)
        ranked.append({
            **dict(source),
            "similarity_score": scored["score"],
            "metadata_similarity_score": scored["metadata_score"],
            "curated_affinity": scored["curated_affinity"],
            "similarity_reasons": scored["reasons"],
            "compared_weight": scored["compared_weight"],
        })
    ranked.sort(key=lambda row: (
        -int(row["curated_affinity"]),
        -row["similarity_score"],
        row.get("source_id") or "",
        row.get("source_rom_sha256") or row.get("rom_sha256") or "",
    ))
    return {
        "policy": "engine-aspiration-cylinder-processor-generation",
        "target_profile": dict(target),
        "primary": ranked[0] if ranked else None,
        "ranked_sources": ranked,
        "source_count": len(ranked),
    }


def _target_exemplar_profile(catalogue: dict, kb: dict, target_sha: str, aspiration: str) -> dict:
    manifest = catalogue.get("manifest") or {}
    image = manifest.get("input") or {}
    identity = catalogue.get("target_identity") or {}
    labels = []
    for key in ("rom_path", "source_path", "path", "selected_archive_member"):
        value = str(image.get(key) or "").split("!")[-1]
        if value:
            labels.append(re.split(r"[\\/]", value)[-1])
    label = " ".join(labels)
    identifiers = set(re.findall(r"[0-9A-Z]{4,12}", label.upper()))
    for key in ("fid", "ecu_id", "engine_code", "rom_code", "internal_id"):
        value = str(identity.get(key) or image.get(key) or "").strip().upper()
        if value:
            identifiers.add(value)
    target_profile = dict(
        (kb.get("source_profiles_by_rom_sha256") or {}).get(target_sha, {})
    )
    if not target_profile:
        target_profile = _resolve_vehicle_profile(
            identifiers,
            kb.get("vehicle_identity_index") or {},
        )
    else:
        target_profile.setdefault("identifiers", sorted(identifiers))
    target_profile["identifiers"] = sorted(set(target_profile.get("identifiers") or []) | identifiers)
    target_profile["aspiration_class"] = aspiration
    target_profile["processor_profile"] = str(
        manifest.get("processor_profile")
        or identity.get("fid_cpu")
        or target_profile.get("processor_profile")
        or ""
    ).upper() or None
    return target_profile


def _source_profile_for_entry(entry: Mapping[str, Any], kb: dict) -> dict:
    sha = str(entry.get("source_rom_sha256") or "").lower()
    profile = (kb.get("source_profiles_by_rom_sha256") or {}).get(sha)
    if profile:
        return dict(profile)
    source_id = str(entry.get("source_id") or "")
    profile = (kb.get("source_profiles_by_id") or {}).get(source_id)
    if profile:
        return dict(profile)
    return _resolve_vehicle_profile(
        (entry.get(key) for key in ("fid", "rom_code", "source_id")),
        kb.get("vehicle_identity_index") or {},
    )


def _is_raw_name(name: str) -> bool:
    u = (name or "").strip().upper()
    return u.startswith("RAW_") or u.startswith("UNKNOWN ") or u.startswith("UNRESOLVED ")


def _is_raw_scaling(scaling: Optional[dict]) -> bool:
    if not scaling:
        return True
    sname = (scaling.get("name") or "").strip()
    expr = (scaling.get("expression") or "").strip().lower()
    units = (scaling.get("units") or "").strip().lower()
    if sname in RAW_SCALING_NAMES:
        return True
    if expr in ("", "x") and units in ("", "raw", "raw signed"):
        return True
    return False


def _canonical_scaling_dict(sc: Optional[Mapping[str, Any]], storagetype: str) -> dict:
    norm_t = _norm_storage(storagetype)
    if not sc or not sc.get("name"):
        return dict(DEFAULT_RAW_SCALINGS.get(norm_t, DEFAULT_RAW_SCALINGS["uint16"]))
    expr = str(sc.get("expression") or "x")
    to_byte = str(sc.get("to_byte") or "x")
    return {
        "name": str(sc.get("name")),
        "units": str(sc.get("units") or "raw"),
        "expression": expr,
        "to_byte": to_byte,
        "format": str(sc.get("format") or "0"),
        "fineincrement": str(sc.get("fineincrement") or "1"),
        "coarseincrement": str(sc.get("coarseincrement") or "5"),
        "storagetype": _norm_storage(str(sc.get("storagetype") or norm_t)),
        "endian": str(sc.get("endian") or "big"),
    }


def _scaling_from_a2l_compu(cm: Optional[dict], symbol_name: str, storagetype: str, *, prefix: str = "A2L") -> dict:
    norm_t = _norm_storage(storagetype)
    if not cm:
        return dict(DEFAULT_RAW_SCALINGS.get(norm_t, DEFAULT_RAW_SCALINGS["uint16"]))
    coeffs = cm.get("coeffs")
    if coeffs and len(coeffs) == 6:
        a, b, c, d, e, f = coeffs
        if a == 0.0 and d == 0.0 and e == 0.0 and b != 0.0 and f != 0.0:
            # ASAP2 RAT_FUNC defines raw = (b*phys + c) / f -> invert: phys = (f/b)*raw - c/b
            scale_f = float(f) / float(b)
            off_f = -float(c) / float(b)
        else:
            return dict(DEFAULT_RAW_SCALINGS.get(norm_t, DEFAULT_RAW_SCALINGS["uint16"]))
    elif cm.get("linear_affine") and cm.get("linear_scale"):
        scale_f = float(cm["linear_scale"])
        off_f = float(cm.get("linear_offset") or 0.0)
    else:
        return dict(DEFAULT_RAW_SCALINGS.get(norm_t, DEFAULT_RAW_SCALINGS["uint16"]))
    if scale_f == 0.0:
        return dict(DEFAULT_RAW_SCALINGS.get(norm_t, DEFAULT_RAW_SCALINGS["uint16"]))
    unit = (cm.get("unit") or "").strip() or "raw"
    if abs(off_f) < 1e-12:
        expr = f"x*{scale_f:.12g}"
        to_byte = f"x/{scale_f:.12g}"
    else:
        sign = "+" if off_f >= 0 else "-"
        expr = f"x*{scale_f:.12g}{sign}{abs(off_f):.12g}"
        inv_off = -off_f
        inv_sign = "+" if inv_off >= 0 else "-"
        to_byte = f"(x{inv_sign}{abs(off_f):.12g})/{scale_f:.12g}"
    fine = abs(scale_f)
    coarse = fine * 10.0
    fmt = "0" if fine >= 1.0 and abs(fine - round(fine)) < 1e-9 else "0.00"
    safe_sym = re.sub(r"[^A-Za-z0-9_]+", "_", cm.get("name") or symbol_name)[:36]
    return {
        "name": f"{prefix}_{safe_sym}_{norm_t}",
        "units": unit,
        "expression": expr,
        "to_byte": to_byte,
        "format": fmt,
        "fineincrement": f"{fine:.12g}",
        "coarseincrement": f"{coarse:.12g}",
        "storagetype": norm_t,
        "endian": "big",
    }


def _safe_hex_int(raw: Any) -> Optional[int]:
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, int):
        return raw
    s = str(raw).strip()
    if not s:
        return None
    try:
        return int(s, 16) if s.lower().startswith("0x") or re.fullmatch(r"[0-9A-Fa-f]+", s) else int(s, 0)
    except ValueError:
        return None


def _read_v22_xml_entries(xml_path: Path, rom_bytes: bytes) -> Tuple[List[dict], List[dict]]:
    """Parse CALIBRATIONS/EL19A_SH7058_tunable_v22.xml paired with VERSA f501.bin."""
    rom_sha = sha256_bytes(rom_bytes)
    tree = ET.parse(xml_path)
    rom_el = tree.getroot().find(".//rom")
    if rom_el is None:
        return [], []
    romid_el = rom_el.find("./romid")
    rid = {ch.tag: (ch.text or "").strip() for ch in romid_el} if romid_el is not None else {}
    fid = rid.get("internalidstring") or rid.get("ecuid") or "EL19A"

    tables: List[dict] = []
    axes_bank: List[dict] = []
    for idx, tbl in enumerate(rom_el.findall("./table")):
        raw_name = tbl.attrib.get("name", "")
        cat = tbl.attrib.get("category", "")
        ttype = tbl.attrib.get("type", "2D")
        st = _norm_storage(tbl.attrib.get("storagetype", "uint16"))
        sx = int(tbl.attrib.get("sizex") or 1)
        sy = int(tbl.attrib.get("sizey") or 1)
        addr = _safe_hex_int(tbl.attrib.get("storageaddress"))
        if addr is None:
            continue
        desc = (tbl.findtext("./description") or "").strip()
        sc_el = tbl.find("./scaling")
        sc_spec = _canonical_scaling_dict(sc_el.attrib if sc_el is not None else None, st)

        count = sx * sy
        dec = _decode_bytes(rom_bytes, addr, count, st)
        if dec is None:
            continue
        raw_bytes, vals = dec
        pay_sha = sha256_bytes(raw_bytes)
        distinct_bytes = len(set(raw_bytes))

        cat_l = cat.lower()
        desc_l = desc.lower()
        name_l = raw_name.lower()
        legacy_m4r_quarantined = ("m4r" in cat_l and "quarantined" in cat_l) or ("quarantine" in desc_l and "m4r" in desc_l)
        is_raw = _is_raw_name(raw_name) or "unresolved dynamic" in cat_l or "constant surfaces" in cat_l or legacy_m4r_quarantined
        if is_raw and _is_raw_scaling(sc_spec):
            authority = "raw_unresolved"
        elif "[sh7058-target]" in name_l or "[sh7058-target" in desc_l:
            authority = "target_verified"
        else:
            authority = "sh7058_consensus"

        child_axes = []
        for ax_idx, ch in enumerate(tbl.findall("./table")):
            ax_name = ch.attrib.get("name", "")
            ax_type = ch.attrib.get("type", "")
            ax_st = _norm_storage(ch.attrib.get("storagetype") or "uint8")
            ax_sx = int(ch.attrib.get("sizex") or 1)
            ax_sy = int(ch.attrib.get("sizey") or 1)
            ax_cnt = ax_sx if "X Axis" in ax_type else ax_sy
            ax_addr = _safe_hex_int(ch.attrib.get("storageaddress"))
            ax_sc_el = ch.find("./scaling")
            ax_sc = _canonical_scaling_dict(ax_sc_el.attrib if ax_sc_el is not None else None, ax_st)
            ax_raw_vals = None
            ax_sha = None
            ax_mono = None
            if ax_addr is not None:
                ax_dec = _decode_bytes(rom_bytes, ax_addr, ax_cnt, ax_st)
                if ax_dec is not None:
                    ax_raw_b, ax_raw_vals = ax_dec
                    ax_sha = sha256_bytes(ax_raw_b)
                    ax_mono = _monotonicity(ax_raw_vals)
            static_vals = [d.text.strip() for d in ch.findall("./data") if d.text is not None]
            role = "axis1" if ("X Axis" in ax_type or (ttype == "2D" and ax_idx == 0)) else "axis2"
            ax_rec = {
                "role": role,
                "axis_type": ax_type,
                "name": ax_name,
                "storagetype": ax_st,
                "count": ax_cnt,
                "address_hex": f"0x{ax_addr:05X}" if ax_addr is not None else None,
                "axis_sha256": ax_sha,
                "raw_values": ax_raw_vals,
                "monotonicity": ax_mono,
                "scaling": ax_sc,
                "static_values": static_vals,
            }
            child_axes.append(ax_rec)
            if ax_sha and not _is_raw_scaling(ax_sc):
                axes_bank.append({
                    "axis_sha256": ax_sha,
                    "storagetype": ax_st,
                    "count": ax_cnt,
                    "raw_values": ax_raw_vals,
                    "monotonicity": ax_mono,
                    "name": _strip_v22_name(ax_name),
                    "scaling": ax_sc,
                    "source_id": "el19a_v22_xml",
                    "source_rom_sha256": rom_sha,
                    "fid": fid,
                    "address_hex": f"0x{ax_addr:05X}",
                    "quarantined_m4r": False,
                    "aspiration_class": "na",
                })

        clean_name = _strip_v22_name(raw_name)
        tables.append({
            "kb_id": f"v22:{idx}:0x{addr:05X}",
            "source_kind": "el19a_v22_xml",
            "source_id": "el19a_v22_xml",
            "source_rom_sha256": rom_sha,
            "fid": fid,
            "rom_code": "EL19A",
            "authority": authority,
            "quarantined_m4r": False,
            "legacy_m4r_quarantined": legacy_m4r_quarantined,
            "excluded_juke": False,
            "aspiration_class": "na",
            "raw_name": raw_name,
            "name": clean_name,
            "category": cat,
            "table_type": ttype,
            "element_type": st,
            "dim1": sx,
            "dim2": sy,
            "byte_length": len(raw_bytes),
            "address": addr,
            "address_hex": f"0x{addr:05X}",
            "payload_sha256": pay_sha,
            "distinct_byte_values": distinct_bytes,
            "raw_scalar_val": vals[0] if (ttype == "1D" and len(vals) == 1) else None,
            "curve_norm16": _normalize_curve_16(vals) if count >= 4 else None,
            "scaling": sc_spec,
            "axes": child_axes,
            "description": desc,
        })
    return tables, axes_bank


def _apply_target_feedback_overlay(
    tables: List[dict],
    axes_bank: List[dict],
    feedback: dict,
    *,
    rom_bytes: bytes,
    target_rom_sha256: str,
    source_xml_sha256: str,
) -> dict:
    """Apply hash-pinned target trace findings to the EL19A source rows."""
    if feedback.get("schema") != "nissan-sh705x-target-feedback-v1":
        raise ValueError(f"Unsupported target feedback schema: {feedback.get('schema')!r}")
    if str(feedback.get("target_rom_sha256") or "").lower() != target_rom_sha256.lower():
        raise ValueError("Target feedback ROM SHA-256 does not match the paired source ROM")
    if str(feedback.get("base_xml_sha256") or "").lower() != source_xml_sha256.lower():
        raise ValueError("Target feedback base XML SHA-256 does not match the paired V22 XML")

    tables_by_addr: Dict[str, List[dict]] = defaultdict(list)
    for table in tables:
        tables_by_addr[str(table.get("address_hex") or "").upper()].append(table)

    seen_table_addrs: Set[str] = set()
    referenced_axes: Set[str] = set()
    for entry in feedback.get("tables") or []:
        addr_hex = str(entry.get("address_hex") or "").upper()
        if not addr_hex or addr_hex in seen_table_addrs:
            raise ValueError(f"Target feedback has a missing or duplicate table address: {addr_hex!r}")
        seen_table_addrs.add(addr_hex)
        matches = tables_by_addr.get(addr_hex) or []
        if len(matches) != 1:
            raise ValueError(f"Target feedback table {addr_hex} does not identify exactly one V22 row")
        table = matches[0]
        expected = entry.get("expected_geometry") or {}
        actual = {
            "element_type": _norm_storage(table.get("element_type")),
            "dim1": int(table.get("dim1") or 1),
            "dim2": int(table.get("dim2") or 1),
        }
        normalized_expected = {
            "element_type": _norm_storage(expected.get("element_type")),
            "dim1": int(expected.get("dim1") or 0),
            "dim2": int(expected.get("dim2") or 0),
        }
        if actual != normalized_expected:
            raise ValueError(
                f"Target feedback geometry mismatch at {addr_hex}: "
                f"expected {normalized_expected}, found {actual}"
            )

        name = str(entry.get("name") or "").strip()
        category = str(entry.get("category") or "").strip()
        description = str(entry.get("description") or "").strip()
        evidence_refs = entry.get("evidence_refs") or []
        if not name or not category or not description or not evidence_refs:
            raise ValueError(f"Target feedback entry {addr_hex} is missing its role or evidence reference")
        if not all(isinstance(ref, str) and ref.strip() for ref in evidence_refs):
            raise ValueError(f"Target feedback entry {addr_hex} has an invalid evidence reference")

        table["name"] = name
        table["category"] = category
        table["description"] = description
        table["authority"] = "target_verified"
        table["scaling"] = dict(DEFAULT_RAW_SCALINGS.get(actual["element_type"], DEFAULT_RAW_SCALINGS["uint16"]))
        table["target_feedback_evidence_refs"] = sorted(set(ref.strip() for ref in evidence_refs))

        row_axes = {
            str(axis.get("address_hex") or "").upper(): axis
            for axis in table.get("axes") or []
            if axis.get("address_hex")
        }
        seen_row_axes: Set[str] = set()
        for axis_entry in entry.get("axes") or []:
            axis_hex = str(axis_entry.get("address_hex") or "").upper()
            axis_name = str(axis_entry.get("name") or "").strip()
            axis_row = row_axes.get(axis_hex)
            if not axis_hex or axis_hex in seen_row_axes or axis_row is None or not axis_name:
                raise ValueError(f"Target feedback table {addr_hex} has an invalid axis override: {axis_hex!r}")
            seen_row_axes.add(axis_hex)
            axis_row["name"] = axis_name
            axis_row["scaling"] = dict(
                DEFAULT_RAW_SCALINGS.get(_norm_storage(axis_row.get("storagetype")), DEFAULT_RAW_SCALINGS["uint16"])
            )
            referenced_axes.add(axis_hex)

    axis_overrides: Dict[str, dict] = {}
    for entry in feedback.get("axis_overrides") or []:
        addr_hex = str(entry.get("address_hex") or "").upper()
        name = str(entry.get("name") or "").strip()
        storage = _norm_storage(entry.get("storagetype") or "uint16")
        count = int(entry.get("count") or 0)
        if not addr_hex or addr_hex in axis_overrides or not name or count <= 0:
            raise ValueError(f"Target feedback has an invalid or duplicate axis override: {addr_hex!r}")
        if addr_hex not in referenced_axes:
            raise ValueError(f"Target feedback axis {addr_hex} is not referenced by a feedback table")
        addr = _safe_hex_int(addr_hex)
        if addr is None or _decode_bytes(rom_bytes, addr, count, storage) is None:
            raise ValueError(f"Target feedback axis {addr_hex} is outside the paired ROM")
        axis_overrides[addr_hex] = {
            "name": name,
            "storagetype": storage,
            "count": count,
            "scaling": dict(DEFAULT_RAW_SCALINGS.get(storage, DEFAULT_RAW_SCALINGS["uint16"])),
            "basis": "target_trace_feedback",
        }

    declared_axis_addrs = {
        str(entry.get("address_hex") or "").upper()
        for entry in feedback.get("axis_overrides") or []
    }
    if declared_axis_addrs != referenced_axes:
        raise ValueError("Target feedback axis overrides must cover every referenced feedback axis exactly")

    axes_bank[:] = [
        axis for axis in axes_bank
        if not (
            str(axis.get("address_hex") or "").upper() in axis_overrides
            and str(axis.get("source_rom_sha256") or "").lower() == target_rom_sha256.lower()
        )
    ]
    return {
        "target_rom_sha256": target_rom_sha256.lower(),
        "base_xml_sha256": source_xml_sha256.lower(),
        "entry_count": len(seen_table_addrs),
        "axis_override_count": len(axis_overrides),
        "axis_overrides": axis_overrides,
    }


def _read_query_domain_rules(crosswalk_tsv: Path) -> List[dict]:
    """Compile verified helper/query RAM domain rules from EL19A_HELPER_AXIS_QUERY_MULTIPLIER_CROSSWALK_V3.tsv."""
    if not crosswalk_tsv.exists():
        return []
    rules: List[dict] = []
    seen = set()
    with crosswalk_tsv.open("r", encoding="utf-8", errors="replace", newline="") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            status = (row.get("query_domain_status") or "").strip().upper()
            if status not in ("DOMAIN_RECORD_AVAILABLE", "PROVEN", "CONSENSUS", "TARGET_VERIFIED"):
                continue
            unit = (row.get("query_domain_unit") or "").strip()
            formula = (row.get("query_domain_formula") or "").strip()
            ram = (row.get("query_ram_addresses") or "").strip()
            step_s = (row.get("helper_axis_multiplier") or "").strip()
            q_width = (row.get("query_width") or "").strip()
            cnt = _safe_hex_int(row.get("axis_count")) if (row.get("axis_count") or "").isdigit() else None
            ax_st = _norm_storage(row.get("axis_storage") or "uint8")
            src_kind = (row.get("axis_source_kind") or "").strip()
            key = (unit, formula, ram, step_s, ax_st, src_kind)
            if key in seen:
                continue
            seen.add(key)
            rules.append({
                "unit": unit,
                "formula": formula,
                "query_ram": ram,
                "helper_multiplier": step_s,
                "query_width": q_width,
                "axis_storage": ax_st,
                "axis_source_kind": src_kind,
                "sample_count": cnt,
            })
    return rules


def _ingest_paired_a2l(
    a2l_path: Path,
    rom_path: Path,
    source_id: str,
    *,
    exclusions: frozenset[str] = frozenset(),
    loader_kind: str = "sh705x",
    source_profile: Optional[dict] = None,
) -> Tuple[List[dict], List[dict]]:
    """Parse a paired A2L and ROM into KB table/scalar/axis records."""
    from tools.romraider_ref_index import parse_a2l_relational
    from tools.sh705x_rom_loader import load_any_rom, parse_nissan_metadata

    if not a2l_path.exists() or not rom_path.exists():
        return [], []
    if loader_kind == "sh705x":
        rom_bytes = load_any_rom(rom_path)

        def _rom_offset(address: int) -> Optional[int]:
            return address if 0 <= address < len(rom_bytes) else None
    elif loader_kind == "ems3110":
        from tools.sh705x_rom_loader import load_ems3110_cal_bytes

        rom_bytes, _loader_meta = load_ems3110_cal_bytes(rom_path.read_bytes())

        def _rom_offset(address: int) -> Optional[int]:
            if 0xA0000000 <= address < 0xA0000000 + len(rom_bytes):
                return address - 0xA0000000
            return address if 0 <= address < len(rom_bytes) else None
    else:
        raise ValueError(f"Unsupported paired A2L ROM loader: {loader_kind!r}")
    meta = parse_nissan_metadata(rom_bytes)
    rom_sha = sha256_bytes(rom_bytes)
    a2l = parse_a2l_relational(a2l_path)
    compu_methods = a2l.get("compu_methods") or {}
    rec_layouts = a2l.get("record_layouts") or {}
    source_domain = dict(source_profile or {})
    source_domain.pop("source_id", None)
    source_domain.pop("preferred_for_identifiers", None)

    axis_pts_by_name: Dict[str, dict] = {}
    axes_bank: List[dict] = []
    for sym in a2l.get("symbols") or []:
        if sym.get("record_kind") != "AXIS_PTS":
            continue
        name = sym.get("name", "")
        addr = sym.get("address")
        if addr is None:
            continue
        data_addr = _rom_offset(int(addr))
        if data_addr is None:
            continue
        layout_name = sym.get("record_layout") or ""
        dtype_hint = sym.get("datatype_hint")
        if not dtype_hint and layout_name.startswith("REC_AXIS_"):
            dtype_hint = layout_name[len("REC_AXIS_"):]
        ax_st = _norm_storage(dtype_hint or "uint16")
        max_pts = int(sym.get("max_points") or 0)
        if max_pts <= 0:
            continue
        layout_rec = rec_layouts.get(layout_name) or {}
        raw_blk = layout_rec.get("raw_block") or ""
        hdr_m = re.search(r"\bNO_AXIS_PTS_X\s+\d+\s+(\S+)", raw_blk)
        if hdr_m:
            hdr_st = _norm_storage(hdr_m.group(1))
            hdr_w = _storage_width(hdr_st)
            hdr_dec = _decode_bytes(rom_bytes, data_addr, 1, hdr_st)
            if hdr_dec is not None and 1 <= hdr_dec[1][0] <= max_pts:
                max_pts = int(hdr_dec[1][0])
            data_addr += hdr_w
        dec = _decode_bytes(rom_bytes, data_addr, max_pts, ax_st)
        if dec is None:
            continue
        ax_raw_b, ax_raw_vals = dec
        ax_sha = sha256_bytes(ax_raw_b)
        cm = compu_methods.get(sym.get("compu_method") or "")
        ax_sc = _scaling_from_a2l_compu(cm, name, ax_st, prefix=source_id)
        ax_info = {
            "name": name,
            "desc": sym.get("desc") or "",
            "address": addr,
            "address_hex": f"0x{addr:05X}",
            "storagetype": ax_st,
            "count": max_pts,
            "axis_sha256": ax_sha,
            "raw_values": ax_raw_vals,
            "monotonicity": _monotonicity(ax_raw_vals),
            "scaling": ax_sc,
            "source_id": source_id,
            "source_rom_sha256": rom_sha,
            "fid": meta.get("fid") or "",
            **source_domain,
        }
        axis_pts_by_name[name] = ax_info
        is_juke_src = "juke" in source_id.lower()
        if not _is_raw_scaling(ax_sc):
            axis_aspiration = (
                source_profile.get("aspiration_class")
                if source_profile and source_profile.get("aspiration_class") in ("na", "fi")
                else "fi" if (is_juke_src or _is_fi_symbol_or_desc(name=ax_info["desc"], symbol=name)) else "na"
            )
            if loader_kind == "sh705x":
                axes_bank.append(dict(
                    ax_info,
                    quarantined_m4r=False,
                    aspiration_class=axis_aspiration,
                ))

    tables: List[dict] = []
    for idx, sym in enumerate(a2l.get("symbols") or []):
        if sym.get("record_kind") != "CHARACTERISTIC":
            continue
        name = sym.get("name", "")
        addr = sym.get("address")
        if addr is None:
            continue
        rom_addr = _rom_offset(int(addr))
        if rom_addr is None:
            continue
        ch_type = (sym.get("char_type") or "").upper()
        ax_descs = sym.get("axes") or []
        dtype_hint = sym.get("datatype_hint") or (rec_layouts.get(sym.get("record_layout") or "", {}).get("fnc_datatype"))
        st = _norm_storage(dtype_hint or "uint16")

        if ch_type == "VALUE":
            dim1, dim2 = 1, 1
            ttype = "1D"
        elif ch_type in ("CURVE", "VAL_BLK") and len(ax_descs) <= 1:
            n_pts = int(ax_descs[0].get("max_points") or 0) if ax_descs else int(sym.get("number") or 0)
            if n_pts <= 0:
                continue
            dim1, dim2 = 1, n_pts
            ttype = "2D"
        elif len(ax_descs) >= 2:
            ax0_pts = int(ax_descs[0].get("max_points") or 0)
            ax1_pts = int(ax_descs[1].get("max_points") or 0)
            if ax0_pts <= 0 or ax1_pts <= 0:
                continue
            dim1, dim2 = ax0_pts, ax1_pts
            ttype = "3D"
        else:
            continue

        count = dim1 * dim2
        dec = _decode_bytes(rom_bytes, rom_addr, count, st)
        if dec is None:
            continue
        raw_b, vals = dec
        pay_sha = sha256_bytes(raw_b)
        distinct_bytes = len(set(raw_b))
        cm = compu_methods.get(sym.get("compu_method") or "")
        sc_spec = _scaling_from_a2l_compu(cm, name, st, prefix=source_id)
        excluded = name in exclusions

        child_axes = []
        for ax_i, ad in enumerate(ax_descs):
            ref = ad.get("axis_pts_ref")
            ax_rec = axis_pts_by_name.get(ref or "")
            role = "axis1" if (ttype == "3D" and ax_i == 0) else ("axis2" if ttype == "3D" else "axis1")
            if ax_rec:
                child_axes.append({
                    "role": role,
                    "axis_type": "X Axis" if role == "axis1" and ttype == "3D" else "Y Axis",
                    "name": ax_rec.get("desc") or ax_rec["name"],
                    "storagetype": ax_rec["storagetype"],
                    "count": ax_rec["count"],
                    "address_hex": ax_rec["address_hex"],
                    "axis_sha256": ax_rec["axis_sha256"],
                    "raw_values": ax_rec["raw_values"],
                    "monotonicity": ax_rec["monotonicity"],
                    "scaling": ax_rec["scaling"],
                    "static_values": [],
                })
            elif ad.get("fix_axis_par"):
                p0, shift, cnt = ad["fix_axis_par"]
                step = 1 << shift
                ax_cm = compu_methods.get(ad.get("compu_method") or "")
                ax_sc = _scaling_from_a2l_compu(ax_cm, ad.get("input_quantity") or f"{name}_ax{ax_i}", "uint16", prefix=source_id)
                child_axes.append({
                    "role": role,
                    "axis_type": "Static X Axis" if (ttype == "3D" and role == "axis1") else "Static Y Axis",
                    "name": ad.get("input_quantity") or f"FixAxis_{ax_i}",
                    "storagetype": "uint16",
                    "count": cnt,
                    "address_hex": None,
                    "axis_sha256": None,
                    "raw_values": [p0 + i * step for i in range(cnt)],
                    "monotonicity": "strictly_increasing",
                    "scaling": ax_sc,
                    "static_values": [str(p0 + i * step) for i in range(cnt)],
                })

        groups = sym.get("groups") or sym.get("functions") or []
        category = groups[0] if groups else f"A2L // {source_id}"
        desc = (sym.get("desc") or "").strip()
        display_name = f"{name} - {desc}" if desc and desc.lower() != name.lower() else name
        is_fi = ("juke" in source_id.lower()) or _is_fi_symbol_or_desc(name=display_name, symbol=name, category=category, desc=desc)
        if source_profile and source_profile.get("aspiration_class") in ("na", "fi"):
            is_fi = source_profile["aspiration_class"] == "fi"

        tables.append({
            "kb_id": f"{source_id}:{idx}:0x{addr:05X}",
            "source_kind": "a2l_paired",
            "source_id": source_id,
            "source_rom_sha256": rom_sha,
            "fid": meta.get("fid") or "",
            "rom_code": source_id,
            "authority": "excluded_juke" if excluded else "paired_donor",
            "quarantined_m4r": False,
            "excluded_juke": excluded,
            "aspiration_class": "fi" if is_fi else "na",
            "raw_name": name,
            "name": display_name,
            "symbol": name,
            "category": category,
            "table_type": ttype,
            "element_type": st,
            "dim1": dim1,
            "dim2": dim2,
            "byte_length": len(raw_b),
            "address": addr,
            "address_hex": f"0x{addr:05X}",
            "payload_sha256": pay_sha,
            "distinct_byte_values": distinct_bytes,
            "raw_scalar_val": vals[0] if (ttype == "1D" and len(vals) == 1) else None,
            "curve_norm16": _normalize_curve_16(vals) if count >= 4 else None,
            "scaling": sc_spec,
            "axes": child_axes,
            "description": desc,
            **source_domain,
        })
    return tables, axes_bank


def _discover_rom_index(repo_root: Path) -> Tuple[Dict[str, Tuple[Path, bytes, dict]], Dict[str, Tuple[Path, bytes, dict]]]:
    """Discover decoded SH705x ROMs on disk indexed by FID and normalized ROM code."""
    from tools.sh705x_rom_loader import load_any_rom, parse_nissan_metadata
    import zipfile

    by_fid: Dict[str, Tuple[Path, bytes, dict]] = {}
    by_code: Dict[str, Tuple[Path, bytes, dict]] = {}
    candidate_paths: List[Path] = []
    for base_dir in (repo_root, repo_root / "EVIDENCE", repo_root / "upload"):
        if not base_dir.exists():
            continue
        iter_paths = base_dir.glob("*") if base_dir == repo_root else base_dir.rglob("*")
        for p in sorted(iter_paths):
            if p.is_file() and p.suffix.lower() in (".bin", ".dat", ".s19", ".hex", ".osirisrom"):
                candidate_paths.append(p)
            elif p.is_file() and p.suffix.lower() == ".zip" and "def" not in p.name.lower():
                try:
                    with zipfile.ZipFile(p) as zf:
                        for mem in zf.namelist():
                            if mem.lower().endswith((".bin", ".dat", ".s19", ".hex", ".osirisrom")):
                                candidate_paths.append(Path(f"{p}!{mem}"))
                except Exception:
                    pass

    # Filter out M4R/renault EMS3110 or giant files that aren't Nissan SH705x
    seen_shas = set()
    for p in candidate_paths:
        s_low = str(p).lower()
        if "renault" in s_low or "ems31" in s_low or "tuning wizard" in s_low or "ecu_id" in s_low:
            continue
        try:
            rom_b = load_any_rom(p)
        except Exception:
            continue
        if len(rom_b) not in (262144, 524288, 786432, 1048576, 1572864, 2097152):
            continue
        meta = parse_nissan_metadata(rom_b)
        fid = (meta.get("fid") or "").strip().upper()
        if not fid:
            continue
        sha = sha256_bytes(rom_b)
        if sha in seen_shas:
            continue
        seen_shas.add(sha)
        by_fid.setdefault(fid, (p, rom_b, meta))
        # Also extract ROM code hints from filename (e.g. 350Z_CF44C_stock.bin -> CF44C, 23710-EL13A -> EL13A)
        stem = p.name.split("!")[-1]
        for tok in re.findall(r"\b([0-9A-Z]{5})\b", stem.upper()):
            if tok not in ("SH705", "SH708", " stock"):
                by_code.setdefault(tok, (p, rom_b, meta))
    return by_fid, by_code


def _ingest_linked_xml_corpus(
    repo_root: Path,
    roms_by_fid: Dict[str, Tuple[Path, bytes, dict]],
    roms_by_code: Dict[str, Tuple[Path, bytes, dict]],
    *,
    fi_codes: Set[str] = frozenset(),
) -> Tuple[List[dict], List[dict], Dict[str, dict]]:
    """Collect RomRaider XMLs, resolve inheritance + global scaling names, and extract paired payloads."""
    from tools.romraider_ref_index import collect_xml_documents, resolve_xml_inheritance

    xml_inputs: List[Path] = []
    for p in (
        repo_root / "EVIDENCE" / "NissanDefs-master.zip",
        repo_root / "EVIDENCE" / "NissanDefinitions-master.zip",
        repo_root / "EVIDENCE",
    ):
        if p.exists():
            xml_inputs.append(p)
    docs = collect_xml_documents(xml_inputs, resolve_inheritance=False)
    resolve_xml_inheritance(docs)

    # Merge global scaling specs across all docs (non-raw preferred)
    global_scalings: Dict[str, dict] = {}
    for d in docs:
        if d.get("status") != "ok":
            continue
        for sname, sc in (d.get("scalings") or {}).items():
            if not sname:
                continue
            prev = global_scalings.get(sname)
            if prev is None or (_is_raw_scaling(prev) and not _is_raw_scaling(sc)):
                global_scalings[sname] = dict(sc)

    tables: List[dict] = []
    axes_bank: List[dict] = []

    for d in docs:
        if d.get("status") != "ok":
            continue
        # Skip generated preview/fragment/EL19A_V22 (already ingested cleanly with exact provenance)
        src_str = f"{d.get('source_path', '')}::{d.get('archive_member') or ''}"
        if "EL19A_SH7058_tunable_v22" in src_str or "PREVIEW" in src_str or "EL19A_XML_PREVIEW" in src_str:
            continue
        rid = d.get("romid") or {}
        ecuid = (rid.get("ecuid") or "").strip().upper()
        xmlid = (rid.get("xmlid") or "").strip().upper()
        internalid = (rid.get("internalidstring") or "").strip().upper()
        caseid = (rid.get("caseid") or "").strip().upper()

        # Find linked ROM binary ONLY if internalidaddress/internalidstring or exact ROM code matches (never match shared caseid alone!)
        linked_rom = None
        iaddr = _safe_hex_int(rid.get("internalidaddress"))
        if iid := (rid.get("internalidstring") or "").strip():
            iid_b = iid.encode("ascii", errors="ignore")
            if iaddr is not None and iid_b:
                for _fid, tup in roms_by_fid.items():
                    rb = tup[1]
                    if iaddr + len(iid_b) <= len(rb) and rb[iaddr:iaddr + len(iid_b)] == iid_b:
                        linked_rom = tup
                        break
        if linked_rom is None:
            for key in (internalid, xmlid, ecuid):
                cands = [key] if key else []
                if len(key) == 6 and key[0].isdigit():
                    cands.append(key[1:])
                for ck in cands:
                    if ck in roms_by_code:
                        cand_tup = roms_by_code[ck]
                        # Double check against internalidaddress if declared in XML
                        if iaddr is not None and internalid:
                            cb = cand_tup[1]
                            ib = internalid.encode("ascii", errors="ignore")
                            if iaddr + len(ib) <= len(cb) and cb[iaddr:iaddr + len(ib)] != ib:
                                continue
                        linked_rom = cand_tup
                        break
                if linked_rom is not None:
                    break

        src_str = f"{d.get('source_path', '')}::{d.get('archive_member') or ''}"
        if "WO65324" in src_str:
            continue

        rom_bytes = linked_rom[1] if linked_rom is not None else None
        rom_sha = sha256_bytes(rom_bytes) if rom_bytes is not None else ""
        fid = (linked_rom[2].get("fid") or "") if linked_rom is not None else ""
        doc_scalings = d.get("scalings") or {}

        for tbl in d.get("tables") or []:
            addr = tbl.get("storageaddress")
            if addr is None:
                continue
            name = (tbl.get("name") or "").strip()
            if not name or _is_raw_name(name):
                continue
            st = _norm_storage(tbl.get("storagetype") or "uint16")
            sx = int(tbl.get("sizex") or 1)
            sy = int(tbl.get("sizey") or 1)
            ttype = (tbl.get("type") or ("3D" if (sx > 1 and sy > 1) else ("1D" if (sx * sy == 1 and not tbl.get("axes")) else "2D"))).strip()
            sc_name = (tbl.get("scaling") or "").strip()
            sc_raw = doc_scalings.get(sc_name) or global_scalings.get(sc_name)
            if not sc_raw and (tbl.get("scaling_units") or tbl.get("scaling_expression")):
                sc_raw = {
                    "name": sc_name or f"XML_{_norm_storage(st)}",
                    "units": tbl.get("scaling_units") or "raw",
                    "expression": tbl.get("scaling_expression") or "x",
                    "to_byte": "x",
                    "format": "0.0",
                    "fineincrement": "1",
                    "coarseincrement": "5",
                    "storagetype": st,
                    "endian": "big",
                }
            sc_spec = _canonical_scaling_dict(sc_raw, st)

            pay_sha = None
            distinct_bytes = None
            curve16 = None
            raw_scalar_val = None
            if rom_bytes is not None:
                dec = _decode_bytes(rom_bytes, addr, sx * sy, st)
                if dec is not None:
                    raw_b, vals = dec
                    pay_sha = sha256_bytes(raw_b)
                    distinct_bytes = len(set(raw_b))
                    curve16 = _normalize_curve_16(vals) if sx * sy >= 4 else None
                    if ttype == "1D" and len(vals) == 1:
                        raw_scalar_val = vals[0]

            child_axes = []
            for ax_i, ax in enumerate(tbl.get("axes") or []):
                ax_type = ax.get("type") or ""
                ax_st = _norm_storage(ax.get("storagetype") or "uint16")
                ax_sx = ax.get("sizex")
                ax_sy = ax.get("sizey")
                ax_cnt = int(ax_sx if ("X Axis" in ax_type and ax_sx) else (ax_sy or ax_sx or (sx if "X Axis" in ax_type else sy)))
                ax_addr = ax.get("storageaddress")
                ax_sc_name = (ax.get("scaling") or "").strip()
                ax_sc = _canonical_scaling_dict(doc_scalings.get(ax_sc_name) or global_scalings.get(ax_sc_name), ax_st)
                ax_sha = None
                ax_raw_vals = None
                ax_mono = None
                if rom_bytes is not None and ax_addr is not None and ax_cnt > 0:
                    ax_dec = _decode_bytes(rom_bytes, ax_addr, ax_cnt, ax_st)
                    if ax_dec is not None:
                        ax_raw_b, ax_raw_vals = ax_dec
                        ax_sha = sha256_bytes(ax_raw_b)
                        ax_mono = _monotonicity(ax_raw_vals)
                role = "axis1" if ("X Axis" in ax_type or (ttype == "2D" and ax_i == 0)) else "axis2"
                ax_name = (ax.get("name") or "").strip()
                child_axes.append({
                    "role": role,
                    "axis_type": ax_type,
                    "name": ax_name,
                    "storagetype": ax_st,
                    "count": ax_cnt,
                    "address_hex": f"0x{ax_addr:05X}" if ax_addr is not None else None,
                    "axis_sha256": ax_sha,
                    "raw_values": ax_raw_vals,
                    "monotonicity": ax_mono,
                    "scaling": ax_sc,
                    "static_values": ax.get("static_values") or [],
                })
                doc_is_fi = (
                    (xmlid in fi_codes)
                    or (internalid in fi_codes)
                    or (ecuid in fi_codes)
                    or (fid.upper() in fi_codes)
                    or any(k in src_str.upper() for k in ("MR16DDT", "VR38", "GT-R", "GTR", "R35", "TURBO"))
                )
                tbl_is_fi = doc_is_fi or _is_fi_symbol_or_desc(name=ax_name, category=tbl.get("category") or "")
                if ax_sha and not _is_raw_scaling(ax_sc) and ax_name:
                    axes_bank.append({
                        "axis_sha256": ax_sha,
                        "storagetype": ax_st,
                        "count": ax_cnt,
                        "raw_values": ax_raw_vals,
                        "monotonicity": ax_mono,
                        "name": ax_name,
                        "scaling": ax_sc,
                        "source_id": d["doc_id"],
                        "source_rom_sha256": rom_sha,
                        "fid": fid or ecuid or internalid,
                        "address_hex": f"0x{ax_addr:05X}",
                        "quarantined_m4r": False,
                        "aspiration_class": "fi" if tbl_is_fi else "na",
                    })

            if pay_sha is None:
                continue  # keep payload-verified corpus concise & high precision
            tbl_fi = (
                (xmlid in fi_codes)
                or (internalid in fi_codes)
                or (ecuid in fi_codes)
                or (fid.upper() in fi_codes)
                or any(k in src_str.upper() for k in ("MR16DDT", "VR38", "GT-R", "GTR", "R35", "TURBO"))
                or _is_fi_symbol_or_desc(name=name, category=tbl.get("category") or "")
            )
            tables.append({
                "kb_id": f"{d['doc_id']}:{tbl.get('table_index')}:0x{addr:05X}",
                "source_kind": "romraider_xml_paired",
                "source_id": d["doc_id"],
                "source_rom_sha256": rom_sha,
                "fid": fid or ecuid or internalid,
                "rom_code": xmlid or internalid or ecuid,
                "authority": "paired_donor",
                "quarantined_m4r": False,
                "excluded_juke": False,
                "aspiration_class": "fi" if tbl_fi else "na",
                "raw_name": name,
                "name": name,
                "category": tbl.get("category") or "",
                "table_type": ttype,
                "element_type": st,
                "dim1": sx,
                "dim2": sy,
                "byte_length": sx * sy * _storage_width(st),
                "address": addr,
                "address_hex": f"0x{addr:05X}",
                "payload_sha256": pay_sha,
                "distinct_byte_values": distinct_bytes,
                "raw_scalar_val": raw_scalar_val,
                "curve_norm16": curve16,
                "scaling": sc_spec,
                "axes": child_axes,
                "description": "",
            })
    return tables, axes_bank, global_scalings


def _consolidate_axis_vectors(axes_bank: List[dict]) -> Dict[str, dict]:
    """Group exact axis breakpoint vectors by `<sha256>:<storagetype>:<count>` and derive consensus."""
    grouped: Dict[str, List[dict]] = defaultdict(list)
    for ax in axes_bank:
        key = f"{ax['axis_sha256']}:{ax['storagetype']}:{ax['count']}"
        grouped[key].append(ax)

    out: Dict[str, dict] = {}
    for key, items in sorted(grouped.items()):
        # Group by scaling signature (units + expression)
        by_sc: Dict[Tuple[str, str], List[dict]] = defaultdict(list)
        for it in items:
            sc = it.get("scaling") or {}
            by_sc[(str(sc.get("units") or ""), str(sc.get("expression") or ""))].append(it)
        sources = sorted({it["source_id"] for it in items})
        roms = sorted({it.get("source_rom_sha256") for it in items if it.get("source_rom_sha256")})
        non_fi_items = [it for it in items if it.get("aspiration_class") != "fi"]
        fi_only = len(non_fi_items) == 0
        best_sig = max(by_sc.items(), key=lambda kv: len(kv[1]))
        rep = best_sig[1][0]
        # Prefer V22 naming/scaling when available in best cluster
        for cand in best_sig[1]:
            if cand["source_id"] == "el19a_v22_xml":
                rep = cand
                break
        consensus = (len(by_sc) == 1) and (len(roms) >= 2 or rep["source_id"] == "el19a_v22_xml")
        out[key] = {
            "key": key,
            "axis_sha256": rep["axis_sha256"],
            "storagetype": rep["storagetype"],
            "count": rep["count"],
            "raw_values": rep["raw_values"],
            "monotonicity": rep["monotonicity"],
            "name": rep["name"],
            "scaling": rep["scaling"],
            "consensus": consensus,
            "conflict": len(by_sc) > 1,
            "distinct_rom_count": len(roms),
            "sources": sources,
            "fi_only": fi_only,
        }
    return out


def _load_v4y713_cross_family_axes(repo_root: Path) -> Dict[Tuple[str, str], Set[str]]:
    """Load exact-physical-axis agreements between V4Y713 and V6-RFCC / JUKE-RFCC."""
    out: Dict[Tuple[str, str], Set[str]] = defaultdict(set)
    for fname, family_tag in (
        ("v4y713_v6_exact_physical_axis_crosswalk_v1.tsv.gz", "V6-RFCC"),
        ("v4y713_juke_exact_physical_axis_crosswalk_v1.tsv.gz", "JUKE-RFCC"),
    ):
        cw = repo_root / "EVIDENCE" / "V4Y713_DONOR_INGEST" / fname
        if not cw.exists():
            continue
        with gzip.open(cw, "rt", encoding="utf-8", errors="replace", newline="") as fh:
            for row in csv.DictReader(fh, delimiter="\t"):
                if (row.get("match_class") or "") != "EXACT_PHYSICAL_VECTOR_AND_UNIT_AND_POINT_COUNT":
                    continue
                ch = (row.get("v4y713_characteristic") or "").strip()
                ax_idx = (row.get("v4y713_axis_index") or "").strip()
                if ch and ax_idx:
                    out[(ch, ax_idx)].add(family_tag)
    return out


def _canon_dims(dim1: Any, dim2: Any) -> Tuple[int, int]:
    """Normalize 2D vectors (1xN and Nx1 -> Nx1) while preserving true 3D MxN orientation."""
    d1 = int(dim1 or 1)
    d2 = int(dim2 or 1)
    if d1 == 1 and d2 > 1:
        return (d2, 1)
    if d2 == 1 and d1 > 1:
        return (d1, 1)
    return (d1, d2)


def _build_kb_exemplar_functions(
    paired_sources: Sequence[Tuple[str, Path, List[dict]]],
) -> List[dict]:
    """Scan verified/paired source ROMs cleanly to build reusable function-role exemplar profiles."""
    from lib.romtool.exemplar_templates import _catalogue_profiles
    from tools.sh7058_cross_rom_scanner import build_scan_export, discover_helpers, extract_calls
    from tools.sh705x_discovery_v2 import to_per_address_catalogue
    from tools.sh705x_rom_loader import load_any_rom

    exemplars: List[dict] = []
    for source_id, rom_path, def_entries in paired_sources:
        if not rom_path.exists():
            continue
        by_addr: Dict[int, dict] = {}
        for d in def_entries:
            if d.get("excluded_juke"):
                continue
            if d.get("authority") == "raw_unresolved" or d.get("table_type") == "1D":
                continue
            addr = d.get("address")
            if addr is not None and addr not in by_addr:
                by_addr[int(addr)] = d
        if not by_addr:
            continue

        rom_bytes = load_any_rom(rom_path)
        helpers = discover_helpers(rom_bytes)
        calls = extract_calls(rom_bytes, helpers)
        scan_doc = build_scan_export(str(rom_path), rom_bytes, helpers, calls)
        catalogue = to_per_address_catalogue(scan_doc)
        profiles = _catalogue_profiles(catalogue, source_path=rom_path.name)
        for prof in profiles:
            annotated_slots = []
            has_def = False
            for slot in prof.get("slots") or []:
                base = slot.get("base")
                defn = by_addr.get(base) if base is not None else None
                c_dim = _canon_dims(slot.get("dim1"), slot.get("dim2"))
                slot_rec = {
                    "slot": slot["slot"],
                    "feature": slot["feature"],
                    "dim1": c_dim[0],
                    "dim2": c_dim[1],
                    "element_type": slot.get("element_type") or "",
                    "axis1_type": slot.get("axis1_type") or "",
                    "axis2_type": slot.get("axis2_type") or "",
                }
                if defn is not None and (
                    _canon_dims(defn["dim1"], defn["dim2"]) == c_dim
                    and _norm_storage(defn["element_type"]) == _norm_storage(slot.get("element_type"))
                ):
                    has_def = True
                    slot_rec["definition"] = {
                        "name": defn["name"],
                        "symbol": defn.get("symbol") or "",
                        "category": defn.get("category") or "",
                        "authority": defn.get("authority") or "",
                        "aspiration_class": defn.get("aspiration_class") or "na",
                        "scaling": defn.get("scaling"),
                        "axes": [
                            {
                                "role": ax.get("role"),
                                "name": ax.get("name"),
                                "scaling": ax.get("scaling"),
                            }
                            for ax in (defn.get("axes") or [])
                            if not _is_raw_scaling(ax.get("scaling"))
                        ],
                    }
                annotated_slots.append(slot_rec)
            if not has_def:
                continue
            exemplars.append({
                "source_id": source_id,
                "rom_sha256": prof["rom_sha256"],
                "processor_profile": prof["processor_profile"],
                "function_start": prof["function_start"],
                "signature": prof["signature"],
                "signature_sha256": prof["signature_sha256"],
                "aspiration_class": "fi" if "juke" in source_id.lower() else "na",
                "slots": annotated_slots,
            })
    exemplars.sort(key=lambda r: (r["source_id"], r["function_start"]))
    return exemplars


def build_nissan_kb(
    repo_root: Path | str = ".",
    *,
    include_paired_xml_roms: bool = True,
    include_a2l_pairs: bool = True,
    include_exemplar_functions: bool = True,
    include_template_library: bool = True,
) -> dict:
    """Compile the complete Nissan SH705x Calibration Knowledge Base from disk sources."""
    root = Path(repo_root).resolve()
    from tools.sh705x_rom_loader import load_any_rom

    all_tables: List[dict] = []
    all_axes: List[dict] = []
    source_manifest: List[dict] = []
    exemplar_inputs: List[Tuple[str, Path, List[dict]]] = []
    vehicle_identity_index = _load_vehicle_identity_index(root)
    target_feedback = None
    template_library = None
    template_library_dir = root / NISSAN_TEMPLATE_LIBRARY_PATH
    if include_template_library and template_library_dir.exists():
        template_library = load_nissan_template_library(template_library_dir)
        source_manifest.append({
            "source_id": "nissan_template_library_v0_1",
            "manifest_sha256": template_library["manifest_sha256"],
            "counts": dict(template_library["counts"]),
        })

    # 1. EL19A V22 Verified & Consensus Corpus
    v22_xml = root / "CALIBRATIONS" / "EL19A_SH7058_tunable_v22.xml"
    versa_candidates = [root / "VERSA f501.bin", root / "EVIDENCE" / "VERSA f501.bin"]
    versa_path = next((p for p in versa_candidates if p.exists()), None)
    feedback_path = root / EL19A_TARGET_FEEDBACK_PATH
    if feedback_path.exists() and (not v22_xml.exists() or versa_path is None):
        raise ValueError(f"Target feedback requires its paired V22 XML and ROM: {feedback_path}")
    if v22_xml.exists() and versa_path is not None:
        versa_bytes = load_any_rom(versa_path)
        v22_tables, v22_axes = _read_v22_xml_entries(v22_xml, versa_bytes)
        if feedback_path.exists():
            feedback_bytes = feedback_path.read_bytes()
            feedback_doc = json.loads(feedback_bytes.decode("utf-8"))
            target_feedback = _apply_target_feedback_overlay(
                v22_tables,
                v22_axes,
                feedback_doc,
                rom_bytes=versa_bytes,
                target_rom_sha256=sha256_bytes(versa_bytes),
                source_xml_sha256=sha256_bytes(v22_xml.read_bytes()),
            )
            target_feedback.update({
                "source_id": "el19a_target_feedback_v1",
                "path": str(feedback_path.relative_to(root)),
                "source_sha256": sha256_bytes(feedback_bytes),
            })
            source_manifest.append({
                "source_id": target_feedback["source_id"],
                "path": target_feedback["path"],
                "sha256": target_feedback["source_sha256"],
                "target_rom_sha256": target_feedback["target_rom_sha256"],
                "entry_count": target_feedback["entry_count"],
                "axis_override_count": target_feedback["axis_override_count"],
            })
        all_tables.extend(v22_tables)
        all_axes.extend(v22_axes)
        exemplar_inputs.append(("el19a_v22_xml", versa_path, v22_tables))
        source_manifest.append({
            "source_id": "el19a_v22_xml",
            "xml_path": str(v22_xml.relative_to(root)),
            "rom_path": str(versa_path.relative_to(root)),
            "rom_sha256": sha256_bytes(versa_bytes),
            "table_count": len(v22_tables),
            "axis_count": len(v22_axes),
        })

    # 2. Query-domain crosswalk rules
    cw_v3 = root / "EVIDENCE" / "EL19A_HELPER_AXIS_QUERY_MULTIPLIER_CROSSWALK_V3.tsv"
    query_domain_rules = _read_query_domain_rules(cw_v3)

    # 3. Paired A2L + ROM corpora
    v4y_cross_axes = _load_v4y713_cross_family_axes(root)
    if include_a2l_pairs:
        pairs = [
            (
                "juke_sh7058_a2l",
                root / "EVIDENCE" / "RFCC_2XHK19BDF1.a2l",
                root / "EVIDENCE" / "side project" / "9APCTDEM06.s19",
                JUKE_SEMANTIC_TRANSFER_EXCLUSIONS,
                "sh705x",
                _engine_profile("MR16DDT", model="Juke", aspiration_class="fi", processor_profile="SH7058"),
                True,
            ),
            (
                "v4y713_sh7058_a2l",
                root / "upload" / "4y713" / "64811000p2_m.a2l",
                root / "upload" / "4y713" / "64810223F121200000.s19",
                frozenset(),
                "sh705x",
                _engine_profile("HR16DE", model="V4Y713", aspiration_class="na", processor_profile="SH7058"),
                True,
            ),
            (
                "m4r_ems3110_rd9a",
                root / "EVIDENCE" / "renault new" / "m4r" / "RD9A0200_INV.A2L",
                root / "EVIDENCE" / "renault new" / "m4r" / "D9A0201653_DOSMOT.S19",
                frozenset(),
                "ems3110",
                _engine_profile(
                    "M4R",
                    model="M4R",
                    aspiration_class="na",
                    processor_profile="EMS3110",
                    preferred_for_identifiers=["EL19A"],
                ),
                False,
            ),
            (
                "m4r_ems3110_rd96",
                root / "EVIDENCE" / "renault new" / "m4r" / "m4r_2" / "RD96C000_INV.A2L",
                root / "EVIDENCE" / "renault new" / "m4r" / "m4r_2" / "D96C002553_B_ED_2.S19",
                frozenset(),
                "ems3110",
                _engine_profile(
                    "M4R",
                    model="M4R",
                    aspiration_class="na",
                    processor_profile="EMS3110",
                    preferred_for_identifiers=["EL19A"],
                ),
                False,
            ),
        ]
        for src_id, a2l_p, rom_p, excl, loader_kind, source_profile, function_exemplar in pairs:
            if not a2l_p.exists():
                for alt_dir in (
                    root / "upload" / "4y713",
                    root / "EVIDENCE" / "side project",
                    root / "EVIDENCE",
                    root / "EVIDENCE" / "renault new" / "m4r",
                ):
                    if (alt_dir / a2l_p.name).exists():
                        a2l_p = alt_dir / a2l_p.name
                        break
            if not rom_p.exists():
                for alt_dir in (
                    root / "upload" / "4y713",
                    root / "EVIDENCE" / "side project",
                    root / "EVIDENCE",
                    root / "EVIDENCE" / "renault new" / "m4r",
                    root / "EVIDENCE" / "renault new" / "m4r" / "m4r_2",
                ):
                    if (alt_dir / rom_p.name).exists():
                        rom_p = alt_dir / rom_p.name
                        break
            if a2l_p.exists() and rom_p.exists():
                t_rows, ax_rows = _ingest_paired_a2l(
                    a2l_p,
                    rom_p,
                    src_id,
                    exclusions=excl,
                    loader_kind=loader_kind,
                    source_profile=source_profile,
                )
                if src_id == "v4y713_sh7058_a2l" and v4y_cross_axes:
                    for t in t_rows:
                        sym = t.get("symbol") or ""
                        for ax_i, ax in enumerate(t.get("axes") or []):
                            fams = v4y_cross_axes.get((sym, str(ax_i)))
                            if fams and ax.get("axis_sha256") and not _is_raw_scaling(ax.get("scaling")):
                                ax["cross_family_sources"] = sorted(fams)
                                for fam in fams:
                                    all_axes.append({
                                        "axis_sha256": ax["axis_sha256"],
                                        "storagetype": ax["storagetype"],
                                        "count": ax["count"],
                                        "raw_values": ax["raw_values"],
                                        "monotonicity": ax["monotonicity"],
                                        "name": ax["name"],
                                        "scaling": ax["scaling"],
                                        "source_id": fam,
                                        "source_rom_sha256": f"crosswalk:{fam}",
                                        "fid": fam,
                                        "address_hex": ax.get("address_hex"),
                                        "quarantined_m4r": False,
                                        "aspiration_class": "fi" if fam == "JUKE-RFCC" else "na",
                                    })
                all_tables.extend(t_rows)
                all_axes.extend(ax_rows)
                if function_exemplar:
                    exemplar_inputs.append((src_id, rom_p, t_rows))
                source_manifest.append({
                    "source_id": src_id,
                    "a2l_path": str(a2l_p.relative_to(root)),
                    "rom_path": str(rom_p.relative_to(root)),
                    "table_count": len(t_rows),
                    "axis_count": len(ax_rows),
                    "engine_code": source_profile.get("engine_code"),
                    "engine_family": source_profile.get("engine_family"),
                    "aspiration_class": source_profile.get("aspiration_class"),
                    "processor_profile": source_profile.get("processor_profile"),
                    "function_exemplar": function_exemplar,
                })

    aspiration_index = _load_aspiration_rom_index(root)
    fi_codes = set(aspiration_index.get("fi_codes") or ())

    # 4. Linked RomRaider XML + ROM corpus & scaling library
    global_scalings: Dict[str, dict] = {}
    if include_paired_xml_roms:
        roms_by_fid, roms_by_code = _discover_rom_index(root)
        xml_tables, xml_axes, global_scalings = _ingest_linked_xml_corpus(
            root, roms_by_fid, roms_by_code, fi_codes=fi_codes
        )
        all_tables.extend(xml_tables)
        all_axes.extend(xml_axes)
        source_manifest.append({
            "source_id": "linked_romraider_xml_corpus",
            "matched_rom_fids": len(roms_by_fid),
            "table_count": len(xml_tables),
            "axis_count": len(xml_axes),
            "global_scaling_count": len(global_scalings),
        })

    axis_vectors = _consolidate_axis_vectors(all_axes)
    exemplar_functions = _build_kb_exemplar_functions(exemplar_inputs) if include_exemplar_functions else []
    source_profiles_by_rom_sha256: Dict[str, dict] = {}
    source_profiles_by_id: Dict[str, dict] = {}
    for table in all_tables:
        source_id = str(table.get("source_id") or "")
        profile = _engine_profile(
            str(table.get("engine_code") or ""),
            model=str(table.get("model") or ""),
            vehicle_year=str(table.get("vehicle_year") or ""),
            aspiration_class=str(table.get("aspiration_class") or ""),
            processor_profile=str(table.get("processor_profile") or ""),
        ) if table.get("engine_code") else _resolve_vehicle_profile(
            (table.get(key) for key in ("fid", "rom_code", "source_id")),
            vehicle_identity_index,
        )
        if source_id.startswith("m4r_ems3110_"):
            profile["preferred_for_identifiers"] = ["EL19A"]
        profile["source_id"] = source_id
        profile["source_rom_sha256"] = str(table.get("source_rom_sha256") or "").lower()
        source_profiles_by_id.setdefault(source_id, profile)
        if profile["source_rom_sha256"]:
            source_profiles_by_rom_sha256.setdefault(profile["source_rom_sha256"], profile)

    for function in exemplar_functions:
        profile = source_profiles_by_rom_sha256.get(str(function.get("rom_sha256") or "").lower())
        if profile:
            function.update({
                key: value
                for key, value in profile.items()
                if key not in ("source_id", "source_rom_sha256")
            })

    # Sort canonically for deterministic output
    all_tables.sort(key=lambda r: (r["source_kind"], r["source_id"], r["address"], r["kb_id"]))
    body = {
        "schema": NISSAN_KB_SCHEMA,
        "version": NISSAN_KB_VERSION,
        "sources": source_manifest,
        "summary": {
            "total_table_entries": len(all_tables),
            "nontrivial_table_entries": sum(1 for t in all_tables if (t.get("distinct_byte_values") or 0) >= 4),
            "scalar_entries": sum(1 for t in all_tables if t.get("table_type") == "1D"),
            "unique_axis_vectors": len(axis_vectors),
            "consensus_axis_vectors": sum(1 for a in axis_vectors.values() if a.get("consensus")),
            "query_domain_rule_count": len(query_domain_rules),
            "exemplar_function_count": len(exemplar_functions),
            "global_scaling_count": len(global_scalings),
            "m4r_quarantined_entries": 0,
            "fi_separated_entries": sum(1 for t in all_tables if t.get("aspiration_class") == "fi"),
        },
        "aspiration_index": aspiration_index,
        "vehicle_identity_index": vehicle_identity_index,
        "source_profiles_by_rom_sha256": source_profiles_by_rom_sha256,
        "source_profiles_by_id": source_profiles_by_id,
        "exemplar_source_profiles": sorted(
            source_profiles_by_rom_sha256.values(),
            key=lambda row: (row.get("engine_code") or "", row.get("source_id") or "", row.get("source_rom_sha256") or ""),
        ),
        "domain_scalings": CANONICAL_DOMAIN_SCALINGS,
        "global_xml_scalings": {
            k: _canonical_scaling_dict(v, str(v.get("storagetype") or "uint16"))
            for k, v in sorted(global_scalings.items())
            if not _is_raw_scaling(v)
        },
        "query_domain_rules": query_domain_rules,
        "axis_vectors": axis_vectors,
        "exemplar_functions": exemplar_functions,
        "target_feedback": target_feedback,
        "tables": all_tables,
        "quarantine_rules": {
            "m4r_quarantine_lifted": True,
            "juke_na_fi_separation": True,
            "juke_exclusions": sorted(JUKE_SEMANTIC_TRANSFER_EXCLUSIONS),
            "juke_fi_specific_symbols": sorted(JUKE_FI_SPECIFIC_SYMBOLS),
        },
    }
    if template_library is not None:
        body["template_library"] = template_library
        body["summary"]["template_library_counts"] = dict(template_library["counts"])
    body["deterministic_id"] = hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    return body


def save_nissan_kb(kb: dict, path: Path | str) -> Path:
    out_p = Path(path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    raw_bytes = (json.dumps(kb, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")
    tmp = out_p.with_suffix(out_p.suffix + ".tmp")
    if out_p.suffix.lower() == ".gz":
        with tmp.open("wb") as f:
            with gzip.GzipFile(filename="", mode="wb", fileobj=f, compresslevel=6, mtime=0) as gz:
                gz.write(raw_bytes)
    else:
        tmp.write_bytes(raw_bytes)
    tmp.replace(out_p)
    return out_p


def load_nissan_kb(path: Path | str) -> dict:
    p = Path(path)
    if p.suffix.lower() == ".gz":
        with gzip.open(p, "rt", encoding="utf-8") as f:
            doc = json.load(f)
    else:
        doc = json.loads(p.read_text(encoding="utf-8"))
    if doc.get("schema") != NISSAN_KB_SCHEMA:
        raise ValueError(f"Unsupported Nissan KB schema: {doc.get('schema')!r}")
    return doc


def _shape_key(dim1: int, dim2: int, elem_type: str) -> str:
    return f"{int(dim1)}x{int(dim2)}:{_norm_storage(elem_type)}"


def _canonical_table_cluster_name(entries: List[dict]) -> str:
    """Prefer target-verified names, then the closest source and existing source-kind order."""
    order = {"el19a_v22_xml": 0, "romraider_xml_paired": 1, "a2l_paired": 2}
    best = min(entries, key=lambda e: (
        0 if e.get("authority") == "target_verified" else 1,
        -float(e.get("exemplar_similarity_score") or 0.0),
        order.get(e.get("source_kind", ""), 9),
        len(e.get("name", "")),
    ))
    return best["name"]


def _best_scaling_from_entries(entries: List[dict]) -> Optional[dict]:
    non_raw = [e for e in entries if not _is_raw_scaling(e.get("scaling"))]
    if not non_raw:
        return None
    order = {"el19a_v22_xml": 0, "romraider_xml_paired": 1, "a2l_paired": 2}
    best = min(non_raw, key=lambda e: (
        0 if e.get("authority") == "target_verified" else 1,
        -float(e.get("exemplar_similarity_score") or 0.0),
        order.get(e.get("source_kind", ""), 9),
    ))
    return dict(best["scaling"])


def _ranked_source_evidence(entries: Iterable[Mapping[str, Any]]) -> List[dict]:
    ranked: Dict[str, dict] = {}
    for entry in entries:
        sha = str(entry.get("source_rom_sha256") or "")
        key = sha or str(entry.get("source_id") or "")
        if not key:
            continue
        item = {
            "source_id": entry.get("source_id"),
            "source_rom_sha256": sha or None,
            "engine_code": entry.get("engine_code"),
            "engine_family": entry.get("engine_family"),
            "similarity_score": float(entry.get("exemplar_similarity_score") or 0.0),
            "curated_affinity": bool(entry.get("exemplar_curated_affinity")),
            "similarity_reasons": list(entry.get("exemplar_similarity_reasons") or []),
            "name": entry.get("name"),
        }
        prior = ranked.get(key)
        if prior is None or item["similarity_score"] > prior["similarity_score"]:
            ranked[key] = item
    return sorted(
        ranked.values(),
        key=lambda row: (
            -int(row["curated_affinity"]),
            -row["similarity_score"],
            row.get("source_id") or "",
            row.get("source_rom_sha256") or "",
        ),
    )


def _infer_implicit_grid_semantics(
    grid: dict,
    *,
    helper_kind: str = "",
) -> Tuple[Optional[str], Optional[dict], str]:
    """Infer verified/consensus physical domain for computed implicit stub grids."""
    qdom = str(grid.get("query_domain") or "").lower()
    step = grid.get("axis_step")
    cnt = int(grid.get("count") or 0)
    role = str(grid.get("role") or "")
    # Known verified SH7058 8x8 step=32 uint8 grid conventions from EL19A V22 / V3 crosswalk:
    # - step=32, cnt=8, RPM bucket path or Y axis -> often RPM x25 Static (0..5600) or ECT AN27
    # When query_domain is uint8 & step=32 & cnt=8, without caller RAM trace we know the grid step raw=32,
    # NOT whether the RAM source is RPM(x25) vs ECT(AN27) vs Load(x0.390625) unless caller context resolves it!
    # So keep neutral when ambiguous, and attach concrete candidate hint only if unambiguous.
    return None, None, "implicit_grid_domain_needs_ram_context"


def _lcs_slot_pairs(a: List[tuple], b: List[tuple]) -> List[Tuple[int, int]]:
    """Return index pairs (i, j) for a longest common subsequence of slot descriptors."""
    m, n = len(a), len(b)
    if m == 0 or n == 0 or m * n > 2500:
        return []
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m - 1, -1, -1):
        row_i = dp[i]
        row_next = dp[i + 1]
        ai = a[i]
        for j in range(n - 1, -1, -1):
            if ai == b[j]:
                row_i[j] = 1 + row_next[j + 1]
            else:
                row_i[j] = row_next[j] if row_next[j] >= row_i[j + 1] else row_i[j + 1]
    pairs: List[Tuple[int, int]] = []
    i = j = 0
    while i < m and j < n:
        if a[i] == b[j]:
            pairs.append((i, j))
            i += 1
            j += 1
        elif dp[i + 1][j] >= dp[i][j + 1]:
            i += 1
        else:
            j += 1
    return pairs


def match_kb_exemplars(
    catalogue: dict,
    kb: dict,
    *,
    min_similarity: float = 0.85,
    allow_fi: bool = False,
    target_profile: Optional[dict] = None,
) -> Dict[str, dict]:
    """Match function roles and rank every compatible exemplar by target similarity."""
    from lib.romtool.exemplar_templates import _catalogue_profiles, _processor_family

    kb_funcs = kb.get("exemplar_functions") or []
    if not kb_funcs:
        return {}

    target_sha = str(((catalogue.get("manifest") or {}).get("input") or {}).get("decoded_rom_sha256") or "").lower()
    target_profile = target_profile or _target_exemplar_profile(catalogue, kb, target_sha, "na")
    target_profiles = _catalogue_profiles(catalogue)
    by_sig: Dict[str, List[dict]] = defaultdict(list)
    for kf in kb_funcs:
        if kf.get("rom_sha256") == target_sha:
            continue
        if (not allow_fi) and (kf.get("aspiration_class") == "fi" or "juke" in str(kf.get("source_id") or "").lower()):
            continue
        by_sig[kf.get("signature_sha256") or ""].append(kf)

    def _slot_shape(slot: dict) -> tuple:
        feat = slot.get("feature") or []
        hk = feat[0] if feat else ""
        cd1, cd2 = _canon_dims(slot.get("dim1"), slot.get("dim2"))
        return (
            hk,
            cd1,
            cd2,
            _norm_storage(slot.get("element_type")),
            str(slot.get("axis1_type") or "").lower(),
            str(slot.get("axis2_type") or "").lower(),
        )

    def _defn_allowed(defn: Optional[dict]) -> bool:
        if not defn:
            return False
        sym = str(defn.get("symbol") or "").strip()
        raw_n = str(defn.get("name") or "")
        if sym in JUKE_SEMANTIC_TRANSFER_EXCLUSIONS or any(e in raw_n for e in JUKE_SEMANTIC_TRANSFER_EXCLUSIONS):
            if not allow_fi:
                return False
        if (not allow_fi) and (
            defn.get("aspiration_class") == "fi"
            or _is_fi_symbol_or_desc(name=raw_n, symbol=sym, category=defn.get("category") or "")
        ):
            return False
        return True

    out: Dict[str, dict] = {}
    for prof in target_profiles:
        proc = _processor_family(prof.get("processor_profile"))
        t_slots = prof.get("slots") or []
        if not t_slots:
            continue

        # Exact architecture-compatible signatures retain every independent source ROM.
        exact_profs = [
            kf for kf in by_sig.get(prof["signature_sha256"], [])
            if not proc or not _processor_family(kf.get("processor_profile")) or _processor_family(kf.get("processor_profile")) == proc
        ]
        slot_matches: List[Tuple[int, dict, str, float, float, dict]] = []
        if exact_profs:
            by_rom = defaultdict(list)
            for kf in exact_profs:
                by_rom[kf["rom_sha256"]].append(kf)
            for _rsha, klist in sorted(by_rom.items()):
                if len(klist) != 1:
                    continue
                kf = klist[0]
                kslots = kf.get("slots") or []
                domain_score = _exemplar_similarity(target_profile, kf)["score"]
                for idx in range(min(len(t_slots), len(kslots))):
                    if _slot_shape(t_slots[idx]) == _slot_shape(kslots[idx]) and _defn_allowed(kslots[idx].get("definition")):
                        slot_matches.append((idx, kslots[idx], "kb_exemplar_exact_signature", 1.0, domain_score, kf))
        elif len(t_slots) >= 3:
            # Tolerant matches all clear the structural threshold; domain similarity orders them.
            t_shapes = [_slot_shape(s) for s in t_slots]
            candidates = []
            for kf in kb_funcs:
                if kf.get("rom_sha256") == target_sha:
                    continue
                if (not allow_fi) and (kf.get("aspiration_class") == "fi" or "juke" in str(kf.get("source_id") or "").lower()):
                    continue
                if proc and _processor_family(kf.get("processor_profile")) and _processor_family(kf.get("processor_profile")) != proc:
                    continue
                kslots = kf.get("slots") or []
                if abs(len(kslots) - len(t_slots)) > max(2, len(t_slots) // 4):
                    continue
                k_shapes = [_slot_shape(s) for s in kslots]
                pairs = _lcs_slot_pairs(t_shapes, k_shapes)
                if len(pairs) < 2:
                    continue
                sim = (2.0 * len(pairs)) / float(len(t_slots) + len(kslots))
                if sim >= min_similarity:
                    domain_score = _exemplar_similarity(target_profile, kf)["score"]
                    combined_score = 0.75 * sim + 0.25 * domain_score
                    candidates.append((combined_score, sim, domain_score, kf, pairs))
            by_rom_candidates: Dict[str, List[tuple]] = defaultdict(list)
            for candidate in candidates:
                by_rom_candidates[str(candidate[3].get("rom_sha256") or "")].append(candidate)
            for _rsha, rows in sorted(by_rom_candidates.items()):
                rows.sort(key=lambda row: (-row[0], row[3].get("source_id") or ""))
                if len(rows) > 1 and abs(rows[0][0] - rows[1][0]) <= 1e-6:
                    continue
                _combined, sim, domain_score, kf, pairs = rows[0]
                kslots = kf.get("slots") or []
                for ti, ki in pairs:
                    if _defn_allowed(kslots[ki].get("definition")):
                        slot_matches.append((ti, kslots[ki], "kb_exemplar_lcs_alignment", sim, domain_score, kf))

        if not slot_matches:
            continue
        by_t_idx: Dict[int, List[tuple]] = defaultdict(list)
        for ti, kslot, basis, function_score, domain_score, kf in slot_matches:
            by_t_idx[ti].append((kslot, basis, function_score, domain_score, kf))

        for ti, hits in by_t_idx.items():
            tslot = t_slots[ti]
            addr_hex = str(tslot.get("address_hex") or "").upper()
            if not addr_hex:
                continue
            defs = []
            bases = set()
            names_by_rom: Dict[str, set] = defaultdict(set)
            for kslot, basis, function_score, domain_score, kf in hits:
                defn = kslot["definition"]
                cname = _strip_v22_name(defn.get("name") or "")
                if not cname or _is_raw_name(cname):
                    continue
                bases.add(basis)
                source_sha = str(kf.get("rom_sha256") or "")
                names_by_rom[source_sha].add(cname)
                combined_score = 0.75 * function_score + 0.25 * domain_score
                defs.append({
                    "name": defn.get("name"),
                    "category": defn.get("category") or "",
                    "scaling_spec": defn.get("scaling"),
                    "axes": defn.get("axes") or [],
                    "source_id": kf.get("source_id"),
                    "source_rom_sha256": source_sha,
                    "engine_code": kf.get("engine_code"),
                    "engine_family": kf.get("engine_family"),
                    "function_similarity": round(function_score, 6),
                    "domain_similarity": round(domain_score, 6),
                    "similarity_score": round(combined_score, 6),
                })
            if defs:
                defs.sort(key=lambda row: (-row["similarity_score"], row.get("source_id") or "", row.get("source_rom_sha256") or ""))
                distinct_names = {name for names in names_by_rom.values() for name in names}
                consensus_name = None
                if (
                    len(names_by_rom) >= 2
                    and all(len(names) == 1 for names in names_by_rom.values())
                    and len(distinct_names) == 1
                ):
                    consensus_name = next(iter(distinct_names))
                out[addr_hex] = {
                    "name_consensus": consensus_name,
                    "name_lead": _strip_v22_name(defs[0]["name"]),
                    "name_conflict": len(distinct_names) > 1,
                    "basis": sorted(bases)[0],
                    "primary_exemplar": defs[0],
                    "exemplar_source_count": len({row["source_rom_sha256"] for row in defs}),
                    "function_matches": [{
                        "geometry_status": "exact_slot_geometry",
                        "source_definitions": defs,
                    }],
                }
    return out


def match_catalogue_against_kb(
    catalogue: dict,
    kb: dict,
    *,
    rom_bytes: Optional[bytes] = None,
    mode: str = "consensus",
    scalar_candidates: Optional[List[dict]] = None,
    exemplar_matches: Optional[dict] = None,
    crossref_matches: Optional[dict] = None,
    target_aspiration: str = "auto",
) -> dict:
    """
    Match target ROM candidates, explicit axes, implicit grids, and scalars against the Nissan KB.

    - Legacy M4R cross-arch quarantine holds are lifted so SH7058 / self-ROM matches resolve freely.
    - Juke NA/FI aspiration separation remains enforced: forced-induction donor families and Juke
      semantic exclusions are blocked from Naturally Aspirated ('na') targets.
    """
    if mode not in ("conservative", "consensus", "full"):
        raise ValueError(f"Unsupported KB matching mode: {mode!r}")

    input_meta = (catalogue.get("manifest") or {}).get("input") or {}
    target_sha = str(input_meta.get("decoded_rom_sha256") or "").lower()
    if not target_sha and rom_bytes is not None:
        target_sha = sha256_bytes(rom_bytes).lower()
    rom_label = " ".join(
        str(x)
        for x in (
            input_meta.get("rom_path"),
            input_meta.get("source_path"),
            input_meta.get("path"),
            input_meta.get("selected_archive_member"),
        )
        if x
    )
    resolved_aspiration = infer_target_aspiration(rom_bytes, rom_label, kb, explicit=target_aspiration)
    allow_fi_donors = (resolved_aspiration == "fi")

    target_profile = _target_exemplar_profile(catalogue, kb, target_sha, resolved_aspiration)
    source_profiles = [
        profile
        for profile in (kb.get("exemplar_source_profiles") or [])
        if str(profile.get("source_rom_sha256") or "").lower() != target_sha
    ]
    exemplar_selection = select_primary_exemplar(target_profile, source_profiles)

    kb_tables = []
    for source_entry in kb.get("tables") or []:
        entry = dict(source_entry)
        source_profile = _source_profile_for_entry(entry, kb)
        similarity = _exemplar_similarity(target_profile, source_profile)
        entry["exemplar_similarity_score"] = similarity["score"]
        entry["exemplar_curated_affinity"] = similarity["curated_affinity"]
        entry["exemplar_similarity_reasons"] = similarity["reasons"]
        kb_tables.append(entry)
    axis_vectors = kb.get("axis_vectors") or {}

    def _entry_blocked_by_na_fi(entry: dict) -> bool:
        if entry.get("excluded_juke"):
            return True
        if allow_fi_donors:
            return False
        if entry.get("aspiration_class") == "fi":
            return True
        if "juke" in str(entry.get("source_id") or "").lower():
            return True
        if _is_fi_symbol_or_desc(
            name=str(entry.get("name") or ""),
            symbol=str(entry.get("symbol") or ""),
            category=str(entry.get("category") or ""),
            desc=str(entry.get("description") or ""),
        ):
            return True
        return False

    # Build fast KB lookup structures
    by_exact_target_addr: Dict[str, dict] = {}
    by_payload_shape: Dict[Tuple[str, int, int, str], List[dict]] = defaultdict(list)
    by_shape_curve: Dict[Tuple[int, int, str], List[dict]] = defaultdict(list)
    fi_blocked_payloads: Set[Tuple[str, int, int, str]] = set()
    scalars_by_target_addr: Dict[str, dict] = {}
    scalars_by_shape_val: Dict[Tuple[str, int], List[dict]] = defaultdict(list)

    for entry in kb_tables:
        addr_hex = str(entry.get("address_hex") or "").upper()
        src_sha = str(entry.get("source_rom_sha256") or "").lower()
        ttype = entry.get("table_type") or ""
        dim1, dim2 = _canon_dims(entry.get("dim1"), entry.get("dim2"))
        etype = _norm_storage(entry.get("element_type"))
        pay_sha = entry.get("payload_sha256")

        if src_sha and target_sha and src_sha == target_sha and entry.get("source_kind") in ("el19a_v22_xml", "a2l_paired"):
            if entry.get("excluded_juke"):
                continue
            if entry.get("authority") != "raw_unresolved":
                if ttype == "1D":
                    scalars_by_target_addr[addr_hex] = entry
                else:
                    by_exact_target_addr[addr_hex] = entry

        if _entry_blocked_by_na_fi(entry):
            if pay_sha:
                fi_blocked_payloads.add((pay_sha, dim1, dim2, etype))
            continue
        if entry.get("authority") in ("raw_unresolved", "excluded_juke"):
            continue
        if ttype == "1D":
            rval = entry.get("raw_scalar_val")
            if rval is not None:
                scalars_by_shape_val[(etype, int(rval))].append(entry)
            continue
        if pay_sha and (entry.get("distinct_byte_values") or 0) >= 4:
            by_payload_shape[(pay_sha, dim1, dim2, etype)].append(entry)
            if entry.get("curve_norm16") and dim1 * dim2 >= 8:
                by_shape_curve[(dim1, dim2, etype)].append(entry)

    # 1. Resolve explicit ROM axes independently against KB axis_vectors
    axis_resolutions: Dict[str, dict] = {}
    for ax in catalogue.get("axes") or []:
        ax_hex = str(ax.get("address_hex") or "").upper()
        ax_addr = ax.get("address")
        cnt = int(ax.get("count") or 0)
        st = _norm_storage(ax.get("axis_type") or ax.get("storagetype") or "uint8")
        if not ax_hex or ax_addr is None or cnt <= 0:
            continue
        ax_sha = ax.get("sha256")
        if (not ax_sha) and rom_bytes is not None:
            dec = _decode_bytes(rom_bytes, int(ax_addr), cnt, st)
            if dec is not None:
                ax_sha = sha256_bytes(dec[0])
        if not ax_sha:
            continue
        key = f"{ax_sha}:{st}:{cnt}"
        kb_ax = axis_vectors.get(key)
        if kb_ax and not kb_ax.get("conflict"):
            if (not allow_fi_donors) and kb_ax.get("fi_only"):
                continue
            if kb_ax.get("consensus") or mode == "full":
                axis_resolutions[ax_hex] = {
                    "name": kb_ax["name"],
                    "scaling": kb_ax["scaling"],
                    "consensus": bool(kb_ax.get("consensus")),
                    "basis": f"kb_exact_axis_vector:{','.join(kb_ax.get('sources', [])[:3])}",
                }

    target_feedback_axis_count = 0
    feedback = kb.get("target_feedback") or {}
    if target_sha and target_sha == str(feedback.get("target_rom_sha256") or "").lower():
        target_axes = {
            str(ax.get("address_hex") or "").upper(): ax
            for ax in catalogue.get("axes") or []
        }
        for addr_hex, override in (feedback.get("axis_overrides") or {}).items():
            axis = target_axes.get(str(addr_hex).upper())
            if axis is None:
                continue
            if (
                int(axis.get("count") or 0) != int(override.get("count") or 0)
                or _norm_storage(axis.get("axis_type") or axis.get("storagetype") or "uint8")
                != _norm_storage(override.get("storagetype") or "uint8")
            ):
                raise ValueError(f"Target feedback axis geometry mismatch at {addr_hex}")
            axis_resolutions[str(addr_hex).upper()] = {
                "name": override["name"],
                "scaling": override["scaling"],
                "consensus": False,
                "basis": "kb_target_trace_feedback",
            }
            target_feedback_axis_count += 1

    # Index target table raw payloads if rom_bytes supplied
    target_verified: Dict[str, dict] = {}
    sh7058_consensus: Dict[str, dict] = {}
    provisional_leads: Dict[str, dict] = {}
    juke_fi_blocked_addrs: Set[str] = set()
    exemplar_cands = {
        str(k).upper(): v
        for k, v in ((exemplar_matches or {}).get("candidates") or {}).items()
    }
    if not exemplar_cands and mode == "full" and kb.get("exemplar_functions"):
        exemplar_cands = match_kb_exemplars(
            catalogue,
            kb,
            allow_fi=allow_fi_donors,
            target_profile=target_profile,
        )
    xref_cands = {
        str(k).upper(): v
        for k, v in ((crossref_matches or {}).get("candidates") or {}).items()
    }

    for cand in catalogue.get("candidates") or []:
        addr = cand.get("base")
        addr_hex = str(cand.get("base_hex") or "")
        addr_key = addr_hex.upper()
        if addr is None or not addr_key:
            continue
        variants = cand.get("geometry_variants") or []
        in_bounds = [v for v in variants if v.get("in_bounds")]
        primary = variants[0] if len(variants) == 1 else (in_bounds[0] if in_bounds else None)
        if primary is None or cand.get("geometry_conflict"):
            continue
        dim1 = int(primary.get("dim1") or 1)
        dim2 = int(primary.get("dim2") or 1)
        cdim1, cdim2 = _canon_dims(dim1, dim2)
        etype = _norm_storage(primary.get("element_type"))
        distinct_vals = primary.get("distinct_byte_values")

        # 1) Exact pinned target match (VERSA f501.bin verified/consensus, or V4Y713 S19 against paired A2L)
        exact_t = by_exact_target_addr.get(addr_key)
        if exact_t is not None:
            if _canon_dims(exact_t["dim1"], exact_t["dim2"]) == (cdim1, cdim2) and _norm_storage(exact_t["element_type"]) == etype:
                ax_ovr = {}
                for ax in exact_t.get("axes") or []:
                    if not _is_raw_scaling(ax.get("scaling")):
                        role = ax.get("role")
                        ax_ovr[role] = {"name": ax.get("name"), "scaling": ax.get("scaling")}
                        if ax.get("address_hex"):
                            ax_ovr[ax["address_hex"].upper()] = {"name": ax.get("name"), "scaling": ax.get("scaling")}
                if exact_t["authority"] == "target_verified":
                    target_verified[addr_key] = {
                        "name": exact_t["name"],
                        "category": exact_t["category"],
                        "scaling": exact_t["scaling"],
                        "axes": ax_ovr,
                        "description": exact_t.get("description") or "",
                        "basis": (
                            "kb_pinned_target_feedback"
                            if exact_t.get("target_feedback_evidence_refs")
                            else "kb_pinned_target_verified"
                        ),
                        "evidence_refs": exact_t.get("target_feedback_evidence_refs") or [],
                    }
                    continue
                elif exact_t["authority"] in ("sh7058_consensus", "paired_donor"):
                    is_a2l_exact = exact_t.get("source_kind") == "a2l_paired"
                    sh7058_consensus[addr_key] = {
                        "name": exact_t["name"],
                        "category": exact_t["category"],
                        "scaling": exact_t["scaling"],
                        "axes": ax_ovr,
                        "description": exact_t.get("description") or "",
                        "tag_suffix": " [A2L-PAIRED]" if is_a2l_exact else " [SH7058-CONSENSUS]",
                        "basis": "kb_pinned_a2l_paired" if is_a2l_exact else "kb_pinned_sh7058_consensus",
                    }
                    continue

        # Compute target payload SHA-256 & curve if ROM available
        pay_sha = primary.get("payload_sha256")
        raw_vals = None
        if rom_bytes is not None:
            dec = _decode_bytes(rom_bytes, int(addr), dim1 * dim2, etype)
            if dec is not None:
                raw_b, raw_vals = dec
                if not pay_sha:
                    pay_sha = sha256_bytes(raw_b)
                if distinct_vals is None:
                    distinct_vals = len(set(raw_b))

        # 2) Non-trivial exact payload + geometry match across KB (filtered by NA/FI separation)
        if pay_sha and (distinct_vals is None or distinct_vals >= 4):
            hits = by_payload_shape.get((pay_sha, cdim1, cdim2, etype), [])
            if hits:
                clean_names = {_strip_v22_name(h["name"]).lower(): h for h in hits}
                distinct_roms = {h["source_rom_sha256"] for h in hits if h.get("source_rom_sha256")}
                has_consensus_src = any(h["authority"] in ("target_verified", "sh7058_consensus") for h in hits)
                rep_name = _canonical_table_cluster_name(hits)
                rep_cat = hits[0].get("category") or "SH7058 Consensus Leads"
                rep_sc = _best_scaling_from_entries(hits)
                ax_ovr = {}
                for h_ax in hits[0].get("axes") or []:
                    if not _is_raw_scaling(h_ax.get("scaling")):
                        role = h_ax.get("role")
                        if role not in ax_ovr:
                            ax_ovr[role] = {"name": h_ax.get("name"), "scaling": h_ax.get("scaling")}

                if (len(clean_names) == 1 and (len(distinct_roms) >= 2 or has_consensus_src)) or (len(distinct_roms) >= 2 and len(clean_names) <= 2):
                    sh7058_consensus[addr_key] = {
                        "name": rep_name,
                        "category": rep_cat,
                        "scaling": rep_sc,
                        "axes": ax_ovr,
                        "exemplar_sources": _ranked_source_evidence(hits),
                        "primary_exemplar": (_ranked_source_evidence(hits) or [None])[0],
                        "tag_suffix": " [SH7058-CONSENSUS]",
                        "description": f"KB exact payload+geometry match across {len(hits)} source(s) ({', '.join(sorted({h['source_id'] for h in hits})[:3])}).",
                        "basis": "kb_exact_payload_consensus",
                    }
                    continue
                elif mode == "full" and len(clean_names) == 1:
                    provisional_leads[addr_key] = {
                        "name": rep_name,
                        "category": f"{rep_cat} [Donor Payload]" if rep_cat else "Provisional Donor Leads",
                        "scaling": rep_sc,
                        "axes": ax_ovr,
                        "exemplar_sources": _ranked_source_evidence(hits),
                        "primary_exemplar": (_ranked_source_evidence(hits) or [None])[0],
                        "tag_suffix": " [DONOR-PAYLOAD]",
                        "description": f"Single-source KB exact payload+geometry match ({hits[0]['source_id']}).",
                        "basis": "kb_single_donor_exact_payload",
                    }
                    continue
            elif (pay_sha, cdim1, cdim2, etype) in fi_blocked_payloads:
                juke_fi_blocked_addrs.add(addr_key)

        # 3) Full-mode normalized curve + geometry + axis confirmation OR function-role exemplar match
        if mode == "full":
            ex_hit = exemplar_cands.get(addr_key)
            if ex_hit and not ex_hit.get("name_conflict") and (ex_hit.get("name_consensus") or ex_hit.get("name_lead")):
                ex_name = ex_hit.get("name_consensus") or ex_hit.get("name_lead")
                ex_defs = [
                    d
                    for m in (ex_hit.get("function_matches") or [])
                    if m.get("geometry_status") == "exact_slot_geometry"
                    for d in (m.get("source_definitions") or [])
                ]
                if ex_name and ex_defs:
                    ex_cat = ex_defs[0].get("category") or "Function Exemplar Matches"
                    ex_sc = ex_defs[0].get("scaling_spec")
                    ex_axes = {}
                    for h_ax in (ex_defs[0].get("axes") or []):
                        if not _is_raw_scaling(h_ax.get("scaling")):
                            r_k = h_ax.get("role")
                            if r_k:
                                ex_axes[r_k] = {"name": h_ax.get("name"), "scaling": h_ax.get("scaling")}
                    provisional_leads[addr_key] = {
                        "name": _strip_v22_name(ex_name),
                        "category": ex_cat,
                        "scaling": ex_sc if isinstance(ex_sc, dict) and not _is_raw_scaling(ex_sc) else None,
                        "axes": ex_axes,
                        "primary_exemplar": ex_hit.get("primary_exemplar"),
                        "exemplar_source_count": ex_hit.get("exemplar_source_count", len(ex_defs)),
                        "tag_suffix": " [EXEMPLAR]",
                        "description": f"Matched by SH705x function-role signature across {len(ex_defs)} exemplar slot(s).",
                        "basis": ex_hit.get("basis") or "kb_exemplar_function_match",
                    }
                    continue

            # High-correlation curve match (>= 0.996) on >= 16-cell non-trivial tables with >= 8 distinct bytes
            if raw_vals and (distinct_vals or 0) >= 8 and cdim1 * cdim2 >= 16:
                t_curve = _normalize_curve_16(raw_vals)
                if t_curve is not None:
                    pool = by_shape_curve.get((cdim1, cdim2, etype), [])
                    scored = []
                    for h in pool:
                        r = _pearson(t_curve, h["curve_norm16"])
                        if r is not None and r >= 0.996:
                            scored.append((r, h))
                    if scored:
                        scored.sort(key=lambda pair: (-pair[0], -float(pair[1].get("exemplar_similarity_score") or 0.0)))
                        top_r = scored[0][0]
                        near_top = [(r, h) for r, h in scored if r >= top_r - 0.002]
                        top_h = near_top[0][1]
                        top_names = {_strip_v22_name(h["name"]).lower() for _, h in near_top}
                        if len(top_names) == 1:
                            rep_sc = top_h.get("scaling") if not _is_raw_scaling(top_h.get("scaling")) else None
                            provisional_leads[addr_key] = {
                                "name": _strip_v22_name(top_h["name"]),
                                "category": top_h.get("category") or "Normalized Curve Donor Matches",
                                "scaling": rep_sc,
                                "exemplar_sources": _ranked_source_evidence(h for _, h in near_top),
                                "primary_exemplar": (_ranked_source_evidence(h for _, h in near_top) or [None])[0],
                                "tag_suffix": f" [CURVE r={top_r:.3f}]",
                                "description": f"Normalized 16-bin curve correlation r={top_r:.4f} against {top_h['source_id']} ({top_h['raw_name']}); source ranking is target-domain weighted.",
                                "basis": "kb_curve_correlation_match",
                            }
                            continue

    # 4. Scalar resolution (when scalar_candidates provided)
    scalar_resolutions: Dict[str, dict] = {}
    for sc in scalar_candidates or []:
        addr_hex = str(sc.get("address_hex") or "").upper()
        if not addr_hex:
            continue
        exact_s = scalars_by_target_addr.get(addr_hex)
        if exact_s is not None and not _entry_blocked_by_na_fi(exact_s):
            scalar_resolutions[addr_hex] = {
                "name": exact_s["name"],
                "category": exact_s.get("category") or "Verified Target Scalars",
                "scaling": exact_s["scaling"],
                "authority": exact_s["authority"],
                "basis": "kb_pinned_target_scalar",
            }
            continue

    result = {
        "schema": "nissan-kb-match-result-v1",
        "target_rom_sha256": target_sha,
        "target_aspiration": resolved_aspiration,
        "exemplar_selection": exemplar_selection,
        "mode": mode,
        "target_verified_semantics": target_verified,
        "sh7058_consensus": sh7058_consensus,
        "provisional_leads": provisional_leads,
        "axis_resolutions": axis_resolutions,
        "scalar_resolutions": scalar_resolutions,
        "summary": {
            "target_aspiration": resolved_aspiration,
            "primary_exemplar_source_id": (
                (exemplar_selection.get("primary") or {}).get("source_id")
            ),
            "ranked_exemplar_source_count": len(exemplar_selection.get("ranked_sources") or []),
            "target_verified_count": len(target_verified),
            "sh7058_consensus_count": len(sh7058_consensus),
            "target_feedback_axis_override_count": target_feedback_axis_count,
            "m4r_quarantined_count": 0,
            "juke_fi_blocked_count": len(juke_fi_blocked_addrs),
            "provisional_lead_count": len(provisional_leads),
            "resolved_axis_vector_count": len(axis_resolutions),
            "resolved_scalar_count": len(scalar_resolutions),
        },
    }
    if kb.get("template_library"):
        library_report = match_nissan_template_library(
            catalogue,
            kb["template_library"],
            rom_bytes=rom_bytes,
            target_profile=target_profile,
        )
        library_lead_count = 0
        library_axis_name_count = 0
        for match in library_report.get("table_matches") or []:
            addr_key = str(match.get("target_address_hex") or "").upper()
            name_variants = match.get("name_variants") or []
            if (
                not addr_key
                or match.get("name_conflict")
                or len(name_variants) != 1
                or addr_key in target_verified
                or addr_key in sh7058_consensus
                or addr_key in provisional_leads
            ):
                continue
            sources = match.get("source_occurrences") or []
            if not sources:
                continue
            source_refs = [{
                "source_id": "nissan_template_library_v0_1",
                "source_rom_sha256": source.get("source_rom_sha256"),
                "rom_fid": source.get("rom_fid"),
                "cohort": source.get("cohort"),
                "xml_doc_id": source.get("xml_doc_id"),
                "table_index": source.get("table_index"),
                "address": source.get("source_address"),
            } for source in sources]
            provisional_leads[addr_key] = {
                "name": name_variants[0],
                "category": "Nissan Template Library // Provisional Donor Name",
                "scaling": None,
                "axes": {},
                "primary_exemplar": source_refs[0],
                "exemplar_sources": source_refs,
                "tag_suffix": " [TEMPLATE-LIBRARY-DONOR]",
                "description": (
                    "Exact target payload and geometry match to source-pinned donor ROM occurrence(s); "
                    "table name only; table-payload matches do not transfer scaling or axis definitions."
                ),
                "basis": "nissan_template_library_exact_payload_geometry",
            }
            library_lead_count += 1
            match["provisional_name_lead_added"] = True
        if mode == "full":
            for match in library_report.get("axis_matches") or []:
                addr_key = str(match.get("target_address_hex") or "").upper()
                name_variants = match.get("axis_name_variants") or []
                if (
                    not addr_key
                    or match.get("name_conflict")
                    or len(name_variants) != 1
                    or not name_variants[0]
                    or not match.get("matching_table_name_variants")
                    or addr_key in axis_resolutions
                ):
                    continue
                axis_resolutions[addr_key] = {
                    "name": f"{name_variants[0]} [TEMPLATE-LIBRARY-DONOR]",
                    "scaling": None,
                    "consensus": False,
                    "basis": "nissan_template_library_exact_axis_vector_and_role",
                }
                match["provisional_axis_name_added"] = True
                library_axis_name_count += 1
        library_report["summary"]["provisional_axis_name_count"] = library_axis_name_count
        result["template_library_match_report"] = library_report
        result["summary"].update({
            "template_library_payload_match_count": len(library_report.get("table_matches") or []),
            "template_library_axis_match_count": len(library_report.get("axis_matches") or []),
            "template_library_name_conflict_count": (
                library_report.get("summary") or {}
            ).get("name_conflict_count", 0),
            "template_library_provisional_lead_count": library_lead_count,
            "template_library_provisional_axis_name_count": library_axis_name_count,
            "provisional_lead_count": len(provisional_leads),
        })
    return result
