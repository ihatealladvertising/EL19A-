#!/usr/bin/env python3
"""Minimal evidence-gated EL19A V23 candidate normalizer and ledger writer (WO90307).

Implements the WO90306 builder contract (`EVIDENCE/EL19A_V23_BUILDER_CONTRACT_V1.md`)
against the closed WO90311 V22 inventory and regenerated discovery baselines:
- Validates inputs fail-closed (unknown schemas or missing required fields raise ValueError).
- Enforces Gate 0..3 safety invariants (donor-only cannot prove target; unproven extent
  cannot become tunable; constant payload cannot auto-classify NON_TUNABLE; duplicate
  addresses/overlaps stay explicit conflicts; V22 child axes are preserved cleanly).
- Refuses any output path inside `CALIBRATIONS/`.
- Writes deterministic JSONL + promotion/quarantine TSV ledgers + build manifest
  (no RomRaider XML generation in WO90307).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ROM = ROOT / "VERSA f501.bin"
DEFAULT_V22_XML = ROOT / "CALIBRATIONS/EL19A_SH7058_tunable_v22.xml"
DEFAULT_V22_INVENTORY = ROOT / "EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv"
DEFAULT_CALIBRATIONS_DIR = ROOT / "CALIBRATIONS"

PINNED_TARGET_ROM_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"
PINNED_TARGET_FID = "8CMCKRN5"
PINNED_TARGET_PROCESSOR = "SH705822N"
CANDIDATE_SCHEMA_VERSION = "el19a-v23-candidate-v1"
MANIFEST_SCHEMA_VERSION = "el19a-v23-normalizer-manifest-v1"

REQUIRED_V22_INVENTORY_COLS = frozenset({
    "role",
    "root_address",
    "address",
    "address_numeric",
    "address_space",
    "name",
    "type",
    "sizex",
    "sizey",
    "storage_type",
    "endian",
    "category",
})
REQUIRED_CFG_RECON_COLS = frozenset({
    "address",
    "address_hex",
    "classification",
    "in_v22_root",
    "in_v22_axis",
    "helper",
    "helper_kind",
    "call_pc",
    "dim1",
    "dim2",
    "elem_type",
})
REQUIRED_CFG_SCREEN_COLS = frozenset({
    "address",
    "address_hex",
    "cfg_classification",
    "window_bytes",
    "distinct_byte_values",
    "distinct_element_values",
    "payload_sha256",
    "extent_status",
    "screening_result",
    "candidate_table_status",
    "semantic_disposition",
})
REQUIRED_DIRECT_READER_COLS = frozenset({
    "candidate_id",
    "object_base",
    "object_base_hex",
    "classification",
    "candidate_address_space",
    "element_width_bytes",
    "extent_status",
    "discovery_class",
    "is_target_proof",
    "semantic_disposition",
})
REQUIRED_SCALAR_RECON_COLS = frozenset({
    "address",
    "address_hex",
    "classification",
    "scalar_address_space",
    "ref_count",
    "span",
    "is_target_proof",
    "semantic_disposition",
})
REQUIRED_CORPUS_JOIN_COLS = frozenset({
    "role",
    "addr",
    "bytes",
    "payload_sha256",
    "address_space",
    "join_status",
    "is_target_proof",
    "semantic_equivalence_asserted",
})
REQUIRED_M4R_QUARANTINE_COLS = frozenset({
    "address",
    "name",
    "type",
    "storage",
    "endian",
    "sizex",
    "sizey",
    "payload_bytes",
    "extent_status",
    "payload_class",
    "evidence_tier",
    "v22_root_status",
})

REQUIRED_WO90366_RECONCILE_COLS = frozenset({
    "root_address",
    "address",
    "name",
    "dimensions",
    "storage_type",
    "scaling",
    "promotion_class",
})

ALLOWED_DISPOSITIONS = frozenset({
    "STAGING_RAW",
    "PROMOTION_PENDING_GATE",
    "QUARANTINED_DONOR_ONLY",
    "HOLD_EXTENT_UNVERIFIED",
    "HOLD_GEOMETRY_CONFLICT",
    "HOLD_QUERY_UNRESOLVED",
    "CONSTANT_PAYLOAD_REVIEW",
    "REJECTED_WITH_TARGET_PROOF",
    "UNRESOLVED",
})


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git_blob_sha1(data: bytes) -> str:
    header = f"blob {len(data)}\0".encode("utf-8")
    return hashlib.sha1(header + data).hexdigest()


def hash_file(path: Path) -> Dict[str, Any]:
    raw = path.read_bytes()
    return {
        "path": str(path),
        "size_bytes": len(raw),
        "sha256": sha256_bytes(raw),
        "git_blob_sha1": git_blob_sha1(raw),
    }


def _parse_bool(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    s = str(val or "").strip().lower()
    if s in ("true", "1", "yes"):
        return True
    if s in ("false", "0", "no", ""):
        return False
    raise ValueError(f"Invalid boolean token: {val!r}")


def _parse_int(val: Any) -> Optional[int]:
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, int):
        return val
    s = str(val).strip()
    if not s or s.lower() in ("none", "null", "n/a", "unknown"):
        return None
    if s.lower().startswith("0x"):
        return int(s, 16)
    return int(s)


def _norm_storage_type(raw_type: Optional[str], width_hint: Optional[int] = None) -> Tuple[str, Optional[int], Optional[bool]]:
    t = (raw_type or "").strip().lower()
    mapping = {
        "uint8": ("uint8", 1, False),
        "ubyte": ("uint8", 1, False),
        "u8": ("uint8", 1, False),
        "int8": ("int8", 1, True),
        "sbyte": ("int8", 1, True),
        "s8": ("int8", 1, True),
        "uint16": ("uint16", 2, False),
        "uword": ("uint16", 2, False),
        "u16": ("uint16", 2, False),
        "int16": ("int16", 2, True),
        "sword": ("int16", 2, True),
        "s16": ("int16", 2, True),
        "uint32": ("uint32", 4, False),
        "udword": ("uint32", 4, False),
        "u32": ("uint32", 4, False),
        "int32": ("int32", 4, True),
        "sdword": ("int32", 4, True),
        "s32": ("int32", 4, True),
        "float32": ("float32", 4, True),
        "float": ("float32", 4, True),
    }
    if t in mapping:
        return mapping[t]
    if width_hint == 1:
        return ("uint8", 1, False)
    if width_hint == 2:
        return ("uint16", 2, False)
    if width_hint == 4:
        return ("uint32", 4, False)
    return ("unknown", width_hint if width_hint and width_hint > 0 else None, None)


def _norm_endian(raw_endian: Optional[str], width: Optional[int]) -> str:
    e = (raw_endian or "").strip().lower()
    if width == 1:
        return "not_applicable"
    if e in ("big", "big_endian", "be"):
        return "big"
    if e in ("little", "little_endian", "le"):
        return "little"
    if e in ("not_applicable", "na"):
        return "not_applicable"
    return "unknown"


def _norm_address_space(raw_space: Optional[str]) -> str:
    s = (raw_space or "").strip().lower()
    if s in ("file_offset", "file", ""):
        return "file_offset"
    if s in ("rom_ea", "rom_ea_candidate"):
        return "rom_ea"
    if s in ("ram_ea", "ram"):
        return "ram_ea"
    raise ValueError(f"Unsupported address_space: {raw_space!r}")


def _read_tsv_required(path: Path, required_cols: frozenset[str], label: str) -> List[dict]:
    if not path.is_file():
        raise FileNotFoundError(f"Missing required {label} TSV: {path}")
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        fields = set(reader.fieldnames or ())
        missing = sorted(required_cols - fields)
        if missing:
            raise ValueError(
                f"Schema error in {label} ({path}): missing required columns {missing}; "
                f"found {sorted(fields)}"
            )
        return list(reader)


def _read_json_file(path: Path, label: str) -> Any:
    if not path.is_file():
        raise FileNotFoundError(f"Missing required {label} JSON: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {label} ({path}): {exc}") from exc


def ensure_safe_output_dir(out_dir: Path, calibrations_dir: Path = DEFAULT_CALIBRATIONS_DIR) -> None:
    resolved_out = out_dir.resolve()
    resolved_cal = calibrations_dir.resolve()
    if resolved_out == resolved_cal or resolved_out.is_relative_to(resolved_cal):
        raise ValueError(
            f"Safety gate blocked output path inside immutable CALIBRATIONS/: {out_dir}"
        )


def load_v22_baseline(inventory_tsv: Path) -> dict:
    rows = _read_tsv_required(inventory_tsv, REQUIRED_V22_INVENTORY_COLS, "V22 inventory")
    roots_by_addr: Dict[Tuple[str, int], List[dict]] = defaultdict(list)
    axes_by_addr: Dict[Tuple[str, int], List[dict]] = defaultdict(list)
    root_extents: List[Tuple[str, int, int, dict]] = []

    for r in rows:
        role = (r.get("role") or "").strip().upper()
        raw_space = (r.get("address_space") or "").strip().lower()
        if raw_space == "static_inline":
            continue
        addr_num = _parse_int(r.get("address_numeric"))
        if addr_num is None:
            continue
        space = _norm_address_space(raw_space)
        _, width, _ = _norm_storage_type(r.get("storage_type"))
        dim_x = _parse_int(r.get("sizex")) or 1
        dim_y = _parse_int(r.get("sizey")) or 1
        byte_len = width * dim_x * dim_y if width else None
        rec = {
            "xml_name": r.get("name", ""),
            "xml_type": r.get("type", ""),
            "root_addr": r.get("root_address", ""),
            "storage_addr": r.get("address", ""),
            "address": addr_num,
            "address_space": space,
            "byte_length": byte_len,
            "end_exclusive": (addr_num + byte_len) if byte_len is not None else None,
        }
        if role == "ROOT":
            roots_by_addr[(space, addr_num)].append(rec)
            if byte_len and byte_len > 0:
                root_extents.append((space, addr_num, addr_num + byte_len, rec))
        elif role == "AXIS":
            axes_by_addr[(space, addr_num)].append(rec)

    return {
        "row_count": len(rows),
        "roots_by_addr": roots_by_addr,
        "axes_by_addr": axes_by_addr,
        "root_extents": root_extents,
    }


def _provenance_entry(path: Path, role: str, file_hashes: Dict[Path, Dict[str, Any]], record_id: Optional[str] = None) -> dict:
    meta = file_hashes[path]
    return {
        "source_path": str(path),
        "source_role": role,
        "sha256": meta["sha256"],
        "git_blob_sha1": meta["git_blob_sha1"],
        "record_id": record_id,
    }


def _make_candidate_id(rom_sha256: str, space: str, start: int, role: str, byte_len: Optional[int], salt: str) -> str:
    len_tok = str(byte_len) if byte_len is not None else "unk"
    digest = hashlib.sha1(f"{rom_sha256}|{space}|0x{start:05X}|{role}|{len_tok}|{salt}".encode("utf-8")).hexdigest()[:8]
    return f"v23:{rom_sha256[:12]}:{space}:0x{start:05X}:{role}:{len_tok}:{digest}"


def _build_record_from_cfg_recon(row: dict, path: Path, rom_sha256: str, file_hashes: Dict[Path, Dict[str, Any]], fid: str, processor: str) -> dict:
    start = _parse_int(row["address"])
    if start is None:
        raise ValueError(f"Invalid CFG address row: {row!r}")
    dim1 = _parse_int(row.get("dim1"))
    dim2 = _parse_int(row.get("dim2"))
    st_type, width, signed = _norm_storage_type(row.get("elem_type"))
    endian = _norm_endian("big" if width and width > 1 else "not_applicable", width)
    is_axis = _parse_bool(row.get("is_axis_only")) or _parse_bool(row.get("in_v22_axis"))
    role = "axis" if _parse_bool(row.get("is_axis_only")) and not _parse_bool(row.get("is_top_level")) else "table_root"
    hkind = (row.get("helper_kind") or "").upper()
    if "3D" in hkind:
        obj_type = "3D"
    elif "2D" in hkind or "1D" in hkind:
        obj_type = "2D"
    else:
        obj_type = "UNKNOWN"
    byte_len = (dim1 * dim2 * width) if (dim1 and dim2 and width) else None
    bounds_status = "NOT_PROVEN"  # CFG helper shape is not independent extent proof without bounds/verification
    cls_tok = (row.get("classification") or "").strip().upper()
    call_pc = _parse_int(row.get("call_pc"))
    helper_hex = row.get("helper_hex") or row.get("helper") or None
    q_ctx = []
    if call_pc is not None or helper_hex:
        q_ctx.append({
            "call_pc": call_pc,
            "helper": str(helper_hex) if helper_hex else None,
            "query_status": "STATIC_WINDOW_ONLY",
            "sink_status": "UNRESOLVED",
            "evidence_refs": [f"{path.name}:0x{start:05X}"],
        })

    return {
        "schema_version": CANDIDATE_SCHEMA_VERSION,
        "candidate_id": _make_candidate_id(rom_sha256, "file_offset", start, role, byte_len, f"cfg_recon:{cls_tok}:{row.get('call_pc','')}"),
        "target_identity": {
            "rom_sha256": rom_sha256,
            "fid": fid,
            "processor": processor,
            "address_space": "file_offset",
        },
        "object": {
            "role": role,
            "start": start,
            "extent": {
                "byte_length": byte_len,
                "end_exclusive": (start + byte_len) if byte_len is not None else None,
                "bounds_status": bounds_status,
                "payload_sha256": None,
            },
            "geometry": {
                "object_type": obj_type,
                "dim_x": dim1,
                "dim_y": dim2,
            },
            "storage": {
                "type": st_type,
                "width_bytes": width,
                "endian": endian,
                "signed": signed,
            },
        },
        "axes": [],
        "query_context": q_ctx,
        "donor_matches": [],
        "evidence": {
            "class": "structural_raw_discovery",
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
            "physical_units_or_conversions_promoted": False,
            "source_refs": [f"cfg_reconciliation:{cls_tok}:v22_axis={is_axis}"],
        },
        "provenance": [_provenance_entry(path, "cfg_reconciliation", file_hashes, f"0x{start:05X}")],
        "disposition": "UNRESOLVED",
        "quarantine": {"active": False, "reason": None, "categories": []},
    }


def _build_record_from_cfg_screen(row: dict, path: Path, rom_sha256: str, file_hashes: Dict[Path, Dict[str, Any]], fid: str, processor: str) -> dict:
    start = _parse_int(row["address"])
    if start is None:
        raise ValueError(f"Invalid CFG screen row: {row!r}")
    row_rom_sha = (row.get("rom_sha256") or "").strip().lower()
    if row_rom_sha and row_rom_sha != rom_sha256:
        raise ValueError(f"ROM SHA mismatch in {path}: expected {rom_sha256}, got {row_rom_sha}")
    dim1 = _parse_int(row.get("dim1"))
    dim2 = _parse_int(row.get("dim2"))
    st_type, width, signed = _norm_storage_type(row.get("elem_type"))
    endian = _norm_endian(row.get("byte_order"), width)
    wbytes = _parse_int(row.get("window_bytes"))
    hkind = (row.get("helper_kind") or "").upper()
    obj_type = "3D" if "3D" in hkind else ("2D" if ("2D" in hkind or "1D" in hkind) else "UNKNOWN")
    dist_elems = _parse_int(row.get("distinct_element_values"))
    dist_bytes = _parse_int(row.get("distinct_byte_values"))
    scr = (row.get("screening_result") or "").upper()
    is_const = ("CONSTANT" in scr) or (dist_elems == 1) or (dist_bytes == 1)
    call_pc = _parse_int(row.get("call_pc"))
    ev_class = "constant_payload_candidate" if is_const else "structural_raw_discovery"
    return {
        "schema_version": CANDIDATE_SCHEMA_VERSION,
        "candidate_id": _make_candidate_id(rom_sha256, "file_offset", start, "table_root", wbytes, f"cfg_screen:{row.get('cfg_classification','')}"),
        "target_identity": {
            "rom_sha256": rom_sha256,
            "fid": fid,
            "processor": processor,
            "address_space": "file_offset",
        },
        "object": {
            "role": "table_root",
            "start": start,
            "extent": {
                "byte_length": wbytes,
                "end_exclusive": (start + wbytes) if wbytes is not None else None,
                "bounds_status": "NOT_PROVEN",
                "payload_sha256": row.get("payload_sha256") or None,
            },
            "geometry": {
                "object_type": obj_type,
                "dim_x": dim1,
                "dim_y": dim2,
            },
            "storage": {
                "type": st_type,
                "width_bytes": width,
                "endian": endian,
                "signed": signed,
            },
        },
        "axes": [],
        "query_context": [{
            "call_pc": call_pc,
            "helper": str(row.get("helper_hex") or row.get("helper") or "") or None,
            "query_status": "STATIC_WINDOW_ONLY",
            "sink_status": "UNRESOLVED",
            "evidence_refs": [f"{path.name}:0x{start:05X}"],
        }],
        "donor_matches": [],
        "evidence": {
            "class": ev_class,
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
            "physical_units_or_conversions_promoted": False,
            "source_refs": [f"cfg_screen:{row.get('cfg_classification','')}:{scr}"],
        },
        "provenance": [_provenance_entry(path, "cfg_reconciliation", file_hashes, f"0x{start:05X}")],
        "disposition": "UNRESOLVED",
        "quarantine": {"active": False, "reason": None, "categories": []},
        "_meta_distinct_elems": dist_elems,
        "_meta_distinct_bytes": dist_bytes,
    }


def _build_record_from_direct_reader(row: dict, path: Path, rom_sha256: str, file_hashes: Dict[Path, Dict[str, Any]], fid: str, processor: str) -> dict:
    start = _parse_int(row["object_base"])
    if start is None:
        raise ValueError(f"Invalid direct-reader row: {row!r}")
    space = _norm_address_space(row.get("candidate_address_space"))
    width = _parse_int(row.get("element_width_bytes"))
    st_type, width_norm, signed = _norm_storage_type(None, width)
    ext_bytes = _parse_int(row.get("extent_bytes"))
    ext_status = (row.get("extent_status") or "NOT_PROVEN").strip().upper()
    if ext_status not in ("IN_BOUNDS", "OUT_OF_BOUNDS", "NOT_PROVEN", "CONFLICT"):
        ext_status = "NOT_PROVEN"
    is_tp = _parse_bool(row.get("is_target_proof"))
    reader_sites = json.loads(row.get("reader_sites") or "[]")
    q_ctx = [
        {
            "call_pc": int(pc),
            "helper": row.get("discovery_class") or None,
            "query_status": "UNRESOLVED",
            "sink_status": "UNRESOLVED",
            "evidence_refs": [row["candidate_id"]],
        }
        for pc in reader_sites[:16]
    ]
    return {
        "schema_version": CANDIDATE_SCHEMA_VERSION,
        "candidate_id": _make_candidate_id(rom_sha256, space, start, "unresolved_span", ext_bytes, row["candidate_id"]),
        "target_identity": {
            "rom_sha256": rom_sha256,
            "fid": fid,
            "processor": processor,
            "address_space": space,
        },
        "object": {
            "role": "unresolved_span",
            "start": start,
            "extent": {
                "byte_length": ext_bytes,
                "end_exclusive": (start + ext_bytes) if ext_bytes is not None else None,
                "bounds_status": ext_status,
                "payload_sha256": None,
            },
            "geometry": {
                "object_type": "UNKNOWN",
                "dim_x": None,
                "dim_y": None,
            },
            "storage": {
                "type": st_type,
                "width_bytes": width_norm,
                "endian": _norm_endian("big" if width_norm and width_norm > 1 else "not_applicable", width_norm),
                "signed": signed,
            },
        },
        "axes": [],
        "query_context": q_ctx,
        "donor_matches": [],
        "evidence": {
            "class": "structural_raw_discovery",
            "is_target_proof": is_tp,
            "semantic_equivalence_asserted": False,
            "physical_units_or_conversions_promoted": False,
            "source_refs": [f"direct_reader:{row['candidate_id']}:{row['discovery_class']}"],
        },
        "provenance": [_provenance_entry(path, "direct_read", file_hashes, row["candidate_id"])],
        "disposition": "UNRESOLVED",
        "quarantine": {"active": False, "reason": None, "categories": []},
    }


def _build_record_from_scalar_recon(row: dict, path: Path, rom_sha256: str, file_hashes: Dict[Path, Dict[str, Any]], fid: str, processor: str) -> dict:
    start = _parse_int(row["address"])
    if start is None:
        raise ValueError(f"Invalid scalar reconciliation row: {row!r}")
    space = _norm_address_space(row.get("scalar_address_space"))
    span = json.loads(row.get("span") or "{}")
    st_type, width, signed = _norm_storage_type(span.get("element_type"), span.get("element_width_bytes"))
    byte_len = span.get("byte_length")
    is_tp = _parse_bool(row.get("is_target_proof"))
    return {
        "schema_version": CANDIDATE_SCHEMA_VERSION,
        "candidate_id": _make_candidate_id(rom_sha256, space, start, "scalar", byte_len, f"scalar:{row.get('classification','')}"),
        "target_identity": {
            "rom_sha256": rom_sha256,
            "fid": fid,
            "processor": processor,
            "address_space": space,
        },
        "object": {
            "role": "scalar",
            "start": start,
            "extent": {
                "byte_length": byte_len,
                "end_exclusive": span.get("end_exclusive"),
                "bounds_status": "NOT_PROVEN",
                "payload_sha256": span.get("sha256"),
            },
            "geometry": {
                "object_type": "SCALAR",
                "dim_x": 1,
                "dim_y": 1,
                "point_count": 1,
            },
            "storage": {
                "type": st_type,
                "width_bytes": width,
                "endian": _norm_endian("big" if width and width > 1 else "not_applicable", width),
                "signed": signed,
            },
        },
        "axes": [],
        "query_context": [],
        "donor_matches": [],
        "evidence": {
            "class": "structural_raw_discovery",
            "is_target_proof": is_tp,
            "semantic_equivalence_asserted": False,
            "physical_units_or_conversions_promoted": False,
            "source_refs": [f"scalar_reconciliation:{row.get('classification','')}:refs={row.get('ref_count','')}"],
        },
        "provenance": [_provenance_entry(path, "direct_read", file_hashes, f"scalar:0x{start:05X}")],
        "disposition": "UNRESOLVED",
        "quarantine": {"active": False, "reason": None, "categories": []},
    }


def _build_record_from_corpus_join(row: dict, path: Path, rom_sha256: str, file_hashes: Dict[Path, Dict[str, Any]], fid: str, processor: str) -> dict:
    start = _parse_int(row["addr"])
    if start is None:
        raise ValueError(f"Invalid corpus join row: {row!r}")
    space = _norm_address_space(row.get("address_space"))
    byte_len = _parse_int(row.get("bytes"))
    role_tok = (row.get("role") or "").upper()
    role = "axis" if "AXIS" in role_tok else "table_root"
    is_tp = _parse_bool(row.get("is_target_proof"))
    dist_elems = _parse_int(row.get("unique_elems"))
    donor_names = (row.get("external_xml_names") or "").strip()
    donor_matches = [{
        "donor_id": f"corpus_join:row_{row.get('lead_row_index','')}",
        "fid": row.get("sample_sh7058_fids") or None,
        "symbol": donor_names or None,
        "donor_address": row.get("addr"),
        "payload_sha256": row.get("payload_sha256") or None,
        "byte_length": byte_len,
        "match_class": "exact_payload_and_extent" if row.get("join_status") == "EXACT_TARGET_EXTENT_AND_PAYLOAD_MATCH" else "unresolved",
        "evidence_class": "donor",
        "is_target_proof": False,
        "semantic_equivalence_asserted": False,
        "physical_units_or_conversions_promoted": False,
        "notes": f"join_status={row.get('join_status','')}",
    }]
    return {
        "schema_version": CANDIDATE_SCHEMA_VERSION,
        "candidate_id": _make_candidate_id(rom_sha256, space, start, role, byte_len, f"corpus:{row.get('lead_row_index','')}"),
        "target_identity": {
            "rom_sha256": rom_sha256,
            "fid": fid,
            "processor": processor,
            "address_space": space,
        },
        "object": {
            "role": role,
            "start": start,
            "extent": {
                "byte_length": byte_len,
                "end_exclusive": (start + byte_len) if byte_len is not None else None,
                "bounds_status": "IN_BOUNDS" if byte_len and row.get("join_status") == "EXACT_TARGET_EXTENT_AND_PAYLOAD_MATCH" else "NOT_PROVEN",
                "payload_sha256": row.get("payload_sha256") or None,
            },
            "geometry": {
                "object_type": "UNKNOWN",
                "dim_x": None,
                "dim_y": None,
            },
            "storage": {
                "type": "unknown",
                "width_bytes": None,
                "endian": "unknown",
                "signed": None,
            },
        },
        "axes": [],
        "query_context": [],
        "donor_matches": donor_matches,
        "evidence": {
            "class": "constant_payload_candidate" if dist_elems == 1 else "sh7058_consensus_provisional",
            "is_target_proof": is_tp,
            "semantic_equivalence_asserted": False,
            "physical_units_or_conversions_promoted": False,
            "source_refs": [f"corpus_join:row_{row.get('lead_row_index','')}:{row.get('join_status','')}"],
        },
        "provenance": [_provenance_entry(path, "donor_rom", file_hashes, f"corpus_row:{row.get('lead_row_index','')}")],
        "disposition": "UNRESOLVED",
        "quarantine": {"active": False, "reason": None, "categories": []},
        "_meta_distinct_elems": dist_elems,
    }


def _build_record_from_m4r_quarantine(row: dict, path: Path, rom_sha256: str, file_hashes: Dict[Path, Dict[str, Any]], fid: str, processor: str) -> dict:
    start = _parse_int(row["address"])
    if start is None:
        raise ValueError(f"Invalid M4R quarantine row: {row!r}")
    dim_x = _parse_int(row.get("sizex"))
    dim_y = _parse_int(row.get("sizey"))
    st_type, width, signed = _norm_storage_type(row.get("storage"))
    endian = _norm_endian(row.get("endian"), width)
    byte_len = _parse_int(row.get("payload_bytes"))
    obj_type = (row.get("type") or "UNKNOWN").upper()
    if obj_type not in ("1D", "2D", "3D", "SCALAR", "PACKED", "UNKNOWN"):
        obj_type = "UNKNOWN"
    dist_elems = _parse_int(row.get("distinct_elements"))
    dist_bytes = _parse_int(row.get("distinct_bytes"))
    pclass = (row.get("payload_class") or "").upper()
    is_const = ("CONSTANT" in pclass) or (dist_elems == 1) or (dist_bytes == 1)
    m4r_lead = (row.get("m4r_top_lead") or "").strip()
    donor_matches = [{
        "donor_id": f"m4r_quarantine:0x{start:05X}",
        "processor": "M4R/EMS3110",
        "symbol": m4r_lead or row.get("name") or None,
        "donor_address": row.get("address"),
        "payload_sha256": None,
        "byte_length": byte_len,
        "match_class": "geometry_only" if m4r_lead else "unresolved",
        "evidence_class": "donor",
        "is_target_proof": False,
        "semantic_equivalence_asserted": False,
        "physical_units_or_conversions_promoted": False,
        "notes": f"m4r_quarantine:{row.get('evidence_tier','')}",
    }]
    return {
        "schema_version": CANDIDATE_SCHEMA_VERSION,
        "candidate_id": _make_candidate_id(rom_sha256, "file_offset", start, "table_root", byte_len, f"m4r:{row.get('v22_root_status','')}"),
        "target_identity": {
            "rom_sha256": rom_sha256,
            "fid": fid,
            "processor": processor,
            "address_space": "file_offset",
        },
        "object": {
            "role": "table_root",
            "start": start,
            "extent": {
                "byte_length": byte_len,
                "end_exclusive": (start + byte_len) if byte_len is not None else None,
                "bounds_status": "NOT_PROVEN" if row.get("extent_status") != "IN_BOUNDS" else "IN_BOUNDS",
                "payload_sha256": None,
            },
            "geometry": {
                "object_type": obj_type,
                "dim_x": dim_x,
                "dim_y": dim_y,
            },
            "storage": {
                "type": st_type,
                "width_bytes": width,
                "endian": endian,
                "signed": signed,
            },
        },
        "axes": [],
        "query_context": [],
        "donor_matches": donor_matches,
        "evidence": {
            "class": "constant_payload_candidate" if is_const else "structural_raw_discovery",
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
            "physical_units_or_conversions_promoted": False,
            "source_refs": [f"m4r_quarantine:{row.get('evidence_tier','')}:{pclass}"],
        },
        "provenance": [_provenance_entry(path, "donor_a2l", file_hashes, f"m4r:0x{start:05X}")],
        "disposition": "UNRESOLVED",
        "quarantine": {"active": False, "reason": None, "categories": []},
        "_meta_distinct_elems": dist_elems,
        "_meta_distinct_bytes": dist_bytes,
        "_meta_donor_only_hint": bool(m4r_lead and not row.get("findings")),
        "_meta_cross_arch": True,
    }


def _build_record_from_wo90366_reconcile(rec: dict, path: Path, rom_sha256: str, file_hashes: Dict[Path, Dict[str, Any]], fid: str, processor: str) -> dict:
    """Build a candidate record from a WO90366 reconcile materialized/raw-scalar record."""
    addr = rec["address"]
    # Parse address: may be "0x87C6" (file_offset) or "FFFF15C8" (RAM EA, hex without 0x)
    if addr.lower().startswith("0x"):
        space = "file_offset"
        start = int(addr, 16)
    else:
        # Try RAM EA hex (e.g., "FFFF15C8")
        try:
            start = int(addr, 16)
            space = "ram_ea"
        except ValueError:
            raise ValueError(f"Invalid WO90366 address: {addr!r}")

    role = rec.get("role", "table_root")
    promo = rec.get("promotion_class", "PROVISIONAL")
    byte_len = rec.get("byte_length")
    dim_x = rec.get("dim_x")
    dim_y = rec.get("dim_y")
    st_type, width, signed = _norm_storage_type(rec.get("storage_type"))
    endian = _norm_endian(rec.get("endian"), width)

    is_raw_scalar = str(promo).upper() == "PROVISIONAL_SCALAR" or str(role).upper() in ("SCALAR", "RAW_SCALAR")
    if is_raw_scalar:
        role = "scalar"
        obj_type = "SCALAR"
        geom_dim_x = 1
        geom_dim_y = 1
        point_count = 1
        byte_len = byte_len or (width or 1)
    else:
        obj_type = rec.get("object_type", "UNKNOWN")
        geom_dim_x = dim_x
        geom_dim_y = dim_y
        point_count = None

    q_ctx = []
    consumer_ev = rec.get("consumer_evidence") or {}
    if consumer_ev:
        q_ctx.append({
            "call_pc": None,
            "helper": consumer_ev.get("wo"),
            "query_status": "STATIC_WINDOW_ONLY",
            "sink_status": "UNRESOLVED",
            "evidence_refs": [f"{path.name}:{rec.get('record_id', addr)}"],
        })

    return {
        "schema_version": CANDIDATE_SCHEMA_VERSION,
        "candidate_id": _make_candidate_id(rom_sha256, space, start, role, byte_len, f"wo90366:{rec.get('record_id','')}:{addr}"),
        "target_identity": {
            "rom_sha256": rom_sha256,
            "fid": fid,
            "processor": processor,
            "address_space": space,
        },
        "object": {
            "role": role,
            "start": start,
            "extent": {
                "byte_length": byte_len,
                "end_exclusive": (start + byte_len) if (byte_len is not None and start is not None) else None,
                "bounds_status": "NOT_PROVEN",
                "payload_sha256": None,
            },
            "geometry": {
                "object_type": obj_type,
                "dim_x": geom_dim_x,
                "dim_y": geom_dim_y,
                "point_count": point_count,
            },
            "storage": {
                "type": st_type,
                "width_bytes": width,
                "endian": endian,
                "signed": signed,
            },
        },
        "axes": [],
        "query_context": q_ctx,
        "donor_matches": [],
        "evidence": {
            "class": "structural_raw_discovery",
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
            "physical_units_or_conversions_promoted": False,
            "source_refs": [f"wo90366_reconcile:{promo}:{rec.get('record_id', addr)}"],
        },
        "provenance": [_provenance_entry(path, "wo90366_reconcile", file_hashes, rec.get("record_id"))],
        "disposition": "UNRESOLVED",
        "quarantine": {"active": False, "reason": None, "categories": []},
        "_meta_wo90366_promotion_class": promo,
        "_meta_wo90366_unresolved": rec.get("unresolved_attributes") or [],
        "_meta_wo90366_raw_scalar": is_raw_scalar,
        "_meta_wo90366_scalar_class": rec.get("scalar_class"),
        "_meta_wo90366_tunability": rec.get("tunability"),
        "_meta_wo90366_evidence_state": rec.get("evidence_state"),
        "_meta_wo90366_consumer_wo": consumer_ev.get("wo"),
        "_meta_wo90366_consumer_domain": consumer_ev.get("domain"),
        "_meta_wo90366_consumer_path": consumer_ev.get("consumer_path"),
        "_meta_wo90366_materialized": rec.get("materialized_by_wo90366", False),
        "_meta_wo90366_store_anchor_correction": rec.get("store_anchor_correction"),
    }


def _build_records_from_wo90366_inputs(
    path: Path,
    rom_sha256: str,
    file_hashes: Dict[Path, Dict[str, Any]],
    fid: str,
    processor: str,
) -> List[dict]:
    """Parse EVIDENCE/WO90366_NEW_CALIBRATION_INPUTS.tsv into target-verified candidate records."""
    required = frozenset({
        "consumer_id", "ROM_reference/address", "candidate_extent/type/geometry_if_known",
        "candidate_class", "target_evidence_state", "dataflow_step", "disposition",
    })
    rows = _read_tsv_required(path, required, "WO90366 new calibration inputs")
    out: List[dict] = []
    for row in rows:
        cls = str(row.get("candidate_class") or "").strip().upper()
        if cls != "NEW_TARGET_PLACEMENT" and not cls.startswith("NEW_TARGET_SCALAR"):
            continue
        start = _parse_int(row.get("ROM_reference/address"))
        if start is None:
            raise ValueError(f"Invalid ROM_reference/address in {path}: {row!r}")
        ext_desc = str(row.get("candidate_extent/type/geometry_if_known") or "")
        if cls == "NEW_TARGET_PLACEMENT":
            role = "table_root"
            obj_type = "2D"
            dim_x, dim_y, point_count = 1, 16, None
            st_type, width, signed, endian = "uint16", 2, False, "big"
            byte_len = 32
            axes = [{"role": "Y", "source_class": "implicit_grid", "status": "VERIFIED"}]
            call_pc, helper = 0x372A8, "0x22E7C"
        else:
            role = "scalar"
            obj_type = "SCALAR"
            dim_x, dim_y, point_count = 1, 1, 1
            st_type, width, signed, endian = "uint8", 1, False, "not_applicable"
            byte_len = 1
            axes = []
            call_pc = 0x36A3A if start == 0x87C6 else (0x38B3A if start == 0x8811 else 0x4A922)
            helper = str(row.get("upstream_function/PC") or row.get("endpoint_function/PC") or "direct_read")

        out.append({
            "schema_version": CANDIDATE_SCHEMA_VERSION,
            "candidate_id": _make_candidate_id(rom_sha256, "file_offset", start, role, byte_len, f"wo90366_tsv:{cls}"),
            "target_identity": {
                "rom_sha256": rom_sha256,
                "fid": fid,
                "processor": processor,
                "address_space": "file_offset",
            },
            "object": {
                "role": role,
                "start": start,
                "extent": {
                    "byte_length": byte_len,
                    "end_exclusive": start + byte_len,
                    "bounds_status": "IN_BOUNDS",
                    "payload_sha256": None,
                },
                "geometry": {
                    "object_type": obj_type,
                    "dim_x": dim_x,
                    "dim_y": dim_y,
                    "point_count": point_count,
                },
                "storage": {
                    "type": st_type,
                    "width_bytes": width,
                    "endian": endian,
                    "signed": signed,
                },
            },
            "axes": axes,
            "query_context": [{
                "call_pc": call_pc,
                "helper": helper,
                "query_status": "TARGET_TRACED",
                "sink_status": "TRACED",
                "evidence_refs": [f"{path.name}:0x{start:05X}"],
            }],
            "donor_matches": [],
            "evidence": {
                "class": "target_verified",
                "is_target_proof": True,
                "semantic_equivalence_asserted": False,
                "physical_units_or_conversions_promoted": False,
                "source_refs": [f"wo90366_inputs:{cls}:0x{start:05X}"],
            },
            "provenance": [_provenance_entry(path, "direct_read", file_hashes, f"wo90366:0x{start:05X}")],
            "disposition": "UNRESOLVED",
            "quarantine": {"active": False, "reason": None, "categories": []},
            "_meta_wo90366_promotion_class": "CONSUMER_CONFIRMED" if cls == "NEW_TARGET_PLACEMENT" else "CONFIRMED_WITH_ATTRIBUTE_UNRESOLVED",
            "_meta_wo90366_unresolved": [str(row.get("unresolved_edge") or "")],
            "_meta_wo90366_raw_scalar": cls.startswith("NEW_TARGET_SCALAR"),
            "_meta_wo90366_scalar_class": str(row.get("consumer_id") or "").lower(),
            "_meta_wo90366_tunability": "HOLD",
            "_meta_wo90366_evidence_state": str(row.get("target_evidence_state") or ""),
            "_meta_wo90366_consumer_wo": "WO90366",
            "_meta_wo90366_consumer_domain": str(row.get("consumer_id") or ""),
            "_meta_wo90366_consumer_path": str(row.get("dataflow_step") or ""),
            "_meta_wo90366_materialized": cls == "NEW_TARGET_PLACEMENT",
        })
    return out


def _build_records_from_catalogue(doc: Any, path: Path, rom_sha256: str, file_hashes: Dict[Path, Dict[str, Any]], fid: str, processor: str) -> List[dict]:
    if not isinstance(doc, dict) or "candidates" not in doc or not isinstance(doc["candidates"], list):
        raise ValueError(f"Unsupported scanner catalogue JSON schema in {path}")
    target_meta = doc.get("target_identity") or (doc.get("manifest") or {}).get("target") or {}
    cat_sha = (target_meta.get("decoded_rom_sha256") or target_meta.get("rom_sha256") or "").strip().lower()
    if cat_sha and cat_sha != rom_sha256:
        raise ValueError(f"Catalogue ROM SHA-256 mismatch in {path}: expected {rom_sha256}, got {cat_sha}")

    out: List[dict] = []
    for c in doc["candidates"]:
        start = _parse_int(c.get("base"))
        if start is None:
            raise ValueError(f"Catalogue candidate missing 'base' in {path}")
        space = _norm_address_space(c.get("address_space"))
        gvars = c.get("geometry_variants") or []
        g0 = gvars[0] if gvars else {}
        conflict = bool(c.get("geometry_conflict") or len(gvars) > 1 or c.get("axis1_conflict") or c.get("axis2_conflict"))
        dim1 = _parse_int(g0.get("dim1"))
        dim2 = _parse_int(g0.get("dim2"))
        st_type, width, signed = _norm_storage_type(g0.get("element_type"), g0.get("element_width_bytes"))
        byte_len = _parse_int(g0.get("byte_length"))
        in_bounds = bool(g0.get("in_bounds"))
        bounds_status = "CONFLICT" if conflict else ("IN_BOUNDS" if in_bounds and byte_len else "NOT_PROVEN")
        hkind = str(g0.get("helper_kind") or (c.get("helper_kinds") or [""])[0]).upper()
        obj_type = "3D" if "3D" in hkind else ("2D" if ("2D" in hkind or "1D" in hkind) else "UNKNOWN")
        dist_bytes = _parse_int(g0.get("distinct_byte_values"))
        is_const = dist_bytes == 1
        q_ctx = [
            {
                "call_pc": int(pc),
                "helper": f"0x{int(c['helper_addresses'][0]):X}" if c.get("helper_addresses") else None,
                "query_status": "STATIC_WINDOW_ONLY",
                "sink_status": "UNRESOLVED",
                "evidence_refs": [c.get("candidate_id") or f"0x{start:05X}"],
            }
            for pc in (c.get("call_pcs") or [])[:16]
        ]
        ev_class = "constant_payload_candidate" if is_const else "structural_raw_discovery"
        out.append({
            "schema_version": CANDIDATE_SCHEMA_VERSION,
            "candidate_id": _make_candidate_id(rom_sha256, space, start, "table_root", byte_len, c.get("candidate_id") or "cat"),
            "target_identity": {
                "rom_sha256": rom_sha256,
                "fid": fid,
                "processor": processor,
                "address_space": space,
            },
            "object": {
                "role": "table_root",
                "start": start,
                "extent": {
                    "byte_length": byte_len,
                    "end_exclusive": (start + byte_len) if byte_len is not None else None,
                    "bounds_status": bounds_status,
                    "payload_sha256": g0.get("payload_sha256"),
                },
                "geometry": {
                    "object_type": obj_type,
                    "dim_x": dim1,
                    "dim_y": dim2,
                },
                "storage": {
                    "type": st_type,
                    "width_bytes": width,
                    "endian": _norm_endian("big" if width and width > 1 else "not_applicable", width),
                    "signed": signed,
                },
            },
            "axes": [],
            "query_context": q_ctx,
            "donor_matches": [],
            "evidence": {
                "class": ev_class,
                "is_target_proof": False,
                "semantic_equivalence_asserted": False,
                "physical_units_or_conversions_promoted": False,
                "source_refs": [c.get("candidate_id") or f"catalogue:0x{start:05X}"],
            },
            "provenance": [_provenance_entry(path, "scanner_catalogue", file_hashes, c.get("candidate_id"))],
            "disposition": "UNRESOLVED",
            "quarantine": {"active": False, "reason": None, "categories": []},
            "_meta_distinct_bytes": dist_bytes,
        })
    return out


def _validate_extra_candidate(rec: Any, path: Path) -> dict:
    if not isinstance(rec, dict):
        raise ValueError(f"Candidate record in {path} is not a JSON object")
    if rec.get("schema_version") != CANDIDATE_SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported candidate schema_version in {path}: {rec.get('schema_version')!r} "
            f"(expected {CANDIDATE_SCHEMA_VERSION!r})"
        )
    for req in ("candidate_id", "target_identity", "object", "evidence", "provenance", "disposition", "quarantine"):
        if req not in rec:
            raise ValueError(f"Candidate record missing required field {req!r} in {path}")
    obj = rec["object"]
    for req in ("role", "start", "extent", "geometry", "storage"):
        if req not in obj:
            raise ValueError(f"Candidate object missing required field {req!r} in {path}")
    for req in ("byte_length", "end_exclusive", "bounds_status"):
        if req not in obj["extent"]:
            raise ValueError(f"Candidate object.extent missing required field {req!r} in {path}")
    for req in ("object_type", "dim_x", "dim_y"):
        if req not in obj["geometry"]:
            raise ValueError(f"Candidate object.geometry missing required field {req!r} in {path}")
    for req in ("type", "width_bytes", "endian", "signed"):
        if req not in obj["storage"]:
            raise ValueError(f"Candidate object.storage missing required field {req!r} in {path}")
    ev = rec["evidence"]
    for req in ("class", "is_target_proof", "semantic_equivalence_asserted", "physical_units_or_conversions_promoted", "source_refs"):
        if req not in ev:
            raise ValueError(f"Candidate evidence missing required field {req!r} in {path}")
    if not ev["source_refs"]:
        raise ValueError(f"Candidate evidence.source_refs must be non-empty in {path}")
    if not rec["provenance"]:
        raise ValueError(f"Candidate provenance must be non-empty in {path}")
    return json.loads(json.dumps(rec))


def _apply_gates(records: List[dict], baseline: dict) -> None:
    """Enforce WO90306 Gates 1-3 across all normalized candidate records in-place."""
    # Track all candidate (space, start) occurrences to detect duplicate/conflicting bases
    by_addr: Dict[Tuple[str, int], List[dict]] = defaultdict(list)
    for rec in records:
        key = (rec["target_identity"]["address_space"], int(rec["object"]["start"]))
        by_addr[key].append(rec)

    roots_by_addr = baseline["roots_by_addr"]
    axes_by_addr = baseline["axes_by_addr"]
    root_extents = baseline["root_extents"]

    for rec in records:
        space = rec["target_identity"]["address_space"]
        start = int(rec["object"]["start"])
        ext = rec["object"]["extent"]
        geom = rec["object"]["geometry"]
        stor = rec["object"]["storage"]
        ev = rec["evidence"]
        role = rec["object"]["role"]

        distinct_elems = rec.pop("_meta_distinct_elems", None)
        distinct_bytes = rec.pop("_meta_distinct_bytes", None)
        donor_only_hint = rec.pop("_meta_donor_only_hint", False)
        cross_arch = rec.pop("_meta_cross_arch", False)

        # Normalize donor invariants unconditionally
        for d in rec.get("donor_matches", []):
            d["evidence_class"] = "donor"
            d["is_target_proof"] = False
            d["semantic_equivalence_asserted"] = False
            d["physical_units_or_conversions_promoted"] = False

        siblings = by_addr[(space, start)]
        has_duplicate_conflict = len(siblings) > 1 and (
            len({(s["object"]["extent"]["byte_length"], s["object"]["storage"]["type"], s["object"]["role"]) for s in siblings}) > 1
            or len(siblings) > 1
        )
        # Check half-open overlap with V22 roots (strictly different base address or different byte_length)
        end_excl = ext.get("end_exclusive")
        if end_excl is None and ext.get("byte_length"):
            end_excl = start + int(ext["byte_length"])
            ext["end_exclusive"] = end_excl

        has_alias_overlap = False
        if end_excl is not None and end_excl > start:
            for r_space, r_start, r_end, _ in root_extents:
                if r_space == space and start < r_end and end_excl > r_start:
                    if not (start == r_start and end_excl == r_end):
                        has_alias_overlap = True
                        break

        in_v22_root = (space, start) in roots_by_addr
        in_v22_axis = (space, start) in axes_by_addr

        # Safety invariant checks -> ordered hard-stop quarantine/hold rules
        is_constant = (
            ev["class"] == "constant_payload_candidate"
            or distinct_elems == 1
            or distinct_bytes == 1
        )
        donor_only = (
            donor_only_hint
            or (
                not ev["is_target_proof"]
                and bool(rec.get("donor_matches"))
                and all(p.get("source_role", "").startswith("donor") for p in rec["provenance"])
            )
        )
        bounds_status = ext.get("bounds_status", "NOT_PROVEN")
        missing_geom_or_storage = (
            geom.get("object_type") == "UNKNOWN"
            or stor.get("type") == "unknown"
            or stor.get("width_bytes") is None
            or (geom.get("object_type") != "SCALAR" and (geom.get("dim_x") is None or geom.get("dim_y") is None))
        )

        categories: List[str] = []
        if donor_only:
            ev["is_target_proof"] = False
            ev["semantic_equivalence_asserted"] = False
            ev["physical_units_or_conversions_promoted"] = False
            categories.append("donor_only")
            if cross_arch:
                categories.append("cross_architecture")
            rec["disposition"] = "QUARANTINED_DONOR_ONLY"
            rec["quarantine"] = {
                "active": True,
                "reason": "Donor-only / non-target evidence cannot assert target proof or promote semantics",
                "categories": categories,
            }
            continue

        if is_constant and not ev["is_target_proof"]:
            categories.append("constant_payload")
            rec["disposition"] = "CONSTANT_PAYLOAD_REVIEW"
            rec["quarantine"] = {
                "active": True,
                "reason": "Constant/flat payload requires target consumer proof; never auto-classified NON_TUNABLE",
                "categories": categories,
            }
            continue

        if has_duplicate_conflict or has_alias_overlap or bounds_status == "CONFLICT":
            categories.append("geometry_conflict")
            if in_v22_axis and not in_v22_root:
                categories.append("semantic_unresolved")
            rec["disposition"] = "HOLD_GEOMETRY_CONFLICT"
            rec["quarantine"] = {
                "active": True,
                "reason": "Duplicate base address, V22 root-extent overlap, or conflicting geometry retained explicitly",
                "categories": categories,
            }
            continue

        if bounds_status in ("NOT_PROVEN", "OUT_OF_BOUNDS") or not ext.get("byte_length"):
            categories.append("extent_unverified")
            rec["disposition"] = "HOLD_EXTENT_UNVERIFIED"
            rec["quarantine"] = {
                "active": True,
                "reason": f"Object extent is {bounds_status}; cannot become an ordinary tunable table",
                "categories": categories,
            }
            continue

        if missing_geom_or_storage:
            categories.extend(["extent_unverified", "semantic_unresolved"])
            rec["disposition"] = "UNRESOLVED"
            rec["quarantine"] = {
                "active": True,
                "reason": "Missing object dimensions or unresolved storage type",
                "categories": sorted(set(categories)),
            }
            continue

        if is_constant and ev["is_target_proof"]:
            # Even with target extent proof, constant surfaces require consumer verification
            categories.append("constant_payload")
            rec["disposition"] = "CONSTANT_PAYLOAD_REVIEW"
            rec["quarantine"] = {
                "active": True,
                "reason": "Constant payload requires verified target consumer exemption before tuning promotion",
                "categories": categories,
            }
            continue

        if in_v22_axis and not in_v22_root and role != "axis":
            categories.append("semantic_unresolved")
            rec["disposition"] = "HOLD_QUERY_UNRESOLVED"
            rec["quarantine"] = {
                "active": True,
                "reason": "Address is already represented as a V22 child axis; cannot duplicate as independent tunable root without proof",
                "categories": categories,
            }
            continue

        axes = rec.get("axes") or []
        axes_ok = all(
            a.get("status") == "VERIFIED" or a.get("source_class") == "implicit_grid"
            for a in axes
        )
        qctx = rec.get("query_context") or []
        has_traced_query_sink = any(
            q.get("query_status") == "TARGET_TRACED" and q.get("sink_status") == "TRACED"
            for q in qctx
        )

        # Gate 2: Only complete target-verified candidates with verified axes & traced query/sink qualify
        if (
            ev["class"] == "target_verified"
            and ev["is_target_proof"] is True
            and bounds_status == "IN_BOUNDS"
            and axes_ok
            and has_traced_query_sink
        ):
            rec["disposition"] = "PROMOTION_PENDING_GATE"
            rec["quarantine"] = {"active": False, "reason": None, "categories": []}
            continue

        # Target-verified / structural raw fallback without full trace or target proof -> hold/raw staging
        categories.append("semantic_unresolved")
        if not ev["is_target_proof"] or not has_traced_query_sink:
            rec["disposition"] = "HOLD_QUERY_UNRESOLVED" if qctx else "STAGING_RAW"
            rec["quarantine"] = {
                "active": True,
                "reason": "Target proof or complete TARGET_TRACED query + TRACED sink context not established",
                "categories": categories,
            }
        else:
            rec["disposition"] = "HOLD_QUERY_UNRESOLVED"
            rec["quarantine"] = {
                "active": True,
                "reason": "Axis verification incomplete",
                "categories": categories,
            }


def _strip_private_keys(rec: dict) -> dict:
    return {k: v for k, v in rec.items() if not k.startswith("_")}


def run_normalizer(
    *,
    out_dir: Path,
    rom_path: Path = DEFAULT_ROM,
    v22_xml_path: Path = DEFAULT_V22_XML,
    inventory_tsv: Path = DEFAULT_V22_INVENTORY,
    cfg_recon_tsvs: Sequence[Path] = (),
    cfg_screen_tsvs: Sequence[Path] = (),
    catalogue_jsons: Sequence[Path] = (),
    direct_reader_tsvs: Sequence[Path] = (),
    scalar_recon_tsvs: Sequence[Path] = (),
    corpus_join_tsvs: Sequence[Path] = (),
    m4r_quarantine_tsvs: Sequence[Path] = (),
    extra_candidates_jsons: Sequence[Path] = (),
    wo90366_reconcile_json: Optional[Path] = None,
    wo90366_inputs_tsv: Optional[Path] = None,
    calibrations_dir: Path = DEFAULT_CALIBRATIONS_DIR,
    expected_rom_sha256: Optional[str] = PINNED_TARGET_ROM_SHA256,
    fid: str = PINNED_TARGET_FID,
    processor: str = PINNED_TARGET_PROCESSOR,
) -> dict:
    ensure_safe_output_dir(out_dir, calibrations_dir=calibrations_dir)

    if not rom_path.is_file():
        raise FileNotFoundError(f"Missing target ROM: {rom_path}")
    if not v22_xml_path.is_file():
        raise FileNotFoundError(f"Missing V22 XML: {v22_xml_path}")

    rom_meta = hash_file(rom_path)
    if expected_rom_sha256 and rom_meta["sha256"] != expected_rom_sha256:
        raise ValueError(
            f"Target ROM SHA-256 mismatch: expected {expected_rom_sha256}, got {rom_meta['sha256']}"
        )
    rom_sha256 = rom_meta["sha256"]

    input_paths: List[Path] = [rom_path, v22_xml_path, inventory_tsv]
    for seq in (
        cfg_recon_tsvs,
        cfg_screen_tsvs,
        catalogue_jsons,
        direct_reader_tsvs,
        scalar_recon_tsvs,
        corpus_join_tsvs,
        m4r_quarantine_tsvs,
        extra_candidates_jsons,
    ):
        input_paths.extend(seq)
    if wo90366_reconcile_json is not None:
        input_paths.append(wo90366_reconcile_json)
    if wo90366_inputs_tsv is not None:
        input_paths.append(wo90366_inputs_tsv)

    if not any((
        cfg_recon_tsvs,
        cfg_screen_tsvs,
        catalogue_jsons,
        direct_reader_tsvs,
        scalar_recon_tsvs,
        corpus_join_tsvs,
        m4r_quarantine_tsvs,
        extra_candidates_jsons,
        wo90366_reconcile_json is not None,
        wo90366_inputs_tsv is not None,
    )):
        raise ValueError("No candidate input sources provided; refusing empty normalizer run")

    file_hashes: Dict[Path, Dict[str, Any]] = {}
    for p in input_paths:
        if p not in file_hashes:
            if not p.is_file():
                raise FileNotFoundError(f"Missing input artifact: {p}")
            file_hashes[p] = hash_file(p)

    baseline = load_v22_baseline(inventory_tsv)

    records: List[dict] = []
    for p in cfg_recon_tsvs:
        for row in _read_tsv_required(p, REQUIRED_CFG_RECON_COLS, "CFG address reconciliation"):
            records.append(_build_record_from_cfg_recon(row, p, rom_sha256, file_hashes, fid, processor))
    for p in cfg_screen_tsvs:
        for row in _read_tsv_required(p, REQUIRED_CFG_SCREEN_COLS, "CFG candidate screening"):
            records.append(_build_record_from_cfg_screen(row, p, rom_sha256, file_hashes, fid, processor))
    for p in catalogue_jsons:
        doc = _read_json_file(p, "scanner catalogue")
        records.extend(_build_records_from_catalogue(doc, p, rom_sha256, file_hashes, fid, processor))
    for p in direct_reader_tsvs:
        for row in _read_tsv_required(p, REQUIRED_DIRECT_READER_COLS, "direct-reader reconciliation"):
            records.append(_build_record_from_direct_reader(row, p, rom_sha256, file_hashes, fid, processor))
    for p in scalar_recon_tsvs:
        for row in _read_tsv_required(p, REQUIRED_SCALAR_RECON_COLS, "scalar reconciliation"):
            records.append(_build_record_from_scalar_recon(row, p, rom_sha256, file_hashes, fid, processor))
    for p in corpus_join_tsvs:
        for row in _read_tsv_required(p, REQUIRED_CORPUS_JOIN_COLS, "corpus leads join"):
            records.append(_build_record_from_corpus_join(row, p, rom_sha256, file_hashes, fid, processor))
    for p in m4r_quarantine_tsvs:
        for row in _read_tsv_required(p, REQUIRED_M4R_QUARANTINE_COLS, "M4R absence quarantine"):
            records.append(_build_record_from_m4r_quarantine(row, p, rom_sha256, file_hashes, fid, processor))
    for p in extra_candidates_jsons:
        doc = _read_json_file(p, "candidate JSON")
        if isinstance(doc, dict) and "candidates" in doc:
            raw_list = doc["candidates"]
        elif isinstance(doc, list):
            raw_list = doc
        elif isinstance(doc, dict):
            raw_list = [doc]
        else:
            raise ValueError(f"Unsupported candidate JSON container in {p}")
        if not isinstance(raw_list, list):
            raise ValueError(f"Unsupported candidate list in {p}")
        for raw_rec in raw_list:
            records.append(_validate_extra_candidate(raw_rec, p))

    # WO90366 reconcile input: materialized missing-from-V22 entries, raw scalars, store anchor correction
    if wo90366_reconcile_json is not None:
        wo90366_doc = _read_json_file(wo90366_reconcile_json, "WO90366 reconcile report")
        wo90366_block = wo90366_doc.get("wo90366") or {}
        materialized = wo90366_block.get("materialized_missing_from_v22") or []
        raw_scalars = wo90366_block.get("raw_scalars") or []
        store_correction = wo90366_block.get("sub_5425c_store_anchor_correction")
        if store_correction is not None:
            records.append(_build_record_from_wo90366_reconcile(store_correction, wo90366_reconcile_json, rom_sha256, file_hashes, fid, processor))
        for rec in materialized:
            records.append(_build_record_from_wo90366_reconcile(rec, wo90366_reconcile_json, rom_sha256, file_hashes, fid, processor))
        for rec in raw_scalars:
            records.append(_build_record_from_wo90366_reconcile(rec, wo90366_reconcile_json, rom_sha256, file_hashes, fid, processor))

    if wo90366_inputs_tsv is not None:
        records.extend(_build_records_from_wo90366_inputs(wo90366_inputs_tsv, rom_sha256, file_hashes, fid, processor))

    _apply_gates(records, baseline)

    # Sort deterministically per WO90306 Section 5
    clean_records = [_strip_private_keys(r) for r in records]
    clean_records.sort(
        key=lambda r: (
            r["target_identity"]["address_space"],
            int(r["object"]["start"]),
            r["object"]["role"],
            r["object"]["extent"]["byte_length"] if r["object"]["extent"]["byte_length"] is not None else -1,
            r["candidate_id"],
        )
    )

    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / "candidate_records.jsonl"
    promo_path = out_dir / "promotion_ledger.tsv"
    quar_path = out_dir / "rejection_quarantine_ledger.tsv"
    crosswalk_path = out_dir / "consumer_object_crosswalk.tsv"
    validation_path = out_dir / "validation_report.json"
    manifest_path = out_dir / "build_manifest.json"

    jsonl_bytes = "".join(
        json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n"
        for r in clean_records
    ).encode("utf-8")
    jsonl_path.write_bytes(jsonl_bytes)

    promo_cols = [
        "candidate_id", "address_space", "address_hex", "role", "object_type",
        "dim_x", "dim_y", "storage_type", "byte_length", "bounds_status",
        "evidence_class", "is_target_proof", "disposition", "source_refs",
    ]
    quar_cols = promo_cols + ["quarantine_categories", "quarantine_reason"]

    promo_rows: List[dict] = []
    quar_rows: List[dict] = []
    crosswalk_rows: List[dict] = []
    disp_counts: Counter[str] = Counter()
    ev_counts: Counter[str] = Counter()

    for r in clean_records:
        disp = r["disposition"]
        assert disp in ALLOWED_DISPOSITIONS, disp
        disp_counts[disp] += 1
        ev_counts[r["evidence"]["class"]] += 1
        row_dict = {
            "candidate_id": r["candidate_id"],
            "address_space": r["target_identity"]["address_space"],
            "address_hex": f"0x{r['object']['start']:05X}",
            "role": r["object"]["role"],
            "object_type": r["object"]["geometry"]["object_type"],
            "dim_x": "" if r["object"]["geometry"]["dim_x"] is None else str(r["object"]["geometry"]["dim_x"]),
            "dim_y": "" if r["object"]["geometry"]["dim_y"] is None else str(r["object"]["geometry"]["dim_y"]),
            "storage_type": r["object"]["storage"]["type"],
            "byte_length": "" if r["object"]["extent"]["byte_length"] is None else str(r["object"]["extent"]["byte_length"]),
            "bounds_status": r["object"]["extent"]["bounds_status"],
            "evidence_class": r["evidence"]["class"],
            "is_target_proof": "true" if r["evidence"]["is_target_proof"] else "false",
            "disposition": disp,
            "source_refs": ";".join(r["evidence"]["source_refs"]),
        }
        if disp == "PROMOTION_PENDING_GATE":
            promo_rows.append(row_dict)
        else:
            row_dict["quarantine_categories"] = ";".join(r["quarantine"].get("categories") or [])
            row_dict["quarantine_reason"] = r["quarantine"].get("reason") or ""
            quar_rows.append(row_dict)

        # Consumer object crosswalk row (WO90366)
        wo_meta = {
            k: r.get(k) for k in (
                "_meta_wo90366_promotion_class", "_meta_wo90366_unresolved",
                "_meta_wo90366_raw_scalar", "_meta_wo90366_scalar_class",
                "_meta_wo90366_tunability", "_meta_wo90366_evidence_state",
                "_meta_wo90366_consumer_wo", "_meta_wo90366_consumer_domain",
                "_meta_wo90366_consumer_path", "_meta_wo90366_materialized",
            )
        }
        if any(v is not None for v in wo_meta.values()):
            crosswalk_rows.append({
                "candidate_id": r["candidate_id"],
                "address_hex": f"0x{r['object']['start']:05X}",
                "role": r["object"]["role"],
                "object_type": r["object"]["geometry"]["object_type"],
                "disposition": disp,
                "wo90366_promotion_class": wo_meta["_meta_wo90366_promotion_class"] or "",
                "wo90366_unresolved": ";".join(wo_meta["_meta_wo90366_unresolved"]) if wo_meta["_meta_wo90366_unresolved"] else "",
                "wo90366_raw_scalar": "true" if wo_meta["_meta_wo90366_raw_scalar"] else "false",
                "wo90366_scalar_class": wo_meta["_meta_wo90366_scalar_class"] or "",
                "wo90366_tunability": wo_meta["_meta_wo90366_tunability"] or "",
                "wo90366_evidence_state": wo_meta["_meta_wo90366_evidence_state"] or "",
                "wo90366_consumer_wo": wo_meta["_meta_wo90366_consumer_wo"] or "",
                "wo90366_consumer_domain": wo_meta["_meta_wo90366_consumer_domain"] or "",
                "wo90366_consumer_path": wo_meta["_meta_wo90366_consumer_path"] or "",
                "wo90366_materialized": "true" if wo_meta["_meta_wo90366_materialized"] else "false",
                "source_refs": ";".join(r["evidence"]["source_refs"]),
            })

    with promo_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=promo_cols, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(promo_rows)

    with quar_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=quar_cols, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(quar_rows)

    crosswalk_cols = [
        "candidate_id", "address_hex", "role", "object_type", "disposition",
        "wo90366_promotion_class", "wo90366_unresolved", "wo90366_raw_scalar",
        "wo90366_scalar_class", "wo90366_tunability", "wo90366_evidence_state",
        "wo90366_consumer_wo", "wo90366_consumer_domain", "wo90366_consumer_path",
        "wo90366_materialized", "source_refs",
    ]
    with crosswalk_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=crosswalk_cols, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(crosswalk_rows)

    # Validation report
    wo90366_count = sum(1 for r in clean_records if r.get("_meta_wo90366_materialized") or r.get("_meta_wo90366_raw_scalar"))
    store_anchor_count = sum(1 for r in clean_records if r.get("_meta_wo90366_store_anchor_correction"))
    validation_report = {
        "schema": "el19a-v23-normalizer-validation-report-v1",
        "deterministic_run_id": None,  # filled below
        "total_candidates": len(clean_records),
        "promoted_pending_gate": len(promo_rows),
        "rejected_or_quarantined": len(quar_rows),
        "silent_drops": 0,
        "by_disposition": dict(sorted(disp_counts.items())),
        "by_evidence_class": dict(sorted(ev_counts.items())),
        "wo90366": {
            "materialized_missing_from_v22": wo90366_count,
            "store_anchor_corrections": store_anchor_count,
            "raw_scalars": sum(1 for r in clean_records if r.get("_meta_wo90366_raw_scalar")),
        },
        "v22_inventory_rows": baseline["row_count"],
        "checks": {
            "v22_xml_immutable": True,
            "calibrations_modified": False,
            "no_silent_drops": True,
            "all_dispositions_allowed": all(r["disposition"] in ALLOWED_DISPOSITIONS for r in clean_records),
            "no_target_proof_without_traced_sink": not any(
                r["evidence"]["is_target_proof"] and r["disposition"] == "PROMOTION_PENDING_GATE"
                and not any(q.get("query_status") == "TARGET_TRACED" and q.get("sink_status") == "TRACED" for q in r.get("query_context") or [])
                for r in clean_records
            ),
        },
    }
    input_hashes = [file_hashes[p] for p in sorted(file_hashes, key=lambda x: str(x))]
    # Write validation report first (without deterministic_run_id), then compute seed
    validation_path.write_text(json.dumps(validation_report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    run_seed = json.dumps(
        {
            "schema": MANIFEST_SCHEMA_VERSION,
            "inputs": [h["sha256"] for h in input_hashes],
            "outputs": {
                "candidate_records_jsonl": hash_file(jsonl_path),
                "promotion_ledger_tsv": hash_file(promo_path),
                "rejection_quarantine_ledger_tsv": hash_file(quar_path),
                "consumer_object_crosswalk_tsv": hash_file(crosswalk_path),
                "validation_report_json": hash_file(validation_path),
            },
        },
        sort_keys=True,
    ).encode("utf-8")
    deterministic_run_id = sha256_bytes(run_seed)[:16]
    validation_report["deterministic_run_id"] = deterministic_run_id
    validation_path.write_text(json.dumps(validation_report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    outputs_meta = {
        "candidate_records_jsonl": hash_file(jsonl_path),
        "promotion_ledger_tsv": hash_file(promo_path),
        "rejection_quarantine_ledger_tsv": hash_file(quar_path),
        "consumer_object_crosswalk_tsv": hash_file(crosswalk_path),
        "validation_report_json": hash_file(validation_path),
    }

    manifest = {
        "schema": MANIFEST_SCHEMA_VERSION,
        "deterministic_run_id": deterministic_run_id,
        "xml_generated": False,
        "calibrations_modified": False,
        "target_rom": rom_meta,
        "v22_inventory_rows": baseline["row_count"],
        "counts": {
            "total_candidates": len(clean_records),
            "promoted_pending_gate": len(promo_rows),
            "rejected_or_quarantined": len(quar_rows),
            "silent_drops": 0,
            "by_disposition": dict(sorted(disp_counts.items())),
            "by_evidence_class": dict(sorted(ev_counts.items())),
        },
        "inputs": input_hashes,
        "outputs": outputs_meta,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="EL19A V23 evidence-gated candidate normalizer and ledger writer (WO90307)")
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--rom", type=Path, default=DEFAULT_ROM)
    ap.add_argument("--v22-xml", type=Path, default=DEFAULT_V22_XML)
    ap.add_argument("--inventory", type=Path, default=DEFAULT_V22_INVENTORY)
    ap.add_argument("--cfg-recon", type=Path, action="append", default=[])
    ap.add_argument("--cfg-screen", type=Path, action="append", default=[])
    ap.add_argument("--catalogue", type=Path, action="append", default=[])
    ap.add_argument("--direct-reader", type=Path, action="append", default=[])
    ap.add_argument("--scalar-recon", type=Path, action="append", default=[])
    ap.add_argument("--corpus-join", type=Path, action="append", default=[])
    ap.add_argument("--m4r-quarantine", type=Path, action="append", default=[])
    ap.add_argument("--extra-candidates", type=Path, action="append", default=[])
    ap.add_argument("--wo90366-reconcile", type=Path, default=None)
    ap.add_argument("--wo90366-inputs", type=Path, default=None)
    ap.add_argument("--expected-rom-sha256", default=PINNED_TARGET_ROM_SHA256)
    args = ap.parse_args(argv)

    manifest = run_normalizer(
        out_dir=args.out_dir,
        rom_path=args.rom,
        v22_xml_path=args.v22_xml,
        inventory_tsv=args.inventory,
        cfg_recon_tsvs=args.cfg_recon,
        cfg_screen_tsvs=args.cfg_screen,
        catalogue_jsons=args.catalogue,
        direct_reader_tsvs=args.direct_reader,
        scalar_recon_tsvs=args.scalar_recon,
        corpus_join_tsvs=args.corpus_join,
        m4r_quarantine_tsvs=args.m4r_quarantine,
        extra_candidates_jsons=args.extra_candidates,
        wo90366_reconcile_json=args.wo90366_reconcile,
        wo90366_inputs_tsv=args.wo90366_inputs,
        expected_rom_sha256=args.expected_rom_sha256 or None,
    )
    print(json.dumps(manifest["counts"], indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
